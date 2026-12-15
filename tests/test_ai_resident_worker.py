"""验证 H5 主动提交后的常驻消费，模型回答仅使用内存测试替身。"""

from pathlib import Path
from types import SimpleNamespace

import yaml
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from test_ai_business import create_enhancement, create_processed_page, enable_ai, register
from test_ai_document_assistance import FakeCommonGateway

from services.api.app import main
from services.api.app.database import SessionLocal
from services.api.app.models import JobStatus, ProcessingJob, WorkerHeartbeat
from services.worker.app import ai_main


def test_resident_worker_consumes_only_explicit_requests(tmp_path, monkeypatch):
    # 使用独立任务库，常驻入口不能领取其他测试遗留的任务。
    url = "sqlite:///" + (tmp_path / "queue.db").as_posix()
    engine = create_engine(url, connect_args={"check_same_thread": False})
    monkeypatch.setattr(SessionLocal, "kw", dict(SessionLocal.kw, bind=engine))
    monkeypatch.setattr(main.settings, "database_url", url)
    gateway = FakeCommonGateway()
    monkeypatch.setattr(ai_main, "AiGatewayClient", lambda settings: gateway)
    monkeypatch.setattr(ai_main, "running", True)
    monkeypatch.setattr(
        ai_main, "signal", SimpleNamespace(SIGTERM=15, SIGINT=2, signal=lambda *_: None)
    )
    try:
        with TestClient(main.app) as client:
            owner, _ = register(client, "ai_resident")
            project, page = create_processed_page(client, owner)
            with SessionLocal() as db:
                baseline = db.scalars(select(ProcessingJob)).one()
                assert baseline.status == JobStatus.ready, baseline.error
            enable_ai(client, owner, project)
            path = f"/v1/pages/{page}/ai-enhancements"
            requests = []
            canceled_id = None

            def idle(seconds):
                nonlocal canceled_id
                assert seconds == 1
                with SessionLocal() as db:
                    heartbeat = db.get(WorkerHeartbeat, ai_main.worker_id)
                    assert heartbeat and heartbeat.busy_job_id is None
                if not requests:
                    # 开启项目授权不会自动把已有图片发给模型。
                    assert client.get(path, headers=owner).json() == []
                    assert gateway.calls == []
                    canceled = create_enhancement(client, owner, page, "cancel-before-claim-01")
                    canceled_id = canceled["id"]
                    job_id = canceled["processing_job_id"]
                    assert client.post(f"/v1/jobs/{job_id}/cancel", headers=owner).is_success
                else:
                    rows = client.get(path, headers=owner).json()
                    assert {row["id"]: row["status"] for row in rows} == {
                        canceled_id: "canceled",
                        **{task["id"]: "candidate_ready" for task in requests},
                    }
                    if len(requests) == 2:
                        ai_main.stop()
                        return
                key = f"resident-explicit-request-{len(requests)}"
                task = create_enhancement(client, owner, page, key)
                assert create_enhancement(client, owner, page, key)["id"] == task["id"]
                requests.append(task)

            # 用两次 H5 请求替代空闲等待，不手工领取或调用处理函数。
            monkeypatch.setattr(ai_main, "time", SimpleNamespace(sleep=idle))
            ai_main.main()
            assert gateway.calls == ["classify_page", "detect_orientation", "extract_title"] * 2
            with SessionLocal() as db:
                for task in requests:
                    job = db.get(ProcessingJob, task["processing_job_id"])
                    assert job.status == JobStatus.ready and job.attempts == 1
    finally:
        engine.dispose()


def test_company_ai_resident_service_boundaries():
    compose = Path(__file__).resolve().parents[1] / "deploy/compose"
    services = yaml.safe_load((compose / "docker-compose.uat.yml").read_bytes())["services"]
    overlay = yaml.safe_load((compose / "docker-compose.uat-company-ai.yml").read_bytes())[
        "services"
    ]
    worker = services["worker-ai"]
    assert worker["command"] == ["python", "-m", "services.worker.app.ai_main"]
    assert worker["networks"] == ["data"]
    assert worker["volumes"][0]["read_only"] is True
    assert services["ai-gateway"]["networks"] == ["data", "egress"]
    for name in ("worker-ai", "ai-gateway"):
        service = {**services[name], **overlay[name]}
        assert service["profiles"] == ["ai"] and service["pull_policy"] == "never"
        assert service["read_only"] and "ports" not in service
        assert service["logging"]["options"] == {"max-size": "10m", "max-file": "3"}
    assert "command" not in overlay["worker-ai"]
    assert set(overlay) == {"api", "worker-ai", "ai-gateway"}
