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

"""pmc 実行および初期接続待機処理の単体テストを提供するモジュールである。"""

import subprocess

import pytest

import ptp_wait_ready.ptp_wait_ready as target


PORT_PROPERTIES_OUTPUT = """
RESPONSE MANAGEMENT PORT_PROPERTIES_NP
    portIdentity clock-1
    portState SLAVE
    timestamping HARDWARE
    interface tsnnic0
"""

TIME_STATUS_OUTPUT = """
RESPONSE MANAGEMENT TIME_STATUS_NP
    master_offset 100
    gmPresent true
    gmIdentity 001122.fffe.334455
"""


def test_execute_pmc_rejects_missing_command(
    monkeypatch: pytest.MonkeyPatch,
    client_config: target.NodeRuntimeConfig,
) -> None:
    """pmc executable 不在時に PmcExecutionError となることを確認する。

    Args:
        monkeypatch (pytest.MonkeyPatch): pytest の monkeypatch fixture である。
        client_config (RuntimeConfig): CLIENT readiness試験用設定である。

    Examples:
        >>> True
        True
    """
    #
    # pmc executable 不在状態の設定
    #
    monkeypatch.setattr(target.shutil, "which", lambda command: None)

    #
    # pmc 実行不能例外の確認
    #
    with pytest.raises(target.PmcExecutionError, match="command not found"):
        target.execute_pmc(client_config, "GET PORT_PROPERTIES_NP")


def test_execute_pmc_converts_command_error(
    monkeypatch: pytest.MonkeyPatch,
    client_config: target.NodeRuntimeConfig,
) -> None:
    """pmc command 実行失敗を通信異常へ変換することを確認する。

    Args:
        monkeypatch (pytest.MonkeyPatch): pytest の monkeypatch fixture である。
        client_config (RuntimeConfig): CLIENT readiness試験用設定である。

    Examples:
        >>> True
        True
    """
    #
    # pmc executable と command failure の設定
    #
    monkeypatch.setattr(target.shutil, "which", lambda command: "/usr/bin/pmc")

    def raise_command_error(*args: object, **kwargs: object) -> None:
        """CommandExecutionError を送出する。

        Args:
            args (object): 未使用の位置引数である。
            kwargs (object): 未使用のキーワード引数である。

        Raises:
            CommandExecutionError: 常に送出する。

        Examples:
            >>> True
            True
        """
        raise target.CommandExecutionError("timeout")

    monkeypatch.setattr(target, "run_command", raise_command_error)

    #
    # pmc 通信異常への変換確認
    #
    with pytest.raises(target.PmcCommunicationError, match="communicate"):
        target.execute_pmc(client_config, "GET PORT_PROPERTIES_NP")


def test_execute_pmc_rejects_nonzero_returncode(
    monkeypatch: pytest.MonkeyPatch,
    client_config: target.NodeRuntimeConfig,
) -> None:
    """pmc 非0終了時に PmcCommunicationError となることを確認する。

    Args:
        monkeypatch (pytest.MonkeyPatch): pytest の monkeypatch fixture である。
        client_config (RuntimeConfig): CLIENT readiness試験用設定である。

    Examples:
        >>> True
        True
    """
    #
    # pmc executable と非0終了結果の設定
    #
    monkeypatch.setattr(target.shutil, "which", lambda command: "/usr/bin/pmc")
    result = subprocess.CompletedProcess(("pmc",), 1, "", "failed")
    monkeypatch.setattr(target, "run_command", lambda *args, **kwargs: result)

    #
    # pmc 通信異常の確認
    #
    with pytest.raises(target.PmcCommunicationError, match="rc=1"):
        target.execute_pmc(client_config, "GET PORT_PROPERTIES_NP")


def test_query_port_properties_uses_pmc_output(
    monkeypatch: pytest.MonkeyPatch,
    client_config: target.NodeRuntimeConfig,
) -> None:
    """PORT_PROPERTIES_NP問い合わせ結果を解析して返すことを確認する.

    Args:
        monkeypatch (pytest.MonkeyPatch): pytestのmonkeypatch fixtureである。
        client_config (NodeRuntimeConfig): CLIENT readiness試験用設定である。

    Examples:
        >>> True
        True
    """
    #
    # PORT_PROPERTIES_NP応答を1回のpmc実行結果として設定する
    #
    monkeypatch.setattr(
        target,
        "execute_pmc",
        lambda config, command: PORT_PROPERTIES_OUTPUT,
    )

    ports: tuple[target.PtpPort, ...] = target.query_port_properties(client_config)
    assert len(ports) == 1
    assert ports[0].port_state is target.PortState.SLAVE
    assert ports[0].interface == "tsnnic0"


def test_query_time_status_uses_pmc_output(
    monkeypatch: pytest.MonkeyPatch,
    client_config: target.NodeRuntimeConfig,
) -> None:
    """TIME_STATUS_NP 問い合わせ結果を解析して返すことを確認する。

    Args:
        monkeypatch (pytest.MonkeyPatch): pytest の monkeypatch fixture である。
        client_config (RuntimeConfig): CLIENT readiness試験用設定である。

    Examples:
        >>> True
        True
    """
    #
    # TIME_STATUS_NP 応答の設定
    #
    monkeypatch.setattr(target, "execute_pmc", lambda config, command: TIME_STATUS_OUTPUT)

    #
    # TIME_STATUS_NP 解析結果の確認
    #
    status = target.query_time_status(client_config)
    assert status.master_offset_ns == 100
    assert status.gm_present is True


def test_wait_for_node_pmc_retries_communication_error(
    monkeypatch: pytest.MonkeyPatch,
    client_config: target.NodeRuntimeConfig,
) -> None:
    """一時的なpmc通信失敗後に再試行して成功することを確認する.

    Args:
        monkeypatch (pytest.MonkeyPatch): pytestのmonkeypatch fixtureである。
        client_config (NodeRuntimeConfig): CLIENT readiness試験用設定である。

    Examples:
        >>> True
        True
    """
    #
    # 1回目だけ通信失敗し2回目に全ポート取得が成功する応答列を設定する
    #
    port: target.PtpPort = target.PtpPort(
        "tsnnic0", "clock-1", target.PortState.SLAVE, "HARDWARE"
    )
    responses: object = iter((target.PmcCommunicationError("temporary"), (port,)))

    def query(config: target.NodeRuntimeConfig) -> tuple[target.PtpPort, ...]:
        """順次設定されたPORT_PROPERTIES_NP取得結果を返す.

        Args:
            config (NodeRuntimeConfig): 未使用の実行設定である。

        Returns:
            tuple[PtpPort, ...]: 正常時のPTPポート集合である。

        Raises:
            PmcCommunicationError: 一時通信失敗時に送出する。

        Examples:
            >>> True
            True
        """
        response: object = next(responses)
        if isinstance(response, Exception):
            raise response
        return response

    service_checks: list[object] = []
    monkeypatch.setattr(target, "query_port_properties", query)
    monkeypatch.setattr(
        target,
        "check_ptp4l_service",
        lambda service: service_checks.append(service),
    )
    monkeypatch.setattr(target.time, "sleep", lambda seconds: None)
    monotonic_values: object = iter((0.0, 0.0, 0.1))
    monkeypatch.setattr(target.time, "monotonic", lambda: next(monotonic_values))

    target.wait_for_node_pmc(client_config)
    assert service_checks == ["ptp4l.service"]


@pytest.mark.parametrize(
    ("raised_error", "expected_exit_code"),
    (
        (target.PmcResponseError("bad response"), target.ExitCode.PMC_OUTPUT_ERROR),
        (target.PmcExecutionError("missing pmc"), target.ExitCode.PMC_UNAVAILABLE),
    ),
)
def test_wait_for_node_pmc_converts_fatal_errors(
    monkeypatch: pytest.MonkeyPatch,
    client_config: target.NodeRuntimeConfig,
    raised_error: Exception,
    expected_exit_code: target.ExitCode,
) -> None:
    """再試行不能な pmc 異常を PtpWaitError へ変換することを確認する。

    Args:
        monkeypatch (pytest.MonkeyPatch): pytest の monkeypatch fixture である。
        client_config (RuntimeConfig): CLIENT readiness試験用設定である。
        raised_error (Exception): 問い合わせ時に送出する例外である。
        expected_exit_code (ExitCode): 期待する終了コードである。

    Examples:
        >>> True
        True
    """
    #
    # 再試行不能な問い合わせ異常の設定
    #
    def query(config: target.NodeRuntimeConfig) -> tuple[target.PtpPort, ...]:
        """指定された pmc 例外を送出する。

        Args:
            config (RuntimeConfig): 未使用の実行設定である。

        Raises:
            Exception: テストケースで指定された例外を送出する。

        Examples:
            >>> True
            True
        """
        raise raised_error

    monkeypatch.setattr(target, "query_port_properties", query)
    monotonic_values = iter((0.0, 0.0))
    monkeypatch.setattr(target.time, "monotonic", lambda: next(monotonic_values))

    #
    # 終了コードへの変換確認
    #
    with pytest.raises(target.PtpWaitError) as exc_info:
        target.wait_for_node_pmc(client_config)
    assert exc_info.value.exit_code == expected_exit_code
