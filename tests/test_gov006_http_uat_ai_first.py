from pathlib import Path

ROOT = Path(__file__).parents[1]


def _read(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


def test_gov006_orders_ai_uat_before_https_without_approving_http_production() -> None:
    plan = _read("docs/CODEX_EXECUTION_PLAN.md")
    decision = _read("docs/GOV006_HTTP_UAT_AI_FIRST.md")

    assert "`GOV-006` HTTP UAT、真实AI优先与HTTPS生产门禁 | 完成" in plan
    assert "`OPS-001T` UAT运行态恢复与资源复核 | 完成" in plan
    ai_row = next(line for line in plan.splitlines() if line.startswith("| `AI-UAT-001`"))
    assert "GOV-006, OPS-001T, AI-005, AI-013" in ai_row.split("|")[3]
    assert "`OPS-002A` 内部可信 HTTPS 入口 | 未开始 | AI-UAT-001" in plan
    assert "HTTP阶段不得描述为正式生产" in decision
    assert "Android或iOS连接真实服务器的真机测试" in decision
    assert "企业微信真实租户授权" in decision
    assert "固定HTTPS目标" in decision


def test_gov006_preserves_security_and_records_current_resource_blockers() -> None:
    progress = _read("docs/CODEX_PROGRESS.md")
    deployment = _read("docs/UAT_DEPLOYMENT.md")
    shared_host = _read("docs/SHARED_HOST_DEPLOYMENT.md")

    for document in (progress, deployment):
        assert "CPU Worker" in document
        assert "OOM" in document
        assert "固定200 GiB" in document
        assert "AI" in document

    assert "数百GiB波动" in progress

    assert "公开DNS名称" in shared_host
    assert "不是生产或零信任入口验收" in shared_host
    assert "测试账号" in deployment
    assert "获授权的非敏感数据" in deployment
    assert "企微" in deployment and "HTTPS" in deployment


def test_gov006_public_docs_do_not_disclose_live_host_identifiers() -> None:
    decision = _read("docs/GOV006_HTTP_UAT_AI_FIRST.md")

    for forbidden in ("192.168.8.150", "180.166.51.107", "szhzx.ctiecmis.cn", "/dev/loop2"):
        assert forbidden not in decision
