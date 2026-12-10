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

"""外部コマンド実行境界の単体テストを提供するモジュールである。"""

import subprocess

import pytest

import ptp_wait_ready.ptp_wait_ready as target


def test_run_command_returns_completed_process(monkeypatch: pytest.MonkeyPatch) -> None:
    """外部コマンド正常終了時に実行結果を返すことを確認する。

    Args:
        monkeypatch (pytest.MonkeyPatch): pytest の monkeypatch fixture である。

    Examples:
        >>> True
        True
    """
    #
    # subprocess.run 正常応答の設定
    #
    expected = subprocess.CompletedProcess(("cmd",), 0, "ok", "")
    monkeypatch.setattr(target.subprocess, "run", lambda *args, **kwargs: expected)

    #
    # 正常終了結果の確認
    #
    assert target.run_command(("cmd",), 1.0) is expected


def test_run_command_converts_timeout(monkeypatch: pytest.MonkeyPatch) -> None:
    """command timeout を CommandExecutionError へ変換することを確認する。

    Args:
        monkeypatch (pytest.MonkeyPatch): pytest の monkeypatch fixture である。

    Examples:
        >>> True
        True
    """
    #
    # timeout を発生させる subprocess.run の設定
    #
    def raise_timeout(*args: object, **kwargs: object) -> None:
        """subprocess timeout を送出する。

        Args:
            args (object): 未使用の位置引数である。
            kwargs (object): 未使用のキーワード引数である。

        Raises:
            subprocess.TimeoutExpired: 常に送出する。

        Examples:
            >>> True
            True
        """
        raise subprocess.TimeoutExpired("cmd", 1.0)

    monkeypatch.setattr(target.subprocess, "run", raise_timeout)

    #
    # timeout 例外変換の確認
    #
    with pytest.raises(target.CommandExecutionError, match="timed out"):
        target.run_command(("cmd",), 1.0)


def test_run_command_converts_oserror(monkeypatch: pytest.MonkeyPatch) -> None:
    """OS error を CommandExecutionError へ変換することを確認する。

    Args:
        monkeypatch (pytest.MonkeyPatch): pytest の monkeypatch fixture である。

    Examples:
        >>> True
        True
    """
    #
    # OSError を発生させる subprocess.run の設定
    #
    def raise_oserror(*args: object, **kwargs: object) -> None:
        """OS error を送出する。

        Args:
            args (object): 未使用の位置引数である。
            kwargs (object): 未使用のキーワード引数である。

        Raises:
            OSError: 常に送出する。

        Examples:
            >>> True
            True
        """
        raise OSError("not found")

    monkeypatch.setattr(target.subprocess, "run", raise_oserror)

    #
    # OS error 例外変換の確認
    #
    with pytest.raises(target.CommandExecutionError, match="Failed to execute"):
        target.run_command(("cmd",), 1.0)
