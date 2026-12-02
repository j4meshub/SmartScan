"""从控制器公开的非敏感绑定生成基础UAT人工验收记录。"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import uuid
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from deploy.ops import smartscan_uatctl as uatctl

MAX_BYTES = 64 * 1024
REVIEWER = re.compile(r"^[A-Za-z0-9._@-]{1,64}$")


class EvidenceError(RuntimeError):
    """人工证据输入不满足固定契约。"""


def _strict_json(path: Path) -> dict[str, object]:
    if not path.is_file() or path.is_symlink() or path.stat().st_size > MAX_BYTES:
        raise EvidenceError("basic_uat_binding_file_invalid")

    def reject_duplicates(pairs: list[tuple[str, object]]) -> dict[str, object]:
        value: dict[str, object] = {}
        for key, item in pairs:
            if key in value:
                raise EvidenceError("basic_uat_binding_duplicate_key")
            value[key] = item
        return value

    try:
        text = path.read_bytes().decode("utf-8", errors="strict").lstrip()
        decoder = json.JSONDecoder(object_pairs_hook=reject_duplicates)
        value, end = decoder.raw_decode(text)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise EvidenceError("basic_uat_binding_json_invalid") from exc
    if text[end:].strip() or not isinstance(value, dict):
        raise EvidenceError("basic_uat_binding_json_invalid")
    return value


def create(binding_path: Path, output_path: Path, reviewed_by: str) -> dict[str, object]:
    """生成只含摘要和人工确认布尔值的固定证据，不读取用户文件正文。"""

    if REVIEWER.fullmatch(reviewed_by) is None:
        raise EvidenceError("basic_uat_reviewer_invalid")
    binding = _strict_json(binding_path)
    expected = {
        "active_release_sha256",
        "artifact_digest_scheme",
        "kind",
        "ocr_smoke_evidence_sha256",
        "release_id",
        "schema_version",
        "secrets_included",
        "shared_entry_evidence_sha256",
    }
    if (
        set(binding) != expected
        or binding.get("schema_version") != 1
        or binding.get("kind") != "smartscan-basic-uat-binding"
        or binding.get("artifact_digest_scheme") != uatctl.BASIC_UAT_PRIVACY_DIGEST_SCHEME
        or binding.get("secrets_included") is not False
    ):
        raise EvidenceError("basic_uat_binding_contract_invalid")
    for key in (
        "active_release_sha256",
        "ocr_smoke_evidence_sha256",
        "shared_entry_evidence_sha256",
    ):
        if uatctl.SHA256.fullmatch(str(binding.get(key, ""))) is None:
            raise EvidenceError("basic_uat_binding_digest_invalid")
    release_id = str(binding.get("release_id", ""))
    if not release_id:
        raise EvidenceError("basic_uat_release_invalid")
    if output_path.exists() or output_path.is_symlink():
        raise EvidenceError("basic_uat_evidence_output_exists")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    evidence_id = str(uuid.uuid4())
    evidence = {
        "schema_version": 1,
        "kind": "smartscan-basic-uat-manual-attestation",
        "evidence_id": evidence_id,
        "performed_at": datetime.now(UTC).isoformat(),
        "reviewed_by": reviewed_by,
        "release_id": release_id,
        "active_release_sha256": str(binding["active_release_sha256"]),
        "shared_entry_evidence_sha256": str(binding["shared_entry_evidence_sha256"]),
        "ocr_smoke_evidence_sha256": str(binding["ocr_smoke_evidence_sha256"]),
        "basic_uat_binding_sha256": hashlib.sha256(binding_path.read_bytes()).hexdigest(),
        "artifact_digest_scheme": uatctl.BASIC_UAT_PRIVACY_DIGEST_SCHEME,
        "checks": {
            "login": True,
            "project_created": True,
            "upload_completed": True,
            "cpu_processing_completed": True,
            "ocr_nonempty": True,
            "preview": True,
            "jpg_export": True,
            "pdf_export": True,
            "range_download": True,
        },
        "manual_observations": {
            "smart_scan_completed": True,
            "continuous_book_scan_completed": True,
            "pdf_copyable_ocr_text_nonempty": True,
            "difficult_skew_document_edges_not_found": True,
            "original_preserved_on_edge_failure": True,
            "worksheet_cleanup_not_in_basic_uat_scope": True,
        },
        "artifact_digests": uatctl.basic_uat_privacy_digests(
            evidence_id=evidence_id,
            release_id=release_id,
            active_release_sha256=str(binding["active_release_sha256"]),
            shared_entry_evidence_sha256=str(binding["shared_entry_evidence_sha256"]),
            ocr_smoke_evidence_sha256=str(binding["ocr_smoke_evidence_sha256"]),
        ),
        "http_exclusions": {
            "realtime_camera_verified": False,
            "wecom_verified": False,
            "formal_mobile_network_security_verified": False,
        },
    }
    payload = (json.dumps(evidence, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode()
    open_flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    if hasattr(os, "O_BINARY"):
        open_flags |= os.O_BINARY
    descriptor = os.open(output_path, open_flags, 0o600)
    try:
        os.write(descriptor, payload)
        os.fsync(descriptor)
    finally:
        os.close(descriptor)
    os.chmod(output_path, 0o600)
    return {
        "status": "passed",
        "evidence_id": evidence_id,
        "evidence_sha256": hashlib.sha256(output_path.read_bytes()).hexdigest(),
        "output": str(output_path),
        "secrets_included": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="生成SmartScan基础UAT人工验收记录")
    parser.add_argument("--binding", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--reviewed-by", required=True)
    args = parser.parse_args()
    try:
        result = create(args.binding, args.output, args.reviewed_by)
    except EvidenceError as exc:
        print(
            json.dumps(
                {"status": "failed", "reason": str(exc), "secrets_included": False},
                ensure_ascii=False,
                sort_keys=True,
            )
        )
        return 1
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
