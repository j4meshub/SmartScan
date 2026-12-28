import hashlib
import json
import os
import stat
from datetime import UTC, datetime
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
    assert ci_company_ai_candidate.resident_base() == updated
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


def test_resident_overlay_rejects_rebinding_and_scopes_retry():
    tag = "smartscan-uat-ai-gateway:sha256-" + "a" * 12
    source = "ghcr.io/j4meshub/smartscan-ai-gateway@sha256:" + "a" * 64
    gateway = {"source": source, "local_tag": tag}
    rendered = yaml.safe_load(ci_company_ai_candidate.resident_overlay(gateway))["services"]
    assert rendered["worker-ai"]["restart"] == "on-failure:3"
    assert rendered["worker-ai"]["environment"]["SMARTSCAN_JOB_RETRY_BASE_SECONDS"] == "61"
    assert rendered["ai-gateway"]["image"] == tag
    assert rendered["ai-gateway"]["environment"]["SMARTSCAN_COMPANY_UAT_RPM"] == "12"
    assert "SMARTSCAN_COMPANY_UAT_RPM" not in rendered["api"]["environment"]
    assert "SMARTSCAN_JOB_RETRY_BASE_SECONDS" not in rendered["api"]["environment"]
    for change in (
        {"source": "a" * 64},
        {"source": source.replace("gateway", "other")},
        {"local_tag": tag + "\n  injected: true"},
    ):
        with pytest.raises(ValueError):
            ci_company_ai_candidate.resident_overlay({**gateway, **change})


def test_web_delta_and_resident_overlay_are_separate_candidates(tmp_path):
    ci = ci_company_ai_candidate
    base = ci.resident_base()
    rev = "f" * 40
    entry = ci.build_entry(
        service="web",
        image="ghcr.io/j4meshub/smartscan-web",
        digest="sha256:" + "a" * 64,
        source_commit=rev,
        sbom_artifact="container-evidence-web",
    )
    web = ci.next_image("web", entry, rev, base)
    path = tmp_path / "web-release.json"
    path.write_bytes(json.dumps(ci.web_manifest(web, datetime(2026, 12, 15, tzinfo=UTC))).encode())
    updated = smartscan_offline_images.load_release(path)
    assert updated.base_release_manifest_sha256 == base.raw_sha256
    assert set(updated.images) - set(base.images) == {web}
    with pytest.raises(ValueError):
        ci.next_image("web", entry, "1" * 40, base)
    with pytest.raises(ValueError):
        ci.next_image("api", entry, rev, base)


def test_gateway_only_does_not_rebuild_web(tmp_path, monkeypatch):
    ci = ci_company_ai_candidate
    manifest, web_record = ci.active_web_evidence()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    monkeypatch.setenv("GITHUB_SHA", "f" * 40)
    monkeypatch.setenv("GATEWAY_ONLY", "true")
    Path("source").mkdir()
    entry = ci.build_entry(
        service="ai-gateway",
        image="ghcr.io/j4meshub/smartscan-ai-gateway",
        digest="sha256:" + "b" * 64,
        source_commit="f" * 40,
        sbom_artifact="container-evidence-ai-gateway",
    )
    Path("source/ai-gateway.json").write_text(json.dumps(entry), encoding="utf-8")
    builds = []

    def build(base, image):
        builds.append((base.raw_sha256, image.service))
        return {"source": image.source, "local_tag": image.local_tag}

    monkeypatch.setattr(ci, "build_archive", build)
    ci.main()
    assert Path("web-release.json").read_bytes() == manifest
    assert Path("web-archive.json").read_bytes() == web_record
    mapping = json.loads(Path("candidate-map.json").read_bytes())
    assert mapping["status"] == "candidate"
    assert builds == [(hashlib.sha256(manifest).hexdigest(), "ai-gateway")]
    assert mapping["base_manifest_sha256"] == builds[0][0]
    assert mapping["unchanged_sources"] == {
        i["service"]: i["source"]
        for i in json.loads(manifest)["images"]
        if i["service"] != "ai-gateway"
    }
    monkeypatch.setenv("GATEWAY_ONLY", "unexpected")
    with pytest.raises(ValueError, match="交付范围"):
        ci.main()


def test_accepted_resident_pair_is_bound_to_exact_web_gateway_and_overlay():
    from tools import smartscan_offline_images as offline

    releases = offline.ROOT / "deploy/releases"
    release = offline.load_release(releases / "uat-2026-12-15-web-ai-c7976cf1a19e.json")
    web_raw = (releases / "company-ai-resident-web-archive.json").read_bytes()
    ai_raw = (releases / "company-ai-resident-map.json").read_bytes()
    assert (
        hashlib.sha256(web_raw).hexdigest()
        == "e00c01e7ceaf461f8845e701a83b3f0e7347911269cde9f765314b3c89c0ac07"
    )
    assert (
        hashlib.sha256(ai_raw).hexdigest()
        == "d55a4d6285017c9eab2b26283dc118578a54855a45340d914f602b1149f22150"
    )
    mapping, web = json.loads(ai_raw), json.loads(web_raw)
    assert (
        release.raw_sha256
        == mapping["base_manifest_sha256"]
        == "f8e84cbcd83f6ae24316b37a178f789542d5e6bc26c2524b98b8232feb585d71"
    )
    assert (
        release.base_release_manifest_sha256 == ci_company_ai_candidate.resident_base().raw_sha256
    )
    assert release.changed_services == ("web",)
    assert mapping["unchanged_sources"] == {
        image.service: image.source for image in release.images if image.service != "ai-gateway"
    }
    assert mapping["unchanged_sources"]["web"] == web["source"]
    gateway = mapping["gateway"]
    assert gateway["revision"] == web["revision"] == "cb3451e1b4338b26524bc7a5f097c417232735d0"
    overlay = ci_company_ai_candidate.resident_overlay(gateway).encode()
    assert (
        hashlib.sha256(overlay).hexdigest()
        == "d90edbd17e97e14491273bd2c1ac64dec90b70f5e5c5025a38c979fa230bec36"
    )


def test_page_number_gateway_keeps_the_resident_web_and_only_changes_gateway_tag():
    releases = smartscan_offline_images.ROOT / "deploy/releases"
    previous = json.loads((releases / "company-ai-resident-map.json").read_bytes())
    raw = (releases / "company-ai-page-number-map.json").read_bytes()
    assert (
        hashlib.sha256(raw).hexdigest()
        == "f4c4137ec1dd7c377d778fcb214758c46032791277f278337d1b2ecf11dea9f4"
    )
    current = json.loads(raw)
    gateway = current["gateway"]
    assert current == {**previous, "gateway": gateway}
    assert gateway["revision"] == "61f8e1f4c79160b38d6a38349248f4c626719218"
    assert gateway["source"] == (
        "ghcr.io/j4meshub/smartscan-ai-gateway@sha256:"
        "afd3b5e514e2de924747d96550e7c676a7336d533ba8a8655898c037705004bb"
    )
    assert gateway["archive_size"] == 100966400
    assert (
        gateway["archive_sha256"]
        == "e2ce1ba180d76685645d98e40fafc0fd0a1281a4a88c49d8ca683f5fb7199aa1"
    )
    assert len(gateway["layers"]) == 13
    overlay = ci_company_ai_candidate.resident_overlay(gateway)
    prior = ci_company_ai_candidate.resident_overlay(previous["gateway"])
    assert overlay == prior.replace(previous["gateway"]["local_tag"], gateway["local_tag"])
    assert (
        hashlib.sha256(overlay.encode()).hexdigest()
        == "d1c8e9ca5c5e6e21a72092994d85b0ab00550723b73b202009a864d20400670b"
    )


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
