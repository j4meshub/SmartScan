"""默认仅更新公司网关候选，保留显式的 Web 联合候选模式。"""

import hashlib
import json
import os
import re
import subprocess
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path

from tools import smartscan_offline_images as offline
from tools.company_ai_trial_archive import MAP_SHA
from tools.generate_container_manifest import build_entry


def trial_base() -> offline.ReleaseSpec:
    """网关联调只继承已接受的基础发布，不能跟随待审 Web 变化。"""
    raw = (offline.ROOT / "deploy/releases/company-ai-trial-map.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != MAP_SHA:
        raise ValueError("已接受的联调映射摘要不符")
    mapping = json.loads(raw)
    matches = [
        path
        for path in offline.AUDITED_RELEASE_MANIFESTS
        if hashlib.sha256(path.read_bytes()).hexdigest() == mapping["base_manifest_sha256"]
    ]
    if len(matches) != 1:
        raise ValueError("已接受的联调基线缺失或不唯一")
    base = offline.load_release(matches[0])
    if base.raw_sha256 != mapping["base_manifest_sha256"] or mapping["unchanged_sources"] != {
        image.service: image.source for image in base.images if image.service != "ai-gateway"
    }:
        raise ValueError("联调基线与已接受的五镜像不符")
    return base


def resident_base() -> offline.ReleaseSpec:
    """仅将已通过现场组合校验的 D-140 用作新候选基线，保留 D-139 的 R5 证据。"""
    base = trial_base()
    path = offline.ROOT / "deploy/releases/uat-2026-12-14-web-ai-suggestions.json"
    active = offline.load_release(path)
    if (
        active.raw_sha256 != "74d07422902951c3f227ab149927064a534303b61a500bed3c56d6d3356e13c9"
        or json.loads(path.read_bytes())["base_release_manifest_sha256"] != base.raw_sha256
        or {i for i in active.images if i.service != "web"}
        != {i for i in base.images if i.service != "web"}
    ):
        raise ValueError("常驻联调基线与已验收组合不一致")
    return active


def resident_overlay(gateway: dict) -> str:
    """将已核对来源的本地不可变标签写入候选副本，禁止修改已部署文件。"""
    tag = gateway["local_tag"]
    source = re.fullmatch(
        r"ghcr\.io/j4meshub/smartscan-ai-gateway@sha256:([a-f0-9]{64})", gateway["source"]
    )
    if not source or tag != f"smartscan-uat-ai-gateway:sha256-{source[1][:12]}":
        raise ValueError("网关来源与本地标签不一致")
    template = (offline.ROOT / "deploy/compose/docker-compose.uat-company-ai.yml").read_text(
        encoding="utf-8"
    )
    old = "smartscan-uat-ai-gateway:sha256-3b3a2617c8ce"
    if template.count(old) != 1 or tag == old:
        raise ValueError("网关模板或增量标签异常")
    return template.replace(old, tag)


def active_web_evidence() -> tuple[bytes, bytes]:
    """只复用 D-144 接受的 Web 原始证据，避免网关更新替换基础发布。"""
    directory = offline.ROOT / "deploy/releases"
    manifest = (directory / "uat-2026-12-15-web-ai-c7976cf1a19e.json").read_bytes()
    record = (directory / "company-ai-resident-web-archive.json").read_bytes()
    if (
        hashlib.sha256(manifest).hexdigest()
        != "f8e84cbcd83f6ae24316b37a178f789542d5e6bc26c2524b98b8232feb585d71"
        or hashlib.sha256(record).hexdigest()
        != "e00c01e7ceaf461f8845e701a83b3f0e7347911269cde9f765314b3c89c0ac07"
    ):
        raise ValueError("D-144 Web 基线证据不符")
    return manifest, record


def next_image(
    service: str, entry: dict, revision: str, base: offline.ReleaseSpec
) -> offline.ImageSpec:
    if service not in ("ai-gateway", "web"):
        raise ValueError("仅允许生成 Web 和公司网关候选")
    expected = build_entry(
        service=service,
        image=f"ghcr.io/j4meshub/smartscan-{service}",
        digest=entry["digest"],
        source_commit=revision,
        sbom_artifact=f"container-evidence-{service}",
    )
    if entry != expected:
        raise ValueError("发布条目与固定服务及来源提交不一致")
    previous = next(image for image in base.images if image.service == service)
    digest = expected["digest"]
    short = digest.removeprefix("sha256:")[:12]
    candidate = replace(
        previous,
        source=expected["immutable_ref"],
        source_digest=digest,
        expected_revision=revision,
        archive_name=f"smartscan-{service}-{short}-linux-amd64.docker.tar",
        local_tag=f"smartscan-uat-{service}:sha256-{short}",
    )
    if candidate.local_tag == previous.local_tag:
        raise ValueError("候选标签与已有基线冲突")
    return candidate


def web_manifest(candidate: offline.ImageSpec, created: datetime) -> dict:
    base = resident_base()
    document = json.loads(
        (offline.ROOT / "deploy/releases/uat-2026-12-14-web-ai-suggestions.json").read_bytes()
    )
    if candidate.service != "web":
        raise ValueError("基础发布只允许更新 Web")
    document.update(
        release_id=f"smartscan-uat-{created.date()}-web-ai-{candidate.source_digest[7:19]}",
        candidate_created_at=created.isoformat(),
        approval_status="等待用户明确接受：常驻 AI 状态与留存提示",
        base_release_id=base.release_id,
        base_release_manifest_sha256=base.raw_sha256,
    )
    web = next(item for item in document["images"] if item["service"] == "web")
    web.update(
        source=candidate.source,
        local_tag=candidate.local_tag,
        archive_name=candidate.archive_name,
        expected_revision=candidate.expected_revision,
    )
    return document


def build_archive(base: offline.ReleaseSpec, candidate: offline.ImageSpec) -> dict:
    sandbox = replace(base, release_id="company-ai-candidate")
    record = offline._build_one(offline.RegistryClient(), sandbox, candidate)
    archive = offline.DOWNLOAD_ROOT / sandbox.release_id / candidate.archive_name
    offline._verify_archive(archive, candidate, record)
    return record


def main() -> None:
    if os.environ.get("GITHUB_ACTIONS") != "true":
        raise SystemExit("仅在 CI 中生成待验收归档")
    revision = os.environ["GITHUB_SHA"]
    base = resident_base()
    path = Path("web-release.json")
    mode = os.environ.get("GATEWAY_ONLY", "true")
    if mode == "true":
        manifest, record = active_web_evidence()
        path.write_bytes(manifest)
        Path("web-archive.json").write_bytes(record)
    elif mode == "false":
        web = next_image("web", json.loads(Path("source/web.json").read_bytes()), revision, base)
        created = datetime.fromtimestamp(
            int(subprocess.check_output(["git", "show", "-s", "--format=%ct", "HEAD"])), UTC
        )
        path.write_text(
            json.dumps(web_manifest(web, created), ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
            newline="\n",
        )
    else:
        raise ValueError("公司网关交付范围无效")
    updated = offline.load_release(path)
    gateway = next_image(
        "ai-gateway", json.loads(Path("source/ai-gateway.json").read_bytes()), revision, updated
    )
    if mode == "false":
        Path("web-archive.json").write_text(
            json.dumps(build_archive(updated, web), indent=2) + "\n", encoding="utf-8"
        )
    candidate_map = {
        "status": "candidate",
        "base_manifest_sha256": updated.raw_sha256,
        "unchanged_sources": {
            i.service: i.source for i in updated.images if i.service != "ai-gateway"
        },
        "gateway": build_archive(updated, gateway),
    }
    Path("company-ai-resident.yml").write_text(
        resident_overlay(candidate_map["gateway"]), encoding="utf-8", newline="\n"
    )
    Path("candidate-map.json").write_text(
        json.dumps(candidate_map, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )


if __name__ == "__main__":
    main()
