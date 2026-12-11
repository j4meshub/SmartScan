import os
import stat
from pathlib import Path

import pytest
import yaml

from tools import enroll_uat_company_ai_key as enrollment


def test_company_ai_overlay_scopes_raw_key_to_gateway_only():
    compose = Path(__file__).parents[1] / "deploy/compose"
    services = yaml.safe_load((compose / "docker-compose.uat-company-ai.yml").read_bytes())[
        "services"
    ]
    assert services == {
        "ai-gateway": {
            "env_file": [{"path": "/etc/smartscan/uat/company-ai-key.env", "format": "raw"}]
        }
    }
    assert b"company-ai-key.env" not in (compose / "docker-compose.uat.yml").read_bytes()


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
        dest = tmp_path / "company-ai-key.env"
        assert not dest.exists()
        monkeypatch.setattr(enrollment.getpass, "getpass", lambda _: "fixture-$#123")
        enrollment.enroll(directory)
        assert dest.read_bytes() == b"COMPANY_VISION_API_KEY=fixture-$#123\n"
        assert stat.S_IMODE(dest.stat().st_mode) == 0o600
        monkeypatch.setattr(enrollment.getpass, "getpass", lambda _: pytest.fail("不应再次提示"))
        with pytest.raises(FileExistsError):
            enrollment.enroll(directory)
        assert "fixture" not in str(capsys.readouterr())
    finally:
        os.close(directory)
