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

"""gettext 国際化補助処理の単体試験を定義するモジュールである。"""

import builtins
import gettext
from pathlib import Path

import pytest

from ptp_wait_ready import core_i18n

class FakeTranslations:
    """setup_gettext() の正常系試験に使用する翻訳オブジェクトである。"""

    def __init__(self) -> None:
        """翻訳オブジェクトの状態を初期化する。

        Examples:
            >>> fake = FakeTranslations()
            >>> fake.install_names is None
            True
        """
        #
        # install() 呼び出し記録領域の初期化
        #
        self.install_names = None

    def gettext(self, message: str) -> str:
        """単数メッセージのダミー翻訳を返す。

        Args:
            message (str): 翻訳対象メッセージである。

        Returns:
            str: ダミー翻訳済みメッセージである。

        Examples:
            >>> FakeTranslations().gettext("hello")
            'translated:hello'
        """
        return f"translated:{message}"

    def ngettext(self, singular: str, plural: str, number: int) -> str:
        """数量に応じたダミー翻訳を返す。

        Args:
            singular (str): 単数形メッセージである。
            plural (str): 複数形メッセージである。
            number (int): 数量である。

        Returns:
            str: 数量に応じて選択したメッセージである。

        Examples:
            >>> FakeTranslations().ngettext("one", "many", 2)
            'many'
        """
        return singular if number == 1 else plural

    def install(self, names=None) -> None:
        """builtins 登録要求を記録する。

        Args:
            names (object): gettext が登録する追加関数名である。

        Examples:
            >>> fake = FakeTranslations()
            >>> fake.install(names=("ngettext",))
            >>> fake.install_names
            ('ngettext',)
        """
        #
        # install() 呼び出し引数の保存
        #
        self.install_names = names


def test_substitute_gnu_vars_replaces_known_and_preserves_unknown() -> None:
    """既知変数だけを展開し未知変数を保持することを確認する。

    Examples:
        >>> True
        True
    """
    #
    # GNU 形式変数展開結果の確認
    #
    result = core_i18n._substitute_gnu_vars(
        "${prefix}/${unknown}",
        {"prefix": "/opt"},
    )

    assert result == "/opt/${unknown}"


def test_compute_default_locale_dir_expands_config(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """configure 設定値から locale directory を展開することを確認する。

    Args:
        monkeypatch (pytest.MonkeyPatch): pytest の monkeypatch fixture である。

    Examples:
        >>> True
        True
    """
    #
    # configure 相当設定値の差し替え
    #
    monkeypatch.setattr(core_i18n._config, "PREFIX", "/opt/ptp")
    monkeypatch.setattr(core_i18n._config, "EXEC_PREFIX", "${prefix}")
    monkeypatch.setattr(core_i18n._config, "DATAROOTDIR", "${prefix}/share")
    monkeypatch.setattr(core_i18n._config, "LOCALEDIR", "${datarootdir}/locale")

    #
    # locale directory 展開結果の確認
    #
    assert core_i18n._compute_default_locale_dir() == Path(
        "/opt/ptp/share/locale"
    )


def test_compute_default_locale_dir_falls_back_for_unresolved_vars(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """未解決変数が残る場合に安全な既定パスへ戻ることを確認する。

    Args:
        monkeypatch (pytest.MonkeyPatch): pytest の monkeypatch fixture である。

    Examples:
        >>> True
        True
    """
    #
    # 未解決変数を含む configure 相当設定値の差し替え
    #
    monkeypatch.setattr(core_i18n._config, "PREFIX", "/srv/ptp")
    monkeypatch.setattr(core_i18n._config, "EXEC_PREFIX", "${prefix}")
    monkeypatch.setattr(core_i18n._config, "DATAROOTDIR", "${unknown}/share")
    monkeypatch.setattr(core_i18n._config, "LOCALEDIR", "${unknown}/locale")

    #
    # fallback 後の locale directory の確認
    #
    assert core_i18n._compute_default_locale_dir() == Path(
        "/srv/ptp/share/locale"
    )


def test_setup_gettext_uses_requested_parameters_without_builtins(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """明示引数を gettext.translation() に渡すことを確認する。

    Args:
        monkeypatch (pytest.MonkeyPatch): pytest の monkeypatch fixture である。

    Examples:
        >>> True
        True
    """
    #
    # gettext.translation() 呼び出し記録領域の初期化
    #
    fake_translation = FakeTranslations()
    captured = {}

    def fake_gettext_translation(**kwargs):
        captured.update(kwargs)
        return fake_translation

    monkeypatch.setattr(gettext, "translation", fake_gettext_translation)

    #
    # builtins 登録なしで gettext を初期化
    #
    gettext_fn, ngettext_fn = core_i18n.setup_gettext(
        domain="custom-domain",
        locale_dir="/tmp/locale",
        languages=("ja", "en"),
        install_into_builtins=False,
    )

    #
    # gettext 引数と返却 callable の確認
    #
    assert captured == {
        "domain": "custom-domain",
        "localedir": "/tmp/locale",
        "languages": ["ja", "en"],
        "fallback": True,
    }
    assert gettext_fn("hello") == "translated:hello"
    assert ngettext_fn("one", "many", 2) == "many"
    assert fake_translation.install_names is None


def test_setup_gettext_uses_config_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    """domain と locale directory の既定値を設定から取得することを確認する。

    Args:
        monkeypatch (pytest.MonkeyPatch): pytest の monkeypatch fixture である。

    Examples:
        >>> True
        True
    """
    #
    # gettext.translation() 呼び出し記録領域の初期化
    #
    captured = {}

    def fake_gettext_translation(**kwargs):
        captured.update(kwargs)
        return FakeTranslations()

    monkeypatch.setattr(core_i18n._config, "DOMAIN", "ptp-test")
    monkeypatch.setattr(
        core_i18n,
        "_compute_default_locale_dir",
        lambda: Path("/configured/locale"),
    )
    monkeypatch.setattr(gettext, "translation", fake_gettext_translation)

    #
    # 既定値を使用した gettext 初期化
    #
    core_i18n.setup_gettext(install_into_builtins=False)

    assert captured["domain"] == "ptp-test"
    assert captured["localedir"] == "/configured/locale"
    assert captured["languages"] is None


def test_setup_gettext_falls_back_to_nulltranslations(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """gettext 初期化例外時に NullTranslations へ fallback することを確認する。

    Args:
        monkeypatch (pytest.MonkeyPatch): pytest の monkeypatch fixture である。

    Examples:
        >>> True
        True
    """
    #
    # gettext.translation() 失敗動作の設定
    #
    def raise_translation_error(**kwargs):
        raise OSError("catalog failure")

    monkeypatch.setattr(gettext, "translation", raise_translation_error)

    #
    # fallback 翻訳関数の取得
    #
    gettext_fn, ngettext_fn = core_i18n.setup_gettext(
        domain="ptp-test",
        locale_dir="/missing",
        install_into_builtins=False,
    )

    assert gettext_fn("hello") == "hello"
    assert ngettext_fn("one", "many", 2) == "many"


def test_setup_gettext_installs_callables_into_builtins(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """install_into_builtins 指定時に翻訳関数を builtins へ登録することを確認する。

    Args:
        monkeypatch (pytest.MonkeyPatch): pytest の monkeypatch fixture である。

    Examples:
        >>> True
        True
    """
    #
    # 翻訳オブジェクトの差し替え
    #
    fake_translation = FakeTranslations()
    monkeypatch.setattr(
        gettext,
        "translation",
        lambda **kwargs: fake_translation,
    )

    #
    # builtins の既存状態を pytest に管理させる
    #
    monkeypatch.setattr(builtins, "_", None, raising=False)
    monkeypatch.setattr(builtins, "ngettext", None, raising=False)

    #
    # builtins 登録を伴う gettext 初期化
    #
    gettext_fn, ngettext_fn = core_i18n.setup_gettext(
        install_into_builtins=True,
    )

    assert builtins._ is gettext_fn
    assert builtins.ngettext is ngettext_fn
    assert fake_translation.install_names == ("ngettext",)
