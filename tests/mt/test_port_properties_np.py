#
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

"""PORT_PROPERTIES_NPの解析と監視対象照合を検証する単体試験である."""

from __future__ import annotations

from typing import Tuple

import pytest

from ptp_wait_ready.model import (
    NodeRole,
    PortSelection,
    PortState,
    PtpPort,
    RuntimeConfig,
)
from ptp_wait_ready.ptp_wait_ready import (
    PmcResponseError,
    parse_port_properties_np,
    query_port_properties,
    select_configured_ports,
)


INTERNAL_GRANDMASTER_OUTPUT: str = """\
sending: GET PORT_PROPERTIES_NP
        245ebe.fffe.920af2-1 seq 0 RESPONSE MANAGEMENT PORT_PROPERTIES_NP
                portIdentity            245ebe.fffe.920af2-1
                portState               MASTER
                timestamping            HARDWARE
                interface               tsnnic0
        245ebe.fffe.920af2-2 seq 0 RESPONSE MANAGEMENT PORT_PROPERTIES_NP
                portIdentity            245ebe.fffe.920af2-2
                portState               MASTER
                timestamping            HARDWARE
                interface               tsnnic1
"""

INTERNAL_CLIENT_OUTPUT: str = """\
sending: GET PORT_PROPERTIES_NP
        245ebe.fffe.92091a-1 seq 0 RESPONSE MANAGEMENT PORT_PROPERTIES_NP
                portIdentity            245ebe.fffe.92091a-1
                portState               PASSIVE
                timestamping            HARDWARE
                interface               tsnnic0
        245ebe.fffe.92091a-2 seq 0 RESPONSE MANAGEMENT PORT_PROPERTIES_NP
                portIdentity            245ebe.fffe.92091a-2
                portState               SLAVE
                timestamping            HARDWARE
                interface               tsnnic1
"""


def _create_node_config() -> RuntimeConfig:
    """PORT_PROPERTIES_NP取得試験用のノード設定を生成する.

    Returns:
        RuntimeConfig: CLIENT用のノード単位実行設定である。

    Examples:
        >>> _create_node_config().node_role is NodeRole.CLIENT
        True
    """
    #
    # 外部pmc呼び出し以外の条件が試験結果へ影響しない値を設定
    #
    config: RuntimeConfig = RuntimeConfig(
        node_role=NodeRole.CLIENT,
        interfaces=("tsnnic0", "tsnnic1"),
        ptp4l_service="ptp4l.service",
        pmc="pmc",
        pmc_socket=None,
        transport_specific=1,
        link_timeout=30.0,
        port_registration_timeout=30.0,
        pmc_timeout=30.0,
        sync_timeout=180.0,
        command_timeout=5.0,
        poll_interval=1.0,
        max_fault_episodes=3,
        stable_samples=3,
        max_master_offset_ns=1000,
        require_master_port=False,
        skip_hw_timestamp_check=False,
    )
    return config


def test_parse_internal_grandmaster_port_properties() -> None:
    """所内GRANDMASTER実測応答を2ポート分解析できることを確認する.

    Examples:
        >>> True
        True
    """
    #
    # 実測形式を維持した入力で複数MASTERポートの順序と対応関係を確認
    #
    ports: Tuple[PtpPort, ...] = parse_port_properties_np(
        INTERNAL_GRANDMASTER_OUTPUT
    )

    assert len(ports) == 2
    assert ports[0] == PtpPort(
        "tsnnic0",
        "245ebe.fffe.920af2-1",
        PortState.MASTER,
        "HARDWARE",
    )
    assert ports[1] == PtpPort(
        "tsnnic1",
        "245ebe.fffe.920af2-2",
        PortState.MASTER,
        "HARDWARE",
    )


def test_parse_internal_client_port_properties() -> None:
    """所内CLIENT実測応答のPASSIVEとSLAVEを解析できることを確認する.

    Examples:
        >>> True
        True
    """
    #
    # interfaceとportIdentityの対応を推測せず応答項目から取得できることを確認
    #
    ports: Tuple[PtpPort, ...] = parse_port_properties_np(
        INTERNAL_CLIENT_OUTPUT
    )

    first_port: PtpPort
    second_port: PtpPort
    first_port, second_port = ports

    assert first_port.interface == "tsnnic0"
    assert first_port.port_state is PortState.PASSIVE
    assert second_port.interface == "tsnnic1"
    assert second_port.port_state is PortState.SLAVE


@pytest.mark.parametrize(
    "state",
    tuple(port_state.value for port_state in PortState),
)
def test_parse_all_known_port_states(state: str) -> None:
    """既知の全PTPポート状態をPORT_PROPERTIES_NPから解析できることを確認する.

    Args:
        state (str): 検証対象のPTPポート状態文字列である。

    Examples:
        >>> True
        True
    """
    #
    # 後段の状態分類前に全既知状態を情報欠落なく保持できることを確認
    #
    output: str = (
        "RESPONSE MANAGEMENT PORT_PROPERTIES_NP\n"
        "portIdentity clock-1\n"
        f"portState {state}\n"
        "timestamping HARDWARE\n"
        "interface tsnnic0\n"
    )
    port: PtpPort = parse_port_properties_np(output)[0]

    assert port.port_state.value == state


@pytest.mark.parametrize(
    "missing_field, body",
    (
        (
            "portIdentity",
            "portState SLAVE\ntimestamping HARDWARE\ninterface tsnnic0\n",
        ),
        (
            "portState",
            "portIdentity clock-1\ntimestamping HARDWARE\ninterface tsnnic0\n",
        ),
        (
            "timestamping",
            "portIdentity clock-1\nportState SLAVE\ninterface tsnnic0\n",
        ),
        (
            "interface",
            "portIdentity clock-1\nportState SLAVE\ntimestamping HARDWARE\n",
        ),
    ),
)
def test_parse_rejects_missing_required_field(
    missing_field: str,
    body: str,
) -> None:
    """PORT_PROPERTIES_NPの必須項目欠落を拒否することを確認する.

    Args:
        missing_field (str): 欠落させる必須項目名である。
        body (str): 必須項目を欠落させた応答本体である。

    Examples:
        >>> True
        True
    """
    #
    # 不完全なポートを後段のノード判定へ渡さないため項目欠落時の例外を確認
    #
    output: str = "RESPONSE MANAGEMENT PORT_PROPERTIES_NP\n" + body

    with pytest.raises(PmcResponseError) as exc_info:
        parse_port_properties_np(output)

    message: str = str(exc_info.value)
    assert missing_field in message


def test_parse_rejects_unknown_port_state() -> None:
    """未知のPTPポート状態を拒否することを確認する.

    Examples:
        >>> True
        True
    """
    #
    # 未知状態を既知状態へ推測変換しないことを確認
    #
    output: str = (
        "RESPONSE MANAGEMENT PORT_PROPERTIES_NP\n"
        "portIdentity clock-1\n"
        "portState UNKNOWN_STATE\n"
        "timestamping HARDWARE\n"
        "interface tsnnic0\n"
    )

    with pytest.raises(PmcResponseError, match="UNKNOWN_STATE"):
        parse_port_properties_np(output)


def test_parse_rejects_no_port_properties_response() -> None:
    """PORT_PROPERTIES_NP応答がないpmc出力を拒否することを確認する.

    Examples:
        >>> True
        True
    """
    #
    # sending行だけを有効な管理応答と誤認しないことを確認
    #
    with pytest.raises(PmcResponseError, match="no parsable PORT_PROPERTIES_NP"):
        parse_port_properties_np("sending: GET PORT_PROPERTIES_NP\n")


def test_parse_rejects_duplicate_interface() -> None:
    """同一interfaceを複数PTPポートへ対応付ける応答を拒否することを確認する.

    Examples:
        >>> True
        True
    """
    #
    # Linux interfaceからPTPポートを一意に選べない応答を後段へ渡さないことを確認
    #
    output: str = INTERNAL_CLIENT_OUTPUT.replace("interface               tsnnic1", "interface               tsnnic0")

    with pytest.raises(PmcResponseError, match="Duplicate.*interface"):
        parse_port_properties_np(output)


def test_parse_rejects_duplicate_port_identity() -> None:
    """同一portIdentityが複数回返される応答を拒否することを確認する.

    Examples:
        >>> True
        True
    """
    #
    # PTPポート識別子が一意でない応答を採用しないことを確認
    #
    output: str = INTERNAL_CLIENT_OUTPUT.replace(
        "245ebe.fffe.92091a-2",
        "245ebe.fffe.92091a-1",
    )

    with pytest.raises(PmcResponseError, match="Duplicate.*portIdentity"):
        parse_port_properties_np(output)


def test_select_configured_ports_preserves_configuration_order() -> None:
    """監視対象ポートを設定されたinterface順に返すことを確認する.

    Examples:
        >>> True
        True
    """
    #
    # pmc応答順に左右されず設定順で診断可能にするため選択順を確認
    #
    ports: Tuple[PtpPort, ...] = parse_port_properties_np(
        INTERNAL_CLIENT_OUTPUT
    )
    result: PortSelection = select_configured_ports(
        ("tsnnic1", "tsnnic0"),
        ports,
    )

    assert tuple(port.interface for port in result.ports) == (
        "tsnnic1",
        "tsnnic0",
    )
    assert result.missing_interfaces == ()


def test_select_configured_ports_reports_missing_and_ignores_unconfigured() -> None:
    """未検出IFを報告し設定外PTPポートを除外することを確認する.

    Examples:
        >>> True
        True
    """
    #
    # 第3段階で状態分類できるよう未検出IFを評価せず情報として保持
    #
    ports: Tuple[PtpPort, ...] = parse_port_properties_np(
        INTERNAL_CLIENT_OUTPUT
    )
    result: PortSelection = select_configured_ports(
        ("tsnnic1", "tsnnic2"),
        ports,
    )

    assert tuple(port.interface for port in result.ports) == ("tsnnic1",)
    assert result.missing_interfaces == ("tsnnic2",)


def test_query_port_properties_uses_single_management_request(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """複数ポート取得時もpmc管理要求を1回だけ実行することを確認する.

    Args:
        monkeypatch (pytest.MonkeyPatch): pytestの差し替え機能である。

    Examples:
        >>> True
        True
    """
    calls: list[str] = []

    def fake_execute_pmc(config: RuntimeConfig, command: str) -> str:
        """試験用pmc応答を返す.

        Args:
            config (RuntimeConfig): ノード単位実行設定である。
            command (str): 管理コマンドである。

        Returns:
            str: 所内CLIENT実測形式の応答である。

        Examples:
            >>> True
            True
        """
        #
        # 問い合わせ回数と管理コマンドを同時に検証できるよう呼出履歴を保持
        #
        _config: RuntimeConfig = config
        calls.append(command)
        assert _config.pmc == "pmc"
        return INTERNAL_CLIENT_OUTPUT

    monkeypatch.setattr(
        "ptp_wait_ready.ptp_wait_ready.execute_pmc",
        fake_execute_pmc,
    )

    config: RuntimeConfig = _create_node_config()
    ports: Tuple[PtpPort, ...] = query_port_properties(config)

    assert len(ports) == 2
    assert calls == ["GET PORT_PROPERTIES_NP"]
