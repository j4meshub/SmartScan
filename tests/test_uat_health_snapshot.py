"""只读巡检的脱敏与失败路径，不发起网络或模型请求。"""

import json

import pytest

from tools import uat_health_snapshot as check

HOSTS = dict(zip(check.ROLES, ("worker1", "worker2", "worker3"), strict=True))


def evidence():
    return {
        "heartbeat": {"worker1": 45, "worker2": 3, "ai:worker3": 120, "other": 0},
        "queue": {"ai": {"due": 0, "expired": 0, "deferred": 2, "wait_s": 0}},
        "circuit": "closed",
        "ai_failed_24h": 0,
    }


def test_current_cpu_and_ai_must_each_have_fresh_heartbeats():
    db = evidence()
    report = check.summarize(db, HOSTS, 250 * check.GIB)
    assert not report["issues"] and report["queues"]["ai"]["deferred"] == 2
    assert "other" not in json.dumps(report)
    del db["heartbeat"]["worker1"]
    db["heartbeat"]["worker2"] = 46
    db["heartbeat"]["ai:worker3"] = 121
    assert check.summarize(db, HOSTS, 250 * check.GIB)["issues"] == [
        s + "_heartbeat" for s in check.ROLES
    ]


def test_expired_leases_backlog_and_probe_due_are_not_healthy():
    db = evidence()
    db["queue"]["ai"].update(due=1, wait_s=301)
    db["queue"]["cpu"] = {"due": 0, "expired": 1, "deferred": 0, "wait_s": 0}
    db["circuit"] = "probe_due"
    assert check.summarize(db, HOSTS, 200 * check.GIB)["issues"] == [
        "cpu_queue",
        "ai_queue",
        "circuit_probe_due",
        "storage_warning",
    ]
    assert "storage_stop" in check.summarize(db, HOSTS, 200 * check.GIB - 1)["issues"]
    db["circuit"] = "untrusted value"
    with pytest.raises(ValueError):
        check.summarize(db, HOSTS, 300 * check.GIB)


def test_heartbeat_uses_observation_time_and_still_flags_future_values():
    assert "clock_timestamp()-max(heartbeat_at)" in check.QUERY
    db = evidence()
    db["heartbeat"]["ai:worker3"] = -1
    assert check.summarize(db, HOSTS, 260 * check.GIB)["issues"] == ["worker-ai_heartbeat"]


def test_only_expected_running_services(monkeypatch):
    rows = [f"{name} {i:012x}" for i, name in enumerate(check.SERVICES)]
    for group in [rows[:-1], rows + [rows[0]], rows + ["unexpected aaaaaaaaaaaa"]]:
        monkeypatch.setattr(check, "docker", lambda *args, result=group: "\n".join(result))
        with pytest.raises(ValueError):
            check.running()


@pytest.mark.parametrize(
    ("gateway", "worker", "issues"),
    [
        ("1", "1", []),
        ("0", "1", ["gateway_policy"]),
        ("1", "0", ["worker_retry_policy"]),
        ("invalid", "1", None),
    ],
)
def test_read_only_contract(monkeypatch, gateway, worker, issues):
    calls = []

    def fake_docker(*args):
        calls.append(args)
        if args[0] == "ps":
            return "\n".join(f"{name} {i:012x}" for i, name in enumerate(check.SERVICES))
        if args[0] == "container":
            idx = int(args[-1], 16)
            return f"worker{idx + 1} true false 0 1000000000 268435456 64 healthy on-failure:3"
        if args[2] == "psql":
            return json.dumps(evidence())
        if args[-1] == check.GATEWAY_POLICY:
            assert int(args[1], 16) == check.SERVICES.index("ai-gateway")
            return gateway
        if args[-1] == check.WORKER_POLICY:
            assert int(args[1], 16) == check.SERVICES.index("worker-ai")
            return worker
        return "1"

    monkeypatch.setattr(check, "docker", fake_docker)
    monkeypatch.setattr(check.socket, "gethostname", lambda: "ctiecaiserver")
    monkeypatch.setattr(check.os, "getuid", lambda: 1000, raising=False)
    monkeypatch.setattr(check.subprocess, "check_output", lambda *a, **k: "szhzx")
    monkeypatch.setattr(
        check.shutil, "disk_usage", lambda path: type("Space", (), {"free": 260 * check.GIB})
    )

    class Health:
        def __init__(self, host, port, timeout):
            assert (host, port) == ("127.0.0.1", 8077)

        def request(self, method, path):
            assert method == "GET"
            self.status = 404 if "internal" in path else 200

        def getresponse(self):
            return self

        def close(self):
            pass

    monkeypatch.setattr(check.http.client, "HTTPConnection", Health)
    if issues is None:
        with pytest.raises(ValueError):
            check.snapshot()
        return
    report = check.snapshot()
    assert report["issues"] == issues and report["limit_vcpu"] == 8
    assert {args[0] for args in calls} == {"ps", "container", "exec"}
    assert [args[2] for args in calls if args[0] == "exec"] == [
        "psql",
        "python",
        "python",
        "python",
    ]
    assert "BEGIN READ ONLY;" in check.QUERY and "COMMIT;" in check.QUERY
    assert ".Config.Env" not in str(calls) and "chat/completions" not in str(calls)
    assert "worker1" not in json.dumps(report)
