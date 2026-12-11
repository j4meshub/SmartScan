"""为主线发布的 AI Gateway 单独生成待验收的离线归档。"""

import json
import os
from dataclasses import replace
from pathlib import Path

from tools import smartscan_offline_images as offline
from tools.generate_container_manifest import build_entry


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
    base = offline.load_release()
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
