"""共享 UAT 常驻 AI 的即时只读检查。由部署用户通过固定别名在服务器运行。"""

from __future__ import annotations

import http.client
import json
import os
import re
import shutil
import socket
import subprocess
import sys

ROLES = ("worker-cpu-1", "worker-cpu-2", "worker-ai")
SERVICES = (*ROLES, "api", "postgres", "ai-gateway", "nginx", "loopback-proxy")
PROJECT = "smartscan-uat"
GIB = 1024**3

# 只让容器内部生产加载器判断策略，不把供应商配置或环境变量带回巡检进程。
GATEWAY_POLICY = """from app.providers import load_provider_registry
registry = load_provider_registry()
definition = registry.get("company-uat-trial").definition
print(int(
    registry.enabled_count == registry.ready_count == 1
    and definition.enabled and definition.model == "Citie-m8p"
    and definition.capabilities == {"image_classification", "document_understanding", "ocr"}
    and definition.requests_per_minute == 12 and definition.concurrency_limit == 1
    and definition.max_retries == 0
    and definition.max_cost_per_request_microusd == definition.daily_cost_limit_microusd == 0
))"""
WORKER_POLICY = """import os
print(int(os.getenv("SMARTSCAN_JOB_RETRY_BASE_SECONDS") == "61"))"""

# 已在退避期的任务与到期未领取的积压分开统计。熔断到期后由下一次请求探测。
QUERY = """
BEGIN READ ONLY;
SET LOCAL statement_timeout='5s';
WITH q AS (
 SELECT kind='ai_enhancement' AS ai,
 count(*) FILTER(WHERE status IN ('queued','failed_retryable') AND available_at<=now()) AS due,
 count(*) FILTER(WHERE status='failed_retryable' AND available_at>now()) AS deferred,
 coalesce(floor(extract(epoch FROM (now()-min(available_at)
  FILTER(WHERE status IN ('queued','failed_retryable') AND available_at<=now())))),0) AS wait_s,
 count(*) FILTER(WHERE status IN ('baseline_processing','optional_enhancing')
  AND (lease_until IS NULL OR lease_until<now())) AS expired
 FROM processing_jobs
 WHERE status IN ('queued','failed_retryable','baseline_processing','optional_enhancing')
 GROUP BY 1
), h AS (
 SELECT split_part(worker_id,':',1)='ai' AS ai,
 CASE WHEN worker_id LIKE 'ai:%' THEN split_part(worker_id,':',2)
      ELSE split_part(worker_id,':',1) END AS host,
 -- 只读事务开始后仍可能提交心跳。按聚合读取时刻计时，保留真正的未来时间告警。
 floor(extract(epoch FROM (clock_timestamp()-max(heartbeat_at)))) AS age
 FROM worker_heartbeats
 WHERE heartbeat_at>=now()-interval '120 seconds'
 GROUP BY 1,2
)
SELECT json_build_object(
 'heartbeat',(SELECT json_object_agg(CASE WHEN ai THEN 'ai:' ELSE '' END || host, age) FROM h),
 'queue',(SELECT json_object_agg(CASE WHEN ai THEN 'ai' ELSE 'cpu' END, to_jsonb(q)-'ai') FROM q),
 'circuit',(SELECT CASE WHEN circuit_state='open' AND open_until<=now()
   THEN 'probe_due' ELSE circuit_state END FROM ai_provider_states WHERE provider_id='company-uat-trial'),
 'ai_failed_24h',(SELECT count(*) FROM ai_provider_calls WHERE status='failed'
   AND provider_id='company-uat-trial' AND started_at>=now()-interval '24 hours')
);
COMMIT;
"""


def docker(*args: str) -> str:
    return subprocess.check_output(
        ["/usr/bin/docker", *args], text=True, timeout=12, stderr=subprocess.DEVNULL
    ).strip()


def running() -> dict[str, str]:
    rows = docker(
        "ps",
        "--filter",
        f"label=com.docker.compose.project={PROJECT}",
        "--format",
        '{{.Label "com.docker.compose.service"}} {{.ID}}',
    )
    services = {}
    for line in rows.splitlines():
        name, cid = line.split()
        if name not in SERVICES or name in services or not re.fullmatch("[a-f0-9]{12}", cid):
            raise ValueError
        services[name] = cid
    if set(services) != set(SERVICES):
        raise ValueError
    return services


def summarize(db: dict, hosts: dict, free: int) -> dict:
    issues = []
    ages = {}
    for name in ROLES:
        key = ("ai:" if name == "worker-ai" else "") + hosts[name]
        age = (db["heartbeat"] or {}).get(key)
        if age is not None and type(age) is not int:
            raise ValueError
        ages[name] = age
        # 方向推理等长请求期间 AI Worker 只在子任务之间刷新心跳。
        if age is None or age < 0 or age > (120 if name == "worker-ai" else 45):
            issues.append(name + "_heartbeat")
    queues = {}
    for role in ("cpu", "ai"):
        q = (db["queue"] or {}).get(role, {"due": 0, "deferred": 0, "wait_s": 0, "expired": 0})
        queues[role] = {k: int(q[k]) for k in ("due", "deferred", "wait_s", "expired")}
        if q["expired"] or q["wait_s"] > 300:
            issues.append(role + "_queue")
    circuit = db["circuit"]
    if circuit not in (None, "closed", "open", "half_open", "probe_due"):
        raise ValueError
    if circuit in ("open", "probe_due", "half_open"):
        issues.append("circuit_" + circuit)
    if free < 250 * GIB:
        issues.append("storage_stop" if free < 200 * GIB else "storage_warning")
    return {
        "issues": issues,
        "heartbeat_age_s": ages,
        "queues": queues,
        "circuit": circuit,
        "ai_failed_24h": int(db["ai_failed_24h"]),
        "free_gib": free // GIB,
    }


def snapshot() -> dict:
    if (
        socket.gethostname() != "ctiecaiserver"
        or os.getuid() != 1000
        or subprocess.check_output(["/usr/bin/id", "-un"], text=True).strip() != "szhzx"
    ):
        raise ValueError
    services = running()
    hosts = {}
    cpu = memory = 0
    restarts = {}
    restart_drift = []
    for name, cid in services.items():
        row = docker(
            "container",
            "inspect",
            "--format",
            "{{.Config.Hostname}} {{.State.Running}} {{.State.OOMKilled}} {{.RestartCount}} "
            "{{.HostConfig.NanoCpus}} {{.HostConfig.Memory}} {{.HostConfig.PidsLimit}} "
            '{{with index .State "Health"}}{{.Status}}{{else}}none{{end}} '
            "{{.HostConfig.RestartPolicy.Name}}:{{.HostConfig.RestartPolicy.MaximumRetryCount}}",
            cid,
        ).split()
        host, up, oom, count, cpus, mem, pids, health, policy = row
        if name in ROLES and policy != "on-failure:3":
            restart_drift.append(name + "_restart_policy")
        if up != "true" or oom != "false" or min(int(cpus), int(mem), int(pids)) <= 0:
            raise ValueError
        if name in ("api", "postgres", "nginx", "loopback-proxy") and health != "healthy":
            raise ValueError
        if health not in ("healthy", "none"):
            raise ValueError
        hosts[name] = host
        cpu += int(cpus)
        memory += int(mem)
        restarts[name] = int(count)
    if len({hosts[k] for k in ROLES}) != len(ROLES):
        raise ValueError
    if cpu > 8 * 10**9 or memory > 16 * GIB:
        raise ValueError
    db = json.loads(
        docker(
            "exec",
            services["postgres"],
            "psql",
            "-X",
            "-w",
            "-U",
            "smartscan",
            "-d",
            "smartscan",
            "-Atq",
            "-v",
            "ON_ERROR_STOP=1",
            "-c",
            QUERY,
        )
    )
    report = summarize(db, hosts, shutil.disk_usage("/mnt/data").free)
    report["issues"].extend(restart_drift)
    for path, expected in [
        ("/smartscan/api/health", 200),
        ("/smartscan/api/v1/internal/ai-media", 404),
    ]:
        conn = http.client.HTTPConnection("127.0.0.1", 8077, timeout=4)
        try:
            conn.request("GET", path)
            if conn.getresponse().status != expected:
                report["issues"].append("entry")
        finally:
            conn.close()
    probe = """import json,urllib.request
h=json.load(urllib.request.build_opener(urllib.request.ProxyHandler({})).open('http://ai-gateway:8010/health',timeout=4))
print(int(h['execution_mode']=='provider' and h['status']=='ok' and h['enabled_count']==h['ready_count']==1))"""
    if docker("exec", services["api"], "python", "-B", "-c", probe) != "1":
        report["issues"].append("gateway")
    for service, program, issue in (
        ("ai-gateway", GATEWAY_POLICY, "gateway_policy"),
        ("worker-ai", WORKER_POLICY, "worker_retry_policy"),
    ):
        result = docker("exec", services[service], "python", "-B", "-c", program)
        if result not in ("0", "1"):
            raise ValueError
        if result == "0":
            report["issues"].append(issue)
    if running() != services:
        raise ValueError
    for name, count in restarts.items():
        if count:
            report["issues"].append(name + "_restarts")
    report.update(restarts=restarts, limit_vcpu=cpu / 10**9, limit_memory_mib=memory // (2**20))
    return report


if __name__ == "__main__":
    try:
        if len(sys.argv) != 1:
            raise ValueError
        result = snapshot()
    except (
        OSError,
        ValueError,
        TypeError,
        KeyError,
        subprocess.SubprocessError,
        http.client.HTTPException,
    ):
        print('{"status":"unverified"}')
        sys.exit(2)
    result["status"] = "attention" if result["issues"] else "passed"
    print(json.dumps(result, sort_keys=True))
    sys.exit(int(bool(result["issues"])))
