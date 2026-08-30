# -*- coding: utf-8 -*-
"""启动层编码适配测试：只改 stdio，不改应用编码。"""

from __future__ import annotations

import io
import os
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from utils.stdio_utf8 import child_stdio_env, configure_stdio

SPLASH_LINE = "\n\U0001f4e1 Server Configuration:"


def test_lightrag_splash_emoji_cannot_encode_as_gbk():
    with pytest.raises(UnicodeEncodeError):
        SPLASH_LINE.encode("gbk")


def test_lightrag_splash_emoji_encodes_as_utf8():
    assert "\U0001f4e1".encode("utf-8") in SPLASH_LINE.encode("utf-8")


def test_configure_stdio_does_not_enable_utf8_mode(monkeypatch):
    monkeypatch.delenv("PYTHONUTF8", raising=False)
    before_default = sys.getdefaultencoding()
    configure_stdio()
    assert os.environ.get("PYTHONUTF8") is None
    assert sys.getdefaultencoding() == before_default


def test_configure_stdio_allows_emoji_on_gbk_stdout(monkeypatch):
    buf = io.BytesIO()
    wrapper = io.TextIOWrapper(buf, encoding="gbk", errors="strict")
    monkeypatch.setattr(sys, "stdout", wrapper)
    configure_stdio()
    sys.stdout.write(SPLASH_LINE)
    sys.stdout.flush()
    assert "\U0001f4e1".encode("utf-8") in buf.getvalue()


def test_child_stdio_env_unsets_utf8_mode_and_sets_stdio_encoding(monkeypatch):
    monkeypatch.setenv("PYTHONUTF8", "1")
    monkeypatch.setenv("LANG", "zh_CN.GBK")
    env = child_stdio_env()
    assert env["PYTHONIOENCODING"] == "utf-8"
    assert "PYTHONUTF8" not in env
    assert env.get("LANG") == "zh_CN.GBK"
