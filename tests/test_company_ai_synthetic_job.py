import base64
import hashlib
import json
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from test_ai_business import create_enhancement, create_processed_page, enable_ai, register
from test_ai_document_assistance import FakeCommonGateway

from deploy.ops.smartscan_uatctl import OCR_SMOKE_PNG_BASE64
from services.api.app import main
from services.api.app.database import SessionLocal
from services.api.app.job_service import claim_job_by_id
from services.api.app.models import JobStatus, ProcessingJob, ScanPage
from services.worker.app.main import process
from tools import company_ai_synthetic_job as trial


@pytest.mark.parametrize(
    ("title", "expected"),
    [
        ("SMARTSCAN OCR 2026", True),
        ("smartscan  ocr2026", True),
        ("SMARTSCAN 2026", False),
        ("SMARTSCAN OTHER 2026", False),
        ("SMARTSCAN OCR 20260", False),
        ("", False),
    ],
)
def test_report_checks_full_fixed_png_title_without_exposing_text(title, expected):
    # 仅用于测试报告判定。模拟记录不能充当现场推理证据。
    results = {name: {} for name in trial.TASKS}
    results["extract_title"] = {"candidates": [{"text": title}]}
    proof = {
        "execution_mode": "provider",
        "provider_id": "company-uat-trial",
        "api_style": "openai_chat",
        "model_version": "Citie-m8p",
    }
    db = Mock()
    db.get.return_value = SimpleNamespace(
        status="candidate_ready",
        candidate_result=json.dumps({"schema_version": "1.0", "tasks": results}),
        evidence=json.dumps({"schema_version": "1.0", "tasks": dict.fromkeys(trial.TASKS, proof)}),
    )
    db.scalars.return_value.all.return_value = [
        SimpleNamespace(
            task_type=name,
            provider_id="company-uat-trial",
            attempt_count=1,
            status="succeeded",
            reserved_cost_microusd=0,
            charged_cost_microusd=0,
            duration_ms=1,
        )
        for name in trial.TASKS
    ]
    summary = trial.report(db, "synthetic")
    assert summary["title_matched"] is summary["passed"] is expected
    assert not title or title not in json.dumps(summary)


def test_synthetic_job_is_bound_to_approved_bytes_and_owner():
    png = base64.b64decode(OCR_SMOKE_PNG_BASE64, validate=True)
    assert hashlib.sha256(png).hexdigest() == trial.PNG_SHA256
    with TestClient(main.app) as client:
        other_headers, _ = register(client, "unrelated")
        other, other_page = create_processed_page(client, other_headers)
        enable_ai(client, other_headers, other)
        unrelated = create_enhancement(client, other_headers, other_page, "other-ai-job-0001")
        with SessionLocal.begin() as db, pytest.raises(trial.TrialBlocked):
            trial.claim_synthetic_job(db)
        headers, _ = register(client, "synthetic")
        project = client.post(
            "/v1/projects",
            headers=headers,
            json={"title": trial.TITLE, "mode": "document", "reading_order": "ltr"},
        ).json()["id"]
        page = client.post(
            f"/v1/projects/{project}/pages",
            headers=headers,
            files={"file": ("sample.png", png, "image/png")},
        ).json()["id"]
        with SessionLocal.begin() as db:
            cpu_job = db.scalar(select(ProcessingJob.id).where(ProcessingJob.page_id == page))
            claim = claim_job_by_id(db, cpu_job, worker_id="cpu-trial")
        process(claim)
        enable_ai(client, headers, project)
        selected = create_enhancement(client, headers, page, "synthetic-ai-job-0001")
        with SessionLocal.begin() as db:
            original = trial.settings.storage_root / db.get(ScanPage, page).original_path
        original.write_bytes(png[:-1] + b"x")
        with (
            pytest.raises(trial.TrialBlocked, match="file_digest_mismatch"),
            SessionLocal.begin() as db,
        ):
            trial.claim_synthetic_job(db)
        original.write_bytes(png)
        with SessionLocal.begin() as db:
            claim, task_id = trial.claim_synthetic_job(db)
        assert claim.job_id == selected["processing_job_id"]
        fake = FakeCommonGateway()
        trial.process_ai_claim(claim, gateway=fake)
        assert tuple(fake.calls) == trial.TASKS
        with SessionLocal.begin() as db:
            summary = trial.report(db, task_id)
            assert summary["candidate_ready"] and not summary["passed"]
            assert not summary["provider_verified"]
            assert db.get(ProcessingJob, unrelated["processing_job_id"]).status == JobStatus.queued
        with pytest.raises(trial.TrialBlocked), SessionLocal.begin() as db:
            trial.claim_synthetic_job(db)
