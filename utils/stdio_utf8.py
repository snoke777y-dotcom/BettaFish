# -*- coding: utf-8 -*-
"""控制台标准流 UTF-8 适配（不改变应用编码）。

Windows 中文系统默认代码页是 GBK。LightRAG 等程序在启动横幅里打印 emoji
（例如 U+1F4E1 📡）时，会触发::

    UnicodeEncodeError: 'gbk' codec can't encode character '\\U0001f4e1'

本模块只调整 stdin/stdout/stderr 的编码，以及子进程的 ``PYTHONIOENCODING``。
**不会**设置 ``PYTHONUTF8=1``，因此 ``open()`` 默认编码、locale、文件系统
编码保持系统原样。
"""

from __future__ import annotations

import os
import sys
from typing import Mapping, MutableMapping, Optional


def configure_stdio(*, errors: str = "replace") -> None:
    """把当前进程的标准流切到 UTF-8，失败时忽略（非 TTY / 已关闭的流）。"""
    for name in ("stdin", "stdout", "stderr"):
        stream = getattr(sys, name, None)
        reconfigure = getattr(stream, "reconfigure", None)
        if stream is None or reconfigure is None:
            continue
        try:
            reconfigure(encoding="utf-8", errors=errors)
        except (OSError, ValueError, AttributeError, TypeError):
            continue


def child_stdio_env(
    base: Optional[Mapping[str, str]] = None,
) -> MutableMapping[str, str]:
    """构造子进程环境：stdio 用 UTF-8，但不启用 Python UTF-8 mode。"""
    env: MutableMapping[str, str] = dict(os.environ if base is None else base)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUNBUFFERED"] = "1"
    # UTF-8 mode 会改变 open()/locale/filesystem 编码，明确排除。
    env.pop("PYTHONUTF8", None)
    env.pop("PYTHONUTF8MODE", None)
    return env
