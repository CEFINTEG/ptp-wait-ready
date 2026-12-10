# -*- mode: python; coding: utf-8; line-endings: unix -*-
# SPDX-License-Identifier: BSD-2-Clause
#
# Copyright (c) 2026 National Institute of Advanced Industrial Science and Technology (AIST)
# This file is distributed under the two-clause BSD license.
# For the full text of the license, see the LICENSE file in the project root directory.
# このファイルは2条項BSDライセンスの下で配布されています。
# ライセンス全文はプロジェクト直下の LICENSE を参照してください。
#
# OpenAI's ChatGPT partially generated this code.
# Author has modified some parts.
# OpenAIのChatGPTがこのコードの一部を生成しました。
# 著者が修正している部分があります。

"""ptp_wait_ready パッケージ初期化処理の単体試験を定義するモジュールである。"""

import types

import pytest

import ptp_wait_ready
from ptp_wait_ready import _config


def test_package_version_is_defined() -> None:
    """パッケージバージョンが定義されていることを確認する。

    Examples:
        >>> True
        True
    """
    #
    # パッケージバージョン定義の確認
    #
    assert ptp_wait_ready.__version__ == _config.PACKAGE_VERSION


def test_package_dir_contains_public_submodules() -> None:
    """dir() の結果に公開サブモジュールが含まれることを確認する。

    Examples:
        >>> True
        True
    """
    #
    # 公開サブモジュール一覧の確認
    #
    package_names = dir(ptp_wait_ready)

    assert "core_i18n" in package_names
    assert "cli" in package_names


def test_package_getattr_imports_known_submodule(monkeypatch: pytest.MonkeyPatch) -> None:
    """公開サブモジュール参照時に遅延 import することを確認する。

    Args:
        monkeypatch (pytest.MonkeyPatch): pytest の monkeypatch fixture である。

    Examples:
        >>> True
        True
    """
    #
    # importlib.import_module() 呼び出し記録領域の初期化
    #
    sentinel = types.ModuleType("sentinel")
    captured = {}

    def fake_import_module(name, package):
        captured["args"] = (name, package)
        return sentinel

    monkeypatch.setattr(ptp_wait_ready.importlib, "import_module", fake_import_module)

    #
    # 公開サブモジュールの遅延 import 確認
    #
    result = ptp_wait_ready.__getattr__("core_i18n")

    assert result is sentinel
    assert captured["args"] == (".core_i18n", "ptp_wait_ready")


def test_package_getattr_raises_attribute_error_for_unknown_module(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """存在しないサブモジュール参照時に AttributeError を送出することを確認する。

    Args:
        monkeypatch (pytest.MonkeyPatch): pytest の monkeypatch fixture である。

    Examples:
        >>> True
        True
    """
    #
    # 対象モジュール自体が存在しない import error の生成
    #
    def fake_import_module(name, package):
        error = ModuleNotFoundError("not found")
        error.name = f"{package}.missing"
        raise error

    monkeypatch.setattr(ptp_wait_ready.importlib, "import_module", fake_import_module)

    #
    # Python attribute protocol への変換確認
    #
    with pytest.raises(AttributeError, match="has no attribute 'missing'"):
        ptp_wait_ready.__getattr__("missing")


def test_package_getattr_preserves_nested_module_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """サブモジュール内部依存の ModuleNotFoundError を隠さないことを確認する。

    Args:
        monkeypatch (pytest.MonkeyPatch): pytest の monkeypatch fixture である。

    Examples:
        >>> True
        True
    """
    #
    # サブモジュール内部依存欠落を表す import error の生成
    #
    def fake_import_module(name, package):
        error = ModuleNotFoundError("dependency missing")
        error.name = "external_dependency"
        raise error

    monkeypatch.setattr(ptp_wait_ready.importlib, "import_module", fake_import_module)

    #
    # 内部依存エラーがそのまま上位へ伝播することの確認
    #
    with pytest.raises(ModuleNotFoundError) as exc_info:
        ptp_wait_ready.__getattr__("optional_component")

    assert exc_info.value.name == "external_dependency"
