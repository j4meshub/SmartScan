"""在已接受的 worker-ai 容器内，只领取一条固定合成页的推荐增强。"""

import hashlib
import json
import os
import sys
from pathlib import Path

from sqlalchemy import event, func, select

from services.api.app.ai_business import AI_CONSENT_VERSION
from services.api.app.database import SessionLocal
from services.api.app.job_service import claim_ai_job_by_id
from services.api.app.migrations import ensure_database_current
from services.api.app.models import (
    AiEnhancementTask,
    AiProviderCall,
    JobStatus,
    PageResult,
    ProcessingJob,
    ScanPage,
    ScanProject,
)
from services.worker.app.ai_main import process_ai_claim, settings, worker_id
from services.worker.app.ai_tasks import load_checkpoint, requested_common_tasks

PNG_SHA256 = "d52709bfd19d3d12640c0dcffc99046a39e0c12ec98373bce4e2225dffdb38f6"
PNG_TITLE = "SMARTSCAN OCR 2026"
TITLE = "SmartScan-AI-2026"
TASKS = ("classify_page", "detect_orientation", "extract_title")


class TrialBlocked(Exception):
    pass


def check_file(relative, expected, digest, size):
    root = settings.storage_root.resolve()
    path = root / expected
    if (
        Path(relative) != expected
        or not path.is_relative_to(root)
        or path.resolve(strict=True) != path
        or not path.is_file()
        or path.stat().st_nlink != 1
        or path.stat().st_size != size
    ):
        raise TrialBlocked("file_invalid")
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
            raise TrialBlocked("file_digest_mismatch")


def claim_synthetic_job(db):
    # 以项目所有者授权和原图摘要限定范围，禁止从全局队列领取下一条任务。
    rows = db.execute(
        select(ProcessingJob, AiEnhancementTask, ScanPage, PageResult)
        .join(AiEnhancementTask, AiEnhancementTask.processing_job_id == ProcessingJob.id)
        .join(ScanPage, ScanPage.id == AiEnhancementTask.page_id)
        .join(ScanProject, ScanProject.id == ScanPage.project_id)
        .join(PageResult, PageResult.page_id == ScanPage.id)
        .where(
            ScanProject.title == TITLE,
            ScanProject.mode == "document",
            ScanProject.ai_enabled.is_(True),
            ScanProject.ai_enabled_by_user_id == ScanProject.owner_user_id,
            ScanProject.ai_consent_version == AI_CONSENT_VERSION,
            ScanPage.owner_user_id == ScanProject.owner_user_id,
            ScanPage.sha256 == PNG_SHA256,
            ScanPage.original_mime_type == "image/png",
            ScanPage.size_bytes == 2603,
            ScanPage.active_result_version == 1,
            PageResult.owner_user_id == ScanPage.owner_user_id,
            PageResult.version == 1,
            PageResult.result_type == "baseline",
            AiEnhancementTask.project_id == ScanProject.id,
            AiEnhancementTask.owner_user_id == ScanProject.owner_user_id,
            AiEnhancementTask.enhancement_kind == "recommended",
            AiEnhancementTask.source_result_version == 1,
            AiEnhancementTask.status == "queued",
            ProcessingJob.kind == "ai_enhancement",
            ProcessingJob.project_id == ScanProject.id,
            ProcessingJob.page_id == ScanPage.id,
            ProcessingJob.owner_user_id == ScanProject.owner_user_id,
            ProcessingJob.status == JobStatus.queued,
            ProcessingJob.attempts == 0,
        )
        .limit(2)
        .with_for_update()
    ).all()
    if len(rows) != 1:
        raise TrialBlocked("expected_one_synthetic_job")
    job, task, page, result = rows[0]
    page_count = db.scalar(
        select(func.count()).select_from(ScanPage).where(ScanPage.project_id == page.project_id)
    )
    if (
        page_count != 1
        or requested_common_tasks(task) != TASKS
        or task.candidate_result
        or task.evidence
    ):
        raise TrialBlocked("trial_scope_invalid")
    owner = Path("users") / page.owner_user_id
    check_file(
        page.original_path,
        owner / "originals" / page.project_id / f"{page.id}.png",
        PNG_SHA256,
        2603,
    )
    check_file(
        result.file_path,
        owner / "results" / page.project_id / page.id / "v0001.jpg",
        result.sha256,
        result.size_bytes,
    )

    # 现有领取函数同时回收过期租约。若它触及另一任务，整笔领取事务回滚。
    @event.listens_for(db, "before_flush")
    def guard_claim(session, *_):
        if any(obj is not job and obj is not task for obj in session.dirty):
            raise TrialBlocked("unrelated_job_changed")

    claim = claim_ai_job_by_id(db, job.id, worker_id=worker_id, settings=settings)
    if claim is None:
        raise TrialBlocked("job_unavailable")
    return claim, task.id


def report(db, task_id):
    task = db.get(AiEnhancementTask, task_id)
    calls = db.scalars(
        select(AiProviderCall).where(AiProviderCall.enhancement_task_id == task_id)
    ).all()
    results = load_checkpoint(task.candidate_result)["tasks"]
    proofs = load_checkpoint(task.evidence)["tasks"]
    provider_verified = set(proofs) == set(TASKS) and all(
        proof.get("execution_mode") == "provider"
        and proof.get("provider_id") == "company-uat-trial"
        and proof.get("api_style") == "openai_chat"
        and proof.get("model_version") == "Citie-m8p"
        for proof in proofs.values()
    )
    titles = results.get("extract_title", {}).get("candidates", [])
    expected = "".join(PNG_TITLE.split())
    matched = any("".join(item["text"].upper().split()) == expected for item in titles)
    passed = (
        task.status == "candidate_ready"
        and provider_verified
        and matched
        and set(results) == set(TASKS)
        and len(calls) == len(TASKS)
        and {call.task_type for call in calls} == set(TASKS)
        and all(
            call.provider_id == "company-uat-trial"
            and call.attempt_count == 1
            and call.status == "succeeded"
            and call.reserved_cost_microusd == call.charged_cost_microusd == 0
            for call in calls
        )
    )
    return {
        "passed": passed,
        "candidate_ready": task.status == "candidate_ready",
        "provider_verified": provider_verified,
        "title_matched": matched,
        "tasks_completed": len(set(results).intersection(TASKS)),
        "attempts": sum(call.attempt_count for call in calls),
        "duration_ms": sum(call.duration_ms or 0 for call in calls),
        "charged_microusd": sum(call.charged_cost_microusd for call in calls),
    }


def main():
    if (
        len(sys.argv) != 1
        or os.getuid() != 10001
        or settings.env != "production"
        or settings.auto_migrate
        or settings.ai_mock_mode
        or not settings.ai_runtime_configured()
        or settings.ai_provider_id != "company-uat-trial"
        or settings.ai_gateway_url != "http://ai-gateway:8010"
        or settings.ai_media_transfer_mode != "inline_data_url"
        or settings.storage_root != Path("/srv/smartscan/data")
    ):
        raise TrialBlocked("runtime_invalid")
    ensure_database_current()
    with SessionLocal.begin() as db:
        claim, task_id = claim_synthetic_job(db)
    process_ai_claim(claim)
    with SessionLocal() as db:
        summary = report(db, task_id)
    print(json.dumps(summary))
    return 0 if summary["passed"] else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except TrialBlocked as exc:
        sys.exit(json.dumps({"blocked": str(exc)}))
    except Exception:
        sys.exit('{"blocked":"trial_failed"}')
