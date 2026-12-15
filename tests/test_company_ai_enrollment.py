import hashlib
import json
import os
import stat
from pathlib import Path

import pytest
import yaml

from tools import ci_company_ai_candidate, smartscan_offline_images
from tools import company_ai_trial_archive as archive
from tools import enroll_uat_company_ai_key as enrollment


def test_trial_rejects_unaccepted_web_or_ambiguous_base(monkeypatch):
    base = smartscan_offline_images.BASE_RELEASE_MANIFEST
    candidate = smartscan_offline_images.RELEASE_MANIFEST
    for files in [(candidate,), (base, base)]:
        monkeypatch.setattr(smartscan_offline_images, "AUDITED_RELEASE_MANIFESTS", files)
        with pytest.raises(ValueError, match="联调基线缺失或不唯一"):
            ci_company_ai_candidate.trial_base()


def test_d140_web_is_the_only_delta_against_the_d139_trial_base():
    # 复核两个独立的已接受版本，不能把最新清单直接当作联调基线。
    root = Path(__file__).resolve().parents[1]
    path = root / "deploy/releases/uat-2026-12-14-web-ai-suggestions.json"
    updated = smartscan_offline_images.load_release(path)
    assert updated.raw_sha256 == "74d07422902951c3f227ab149927064a534303b61a500bed3c56d6d3356e13c9"
    baseline = ci_company_ai_candidate.trial_base()
    assert json.loads(path.read_bytes())["base_release_manifest_sha256"] == baseline.raw_sha256
    original = {image.service: image for image in baseline.images}
    current = {image.service: image for image in updated.images}
    assert current.keys() == original.keys()
    assert {key for key in current if current[key] != original[key]} == {"web"}
    overlay = yaml.safe_load(
        (root / "deploy/compose/docker-compose.uat-company-ai.yml").read_bytes()
    )
    services = overlay["services"]
    assert set(services) == {"api", "worker-ai", "ai-gateway"}
    assert all("ports" not in service for service in services.values())
    assert services["ai-gateway"]["image"] == "smartscan-uat-ai-gateway:sha256-3b3a2617c8ce"
    assert all("image" not in services[key] for key in ("api", "worker-ai"))


def test_accepted_trial_matches_pinned_base_and_profile():
    root = Path(__file__).resolve().parents[1]
    raw = (root / "deploy/releases/company-ai-trial-map.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == archive.MAP_SHA
    assert len(raw) == archive.MAP_SIZE
    mapping = json.loads(raw)
    base = ci_company_ai_candidate.trial_base()
    assert base.raw_sha256 == mapping["base_manifest_sha256"]
    assert mapping["unchanged_sources"] == {
        image.service: image.source for image in base.images if image.service != "ai-gateway"
    }
    gateway = mapping["gateway"]
    assert archive.ROOT.name.endswith(gateway["source"].rsplit(":", 1)[1][:12])
    assert (gateway["archive_name"], gateway["archive_size"], gateway["archive_sha256"]) == (
        archive.ARCHIVE,
        archive.ARCHIVE_SIZE,
        archive.ARCHIVE_SHA,
    )
    overlay = yaml.safe_load(
        (root / "deploy/compose/docker-compose.uat-company-ai.yml").read_bytes()
    )
    assert overlay["services"]["ai-gateway"]["image"] == gateway["local_tag"]
    assert overlay["services"]["ai-gateway"]["pull_policy"] == "never"


@pytest.mark.skipif(not hasattr(os, "memfd_create"), reason="Linux 密封内存文件")
def test_import_only_uses_verified_immutable_bytes(monkeypatch):
    import io

    data = b"synthetic archive bytes"
    monkeypatch.setattr(archive, "ARCHIVE_SIZE", len(data))
    monkeypatch.setattr(archive, "ARCHIVE_SHA", hashlib.sha256(data).hexdigest())
    for payload in (data, b"x" * len(data), data[:-1], data + b"x"):
        with os.fdopen(os.memfd_create("test", os.MFD_ALLOW_SEALING), "w+b", buffering=0) as sealed:
            if payload == data:
                archive.sealed_archive(io.BytesIO(payload), sealed)
                assert sealed.read() == data
                with pytest.raises(PermissionError):
                    sealed.write(b"x")
            else:
                with pytest.raises(ValueError):
                    archive.sealed_archive(io.BytesIO(payload), sealed)


def test_company_ai_overlay_scopes_raw_key_to_gateway_only():
    compose = Path(__file__).parents[1] / "deploy/compose"
    services = yaml.safe_load((compose / "docker-compose.uat-company-ai.yml").read_bytes())[
        "services"
    ]
    assert set(services) == {"api", "worker-ai", "ai-gateway"}
    internal = {"path": "/etc/smartscan/uat/company-ai/internal.env", "format": "raw"}
    for name, service in services.items():
        assert service["environment"]["SMARTSCAN_AI_PROVIDER_ID"] == "company-uat-trial"
        if name != "ai-gateway":
            assert service["env_file"] == [internal]
    assert services["ai-gateway"]["env_file"] == [
        internal,
        {"path": "/etc/smartscan/uat/company-ai-provider.env", "format": "raw"},
        {"path": "/etc/smartscan/uat/company-ai/key.env", "format": "raw"},
    ]
    assert services["ai-gateway"]["environment"]["SMARTSCAN_STORAGE_ROOT"] == "/tmp/smartscan-data"
    assert b"/company-ai/" not in (compose / "docker-compose.uat.yml").read_bytes()


@pytest.mark.skipif(os.name != "posix", reason="Linux 文件描述符和权限")
def test_enroll_key_once(tmp_path, monkeypatch, capsys):
    owner = os.getuid()
    if owner:
        pytest.skip("需要 root 所有者契约")
    directory = os.open(tmp_path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        monkeypatch.setattr(enrollment.getpass, "getpass", lambda _: "bad\nvalue")
        with pytest.raises(ValueError):
            enrollment.enroll(directory)
        private = tmp_path / "company-ai"
        dest = private / "key.env"
        assert not private.exists()
        monkeypatch.setattr(enrollment.getpass, "getpass", lambda _: "fixture-$#123")
        enrollment.enroll(directory)
        assert dest.read_bytes() == b"COMPANY_VISION_API_KEY=fixture-$#123\n"
        assert stat.S_IMODE(dest.stat().st_mode) == 0o600
        assert stat.S_IMODE(private.stat().st_mode) == 0o700
        internal = private / "internal.env"
        assert stat.S_IMODE(internal.stat().st_mode) == 0o600
        assert internal.read_bytes().startswith(b"SMARTSCAN_AI_INTERNAL_TOKEN=")
        assert b"fixture" not in internal.read_bytes()
        monkeypatch.setattr(enrollment.getpass, "getpass", lambda _: pytest.fail("不应再次提示"))
        with pytest.raises(FileExistsError):
            enrollment.enroll(directory)
        assert "fixture" not in str(capsys.readouterr())
    finally:
        os.close(directory)
