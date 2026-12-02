from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

import pytest

from deploy.ops import smartscan_uatctl as uatctl
from tools.create_basic_uat_evidence import EvidenceError, create


def _binding(path: Path) -> dict[str, object]:
    value: dict[str, object] = {
        "active_release_sha256": "1" * 64,
        "artifact_digest_scheme": uatctl.BASIC_UAT_PRIVACY_DIGEST_SCHEME,
        "kind": "smartscan-basic-uat-binding",
        "ocr_smoke_evidence_sha256": "2" * 64,
        "release_id": "smartscan-uat-2026-12-02-web-openssl-fix",
        "schema_version": 1,
        "secrets_included": False,
        "shared_entry_evidence_sha256": "3" * 64,
    }
    path.write_text(json.dumps(value, sort_keys=True) + "\n", encoding="utf-8")
    path.chmod(0o600)
    return value


def test_create_generates_release_bound_privacy_preserving_attestation(tmp_path: Path) -> None:
    binding_path = tmp_path / "basic-uat-binding.json"
    output = tmp_path / "basic-uat-evidence.json"
    binding = _binding(binding_path)

    result = create(binding_path, output, "szhzx")

    evidence = json.loads(output.read_text(encoding="utf-8"))
    assert result["status"] == "passed"
    assert result["secrets_included"] is False
    assert result["evidence_sha256"] == hashlib.sha256(output.read_bytes()).hexdigest()
    assert b"\r\n" not in output.read_bytes()
    assert evidence["checks"] == {
        "cpu_processing_completed": True,
        "jpg_export": True,
        "login": True,
        "ocr_nonempty": True,
        "pdf_export": True,
        "preview": True,
        "project_created": True,
        "range_download": True,
        "upload_completed": True,
    }
    assert evidence["http_exclusions"] == {
        "formal_mobile_network_security_verified": False,
        "realtime_camera_verified": False,
        "wecom_verified": False,
    }
    assert evidence["manual_observations"] == {
        "continuous_book_scan_completed": True,
        "difficult_skew_document_edges_not_found": True,
        "original_preserved_on_edge_failure": True,
        "pdf_copyable_ocr_text_nonempty": True,
        "smart_scan_completed": True,
        "worksheet_cleanup_not_in_basic_uat_scope": True,
    }
    assert evidence["artifact_digests"] == uatctl.basic_uat_privacy_digests(
        evidence_id=evidence["evidence_id"],
        release_id=str(binding["release_id"]),
        active_release_sha256=str(binding["active_release_sha256"]),
        shared_entry_evidence_sha256=str(binding["shared_entry_evidence_sha256"]),
        ocr_smoke_evidence_sha256=str(binding["ocr_smoke_evidence_sha256"]),
    )
    if os.name != "nt":
        assert output.stat().st_mode & 0o777 == 0o600
    assert "password" not in output.read_text(encoding="utf-8").lower()


def test_create_rejects_existing_output_without_overwrite(tmp_path: Path) -> None:
    binding_path = tmp_path / "basic-uat-binding.json"
    output = tmp_path / "basic-uat-evidence.json"
    _binding(binding_path)
    output.write_text("preserve", encoding="utf-8")

    with pytest.raises(EvidenceError, match="basic_uat_evidence_output_exists"):
        create(binding_path, output, "szhzx")

    assert output.read_text(encoding="utf-8") == "preserve"


@pytest.mark.parametrize(
    "payload,reason",
    [
        ('{"kind":"x","kind":"y"}', "basic_uat_binding_duplicate_key"),
        ('{"kind":"x"} trailing', "basic_uat_binding_json_invalid"),
        ('{"kind":"x"}', "basic_uat_binding_contract_invalid"),
    ],
)
def test_create_rejects_ambiguous_or_incomplete_binding(
    tmp_path: Path, payload: str, reason: str
) -> None:
    binding = tmp_path / "basic-uat-binding.json"
    binding.write_text(payload, encoding="utf-8")

    with pytest.raises(EvidenceError, match=reason):
        create(binding, tmp_path / "evidence.json", "szhzx")


def test_create_rejects_invalid_reviewer(tmp_path: Path) -> None:
    binding = tmp_path / "basic-uat-binding.json"
    _binding(binding)

    with pytest.raises(EvidenceError, match="basic_uat_reviewer_invalid"):
        create(binding, tmp_path / "evidence.json", "name with spaces")
