import base64
import hashlib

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
