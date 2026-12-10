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

"""CLI エントリポイントの単体試験を定義するモジュールである。"""

import argparse

import pytest

from ptp_wait_ready import cli
from ptp_wait_ready.ptp_wait_ready import ExitCode, PtpWaitError


def _install_common_cli_mocks(monkeypatch: pytest.MonkeyPatch) -> object:
    """CLI の前処理を実機非依存にする共通 mock を設定する。

    Args:
        monkeypatch (pytest.MonkeyPatch): pytest の monkeypatch fixture である。

    Returns:
        object: create_runtime_config() が返すダミー設定である。

    Examples:
        >>> True
        True
    """
    #
    # CLI 前処理用ダミー値の生成
    #
    args = argparse.Namespace(verbose=False, config=None)
    config = object()

    #
    # 実機非依存化のための前処理関数差し替え
    #
    monkeypatch.setattr(cli, "setup_gettext", lambda: None)
    monkeypatch.setattr(cli, "parse_node_args", lambda argv: args)
    monkeypatch.setattr(cli, "configure_logging", lambda verbose: None)
    monkeypatch.setattr(cli, "create_node_runtime_config", lambda parsed_args: config)
    monkeypatch.setattr(cli, "log_node_runtime_config", lambda runtime_config, config_path: None)

    return config


def test_main_returns_success_and_logs_result(monkeypatch: pytest.MonkeyPatch) -> None:
    """readiness 成立時に SUCCESS を返して結果ログ処理を呼ぶことを確認する。

    Args:
        monkeypatch (pytest.MonkeyPatch): pytest の monkeypatch fixture である。

    Examples:
        >>> True
        True
    """
    #
    # CLI 共通 mock の設定
    #
    config = _install_common_cli_mocks(monkeypatch)
    node_result = object()
    captured = {}

    #
    # readiness 正常終了経路の設定
    #
    monkeypatch.setattr(
        cli,
        "run_node_readiness_check",
        lambda runtime_config: node_result,
    )

    def fake_log_result(runtime_config, readiness_result):
        captured["values"] = (
            runtime_config,
            readiness_result,
        )

    monkeypatch.setattr(cli, "log_node_readiness_result", fake_log_result)

    #
    # CLI 正常終了の確認
    #
    result = cli.main(["--interface", "eth0"])

    assert result == int(ExitCode.SUCCESS)
    assert captured["values"] == (config, node_result)


def test_main_returns_ptp_wait_error_exit_code(monkeypatch: pytest.MonkeyPatch) -> None:
    """PtpWaitError の終了コードを CLI が返すことを確認する。

    Args:
        monkeypatch (pytest.MonkeyPatch): pytest の monkeypatch fixture である。

    Examples:
        >>> True
        True
    """
    #
    # CLI 共通 mock の設定
    #
    _install_common_cli_mocks(monkeypatch)

    #
    # 運用上の異常を発生させる readiness 処理の設定
    #
    def raise_ptp_wait_error(config):
        raise PtpWaitError("disabled", ExitCode.PORT_DISABLED)

    monkeypatch.setattr(cli, "run_node_readiness_check", raise_ptp_wait_error)

    #
    # PtpWaitError 終了コードの確認
    #
    assert cli.main([]) == int(ExitCode.PORT_DISABLED)


def test_main_returns_130_on_keyboard_interrupt(monkeypatch: pytest.MonkeyPatch) -> None:
    """KeyboardInterrupt 発生時に 130 を返すことを確認する。

    Args:
        monkeypatch (pytest.MonkeyPatch): pytest の monkeypatch fixture である。

    Examples:
        >>> True
        True
    """
    #
    # CLI 共通 mock の設定
    #
    _install_common_cli_mocks(monkeypatch)

    #
    # KeyboardInterrupt を発生させる readiness 処理の設定
    #
    def raise_keyboard_interrupt(config):
        raise KeyboardInterrupt

    monkeypatch.setattr(cli, "run_node_readiness_check", raise_keyboard_interrupt)

    #
    # SIGINT 相当終了コードの確認
    #
    assert cli.main([]) == 130


def test_main_returns_internal_error_on_runtime_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """RuntimeError 発生時に INTERNAL_ERROR を返すことを確認する。

    Args:
        monkeypatch (pytest.MonkeyPatch): pytest の monkeypatch fixture である。

    Examples:
        >>> True
        True
    """
    #
    # CLI 共通 mock の設定
    #
    _install_common_cli_mocks(monkeypatch)

    #
    # RuntimeError を発生させる readiness 処理の設定
    #
    def raise_runtime_error(config):
        raise RuntimeError("runtime failure")

    monkeypatch.setattr(cli, "run_node_readiness_check", raise_runtime_error)

    #
    # 内部異常終了コードの確認
    #
    assert cli.main([]) == int(ExitCode.INTERNAL_ERROR)


def test_main_returns_internal_error_on_unexpected_exception(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """想定外例外発生時に INTERNAL_ERROR を返すことを確認する。

    Args:
        monkeypatch (pytest.MonkeyPatch): pytest の monkeypatch fixture である。

    Examples:
        >>> True
        True
    """
    #
    # CLI 共通 mock の設定
    #
    _install_common_cli_mocks(monkeypatch)

    #
    # 想定外例外を発生させる readiness 処理の設定
    #
    def raise_value_error(config):
        raise ValueError("unexpected failure")

    monkeypatch.setattr(cli, "run_node_readiness_check", raise_value_error)

    #
    # 内部異常終了コードの確認
    #
    assert cli.main([]) == int(ExitCode.INTERNAL_ERROR)


def test_main_returns_configuration_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """利用者設定エラー時にCONFIGURATION_ERRORを返すことを確認する.

    Args:
        monkeypatch (pytest.MonkeyPatch): pytestのmonkeypatch fixtureである。

    Examples:
        >>> True
        True
    """
    #
    # CLI共通mockのうち設定生成処理だけを設定エラーへ差し替え
    #
    _install_common_cli_mocks(monkeypatch)

    def raise_configuration_error(args):
        from ptp_wait_ready.configuration import ConfigurationError
        raise ConfigurationError("invalid configuration")

    monkeypatch.setattr(cli, "create_node_runtime_config", raise_configuration_error)

    assert cli.main([]) == int(ExitCode.CONFIGURATION_ERROR)


def test_main_returns_internal_error_on_schema_resource_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """インストール済みスキーマ異常時にINTERNAL_ERRORを返すことを確認する.

    Args:
        monkeypatch (pytest.MonkeyPatch): pytestのmonkeypatch fixtureである。

    Examples:
        >>> True
        True
    """
    #
    # CLI共通mockのうち設定生成処理だけをスキーマ異常へ差し替え
    #
    _install_common_cli_mocks(monkeypatch)

    def raise_schema_resource_error(args):
        from ptp_wait_ready.configuration import SchemaResourceError
        raise SchemaResourceError("schema failure")

    monkeypatch.setattr(cli, "create_node_runtime_config", raise_schema_resource_error)

    assert cli.main([]) == int(ExitCode.INTERNAL_ERROR)
