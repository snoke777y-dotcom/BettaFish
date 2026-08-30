# -*- coding: utf-8 -*-
"""跨平台 bootstrap 启动器测试。"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

PROJECT_ROOT = Path(__file__).resolve().parent.parent
BOOTSTRAP = PROJECT_ROOT / "scripts" / "06_bootstrap"
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(BOOTSTRAP))

import start as bootstrap_start  # noqa: E402


def test_windows_bat_sets_console_utf8_without_app_utf8_mode():
    bat = (BOOTSTRAP / "start_windows.bat").read_text(encoding="utf-8")
    assert "chcp 65001" in bat
    assert "PYTHONIOENCODING=utf-8" in bat
    assert "PYTHONUTF8=" in bat
    assert "PYTHONUTF8=1" not in bat


def test_unix_start_scripts_unset_utf8_mode():
    text = (BOOTSTRAP / "start.sh").read_text(encoding="utf-8")
    assert "PYTHONIOENCODING=utf-8" in text
    assert "unset PYTHONUTF8" in text
    macos = (BOOTSTRAP / "start_macos.sh").read_text(encoding="utf-8")
    assert "start.sh" in macos


def test_dry_run_does_not_set_utf8_mode(capsys):
    rc = bootstrap_start.main(["--dry-run", "--skip-lightrag"])
    assert rc == 0
    out = capsys.readouterr().out
    assert "PYTHONIOENCODING=utf-8" in out
    utf8_line = [line for line in out.splitlines() if line.startswith("PYTHONUTF8=")][0]
    assert utf8_line == "PYTHONUTF8="


def test_wait_for_health_returns_false_if_process_exits():
    proc = MagicMock()
    proc.poll.return_value = 1
    assert (
        bootstrap_start.wait_for_health(
            "http://127.0.0.1:9/health",
            timeout=2,
            interval=0.01,
            process=proc,
        )
        is False
    )


def test_wait_for_health_succeeds_on_http_200():
    resp = MagicMock()
    resp.status = 200
    resp.__enter__.return_value = resp
    resp.__exit__.return_value = False
    with patch("urllib.request.urlopen", return_value=resp):
        assert (
            bootstrap_start.wait_for_health(
                "http://127.0.0.1:9621/health",
                timeout=1,
                interval=0.01,
            )
            is True
        )


def test_lightrag_crash_prints_health_error(capsys, tmp_path, monkeypatch):
    fake_server = tmp_path / "lightrag" / "api" / "lightrag_server.py"
    fake_server.parent.mkdir(parents=True)
    fake_server.write_text("raise SystemExit(1)\n", encoding="utf-8")

    monkeypatch.setattr(bootstrap_start, "LIGHTRAG_SERVER", fake_server)
    monkeypatch.setattr(bootstrap_start, "APP_PY", tmp_path / "missing_app.py")
    monkeypatch.setattr(bootstrap_start, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(os, "chdir", lambda _path: None)

    dead = MagicMock()
    dead.poll.return_value = 1
    dead.wait.return_value = 1
    with patch.object(bootstrap_start, "start_lightrag", return_value=dead):
        rc = bootstrap_start.main(["--skip-app", "--health-timeout", "0.2"])

    assert rc == 1
    assert bootstrap_start.HEALTH_FAIL_MESSAGE in capsys.readouterr().out


def test_start_lightrag_passes_stdio_env_without_utf8_mode():
    env = bootstrap_start.child_stdio_env(
        {"PYTHONUTF8": "1", "PATH": os.environ.get("PATH", "")}
    )
    assert env["PYTHONIOENCODING"] == "utf-8"
    assert "PYTHONUTF8" not in env
    with patch("subprocess.Popen") as popen:
        popen.return_value = MagicMock()
        bootstrap_start.start_lightrag(sys.executable, env)
        kwargs = popen.call_args.kwargs
        assert kwargs["env"]["PYTHONIOENCODING"] == "utf-8"
        assert "PYTHONUTF8" not in kwargs["env"]
