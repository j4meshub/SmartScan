#!/usr/bin/env python3
"""SmartScan UAT 单用途、状态机式部署控制器。

控制器没有通用命令入口；所有路径、Compose 项目、服务和外部命令均固定。
它只输出脱敏 JSON，任何失败都保留现场并停止，不执行清理或 prune。
"""

from __future__ import annotations

import hashlib
import ipaddress
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import Enum
from pathlib import Path, PurePosixPath
from typing import Any, Protocol

try:
    from . import smartscan_uat_validators as native_validators
except ImportError:  # pragma: no cover - 服务器以固定脚本路径执行
    import smartscan_uat_validators as native_validators

COMMANDS = (
    "status",
    "preflight",
    "verify-storage",
    "verify-models",
    "verify-config",
    "accept-release",
    "import-images",
    "verify-images",
    "probe-identities",
    "apply-ownership",
    "start-database",
    "verify-database",
    "run-migrations",
    "start-core",
    "verify-core",
    "stage-nginx",
    "activate-nginx",
    "verify-uat",
    "stop-core",
    "rollback-images",
    "resume-basic-uat",
)
ALLOWED_PREFIX = "ghcr.io/j4meshub/smartscan-"
PLATFORM = "linux/amd64"
PROJECT = "smartscan-uat"
MIGRATION_TARGET = "20261022_0024"
MIGRATION_STORAGE_ROOT = "/tmp/smartscan-data"
OCR_SMOKE_CONTAINER = "smartscan-uat-ocr-smoke"
OCR_SMOKE_INPUT_SHA256 = "d52709bfd19d3d12640c0dcffc99046a39e0c12ec98373bce4e2225dffdb38f6"
OCR_SMOKE_MODEL_VERSION = "PP-OCRv6-small-v1"
OCR_SMOKE_FEATURES = ("SMARTSCAN", "2026")
NGINX_INCLUDE_LINE = "include /etc/nginx/snippets/smartscan-uat-8077.locations.conf;"
NGINX_SERVER_CONFIG = Path("/etc/nginx/sites-available/fastapi_8077.conf")
NGINX_ENABLED_CONFIG = Path("/etc/nginx/sites-enabled/fastapi_8077.conf")
NGINX_BASELINE_PATH = "/"
NGINX_CONFIG_MAX_BYTES = 1024 * 1024
# 1200x240、黑白、高对比度的合成 PNG，仅含“SMARTSCAN OCR 2026”。
# 字节直接固定在受审查控制器中，既不会读取用户数据，也不会写入业务数据目录。
OCR_SMOKE_PNG_BASE64 = "iVBORw0KGgoAAAANSUhEUgAABLAAAADwAQAAAAA4TaAdAAAJ8klEQVR42u1dvY7cyBH+uofWMljcMtzgIPERNnR0y8yvoUdQqMDAtuzkQj/Cvol5hwsU6gkMnqFgAwf0QQF3wWE56L/qH86MDhcIcBGQhkM2u7+uqv7qpzmSInyLh4bAElgCS2AJrD/ioPHbw6RIlCiw/s9gNcC3F3H9TZQosASWwBJYAktgCSyBJbAElsASWAJLYAksgSWwBJbAElgCS2AJLIElsASWwBJYAktgCSyBJbAE1qWwntVw6TM/uYdIdSda/arMV/cM9m4gERGRgSKiCXggAg5ERLiyNwAQuXcIFdEK3BDZxuROiIhm3BOteGOvba4TIoMDEc0A/D2i6WDb3BMRrXggIlqUv/shvBt4NLAAMNbenGrZ+WfgCwCgB1I5TOz8N+BoXM/HIEEvi/44APgNHwHgF/wIAD/SUCjxC4DHTI5Yw/kzu/4IO84RwCcHxxQT+eQ7/AKGvrcfL/b+J7wAwIAXAGRcbxzWJwBPJ3QdxyXjxlnhxeaPmZ0PvsM5oI8tnjxastMjA7wASwFrdOOwY8OWiChcdup68l8wYixMFr7DR7DxvgRtb7bNYFuNwMIBaCaNzT2yVaQVBbH6r5MXXTjibK12jr7nl2ROwACQ/TLZ6U3ADDawZpM79ZLgkp4tTsCpmNa8vcl7pvi3wWrnN4UPymFtmQHZQao4Zw/AhMVnkjXIpDvWe3b3ljjdxU7QVFl+3JdWYXcO85xdTbli8g+OydLZEjZxZm14M12MOvsvC5/kVpDTxs17LmXhQC+V684854hnyzSj9+jwjG/wM1mK5ccJZfGAz/ecSlB7ySg6hyPM98Zb/YPJlMtN6IocILUxaU5s1UxRTLTnqr/DlKlidiI/EK0A7mnFG9oAvLuyAK7MOz/RpZzFnzFZ0K+V1egDRTq5skP9ECW14mqqwLpD5wW3FLI68C/KwACYcYvrjONGppIRt/bjLe58l2/9hG+vAYz4yRA2HGyscXsb5aJ9wyFxx07ebLWEiRptPcuE3j29hiUzJTN5ZfVqYs9h4F5jBZR1lg0GmAV9U5GWQVO3Ee5i4d7O7h1Xqz0KXtHA3VVA42GHIQZlJ9jDAK3tb9DVlaix1ImvPDqMVoBmz0Wh9SSvayGwcSg725u/tlwQNI86DlMLQ5WPWBYMW+GrOgADDKzY0tGmClHPZ2L5teTGU/H2nq/uverbjP9rdtIBUBF9AkuFOEnt+bFMQ27guXRR/tJYd4nKkkiLFiMz3JulYvJQGTP8qUIVbuyb0dmvXduPpeUPXvUd4BblyWNK5tcwytkuU94W2BDoXmPHVxueAQwp7HseE1wtfynNSRf+cHOnhNas+36I0AI4TAAm1eVq8r1NK3oAN9ntH/iXq3E3T+xCIN8DJ4NTGJ7uXO95zvS4K6V5afqaX9x2V87HahDjCYEZdVNjPN9fA3S+xZxLW1eJ3HUR6Shhmudibu2pCHIvmNxOhDw6rPh/B0VUhhiS070cvz+H7kTKNzbPNZ8I6suZUZCP4rf+C2Bj+vCT7gq9zkuSePdBJ5REBpMC8HQ0OawGXlxdtIne9nFUqs28diaupimUrUsX8kGpk6J8ZMmojh90WWGlswWGOvnPly61Mk4jw3Ss2cJxKbnxcfjQ1TKkNs9aCa2+GM8QTIRL3Ghg28uqv+DkT+D42eNOo+UcLFM69VgZKLJqDD43b73TmBNKatMnnnJ9LPbWegaVivzc8x6ajI01Z62M00xboUHbczp8p76avSe+Qlc/68JmbqNs/lmnpMQ+tx1ZbOd/DllJ4Jfiqof1qmDcCWjSjJw5OMoIzqyXSes22pjhHrer8YuPm+a6HWQZ2XWh7yBKc+6XoW+DkatEAv2est85YTbekEYeOXzPIZpUekvkoeFMhnIwwch1QltDFqiEuzcV89TFLAEA70syurDEfV0vAFmwN7WsGrNv/K+aI03iNrPn+M/56iWeNAltGQB3t7WE7KZGfAuAA+Uo3pch4gU/N36YeArSctpSADBUIwjM2NwF76J1MMk0IrkymPkC+eD3Kbq0+rWlgv4+FuinELACWF1ZoJ5VX1fi39WNthYLSofK7RSFG3y1t7WuZXGWjgt45Na4oHV54lqB5UngP5XIYNuhnwujjmfPOONJ2qpn1bus0+z65OXjRb566lPfUqMtzcnQwTq2XvK+srCxsEhzi/51cE8tTg5jXKu6sl0wAcBnp9qpoK3eaXSoSavZz8Us1DCR5z51AMPJirQ/jg7CzOpM2lePTUnCeq/Sv/JQw3A+mphrmoNqpsRf9TAAQilt9At14UZe1ejX7L4O+9nVWZufI962auRbBYTGueqMnfxUN/9ptzw0chdn/LNrxTevlTRXFyG/q/EtvMOOBxfu1Gx2cOJXA185wIPGEl2A9sNUaGtfiRO+YrfAD2bOFIesgHQlpldYsISCU7/VYNGJYgjQcj5aWMHBZIFqnzw/wihssUmoABuVjNQXJqDZGJn3fyCa3bXEia5xd9MuohuiLePRNpaHiVmP8TJIlTR4wTSFEkc/h8GvV8PznTXJdFa06DG57csuMkPH9zmPlvB4Wup3yJpQpjWu5t8lGmOpCNXW2JTaqpvW4hzwEnOwNaGAJm5W4RGTvz4kGjFbYs6mtK0eT3jZJzGVnA74hA4dnvGPE4nXgCf78Znyjf0Vz0o1vjhkoJQywONLxQs/59U0ldgUF+VHGqxglG3RAzB/z43wF+rthsdRM+Wmq/3+ZxWt8ekpGk0oUsKHcm4nZ0xJisv6WUcEYY1uaSIFHDWztj4xvbCWf+YTfu53nE+TU4eulB8T8IFDhyrdt+n7JpWSjk7G7spqYPbKitlLeIeMzmeuZZW26gqnujAV9PtlXr0T6O3n+j1PeHeDod7//Sp1inmlLGWqvlJ2y4p8DZ98zB1cI+MkMLgxc6LuvJAUF6JmkWHGiCoRKi+72b5tVZr2dnGsplUs8kwJoCEpPBn3R1ergG1iN6ZWsTGnY6c2Wxfa5RmHvQdehaTlLUuqVJEidHzhqGrZTRnuYdoQvaS5g/bJW2M/R+U3PhPLS1bXXTWL0Ylt9lyomlWHzm9jBVO/c7LYfwtv9HnbdamGMfY0hvl2fEVolrveOn210WiH1FZDmWRke+yaa7njVbC3rkoTCjUZ/w1cq9cs/QywDiYty6y509lYzu5M6jXeMDOdUiP8LpSN3uOvO0WWO66gQwLAv7K4uPcQLzhG+4rhmWM+32pLmkxX8ZXFJnv35JLj/qKmN3TBv6bIv71Z5C1dgSWwBJbAElgCS2AJLIElsASWwBJYAktgCSyBJbAElsASWAJLYAksgSWwBJbAElgCS2AJLIElsASWwBJYAktgCSyBJbAEFuQ/tIf8h/YCS2DVfncg0hJYAktgCazfefwP5lX/4HKbtLIAAAAASUVORK5CYII="
EXPECTED_SERVICES = {"postgres", "api", "worker", "ai-gateway", "web", "ops"}
SHA256 = re.compile(r"^[0-9a-f]{64}$")

BASIC_UAT_ARTIFACT_FIELDS = (
    "project_reference",
    "upload_source",
    "ocr_result",
    "jpg_export",
    "pdf_export",
    "range_response",
)
BASIC_UAT_PRIVACY_DIGEST_SCHEME = "privacy-preserving-manual-attestation-v1"
LOCAL_TAG = re.compile(r"^smartscan-uat-[a-z0-9-]+:sha256-[0-9a-f]{12}$")
ARCHIVE_NAME = re.compile(r"^smartscan-[a-z0-9-]+-[0-9a-f]{12}-linux-amd64\.docker\.tar$")
RELEASE_ID = re.compile(r"^smartscan-uat-[0-9]{4}-[0-9]{2}-[0-9]{2}(?:-[a-z0-9]+)*$")
MAX_RELEASE_LINEAGE_DEPTH = 16
INDEX_MEDIA_TYPES = {
    "application/vnd.oci.image.index.v1+json",
    "application/vnd.docker.distribution.manifest.list.v2+json",
}
MANIFEST_MEDIA_TYPES = {
    "application/vnd.oci.image.manifest.v1+json",
    "application/vnd.docker.distribution.manifest.v2+json",
}
INSTALLED_ASSET_SHA256 = {
    "docker-compose.uat.yml": "01b5970c309074a19e5722c8ce2ae2a1a646b69cea6777b29140121cb1d76b37",
    "shared-8077-smartscan-location.conf": "500aee2ae34f6a14e658823588899647ece628b97fb65554132eef95e741d227",
    "smartscan_uat_validators.py": "27916a63ea05c9fb149255b5ee63edc1bd43b1f4e26ec347266eef6026e0467b",
}


class ControllerError(RuntimeError):
    """状态或固定对象不满足失败关闭条件。"""


class FixedFilePolicy(Enum):
    """控制器固定文件的有限权限策略；调用方不能传入任意模式或所有者。"""

    PUBLIC_ROOT_ASSET_0644 = "public_root_asset_0644"
    INTERNAL_STATE_ROOT_0600 = "internal_state_root_0600"
    UPLOADED_RELEASE_DEPLOY_0600 = "uploaded_release_deploy_0600"


@dataclass(frozen=True)
class FixedFilePermissionContract:
    owner_role: str
    mode: int
    sensitive: bool


FIXED_FILE_PERMISSION_CONTRACTS = {
    FixedFilePolicy.PUBLIC_ROOT_ASSET_0644: FixedFilePermissionContract(
        owner_role="root", mode=0o644, sensitive=False
    ),
    FixedFilePolicy.INTERNAL_STATE_ROOT_0600: FixedFilePermissionContract(
        owner_role="root", mode=0o600, sensitive=True
    ),
    FixedFilePolicy.UPLOADED_RELEASE_DEPLOY_0600: FixedFilePermissionContract(
        owner_role="deploy", mode=0o600, sensitive=True
    ),
}


@dataclass(frozen=True)
class CommandResult:
    """只在控制器内部使用的子进程结果，原始输出不得直接持久化。"""

    returncode: int
    stdout: str
    stderr: str


@dataclass(frozen=True)
class RuntimeImageIdentity:
    """Docker 本地对象与已审核离线内容链的结构化绑定。"""

    runtime_image_id: str
    runtime_descriptor_digest: str
    runtime_descriptor_size: int
    runtime_identity_kind: str
    repo_digests: tuple[str, ...]
    rootfs_diff_ids: tuple[str, ...]

    def evidence(self) -> dict[str, Any]:
        return {
            "runtime_image_id": self.runtime_image_id,
            "runtime_descriptor_digest": self.runtime_descriptor_digest,
            "runtime_descriptor_size": self.runtime_descriptor_size,
            "runtime_identity_kind": self.runtime_identity_kind,
            "repo_digests": list(self.repo_digests),
            "rootfs_diff_ids": list(self.rootfs_diff_ids),
        }


@dataclass(frozen=True)
class Paths:
    config_root: Path = Path("/etc/smartscan/uat")
    data_root: Path = Path("/mnt/data/smartscan/uat")
    upload_root: Path = Path("/home/szhzx/smartscan-uat-offline-images")
    installed_release: Path = Path("/etc/smartscan/uat/release-manifest.json")
    installed_map: Path = Path("/etc/smartscan/uat/release-map.json")
    local_images_env: Path = Path("/etc/smartscan/uat/local-images.env")
    image_identities: Path = Path("/etc/smartscan/uat/image-identities.json")
    state_file: Path = Path("/etc/smartscan/uat/uatctl-state.json")
    migration_failure: Path = Path("/etc/smartscan/uat/migration-failure.json")
    deploy_env: Path = Path("/etc/smartscan/uat/deploy.env")
    runtime_env: Path = Path("/etc/smartscan/uat/runtime.env")
    activation_plan: Path = Path("/etc/smartscan/uat/nginx-activation.json")
    staged_nginx: Path = Path("/etc/smartscan/uat/nginx-smartscan-8077.locations.conf")
    prepared_nginx_config: Path = Path("/etc/smartscan/uat/nginx-8077-server.updated.conf")
    nginx_backup: Path = Path("/etc/smartscan/uat/nginx-8077-server.original.conf")
    nginx_rollback_evidence: Path = Path("/etc/smartscan/uat/nginx-rollback-evidence.json")
    active_nginx: Path = Path("/etc/nginx/snippets/smartscan-uat-8077.locations.conf")
    nginx_server_config: Path = NGINX_SERVER_CONFIG
    nginx_enabled_config: Path = NGINX_ENABLED_CONFIG
    compose_file: Path = Path("/usr/local/libexec/smartscan/docker-compose.uat.yml")
    nginx_template: Path = Path("/usr/local/libexec/smartscan/shared-8077-smartscan-location.conf")
    validator_module: Path = Path("/usr/local/libexec/smartscan/smartscan_uat_validators.py")
    # 普通增量发布使用固定上传入口。用户对清单摘要显式授权后，控制器再以
    # accept-release 固定命令登记；不再把每个候选文件名或摘要编译进包装器。
    candidate_release: Path = Path(
        "/home/szhzx/smartscan-uat-offline-images/candidate-release.json"
    )
    previous_release: Path = Path("/etc/smartscan/uat/previous-release-manifest.json")
    previous_map: Path = Path("/etc/smartscan/uat/previous-release-map.json")
    previous_local_images: Path = Path("/etc/smartscan/uat/previous-local-images.env")
    previous_identities: Path = Path("/etc/smartscan/uat/previous-image-identities.json")
    previous_web_release: Path = Path("/etc/smartscan/uat/previous-web-release-manifest.json")
    previous_web_map: Path = Path("/etc/smartscan/uat/previous-web-release-map.json")
    previous_web_local_images: Path = Path("/etc/smartscan/uat/previous-web-local-images.env")
    previous_web_identities: Path = Path("/etc/smartscan/uat/previous-web-image-identities.json")
    publish_network_evidence: Path = Path("/etc/smartscan/uat/publish-network-evidence.json")
    ocr_smoke_evidence: Path = Path("/etc/smartscan/uat/ocr-smoke-evidence.json")
    shared_entry_evidence: Path = Path("/etc/smartscan/uat/shared-entry-evidence.json")
    basic_uat_evidence: Path = Path(
        "/home/szhzx/smartscan-uat-offline-images/basic-uat-evidence.json"
    )
    basic_uat_binding: Path = Path(
        "/home/szhzx/smartscan-uat-offline-images/basic-uat-binding.json"
    )
    basic_uat_receipt: Path = Path("/etc/smartscan/uat/basic-uat-receipt.json")


class Runner(Protocol):
    def run(
        self,
        arguments: list[str],
        *,
        check: bool = True,
        timeout_seconds: int | None = None,
        environment: dict[str, str] | None = None,
    ) -> str: ...

    def run_result(
        self,
        arguments: list[str],
        *,
        timeout_seconds: int | None = None,
        environment: dict[str, str] | None = None,
    ) -> CommandResult: ...


class SubprocessRunner:
    def run_result(
        self,
        arguments: list[str],
        *,
        timeout_seconds: int | None = None,
        environment: dict[str, str] | None = None,
    ) -> CommandResult:
        try:
            process = subprocess.run(
                arguments,
                text=True,
                capture_output=True,
                check=False,
                timeout=timeout_seconds,
                env=environment,
            )
        except subprocess.TimeoutExpired as exc:
            raise ControllerError(f"command_timeout:{Path(arguments[0]).name}") from exc
        return CommandResult(process.returncode, process.stdout.strip(), process.stderr.strip())

    def run(
        self,
        arguments: list[str],
        *,
        check: bool = True,
        timeout_seconds: int | None = None,
        environment: dict[str, str] | None = None,
    ) -> str:
        result = self.run_result(
            arguments,
            timeout_seconds=timeout_seconds,
            environment=environment,
        )
        if check and result.returncode != 0:
            raise ControllerError(f"command_failed:{Path(arguments[0]).name}")
        return result.stdout


def _require(condition: bool, reason: str) -> None:
    if not condition:
        raise ControllerError(reason)


def _normalize_sha256(value: object, reason: str) -> str:
    text = str(value).strip().lower().removeprefix("sha256:")
    _require(SHA256.fullmatch(text) is not None, reason)
    return f"sha256:{text}"


def _json_command_output(value: str, reason: str) -> Any:
    try:
        return json.loads(value)
    except (TypeError, json.JSONDecodeError) as exc:
        raise ControllerError(reason) from exc


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def basic_uat_privacy_digests(
    *,
    evidence_id: str,
    release_id: str,
    active_release_sha256: str,
    shared_entry_evidence_sha256: str,
    ocr_smoke_evidence_sha256: str,
) -> dict[str, str]:
    """为不保存用户文件的人工验收生成可复算、发布绑定的引用摘要。"""

    bindings = {
        "active_release_sha256": active_release_sha256,
        "ocr_smoke_evidence_sha256": ocr_smoke_evidence_sha256,
        "shared_entry_evidence_sha256": shared_entry_evidence_sha256,
    }
    _require(
        re.fullmatch(
            r"[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}",
            evidence_id,
        )
        is not None,
        "basic_uat_evidence_id_invalid",
    )
    _require(bool(release_id), "basic_uat_release_invalid")
    _require(
        all(SHA256.fullmatch(value) is not None for value in bindings.values()),
        "basic_uat_evidence_binding_invalid",
    )
    result: dict[str, str] = {}
    for artifact in BASIC_UAT_ARTIFACT_FIELDS:
        payload = {
            "active_release_sha256": active_release_sha256,
            "artifact": artifact,
            "attested": True,
            "evidence_id": evidence_id,
            "ocr_smoke_evidence_sha256": ocr_smoke_evidence_sha256,
            "release_id": release_id,
            "schema_version": 1,
            "scheme": BASIC_UAT_PRIVACY_DIGEST_SCHEME,
            "shared_entry_evidence_sha256": shared_entry_evidence_sha256,
        }
        canonical = json.dumps(
            payload, ensure_ascii=False, separators=(",", ":"), sort_keys=True
        ).encode("utf-8")
        result[artifact] = hashlib.sha256(canonical).hexdigest()
    return result


def _stream_sha256(stream) -> str:
    digest = hashlib.sha256()
    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
        digest.update(chunk)
    return digest.hexdigest()


def _ocr_smoke_program() -> str:
    """返回在固定 Worker 镜像内执行的脱敏真实 OCR 程序。"""

    return f"""import base64
import hashlib
import io
import json
import re
import time
import unicodedata
from pathlib import Path
from PIL import Image
from services.api.app.config import Settings
from services.worker.app.ocr import PaddleOcrEngine

payload = base64.b64decode({OCR_SMOKE_PNG_BASE64!r}, validate=True)
if hashlib.sha256(payload).hexdigest() != {OCR_SMOKE_INPUT_SHA256!r}:
    raise SystemExit("ocr_smoke_input_digest_mismatch")
settings = Settings(
    _env_file=None,
    storage_root=Path("/tmp/smartscan-data"),
    ocr_model_root=Path("/opt/smartscan/models/ocr"),
    ocr_model_version={OCR_SMOKE_MODEL_VERSION!r},
    ocr_package_version="3.7.0",
    ocr_engine_version="3.3.1",
    ocr_cpu_threads=2,
)
started = time.perf_counter()
engine = PaddleOcrEngine(settings)
with Image.open(io.BytesIO(payload)) as image:
    lines = list(engine.recognize(image))
normalized = re.sub(
    r"[^A-Z0-9]+",
    "",
    unicodedata.normalize("NFKC", " ".join(item.text for item in lines)).upper(),
)
features = [item for item in {OCR_SMOKE_FEATURES!r} if item in normalized]
if not lines or features != list({OCR_SMOKE_FEATURES!r}):
    raise SystemExit("ocr_smoke_feature_gate_failed")
confidences = [float(item.confidence) for item in lines]
result = {{
    "confidence_max": round(max(confidences), 6),
    "confidence_min": round(min(confidences), 6),
    "duration_ms": round((time.perf_counter() - started) * 1000),
    "feature_hits": features,
    "input_sha256": {OCR_SMOKE_INPUT_SHA256!r},
    "line_count": len(lines),
    "model_version": engine.model_version,
    "normalized_result_sha256": hashlib.sha256(normalized.encode("utf-8")).hexdigest(),
    "status": "passed",
}}
print(json.dumps(result, ensure_ascii=True, sort_keys=True))
"""


def _tar_json(bundle: tarfile.TarFile, member: tarfile.TarInfo, reason: str) -> dict[str, Any]:
    stream = bundle.extractfile(member)
    _require(stream is not None, reason)
    try:
        value = json.loads(stream.read())
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ControllerError(reason) from exc
    _require(isinstance(value, dict), reason)
    return value


def _tar_json_list(
    bundle: tarfile.TarFile, member: tarfile.TarInfo, reason: str
) -> list[dict[str, Any]]:
    stream = bundle.extractfile(member)
    _require(stream is not None, reason)
    try:
        value = json.loads(stream.read())
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ControllerError(reason) from exc
    _require(isinstance(value, list) and all(isinstance(item, dict) for item in value), reason)
    return value


def _verify_fixed_file(
    path: Path,
    policy: FixedFilePolicy,
    *,
    expected_root_uid: int = 0,
    expected_deploy_uid: int = 1000,
) -> None:
    """按命名策略验证固定普通文件，拒绝链接、宽松模式和所有者漂移。"""

    _require(path.is_file() and not path.is_symlink(), f"fixed_json_invalid:{path.name}")
    if os.name != "nt":
        info = path.stat()
        contract = FIXED_FILE_PERMISSION_CONTRACTS[policy]
        expected_uid = expected_root_uid if contract.owner_role == "root" else expected_deploy_uid
        _require(
            info.st_uid == expected_uid and info.st_gid == expected_uid,
            f"fixed_json_owner_invalid:{path.name}",
        )
        _require(
            stat.S_IMODE(info.st_mode) == contract.mode,
            f"fixed_json_mode_invalid:{path.name}",
        )
        _require(info.st_nlink == 1, f"fixed_json_links_invalid:{path.name}")


def _load_json(
    path: Path,
    *,
    policy: FixedFilePolicy,
    expected_root_uid: int = 0,
    expected_deploy_uid: int = 1000,
) -> dict[str, Any]:
    _verify_fixed_file(
        path,
        policy,
        expected_root_uid=expected_root_uid,
        expected_deploy_uid=expected_deploy_uid,
    )
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ControllerError(f"fixed_json_content_invalid:{path.name}") from exc
    _require(isinstance(value, dict), f"fixed_json_root_invalid:{path.name}")
    return value


def _load_strict_json(
    path: Path,
    *,
    policy: FixedFilePolicy,
    expected_root_uid: int = 0,
    expected_deploy_uid: int = 1000,
    maximum_bytes: int = 64 * 1024,
) -> dict[str, Any]:
    """读取小型证据 JSON；拒绝重复键、非 UTF-8、超大输入及尾随内容。"""

    _verify_fixed_file(
        path,
        policy,
        expected_root_uid=expected_root_uid,
        expected_deploy_uid=expected_deploy_uid,
    )
    _require(path.stat().st_size <= maximum_bytes, f"fixed_json_too_large:{path.name}")

    def without_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        value: dict[str, Any] = {}
        for key, item in pairs:
            if key in value:
                raise ValueError("duplicate_json_key")
            value[key] = item
        return value

    try:
        text = path.read_bytes().decode("utf-8", errors="strict").lstrip()
        decoder = json.JSONDecoder(object_pairs_hook=without_duplicates)
        value, end = decoder.raw_decode(text)
        _require(not text[end:].strip(), f"fixed_json_trailing_content:{path.name}")
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        raise ControllerError(f"fixed_json_content_invalid:{path.name}") from exc
    _require(isinstance(value, dict), f"fixed_json_root_invalid:{path.name}")
    return value


def _atomic_json(path: Path, value: dict[str, Any], mode: int = 0o600) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    temporary = Path(name)
    try:
        if hasattr(os, "fchmod"):
            os.fchmod(fd, mode)
        payload = (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode()
        os.write(fd, payload)
        os.fsync(fd)
        os.close(fd)
        fd = -1
        os.replace(temporary, path)
        os.chmod(path, mode)
    finally:
        if fd >= 0:
            os.close(fd)
        temporary.unlink(missing_ok=True)


def _atomic_text(path: Path, value: str, mode: int = 0o600) -> None:
    fd, name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    temporary = Path(name)
    try:
        if hasattr(os, "fchmod"):
            os.fchmod(fd, mode)
        os.write(fd, value.encode())
        os.fsync(fd)
        os.close(fd)
        fd = -1
        os.replace(temporary, path)
        os.chmod(path, mode)
    finally:
        if fd >= 0:
            os.close(fd)
        temporary.unlink(missing_ok=True)


def _read_fixed_utf8_text(path: Path, reason: str) -> str:
    """读取固定小型文本资产；拒绝链接、异常类型、硬链接及不明确编码。"""

    _require(path.is_file() and not path.is_symlink(), f"{reason}_type_invalid")
    info = path.stat()
    _require(info.st_nlink == 1, f"{reason}_hardlink_invalid")
    _require(0 < info.st_size <= NGINX_CONFIG_MAX_BYTES, f"{reason}_size_invalid")
    try:
        payload = path.read_bytes()
        text = payload.decode("utf-8", errors="strict")
    except (OSError, UnicodeDecodeError) as exc:
        raise ControllerError(f"{reason}_encoding_invalid") from exc
    _require("\x00" not in text, f"{reason}_nul_invalid")
    return text


def _mask_nginx(text: str, *, mask_strings: bool) -> str:
    """保留字符位置并屏蔽注释；结构解析时同时屏蔽引号内容。"""

    result = list(text)
    quote = ""
    escaped = False
    comment = False
    for index, character in enumerate(text):
        if comment:
            if character == "\n":
                comment = False
            else:
                result[index] = " "
            continue
        if quote:
            if mask_strings and character != "\n":
                result[index] = " "
            if escaped:
                escaped = False
            elif character == "\\":
                escaped = True
            elif character == quote:
                quote = ""
            continue
        if character == "#":
            result[index] = " "
            comment = True
        elif character in {'"', "'"}:
            quote = character
            if mask_strings:
                result[index] = " "
    _require(not quote, "nginx_server_config_quote_invalid")
    return "".join(result)


def _matching_brace(structure: str, opening: int) -> int:
    depth = 0
    for index in range(opening, len(structure)):
        if structure[index] == "{":
            depth += 1
        elif structure[index] == "}":
            depth -= 1
            if depth == 0:
                return index
            _require(depth >= 0, "nginx_server_config_braces_invalid")
    raise ControllerError("nginx_server_config_braces_invalid")


def _render_nginx_server_update(original: str) -> str:
    """只向唯一监听8077的server块插入固定SmartScan include。"""

    without_comments = _mask_nginx(original, mask_strings=False)
    _require(
        re.search(
            r"(?i)(?:/smartscan(?:/|\b)|smartscan-uat-8077\.locations\.conf)",
            without_comments,
        )
        is None,
        "nginx_smartscan_route_conflict",
    )
    structure = _mask_nginx(original, mask_strings=True)
    servers: list[tuple[int, int]] = []
    for match in re.finditer(r"\bserver\s*\{", structure):
        opening = structure.find("{", match.start(), match.end())
        closing = _matching_brace(structure, opening)
        block = structure[opening + 1 : closing]
        if re.search(r"(?m)^\s*listen\s+[^;]*\b8077\b[^;]*;", block):
            servers.append((opening, closing))
    _require(len(servers) == 1, "nginx_8077_server_count_invalid")
    closing = servers[0][1]
    prefix = "" if closing == 0 or original[closing - 1] == "\n" else "\n"
    insertion = f"{prefix}    {NGINX_INCLUDE_LINE}\n"
    updated = f"{original[:closing]}{insertion}{original[closing:]}"
    _require(updated.count(NGINX_INCLUDE_LINE) == 1, "nginx_include_binding_invalid")
    _require(updated.replace(insertion, "", 1) == original, "nginx_non_smartscan_content_changed")
    return updated


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _chown_if_supported(path: Path, uid: int, gid: int) -> None:
    if hasattr(os, "chown"):
        os.chown(path, uid, gid)


def _initial_state() -> dict[str, Any]:
    return {
        "schema_version": "1.0",
        "completed": [],
        "history": [],
        "secrets_included": False,
    }


class Controller:
    def __init__(
        self,
        paths: Paths = Paths(),
        runner: Runner | None = None,
        *,
        root_uid: int = 0,
        deploy_uid: int = 1000,
        validator: native_validators.NativeValidators | None = None,
    ) -> None:
        self.paths = paths
        self.runner = runner or SubprocessRunner()
        self.root_uid = root_uid
        self.deploy_uid = deploy_uid
        self.validator = validator or native_validators.NativeValidators(
            self.runner,
            native_validators.Paths(
                config_root=self.paths.config_root,
                mount_point=self.paths.data_root,
                model_root=self.paths.data_root / "models" / "ocr",
                deployment_input=self.paths.config_root / "deployment-input.json",
                preflight_summary=self.paths.config_root / "preflight-summary.json",
                loop_evidence=self.paths.config_root / "loop-storage-evidence.json",
                deploy_env=self.paths.deploy_env,
                runtime_env=self.paths.runtime_env,
                allocation=self.paths.config_root / "shared-host-allocation.json",
                bootstrap_password=self.paths.config_root / "bootstrap-admin-password",
            ),
            root_uid=root_uid,
            deploy_uid=deploy_uid,
        )

    def _state(self) -> dict[str, Any]:
        if not self.paths.state_file.exists():
            return _initial_state()
        return _load_json(
            self.paths.state_file,
            policy=FixedFilePolicy.INTERNAL_STATE_ROOT_0600,
            expected_root_uid=self.root_uid,
        )

    def _completed(self, name: str) -> bool:
        return name in self._state().get("completed", [])

    def _record(self, name: str, evidence: dict[str, Any] | None = None) -> dict[str, Any]:
        state = self._state()
        completed = list(state.get("completed", []))
        already_complete = name in completed
        if not already_complete:
            completed.append(name)
            state["history"] = [
                *state.get("history", []),
                {"step": name, "recorded_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())},
            ][-100:]
        state["completed"] = completed
        if evidence:
            state.setdefault("evidence", {})[name] = evidence
        state["secrets_included"] = False
        _atomic_json(self.paths.state_file, state)
        return {"status": "passed", "step": name, "already_complete": already_complete}

    def _require_steps(self, *names: str) -> None:
        completed = set(self._state().get("completed", []))
        _require(set(names).issubset(completed), f"state_prerequisite_missing:{','.join(names)}")

    def _record_validation(
        self, result: native_validators.ValidationResult, expected_state: str
    ) -> dict[str, Any]:
        _require(result.passed, f"native_validation_failed:{result.reason_code}")
        _require(result.next_state == expected_state, "native_validation_state_mismatch")
        return self._record(expected_state, result.evidence_summary)

    def _run_native_validation(self, action, expected_state: str) -> dict[str, Any]:
        try:
            result = action()
        except native_validators.ValidationError as exc:
            raise ControllerError(f"native_validation_failed:{exc}") from exc
        return self._record_validation(result, expected_state)

    def _fixed_release(self, *, uploaded: bool = False) -> tuple[dict[str, Any], dict[str, Any]]:
        metadata_root = self.paths.upload_root if uploaded else self.paths.config_root
        policy = (
            FixedFilePolicy.UPLOADED_RELEASE_DEPLOY_0600
            if uploaded
            else FixedFilePolicy.INTERNAL_STATE_ROOT_0600
        )
        release = _load_json(
            metadata_root / "release-manifest.json",
            policy=policy,
            expected_root_uid=self.root_uid,
            expected_deploy_uid=self.deploy_uid,
        )
        mapping = _load_json(
            metadata_root / "release-map.json",
            policy=policy,
            expected_root_uid=self.root_uid,
            expected_deploy_uid=self.deploy_uid,
        )
        _require(release.get("schema_version") in {"1.0", "1.1"}, "release_schema_invalid")
        _require(release.get("platform") == PLATFORM, "release_platform_invalid")
        _require(release.get("registry_prefix") == ALLOWED_PREFIX, "release_registry_invalid")
        images = release.get("images")
        records = mapping.get("images")
        _require(isinstance(images, list) and len(images) == 6, "release_images_invalid")
        _require(isinstance(records, list) and len(records) == 6, "release_map_invalid")
        by_service = {item.get("service"): item for item in records if isinstance(item, dict)}
        _require(set(by_service) == EXPECTED_SERVICES, "release_map_services_invalid")
        for image in images:
            _require(isinstance(image, dict), "release_image_invalid")
            service = image.get("service")
            source = str(image.get("source", ""))
            tag = str(image.get("local_tag", ""))
            archive_name = str(image.get("archive_name", ""))
            _require(service in EXPECTED_SERVICES, "release_service_invalid")
            _require(
                source.startswith(ALLOWED_PREFIX) and "@sha256:" in source, "release_source_invalid"
            )
            source_digest = source.rsplit("@sha256:", 1)[-1]
            _require(SHA256.fullmatch(source_digest) is not None, "release_source_digest_invalid")
            _require(LOCAL_TAG.fullmatch(tag) is not None, "release_local_tag_invalid")
            _require(
                ARCHIVE_NAME.fullmatch(archive_name) is not None, "release_archive_name_invalid"
            )
            _require(
                source_digest[:12] in tag and source_digest[:12] in archive_name,
                "release_name_unbound",
            )
            record = by_service[service]
            _require(record.get("source") == source, "release_map_source_mismatch")
            _require(record.get("local_tag") == tag, "release_map_tag_mismatch")
            _require(
                record.get("image_id") == record.get("config_digest"),
                "release_map_image_id_invalid",
            )
            _require(
                SHA256.fullmatch(str(record.get("archive_sha256", ""))) is not None,
                "archive_digest_invalid",
            )
            archive = self._archive_path(release, image)
            _require(archive.is_file() and not archive.is_symlink(), "archive_missing")
            if os.name != "nt":
                info = archive.stat()
                _require(
                    info.st_uid == self.deploy_uid
                    and stat.S_IMODE(info.st_mode) == 0o600
                    and info.st_nlink == 1,
                    "archive_permissions_invalid",
                )
            _require(
                archive.stat().st_size == int(record.get("archive_size", -1)),
                "archive_size_invalid",
            )
            _require(_sha256(archive) == record.get("archive_sha256"), "archive_hash_invalid")
            self._verify_uploaded_archive(image, record, archive)
        return release, mapping

    def _release_upload_root(self, release_id: object) -> Path:
        """返回固定发布目录；拒绝路径穿越、链接和宽松权限。"""

        value = str(release_id)
        _require(RELEASE_ID.fullmatch(value) is not None, "release_id_invalid")
        root = self.paths.upload_root / value
        _require(root.is_dir() and not root.is_symlink(), "release_upload_root_invalid")
        if os.name != "nt":
            info = root.stat()
            _require(
                info.st_uid == self.deploy_uid and stat.S_IMODE(info.st_mode) == 0o700,
                "release_upload_root_permissions_invalid",
            )
        return root

    def _lineage_manifest_path(self, release_id: object) -> Path:
        """解析摘要绑定的历史清单；兼容初始发布的根目录布局。"""

        value = str(release_id)
        _require(RELEASE_ID.fullmatch(value) is not None, "release_id_invalid")
        release_root = self.paths.upload_root / value
        if release_root.exists() or release_root.is_symlink():
            return self._release_upload_root(value) / "release-manifest.json"
        return self.paths.upload_root / "release-manifest.json"

    def _archive_release_root(self, release: dict[str, Any]) -> Path:
        """解析本层归档目录；兼容工具完整上传到固定根目录的布局。"""

        release_id = release.get("release_id")
        value = str(release_id)
        _require(RELEASE_ID.fullmatch(value) is not None, "release_id_invalid")
        release_root = self.paths.upload_root / value
        if release_root.exists() or release_root.is_symlink():
            return self._release_upload_root(value)
        root_manifest = self.paths.upload_root / "release-manifest.json"
        uploaded_release = _load_json(
            root_manifest,
            policy=FixedFilePolicy.UPLOADED_RELEASE_DEPLOY_0600,
            expected_deploy_uid=self.deploy_uid,
        )
        _require(uploaded_release == release, "release_upload_root_invalid")
        return self.paths.upload_root

    def _archive_path(self, release: dict[str, Any], image: dict[str, Any]) -> Path:
        """按摘要绑定的发布谱系解析归档，不搜索或复制其他文件。"""

        service = image.get("service")
        _require(service in EXPECTED_SERVICES, "release_service_invalid")
        current_release = release
        current_image = image
        visited: set[str] = set()
        for _depth in range(MAX_RELEASE_LINEAGE_DEPTH):
            schema_version = current_release.get("schema_version")
            if schema_version == "1.0":
                return self.paths.upload_root / str(current_image["archive_name"])
            _require(schema_version == "1.1", "release_lineage_schema_invalid")
            release_id = str(current_release.get("release_id", ""))
            _require(release_id not in visited, "release_lineage_cycle")
            visited.add(release_id)
            release_root = self._archive_release_root(current_release)
            changed = current_release.get("changed_services")
            _require(
                isinstance(changed, list) and len(changed) == 1 and changed[0] in EXPECTED_SERVICES,
                "release_lineage_changed_services_invalid",
            )
            if service == changed[0]:
                return release_root / str(current_image["archive_name"])

            base_release_id = current_release.get("base_release_id")
            base_manifest_sha256 = str(current_release.get("base_release_manifest_sha256", ""))
            _require(
                RELEASE_ID.fullmatch(str(base_release_id)) is not None
                and SHA256.fullmatch(base_manifest_sha256) is not None,
                "release_lineage_base_invalid",
            )
            base_manifest_path = self._lineage_manifest_path(base_release_id)
            _require(
                _sha256(base_manifest_path) == base_manifest_sha256,
                "release_lineage_manifest_digest_mismatch",
            )
            base_release = _load_json(
                base_manifest_path,
                policy=FixedFilePolicy.UPLOADED_RELEASE_DEPLOY_0600,
                expected_deploy_uid=self.deploy_uid,
            )
            _require(
                base_release.get("release_id") == base_release_id,
                "release_lineage_release_id_mismatch",
            )
            base_images = {
                item.get("service"): item
                for item in base_release.get("images", [])
                if isinstance(item, dict)
            }
            _require(set(base_images) == EXPECTED_SERVICES, "release_lineage_services_invalid")
            _require(
                base_images[service] == current_image,
                f"release_lineage_image_drift:{service}",
            )
            current_release = base_release
            current_image = base_images[service]
        raise ControllerError("release_lineage_depth_exceeded")

    def _candidate_release(self) -> tuple[dict[str, Any], dict[str, Any]]:
        """验证固定单服务候选，不改变当前已激活发布。"""

        candidate = _load_json(
            self.paths.candidate_release,
            policy=FixedFilePolicy.UPLOADED_RELEASE_DEPLOY_0600,
            expected_deploy_uid=self.deploy_uid,
        )
        _require(candidate.get("schema_version") == "1.1", "incremental_release_schema_invalid")
        changed = candidate.get("changed_services")
        _require(changed in (["worker"], ["web"]), "incremental_scope_invalid")
        changed_service = changed[0]
        active, active_map = self._fixed_release(uploaded=False)
        _require(
            candidate.get("base_release_id") == active.get("release_id")
            and candidate.get("base_release_manifest_sha256")
            == _sha256(self.paths.installed_release),
            "incremental_base_release_mismatch",
        )
        candidate_root = self._release_upload_root(candidate.get("release_id"))
        uploaded_manifest = candidate_root / "release-manifest.json"
        uploaded_map = candidate_root / "release-map.json"
        _require(
            candidate_root.is_dir()
            and not candidate_root.is_symlink()
            and uploaded_manifest.is_file()
            and not uploaded_manifest.is_symlink()
            and uploaded_map.is_file()
            and not uploaded_map.is_symlink(),
            "incremental_release_upload_missing",
        )
        if os.name != "nt":
            for path in (uploaded_manifest, uploaded_map):
                info = path.stat()
                _require(
                    info.st_uid == self.deploy_uid
                    and stat.S_IMODE(info.st_mode) == 0o600
                    and info.st_nlink == 1,
                    f"incremental_release_permissions_invalid:{path.name}",
                )
        _require(
            _sha256(uploaded_manifest) == _sha256(self.paths.candidate_release),
            "incremental_manifest_digest_mismatch",
        )
        # 候选映射属于部署用户上传证据；上方已经固定校验所有者、0600、
        # 单硬链接和候选目录边界。活动映射仍必须由root安装并按默认门禁读取。
        mapping = _load_json(
            uploaded_map,
            policy=FixedFilePolicy.UPLOADED_RELEASE_DEPLOY_0600,
            expected_deploy_uid=self.deploy_uid,
        )
        _require(
            mapping.get("release_id") == candidate.get("release_id")
            and mapping.get("release_manifest_sha256") == _sha256(self.paths.candidate_release),
            "incremental_map_binding_invalid",
        )
        active_images = {item["service"]: item for item in active["images"]}
        active_records = {item["service"]: item for item in active_map["images"]}
        candidate_images = {item["service"]: item for item in candidate.get("images", [])}
        candidate_records = {
            item["service"]: item for item in mapping.get("images", []) if isinstance(item, dict)
        }
        _require(
            set(candidate_images) == EXPECTED_SERVICES
            and set(candidate_records) == EXPECTED_SERVICES,
            "incremental_release_services_invalid",
        )
        for service in EXPECTED_SERVICES - {changed_service}:
            _require(
                candidate_images[service] == active_images[service]
                and candidate_records[service] == active_records[service],
                f"incremental_unchanged_service_drift:{service}",
            )
        changed_image = candidate_images[changed_service]
        changed_record = candidate_records[changed_service]
        _require(
            changed_image != active_images[changed_service]
            and changed_image["source"] != active_images[changed_service]["source"]
            and changed_image["local_tag"] != active_images[changed_service]["local_tag"],
            f"incremental_{changed_service}_not_changed",
        )
        archive = candidate_root / changed_image["archive_name"]
        _require(
            archive.is_file() and not archive.is_symlink(),
            f"incremental_{changed_service}_archive_missing",
        )
        if os.name != "nt":
            info = archive.stat()
            _require(
                info.st_uid == self.deploy_uid
                and stat.S_IMODE(info.st_mode) == 0o600
                and info.st_nlink == 1,
                f"incremental_{changed_service}_archive_permissions_invalid",
            )
        _require(
            archive.stat().st_size == int(changed_record.get("archive_size", -1))
            and _sha256(archive) == changed_record.get("archive_sha256"),
            f"incremental_{changed_service}_archive_digest_invalid",
        )
        self._verify_uploaded_archive(changed_image, changed_record, archive)
        if changed_service == "web":
            self._publish_network_spec(candidate)
        return candidate, mapping

    def _publish_network_spec(self, candidate: dict[str, Any]) -> dict[str, Any]:
        path = (
            self.paths.upload_root / str(candidate.get("release_id", "")) / "publish-network.json"
        )
        value = _load_json(
            path,
            policy=FixedFilePolicy.UPLOADED_RELEASE_DEPLOY_0600,
            expected_deploy_uid=self.deploy_uid,
        )
        _require(value.get("schema_version") == "1.0", "publish_network_schema_invalid")
        _require(
            value.get("network_name") == "smartscan-uat-publish", "publish_network_name_invalid"
        )
        _require(
            value.get("risk_acknowledgement") == "loopback-proxy-has-theoretical-egress",
            "publish_network_risk_ack_missing",
        )
        try:
            subnet = ipaddress.ip_network(str(value.get("subnet", "")), strict=True)
            gateway = ipaddress.ip_address(str(value.get("gateway", "")))
        except ValueError as exc:
            raise ControllerError("publish_network_ipam_invalid") from exc
        _require(
            isinstance(subnet, ipaddress.IPv4Network)
            and subnet.is_private
            and subnet.prefixlen == 28,
            "publish_network_subnet_invalid",
        )
        _require(gateway == subnet.network_address + 1, "publish_network_gateway_invalid")
        confirmation = value.get("confirmation")
        _require(isinstance(confirmation, dict), "publish_network_confirmation_invalid")
        for field in (
            "confirmed_by",
            "confirmed_at",
            "change_record",
            "validation_record",
            "rollback_record",
        ):
            _require(
                isinstance(confirmation.get(field), str) and confirmation[field].strip(),
                f"publish_network_confirmation_missing:{field}",
            )
        return value

    @staticmethod
    def _network_from_ipam(value: Any) -> list[ipaddress.IPv4Network]:
        result: list[ipaddress.IPv4Network] = []
        if not isinstance(value, list):
            return result
        for item in value:
            if not isinstance(item, dict) or not item.get("Subnet"):
                continue
            try:
                network = ipaddress.ip_network(str(item["Subnet"]), strict=False)
            except ValueError:
                continue
            if isinstance(network, ipaddress.IPv4Network):
                result.append(network)
        return result

    def _inspect_publish_network(self, expected: dict[str, Any]) -> bool:
        result = self.runner.run_result(
            [
                "/usr/bin/docker",
                "network",
                "inspect",
                "smartscan-uat-publish",
            ]
        )
        if result.returncode != 0:
            return False
        try:
            values = json.loads(result.stdout)
        except json.JSONDecodeError as exc:
            raise ControllerError("publish_network_inspect_invalid") from exc
        _require(isinstance(values, list) and len(values) == 1, "publish_network_inspect_invalid")
        network = values[0]
        _require(
            network.get("Name") == "smartscan-uat-publish"
            and network.get("Driver") == "bridge"
            and network.get("Scope") == "local"
            and network.get("Internal") is False,
            "publish_network_contract_invalid",
        )
        configs = network.get("IPAM", {}).get("Config", [])
        _require(
            isinstance(configs, list)
            and len(configs) == 1
            and configs[0].get("Subnet") == expected["subnet"]
            and configs[0].get("Gateway") == expected["gateway"]
            and not configs[0].get("IPRange")
            and not configs[0].get("AuxiliaryAddresses"),
            "publish_network_ipam_drift",
        )
        labels = network.get("Labels") or {}
        _require(
            labels.get("com.smartscan.environment") == "uat"
            and labels.get("com.smartscan.managed-by") == "smartscan-uatctl"
            and labels.get("com.smartscan.role") == "loopback-publish",
            "publish_network_labels_invalid",
        )
        return True

    def _ensure_publish_network(self, candidate: dict[str, Any]) -> None:
        expected = self._publish_network_spec(candidate)
        if self._inspect_publish_network(expected):
            return
        proposed = ipaddress.ip_network(expected["subnet"], strict=True)
        network_ids = self.runner.run(["/usr/bin/docker", "network", "ls", "--quiet"]).splitlines()
        for network_id in network_ids:
            raw = self.runner.run(
                [
                    "/usr/bin/docker",
                    "network",
                    "inspect",
                    "--format",
                    "{{json .IPAM.Config}}",
                    network_id,
                ]
            )
            try:
                configs = json.loads(raw)
            except json.JSONDecodeError as exc:
                raise ControllerError("docker_ipam_snapshot_invalid") from exc
            _require(
                not any(proposed.overlaps(item) for item in self._network_from_ipam(configs)),
                "publish_network_docker_overlap",
            )
        for command, reason in (
            (["/usr/sbin/ip", "-j", "-4", "route", "show", "table", "all"], "route"),
            (["/usr/sbin/ip", "-j", "-4", "rule", "show"], "policy"),
            (["/usr/sbin/ip", "-j", "-4", "address", "show"], "interface"),
        ):
            try:
                rows = json.loads(self.runner.run(command))
            except json.JSONDecodeError as exc:
                raise ControllerError(f"publish_network_{reason}_snapshot_invalid") from exc
            _require(isinstance(rows, list), f"publish_network_{reason}_snapshot_invalid")
            for row in rows:
                values = []
                if reason == "route":
                    values.append(row.get("dst"))
                elif reason == "policy":
                    values.extend((row.get("from"), row.get("to")))
                else:
                    values.extend(item.get("local") for item in row.get("addr_info", []))
                for text in values:
                    if not text or text == "default":
                        continue
                    try:
                        current = ipaddress.ip_network(
                            text if "/" in str(text) else f"{text}/32", strict=False
                        )
                    except ValueError:
                        continue
                    if isinstance(current, ipaddress.IPv4Network):
                        _require(
                            not proposed.overlaps(current),
                            f"publish_network_{reason}_overlap",
                        )
        self.runner.run(
            [
                "/usr/bin/docker",
                "network",
                "create",
                "--driver",
                "bridge",
                "--subnet",
                expected["subnet"],
                "--gateway",
                expected["gateway"],
                "--label",
                "com.smartscan.environment=uat",
                "--label",
                "com.smartscan.managed-by=smartscan-uatctl",
                "--label",
                "com.smartscan.role=loopback-publish",
                "smartscan-uat-publish",
            ]
        )
        _require(
            self._inspect_publish_network(expected), "publish_network_create_verification_failed"
        )
        _atomic_json(self.paths.publish_network_evidence, expected)

    @staticmethod
    def _verify_uploaded_archive(
        image: dict[str, Any], record: dict[str, Any], archive: Path
    ) -> None:
        with tarfile.open(archive, "r") as bundle:
            members: dict[str, tarfile.TarInfo] = {}
            for member in bundle.getmembers():
                path = PurePosixPath(member.name)
                _require(
                    not path.is_absolute() and ".." not in path.parts,
                    "archive_member_path_invalid",
                )
                _require(member.isfile(), "archive_special_member_rejected")
                _require(member.name not in members, "archive_duplicate_member")
                members[member.name] = member
            source_digest = str(image["source"]).rsplit("@", 1)[-1]
            platform_digest = str(record.get("platform_manifest", ""))
            config_digest = str(record.get("config_digest", ""))
            layers = record.get("layers")
            _require(
                all(
                    value.startswith("sha256:") and SHA256.fullmatch(value[7:])
                    for value in (source_digest, platform_digest, config_digest)
                ),
                "archive_descriptor_digest_invalid",
            )
            _require(isinstance(layers, list) and layers, "archive_layers_invalid")
            layer_digests = [str(item.get("digest", "")) for item in layers]
            _require(
                all(
                    value.startswith("sha256:") and SHA256.fullmatch(value[7:])
                    for value in layer_digests
                ),
                "archive_layer_digest_invalid",
            )
            _require(
                record.get("archive_format") == "docker-image-archive-v1",
                "archive_format_invalid",
            )
            config_name = f"{config_digest[7:]}.json"
            layer_names = [f"layers/{value[7:]}.tar.gz" for value in layer_digests]
            expected = {
                "manifest.json",
                config_name,
                "smartscan-evidence/source.json",
                "smartscan-evidence/platform-manifest.json",
                *layer_names,
            }
            _require(set(members) == expected, "archive_member_set_invalid")
            docker_manifest = _tar_json_list(
                bundle, members["manifest.json"], "archive_docker_manifest_invalid"
            )
            _require(
                len(docker_manifest) == 1
                and docker_manifest[0].get("Config") == config_name
                and docker_manifest[0].get("RepoTags") == [image["local_tag"]]
                and docker_manifest[0].get("Layers") == layer_names,
                "archive_docker_manifest_unbound",
            )
            source = _tar_json(
                bundle,
                members["smartscan-evidence/source.json"],
                "archive_source_invalid",
            )
            source_stream = bundle.extractfile(members["smartscan-evidence/source.json"])
            _require(source_stream is not None, "archive_source_missing")
            _require(
                _stream_sha256(source_stream) == source_digest[7:],
                "archive_source_digest_invalid",
            )
            source_media_type = str(source.get("mediaType", ""))
            if source_digest != platform_digest:
                _require(source_media_type in INDEX_MEDIA_TYPES, "archive_source_index_required")
                matches = [
                    item
                    for item in source.get("manifests", [])
                    if isinstance(item, dict)
                    and item.get("digest") == platform_digest
                    and item.get("platform", {}).get("os") == "linux"
                    and item.get("platform", {}).get("architecture") == "amd64"
                    and item.get("platform", {}).get("variant") in {None, ""}
                ]
                _require(len(matches) == 1, "archive_source_platform_unbound")
            else:
                _require(
                    source_media_type in MANIFEST_MEDIA_TYPES, "archive_source_manifest_invalid"
                )
            platform = _tar_json(
                bundle,
                members["smartscan-evidence/platform-manifest.json"],
                "archive_platform_manifest_invalid",
            )
            platform_stream = bundle.extractfile(
                members["smartscan-evidence/platform-manifest.json"]
            )
            _require(platform_stream is not None, "archive_platform_manifest_missing")
            _require(
                _stream_sha256(platform_stream) == platform_digest[7:],
                "archive_platform_manifest_digest_invalid",
            )
            _require(
                platform.get("config", {}).get("digest") == config_digest,
                "archive_config_unbound",
            )
            _require(
                [item.get("digest") for item in platform.get("layers", [])] == layer_digests,
                "archive_layers_unbound",
            )
            config = _tar_json(bundle, members[config_name], "archive_config_invalid")
            config_stream = bundle.extractfile(members[config_name])
            _require(config_stream is not None, "archive_config_missing")
            _require(
                _stream_sha256(config_stream) == config_digest[7:],
                "archive_config_digest_invalid",
            )
            _require(
                config.get("os") == "linux" and config.get("architecture") == "amd64",
                "archive_config_platform_invalid",
            )
            _require(
                config.get("rootfs", {}).get("diff_ids")
                == [item.get("diff_id") for item in layers],
                "archive_diff_ids_unbound",
            )
            for item, name in zip(layers, layer_names, strict=True):
                stream = bundle.extractfile(members[name])
                _require(stream is not None, "archive_layer_missing")
                _require(
                    members[name].size == int(item.get("size", -1)),
                    "archive_layer_size_invalid",
                )
                _require(
                    _stream_sha256(stream) == str(item.get("digest"))[7:],
                    "archive_layer_digest_invalid",
                )

    def status(self) -> dict[str, Any]:
        state = self._state()
        return {
            "status": "passed",
            "completed": state.get("completed", []),
            "next_required": self._next_required(state),
            "secrets_included": False,
        }

    @staticmethod
    def _next_required(state: dict[str, Any]) -> str:
        completed = set(state.get("completed", []))
        sequence = (
            "preflight",
            "storage_verified",
            "models_verified",
            "config_verified",
            "release_accepted",
            "images_imported",
            "images_verified",
            "identities_verified",
            "ownership_applied",
            "database_started",
            "database_verified",
            "migrations_completed",
            "core_started",
            "core_verified",
            "ocr_smoke_verified",
            "nginx_staged",
            "nginx_activated",
            "shared_entry_verified",
            "basic_uat_verified",
        )
        return next((item for item in sequence if item not in completed), "complete")

    def preflight(self) -> dict[str, Any]:
        for path in (self.paths.config_root, self.paths.data_root, self.paths.upload_root):
            _require(
                path.is_dir() and not path.is_symlink(), f"fixed_directory_invalid:{path.name}"
            )
        if os.name != "nt":
            upload = self.paths.upload_root.stat()
            _require(
                upload.st_uid == self.deploy_uid and stat.S_IMODE(upload.st_mode) == 0o700,
                "upload_directory_permissions_invalid",
            )
        installed_assets = {
            self.paths.compose_file: FixedFilePolicy.PUBLIC_ROOT_ASSET_0644,
            self.paths.nginx_template: FixedFilePolicy.PUBLIC_ROOT_ASSET_0644,
            self.paths.validator_module: FixedFilePolicy.PUBLIC_ROOT_ASSET_0644,
        }
        for path, policy in installed_assets.items():
            try:
                _verify_fixed_file(
                    path,
                    policy,
                    expected_root_uid=self.root_uid,
                    expected_deploy_uid=self.deploy_uid,
                )
            except ControllerError as exc:
                raise ControllerError(f"installed_asset_invalid:{path.name}:{exc}") from exc
            _require(
                path.name in INSTALLED_ASSET_SHA256,
                f"installed_asset_digest_unpinned:{path.name}",
            )
            expected = INSTALLED_ASSET_SHA256[path.name]
            _require(
                not expected.startswith("REPLACE_"),
                f"installed_asset_digest_unpinned:{path.name}",
            )
            _require(_sha256(path) == expected, f"installed_asset_digest_mismatch:{path.name}")
        networks = self.runner.run(["/usr/bin/docker", "network", "ls", "--format", "{{.Name}}"])
        for name in ("smartscan-uat-data", "smartscan-uat-edge", "smartscan-uat-egress"):
            _require(name in networks.splitlines(), f"fixed_network_missing:{name}")
        return self._record("preflight")

    def verify_storage(self) -> dict[str, Any]:
        self._require_steps("preflight")
        return self._run_native_validation(self.validator.verify_storage, "storage_verified")

    def verify_models(self) -> dict[str, Any]:
        self._require_steps("storage_verified")
        return self._run_native_validation(self.validator.verify_models, "models_verified")

    def verify_config(self) -> dict[str, Any]:
        self._require_steps("models_verified")
        return self._run_native_validation(self.validator.verify_config, "config_verified")

    def accept_release(self) -> dict[str, Any]:
        self._require_steps("preflight", "storage_verified", "models_verified", "config_verified")
        if self._completed("release_accepted"):
            state = self._state()
            pending = state.get("pending_release_update")
            release, _mapping = self._candidate_release()
            if isinstance(pending, dict) and pending.get("release_id") == release.get("release_id"):
                _require(
                    isinstance(pending, dict)
                    and pending.get("status") in {"accepted", "verified", "activated"},
                    "incremental_release_state_invalid",
                )
                return self.status()
            if pending:
                _require(
                    isinstance(pending, dict) and pending.get("status") == "activated",
                    "incremental_release_update_already_pending",
                )
            self._require_steps("migrations_completed")
            changed_services = release["changed_services"]
            if changed_services == ["worker"]:
                _require(not self._completed("core_started"), "incremental_core_already_started")
            else:
                checkpoint = state.get("core_stop_checkpoint")
                stopped_checkpoint = (
                    isinstance(checkpoint, dict)
                    and checkpoint.get("status") == "passed"
                    and checkpoint.get("resume_required") == "core_started"
                    and not self._completed("core_started")
                )
                live_verified_checkpoint = (
                    self._completed("core_started")
                    and self._completed("core_verified")
                    and (
                        not self._completed("nginx_activated")
                        or self._completed("shared_entry_verified")
                    )
                )
                _require(
                    (self._completed("core_started") and not self._completed("core_verified"))
                    or stopped_checkpoint
                    or live_verified_checkpoint,
                    "web_update_checkpoint_invalid",
                )
            state["pending_release_update"] = {
                "status": "accepted",
                "release_id": release["release_id"],
                "manifest_sha256": _sha256(self.paths.candidate_release),
                "map_sha256": _sha256(
                    self.paths.upload_root / release["release_id"] / "release-map.json"
                ),
                "changed_services": changed_services,
                "checkpoint": (
                    "live_verified"
                    if changed_services == ["web"] and live_verified_checkpoint
                    else "stopped"
                    if changed_services == ["web"] and stopped_checkpoint
                    else "pre_core_verified"
                ),
                "secrets_included": False,
            }
            state["history"] = [
                *state.get("history", []),
                {
                    "step": "incremental_release_accepted",
                    "recorded_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                },
            ][-100:]
            _atomic_json(self.paths.state_file, state)
            return {
                "status": "passed",
                "step": "incremental_release_accepted",
                "release_id": release["release_id"],
                "secrets_included": False,
            }
        release, _mapping = self._fixed_release(uploaded=True)
        for name in ("release-manifest.json", "release-map.json"):
            source = self.paths.upload_root / name
            destination = self.paths.config_root / name
            _require(
                not destination.exists() and not destination.is_symlink(), "accepted_release_exists"
            )
            temporary = destination.with_suffix(".tmp")
            shutil.copyfile(source, temporary)
            os.chmod(temporary, 0o600)
            os.replace(temporary, destination)
        return self._record(
            "release_accepted",
            {
                "release_id": release.get("release_id"),
                "map_sha256": _sha256(self.paths.installed_map),
            },
        )

    def _compose(self, *arguments: str) -> str:
        return self.runner.run(self._compose_command(*arguments))

    def _compose_command(self, *arguments: str) -> list[str]:
        return [
            "/usr/bin/docker",
            "compose",
            "--project-name",
            PROJECT,
            "--env-file",
            str(self.paths.deploy_env),
            "--env-file",
            str(self.paths.local_images_env),
            "-f",
            str(self.paths.compose_file),
            *arguments,
        ]

    @staticmethod
    def _migration_failure_summary(result: CommandResult) -> tuple[str, str]:
        """从内存中的有限输出提取白名单错误类别，不返回原始文本。"""

        combined = f"{result.stdout[-32768:]}\n{result.stderr[-32768:]}"
        exception_type = "UnknownError"
        allowed_types = (
            "ModuleNotFoundError",
            "ImportError",
            "PermissionError",
            "OSError",
            "OperationalError",
            "ProgrammingError",
            "IntegrityError",
            "CommandError",
            "ResolutionError",
            "RuntimeError",
        )
        for candidate in allowed_types:
            if re.search(rf"(?:^|[.: ]){re.escape(candidate)}(?:$|[: ])", combined, re.MULTILINE):
                exception_type = candidate
                break
        lowered = combined.casefold()
        if "read-only file system" in lowered:
            reason = "migration_storage_read_only"
        elif "modulenotfounderror" in lowered or "importerror" in lowered:
            reason = "migration_module_import_failed"
        elif any(
            marker in lowered
            for marker in ("connection refused", "could not connect", "operationalerror")
        ):
            reason = "migration_database_unavailable"
        elif any(
            marker in lowered
            for marker in (
                "can't locate revision",
                "resolutionerror",
                "alembic.util.exc.commanderror",
            )
        ):
            reason = "migration_revision_error"
        else:
            reason = "migration_process_failed"
        return reason, exception_type

    def _record_migration_failure(self, result: CommandResult) -> tuple[str, str]:
        reason, exception_type = self._migration_failure_summary(result)
        _atomic_json(
            self.paths.migration_failure,
            {
                "schema_version": "1.0",
                "status": "failed",
                "reason_code": reason,
                "exception_type": exception_type,
                "exit_code": max(1, min(int(result.returncode), 255)),
                "target_revision": MIGRATION_TARGET,
                "captured_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "raw_output_retained": False,
                "secrets_included": False,
            },
        )
        return reason, exception_type

    @staticmethod
    def _expected_runtime_descriptor(record: dict[str, Any], archive: Path) -> tuple[str, int]:
        """重算 Docker load 在 containerd image store 中生成的 schema2 manifest。"""

        config_digest = _normalize_sha256(
            record.get("config_digest"), "runtime_config_digest_invalid"
        )
        layers = record.get("layers")
        _require(isinstance(layers, list) and layers, "runtime_layers_invalid")
        with tarfile.open(archive, "r") as bundle:
            config_name = f"{config_digest[7:]}.json"
            try:
                config_size = bundle.getmember(config_name).size
            except KeyError as exc:
                raise ControllerError("runtime_archive_config_missing") from exc
        document = {
            "schemaVersion": 2,
            "mediaType": "application/vnd.docker.distribution.manifest.v2+json",
            "config": {
                "mediaType": "application/vnd.docker.container.image.v1+json",
                "digest": config_digest,
                "size": config_size,
            },
            "layers": [
                {
                    "mediaType": "application/vnd.docker.image.rootfs.diff.tar.gzip",
                    "digest": _normalize_sha256(item.get("digest"), "runtime_layer_digest_invalid"),
                    "size": int(item.get("size", -1)),
                }
                for item in layers
                if isinstance(item, dict)
            ],
        }
        _require(len(document["layers"]) == len(layers), "runtime_layers_invalid")
        _require(
            all(item["size"] >= 0 for item in document["layers"]),
            "runtime_layer_size_invalid",
        )
        raw = json.dumps(document, separators=(",", ":")).encode("utf-8")
        return f"sha256:{hashlib.sha256(raw).hexdigest()}", len(raw)

    def _inspect_runtime_image(
        self,
        image: dict[str, Any],
        record: dict[str, Any],
        archive: Path | None = None,
    ) -> RuntimeImageIdentity:
        service, tag = str(image["service"]), str(image["local_tag"])

        def field(template: str) -> str:
            return self.runner.run(
                ["/usr/bin/docker", "image", "inspect", "--format", template, tag]
            )

        runtime_image_id = _normalize_sha256(
            field("{{.Id}}"), f"runtime_image_id_invalid:{service}"
        )
        repo_tags = _json_command_output(
            field("{{json .RepoTags}}"), f"runtime_repo_tags_invalid:{service}"
        )
        _require(
            isinstance(repo_tags, list)
            and all(isinstance(item, str) for item in repo_tags)
            and [item for item in repo_tags if item.startswith("smartscan-uat-")] == [tag],
            f"runtime_local_tag_not_unique:{service}",
        )
        repo_digests_value = _json_command_output(
            field("{{json .RepoDigests}}"), f"runtime_repo_digests_invalid:{service}"
        )
        _require(
            repo_digests_value is None
            or (
                isinstance(repo_digests_value, list)
                and all(isinstance(item, str) for item in repo_digests_value)
            ),
            f"runtime_repo_digests_invalid:{service}",
        )
        repo_digests = tuple(repo_digests_value or [])
        _require(field("{{.Os}}") == "linux", f"runtime_os_invalid:{service}")
        _require(field("{{.Architecture}}") == "amd64", f"runtime_architecture_invalid:{service}")
        config_user = _json_command_output(
            field("{{json .Config.User}}"), f"runtime_config_user_invalid:{service}"
        )
        _require(
            isinstance(config_user, str) and config_user == str(record.get("config_user", "")),
            f"runtime_config_user_mismatch:{service}",
        )
        revision = field(
            '{{with .Config.Labels}}{{index . "org.opencontainers.image.revision"}}{{end}}'
        )
        version = field(
            '{{with .Config.Labels}}{{index . "org.opencontainers.image.version"}}{{end}}'
        )
        _require(
            revision == str(record.get("revision", "")), f"runtime_revision_mismatch:{service}"
        )
        _require(version == str(record.get("version", "")), f"runtime_version_mismatch:{service}")
        rootfs_value = _json_command_output(
            field("{{json .RootFS.Layers}}"), f"runtime_rootfs_invalid:{service}"
        )
        _require(isinstance(rootfs_value, list), f"runtime_rootfs_invalid:{service}")
        rootfs_diff_ids = tuple(
            _normalize_sha256(value, f"runtime_diff_id_invalid:{service}") for value in rootfs_value
        )
        expected_diff_ids = tuple(
            _normalize_sha256(item.get("diff_id"), "release_diff_id_invalid")
            for item in record.get("layers", [])
            if isinstance(item, dict)
        )
        _require(
            rootfs_diff_ids == expected_diff_ids and len(rootfs_diff_ids) > 0,
            f"runtime_rootfs_mismatch:{service}",
        )

        config_digest = _normalize_sha256(
            record.get("config_digest"), "release_config_digest_invalid"
        )
        descriptor_output = self.runner.run(
            [
                "/usr/bin/docker",
                "image",
                "inspect",
                "--format",
                "{{json .Descriptor}}",
                tag,
            ],
            check=False,
        )
        descriptor_value = (
            _json_command_output(descriptor_output, f"runtime_descriptor_invalid:{service}")
            if descriptor_output
            else None
        )
        if runtime_image_id == config_digest:
            # 传统 image store 以配置摘要作为 Image ID；Descriptor 可能为空。
            descriptor_digest = config_digest
            descriptor_size = 0
            identity_kind = "legacy_config_digest"
            if descriptor_value is not None:
                _require(
                    isinstance(descriptor_value, dict), f"runtime_descriptor_invalid:{service}"
                )
        else:
            _require(isinstance(descriptor_value, dict), f"runtime_descriptor_required:{service}")
            expected_digest, expected_size = self._expected_runtime_descriptor(
                record, archive or self.paths.upload_root / str(image["archive_name"])
            )
            descriptor_digest = _normalize_sha256(
                descriptor_value.get("digest"), f"runtime_descriptor_digest_invalid:{service}"
            )
            descriptor_size = descriptor_value.get("size")
            _require(
                descriptor_value.get("mediaType")
                == "application/vnd.docker.distribution.manifest.v2+json",
                f"runtime_descriptor_media_type_invalid:{service}",
            )
            _require(
                descriptor_digest == runtime_image_id == expected_digest,
                f"runtime_descriptor_digest_mismatch:{service}",
            )
            _require(
                isinstance(descriptor_size, int) and descriptor_size == expected_size,
                f"runtime_descriptor_size_mismatch:{service}",
            )
            identity_kind = "containerd_schema2_descriptor"
        return RuntimeImageIdentity(
            runtime_image_id=runtime_image_id,
            runtime_descriptor_digest=descriptor_digest,
            runtime_descriptor_size=descriptor_size,
            runtime_identity_kind=identity_kind,
            repo_digests=repo_digests,
            rootfs_diff_ids=rootfs_diff_ids,
        )

    def import_images(self) -> dict[str, Any]:
        self._require_steps("release_accepted")
        release, mapping = self._fixed_release()
        by_service = {item["service"]: item for item in mapping["images"]}
        identities: dict[str, Any] = {}
        for image in release["images"]:
            service, tag = image["service"], image["local_tag"]
            archive = self._archive_path(release, image)
            current = self.runner.run(
                ["/usr/bin/docker", "image", "inspect", "--format", "{{.Id}}", tag], check=False
            )
            if not current:
                self.runner.run(
                    [
                        "/usr/bin/docker",
                        "load",
                        "--input",
                        str(archive),
                    ]
                )
            identity = self._inspect_runtime_image(image, by_service[service], archive)
            identities[service] = identity.evidence()
        return self._record("images_imported", {"runtime_identities": identities})

    def verify_images(self) -> dict[str, Any]:
        self._require_steps("images_imported")
        release, mapping = self._fixed_release()
        by_service = {item["service"]: item for item in mapping["images"]}
        lines: list[str] = []
        identities: dict[str, Any] = {}
        for image in release["images"]:
            service, tag, runtime_key = image["service"], image["local_tag"], image["runtime_key"]
            identity = self._inspect_runtime_image(
                image, by_service[service], self._archive_path(release, image)
            )
            identities[service] = identity.evidence()
            lines.append(f"{runtime_key}={tag}")
        _atomic_text(self.paths.local_images_env, "\n".join(lines) + "\n")
        # AI Profile 在基础 UAT 中保持关闭，但离线发布映射必须覆盖已接受的六个镜像。
        # 显式包含固定 Profile 只解析配置，不会创建或启动 AI 容器。
        config = self._compose("--profile", "ai", "config", "--images")
        _require(
            all(image["local_tag"] in config.splitlines() for image in release["images"]),
            "compose_offline_mapping_invalid",
        )
        return self._record("images_verified", {"runtime_identities": identities})

    def _probe(self, service: str, tag: str, selector: str) -> int:
        output = self.runner.run(
            [
                "/usr/bin/docker",
                "run",
                "--rm",
                "--name",
                f"smartscan-uat-identity-{service}-{selector}",
                "--network",
                "none",
                "--read-only",
                "--cap-drop",
                "ALL",
                "--security-opt",
                "no-new-privileges:true",
                "--cpus",
                "0.10",
                "--memory",
                "32m",
                "--pids-limit",
                "16",
                "--entrypoint",
                "/usr/bin/id",
                tag,
                f"-{selector}",
            ]
        )
        _require(output.isdigit(), f"identity_probe_invalid:{service}:{selector}")
        return int(output)

    def probe_identities(self) -> dict[str, Any]:
        self._require_steps("images_verified")
        if self._completed("identities_verified"):
            document = _load_json(
                self.paths.image_identities,
                policy=FixedFilePolicy.INTERNAL_STATE_ROOT_0600,
                expected_root_uid=self.root_uid,
            )
            _require(
                document.get("schema_version") == "1.1" and document.get("platform") == PLATFORM,
                "identity_evidence_changed",
            )
            return self._record("identities_verified")
        release, mapping = self._fixed_release()
        by_service = {item["service"]: item for item in mapping["images"]}
        images: dict[str, Any] = {}
        for image in release["images"]:
            service, record = image["service"], by_service[image["service"]]
            runtime_identity = self._inspect_runtime_image(
                image, record, self._archive_path(release, image)
            )
            user = str(record.get("config_user", ""))
            match = re.fullmatch(r"([0-9]+):([0-9]+)", user)
            if match:
                uid, gid, method = int(match.group(1)), int(match.group(2)), "static_config_user"
            else:
                uid = self._probe(service, image["local_tag"], "u")
                gid = self._probe(service, image["local_tag"], "g")
                method = "networkless_controlled_probe"
            images[image["deploy_key"]] = {
                "reference": image["source"],
                "repo_digest_verified": False,
                "source_digest_verified": True,
                "offline_mapping_verified": True,
                "source_digest": image["source"],
                "platform_manifest": record["platform_manifest"],
                "config_digest": record["config_digest"],
                "layer_digests": [item["digest"] for item in record["layers"]],
                "rootfs_diff_ids": [item["diff_id"] for item in record["layers"]],
                "local_tag": image["local_tag"],
                "archive_sha256": record["archive_sha256"],
                **runtime_identity.evidence(),
                "config_user": user,
                "runtime_uid": uid,
                "runtime_gid": gid,
                "identity_method": method,
            }
        document = {
            "schema_version": "1.1",
            "captured_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "platform": PLATFORM,
            "images": images,
            "secrets_included": False,
        }
        _atomic_json(self.paths.image_identities, document)
        return self._record("identities_verified")

    def apply_ownership(self) -> dict[str, Any]:
        self._require_steps("identities_verified")
        document = _load_json(
            self.paths.image_identities,
            policy=FixedFilePolicy.INTERNAL_STATE_ROOT_0600,
            expected_root_uid=self.root_uid,
        )
        _require(document.get("schema_version") == "1.1", "identity_schema_invalid")
        _require(document.get("platform") == PLATFORM, "identity_platform_invalid")
        images = document.get("images")
        release, mapping = self._fixed_release()
        by_service = {item["service"]: item for item in mapping["images"]}
        _require(isinstance(images, dict), "identity_images_invalid")
        identities: dict[str, tuple[int, int]] = {}
        for image in release["images"]:
            key, service = image["deploy_key"], image["service"]
            record = images.get(key)
            expected = by_service[service]
            runtime_identity = self._inspect_runtime_image(
                image, expected, self._archive_path(release, image)
            )
            valid_mapping = (
                isinstance(record, dict)
                and record.get("reference") == image["source"]
                and record.get("repo_digest_verified") is False
                and record.get("source_digest_verified") is True
                and record.get("offline_mapping_verified") is True
                and record.get("archive_sha256") == expected["archive_sha256"]
                and record.get("platform_manifest") == expected["platform_manifest"]
                and record.get("config_digest") == expected["config_digest"]
                and record.get("layer_digests") == [item["digest"] for item in expected["layers"]]
                and record.get("rootfs_diff_ids")
                == [item["diff_id"] for item in expected["layers"]]
                and record.get("runtime_image_id") == runtime_identity.runtime_image_id
                and record.get("runtime_descriptor_digest")
                == runtime_identity.runtime_descriptor_digest
                and record.get("runtime_descriptor_size")
                == runtime_identity.runtime_descriptor_size
                and record.get("runtime_identity_kind") == runtime_identity.runtime_identity_kind
                and record.get("repo_digests") == list(runtime_identity.repo_digests)
                and record.get("local_tag") == image["local_tag"]
            )
            _require(valid_mapping, f"identity_mapping_invalid:{service}")
            uid, gid = record.get("runtime_uid"), record.get("runtime_gid")
            _require(
                isinstance(uid, int) and isinstance(gid, int) and uid >= 0 and gid >= 0,
                f"identity_uid_gid_invalid:{service}",
            )
            identities[key] = (uid, gid)
        _require(
            identities["SMARTSCAN_UAT_POSTGRES_IMAGE"] == (70, 70),
            "postgres_identity_must_be_70_70",
        )
        _require(
            identities["SMARTSCAN_UAT_API_IMAGE"] == identities["SMARTSCAN_UAT_WORKER_IMAGE"],
            "api_worker_identity_mismatch",
        )
        postgres = self.paths.data_root / "postgres"
        data = self.paths.data_root / "data"
        models = self.paths.data_root / "models" / "ocr"
        targets = {
            postgres: (*identities["SMARTSCAN_UAT_POSTGRES_IMAGE"], 0o700),
            data: (*identities["SMARTSCAN_UAT_API_IMAGE"], 0o750),
            models: (self.root_uid, self.root_uid, 0o755),
        }
        for path in targets:
            _require(
                path.is_dir() and not path.is_symlink(), f"ownership_target_invalid:{path.name}"
            )
        if self._completed("ownership_applied"):
            for path, (uid, gid, mode) in targets.items():
                info = path.stat()
                _require(
                    (info.st_uid, info.st_gid, stat.S_IMODE(info.st_mode)) == (uid, gid, mode),
                    f"ownership_state_changed:{path.name}",
                )
            return self._record("ownership_applied")
        _require(not any(postgres.iterdir()), "postgres_directory_not_empty")
        _require(not any(data.iterdir()), "data_directory_not_empty")
        for path, (uid, gid, mode) in targets.items():
            os.chown(path, uid, gid)
            os.chmod(path, mode)
            info = path.stat()
            _require(
                (info.st_uid, info.st_gid, stat.S_IMODE(info.st_mode)) == (uid, gid, mode),
                f"ownership_verification_failed:{path.name}",
            )
        return self._record("ownership_applied")

    def _verify_incremental_data_ownership(self) -> None:
        info = (self.paths.data_root / "data").stat()
        _require(
            (info.st_uid, info.st_gid, stat.S_IMODE(info.st_mode)) == (10001, 10001, 0o750),
            "incremental_data_ownership_changed",
        )

    def _save_one_step_rollback(self, backup_pairs: tuple[tuple[Path, Path], ...]) -> None:
        """原子保存当前活动发布，固定只保留最近一次可验证回滚证据。"""

        for source, backup in backup_pairs:
            _verify_fixed_file(
                source,
                FixedFilePolicy.INTERNAL_STATE_ROOT_0600,
                expected_root_uid=self.root_uid,
            )
            if backup.exists() or backup.is_symlink():
                _verify_fixed_file(
                    backup,
                    FixedFilePolicy.INTERNAL_STATE_ROOT_0600,
                    expected_root_uid=self.root_uid,
                )
            temporary = backup.with_name(f".{backup.name}.next.tmp")
            _require(
                not temporary.exists() and not temporary.is_symlink(),
                f"incremental_backup_temp_exists:{backup.name}",
            )
            shutil.copyfile(source, temporary)
            if hasattr(os, "chown"):
                os.chown(temporary, self.root_uid, self.root_uid)
            os.chmod(temporary, 0o600)
            os.replace(temporary, backup)

    def _activate_pending_worker_release(self) -> dict[str, Any]:
        """验证并原子切换单Worker候选；失败时保留旧发布为活动发布。"""

        state = self._state()
        pending = state.get("pending_release_update")
        _require(
            isinstance(pending, dict) and pending.get("status") in {"accepted", "verified"},
            "incremental_release_not_accepted",
        )
        _require(not self._completed("core_started"), "incremental_core_already_started")
        candidate, mapping = self._candidate_release()
        _require(
            pending.get("release_id") == candidate.get("release_id")
            and pending.get("manifest_sha256") == _sha256(self.paths.candidate_release),
            "incremental_release_state_mismatch",
        )
        worker = next(item for item in candidate["images"] if item["service"] == "worker")
        worker_record = next(item for item in mapping["images"] if item["service"] == "worker")
        archive = self._archive_path(candidate, worker)
        current = self.runner.run(
            [
                "/usr/bin/docker",
                "image",
                "inspect",
                "--format",
                "{{.Id}}",
                worker["local_tag"],
            ],
            check=False,
        )
        if not current:
            self.runner.run(["/usr/bin/docker", "load", "--input", str(archive)])
        runtime_identity = self._inspect_runtime_image(worker, worker_record, archive)
        user = str(worker_record.get("config_user", ""))
        match = re.fullmatch(r"([0-9]+):([0-9]+)", user)
        if match:
            uid, gid, method = int(match.group(1)), int(match.group(2)), "static_config_user"
        else:
            uid = self._probe("worker-update", worker["local_tag"], "u")
            gid = self._probe("worker-update", worker["local_tag"], "g")
            method = "networkless_controlled_probe"
        _require((uid, gid) == (10001, 10001), "incremental_worker_identity_changed")
        identities = _load_json(
            self.paths.image_identities,
            policy=FixedFilePolicy.INTERNAL_STATE_ROOT_0600,
            expected_root_uid=self.root_uid,
        )
        images = identities.get("images")
        _require(isinstance(images, dict), "identity_images_invalid")
        old_worker = images.get("SMARTSCAN_UAT_WORKER_IMAGE")
        _require(
            isinstance(old_worker, dict)
            and (old_worker.get("runtime_uid"), old_worker.get("runtime_gid")) == (10001, 10001),
            "previous_worker_identity_invalid",
        )
        self._verify_incremental_data_ownership()
        images["SMARTSCAN_UAT_WORKER_IMAGE"] = {
            "reference": worker["source"],
            "repo_digest_verified": False,
            "source_digest_verified": True,
            "offline_mapping_verified": True,
            "source_digest": worker["source"],
            "platform_manifest": worker_record["platform_manifest"],
            "config_digest": worker_record["config_digest"],
            "layer_digests": [item["digest"] for item in worker_record["layers"]],
            "rootfs_diff_ids": [item["diff_id"] for item in worker_record["layers"]],
            "local_tag": worker["local_tag"],
            "archive_sha256": worker_record["archive_sha256"],
            **runtime_identity.evidence(),
            "config_user": user,
            "runtime_uid": uid,
            "runtime_gid": gid,
            "identity_method": method,
        }
        lines = [f"{item['runtime_key']}={item['local_tag']}" for item in candidate["images"]]

        backup_pairs = (
            (self.paths.installed_release, self.paths.previous_release),
            (self.paths.installed_map, self.paths.previous_map),
            (self.paths.local_images_env, self.paths.previous_local_images),
            (self.paths.image_identities, self.paths.previous_identities),
        )
        self._save_one_step_rollback(backup_pairs)
        pending["status"] = "verified"
        pending["worker_runtime_id"] = runtime_identity.runtime_image_id
        pending["worker_uid"] = uid
        pending["worker_gid"] = gid
        _atomic_json(self.paths.state_file, state)

        candidate_map = self.paths.upload_root / candidate["release_id"] / "release-map.json"
        try:
            _atomic_text(
                self.paths.installed_release,
                self.paths.candidate_release.read_text(encoding="utf-8"),
            )
            _atomic_text(
                self.paths.installed_map,
                candidate_map.read_text(encoding="utf-8"),
            )
            _atomic_text(self.paths.local_images_env, "\n".join(lines) + "\n")
            _atomic_json(self.paths.image_identities, identities)
            active_release, active_map = self._fixed_release()
            _require(
                active_release == candidate and active_map == mapping,
                "incremental_activation_verification_failed",
            )
            self._inspect_runtime_image(worker, worker_record, archive)
            state = self._state()
            state["pending_release_update"]["status"] = "activated"
            state["pending_release_update"]["activated_at"] = time.strftime(
                "%Y-%m-%dT%H:%M:%SZ", time.gmtime()
            )
            state["history"] = [
                *state.get("history", []),
                {
                    "step": "incremental_worker_release_activated",
                    "recorded_at": state["pending_release_update"]["activated_at"],
                },
            ][-100:]
            _atomic_json(self.paths.state_file, state)
        except (ControllerError, OSError, UnicodeError):
            for active, backup in backup_pairs:
                shutil.copyfile(backup, active)
                if hasattr(os, "chown"):
                    os.chown(active, self.root_uid, self.root_uid)
                os.chmod(active, 0o600)
            raise ControllerError("incremental_activation_rolled_back") from None
        return {
            "status": "passed",
            "step": "incremental_worker_release_activated",
            "secrets_included": False,
        }

    @staticmethod
    def _invalidate_web_entry_evidence(state: dict[str, Any], recorded_at: str) -> None:
        """Web字节变化后使入口和人工UAT证据失效，保留Nginx与核心状态。"""

        invalidated = {"shared_entry_verified", "basic_uat_verified"}
        completed = state.get("completed", [])
        _require(isinstance(completed, list), "state_completed_invalid")
        state["completed"] = [item for item in completed if item not in invalidated]
        evidence = state.get("evidence")
        if isinstance(evidence, dict):
            for name in invalidated:
                evidence.pop(name, None)
        state["history"] = [
            *state.get("history", []),
            {
                "step": "web_entry_evidence_invalidated",
                "recorded_at": recorded_at,
                "reason": "active_web_release_changed",
            },
        ][-100:]

    def _activate_pending_web_release(self) -> dict[str, Any]:
        """验证Web增量；运行中热切换，或在安全停机断点暂存后恢复。"""

        state = self._state()
        pending = state.get("pending_release_update")
        _require(
            isinstance(pending, dict)
            and pending.get("status") in {"accepted", "verified"}
            and pending.get("changed_services") == ["web"],
            "incremental_web_release_not_accepted",
        )
        checkpoint = state.get("core_stop_checkpoint")
        stopped_checkpoint = (
            isinstance(checkpoint, dict)
            and checkpoint.get("status") == "passed"
            and checkpoint.get("resume_required") == "core_started"
            and not self._completed("core_started")
        )
        live_verified_checkpoint = (
            self._completed("core_started")
            and self._completed("core_verified")
            and (not self._completed("nginx_activated") or self._completed("shared_entry_verified"))
        )
        _require(
            (self._completed("core_started") and not self._completed("core_verified"))
            or stopped_checkpoint
            or live_verified_checkpoint,
            "web_update_checkpoint_invalid",
        )
        candidate, mapping = self._candidate_release()
        _require(
            pending.get("release_id") == candidate.get("release_id")
            and pending.get("manifest_sha256") == _sha256(self.paths.candidate_release),
            "incremental_release_state_mismatch",
        )
        web = next(item for item in candidate["images"] if item["service"] == "web")
        web_record = next(item for item in mapping["images"] if item["service"] == "web")
        archive = self._archive_path(candidate, web)
        current = self.runner.run(
            ["/usr/bin/docker", "image", "inspect", "--format", "{{.Id}}", web["local_tag"]],
            check=False,
        )
        if not current:
            self.runner.run(["/usr/bin/docker", "load", "--input", str(archive)])
        runtime_identity = self._inspect_runtime_image(web, web_record, archive)
        user = str(web_record.get("config_user", ""))
        match = re.fullmatch(r"([0-9]+):([0-9]+)", user)
        if match:
            uid, gid, method = int(match.group(1)), int(match.group(2)), "static_config_user"
        else:
            uid = self._probe("web-update", web["local_tag"], "u")
            gid = self._probe("web-update", web["local_tag"], "g")
            method = "networkless_controlled_probe"
        identities = _load_json(
            self.paths.image_identities,
            policy=FixedFilePolicy.INTERNAL_STATE_ROOT_0600,
            expected_root_uid=self.root_uid,
        )
        images = identities.get("images")
        _require(isinstance(images, dict), "identity_images_invalid")
        _require(
            isinstance(images.get("SMARTSCAN_UAT_WEB_IMAGE"), dict),
            "previous_web_identity_invalid",
        )
        images["SMARTSCAN_UAT_WEB_IMAGE"] = {
            "reference": web["source"],
            "repo_digest_verified": False,
            "source_digest_verified": True,
            "offline_mapping_verified": True,
            "source_digest": web["source"],
            "platform_manifest": web_record["platform_manifest"],
            "config_digest": web_record["config_digest"],
            "layer_digests": [item["digest"] for item in web_record["layers"]],
            "rootfs_diff_ids": [item["diff_id"] for item in web_record["layers"]],
            "local_tag": web["local_tag"],
            "archive_sha256": web_record["archive_sha256"],
            **runtime_identity.evidence(),
            "config_user": user,
            "runtime_uid": uid,
            "runtime_gid": gid,
            "identity_method": method,
        }
        self._ensure_publish_network(candidate)
        lines = [f"{item['runtime_key']}={item['local_tag']}" for item in candidate["images"]]
        backup_pairs = (
            (self.paths.installed_release, self.paths.previous_web_release),
            (self.paths.installed_map, self.paths.previous_web_map),
            (self.paths.local_images_env, self.paths.previous_web_local_images),
            (self.paths.image_identities, self.paths.previous_web_identities),
        )
        self._save_one_step_rollback(backup_pairs)
        unchanged_ids = (
            {
                service: self._compose("ps", "-q", service).strip()
                for service in ("postgres", "api", "worker-cpu-1", "worker-cpu-2")
            }
            if not stopped_checkpoint
            else {"postgres": self._compose("ps", "-q", "postgres").strip()}
        )
        _require(unchanged_ids.get("postgres"), "postgres_runtime_missing")
        pending["status"] = "verified"
        pending["web_runtime_id"] = runtime_identity.runtime_image_id
        pending["web_uid"] = uid
        pending["web_gid"] = gid
        pending["web_identity"] = images["SMARTSCAN_UAT_WEB_IMAGE"]
        _atomic_json(self.paths.state_file, state)
        candidate_map = self.paths.upload_root / candidate["release_id"] / "release-map.json"
        if stopped_checkpoint:
            # 停机恢复路径只暂存Compose运行引用；活动发布、映射和身份在核心
            # 完整健康后才提交。失败时旧活动证据与一键回滚槽保持原样。
            _atomic_text(self.paths.local_images_env, "\n".join(lines) + "\n")
            state = self._state()
            state["pending_release_update"]["status"] = "staged_from_stop"
            state["pending_release_update"]["staged_at"] = time.strftime(
                "%Y-%m-%dT%H:%M:%SZ", time.gmtime()
            )
            _atomic_json(self.paths.state_file, state)
            return {
                "status": "passed",
                "step": "incremental_web_release_staged_from_stop",
                "secrets_included": False,
            }
        try:
            # 先只切换Compose运行引用并验证新Web/代理；活动发布映射仍保持
            # 旧值。全部运行门禁通过后才原子写入活动清单和身份。
            _atomic_text(self.paths.local_images_env, "\n".join(lines) + "\n")
            self._compose(
                "up",
                "-d",
                "--no-deps",
                "--force-recreate",
                "nginx",
                "loopback-proxy",
            )
            for service, expected_id in unchanged_ids.items():
                _require(
                    expected_id and self._compose("ps", "-q", service).strip() == expected_id,
                    f"unchanged_core_recreated:{service}",
                )
            self._wait_core_health()
            _atomic_text(
                self.paths.installed_release,
                self.paths.candidate_release.read_text(encoding="utf-8"),
            )
            _atomic_text(self.paths.installed_map, candidate_map.read_text(encoding="utf-8"))
            _atomic_json(self.paths.image_identities, identities)
            active_release, active_map = self._fixed_release()
            _require(
                active_release == candidate and active_map == mapping,
                "incremental_activation_verification_failed",
            )
            state = self._state()
            state["pending_release_update"]["status"] = "activated"
            activated_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            state["pending_release_update"]["activated_at"] = activated_at
            state["history"] = [
                *state.get("history", []),
                {
                    "step": "incremental_web_release_activated",
                    "recorded_at": activated_at,
                },
            ][-100:]
            self._invalidate_web_entry_evidence(state, activated_at)
            _atomic_json(self.paths.state_file, state)
        except (ControllerError, OSError, UnicodeError):
            for active, backup in backup_pairs:
                shutil.copyfile(backup, active)
                if hasattr(os, "chown"):
                    os.chown(active, self.root_uid, self.root_uid)
                os.chmod(active, 0o600)
            # 失败时只恢复旧Web；数据库、API和Worker保持原容器不动。
            self.runner.run_result(self._compose_command("stop", "loopback-proxy"))
            self.runner.run_result(
                self._compose_command("up", "-d", "--no-deps", "--force-recreate", "nginx")
            )
            raise ControllerError("incremental_web_activation_rolled_back") from None
        return {
            "status": "passed",
            "step": "incremental_web_release_activated",
            "secrets_included": False,
        }

    def _finalize_stopped_web_release(self) -> None:
        """核心健康后提交停机恢复路径中已验证的Web候选。"""

        state = self._state()
        pending = state.get("pending_release_update")
        checkpoint = state.get("core_stop_checkpoint")
        _require(
            isinstance(pending, dict)
            and pending.get("status") == "staged_from_stop"
            and pending.get("changed_services") == ["web"],
            "stopped_web_release_not_staged",
        )
        _require(
            isinstance(checkpoint, dict) and checkpoint.get("status") == "passed",
            "core_stop_checkpoint_missing",
        )
        candidate, _mapping = self._candidate_release()
        _require(
            pending.get("release_id") == candidate.get("release_id")
            and pending.get("manifest_sha256") == _sha256(self.paths.candidate_release),
            "incremental_release_state_mismatch",
        )
        identities = _load_json(
            self.paths.image_identities,
            policy=FixedFilePolicy.INTERNAL_STATE_ROOT_0600,
            expected_root_uid=self.root_uid,
        )
        images = identities.get("images")
        web_identity = pending.get("web_identity")
        _require(
            isinstance(images, dict) and isinstance(web_identity, dict),
            "staged_web_identity_invalid",
        )
        images["SMARTSCAN_UAT_WEB_IMAGE"] = web_identity
        candidate_map = self.paths.upload_root / candidate["release_id"] / "release-map.json"
        _atomic_text(
            self.paths.installed_release,
            self.paths.candidate_release.read_text(encoding="utf-8"),
        )
        _atomic_text(self.paths.installed_map, candidate_map.read_text(encoding="utf-8"))
        _atomic_json(self.paths.image_identities, identities)
        state = self._state()
        state["pending_release_update"]["status"] = "activated"
        state["pending_release_update"]["activated_at"] = time.strftime(
            "%Y-%m-%dT%H:%M:%SZ", time.gmtime()
        )
        state["pending_release_update"].pop("web_identity", None)
        state["history"] = [
            *state.get("history", []),
            {
                "step": "incremental_web_release_activated_after_stop",
                "recorded_at": state["pending_release_update"]["activated_at"],
            },
        ][-100:]
        _atomic_json(self.paths.state_file, state)

    def _activate_pending_release(self) -> dict[str, Any]:
        pending = self._state().get("pending_release_update")
        _require(isinstance(pending, dict), "incremental_release_not_accepted")
        if pending.get("changed_services") == ["worker"]:
            return self._activate_pending_worker_release()
        if pending.get("changed_services") == ["web"]:
            return self._activate_pending_web_release()
        raise ControllerError("incremental_scope_invalid")

    def start_database(self) -> dict[str, Any]:
        self._require_steps("ownership_applied")
        if self._completed("database_started"):
            return self.verify_database()
        self._compose("up", "-d", "--no-deps", "postgres")
        return self._record("database_started")

    def verify_database(self) -> dict[str, Any]:
        self._require_steps("database_started")
        last_error: ControllerError | None = None
        for _ in range(30):
            try:
                self._compose(
                    "exec", "-T", "postgres", "pg_isready", "-U", "smartscan", "-d", "smartscan"
                )
                last_error = None
                break
            except ControllerError as exc:
                last_error = exc
                time.sleep(2)
        if last_error is not None:
            raise ControllerError("database_health_timeout") from last_error
        return self._record("database_verified")

    def run_migrations(self) -> dict[str, Any]:
        self._require_steps("database_verified")
        if self._completed("migrations_completed"):
            self.verify_database()
            return self._record("migrations_completed")
        result = self.runner.run_result(
            self._compose_command(
                "up",
                "--no-deps",
                "--abort-on-container-exit",
                "--exit-code-from",
                "migrate",
                "migrate",
            ),
            timeout_seconds=1800,
        )
        if result.returncode != 0:
            reason, exception_type = self._record_migration_failure(result)
            raise ControllerError(f"migration_failed:{reason}:{exception_type}")
        current = self._compose(
            "exec",
            "-T",
            "postgres",
            "psql",
            "-U",
            "smartscan",
            "-d",
            "smartscan",
            "-Atqc",
            "SELECT version_num FROM alembic_version",
        ).strip()
        _require(current == MIGRATION_TARGET, "migration_target_mismatch")
        latest_object = self._compose(
            "exec",
            "-T",
            "postgres",
            "psql",
            "-U",
            "smartscan",
            "-d",
            "smartscan",
            "-Atqc",
            "SELECT to_regclass('public.ai_media_grants')::text",
        ).strip()
        _require(latest_object == "ai_media_grants", "migration_latest_object_missing")
        self.verify_database()
        return self._record(
            "migrations_completed",
            {
                "target_revision": MIGRATION_TARGET,
                "storage_root": MIGRATION_STORAGE_ROOT,
                "real_business_storage_mounted": False,
                "raw_output_retained": False,
            },
        )

    def start_core(self) -> dict[str, Any]:
        self._require_steps("migrations_completed")
        candidate = _load_json(
            self.paths.candidate_release,
            policy=FixedFilePolicy.UPLOADED_RELEASE_DEPLOY_0600,
            expected_deploy_uid=self.deploy_uid,
        )
        active, _ = self._fixed_release()
        changed_service = candidate["changed_services"][0]
        expected_image = next(
            item for item in candidate["images"] if item["service"] == changed_service
        )
        active_image = next(item for item in active["images"] if item["service"] == changed_service)
        state = self._state()
        pending = state.get("pending_release_update")
        checkpoint = state.get("core_stop_checkpoint")
        staged_from_stop = (
            isinstance(pending, dict)
            and pending.get("status") == "staged_from_stop"
            and pending.get("changed_services") == [changed_service]
            and isinstance(checkpoint, dict)
            and checkpoint.get("status") == "passed"
        )
        _require(
            active_image == expected_image or staged_from_stop,
            f"repaired_{changed_service}_release_not_active",
        )
        if self._completed("core_started"):
            return self.verify_core()
        self._compose(
            "up",
            "-d",
            "--no-deps",
            "api",
            "worker-cpu-1",
            "worker-cpu-2",
            "nginx",
            "loopback-proxy",
        )
        return self._record("core_started")

    def _wait_core_health(self) -> None:
        """验证核心运行时，不推进状态；供增量激活和显式门禁复用。"""

        required = {
            "postgres",
            "api",
            "worker-cpu-1",
            "worker-cpu-2",
            "nginx",
            "loopback-proxy",
        }
        last_reason = "core_services_not_running"
        for _ in range(90):
            try:
                running = set(self._compose("ps", "--status", "running", "--services").splitlines())
                _require(required.issubset(running), "core_services_not_running")
                _require(
                    "worker-ai" not in running and "ai-gateway" not in running,
                    "ai_profile_started",
                )
                worker_count = self._compose(
                    "exec",
                    "-T",
                    "postgres",
                    "psql",
                    "-U",
                    "smartscan",
                    "-d",
                    "smartscan",
                    "-Atqc",
                    "SELECT count(*) FROM worker_heartbeats "
                    "WHERE heartbeat_at >= CURRENT_TIMESTAMP - INTERVAL '120 seconds'",
                ).strip()
                _require(worker_count.isdigit() and int(worker_count) >= 2, "worker_health_pending")
                proxy_id = self._compose("ps", "-q", "loopback-proxy").strip()
                web_id = self._compose("ps", "-q", "nginx").strip()
                _require(proxy_id and web_id, "web_runtime_missing")
                proxy_runtime = json.loads(
                    self.runner.run(["/usr/bin/docker", "inspect", proxy_id])
                )[0]
                web_runtime = json.loads(self.runner.run(["/usr/bin/docker", "inspect", web_id]))[0]
                _require(
                    proxy_runtime["NetworkSettings"]["Ports"].get("8080/tcp")
                    == [{"HostIp": "127.0.0.1", "HostPort": "18082"}],
                    "loopback_port_not_published",
                )
                _require(
                    set(web_runtime["NetworkSettings"]["Networks"]) == {"smartscan-uat-edge"},
                    "web_network_boundary_invalid",
                )
                _require(
                    set(proxy_runtime["NetworkSettings"]["Networks"])
                    == {"smartscan-uat-edge", "smartscan-uat-publish"},
                    "loopback_proxy_network_boundary_invalid",
                )
                _require(
                    proxy_runtime["HostConfig"]["ReadonlyRootfs"] is True
                    and proxy_runtime["HostConfig"]["CapDrop"] == ["ALL"]
                    and proxy_runtime["Config"]["User"] == "101:101"
                    and proxy_runtime.get("Mounts") == [],
                    "loopback_proxy_hardening_invalid",
                )
                _require(
                    web_runtime["HostConfig"]["ReadonlyRootfs"] is True
                    and not web_runtime["HostConfig"].get("PortBindings")
                    and web_runtime["HostConfig"]["NanoCpus"] == 250_000_000
                    and web_runtime["HostConfig"]["Memory"] == 128 * 1024**2
                    and web_runtime["HostConfig"]["PidsLimit"] == 64,
                    "web_resource_contract_invalid",
                )
                _require(
                    proxy_runtime["HostConfig"]["NanoCpus"] == 100_000_000
                    and proxy_runtime["HostConfig"]["Memory"] == 64 * 1024**2
                    and proxy_runtime["HostConfig"]["PidsLimit"] == 32
                    and set(proxy_runtime["HostConfig"].get("Tmpfs", {})) == {"/tmp"}
                    and proxy_runtime["HostConfig"]["LogConfig"]
                    == {"Type": "json-file", "Config": {"max-file": "3", "max-size": "10m"}},
                    "loopback_proxy_resource_contract_invalid",
                )
                # API/Web/代理有显式Docker HEALTHCHECK；CPU Worker的运行契约是
                # 容器处于running且在数据库中持续写入两个独立心跳，不能要求
                # 镜像并未声明的Docker Health字段。
                for service in ("api", "nginx", "loopback-proxy"):
                    container_id = self._compose("ps", "-q", service).strip()
                    runtime = json.loads(
                        self.runner.run(["/usr/bin/docker", "inspect", container_id])
                    )[0]
                    _require(
                        runtime.get("State", {}).get("Health", {}).get("Status") == "healthy",
                        f"core_service_health_pending:{service}",
                    )
                sensitive_names = ("PASSWORD", "SECRET", "TOKEN", "DATABASE_URL")
                _require(
                    not any(
                        any(name in item.split("=", 1)[0].upper() for name in sensitive_names)
                        for item in proxy_runtime["Config"].get("Env", [])
                    ),
                    "loopback_proxy_secret_exposure",
                )
                processes = self.runner.run(
                    ["/usr/bin/docker", "top", web_id, "-eo", "pid,comm"]
                ).splitlines()
                _require(1 < len(processes) <= 5, "web_process_count_invalid")
                memory_text = self.runner.run(
                    [
                        "/usr/bin/docker",
                        "stats",
                        "--no-stream",
                        "--format",
                        "{{.MemPerc}}",
                        web_id,
                    ]
                ).strip()
                _require(memory_text.endswith("%"), "web_memory_metric_invalid")
                _require(float(memory_text[:-1]) < 80.0, "web_memory_headroom_insufficient")
                log_result = self.runner.run_result(
                    ["/usr/bin/docker", "logs", "--since", "5m", web_id]
                )
                recent_logs = f"{log_result.stdout}\n{log_result.stderr}"
                _require("sendmsg() failed" not in recent_logs, "web_sendmsg_failure_detected")
                published = self.runner.run(
                    ["/usr/bin/docker", "port", proxy_id, "8080/tcp"]
                ).strip()
                _require(published == "127.0.0.1:18082", "loopback_port_binding_invalid")
                with urllib.request.urlopen("http://127.0.0.1:18082/", timeout=5) as response:
                    _require(response.status < 500, "core_http_failed")
                last_reason = ""
                break
            except (ControllerError, OSError) as exc:
                last_reason = str(exc) if isinstance(exc, ControllerError) else "core_http_pending"
                time.sleep(2)
        _require(not last_reason, f"core_health_timeout:{last_reason}")

    def _active_worker_tag(self) -> str:
        _verify_fixed_file(
            self.paths.local_images_env,
            FixedFilePolicy.INTERNAL_STATE_ROOT_0600,
            expected_root_uid=self.root_uid,
        )
        _require(self.paths.local_images_env.stat().st_size <= 16 * 1024, "local_images_too_large")
        values: dict[str, str] = {}
        for raw_line in self.paths.local_images_env.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line:
                continue
            key, separator, value = line.partition("=")
            _require(separator == "=" and key not in values, "local_images_content_invalid")
            values[key] = value
        tag = values.get("SMARTSCAN_UAT_WORKER_RUNTIME_IMAGE", "")
        _require(LOCAL_TAG.fullmatch(tag) is not None, "worker_runtime_tag_invalid")
        _require(tag.startswith("smartscan-uat-worker:"), "worker_runtime_tag_invalid")
        return tag

    def _run_ocr_smoke(self) -> dict[str, Any]:
        worker_tag = self._active_worker_tag()
        existing = self.runner.run(
            [
                "/usr/bin/docker",
                "ps",
                "-a",
                "--filter",
                f"name=^/{OCR_SMOKE_CONTAINER}$",
                "--format",
                "{{.Names}}",
            ]
        ).strip()
        _require(not existing, "ocr_smoke_container_exists")
        command = [
            "/usr/bin/docker",
            "run",
            "--rm",
            "--name",
            OCR_SMOKE_CONTAINER,
            "--pull",
            "never",
            "--network",
            "none",
            "--read-only",
            "--cap-drop",
            "ALL",
            "--security-opt",
            "no-new-privileges:true",
            "--user",
            "10001:10001",
            "--cpus",
            "1.25",
            "--memory",
            "2g",
            "--pids-limit",
            "256",
            "--env",
            "HOME=/tmp/smartscan-home",
            "--tmpfs",
            "/tmp:rw,noexec,nosuid,nodev,size=512m,mode=1777,uid=10001,gid=10001",
            "--mount",
            (
                f"type=bind,src={self.paths.data_root / 'models' / 'ocr'},"
                "dst=/opt/smartscan/models/ocr,readonly"
            ),
            worker_tag,
            "python",
            "-c",
            _ocr_smoke_program(),
        ]
        result = self.runner.run_result(command, timeout_seconds=300)
        _require(result.returncode == 0, "ocr_smoke_container_failed")
        lines = [line.strip() for line in result.stdout.splitlines() if line.strip()]
        _require(lines and len(lines[-1]) <= 4096, "ocr_smoke_output_invalid")
        evidence = _json_command_output(lines[-1], "ocr_smoke_output_invalid")
        _require(isinstance(evidence, dict), "ocr_smoke_output_invalid")
        expected_keys = {
            "confidence_max",
            "confidence_min",
            "duration_ms",
            "feature_hits",
            "input_sha256",
            "line_count",
            "model_version",
            "normalized_result_sha256",
            "status",
        }
        _require(set(evidence) == expected_keys, "ocr_smoke_output_invalid")
        _require(evidence.get("status") == "passed", "ocr_smoke_failed")
        _require(evidence.get("input_sha256") == OCR_SMOKE_INPUT_SHA256, "ocr_smoke_input_invalid")
        _require(
            evidence.get("model_version") == OCR_SMOKE_MODEL_VERSION, "ocr_smoke_model_invalid"
        )
        _require(
            evidence.get("feature_hits") == list(OCR_SMOKE_FEATURES), "ocr_smoke_feature_invalid"
        )
        _require(
            isinstance(evidence.get("line_count"), int) and evidence["line_count"] > 0,
            "ocr_smoke_empty",
        )
        _require(
            all(
                isinstance(evidence.get(key), (int, float)) and 0 <= float(evidence[key]) <= 1
                for key in ("confidence_min", "confidence_max")
            ),
            "ocr_smoke_confidence_invalid",
        )
        _require(
            isinstance(evidence.get("duration_ms"), int) and evidence["duration_ms"] > 0,
            "ocr_smoke_duration_invalid",
        )
        _require(
            SHA256.fullmatch(str(evidence.get("normalized_result_sha256", ""))) is not None,
            "ocr_smoke_result_digest_invalid",
        )
        safe_evidence = {
            **evidence,
            "container_name": OCR_SMOKE_CONTAINER,
            "network": "none",
            "runtime_tag_sha256": hashlib.sha256(worker_tag.encode()).hexdigest(),
            "secrets_included": False,
        }
        _atomic_json(self.paths.ocr_smoke_evidence, safe_evidence)
        return safe_evidence

    def verify_core(self) -> dict[str, Any]:
        self._require_steps("core_started")
        if not self._completed("core_verified"):
            self._wait_core_health()
            state = self._state()
            pending = state.get("pending_release_update")
            checkpoint = state.get("core_stop_checkpoint")
            if (
                isinstance(pending, dict)
                and pending.get("status") == "staged_from_stop"
                and isinstance(checkpoint, dict)
                and checkpoint.get("status") == "passed"
            ):
                self._finalize_stopped_web_release()
            self._record("core_verified")
            state = self._state()
            state.pop("core_stop_checkpoint", None)
            _atomic_json(self.paths.state_file, state)
        # core_verified 只证明服务、心跳、资源、网络和回环入口；真实推理独立记录。
        # 重复 verify-core 会重新执行相同无网络冒烟，但不会重复创建状态。
        evidence = self._run_ocr_smoke()
        return self._record("ocr_smoke_verified", evidence)

    def stage_nginx(self) -> dict[str, Any]:
        self._require_steps("core_verified", "ocr_smoke_verified")
        _verify_fixed_file(
            self.paths.nginx_template,
            FixedFilePolicy.PUBLIC_ROOT_ASSET_0644,
            expected_root_uid=self.root_uid,
        )
        _require(
            _sha256(self.paths.nginx_template)
            == INSTALLED_ASSET_SHA256["shared-8077-smartscan-location.conf"],
            "nginx_template_digest_mismatch",
        )
        if self.paths.staged_nginx.exists():
            _verify_fixed_file(
                self.paths.staged_nginx,
                FixedFilePolicy.INTERNAL_STATE_ROOT_0600,
                expected_root_uid=self.root_uid,
            )
            _require(
                _sha256(self.paths.staged_nginx) == _sha256(self.paths.nginx_template),
                "staged_nginx_changed",
            )
        else:
            shutil.copyfile(self.paths.nginx_template, self.paths.staged_nginx)
            _chown_if_supported(self.paths.staged_nginx, self.root_uid, self.root_uid)
            os.chmod(self.paths.staged_nginx, 0o600)
        return self._record("nginx_staged")

    def _fixed_nginx_target(self) -> tuple[Path, os.stat_result]:
        target = self.paths.nginx_server_config
        _verify_fixed_file(
            target,
            FixedFilePolicy.PUBLIC_ROOT_ASSET_0644,
            expected_root_uid=self.root_uid,
        )
        if self.paths.nginx_enabled_config != target:
            _require(
                self.paths.nginx_enabled_config.is_symlink()
                and self.paths.nginx_enabled_config.resolve(strict=True)
                == target.resolve(strict=True),
                "nginx_enabled_binding_invalid",
            )
        return target, target.stat()

    @staticmethod
    def _nginx_request(
        path: str,
        *,
        range_request: bool = False,
        follow_redirects: bool = True,
    ) -> tuple[int, str, str]:
        _require(path.startswith("/") and "\n" not in path, "nginx_probe_path_invalid")
        headers = {"Range": "bytes=0-0"} if range_request else {}
        request = urllib.request.Request(f"http://127.0.0.1:8077{path}", headers=headers)
        try:
            if follow_redirects:
                response = urllib.request.urlopen(request, timeout=10)
            else:
                response = urllib.request.build_opener(_NoRedirectHandler()).open(
                    request, timeout=10
                )
            with response:
                getter = getattr(response, "getheader", lambda _name, _default="": _default)
                return (
                    int(response.status),
                    str(getter("Content-Range", "")),
                    str(getter("Location", "")),
                )
        except urllib.error.HTTPError as exc:
            return (
                int(exc.code),
                str(exc.headers.get("Content-Range", "")),
                str(exc.headers.get("Location", "")),
            )
        except (OSError, urllib.error.URLError) as exc:
            raise ControllerError("nginx_probe_request_failed") from exc

    def _nginx_baseline_probe(self) -> dict[str, Any]:
        status, _, location = self._nginx_request(NGINX_BASELINE_PATH, follow_redirects=False)
        # 共享入口的既有根路径可能有意返回404；门禁关注激活前后逐字一致，
        # 不把SmartScan之外的既有业务语义强制改写为成功响应。
        _require(100 <= status < 600, "nginx_baseline_probe_failed")
        return {
            "path": NGINX_BASELINE_PATH,
            "status": status,
            "location_sha256": hashlib.sha256(location.encode()).hexdigest(),
        }

    def _load_nginx_activation_plan(self) -> dict[str, Any]:
        plan = _load_json(
            self.paths.activation_plan,
            policy=FixedFilePolicy.INTERNAL_STATE_ROOT_0600,
            expected_root_uid=self.root_uid,
        )
        expected_keys = {
            "schema_version",
            "kind",
            "confirmed",
            "server_config",
            "enabled_config",
            "include_path",
            "include_line",
            "current_sha256",
            "updated_sha256",
            "template_sha256",
            "target_uid",
            "target_gid",
            "target_mode",
            "baseline_probe",
        }
        _require(set(plan) == expected_keys, "nginx_activation_plan_fields_invalid")
        _require(
            plan.get("schema_version") == 1
            and plan.get("kind") == "smartscan-uat-nginx-activation"
            and plan.get("confirmed") is True,
            "nginx_activation_plan_invalid",
        )
        _require(
            plan.get("server_config") == str(self.paths.nginx_server_config)
            and plan.get("enabled_config") == str(self.paths.nginx_enabled_config)
            and plan.get("include_path") == str(self.paths.active_nginx)
            and plan.get("include_line") == NGINX_INCLUDE_LINE,
            "nginx_activation_plan_paths_invalid",
        )
        for key in ("current_sha256", "updated_sha256", "template_sha256"):
            _require(SHA256.fullmatch(str(plan.get(key, ""))) is not None, f"nginx_{key}_invalid")
        baseline = plan.get("baseline_probe")
        _require(
            isinstance(baseline, dict)
            and set(baseline) == {"path", "status", "location_sha256"}
            and baseline.get("path") == NGINX_BASELINE_PATH
            and isinstance(baseline.get("status"), int)
            and 100 <= baseline["status"] < 600
            and SHA256.fullmatch(str(baseline.get("location_sha256", ""))) is not None,
            "nginx_baseline_evidence_invalid",
        )
        return plan

    def _prepare_nginx_activation_assets(self) -> dict[str, Any]:
        target, target_info = self._fixed_nginx_target()
        _verify_fixed_file(
            self.paths.staged_nginx,
            FixedFilePolicy.INTERNAL_STATE_ROOT_0600,
            expected_root_uid=self.root_uid,
        )
        _require(
            _sha256(self.paths.staged_nginx) == _sha256(self.paths.nginx_template),
            "staged_nginx_changed",
        )
        plan_exists = self.paths.activation_plan.exists() or self.paths.activation_plan.is_symlink()
        prepared_exists = (
            self.paths.prepared_nginx_config.exists()
            or self.paths.prepared_nginx_config.is_symlink()
        )
        _require(plan_exists == prepared_exists, "nginx_activation_assets_partial")
        if not plan_exists:
            original = _read_fixed_utf8_text(target, "nginx_server_config")
            updated = _render_nginx_server_update(original)
            baseline = self._nginx_baseline_probe()
            _atomic_text(self.paths.prepared_nginx_config, updated, mode=0o600)
            plan = {
                "schema_version": 1,
                "kind": "smartscan-uat-nginx-activation",
                "confirmed": True,
                "server_config": str(target),
                "enabled_config": str(self.paths.nginx_enabled_config),
                "include_path": str(self.paths.active_nginx),
                "include_line": NGINX_INCLUDE_LINE,
                "current_sha256": hashlib.sha256(original.encode()).hexdigest(),
                "updated_sha256": hashlib.sha256(updated.encode()).hexdigest(),
                "template_sha256": _sha256(self.paths.nginx_template),
                "target_uid": target_info.st_uid,
                "target_gid": target_info.st_gid,
                "target_mode": stat.S_IMODE(target_info.st_mode),
                "baseline_probe": baseline,
            }
            _atomic_json(self.paths.activation_plan, plan)
        plan = self._load_nginx_activation_plan()
        _verify_fixed_file(
            self.paths.prepared_nginx_config,
            FixedFilePolicy.INTERNAL_STATE_ROOT_0600,
            expected_root_uid=self.root_uid,
        )
        _require(
            _sha256(self.paths.prepared_nginx_config) == plan["updated_sha256"],
            "nginx_updated_digest_mismatch",
        )
        _require(
            _sha256(self.paths.nginx_template) == plan["template_sha256"],
            "nginx_template_digest_mismatch",
        )
        _require(
            plan["template_sha256"]
            == INSTALLED_ASSET_SHA256["shared-8077-smartscan-location.conf"],
            "nginx_template_digest_unpinned",
        )
        _require(
            plan["target_uid"] == target_info.st_uid
            and plan["target_gid"] == target_info.st_gid
            and plan["target_mode"] == stat.S_IMODE(target_info.st_mode),
            "nginx_target_contract_changed",
        )
        _require(
            _sha256(target) in {plan["current_sha256"], plan["updated_sha256"]},
            "nginx_target_digest_changed",
        )
        if _sha256(target) == plan["current_sha256"]:
            source = target
        else:
            _verify_fixed_file(
                self.paths.nginx_backup,
                FixedFilePolicy.INTERNAL_STATE_ROOT_0600,
                expected_root_uid=self.root_uid,
            )
            _require(
                _sha256(self.paths.nginx_backup) == plan["current_sha256"],
                "nginx_rollback_backup_digest_mismatch",
            )
            source = self.paths.nginx_backup
        expected_update = _render_nginx_server_update(
            _read_fixed_utf8_text(source, "nginx_server_config")
        )
        _require(
            hashlib.sha256(expected_update.encode()).hexdigest() == plan["updated_sha256"],
            "nginx_prepared_non_smartscan_change",
        )
        return plan

    def _record_nginx_rollback(self, plan: dict[str, Any], reason: str) -> None:
        state = self._state()
        removed = {"nginx_activated", "shared_entry_verified", "basic_uat_verified"}
        state["completed"] = [step for step in state.get("completed", []) if step not in removed]
        evidence = state.get("evidence")
        if isinstance(evidence, dict):
            for step in removed:
                evidence.pop(step, None)
        rollback = {
            "status": "passed",
            "reason": reason,
            "server_config_sha256": plan["current_sha256"],
            "template_sha256": plan["template_sha256"],
            "snippet_removed": True,
            "secrets_included": False,
        }
        state["nginx_rollback"] = rollback
        _atomic_json(self.paths.state_file, state)
        _atomic_json(self.paths.nginx_rollback_evidence, rollback)

    def _rollback_nginx_activation(self, plan: dict[str, Any], reason: str) -> None:
        target, _ = self._fixed_nginx_target()
        _verify_fixed_file(
            self.paths.nginx_backup,
            FixedFilePolicy.INTERNAL_STATE_ROOT_0600,
            expected_root_uid=self.root_uid,
        )
        _require(
            _sha256(self.paths.nginx_backup) == plan["current_sha256"],
            "nginx_rollback_backup_digest_mismatch",
        )
        target_digest = _sha256(target)
        _require(
            target_digest in {plan["current_sha256"], plan["updated_sha256"]},
            "nginx_rollback_target_digest_mismatch",
        )
        snippet_exists = self.paths.active_nginx.exists() or self.paths.active_nginx.is_symlink()
        if snippet_exists:
            _verify_fixed_file(
                self.paths.active_nginx,
                FixedFilePolicy.PUBLIC_ROOT_ASSET_0644,
                expected_root_uid=self.root_uid,
            )
            _require(
                _sha256(self.paths.active_nginx) == plan["template_sha256"],
                "nginx_rollback_snippet_digest_mismatch",
            )
        replacement = target.with_name(f".{target.name}.smartscan-uat.rollback.tmp")
        _require(not replacement.exists() and not replacement.is_symlink(), "nginx_temp_exists")
        if target_digest == plan["updated_sha256"]:
            shutil.copyfile(self.paths.nginx_backup, replacement)
            _chown_if_supported(replacement, int(plan["target_uid"]), int(plan["target_gid"]))
            os.chmod(replacement, int(plan["target_mode"]))
            os.replace(replacement, target)
        if snippet_exists:
            self.paths.active_nginx.unlink()
        try:
            self.runner.run(["/usr/sbin/nginx", "-t"])
            self.runner.run(["/usr/sbin/nginx", "-s", "reload"])
        except (ControllerError, OSError, subprocess.SubprocessError) as exc:
            failed = {
                "status": "failed",
                "reason": "nginx_rollback_command_failed",
                "server_config_restored": _sha256(target) == plan["current_sha256"],
                "secrets_included": False,
            }
            _atomic_json(self.paths.nginx_rollback_evidence, failed)
            raise ControllerError("nginx_rollback_failed") from exc
        _require(_sha256(target) == plan["current_sha256"], "nginx_rollback_verify_failed")
        _require(
            not self.paths.active_nginx.exists() and not self.paths.active_nginx.is_symlink(),
            "nginx_rollback_snippet_remains",
        )
        restored_info = target.stat()
        _require(
            restored_info.st_uid == int(plan["target_uid"])
            and restored_info.st_gid == int(plan["target_gid"])
            and stat.S_IMODE(restored_info.st_mode) == int(plan["target_mode"]),
            "nginx_rollback_owner_contract_invalid",
        )
        self._record_nginx_rollback(plan, reason)

    def activate_nginx(self) -> dict[str, Any]:
        self._require_steps("nginx_staged")
        self._wait_core_health()
        plan = self._prepare_nginx_activation_assets()
        target, target_info = self._fixed_nginx_target()
        prepared = self.paths.prepared_nginx_config
        if self._completed("nginx_activated"):
            _require(
                _sha256(target) == plan["updated_sha256"]
                and self.paths.active_nginx.is_file()
                and not self.paths.active_nginx.is_symlink()
                and _sha256(self.paths.active_nginx) == _sha256(self.paths.nginx_template),
                "nginx_active_state_changed",
            )
            self.runner.run(["/usr/sbin/nginx", "-t"])
            return self._record("nginx_activated")
        if _sha256(target) == plan["updated_sha256"]:
            _verify_fixed_file(
                self.paths.nginx_backup,
                FixedFilePolicy.INTERNAL_STATE_ROOT_0600,
                expected_root_uid=self.root_uid,
            )
            _require(
                _sha256(self.paths.nginx_backup) == plan["current_sha256"],
                "nginx_backup_digest_mismatch",
            )
            _verify_fixed_file(
                self.paths.active_nginx,
                FixedFilePolicy.PUBLIC_ROOT_ASSET_0644,
                expected_root_uid=self.root_uid,
            )
            _require(
                _sha256(self.paths.active_nginx) == plan["template_sha256"],
                "nginx_active_snippet_changed",
            )
            # 只续接配置已经落盘、但状态尚未持久化的固定断点。
            self.runner.run(["/usr/sbin/nginx", "-t"])
            self.runner.run(["/usr/sbin/nginx", "-s", "reload"])
            return self._record("nginx_activated")
        _require(_sha256(target) == plan["current_sha256"], "nginx_current_digest_mismatch")
        _require(
            not self.paths.active_nginx.exists() and not self.paths.active_nginx.is_symlink(),
            "nginx_target_exists",
        )
        backup_exists = self.paths.nginx_backup.exists() or self.paths.nginx_backup.is_symlink()
        if backup_exists:
            _verify_fixed_file(
                self.paths.nginx_backup,
                FixedFilePolicy.INTERNAL_STATE_ROOT_0600,
                expected_root_uid=self.root_uid,
            )
            _require(
                _sha256(self.paths.nginx_backup) == plan["current_sha256"],
                "nginx_backup_digest_mismatch",
            )
        _require(
            self.paths.active_nginx.parent.is_dir()
            and not self.paths.active_nginx.parent.is_symlink(),
            "nginx_snippet_directory_invalid",
        )
        snippet_parent = self.paths.active_nginx.parent.stat()
        if os.name != "nt":
            _require(
                snippet_parent.st_uid == self.root_uid
                and snippet_parent.st_gid == self.root_uid
                and stat.S_IMODE(snippet_parent.st_mode) & 0o022 == 0,
                "nginx_snippet_directory_permissions_invalid",
            )
        if not backup_exists:
            shutil.copyfile(target, self.paths.nginx_backup)
            _chown_if_supported(self.paths.nginx_backup, self.root_uid, self.root_uid)
            os.chmod(self.paths.nginx_backup, 0o600)
        _verify_fixed_file(
            self.paths.nginx_backup,
            FixedFilePolicy.INTERNAL_STATE_ROOT_0600,
            expected_root_uid=self.root_uid,
        )
        _require(
            _sha256(self.paths.nginx_backup) == plan["current_sha256"],
            "nginx_backup_digest_mismatch",
        )
        replacement = target.with_name(f".{target.name}.smartscan-uat.tmp")
        _require(not replacement.exists() and not replacement.is_symlink(), "nginx_temp_exists")
        try:
            shutil.copyfile(self.paths.staged_nginx, self.paths.active_nginx)
            _chown_if_supported(self.paths.active_nginx, self.root_uid, self.root_uid)
            os.chmod(self.paths.active_nginx, 0o644)
            shutil.copyfile(prepared, replacement)
            _chown_if_supported(replacement, target_info.st_uid, target_info.st_gid)
            os.chmod(replacement, stat.S_IMODE(target_info.st_mode))
            os.replace(replacement, target)
            _require(_sha256(target) == plan["updated_sha256"], "nginx_install_verify_failed")
            _require(
                _sha256(self.paths.active_nginx) == plan["template_sha256"],
                "nginx_snippet_install_verify_failed",
            )
            self.runner.run(["/usr/sbin/nginx", "-t"])
            self.runner.run(["/usr/sbin/nginx", "-s", "reload"])
        except (ControllerError, OSError, subprocess.SubprocessError):
            replacement.unlink(missing_ok=True)
            self._rollback_nginx_activation(plan, "activation_command_failed")
            raise ControllerError("nginx_activation_failed_rolled_back") from None
        return self._record("nginx_activated")

    def _verify_shared_entry(self) -> dict[str, Any]:
        plan = self._load_nginx_activation_plan()
        target, _ = self._fixed_nginx_target()
        _require(_sha256(target) == plan["updated_sha256"], "nginx_active_target_changed")
        _verify_fixed_file(
            self.paths.active_nginx,
            FixedFilePolicy.PUBLIC_ROOT_ASSET_0644,
            expected_root_uid=self.root_uid,
        )
        _require(
            _sha256(self.paths.active_nginx) == plan["template_sha256"],
            "nginx_active_snippet_changed",
        )
        self._wait_core_health()
        redirect_status, _, redirect_location = self._nginx_request(
            "/smartscan", follow_redirects=False
        )
        home_status, _, _ = self._nginx_request("/smartscan/")
        static_status, _, _ = self._nginx_request("/smartscan/app.js")
        api_status, _, _ = self._nginx_request("/smartscan/api/health")
        metrics_status, _, _ = self._nginx_request(
            "/smartscan/api/internal/metrics", follow_redirects=False
        )
        range_status, content_range, _ = self._nginx_request(
            "/smartscan/app.js", range_request=True
        )
        redirect_path = urllib.parse.urlsplit(redirect_location).path
        _require(
            redirect_status == 308 and redirect_path == "/smartscan/",
            "shared_entry_redirect_failed",
        )
        _require(home_status == 200, "shared_entry_home_failed")
        _require(static_status == 200, "shared_entry_static_failed")
        _require(api_status == 200, "shared_entry_api_failed")
        _require(metrics_status == 404, "shared_entry_metrics_exposed")
        _require(
            range_status == 206 and content_range.startswith("bytes 0-0/"),
            "shared_entry_range_failed",
        )
        baseline = self._nginx_baseline_probe()
        _require(baseline == plan["baseline_probe"], "nginx_existing_route_changed")
        evidence = {
            "api_prefix_status": api_status,
            "baseline_status": baseline["status"],
            "home_status": home_status,
            "internal_metrics_status": metrics_status,
            "range_status": range_status,
            "range_supported": True,
            "redirect_status": redirect_status,
            "static_status": static_status,
            "secrets_included": False,
        }
        _atomic_json(self.paths.shared_entry_evidence, evidence)
        self._record("shared_entry_verified", evidence)
        return evidence

    def _write_basic_uat_binding(self) -> dict[str, Any]:
        """把root证据摘要发布为固定、非敏感、部署用户可读的人工验收绑定。"""

        release = _load_json(
            self.paths.installed_release,
            policy=FixedFilePolicy.INTERNAL_STATE_ROOT_0600,
            expected_root_uid=self.root_uid,
        )
        _load_json(
            self.paths.shared_entry_evidence,
            policy=FixedFilePolicy.INTERNAL_STATE_ROOT_0600,
            expected_root_uid=self.root_uid,
        )
        _load_json(
            self.paths.ocr_smoke_evidence,
            policy=FixedFilePolicy.INTERNAL_STATE_ROOT_0600,
            expected_root_uid=self.root_uid,
        )
        value = {
            "active_release_sha256": _sha256(self.paths.installed_release),
            "artifact_digest_scheme": BASIC_UAT_PRIVACY_DIGEST_SCHEME,
            "kind": "smartscan-basic-uat-binding",
            "ocr_smoke_evidence_sha256": _sha256(self.paths.ocr_smoke_evidence),
            "release_id": release.get("release_id"),
            "schema_version": 1,
            "secrets_included": False,
            "shared_entry_evidence_sha256": _sha256(self.paths.shared_entry_evidence),
        }
        _require(
            isinstance(value["release_id"], str) and bool(value["release_id"]),
            "basic_uat_release_invalid",
        )
        if self.paths.basic_uat_binding.exists() or self.paths.basic_uat_binding.is_symlink():
            existing = _load_strict_json(
                self.paths.basic_uat_binding,
                policy=FixedFilePolicy.UPLOADED_RELEASE_DEPLOY_0600,
                expected_deploy_uid=self.deploy_uid,
            )
            _require(
                set(existing) == set(value)
                and existing.get("schema_version") == 1
                and existing.get("kind") == "smartscan-basic-uat-binding",
                "basic_uat_binding_existing_invalid",
            )
            if existing == value:
                return existing
        _atomic_json(self.paths.basic_uat_binding, value)
        if hasattr(os, "chown"):
            os.chown(self.paths.basic_uat_binding, self.deploy_uid, self.deploy_uid)
        _verify_fixed_file(
            self.paths.basic_uat_binding,
            FixedFilePolicy.UPLOADED_RELEASE_DEPLOY_0600,
            expected_deploy_uid=self.deploy_uid,
        )
        return value

    def _verify_basic_uat_evidence(self) -> dict[str, Any]:
        binding = self._write_basic_uat_binding()
        evidence = _load_strict_json(
            self.paths.basic_uat_evidence,
            policy=FixedFilePolicy.UPLOADED_RELEASE_DEPLOY_0600,
            expected_deploy_uid=self.deploy_uid,
        )
        expected_root_keys = {
            "schema_version",
            "kind",
            "evidence_id",
            "performed_at",
            "reviewed_by",
            "release_id",
            "active_release_sha256",
            "shared_entry_evidence_sha256",
            "ocr_smoke_evidence_sha256",
            "basic_uat_binding_sha256",
            "artifact_digest_scheme",
            "checks",
            "manual_observations",
            "artifact_digests",
            "http_exclusions",
        }
        _require(set(evidence) == expected_root_keys, "basic_uat_evidence_fields_invalid")
        _require(evidence.get("schema_version") == 1, "basic_uat_evidence_schema_invalid")
        _require(
            evidence.get("kind") == "smartscan-basic-uat-manual-attestation",
            "basic_uat_evidence_kind_invalid",
        )
        _require(
            re.fullmatch(
                r"[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}",
                str(evidence.get("evidence_id", "")),
            )
            is not None,
            "basic_uat_evidence_id_invalid",
        )
        try:
            performed_at = datetime.fromisoformat(str(evidence.get("performed_at", "")))
        except ValueError as exc:
            raise ControllerError("basic_uat_evidence_time_invalid") from exc
        now = datetime.now(UTC)
        _require(
            performed_at.tzinfo is not None
            and performed_at <= now.replace(microsecond=999999)
            and (now - performed_at.astimezone(UTC)).total_seconds() <= 7 * 24 * 3600,
            "basic_uat_evidence_time_invalid",
        )
        reviewer = evidence.get("reviewed_by")
        _require(
            isinstance(reviewer, str)
            and 1 <= len(reviewer) <= 64
            and re.fullmatch(r"[A-Za-z0-9._@-]+", reviewer) is not None,
            "basic_uat_reviewer_invalid",
        )
        release = _load_json(
            self.paths.installed_release,
            policy=FixedFilePolicy.INTERNAL_STATE_ROOT_0600,
            expected_root_uid=self.root_uid,
        )
        _require(
            evidence.get("release_id") == release.get("release_id"), "basic_uat_release_invalid"
        )
        bindings = {
            "active_release_sha256": _sha256(self.paths.installed_release),
            "shared_entry_evidence_sha256": _sha256(self.paths.shared_entry_evidence),
            "ocr_smoke_evidence_sha256": _sha256(self.paths.ocr_smoke_evidence),
        }
        _require(
            all(
                binding.get(key) == value and evidence.get(key) == value
                for key, value in bindings.items()
            )
            and evidence.get("basic_uat_binding_sha256") == _sha256(self.paths.basic_uat_binding),
            "basic_uat_evidence_binding_invalid",
        )
        expected_checks = {
            "login",
            "project_created",
            "upload_completed",
            "cpu_processing_completed",
            "ocr_nonempty",
            "preview",
            "jpg_export",
            "pdf_export",
            "range_download",
        }
        checks = evidence.get("checks")
        _require(
            isinstance(checks, dict)
            and set(checks) == expected_checks
            and all(value is True for value in checks.values()),
            "basic_uat_checks_incomplete",
        )
        observations = evidence.get("manual_observations")
        expected_observations = {
            "smart_scan_completed": True,
            "continuous_book_scan_completed": True,
            "pdf_copyable_ocr_text_nonempty": True,
            "difficult_skew_document_edges_not_found": True,
            "original_preserved_on_edge_failure": True,
            "worksheet_cleanup_not_in_basic_uat_scope": True,
        }
        _require(
            observations == expected_observations,
            "basic_uat_manual_observations_invalid",
        )
        _require(
            evidence.get("artifact_digest_scheme") == BASIC_UAT_PRIVACY_DIGEST_SCHEME
            and binding.get("artifact_digest_scheme") == BASIC_UAT_PRIVACY_DIGEST_SCHEME,
            "basic_uat_artifact_digest_scheme_invalid",
        )
        expected_artifacts = set(BASIC_UAT_ARTIFACT_FIELDS)
        artifacts = evidence.get("artifact_digests")
        expected_digests = basic_uat_privacy_digests(
            evidence_id=str(evidence["evidence_id"]),
            release_id=str(evidence["release_id"]),
            active_release_sha256=bindings["active_release_sha256"],
            shared_entry_evidence_sha256=bindings["shared_entry_evidence_sha256"],
            ocr_smoke_evidence_sha256=bindings["ocr_smoke_evidence_sha256"],
        )
        _require(
            isinstance(artifacts, dict)
            and set(artifacts) == expected_artifacts
            and all(SHA256.fullmatch(str(value)) is not None for value in artifacts.values()),
            "basic_uat_artifact_digests_invalid",
        )
        _require(artifacts == expected_digests, "basic_uat_artifact_digests_mismatch")
        exclusions = evidence.get("http_exclusions")
        expected_exclusions = {
            "realtime_camera_verified": False,
            "wecom_verified": False,
            "formal_mobile_network_security_verified": False,
        }
        _require(exclusions == expected_exclusions, "basic_uat_http_scope_invalid")
        receipt = {
            "active_release_sha256": bindings["active_release_sha256"],
            "artifact_digest_count": len(artifacts),
            "artifact_digest_scheme": BASIC_UAT_PRIVACY_DIGEST_SCHEME,
            "basic_uat_binding_sha256": _sha256(self.paths.basic_uat_binding),
            "check_count": len(checks),
            "manual_observation_count": len(observations),
            "evidence_sha256": _sha256(self.paths.basic_uat_evidence),
            "evidence_id": evidence["evidence_id"],
            "http_scope_limited": True,
            "ocr_smoke_evidence_sha256": bindings["ocr_smoke_evidence_sha256"],
            "release_id": evidence["release_id"],
            "reviewed_by_sha256": hashlib.sha256(reviewer.encode()).hexdigest(),
            "shared_entry_evidence_sha256": bindings["shared_entry_evidence_sha256"],
            "secrets_included": False,
        }
        _atomic_json(self.paths.basic_uat_receipt, receipt)
        return receipt

    def verify_uat(self) -> dict[str, Any]:
        self._require_steps("nginx_activated", "ocr_smoke_verified")
        if not self._completed("shared_entry_verified"):
            try:
                self._verify_shared_entry()
            except (ControllerError, OSError, subprocess.SubprocessError) as exc:
                plan = self._load_nginx_activation_plan()
                reason = str(exc) if isinstance(exc, ControllerError) else "shared_entry_error"
                self._rollback_nginx_activation(plan, reason)
                raise ControllerError("shared_entry_verification_failed_rolled_back") from None
        if not self.paths.basic_uat_evidence.exists():
            binding = self._write_basic_uat_binding()
            return {
                "status": "waiting_confirmation",
                "next_required": "basic_uat_evidence",
                "basic_uat_binding_sha256": _sha256(self.paths.basic_uat_binding),
                "release_id": binding["release_id"],
                "shared_entry_verified": True,
                "secrets_included": False,
            }
        receipt = self._verify_basic_uat_evidence()
        return self._record("basic_uat_verified", receipt)

    def stop_core(self) -> dict[str, Any]:
        _require(not self._completed("nginx_activated"), "shared_nginx_already_activated")
        self._require_steps("migrations_completed")
        state = self._state()
        existing = state.get("core_stop_checkpoint")
        services = ("loopback-proxy", "nginx", "worker-cpu-2", "worker-cpu-1", "api")
        if (
            isinstance(existing, dict)
            and existing.get("status") == "passed"
            and not self._completed("core_started")
        ):
            for service in services:
                _require(not self._compose("ps", "-q", service).strip(), "core_stop_incomplete")
            postgres_id = self._compose("ps", "-q", "postgres").strip()
            _require(
                postgres_id and postgres_id == existing.get("postgres_container_id"),
                "postgres_runtime_changed_after_stop",
            )
            self._compose(
                "exec", "-T", "postgres", "pg_isready", "-U", "smartscan", "-d", "smartscan"
            )
            return {
                "status": "passed",
                "step": "core_already_stopped",
                "next_required": "core_started",
                "secrets_included": False,
            }
        _require(
            self._completed("core_started") and not self._completed("core_verified"),
            "core_stop_checkpoint_invalid",
        )
        postgres_id = self._compose("ps", "-q", "postgres").strip()
        _require(postgres_id, "postgres_runtime_missing")
        running_before = {
            service: self._compose("ps", "-q", service).strip() for service in services
        }
        for required in ("nginx", "worker-cpu-2", "worker-cpu-1", "api"):
            _require(running_before[required], f"core_service_not_running:{required}")
        self._compose(
            "stop",
            *services,
        )
        for service in services:
            _require(not self._compose("ps", "-q", service).strip(), f"core_stop_failed:{service}")
        _require(
            self._compose("ps", "-q", "postgres").strip() == postgres_id,
            "postgres_runtime_changed_during_stop",
        )
        self._compose("exec", "-T", "postgres", "pg_isready", "-U", "smartscan", "-d", "smartscan")
        for path in (
            self.paths.installed_release,
            self.paths.installed_map,
            self.paths.local_images_env,
            self.paths.image_identities,
        ):
            _require(
                path.is_file() and not path.is_symlink(), f"core_stop_evidence_missing:{path.name}"
            )
        state = self._state()
        completed = state.get("completed", [])
        _require(isinstance(completed, list), "state_completed_invalid")
        state["completed"] = [
            item
            for item in completed
            if item not in {"core_started", "core_verified", "ocr_smoke_verified"}
        ]
        recorded_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        state["core_stop_checkpoint"] = {
            "status": "passed",
            "recorded_at": recorded_at,
            "resume_required": "core_started",
            "postgres_container_id": postgres_id,
            "stopped_services": list(services),
            "running_before": running_before,
            "database_preserved": True,
            "migrations_preserved": True,
            "active_release_preserved": True,
            "active_release_sha256": _sha256(self.paths.installed_release),
            "active_map_sha256": _sha256(self.paths.installed_map),
            "local_images_sha256": _sha256(self.paths.local_images_env),
            "image_identities_sha256": _sha256(self.paths.image_identities),
            "migration_revision": MIGRATION_TARGET,
        }
        state["history"] = [
            *state.get("history", []),
            {
                "step": "core_stopped",
                "recorded_at": recorded_at,
                "database_preserved": True,
                "migrations_preserved": True,
                "active_release_preserved": True,
            },
        ][-100:]
        _atomic_json(self.paths.state_file, state)
        return {
            "status": "passed",
            "step": "core_stopped",
            "next_required": "core_started",
            "secrets_included": False,
        }

    def rollback_images(self) -> dict[str, Any]:
        state = self._state()
        checkpoint = state.get("core_stop_checkpoint")
        _require(
            isinstance(checkpoint, dict)
            and checkpoint.get("status") == "passed"
            and not self._completed("core_started"),
            "core_stop_checkpoint_missing",
        )
        pending = state.get("pending_release_update")
        web_update = (
            isinstance(pending, dict)
            and pending.get("changed_services") == ["web"]
            and pending.get("status") == "activated"
        )
        if web_update:
            rollback_paths = (
                self.paths.previous_web_release,
                self.paths.previous_web_map,
                self.paths.previous_web_local_images,
                self.paths.previous_web_identities,
            )
        else:
            rollback_paths = (
                self.paths.previous_release,
                self.paths.previous_map,
                self.paths.previous_local_images,
                self.paths.previous_identities,
            )
        previous_release_path, previous_map_path, previous_env_path, previous_identities_path = (
            rollback_paths
        )
        previous_release = _load_json(
            previous_release_path,
            policy=FixedFilePolicy.INTERNAL_STATE_ROOT_0600,
            expected_root_uid=self.root_uid,
        )
        previous_map = _load_json(
            previous_map_path,
            policy=FixedFilePolicy.INTERNAL_STATE_ROOT_0600,
            expected_root_uid=self.root_uid,
        )
        previous_identities = _load_json(
            previous_identities_path,
            policy=FixedFilePolicy.INTERNAL_STATE_ROOT_0600,
            expected_root_uid=self.root_uid,
        )
        _require(previous_release.get("platform") == PLATFORM, "previous_release_platform_invalid")
        _require(previous_map.get("platform") == PLATFORM, "previous_release_map_platform_invalid")
        by_service = {
            item.get("service"): item
            for item in previous_map.get("images", [])
            if isinstance(item, dict)
        }
        identities = previous_identities.get("images")
        _require(
            set(by_service) == EXPECTED_SERVICES and isinstance(identities, dict),
            "previous_release_evidence_invalid",
        )
        expected_env: list[str] = []
        for image in previous_release.get("images", []):
            _require(isinstance(image, dict), "previous_release_invalid")
            service = image.get("service")
            record = by_service.get(service)
            identity_record = identities.get(image.get("deploy_key"))
            _require(
                service in EXPECTED_SERVICES
                and isinstance(record, dict)
                and isinstance(identity_record, dict),
                "previous_release_invalid",
            )
            runtime = self._inspect_runtime_image(
                image,
                record,
                self.paths.upload_root / str(image["archive_name"]),
            )
            _require(
                identity_record.get("runtime_image_id") == runtime.runtime_image_id
                and identity_record.get("runtime_descriptor_digest")
                == runtime.runtime_descriptor_digest
                and identity_record.get("local_tag") == image.get("local_tag"),
                f"previous_release_image_missing:{service}",
            )
            expected_env.append(f"{image['runtime_key']}={image['local_tag']}")
        _require(
            previous_env_path.read_text(encoding="utf-8") == "\n".join(expected_env) + "\n",
            "previous_release_env_invalid",
        )
        for source, destination in (
            (previous_release_path, self.paths.installed_release),
            (previous_map_path, self.paths.installed_map),
            (previous_env_path, self.paths.local_images_env),
            (previous_identities_path, self.paths.image_identities),
        ):
            temporary = destination.with_name(f".{destination.name}.rollback.tmp")
            _require(not temporary.exists() and not temporary.is_symlink(), "rollback_temp_exists")
            shutil.copyfile(source, temporary)
            if hasattr(os, "chown"):
                os.chown(temporary, self.root_uid, self.root_uid)
            os.chmod(temporary, 0o600)
            os.replace(temporary, destination)
        if isinstance(pending, dict):
            pending["status"] = "rolled_back"
            pending["rolled_back_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            _atomic_json(self.paths.state_file, state)
        return self._record("images_rolled_back", {"core_restart_allowed": False})

    def resume_basic_uat(self) -> dict[str, Any]:
        steps = (
            ("preflight", self.preflight),
            ("storage_verified", self.verify_storage),
            ("models_verified", self.verify_models),
            ("config_verified", self.verify_config),
            ("release_accepted", self.accept_release),
            ("images_imported", self.import_images),
            ("images_verified", self.verify_images),
            ("identities_verified", self.probe_identities),
            ("ownership_applied", self.apply_ownership),
            ("database_started", self.start_database),
            ("database_verified", self.verify_database),
        )
        for name, action in steps:
            if not self._completed(name):
                action()
        if not self._completed("migrations_completed"):
            return {
                "status": "waiting_confirmation",
                "next_required": "run-migrations",
                "secrets_included": False,
            }
        pending = self._state().get("pending_release_update")
        if isinstance(pending, dict) and pending.get("status") in {"accepted", "verified"}:
            self._activate_pending_release()
        for name, action in (
            ("core_started", self.start_core),
            ("core_verified", self.verify_core),
        ):
            if not self._completed(name):
                action()
        if not self._completed("ocr_smoke_verified"):
            self.verify_core()
        if self._completed("nginx_activated") and not self._completed("shared_entry_verified"):
            return {
                "status": "passed",
                "next_required": "verify-uat",
                "secrets_included": False,
            }
        return {"status": "passed", "next_required": "stage-nginx", "secrets_included": False}

    def execute(self, command: str) -> dict[str, Any]:
        actions = {
            "status": self.status,
            "preflight": self.preflight,
            "verify-storage": self.verify_storage,
            "verify-models": self.verify_models,
            "verify-config": self.verify_config,
            "accept-release": self.accept_release,
            "import-images": self.import_images,
            "verify-images": self.verify_images,
            "probe-identities": self.probe_identities,
            "apply-ownership": self.apply_ownership,
            "start-database": self.start_database,
            "verify-database": self.verify_database,
            "run-migrations": self.run_migrations,
            "start-core": self.start_core,
            "verify-core": self.verify_core,
            "stage-nginx": self.stage_nginx,
            "activate-nginx": self.activate_nginx,
            "verify-uat": self.verify_uat,
            "stop-core": self.stop_core,
            "rollback-images": self.rollback_images,
            "resume-basic-uat": self.resume_basic_uat,
        }
        return actions[command]()


def main(argv: list[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    if len(arguments) != 1 or arguments[0] not in COMMANDS:
        print("status=failed\nreason=command_not_allowed", file=sys.stderr)
        return 64
    try:
        result = Controller().execute(arguments[0])
    except (
        ControllerError,
        OSError,
        json.JSONDecodeError,
        subprocess.SubprocessError,
        tarfile.TarError,
    ) as exc:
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
