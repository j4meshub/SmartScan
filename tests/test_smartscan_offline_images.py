from __future__ import annotations

import hashlib
import io
import json
import re
import tarfile
import urllib.error
import urllib.request
import zipfile
from dataclasses import replace
from pathlib import Path

import pytest

from tools import smartscan_offline_images as offline


class Response:
    def __init__(self, value: bytes, status: int = 200, headers: dict[str, str] | None = None):
        self.value = io.BytesIO(value)
        self.status = status
        self.headers = headers or {}

    def read(self, size: int = -1) -> bytes:
        return self.value.read(size)

    def getcode(self) -> int:
        return self.status

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return None


class BlobClient:
    def __init__(self, value: bytes):
        self.value = value
        self.offsets: list[int | None] = []

    def request(self, _repository: str, _path: str, *, range_start=None, **_kwargs):
        self.offsets.append(range_start)
        offset = range_start or 0
        return Response(self.value[offset:], 206 if offset else 200)


def _release_document() -> dict:
    return json.loads(offline.RELEASE_MANIFEST.read_text(encoding="utf-8"))


def test_withdrawn_web_candidate_is_retained_but_cannot_be_loaded() -> None:
    with pytest.raises(offline.OfflineImageError, match="release_candidate_withdrawn"):
        offline.load_release(offline.WITHDRAWN_RELEASE_MANIFEST)


def test_historical_release_manifest_fixes_six_digests_platform_and_local_tags(
    tmp_path: Path,
) -> None:
    document = _release_document()
    document["approval_status"] = "历史契约测试副本"
    path = tmp_path / "historical-candidate.json"
    path.write_text(json.dumps(document), encoding="utf-8")
    release = offline.load_release(path)

    assert release.platform == "linux/amd64"
    assert len(release.images) == 6
    assert {item.service for item in release.images} == {
        "postgres",
        "api",
        "worker",
        "ai-gateway",
        "web",
        "ops",
    }
    for item in release.images:
        assert item.source.startswith("ghcr.io/j4meshub/smartscan-")
        assert "@sha256:" in item.source
        assert ":latest" not in item.source
        assert item.source_digest[7:][:12] in item.local_tag
        assert item.source_digest[7:][:12] in item.archive_name


def test_incremental_manifest_changes_only_web_and_pins_base_archives(tmp_path: Path) -> None:
    candidate = json.loads(offline.RELEASE_MANIFEST.read_text(encoding="utf-8"))
    candidate["approval_status"] = "历史契约测试副本"
    path = tmp_path / "historical-candidate.json"
    path.write_text(json.dumps(candidate), encoding="utf-8")
    release = offline.load_release(path)
    base = json.loads(offline.BASE_RELEASE_MANIFEST.read_text(encoding="utf-8"))
    assert release.changed_services == ("web",)
    assert release.base_release_id == base["release_id"]
    assert (
        release.base_release_manifest_sha256
        == hashlib.sha256(offline.BASE_RELEASE_MANIFEST.read_bytes()).hexdigest()
    )
    candidate_images = {item["service"]: item for item in candidate["images"]}
    base_images = {item["service"]: item for item in base["images"]}
    assert candidate_images["web"]["source"] == (
        "ghcr.io/j4meshub/smartscan-web@sha256:"
        "63e6ae0f1327ad3784ec76839d93439a7d66f6d0fdb3b48d35acc42a6ec6ce7e"
    )
    assert candidate_images["web"]["expected_revision"] == (
        "d138dd9193f27ce80bfefae995d3ef08cb4ca4bb"
    )
    assert candidate_images["web"] != base_images["web"]
    for service in set(base_images) - {"web"}:
        assert candidate_images[service] == base_images[service]
        assert service in release.unchanged_archives


def test_incremental_release_chain_validates_current_base_against_previous_release() -> None:
    candidate_lineage = offline.release_lineage_paths()
    base = offline.load_release(offline.BASE_RELEASE_MANIFEST)
    lineage = offline.release_lineage_paths(offline.BASE_RELEASE_MANIFEST)
    root = json.loads(lineage[0].read_text(encoding="utf-8"))

    assert candidate_lineage[0] == offline.BASE_RELEASE_MANIFEST
    assert candidate_lineage[1:] == lineage
    assert base.changed_services == ("web",)
    assert base.base_release_id == root["release_id"]
    assert base.base_release_manifest_sha256 == hashlib.sha256(lineage[0].read_bytes()).hexdigest()
    assert [json.loads(path.read_text(encoding="utf-8"))["release_id"] for path in lineage] == [
        "smartscan-uat-2026-12-01-web-file-read-fix",
        "smartscan-uat-2026-12-01-http-upload-fix",
        "smartscan-uat-2026-11-30-web-security-fix",
        "smartscan-uat-2026-11-26-worker-fix",
        "smartscan-uat-2026-11-24",
    ]
    assert offline.BASE_WEB_ARCHIVE_SIZE == 31_846_400
    assert (
        offline.BASE_WEB_ARCHIVE_SHA256
        == "ec390c5387f6d359af614c9f40fe3ee3588b33f4936741ec95782e3bb7f4a8b0"
    )


def test_incremental_docker_checkpoint_uses_current_manifest_chain() -> None:
    script = (offline.ROOT / "tools" / "ci_verify_uatctl_checkpoint.py").read_text(encoding="utf-8")
    assert "CANDIDATE_RELEASE = offline.load_release()" in script
    assert "BASE_RELEASE = offline.load_release(offline.BASE_RELEASE_MANIFEST)" in script
    assert "offline.release_lineage_paths(offline.BASE_RELEASE_MANIFEST)" in script
    assert "offline.ROOT_RELEASE_MANIFEST" not in script
    assert "smartscan-uat-2026-11-30-web-security-fix" not in script
    assert "smartscan-uat-2026-11-26-worker-fix" not in script


def test_release_rejects_tag_wrong_platform_and_path_injection(tmp_path: Path) -> None:
    document = _release_document()
    document["approval_status"] = "历史契约测试副本"
    document["platform"] = "linux/arm64"
    path = tmp_path / "release.json"
    path.write_text(json.dumps(document), encoding="utf-8")
    with pytest.raises(offline.OfflineImageError, match="release_platform_invalid"):
        offline.load_release(path)

    document = _release_document()
    document["approval_status"] = "历史契约测试副本"
    document["images"][0]["source"] = "ghcr.io/j4meshub/smartscan-postgres:latest"
    path.write_text(json.dumps(document), encoding="utf-8")
    with pytest.raises(offline.OfflineImageError, match="release_digest_required"):
        offline.load_release(path)

    document = _release_document()
    document["approval_status"] = "历史契约测试副本"
    document["images"][0]["archive_name"] = "../escape.docker.tar"
    path.write_text(json.dumps(document), encoding="utf-8")
    with pytest.raises(offline.OfflineImageError, match="release_archive_name_invalid"):
        offline.load_release(path)


def test_blob_download_resumes_part_and_checks_length_and_digest(tmp_path: Path) -> None:
    value = b"fixed-layer-content"
    digest = f"sha256:{hashlib.sha256(value).hexdigest()}"
    destination = tmp_path / digest[7:]
    part = destination.with_suffix(destination.suffix + ".part")
    part.write_bytes(value[:5])
    client = BlobClient(value)

    offline._download_blob(
        client, "ghcr.io/j4meshub/smartscan-api", digest, len(value), destination
    )

    assert client.offsets == [5]
    assert destination.read_bytes() == value
    assert not part.exists()


def test_blob_download_keeps_truncated_part_and_rejects_tamper(tmp_path: Path) -> None:
    value = b"short"
    expected = b"longer-than-short"
    digest = f"sha256:{hashlib.sha256(expected).hexdigest()}"
    destination = tmp_path / digest[7:]
    client = BlobClient(value)

    with pytest.raises(offline.OfflineImageError, match="blob_download_truncated"):
        offline._download_blob(
            client, "ghcr.io/j4meshub/smartscan-api", digest, len(expected), destination
        )
    assert destination.with_suffix(destination.suffix + ".part").read_bytes() == value

    destination.with_suffix(destination.suffix + ".part").write_bytes(b"x" * len(expected))
    with pytest.raises(offline.OfflineImageError, match="blob_download_digest_mismatch"):
        offline._download_blob(
            client, "ghcr.io/j4meshub/smartscan-api", digest, len(expected), destination
        )


def _write_archive(path: Path, spec, blobs: dict[str, bytes]) -> tuple[object, dict]:
    layer_digest = f"sha256:{hashlib.sha256(blobs['layer']).hexdigest()}"
    diff_id = f"sha256:{hashlib.sha256(b'uncompressed-layer').hexdigest()}"
    config = json.dumps(
        {
            "architecture": "amd64",
            "os": "linux",
            "config": {"User": "10001:10001"},
            "rootfs": {"type": "layers", "diff_ids": [diff_id]},
        },
        sort_keys=True,
        separators=(",", ":"),
    ).encode()
    config_digest = f"sha256:{hashlib.sha256(config).hexdigest()}"
    manifest = {
        "schemaVersion": 2,
        "mediaType": "application/vnd.oci.image.manifest.v1+json",
        "config": {
            "mediaType": "application/vnd.oci.image.config.v1+json",
            "digest": config_digest,
            "size": len(blobs["config"]),
        },
        "layers": [
            {
                "mediaType": "application/vnd.oci.image.layer.v1.tar+gzip",
                "digest": layer_digest,
                "size": len(blobs["layer"]),
            }
        ],
    }
    manifest_raw = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()
    manifest_digest = f"sha256:{hashlib.sha256(manifest_raw).hexdigest()}"
    index = {
        "schemaVersion": 2,
        "mediaType": "application/vnd.oci.image.index.v1+json",
        "manifests": [
            {
                "mediaType": manifest["mediaType"],
                "digest": manifest_digest,
                "size": len(manifest_raw),
                "platform": {"os": "linux", "architecture": "amd64"},
                "annotations": {"org.opencontainers.image.ref.name": spec.local_tag},
            }
        ],
    }
    source_raw = json.dumps(index, sort_keys=True, separators=(",", ":")).encode()
    source_digest = f"sha256:{hashlib.sha256(source_raw).hexdigest()}"
    spec = replace(
        spec,
        source=f"{spec.repository}@{source_digest}",
        source_digest=source_digest,
    )
    config_name = f"{config_digest[7:]}.json"
    layer_name = f"layers/{layer_digest[7:]}.tar.gz"
    docker_manifest = [
        {"Config": config_name, "RepoTags": [spec.local_tag], "Layers": [layer_name]}
    ]
    with tarfile.open(path, "w") as bundle:
        offline._add_bytes(bundle, "manifest.json", offline._tar_bytes(docker_manifest))
        offline._add_bytes(bundle, config_name, config)
        offline._add_bytes(bundle, "smartscan-evidence/source.json", source_raw)
        offline._add_bytes(bundle, "smartscan-evidence/platform-manifest.json", manifest_raw)
        offline._add_bytes(bundle, layer_name, blobs["layer"])
    record = {
        "service": spec.service,
        "archive_format": "docker-image-archive-v1",
        "source": spec.source,
        "source_object_media_type": "application/vnd.oci.image.index.v1+json",
        "source_object_size": len(source_raw),
        "platform_manifest": manifest_digest,
        "config_digest": config_digest,
        "layers": [
            {
                "digest": layer_digest,
                "size": len(blobs["layer"]),
                "media_type": "application/vnd.oci.image.layer.v1.tar+gzip",
                "diff_id": diff_id,
            }
        ],
        "image_id": config_digest,
        "local_tag": spec.local_tag,
        "archive_name": spec.archive_name,
        "archive_size": path.stat().st_size,
        "archive_sha256": offline._sha256_file(path),
    }
    return spec, record


def test_verify_detects_missing_layer_extra_member_and_tamper(tmp_path: Path) -> None:
    spec = offline.load_release(offline.BASE_RELEASE_MANIFEST).images[0]
    archive = tmp_path / spec.archive_name
    spec, record = _write_archive(archive, spec, {"config": b"{}", "layer": b"layer"})
    offline._verify_archive(archive, spec, record)

    tampered = bytearray(archive.read_bytes())
    tampered[-1] ^= 1
    archive.write_bytes(tampered)
    with pytest.raises(offline.OfflineImageError, match="archive_digest_mismatch"):
        offline._verify_archive(archive, spec, record)


def _rewrite_archive(
    source: Path, target: Path, *, omit: str | None = None, extra: tarfile.TarInfo | None = None
) -> None:
    with tarfile.open(source, "r") as original, tarfile.open(target, "w") as output:
        for member in original.getmembers():
            if member.name == omit:
                continue
            stream = original.extractfile(member)
            output.addfile(member, stream)
        if extra is not None:
            output.addfile(extra, io.BytesIO(b"x") if extra.isfile() else None)


def test_archive_rejects_missing_extra_traversal_and_symbolic_members(tmp_path: Path) -> None:
    original_spec = offline.load_release(offline.BASE_RELEASE_MANIFEST).images[0]
    original = tmp_path / "original.tar"
    spec, record = _write_archive(original, original_spec, {"config": b"{}", "layer": b"layer"})
    layer_name = f"layers/{record['layers'][0]['digest'][7:]}.tar.gz"

    missing = tmp_path / "missing.tar"
    _rewrite_archive(original, missing, omit=layer_name)
    missing_record = {**record, "archive_size": missing.stat().st_size}
    missing_record["archive_sha256"] = offline._sha256_file(missing)
    with pytest.raises(offline.OfflineImageError, match="archive_member_set_invalid"):
        offline._verify_archive(missing, spec, missing_record)

    extra = tarfile.TarInfo("unexpected")
    extra.size = 1
    extra_archive = tmp_path / "extra.tar"
    _rewrite_archive(original, extra_archive, extra=extra)
    extra_record = {**record, "archive_size": extra_archive.stat().st_size}
    extra_record["archive_sha256"] = offline._sha256_file(extra_archive)
    with pytest.raises(offline.OfflineImageError, match="archive_member_set_invalid"):
        offline._verify_archive(extra_archive, spec, extra_record)

    for name, member_type, reason in (
        ("../escape", tarfile.REGTYPE, "archive_path_invalid"),
        ("link", tarfile.SYMTYPE, "archive_special_member_rejected"),
    ):
        bad_member = tarfile.TarInfo(name)
        bad_member.type = member_type
        bad_member.size = 1 if member_type == tarfile.REGTYPE else 0
        bad_archive = tmp_path / f"bad-{reason}.tar"
        _rewrite_archive(original, bad_archive, extra=bad_member)
        bad_record = {**record, "archive_size": bad_archive.stat().st_size}
        bad_record["archive_sha256"] = offline._sha256_file(bad_archive)
        with pytest.raises(offline.OfflineImageError, match=reason):
            offline._verify_archive(bad_archive, spec, bad_record)


def test_redirect_allowlist_rejects_unapproved_hosts() -> None:
    assert offline._allowed_redirect("https://objects.githubusercontent.com/blob", github=True)
    assert offline._allowed_redirect(
        "https://pkg-containers.githubusercontent.com/blob", github=False
    )
    assert not offline._allowed_redirect("http://objects.githubusercontent.com/blob", github=True)
    assert not offline._allowed_redirect("https://evil.invalid/blob", github=False)


def test_open_follow_preserves_method_and_drops_cross_host_authorization(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    requests: list[urllib.request.Request] = []

    class Opener:
        def open(self, request: urllib.request.Request, *, timeout: int):
            requests.append(request)
            assert timeout == 120
            if len(requests) == 1:
                raise urllib.error.HTTPError(
                    request.full_url,
                    302,
                    "Found",
                    {"Location": "https://objects.githubusercontent.com/fixed-artifact"},
                    None,
                )
            return Response(b"artifact")

    monkeypatch.setattr(offline.urllib.request, "build_opener", lambda *_args: Opener())
    request = urllib.request.Request(
        "https://api.github.com/repos/j4meshub/SmartScan/actions/artifacts/1/zip",
        headers={"Authorization": "Bearer secret", "Accept": "application/octet-stream"},
        method="GET",
    )

    with offline._open_follow(request, github=True) as response:
        assert response.read() == b"artifact"

    assert len(requests) == 2
    assert requests[1].get_method() == "GET"
    redirected_headers = {key.casefold(): value for key, value in requests[1].header_items()}
    assert "authorization" not in redirected_headers
    assert redirected_headers["accept"] == "application/octet-stream"


def test_artifact_download_uses_bounded_ranges_and_resumes_part(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    value = b"fixed-artifact"
    target = tmp_path / "artifact.zip"
    target.with_suffix(".zip.part").write_bytes(value[:3])
    ranges: list[str] = []

    def open_range(request: urllib.request.Request, *, github: bool, timeout: int):
        assert github is True
        assert timeout == 180
        range_header = request.get_header("Range")
        assert range_header is not None
        ranges.append(range_header)
        match = re.fullmatch(r"bytes=(\d+)-(\d+)", range_header)
        assert match is not None
        start, end = (int(item) for item in match.groups())
        body = value[start : end + 1]
        return Response(
            body,
            206,
            {
                "Content-Range": f"bytes {start}-{end}/{len(value)}",
                "Content-Length": str(len(body)),
            },
        )

    monkeypatch.setattr(offline, "ARTIFACT_CHUNK_SIZE", 4)
    monkeypatch.setattr(offline, "_open_follow", open_range)

    offline._download_github_file(
        "https://api.github.com/repos/j4meshub/SmartScan/actions/artifacts/1/zip",
        "secret",
        target,
        len(value),
    )

    assert ranges == ["bytes=3-6", "bytes=7-10", "bytes=11-13"]
    assert target.read_bytes() == value
    assert not target.with_suffix(".zip.part").exists()


def test_artifact_download_rejects_wrong_content_range(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    target = tmp_path / "artifact.zip"

    def wrong_range(_request: urllib.request.Request, *, github: bool, timeout: int):
        assert github is True
        assert timeout == 180
        return Response(
            b"data",
            206,
            {"Content-Range": "bytes 1-4/4", "Content-Length": "4"},
        )

    monkeypatch.setattr(offline, "_open_follow", wrong_range)

    with pytest.raises(offline.OfflineImageError, match="artifact_content_range_mismatch"):
        offline._download_github_file(
            "https://api.github.com/repos/j4meshub/SmartScan/actions/artifacts/1/zip",
            "secret",
            target,
            4,
        )


def _release_map_zip(manifest_raw: bytes, release_id: str, digest: str) -> bytes:
    output = io.BytesIO()
    mapping = {
        "release_id": release_id,
        "release_manifest_sha256": digest,
    }
    with zipfile.ZipFile(output, "w") as archive:
        archive.writestr("release-manifest.json", manifest_raw)
        archive.writestr("release-map.json", json.dumps(mapping))
    return output.getvalue()


def test_artifact_run_selection_skips_newer_mismatched_candidate(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    release = offline.load_release()
    good = _release_map_zip(
        offline.RELEASE_MANIFEST.read_bytes(), release.release_id, release.raw_sha256
    )
    wrong_manifest = b'{"release_id":"other"}\n'
    wrong = _release_map_zip(wrong_manifest, "other", hashlib.sha256(wrong_manifest).hexdigest())
    artifacts = {
        200: [
            {
                "name": offline.CHANGED_IMAGE_ARTIFACT,
                "expired": False,
                "size_in_bytes": 1,
                "archive_download_url": "changed-200",
            },
            {
                "name": offline.RELEASE_MAP_ARTIFACT,
                "expired": False,
                "size_in_bytes": len(wrong),
                "archive_download_url": "map-200",
            },
        ],
        100: [
            {
                "name": offline.CHANGED_IMAGE_ARTIFACT,
                "expired": False,
                "size_in_bytes": 1,
                "archive_download_url": "changed-100",
            },
            {
                "name": offline.RELEASE_MAP_ARTIFACT,
                "expired": False,
                "size_in_bytes": len(good),
                "archive_download_url": "map-100",
            },
        ],
    }

    def github_json(path: str, _token: str) -> dict:
        if "/runs?" in path:
            return {
                "workflow_runs": [
                    {"id": 200, "event": "workflow_dispatch"},
                    {"id": 100, "event": "workflow_dispatch"},
                ]
            }
        run_id = int(path.split("/runs/", 1)[1].split("/", 1)[0])
        return {"artifacts": artifacts[run_id]}

    def download(url: str, _token: str, target: Path, expected_size: int) -> None:
        value = wrong if url == "map-200" else good
        assert len(value) == expected_size
        target.write_bytes(value)

    monkeypatch.setattr(offline, "DOWNLOAD_ROOT", tmp_path)
    monkeypatch.setattr(offline, "_github_json", github_json)
    monkeypatch.setattr(offline, "_download_github_file", download)

    run_id, selected = offline._select_artifact_run(release, "secret")

    assert run_id == 100
    assert set(selected) == {offline.CHANGED_IMAGE_ARTIFACT, offline.RELEASE_MAP_ARTIFACT}
    assert not list(tmp_path.rglob("*.zip"))


def test_publish_network_contract_and_upload_set_are_fixed(tmp_path: Path) -> None:
    value = {
        "schema_version": "1.0",
        "network_name": "smartscan-uat-publish",
        "subnet": "10.254.240.48/28",
        "gateway": "10.254.240.49",
        "risk_acknowledgement": "loopback-proxy-has-theoretical-egress",
        "confirmation": {
            "confirmed_by": "服务器共同使用人",
            "confirmed_at": "2026-11-30T12:00:00+08:00",
            "change_record": "OPS-001P1固定publish网络",
            "validation_record": "Docker IPAM、路由、策略路由、接口和VPN均无重叠",
            "rollback_record": "仅在零端点时删除SmartScan固定publish网络",
        },
    }
    path = tmp_path / "publish-network.json"
    path.write_text(json.dumps(value), encoding="utf-8")

    assert offline._validate_publish_network(path) == value
    release = offline.load_release()
    assert offline._upload_names(release) == [
        "smartscan-web-63e6ae0f1327-linux-amd64.docker.tar",
        "release-map.json",
        "release-manifest.json",
        "publish-network.json",
    ]

    value["subnet"] = "10.254.240.32/28"
    value["gateway"] = "10.254.240.33"
    path.write_text(json.dumps(value), encoding="utf-8")
    with pytest.raises(offline.OfflineImageError, match="publish_network_existing_uat_overlap"):
        offline._validate_publish_network(path)


def test_ci_build_refuses_non_actions_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    with pytest.raises(offline.OfflineImageError, match="ci_build_only"):
        offline.build_archives()
    with pytest.raises(offline.OfflineImageError, match="ci_build_only"):
        offline.build_base_worker_archive()


def test_cli_rejects_extra_arguments_and_does_not_echo_credentials(capsys) -> None:
    assert offline.main(["download", "--url", "https://evil.invalid"]) == 64
    output = capsys.readouterr()
    assert "evil.invalid" not in output.out + output.err


def test_remote_command_is_single_openssh_argument_on_windows(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[tuple[list[str], object]] = []
    stream = io.BytesIO(b"fixed archive")

    def run_checked(arguments: list[str], *, input_stream=None) -> str:
        calls.append((arguments, input_stream))
        return "passed"

    monkeypatch.setattr(offline, "_run_checked", run_checked)

    assert offline._run_remote("printf '%s' fixed", input_stream=stream) == "passed"
    assert calls == [
        (["ssh", "smartscan-server", "printf '%s' fixed"], stream),
    ]
    assert "sh" not in calls[0][0]
    assert "-c" not in calls[0][0]


def test_gitignore_excludes_archives_and_parts() -> None:
    text = (offline.ROOT / ".gitignore").read_text(encoding="utf-8")
    assert ".smartscan-offline-transfer/" in text
