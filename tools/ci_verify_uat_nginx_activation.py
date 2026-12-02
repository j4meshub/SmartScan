"""在一次性Linux root环境验证Nginx激活资产的真实权限与状态机。"""

from __future__ import annotations

import json
import os
import shutil
import stat
import sys
from pathlib import Path

ROOT = Path(os.environ["GITHUB_WORKSPACE"])
sys.path.insert(0, str(ROOT))

from deploy.ops import smartscan_uatctl as uatctl


class Runner:
    def __init__(self) -> None:
        self.calls: list[list[str]] = []

    def run(self, arguments: list[str], **_kwargs) -> str:
        self.calls.append(arguments)
        return ""

    def run_result(self, arguments: list[str], **_kwargs) -> uatctl.CommandResult:
        self.calls.append(arguments)
        return uatctl.CommandResult(0, "", "")


def assert_file(path: Path, mode: int) -> None:
    info = path.stat()
    assert path.is_file() and not path.is_symlink()
    assert info.st_uid == 0 and info.st_gid == 0
    assert stat.S_IMODE(info.st_mode) == mode
    assert info.st_nlink == 1


def main() -> None:
    base = Path("/tmp/smartscan-uat-nginx-activation")
    shutil.rmtree(base, ignore_errors=True)
    config = base / "etc/smartscan/uat"
    data = base / "mnt/data/smartscan/uat"
    upload = base / "home/szhzx/smartscan-uat-offline-images"
    libexec = base / "usr/local/libexec/smartscan"
    nginx = base / "etc/nginx"
    for path in (config, data, upload, libexec, nginx / "sites-available", nginx / "snippets"):
        path.mkdir(parents=True, mode=0o700)
    template = libexec / "shared-8077-smartscan-location.conf"
    template.write_text(
        "location = /smartscan { return 308 /smartscan/; }\n"
        "location ^~ /smartscan/ { proxy_pass http://127.0.0.1:18082/; }\n",
        encoding="utf-8",
    )
    template.chmod(0o644)
    uatctl.INSTALLED_ASSET_SHA256["shared-8077-smartscan-location.conf"] = uatctl._sha256(template)
    target = nginx / "sites-available/fastapi_8077.conf"
    original = "server {\n    listen 8077;\n    location = /existing-health { return 204; }\n}\n"
    target.write_text(original, encoding="utf-8")
    target.chmod(0o644)
    paths = uatctl.Paths(
        config_root=config,
        data_root=data,
        upload_root=upload,
        state_file=config / "uatctl-state.json",
        activation_plan=config / "nginx-activation.json",
        staged_nginx=config / "nginx-smartscan-8077.locations.conf",
        prepared_nginx_config=config / "nginx-8077-server.updated.conf",
        nginx_backup=config / "nginx-8077-server.original.conf",
        nginx_rollback_evidence=config / "nginx-rollback-evidence.json",
        active_nginx=nginx / "snippets/smartscan-uat-8077.locations.conf",
        nginx_server_config=target,
        nginx_enabled_config=target,
        nginx_template=template,
        shared_entry_evidence=config / "shared-entry-evidence.json",
        basic_uat_evidence=upload / "basic-uat-evidence.json",
        basic_uat_binding=upload / "basic-uat-binding.json",
        basic_uat_receipt=config / "basic-uat-receipt.json",
    )
    runner = Runner()
    controller = uatctl.Controller(paths, runner, root_uid=0, deploy_uid=0)
    for step in (
        "preflight",
        "storage_verified",
        "models_verified",
        "config_verified",
        "release_accepted",
        "images_imported",
        "images_verified",
        "identities_verified",
        "ownership_applied",
        "database_started",
        "database_verified",
        "migrations_completed",
        "core_started",
        "core_verified",
        "ocr_smoke_verified",
    ):
        controller._record(step)
    controller._wait_core_health = lambda: None
    controller._nginx_baseline_probe = lambda: {
        "path": "/",
        "status": 404,
        "location_sha256": uatctl.hashlib.sha256(b"").hexdigest(),
    }
    controller.stage_nginx()
    controller.activate_nginx()
    assert_file(paths.activation_plan, 0o600)
    assert_file(paths.prepared_nginx_config, 0o600)
    assert_file(paths.nginx_backup, 0o600)
    assert_file(paths.staged_nginx, 0o600)
    assert_file(paths.active_nginx, 0o644)
    plan = json.loads(paths.activation_plan.read_text(encoding="utf-8"))
    assert uatctl._sha256(paths.nginx_backup) == plan["current_sha256"]
    assert uatctl._sha256(target) == plan["updated_sha256"]
    assert (
        target.read_text(encoding="utf-8").replace(f"    {uatctl.NGINX_INCLUDE_LINE}\n", "", 1)
        == original
    )
    assert runner.calls == [
        ["/usr/sbin/nginx", "-t"],
        ["/usr/sbin/nginx", "-s", "reload"],
    ]
    state = controller.status()
    assert state["next_required"] == "shared_entry_verified"
    assert "nginx_activated" in state["completed"]
    shutil.rmtree(base)
    print(
        json.dumps(
            {
                "status": "passed",
                "root_permissions": True,
                "nginx_assets_generated": True,
                "next_required": "shared_entry_verified",
            },
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
