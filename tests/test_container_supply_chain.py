import json
import re
from pathlib import Path

import pytest
import yaml

from tools.generate_container_manifest import (
    SERVICES,
    ContainerManifestError,
    build_entry,
    combine_entries,
    render_markdown,
)

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "container-publish.yml"
CI_WORKFLOW = ROOT / ".github" / "workflows" / "ci.yml"
PYTHON_DOCKERFILES = (
    ROOT / "services" / "api" / "Dockerfile",
    ROOT / "services" / "worker" / "Dockerfile",
    ROOT / "services" / "ai-gateway" / "Dockerfile",
    ROOT / "deploy" / "ops" / "Dockerfile",
)


def _entry(service: str, commit: str = "a" * 40) -> dict[str, object]:
    return build_entry(
        service=service,
        image=f"ghcr.io/j4meshub/smartscan-{service}",
        digest=f"sha256:{service.encode().hex().ljust(64, '0')[:64]}",
        source_commit=commit,
        sbom_artifact=f"container-evidence-{service}",
    )


def test_container_workflow_covers_five_images_and_pins_actions() -> None:
    text = WORKFLOW.read_text(encoding="utf-8")
    workflow = yaml.safe_load(text)
    jobs = workflow["jobs"]
    matrix = jobs["verify-images"]["strategy"]["matrix"]["include"]

    assert tuple(sorted(item["service"] for item in matrix)) == SERVICES
    for item in matrix:
        assert (ROOT / item["dockerfile"]).is_file()
        assert item["image"] == f"smartscan-{item['service']}"

    action_refs = re.findall(r"uses:\s+([^\s]+)@([^\s#]+)", text)
    assert action_refs
    assert all(re.fullmatch(r"[a-f0-9]{40}", ref) for _, ref in action_refs)


def test_pull_requests_cannot_publish_or_deploy() -> None:
    text = WORKFLOW.read_text(encoding="utf-8")

    assert "github.event_name == 'push' && github.ref == 'refs/heads/main'" in text
    assert "push: false" in text
    assert "push: true" in text
    assert "packages: write" in text
    assert "attestations: write" in text
    for forbidden in ("ssh ", "scp ", "rsync ", "docker context", "appleboy/"):
        assert forbidden not in text.lower()


def test_images_use_audited_security_update_strategy() -> None:
    for dockerfile in PYTHON_DOCKERFILES:
        text = dockerfile.read_text(encoding="utf-8")
        assert "apt-get update" in text
        assert "apt-get upgrade -y" in text
        assert "rm -rf /var/lib/apt/lists/*" in text

    nginx_dockerfile = (ROOT / "deploy" / "nginx" / "Dockerfile").read_text(encoding="utf-8")
    workflow = WORKFLOW.read_text(encoding="utf-8")
    ci_workflow = CI_WORKFLOW.read_text(encoding="utf-8")
    fixed_base = (
        "nginx:1.30.8-alpine3.24@"
        "sha256:8eb04fe3b385090e9aa02961f77398ad09b6bf33ab07f6669a5bb7acce22c0d3"
    )
    assert workflow.count(fixed_base) == 2
    assert ci_workflow.count(fixed_base) == 1
    assert "NGINX_BASE_IMAGE=nginx:1.27-alpine" not in workflow + ci_workflow
    assert "apk upgrade --no-cache" not in nginx_dockerfile
    assert "LIBXML2_VERSION=2.13.9-r5" in nginx_dockerfile
    assert "OPENSSL_RUNTIME_VERSION=3.5.10-r0" in nginx_dockerfile
    assert "BUSYBOX_VERSION=1.37.0-r32" in nginx_dockerfile
    assert "libxml2=${LIBXML2_VERSION}" in nginx_dockerfile
    assert "libcrypto3=${OPENSSL_RUNTIME_VERSION}" in nginx_dockerfile
    assert "libssl3=${OPENSSL_RUNTIME_VERSION}" in nginx_dockerfile
    assert "busybox=${BUSYBOX_VERSION}" in nginx_dockerfile
    assert "busybox-binsh=${BUSYBOX_VERSION}" in nginx_dockerfile
    assert "ssl_client=${BUSYBOX_VERSION}" in nginx_dockerfile
    assert "apk list --installed libxml2" in workflow
    assert "apk list --installed libcrypto3" in workflow
    assert "apk list --installed libssl3" in workflow
    assert "apk list --installed busybox" in workflow
    assert "apk list --installed busybox-binsh" in workflow
    assert "apk list --installed ssl_client" in workflow
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert '"pillow>=13.0,<14"' in pyproject
    assert '"fastapi==0.146.0"' in pyproject
    assert '"pydantic==2.14.1"' in pyproject
    assert '"pydantic-settings==2.16.0"' in pyproject
    assert '"starlette==1.9.0"' in pyproject
    assert '"httpx==0.28.1"' in pyproject


def test_worker_pins_openmp_and_visual_runtime_checks() -> None:
    dockerfile = (ROOT / "services" / "worker" / "Dockerfile").read_text(encoding="utf-8")
    workflow = WORKFLOW.read_text(encoding="utf-8")

    assert "libgomp1" in dockerfile
    assert "libxml2" in dockerfile
    assert 'libgomp1)" = installed' in workflow
    for library in ("libGL.so.1", "libgthread-2.0.so.0", "libgomp.so.1"):
        assert f"ctypes.CDLL('{library}')" in workflow


def test_web_runtime_check_keeps_pid_column_and_bounded_process_count() -> None:
    workflow = WORKFLOW.read_text(encoding="utf-8")

    assert 'docker top "$cid" -eo pid,comm' in workflow
    assert 'test "$process_count" -le 4' in workflow


def test_manifest_is_complete_sorted_and_secret_free(tmp_path: Path) -> None:
    for service in reversed(SERVICES):
        (tmp_path / f"{service}.json").write_text(json.dumps(_entry(service)), encoding="utf-8")

    manifest = combine_entries(tmp_path)

    assert [item["service"] for item in manifest["images"]] == list(SERVICES)
    assert manifest["visibility"] == "public_pending_manual_confirmation"
    assert manifest["deployment_mode"] == "manual_digest_only"
    assert manifest["secrets_included"] is False
    markdown = render_markdown(manifest)
    assert "仅允许人工按 digest 拉取" in markdown
    assert "main` 等可变标签" in markdown


def test_manifest_rejects_missing_and_mismatched_entries(tmp_path: Path) -> None:
    for service in SERVICES[:-1]:
        (tmp_path / f"{service}.json").write_text(json.dumps(_entry(service)), encoding="utf-8")
    with pytest.raises(ContainerManifestError, match="完整覆盖"):
        combine_entries(tmp_path)

    with pytest.raises(ContainerManifestError, match="服务与镜像"):
        build_entry(
            service="api",
            image="ghcr.io/j4meshub/smartscan-worker",
            digest="sha256:" + "b" * 64,
            source_commit="c" * 40,
            sbom_artifact="container-evidence-api",
        )
