"""为主线发布的 AI Gateway 单独生成待验收的离线归档。"""

import hashlib
import json
import os
from dataclasses import replace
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


def build_candidate(entry: dict, revision: str) -> dict:
    expected = build_entry(
        service="ai-gateway",
        image="ghcr.io/j4meshub/smartscan-ai-gateway",
        digest=entry["digest"],
        source_commit=revision,
        sbom_artifact="container-evidence-ai-gateway",
    )
    if entry != expected:
        raise ValueError("发布条目与公司 AI 网关候选不一致")
    base = trial_base()
    previous = next(image for image in base.images if image.service == "ai-gateway")
    digest = expected["digest"]
    short = digest.removeprefix("sha256:")[:12]
    candidate = replace(
        previous,
        source=expected["immutable_ref"],
        source_digest=digest,
        expected_revision=revision,
        archive_name=f"smartscan-ai-gateway-{short}-linux-amd64.docker.tar",
        local_tag=f"smartscan-uat-ai-gateway:sha256-{short}",
    )
    if digest == previous.source_digest:
        raise ValueError("网关候选与已有基线相同")
    sandbox = replace(base, release_id="company-ai-candidate")
    record = offline._build_one(offline.RegistryClient(), sandbox, candidate)
    archive = offline.DOWNLOAD_ROOT / sandbox.release_id / candidate.archive_name
    offline._verify_archive(archive, candidate, record)
    return {
        "status": "candidate",
        "base_manifest_sha256": base.raw_sha256,
        "unchanged_sources": {
            i.service: i.source for i in base.images if i.service != candidate.service
        },
        "gateway": record,
    }


if __name__ == "__main__":
    if os.environ.get("GITHUB_ACTIONS") != "true":
        raise SystemExit("仅在 CI 中生成待验收归档")
    candidate_map = build_candidate(
        json.loads(Path("source/ai-gateway.json").read_bytes()), os.environ["GITHUB_SHA"]
    )
    Path("candidate-map.json").write_text(
        json.dumps(candidate_map, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
