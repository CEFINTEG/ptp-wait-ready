# -*- mode: python; coding: utf-8; line-endings: unix -*-
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 National Institute of Advanced Industrial Science and Technology (AIST)
#
# This file is distributed under the two-clause BSD license.
# For the full text of the license, see the LICENSE file in the project root directory.
# このファイルは2条項BSDライセンスの下で配布されています。
# ライセンス全文はプロジェクト直下の LICENSE を参照してください。
#
# OpenAI's ChatGPT partially generated this code.
# Author has modified some parts.
# OpenAIのChatGPTがこのコードの一部を生成しました。
# 著者が修正している部分があります。
"""
ptp_wait_ready パッケージの初期化モジュール。
"""
from __future__ import annotations

import importlib
from typing import Any, Dict, TYPE_CHECKING

from ._config import PACKAGE_VERSION

__all__ = [
    "core_i18n",
    "cli",
]

__version__ = PACKAGE_VERSION

# 型チェッカー向けに参照可能化 ( 実行時には import されない )
if TYPE_CHECKING:
    from . import core_i18n as core_i18n
    from . import cli as cli

# 遅延 import マップ
_SUBMODULES: Dict[str, str] = {name: f".{name}" for name in __all__}

def __getattr__(name: str) -> Any:
    mod = _SUBMODULES.get(name)
    if mod is not None:
        return importlib.import_module(mod, __name__)
    try:
        return importlib.import_module(f".{name}", __name__)
    except ModuleNotFoundError as exc:
        if exc.name in {f"{__name__}.{name}", name}:
            raise AttributeError(f"module {__name__!r} has no attribute {name!r}") from exc
        raise

def __dir__() -> list[str]:
    return sorted(list(globals().keys()) + __all__)
