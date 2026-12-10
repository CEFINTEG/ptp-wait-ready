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

"""ノード単位PTP readiness状態評価の単体テストを提供する."""

from __future__ import annotations

from typing import Iterator, Optional, Tuple

import logging

import pytest

from ptp_wait_ready.model import (
    InterfaceAvailability,
    InterfaceObservation,
    InterfaceProgress,
    InterfaceStatusReason,
    NodeReadinessProgress,
    NodeRole,
    PortState,
    PtpPort,
    RuntimeConfig,
)
from ptp_wait_ready.ptp_wait_ready import (
    NodeReadinessResult,
    TimeStatus,
    all_interfaces_failed,
    build_role_signature,
    current_failed_interfaces,
    evaluate_interface_state,
    evaluate_node_role,
    evaluate_node_sync_quality,
    mark_interface_failed,
    node_role_requires_sync_check,
    report_new_interface_failures,
    update_fault_episode,
    update_node_stability,
)


def _create_config(
    role: NodeRole = NodeRole.CLIENT,
    max_fault_episodes: int = 3,
    require_master_port: bool = False,
) -> RuntimeConfig:
    """node readiness単体試験用設定を生成する.

    Args:
        role (NodeRole): 検証対象のnode roleである。
        max_fault_episodes (int): 許容するFAULTY episode数である。
        require_master_port (bool): BOUNDARY_CLOCKでMASTERを要求する指定である。

    Returns:
        RuntimeConfig: 単体試験用のノード設定である。

    Examples:
        >>> _create_config().node_role is NodeRole.CLIENT
        True
    """
    #
    # 外部I/Oをmock化した状態でrole判定値だけを変えられる共通設定を生成する
    #
    max_master_offset_ns: Optional[int] = (
        None if role is NodeRole.GRANDMASTER else 1000
    )
    config: RuntimeConfig = RuntimeConfig(
        node_role=role,
        interfaces=("tsnnic0", "tsnnic1", "tsnnic2"),
        ptp4l_service="ptp4l.service",
        pmc="pmc",
        pmc_socket=None,
        transport_specific=1,
        link_timeout=10.0,
        port_registration_timeout=10.0,
        pmc_timeout=10.0,
        sync_timeout=30.0,
        command_timeout=5.0,
        poll_interval=1.0,
        max_fault_episodes=max_fault_episodes,
        stable_samples=3,
        max_master_offset_ns=max_master_offset_ns,
        require_master_port=require_master_port,
        skip_hw_timestamp_check=False,
    )
    return config


def _observation(
    interface: str,
    state: PortState,
    availability: InterfaceAvailability = InterfaceAvailability.AVAILABLE,
) -> InterfaceObservation:
    """PTPポート状態を持つIF観測結果を生成する.

    Args:
        interface (str): インターフェース名である。
        state (PortState): PTPポート状態である。
        availability (InterfaceAvailability): readiness上の利用状態である。

    Returns:
        InterfaceObservation: 単体試験用観測結果である。

    Examples:
        >>> _observation("eth0", PortState.SLAVE).port.port_state is PortState.SLAVE
        True
    """
    #
    # role判定試験で同じPTPポート生成規則を共有するため観測結果を一か所で生成する
    #
    port: PtpPort = PtpPort(
        interface=interface,
        port_identity=f"clock-{interface}",
        port_state=state,
        timestamping="HARDWARE",
    )
    reason: InterfaceStatusReason = (
        InterfaceStatusReason.READY_FOR_EVALUATION
        if availability is InterfaceAvailability.AVAILABLE
        else InterfaceStatusReason.PTP_STATE_TRANSITIONING
    )
    return InterfaceObservation(interface, availability, port, reason)


def _failed_observation(interface: str) -> InterfaceObservation:
    """FAILEDインターフェース観測結果を生成する.

    Args:
        interface (str): インターフェース名である。

    Returns:
        InterfaceObservation: FAILED観測結果である。

    Examples:
        >>> _failed_observation("eth0").availability is InterfaceAvailability.FAILED
        True
    """
    #
    # FAILED NICをrole判定から除外する試験で共通の障害理由を使用する
    #
    return InterfaceObservation(
        interface,
        InterfaceAvailability.FAILED,
        None,
        InterfaceStatusReason.LINK_TIMEOUT,
    )


def test_mark_interface_failed_preserves_first_reason() -> None:
    """FAILED確定後に最初の障害原因が上書きされないことを確認する.

    Examples:
        >>> True
        True
    """
    #
    # 派生障害で根本原因が失われないことを確認する
    #
    progress: InterfaceProgress = InterfaceProgress()
    mark_interface_failed(progress, InterfaceStatusReason.LINK_TIMEOUT)
    mark_interface_failed(progress, InterfaceStatusReason.PORT_DISABLED)

    assert progress.failure_reason is InterfaceStatusReason.LINK_TIMEOUT


def test_fault_episode_counts_only_new_transitions() -> None:
    """連続FAULTYを1episodeとして数えることを確認する.

    Examples:
        >>> True
        True
    """
    #
    # FAULTY継続と復旧後の再FAULTYを別episodeとして扱うことを確認する
    #
    progress: InterfaceProgress = InterfaceProgress(
        previous_port_state=PortState.PASSIVE
    )
    update_fault_episode(PortState.FAULTY, progress)
    update_fault_episode(PortState.FAULTY, progress)
    update_fault_episode(PortState.LISTENING, progress)
    update_fault_episode(PortState.FAULTY, progress)

    assert progress.fault_episodes == 2


def test_faulty_is_failed_immediately_when_limit_is_zero() -> None:
    """max_fault_episodesが0の場合に最初のFAULTYでFAILEDとなることを確認する.

    Examples:
        >>> True
        True
    """
    #
    # 許容episode数の下限値0で最初の障害を許容しない境界条件を確認する
    #
    config: RuntimeConfig = _create_config(max_fault_episodes=0)
    progress: InterfaceProgress = InterfaceProgress(
        previous_port_state=PortState.PASSIVE
    )
    port: PtpPort = PtpPort(
        "tsnnic0", "clock-1", PortState.FAULTY, "HARDWARE"
    )
    observation: InterfaceObservation = evaluate_interface_state(
        config,
        "tsnnic0",
        port,
        progress,
        now=1.0,
        carrier_up=True,
    )

    assert observation.availability is InterfaceAvailability.FAILED
    assert observation.reason is InterfaceStatusReason.FAULT_LIMIT_EXCEEDED


def test_link_timeout_fails_in_same_observation() -> None:
    """link timeout到達周期で直ちにFAILEDへ確定することを確認する.

    Examples:
        >>> True
        True
    """
    #
    # timeout到達後に追加pollを要求せず同じ観測周期でFAILEDとなる仕様を確認する
    #
    config: RuntimeConfig = _create_config()
    progress: InterfaceProgress = InterfaceProgress(link_wait_started_at=1.0)
    observation: InterfaceObservation = evaluate_interface_state(
        config,
        "tsnnic0",
        None,
        progress,
        now=11.0,
        carrier_up=False,
    )

    assert observation.availability is InterfaceAvailability.FAILED
    assert observation.reason is InterfaceStatusReason.LINK_TIMEOUT


def test_registration_timeout_fails_in_same_observation() -> None:
    """PTPポート登録timeout到達周期でFAILEDへ確定することを確認する.

    Examples:
        >>> True
        True
    """
    #
    # PORT_PROPERTIES_NP未登録をtimeout後の次pollまで持ち越さないことを確認する
    #
    config: RuntimeConfig = _create_config()
    progress: InterfaceProgress = InterfaceProgress(
        registration_wait_started_at=1.0
    )
    observation: InterfaceObservation = evaluate_interface_state(
        config,
        "tsnnic0",
        None,
        progress,
        now=11.0,
        carrier_up=True,
    )

    assert observation.availability is InterfaceAvailability.FAILED
    assert observation.reason is InterfaceStatusReason.PORT_REGISTRATION_TIMEOUT


@pytest.mark.parametrize(
    "state",
    (
        PortState.MASTER,
        PortState.SLAVE,
        PortState.PASSIVE,
    ),
)
def test_stable_port_states_are_available(state: PortState) -> None:
    """MASTER, SLAVE, PASSIVEをAVAILABLEとして扱うことを確認する.

    Args:
        state (PortState): 検証対象の安定PTPポート状態である。

    Examples:
        >>> True
        True
    """
    #
    # node role判定へ渡せる状態を3種類だけに限定することを確認する
    #
    config: RuntimeConfig = _create_config()
    progress: InterfaceProgress = InterfaceProgress()
    port: PtpPort = PtpPort("tsnnic0", "clock-1", state, "HARDWARE")
    observation: InterfaceObservation = evaluate_interface_state(
        config,
        "tsnnic0",
        port,
        progress,
        now=1.0,
        carrier_up=True,
    )

    assert observation.availability is InterfaceAvailability.AVAILABLE


@pytest.mark.parametrize(
    "state",
    (
        PortState.INITIALIZING,
        PortState.LISTENING,
        PortState.PRE_MASTER,
        PortState.UNCALIBRATED,
    ),
)
def test_transitioning_port_states_are_not_available(state: PortState) -> None:
    """PTP状態遷移途中の状態をTRANSITIONINGとして扱うことを確認する.

    Args:
        state (PortState): 検証対象の過渡PTPポート状態である。

    Examples:
        >>> True
        True
    """
    #
    # BMCA収束途中のNICを残存NICだけのready判定から除外しないことを確認する
    #
    config: RuntimeConfig = _create_config()
    progress: InterfaceProgress = InterfaceProgress()
    port: PtpPort = PtpPort("tsnnic0", "clock-1", state, "HARDWARE")
    observation: InterfaceObservation = evaluate_interface_state(
        config,
        "tsnnic0",
        port,
        progress,
        now=1.0,
        carrier_up=True,
    )

    assert observation.availability is InterfaceAvailability.TRANSITIONING


def test_disabled_port_is_failed() -> None:
    """DISABLEDを復旧待ちせずFAILEDとして扱うことを確認する.

    Examples:
        >>> True
        True
    """
    #
    # 自動復旧待ち対象ではないPTP状態を即時にIF単位障害へ確定する
    #
    config: RuntimeConfig = _create_config()
    progress: InterfaceProgress = InterfaceProgress()
    port: PtpPort = PtpPort(
        "tsnnic0", "clock-1", PortState.DISABLED, "HARDWARE"
    )
    observation: InterfaceObservation = evaluate_interface_state(
        config,
        "tsnnic0",
        port,
        progress,
        now=1.0,
        carrier_up=True,
    )

    assert observation.availability is InterfaceAvailability.FAILED
    assert observation.reason is InterfaceStatusReason.PORT_DISABLED


def test_grandmaster_role_accepts_master_passive_and_failed() -> None:
    """GRANDMASTERがMASTER, PASSIVEとFAILEDの縮退構成で成立することを確認する.

    Examples:
        >>> True
        True
    """
    #
    # 故障NICを除外した残存NICに1本以上のMASTERがあればreadyとなることを確認する
    #
    config: RuntimeConfig = _create_config(NodeRole.GRANDMASTER)
    observations: Tuple[InterfaceObservation, ...] = (
        _observation("tsnnic0", PortState.MASTER),
        _observation("tsnnic1", PortState.PASSIVE),
        _failed_observation("tsnnic2"),
    )

    assert evaluate_node_role(config, observations).ready


def test_grandmaster_role_rejects_slave() -> None:
    """GRANDMASTERがSLAVE混在状態を拒否することを確認する.

    Examples:
        >>> True
        True
    """
    #
    # Grandmasterノードが上流同期状態へ遷移した構成をreadyにしないことを確認する
    #
    config: RuntimeConfig = _create_config(NodeRole.GRANDMASTER)
    observations: Tuple[InterfaceObservation, ...] = (
        _observation("tsnnic0", PortState.MASTER),
        _observation("tsnnic1", PortState.SLAVE),
    )

    assert not evaluate_node_role(config, observations).ready


def test_client_role_accepts_one_slave_and_failed_ports() -> None:
    """CLIENTがSLAVE1本とPASSIVE, FAILEDの構成で成立することを確認する.

    Examples:
        >>> True
        True
    """
    #
    # 冗長NIC故障時も残存1本のSLAVEで同期継続できる条件を確認する
    #
    config: RuntimeConfig = _create_config(NodeRole.CLIENT)
    observations: Tuple[InterfaceObservation, ...] = (
        _observation("tsnnic0", PortState.SLAVE),
        _observation("tsnnic1", PortState.PASSIVE),
        _failed_observation("tsnnic2"),
    )

    assert evaluate_node_role(config, observations).ready


@pytest.mark.parametrize(
    "states",
    (
        (PortState.PASSIVE, PortState.PASSIVE),
        (PortState.SLAVE, PortState.SLAVE),
        (PortState.SLAVE, PortState.MASTER),
    ),
)
def test_client_role_rejects_invalid_port_counts(
    states: Tuple[PortState, PortState],
) -> None:
    """CLIENTがSLAVE数またはMASTER数の不正構成を拒否することを確認する.

    Args:
        states (Tuple[PortState, PortState]): 2本分のPTPポート状態である。

    Examples:
        >>> True
        True
    """
    #
    # SLAVEちょうど1本かつMASTERなしというCLIENT固有条件の境界を確認する
    #
    config: RuntimeConfig = _create_config(NodeRole.CLIENT)
    observations: Tuple[InterfaceObservation, ...] = (
        _observation("tsnnic0", states[0]),
        _observation("tsnnic1", states[1]),
    )

    assert not evaluate_node_role(config, observations).ready


def test_boundary_clock_master_requirement_is_configurable() -> None:
    """BOUNDARY_CLOCKのMASTER必須条件が設定で切り替わることを確認する.

    Examples:
        >>> True
        True
    """
    #
    # 同じSLAVE+PASSIVE構成をrequire_master_portの指定だけで判定変更できることを確認する
    #
    observations: Tuple[InterfaceObservation, ...] = (
        _observation("tsnnic0", PortState.SLAVE),
        _observation("tsnnic1", PortState.PASSIVE),
    )
    optional_config: RuntimeConfig = _create_config(
        NodeRole.BOUNDARY_CLOCK,
        require_master_port=False,
    )
    required_config: RuntimeConfig = _create_config(
        NodeRole.BOUNDARY_CLOCK,
        require_master_port=True,
    )

    assert evaluate_node_role(optional_config, observations).ready
    assert not evaluate_node_role(required_config, observations).ready


def test_transitioning_interface_blocks_node_role() -> None:
    """TRANSITIONINGが1本でも存在する間はnode roleをreadyにしないことを確認する.

    Examples:
        >>> True
        True
    """
    #
    # 後からBMCAへ参加する可能性があるNICを無視して早期readyにしないことを確認する
    #
    config: RuntimeConfig = _create_config(NodeRole.CLIENT)
    observations: Tuple[InterfaceObservation, ...] = (
        _observation("tsnnic0", PortState.SLAVE),
        _observation(
            "tsnnic1",
            PortState.LISTENING,
            InterfaceAvailability.TRANSITIONING,
        ),
    )

    result = evaluate_node_role(config, observations)
    assert not result.ready
    assert result.transitioning_count == 1


def test_all_interfaces_failed_requires_non_empty_input() -> None:
    """全NIC故障判定が空集合を全故障と誤認しないことを確認する.

    Examples:
        >>> True
        True
    """
    #
    # 設定異常による空集合と実際の全NIC故障を区別する境界条件を確認する
    #
    assert not all_interfaces_failed(())
    assert all_interfaces_failed(
        (_failed_observation("tsnnic0"), _failed_observation("tsnnic1"))
    )


def test_stable_samples_reset_when_failed_set_changes() -> None:
    """FAILED集合変更時にstable samplesを1から再確認することを確認する.

    Examples:
        >>> True
        True
    """
    #
    # 判定対象集合が変化した周期を新しい構成の第1サンプルとして数える
    #
    progress: NodeReadinessProgress = NodeReadinessProgress(stable_samples=2)
    progress.previous_failed_interfaces = frozenset()
    progress.previous_role_signature = (("tsnnic0", PortState.SLAVE),)

    result: int = update_node_stability(
        True,
        frozenset({"tsnnic1"}),
        (("tsnnic0", PortState.SLAVE),),
        progress,
    )

    assert result == 1


def test_stable_samples_reset_when_role_signature_changes() -> None:
    """AVAILABLEポート構成変更時にstable samplesを1から再確認することを確認する.

    Examples:
        >>> True
        True
    """
    #
    # SLAVE切替を含むBMCA構成変更後に以前の連続成立回数を引き継がないことを確認する
    #
    progress: NodeReadinessProgress = NodeReadinessProgress(stable_samples=2)
    progress.previous_role_signature = (
        ("tsnnic0", PortState.SLAVE),
        ("tsnnic1", PortState.PASSIVE),
    )
    new_signature: Tuple[Tuple[str, PortState], ...] = (
        ("tsnnic0", PortState.PASSIVE),
        ("tsnnic1", PortState.SLAVE),
    )

    result: int = update_node_stability(
        True,
        frozenset(),
        new_signature,
        progress,
    )

    assert result == 1


def test_role_signature_is_sorted_by_interface() -> None:
    """role signatureが観測順に依存しないことを確認する.

    Examples:
        >>> True
        True
    """
    #
    # pmc応答順変化だけでstable samplesをresetしないよう正規化順序を確認する
    #
    observations: Tuple[InterfaceObservation, ...] = (
        _observation("tsnnic1", PortState.PASSIVE),
        _observation("tsnnic0", PortState.SLAVE),
    )

    assert build_role_signature(observations) == (
        ("tsnnic0", PortState.SLAVE),
        ("tsnnic1", PortState.PASSIVE),
    )


def test_failed_interfaces_are_excluded_from_role_signature() -> None:
    """FAILED NICをrole signatureへ含めないことを確認する.

    Examples:
        >>> True
        True
    """
    #
    # role構成と冗長性低下集合を別々に追跡できることを確認する
    #
    observations: Tuple[InterfaceObservation, ...] = (
        _observation("tsnnic0", PortState.SLAVE),
        _failed_observation("tsnnic1"),
    )

    assert current_failed_interfaces(observations) == frozenset({"tsnnic1"})
    assert build_role_signature(observations) == (("tsnnic0", PortState.SLAVE),)


def test_sync_check_is_required_only_for_client_roles() -> None:
    """TIME_STATUS_NP確認対象roleをCLIENTとBOUNDARY_CLOCKに限定することを確認する.

    Examples:
        >>> True
        True
    """
    #
    # GRANDMASTERで不要なpmc問い合わせを発生させないrole分類を確認する
    #
    assert node_role_requires_sync_check(NodeRole.CLIENT)
    assert node_role_requires_sync_check(NodeRole.BOUNDARY_CLOCK)
    assert not node_role_requires_sync_check(NodeRole.GRANDMASTER)


def test_sync_quality_ignores_gm_present_false(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """gmPresent=falseでもmaster_offset条件成立時に同期品質をreadyとすることを確認する.

    Args:
        monkeypatch (pytest.MonkeyPatch): pytestのmonkeypatch fixtureである。

    Examples:
        >>> True
        True
    """
    #
    # 従来仕様どおりgmPresentをreadiness必須条件へ追加しないことを確認する
    #
    import ptp_wait_ready.ptp_wait_ready as target

    config: RuntimeConfig = _create_config(NodeRole.CLIENT)
    time_status: TimeStatus = TimeStatus(100, False, "001122.fffe.334455")
    monkeypatch.setattr(target, "query_time_status", lambda runtime_config: time_status)

    ready: bool
    returned_status: Optional[TimeStatus]
    ready, returned_status = evaluate_node_sync_quality(config)

    assert ready
    assert returned_status is time_status


def test_failure_error_and_redundancy_warning_are_not_repeated(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """FAILEDのERRORと冗長性低下WARNINGを同一集合で繰り返さないことを確認する.

    Args:
        caplog (pytest.LogCaptureFixture): pytestのログ取得fixtureである。

    Examples:
        >>> True
        True
    """
    #
    # 根本原因と派生影響をpollごとに重複出力しない可観測性要件を確認する
    #
    config: RuntimeConfig = _create_config()
    progress: NodeReadinessProgress = NodeReadinessProgress(
        interfaces={
            interface: InterfaceProgress()
            for interface in config.interfaces
        }
    )
    failed_progress: InterfaceProgress = progress.interfaces["tsnnic2"]
    mark_interface_failed(failed_progress, InterfaceStatusReason.LINK_TIMEOUT)
    observations: Tuple[InterfaceObservation, ...] = (
        _observation("tsnnic0", PortState.SLAVE),
        _observation("tsnnic1", PortState.PASSIVE),
        _failed_observation("tsnnic2"),
    )

    caplog.set_level(logging.WARNING)
    report_new_interface_failures(config, observations, progress)
    report_new_interface_failures(config, observations, progress)

    error_messages: list[str] = [
        record.getMessage()
        for record in caplog.records
        if record.levelno == logging.ERROR
    ]
    warning_messages: list[str] = [
        record.getMessage()
        for record in caplog.records
        if record.levelno == logging.WARNING
    ]
    assert len(error_messages) == 1
    assert len(warning_messages) == 1
    assert "2 of 3 configured interfaces" in warning_messages[0]


def test_wait_for_node_readiness_reuses_same_poll_after_registration_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """登録timeoutでFAILEDとなった同じ観測周期に残存NICを再評価することを確認する.

    Args:
        monkeypatch (pytest.MonkeyPatch): pytestのmonkeypatch fixtureである。

    Examples:
        >>> True
        True
    """
    #
    # 次pollを待たず残存SLAVEだけでCLIENT条件を成立させる統合経路を確認する
    #
    import ptp_wait_ready.ptp_wait_ready as target

    config: RuntimeConfig = RuntimeConfig(
        node_role=NodeRole.CLIENT,
        interfaces=("tsnnic0", "tsnnic1"),
        ptp4l_service=None,
        pmc="pmc",
        pmc_socket=None,
        transport_specific=1,
        link_timeout=10.0,
        port_registration_timeout=10.0,
        pmc_timeout=10.0,
        sync_timeout=30.0,
        command_timeout=5.0,
        poll_interval=1.0,
        max_fault_episodes=3,
        stable_samples=1,
        max_master_offset_ns=1000,
        require_master_port=False,
        skip_hw_timestamp_check=True,
    )
    progress: NodeReadinessProgress = NodeReadinessProgress(
        interfaces={
            "tsnnic0": InterfaceProgress(),
            "tsnnic1": InterfaceProgress(registration_wait_started_at=0.0),
        }
    )
    ports: Tuple[PtpPort, ...] = (
        PtpPort(
            "tsnnic0",
            "clock-1",
            PortState.SLAVE,
            "HARDWARE",
        ),
    )
    monotonic_values: Iterator[float] = iter((0.0, 10.0))
    monkeypatch.setattr(target.time, "monotonic", lambda: next(monotonic_values))
    monkeypatch.setattr(target, "query_port_properties", lambda runtime_config: ports)
    monkeypatch.setattr(target, "get_carrier", lambda interface: True)
    monkeypatch.setattr(
        target,
        "evaluate_node_sync_quality",
        lambda runtime_config: (True, TimeStatus(10, False, None)),
    )
    monkeypatch.setattr(target.time, "sleep", lambda seconds: None)

    result: NodeReadinessResult = target.wait_for_node_readiness(config, progress)

    assert result.role_evaluation.ready
    assert progress.interfaces["tsnnic1"].failed
    assert progress.stable_samples == 1


def test_wait_for_grandmaster_does_not_query_time_status(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """GRANDMASTER readinessでTIME_STATUS_NPを問い合わせないことを確認する.

    Args:
        monkeypatch (pytest.MonkeyPatch): pytestのmonkeypatch fixtureである。

    Examples:
        >>> True
        True
    """
    #
    # master_offsetを使用しないroleで不要な外部問い合わせを発生させないことを確認する
    #
    import ptp_wait_ready.ptp_wait_ready as target

    config: RuntimeConfig = RuntimeConfig(
        node_role=NodeRole.GRANDMASTER,
        interfaces=("tsnnic0",),
        ptp4l_service=None,
        pmc="pmc",
        pmc_socket=None,
        transport_specific=1,
        link_timeout=10.0,
        port_registration_timeout=10.0,
        pmc_timeout=10.0,
        sync_timeout=30.0,
        command_timeout=5.0,
        poll_interval=1.0,
        max_fault_episodes=3,
        stable_samples=1,
        max_master_offset_ns=None,
        require_master_port=False,
        skip_hw_timestamp_check=True,
    )
    progress: NodeReadinessProgress = NodeReadinessProgress(
        interfaces={"tsnnic0": InterfaceProgress()}
    )
    ports: Tuple[PtpPort, ...] = (
        PtpPort(
            "tsnnic0",
            "clock-1",
            PortState.MASTER,
            "HARDWARE",
        ),
    )
    monotonic_values: Iterator[float] = iter((0.0, 1.0))
    monkeypatch.setattr(target.time, "monotonic", lambda: next(monotonic_values))
    monkeypatch.setattr(target, "query_port_properties", lambda runtime_config: ports)
    monkeypatch.setattr(target, "get_carrier", lambda interface: True)

    def fail_sync_query(runtime_config: RuntimeConfig) -> Tuple[bool, Optional[TimeStatus]]:
        """GRANDMASTERから同期品質確認が呼ばれた場合に試験を失敗させる.

        Args:
            runtime_config (RuntimeConfig): 呼出元の実行設定である。

        Returns:
            Tuple[bool, Optional[TimeStatus]]: 本関数では返却しない。

        Raises:
            AssertionError: 本関数が呼び出された場合に送出する。

        Examples:
            >>> True
            True
        """
        raise AssertionError("TIME_STATUS_NP must not be queried for GRANDMASTER")

    monkeypatch.setattr(target, "evaluate_node_sync_quality", fail_sync_query)
    monkeypatch.setattr(target.time, "sleep", lambda seconds: None)

    result: NodeReadinessResult = target.wait_for_node_readiness(config, progress)

    assert result.role_evaluation.ready
    assert result.time_status is None
