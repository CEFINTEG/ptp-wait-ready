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

"""ノード単位PTP readinessで使用する設定モデルを提供する.

ノード単位readiness向けの設定モデル, PORT_PROPERTIES_NPから得る
PTPポート情報およびreadiness進捗モデルを提供する。

Examples:
    >>> role = NodeRole.CLIENT
    >>> role.value
    'CLIENT'
"""

from __future__ import annotations

from typing import Optional, Tuple

import dataclasses
import enum


class PortState(enum.Enum):
    """PTP Port State Machineのポート状態を表す列挙型である.

    Examples:
        >>> PortState.SLAVE.value
        'SLAVE'
    """

    INITIALIZING = "INITIALIZING"
    FAULTY = "FAULTY"
    DISABLED = "DISABLED"
    LISTENING = "LISTENING"
    PRE_MASTER = "PRE_MASTER"
    MASTER = "MASTER"
    PASSIVE = "PASSIVE"
    UNCALIBRATED = "UNCALIBRATED"
    SLAVE = "SLAVE"


@dataclasses.dataclass(frozen=True)
class PtpPort:
    """linuxptpから取得したPTPポート情報を保持するデータクラスである.

    Attributes:
        interface (str): Linuxネットワークインターフェース名である。
        port_identity (str): PTPポート識別子である。
        port_state (PortState): PTPポート状態である。
        timestamping (str): linuxptpが返したtimestamping方式である。

    Examples:
        >>> port = PtpPort(
        ...     interface="tsnnic0",
        ...     port_identity="245ebe.fffe.92091a-1",
        ...     port_state=PortState.SLAVE,
        ...     timestamping="HARDWARE",
        ... )
        >>> port.interface
        'tsnnic0'
    """

    interface: str
    port_identity: str
    port_state: PortState
    timestamping: str


@dataclasses.dataclass(frozen=True)
class PortSelection:
    """設定対象PTPポートの照合結果を保持するデータクラスである.

    Attributes:
        ports (Tuple[PtpPort, ...]): 設定対象として観測できたPTPポートである。
        missing_interfaces (Tuple[str, ...]): 設定に存在するが観測できなかった
            インターフェースである。

    Examples:
        >>> selection = PortSelection(ports=(), missing_interfaces=("tsnnic0",))
        >>> selection.missing_interfaces
        ('tsnnic0',)
    """

    ports: Tuple[PtpPort, ...]
    missing_interfaces: Tuple[str, ...]


class NodeRole(enum.Enum):
    """ノードに期待するPTP上の役割を表す列挙型である.

    Examples:
        >>> NodeRole("BOUNDARY_CLOCK") is NodeRole.BOUNDARY_CLOCK
        True
    """

    GRANDMASTER = "GRANDMASTER"
    CLIENT = "CLIENT"
    BOUNDARY_CLOCK = "BOUNDARY_CLOCK"


@dataclasses.dataclass(frozen=True)
class RuntimeConfig:
    """ノード単位PTP readinessの実行設定を保持するデータクラスである.

    Attributes:
        node_role (NodeRole): ノードに期待するPTP上の役割である。
        interfaces (Tuple[str, ...]): readiness評価対象のインターフェースである。
        ptp4l_service (Optional[str]): 確認対象のsystemd service unitである。
        pmc (str): pmcコマンドである。
        pmc_socket (Optional[str]): pmcが使用するUnix Domain Socketである。
        transport_specific (int): pmcのtransportSpecific値である。
        link_timeout (float): carrier UPを待機する最大秒数である。
        port_registration_timeout (float): PORT_PROPERTIES_NPへの登録を待機する
            最大秒数である。
        pmc_timeout (float): 初回pmc応答を待機する最大秒数である。
        sync_timeout (float): PTP readinessを待機する最大秒数である。
        command_timeout (float): 外部コマンド単位の最大実行秒数である。
        poll_interval (float): PTP状態を確認する間隔の秒数である。
        max_fault_episodes (int): インターフェース単位で許容するFAULTY episode
            数である。
        stable_samples (int): node readiness成立に必要な連続観測回数である。
        max_master_offset_ns (Optional[int]): 許容するmaster_offsetの絶対値である。
        require_master_port (bool): BOUNDARY_CLOCKでMASTERポートを1本以上
            要求する指定である。
        skip_hw_timestamp_check (bool): hardware timestamping確認省略指定である。

    Examples:
        >>> config = RuntimeConfig(
        ...     node_role=NodeRole.CLIENT,
        ...     interfaces=("tsnnic0", "tsnnic1"),
        ...     ptp4l_service="ptp4l.service",
        ...     pmc="pmc",
        ...     pmc_socket=None,
        ...     transport_specific=1,
        ...     link_timeout=30.0,
        ...     port_registration_timeout=30.0,
        ...     pmc_timeout=30.0,
        ...     sync_timeout=180.0,
        ...     command_timeout=5.0,
        ...     poll_interval=1.0,
        ...     max_fault_episodes=3,
        ...     stable_samples=3,
        ...     max_master_offset_ns=1000,
        ...     require_master_port=False,
        ...     skip_hw_timestamp_check=False,
        ... )
        >>> config.interfaces
        ('tsnnic0', 'tsnnic1')
    """

    node_role: NodeRole
    interfaces: Tuple[str, ...]
    ptp4l_service: Optional[str]
    pmc: str
    pmc_socket: Optional[str]
    transport_specific: int
    link_timeout: float
    port_registration_timeout: float
    pmc_timeout: float
    sync_timeout: float
    command_timeout: float
    poll_interval: float
    max_fault_episodes: int
    stable_samples: int
    max_master_offset_ns: Optional[int]
    require_master_port: bool
    skip_hw_timestamp_check: bool

class InterfaceAvailability(enum.Enum):
    """監視対象インターフェースの利用状態を表す列挙型である.

    Examples:
        >>> InterfaceAvailability.AVAILABLE.value
        'AVAILABLE'
    """

    AVAILABLE = "AVAILABLE"
    TRANSITIONING = "TRANSITIONING"
    FAILED = "FAILED"


class InterfaceStatusReason(enum.Enum):
    """インターフェース状態の判定理由を表す列挙型である.

    Examples:
        >>> InterfaceStatusReason.LINK_TIMEOUT.value
        'LINK_TIMEOUT'
    """

    READY_FOR_EVALUATION = "READY_FOR_EVALUATION"
    INTERFACE_NOT_FOUND = "INTERFACE_NOT_FOUND"
    HARDWARE_TIMESTAMP_UNAVAILABLE = "HARDWARE_TIMESTAMP_UNAVAILABLE"
    PHC_UNAVAILABLE = "PHC_UNAVAILABLE"
    LINK_WAIT = "LINK_WAIT"
    LINK_TIMEOUT = "LINK_TIMEOUT"
    PORT_REGISTRATION_WAIT = "PORT_REGISTRATION_WAIT"
    PORT_REGISTRATION_TIMEOUT = "PORT_REGISTRATION_TIMEOUT"
    PTP_STATE_TRANSITIONING = "PTP_STATE_TRANSITIONING"
    FAULT_RECOVERY = "FAULT_RECOVERY"
    FAULT_LIMIT_EXCEEDED = "FAULT_LIMIT_EXCEEDED"
    PORT_DISABLED = "PORT_DISABLED"


@dataclasses.dataclass(frozen=True)
class InterfaceObservation:
    """監視対象インターフェースの1回分の評価結果を保持する.

    Attributes:
        interface (str): 監視対象インターフェース名である。
        availability (InterfaceAvailability): readiness評価上の利用状態である。
        port (Optional[PtpPort]): 観測できたPTPポート情報である。
        reason (InterfaceStatusReason): 利用状態を決定した理由である。

    Examples:
        >>> observation = InterfaceObservation(
        ...     "tsnnic0",
        ...     InterfaceAvailability.TRANSITIONING,
        ...     None,
        ...     InterfaceStatusReason.PORT_REGISTRATION_WAIT,
        ... )
        >>> observation.port is None
        True
    """

    interface: str
    availability: InterfaceAvailability
    port: Optional[PtpPort]
    reason: InterfaceStatusReason


@dataclasses.dataclass
class InterfaceProgress:
    """インターフェース単位のreadiness進捗を保持するデータクラスである.

    Attributes:
        previous_port_state (Optional[PortState]): 直前に観測したPTPポート状態である。
        fault_episodes (int): 観測したFAULTY episode数である。
        link_wait_started_at (Optional[float]): carrier DOWN待機開始時刻である。
        registration_wait_started_at (Optional[float]): PTPポート登録待機開始時刻である。
        failed (bool): FAILEDへ確定済みであることを表す。
        failure_reason (Optional[InterfaceStatusReason]): 最初にFAILEDへ遷移した理由である。
        failure_reported (bool): FAILEDのERRORログを出力済みであることを表す。

    Examples:
        >>> progress = InterfaceProgress()
        >>> progress.fault_episodes
        0
    """

    previous_port_state: Optional[PortState] = None
    fault_episodes: int = 0
    link_wait_started_at: Optional[float] = None
    registration_wait_started_at: Optional[float] = None
    failed: bool = False
    failure_reason: Optional[InterfaceStatusReason] = None
    failure_reported: bool = False


@dataclasses.dataclass(frozen=True)
class PortStateCounts:
    """node role判定対象のPTPポート状態数を保持するデータクラスである.

    Attributes:
        master (int): MASTERポート数である。
        slave (int): SLAVEポート数である。
        passive (int): PASSIVEポート数である。

    Examples:
        >>> PortStateCounts(master=1, slave=0, passive=1).master
        1
    """

    master: int
    slave: int
    passive: int


@dataclasses.dataclass(frozen=True)
class NodeRoleEvaluation:
    """node roleのreadiness判定結果を保持するデータクラスである.

    Attributes:
        ready (bool): node role条件が成立したことを表す。
        counts (PortStateCounts): AVAILABLEなPTPポートの状態数である。
        failed_count (int): FAILEDインターフェース数である。
        transitioning_count (int): TRANSITIONINGインターフェース数である。

    Examples:
        >>> result = NodeRoleEvaluation(
        ...     True,
        ...     PortStateCounts(0, 1, 1),
        ...     0,
        ...     0,
        ... )
        >>> result.ready
        True
    """

    ready: bool
    counts: PortStateCounts
    failed_count: int
    transitioning_count: int


@dataclasses.dataclass
class NodeReadinessProgress:
    """ノード全体のreadiness進捗を保持するデータクラスである.

    Attributes:
        stable_samples (int): readiness条件が連続成立した回数である。
        interfaces (dict[str, InterfaceProgress]): IF単位の進捗状態である。
        previous_failed_interfaces (frozenset[str]): stable判定で使用した直前のFAILED集合である。
        reported_failed_interfaces (frozenset[str]): WARNING出力済みのFAILED集合である。
        previous_role_signature (Optional[Tuple[Tuple[str, PortState], ...]]):
            直前のAVAILABLEポート構成である。

    Examples:
        >>> progress = NodeReadinessProgress()
        >>> progress.stable_samples
        0
    """

    stable_samples: int = 0
    interfaces: dict[str, InterfaceProgress] = dataclasses.field(default_factory=dict)
    previous_failed_interfaces: frozenset[str] = frozenset()
    reported_failed_interfaces: frozenset[str] = frozenset()
    previous_role_signature: Optional[Tuple[Tuple[str, PortState], ...]] = None
