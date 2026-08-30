#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""跨平台启动入口（macOS / Linux / Windows 共用）。

Windows GBK 控制台无法输出 LightRAG 启动横幅中的 emoji，导致进程在
``display_splash_screen`` 处崩溃，随后健康检查失败。

本启动器只做两件事：
1. 把控制台/标准流切到 UTF-8（Windows 侧由 start_windows.bat 先 ``chcp 65001``）
2. 启动子进程时设置 ``PYTHONIOENCODING=utf-8``

**不**设置 ``PYTHONUTF8``，应用文件编码、locale 保持不变。
"""

from __future__ import annotations

import argparse
import os
import runpy
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Mapping, Optional, Sequence

BOOTSTRAP_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BOOTSTRAP_DIR.parent.parent

sys.path.insert(0, str(PROJECT_ROOT))

from utils.stdio_utf8 import child_stdio_env, configure_stdio  # noqa: E402

LIGHTRAG_SERVER = PROJECT_ROOT / "lightrag" / "api" / "lightrag_server.py"
APP_PY = PROJECT_ROOT / "app.py"
DEFAULT_LIGHTRAG_PORT = 9621
HEALTH_PATH = "/health"
HEALTH_FAIL_MESSAGE = "[ERROR] LightRAG WebUI/BFF 健康检查失败。"


def resolve_python() -> str:
    if sys.platform == "win32":
        venv_python = PROJECT_ROOT / ".venv" / "Scripts" / "python.exe"
    else:
        venv_python = PROJECT_ROOT / ".venv" / "bin" / "python"
    if venv_python.is_file():
        return str(venv_python)
    return sys.executable


def lightrag_health_url() -> str:
    explicit = os.environ.get("LIGHTRAG_HEALTH_URL")
    if explicit:
        return explicit
    host = os.environ.get("LIGHTRAG_HOST", "127.0.0.1")
    port = (
        os.environ.get("LIGHTRAG_PORT")
        or os.environ.get("LIGHTRAG_SERVER_PORT")
        or str(DEFAULT_LIGHTRAG_PORT)
    )
    return f"http://{host}:{port}{HEALTH_PATH}"


def wait_for_health(
    url: str,
    *,
    timeout: float = 90.0,
    interval: float = 1.0,
    process: Optional[subprocess.Popen] = None,
) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if process is not None and process.poll() is not None:
            return False
        try:
            with urllib.request.urlopen(url, timeout=2) as resp:
                status = getattr(resp, "status", 200)
                if 200 <= int(status) < 500:
                    return True
        except (urllib.error.URLError, TimeoutError, OSError):
            pass
        time.sleep(interval)
    return False


def start_lightrag(python_exe: str, env: Mapping[str, str]) -> subprocess.Popen:
    return subprocess.Popen(
        [python_exe, str(LIGHTRAG_SERVER)],
        cwd=str(PROJECT_ROOT),
        env=dict(env),
    )


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Cross-platform project bootstrap")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print what would be started without launching processes",
    )
    parser.add_argument(
        "--skip-lightrag",
        action="store_true",
        help="Do not start LightRAG even if it is present",
    )
    parser.add_argument(
        "--skip-app",
        action="store_true",
        help="Do not start app.py even if it is present",
    )
    parser.add_argument(
        "--health-timeout",
        type=float,
        default=90.0,
        help="Seconds to wait for LightRAG /health",
    )
    args, extra = parser.parse_known_args(argv)
    args.extra = extra
    return args


def describe_plan(python_exe: str, env: Mapping[str, str], args: argparse.Namespace) -> str:
    lines = [
        f"python={python_exe}",
        f"root={PROJECT_ROOT}",
        f"lightrag={LIGHTRAG_SERVER.is_file() and not args.skip_lightrag}",
        f"app={APP_PY.is_file() and not args.skip_app}",
        f"PYTHONIOENCODING={env.get('PYTHONIOENCODING')}",
        f"PYTHONUTF8={env.get('PYTHONUTF8', '')}",
        f"health_url={lightrag_health_url()}",
    ]
    return "\n".join(lines)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    configure_stdio()
    env = child_stdio_env()
    python_exe = resolve_python()
    os.chdir(PROJECT_ROOT)

    if args.dry_run:
        print(describe_plan(python_exe, env, args))
        return 0

    lightrag_proc: Optional[subprocess.Popen] = None
    try:
        if LIGHTRAG_SERVER.is_file() and not args.skip_lightrag:
            print("Starting LightRAG server...")
            lightrag_proc = start_lightrag(python_exe, env)
            if not wait_for_health(
                lightrag_health_url(),
                timeout=args.health_timeout,
                process=lightrag_proc,
            ):
                print(HEALTH_FAIL_MESSAGE)
                return 1
            print(f"LightRAG is healthy: {lightrag_health_url()}")

        if APP_PY.is_file() and not args.skip_app:
            sys.argv = [str(APP_PY), *args.extra]
            runpy.run_path(str(APP_PY), run_name="__main__")
            return 0

        if lightrag_proc is not None:
            return int(lightrag_proc.wait() or 0)

        print("No app.py or LightRAG server found to start.", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nShutting down...")
        return 130
    finally:
        if lightrag_proc is not None and lightrag_proc.poll() is None:
            lightrag_proc.terminate()
            try:
                lightrag_proc.wait(timeout=8)
            except subprocess.TimeoutExpired:
                lightrag_proc.kill()


if __name__ == "__main__":
    sys.exit(main())
