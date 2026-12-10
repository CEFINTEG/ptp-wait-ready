#!/usr/bin/env python3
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

"""linuxptpを使用するノードがPTP利用可能状態になるまで待機するモジュールである.

本モジュールは, 設定された複数のネットワークインターフェースについて,
ネットワーク, PHC, hardware timestamping, ptp4l, PTPポート状態および
同期品質を確認し, GRANDMASTER, CLIENTまたはBOUNDARY_CLOCKとしての
ノード単位readinessを判定する。

PORT_PROPERTIES_NPからLinuxインターフェース名とPTPポート状態を取得し,
一部NICがFAILEDとなった場合はその障害を報告した上で残存NICによる
readiness評価を継続する。CLIENTとBOUNDARY_CLOCKではTIME_STATUS_NPの
master_offsetを同期品質条件として使用し, gmPresentは必須条件としない。

タイムアウト計測にはPTPやNTPによるシステム時刻補正の影響を受けない
``time.monotonic()`` を使用する。

Examples:
    CLIENTとしてノード単位readinessを確認する例である。

    >>> exit_code = main([  # doctest: +SKIP
    ...     "--node-role", "CLIENT",
    ...     "--interface", "eth0",
    ...     "--interface", "eth1",
    ...     "--max-master-offset-ns", "1000",
    ... ])
    >>> exit_code  # doctest: +SKIP
    0
"""

from __future__ import annotations

from typing import Optional, Tuple

import argparse
import collections.abc
import dataclasses
import enum
import logging
import pathlib
import re
import shutil
import subprocess
import sys
import time

#
# パッケージ実行時と単独doctest実行時の双方で設定モジュールを読み込む
#
if __package__:
    from .configuration import (
        ConfigurationError,
        SchemaResourceError,
        create_v2_cli_settings,
        create_v2_runtime_config,
        load_and_validate_configuration,
        parse_v2_args,
    )
    from .model import (
        InterfaceAvailability,
        InterfaceObservation,
        InterfaceProgress,
        InterfaceStatusReason,
        NodeReadinessProgress,
        NodeRole,
        NodeRoleEvaluation,
        PortSelection,
        PortState,
        PortStateCounts,
        PtpPort,
        RuntimeConfig as NodeRuntimeConfig,
    )
else:
    from configuration import (
        ConfigurationError,
        SchemaResourceError,
        create_v2_cli_settings,
        create_v2_runtime_config,
        load_and_validate_configuration,
        parse_v2_args,
    )
    from model import (
        InterfaceAvailability,
        InterfaceObservation,
        InterfaceProgress,
        InterfaceStatusReason,
        NodeReadinessProgress,
        NodeRole,
        NodeRoleEvaluation,
        PortSelection,
        PortState,
        PortStateCounts,
        PtpPort,
        RuntimeConfig as NodeRuntimeConfig,
    )


LOG = logging.getLogger("ptp-wait-ready")


#
# 終了コード定義
#


class ExitCode(enum.IntEnum):
    """プログラムの終了コードを定義する列挙型である.

    Attributes:
        SUCCESS (int): 正常終了を表す。
        INTERFACE_NOT_FOUND (int): インターフェースが存在しないことを表す。
        PHC_NOT_FOUND (int): PHC が存在しないことを表す。
        TIMESTAMP_CAPABILITY_ERROR (int): タイムスタンプ機能不足を表す。
        PTP4L_NOT_RUNNING (int): ptp4l が停止していることを表す。
        PMC_UNAVAILABLE (int): pmc で ptp4l へ接続できないことを表す。
        PMC_OUTPUT_ERROR (int): pmc 応答を解析できないことを表す。
        LINK_TIMEOUT (int): carrier UP 待機のタイムアウトを表す。
        PTP_STATE_TIMEOUT (int): PTP 状態遷移のタイムアウトを表す。
        FAULT_RECOVERY_EXCEEDED (int): FAULTY 復旧回数超過を表す。
        PORT_DISABLED (int): PTP ポートが DISABLED であることを表す。
        SYNC_QUALITY_TIMEOUT (int): 同期品質確立のタイムアウトを表す。
        CONFIGURATION_ERROR (int): 設定内容の誤りを表す。
        INTERNAL_ERROR (int): 想定外の内部エラーを表す。
    """

    SUCCESS = 0

    INTERFACE_NOT_FOUND = 10
    PHC_NOT_FOUND = 11
    TIMESTAMP_CAPABILITY_ERROR = 12

    PTP4L_NOT_RUNNING = 20
    PMC_UNAVAILABLE = 21
    PMC_OUTPUT_ERROR = 22

    LINK_TIMEOUT = 30
    PTP_STATE_TIMEOUT = 31
    FAULT_RECOVERY_EXCEEDED = 32
    PORT_DISABLED = 33
    SYNC_QUALITY_TIMEOUT = 34

    CONFIGURATION_ERROR = 40

    INTERNAL_ERROR = 99


#
# PTP ポート状態定義
#


def parse_port_state(value: str) -> PortState:
    """文字列で表現された PTP portState を列挙型へ変換する.

    Args:
        value (str): linuxptp が返した portState 文字列である。

    Returns:
        PortState: 対応する PTP ポート状態である。

    Raises:
        PmcResponseError: 未知の portState が指定された場合に送出する。

    Examples:
        >>> parse_port_state("slave") is PortState.SLAVE
        True
    """
    #
    # portState 文字列の正規化および列挙型への変換
    #
    normalized_state = value.upper()

    try:
        state = PortState(normalized_state)
    except ValueError as exc:
        raise PmcResponseError(
            f"Unknown PTP portState: {value}"
        ) from exc
    else:
        return state


#
# PTP 管理情報保持用データクラス定義
#


@dataclasses.dataclass(frozen=True)
class TimeStatus:
    """TIME_STATUS_NPから取得した同期状態を保持するデータクラスである.

    Attributes:
        master_offset_ns (int): Master clockに対するオフセット値である。
            単位はナノ秒である。
        gm_present (Optional[bool]): Grandmasterの存在状態である。取得できない
            場合はNoneである。この値はreadiness判定には使用しない。
        gm_identity (Optional[str]): GrandmasterのClockIdentityである。取得できない
            場合はNoneである。この値はreadiness判定には使用しない。

    Examples:
        >>> status = TimeStatus(
        ...     master_offset_ns=-120,
        ...     gm_present=False,
        ...     gm_identity="001122.fffe.334455",
        ... )
        >>> abs(status.master_offset_ns)
        120
    """

    master_offset_ns: int
    gm_present: Optional[bool]
    gm_identity: Optional[str]


#
# PTP 待機処理用例外定義
#


class CommandExecutionError(RuntimeError):
    """外部コマンドの実行に失敗したことを表す例外である.

    Examples:
        >>> error = CommandExecutionError("command failed")
        >>> str(error)
        'command failed'
    """


class PmcError(RuntimeError):
    """pmc の処理で発生した異常を表す基底例外である.

    Examples:
        >>> error = PmcError("pmc error")
        >>> str(error)
        'pmc error'
    """


class PmcExecutionError(PmcError):
    """pmc コマンド自体を実行できない異常を表す例外である.

    Examples:
        >>> error = PmcExecutionError("pmc command not found")
        >>> str(error)
        'pmc command not found'
    """


class PmcCommunicationError(PmcError):
    """pmc と ptp4l の通信に失敗したことを表す例外である.

    一時的な Unix Domain Socket の未準備、command timeout、pmc の一時的な
    非0終了など、再試行可能な異常に使用する。

    Examples:
        >>> error = PmcCommunicationError("pmc timed out")
        >>> str(error)
        'pmc timed out'
    """


class PmcResponseError(PmcError):
    """pmc 応答の内容を正常に解析できない異常を表す例外である.

    Examples:
        >>> error = PmcResponseError("invalid PORT_DATA_SET")
        >>> str(error)
        'invalid PORT_DATA_SET'
    """


class PtpWaitError(RuntimeError):
    """PTP readiness 確認処理で発生する運用上の異常を表す例外である.

    Attributes:
        exit_code (ExitCode): 異常内容に対応する終了コードである。

    Examples:
        >>> error = PtpWaitError(
        ...     "interface not found",
        ...     ExitCode.INTERFACE_NOT_FOUND,
        ... )
        >>> error.exit_code == ExitCode.INTERFACE_NOT_FOUND
        True
    """

    def __init__(self, message: str, exit_code: ExitCode) -> None:
        """例外メッセージと終了コードを設定する.

        Args:
            message (str): 例外メッセージである。
            exit_code (ExitCode): プロセス終了時に使用する終了コードである。

        Examples:
            >>> error = PtpWaitError("error", ExitCode.INTERNAL_ERROR)
            >>> str(error)
            'error'
        """
        #
        # 基底例外クラスの初期化
        #
        super().__init__(message)

        #
        # 終了コードの保持
        #
        self.exit_code = exit_code


#
# 外部コマンド実行処理
#


def run_command(
    argv: collections.abc.Sequence[str],
    timeout: float,
) -> subprocess.CompletedProcess[str]:
    """外部コマンドを指定時間以内で実行する.

    shell を経由せず argv を直接 subprocess に渡すことで、shell expansion
    や quoting に依存しない形でコマンドを実行する。

    Args:
        argv (collections.abc.Sequence[str]): 実行するコマンドと引数である。
        timeout (float): コマンド実行を待機する最大秒数である。

    Returns:
        subprocess.CompletedProcess[str]: コマンドの実行結果である。

    Raises:
        CommandExecutionError: コマンドの起動に失敗した場合、または timeout を
            超過した場合に送出する。

    Examples:
        >>> result = run_command(
        ...     ("/bin/printf", "%s", "test"),
        ...     timeout=1.0,
        ... )
        >>> result.stdout
        'test'
    """
    #
    # 入力イテレータの一度限りの消費を避けるための引数固定化
    #
    command = tuple(argv)

    #
    # 実行コマンドのデバッグログ出力
    #
    LOG.debug(f"Executing: {' '.join(command)}")

    #
    # 外部コマンドの実行
    #
    try:
        result = subprocess.run(
            command,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise CommandExecutionError(
            f"Command timed out after {timeout:.1f}s: {' '.join(command)}"
        ) from exc
    except OSError as exc:
        raise CommandExecutionError(
            f"Failed to execute {' '.join(command)}: {exc}"
        ) from exc
    else:
        return result


#
# ネットワークインターフェース存在確認処理
#


def check_interface_exists(interface: str) -> None:
    """指定したネットワークインターフェースの存在を確認する.

    Args:
        interface (str): 確認対象のネットワークインターフェース名である。

    Raises:
        PtpWaitError: 指定したネットワークインターフェースが存在しない
            場合に送出する。

    Examples:
        >>> check_interface_exists("eth0")  # doctest: +SKIP
    """
    #
    # sysfs 上のネットワークインターフェースパス生成
    #
    interface_path = pathlib.Path("/sys/class/net") / interface

    #
    # ネットワークインターフェース存在判定
    #
    if not interface_path.exists():
        raise PtpWaitError(
            f"Network interface does not exist: {interface}",
            ExitCode.INTERFACE_NOT_FOUND,
        )

    #
    # 正常確認結果のログ出力
    #
    LOG.info(f"Network interface exists: {interface}")


#
# ネットワークリンク carrier 取得処理
#


def get_carrier(interface: str) -> bool:
    """指定したネットワークインターフェースの carrier 状態を取得する.

    Args:
        interface (str): 確認対象のネットワークインターフェース名である。

    Returns:
        bool: carrier が UP の場合は True、その他の場合は False である。

    Examples:
        >>> isinstance(get_carrier("eth0"), bool)  # doctest: +SKIP
        True
    """
    #
    # carrier 状態ファイルのパス生成
    #
    carrier_path = pathlib.Path("/sys/class/net") / interface / "carrier"

    #
    # carrier 状態の読み出し
    #
    try:
        carrier_value = carrier_path.read_text(
            encoding="ascii"
        ).strip()
    except OSError as exc:
        LOG.debug(f"Unable to read {carrier_path}: {exc}")
        return False
    else:
        return carrier_value == "1"


#
# ネットワークリンク確立待機処理
#


def wait_for_carrier(
    interface: str,
    timeout: float,
    poll_interval: float,
) -> None:
    """指定したインターフェースの carrier が UP になるまで待機する.

    Args:
        interface (str): 確認対象のネットワークインターフェース名である。
        timeout (float): carrier UP を待機する最大秒数である。
        poll_interval (float): carrier 状態を確認する間隔の秒数である。

    Raises:
        PtpWaitError: timeout までに carrier が UP しない場合に送出する。

    Examples:
        >>> wait_for_carrier("eth0", timeout=30.0, poll_interval=1.0)  # doctest: +SKIP
    """
    #
    # carrier 待機終了時刻の設定
    #
    deadline = time.monotonic() + timeout

    #
    # carrier UP 待機処理
    #
    while True:
        #
        # carrier UP の確認
        #
        if get_carrier(interface):
            LOG.info(f"Link carrier is UP: {interface}")
            return

        #
        # carrier 待機タイムアウト判定
        #
        if time.monotonic() >= deadline:
            raise PtpWaitError(
                (
                    f"Timed out waiting for carrier UP on {interface} "
                    f"after {timeout:.1f}s"
                ),
                ExitCode.LINK_TIMEOUT,
            )

        #
        # carrier 未確立状態のログ出力
        #
        LOG.info(f"Waiting for carrier UP: {interface}")

        #
        # 次回確認までの待機
        #
        time.sleep(poll_interval)


#
# hardware timestamping capability 確認処理
#


def find_missing_timestamp_capabilities(
    output: str,
) -> tuple[str, ...]:
    """不足している hardware timestamping capability を取得する.

    Args:
        output (str): ``ethtool -T`` の標準出力である。

    Returns:
        tuple[str, ...]: 出力内で確認できなかった必須 capability である。

    Examples:
        >>> output = '''
        ... hardware-transmit
        ... hardware-receive
        ... hardware-raw-clock
        ... '''
        >>> find_missing_timestamp_capabilities(output)
        ()
    """
    #
    # 必須 hardware timestamping capability の定義
    #
    required_capabilities = (
        "hardware-transmit",
        "hardware-receive",
        "hardware-raw-clock",
    )

    #
    # 不足 capability の抽出
    #
    missing_capabilities = tuple(
        capability
        for capability in required_capabilities
        if capability not in output
    )

    return missing_capabilities


#
# PHC インデックス取得処理
#


def parse_phc_index(output: str, interface: str) -> int:
    """ethtool の出力から PHC インデックスを取得する.

    Args:
        output (str): ``ethtool -T`` の標準出力である。
        interface (str): 確認対象のネットワークインターフェース名である。

    Returns:
        int: PHC のインデックスである。

    Raises:
        PtpWaitError: PHC 情報を取得できない場合、PHC が存在しない場合、
            または無効な PHC インデックスである場合に送出する。

    Examples:
        >>> parse_phc_index("PTP Hardware Clock: 2", "eth0")
        2
    """
    #
    # "PTP Hardware Clock:" に続く none または符号付き整数を取得する。
    # 例: "PTP Hardware Clock: 2" では "2"、
    #     "PTP Hardware Clock: none" では "none" にマッチする。
    #
    if (
        phc_match := re.search(
            r"PTP Hardware Clock:\s*(none|-?\d+)",
            output,
            re.IGNORECASE,
        )
    ) is None:
        raise PtpWaitError(
            f"Unable to determine PTP Hardware Clock for {interface}",
            ExitCode.PHC_NOT_FOUND,
        )

    #
    # PHC インデックス文字列の取得
    #
    phc_value = phc_match.group(1)

    #
    # PHC 非対応判定
    #
    if phc_value.lower() == "none":
        raise PtpWaitError(
            f"No PTP Hardware Clock associated with {interface}",
            ExitCode.PHC_NOT_FOUND,
        )

    #
    # PHC インデックスの数値化
    #
    phc_index = int(phc_value)

    #
    # PHC インデックス有効性確認
    #
    if phc_index < 0:
        raise PtpWaitError(
            f"No valid PTP Hardware Clock associated with {interface}",
            ExitCode.PHC_NOT_FOUND,
        )

    return phc_index


#
# ハードウェアタイムスタンプおよび PHC 確認処理
#


def check_hardware_timestamping(interface: str) -> int:
    """ハードウェアタイムスタンプ機能と PHC の利用可能性を確認する.

    ``ethtool -T`` の出力から送信、受信、および raw hardware clock の
    hardware timestamping capability を確認し、対応する PHC デバイスが
    存在することを確認する。

    Args:
        interface (str): 確認対象のネットワークインターフェース名である。

    Returns:
        int: ネットワークインターフェースに対応する PHC のインデックスである。

    Raises:
        PtpWaitError: ethtool が存在しない場合、hardware timestamping が
            不足する場合、または PHC が利用できない場合に送出する。
        RuntimeError: ethtool の実行自体に失敗した場合に送出する。

    Examples:
        >>> phc_index = check_hardware_timestamping("eth0")  # doctest: +SKIP
        >>> isinstance(phc_index, int)  # doctest: +SKIP
        True
    """
    #
    # ethtool コマンド存在確認
    #
    if shutil.which("ethtool") is None:
        raise PtpWaitError(
            "ethtool command not found",
            ExitCode.TIMESTAMP_CAPABILITY_ERROR,
        )

    #
    # hardware timestamping capability の取得
    #
    result = run_command(
        ("ethtool", "-T", interface),
        timeout=5.0,
    )

    #
    # ethtool 実行結果の確認
    #
    if result.returncode != 0:
        raise PtpWaitError(
            (
                f"ethtool -T failed for {interface}: "
                f"{result.stderr.strip()}"
            ),
            ExitCode.TIMESTAMP_CAPABILITY_ERROR,
        )

    #
    # hardware timestamping capability の確認
    #
    missing_capabilities = find_missing_timestamp_capabilities(
        result.stdout
    )

    if missing_capabilities:
        missing_text = ", ".join(missing_capabilities)

        raise PtpWaitError(
            (
                "Required hardware timestamping capabilities are "
                f"missing on {interface}: {missing_text}"
            ),
            ExitCode.TIMESTAMP_CAPABILITY_ERROR,
        )

    #
    # PHC インデックスの取得
    #
    phc_index = parse_phc_index(
        result.stdout,
        interface,
    )

    #
    # PHC デバイスパス生成
    #
    phc_path = pathlib.Path(f"/dev/ptp{phc_index}")

    #
    # PHC デバイス存在確認
    #
    if not phc_path.exists():
        raise PtpWaitError(
            f"PTP Hardware Clock device does not exist: {phc_path}",
            ExitCode.PHC_NOT_FOUND,
        )

    #
    # hardware timestamping および PHC 確認結果のログ出力
    #
    LOG.info(
        f"Hardware timestamping available: "
        f"interface={interface} phc={phc_path}"
    )

    return phc_index


#
# ptp4l systemd サービス状態確認処理
#


def check_ptp4l_service(service: Optional[str]) -> None:
    """ptp4l の systemd サービスが active であることを確認する.

    service に None が指定された場合は systemd サービス確認を省略する。

    Args:
        service (Optional[str]): 確認対象の systemd service unit 名である。

    Raises:
        PtpWaitError: systemctl が存在しない場合、または対象サービスが
            active でない場合に送出する。
        RuntimeError: systemctl の実行自体に失敗した場合に送出する。

    Examples:
        >>> check_ptp4l_service("ptp4l.service")  # doctest: +SKIP
    """
    #
    # systemd サービス確認省略判定
    #
    if service is None:
        return

    #
    # systemctl コマンド存在確認
    #
    if shutil.which("systemctl") is None:
        raise PtpWaitError(
            "systemctl command not found",
            ExitCode.PTP4L_NOT_RUNNING,
        )

    #
    # ptp4l サービス状態取得
    #
    result = run_command(
        ("systemctl", "is-active", "--quiet", service),
        timeout=5.0,
    )

    #
    # ptp4l active 状態判定
    #
    if result.returncode != 0:
        raise PtpWaitError(
            f"PTP service is not active: {service}",
            ExitCode.PTP4L_NOT_RUNNING,
        )


#
# pmc コマンドライン生成処理
#


def build_pmc_command(
    config: NodeRuntimeConfig,
    management_command: str,
) -> tuple[str, ...]:
    """pmc の実行コマンドラインを生成する.

    Args:
        config (NodeRuntimeConfig): pmc実行設定である。
        management_command (str): pmc に渡す Management command である。

    Returns:
        tuple[str, ...]: subprocess に渡す pmc の argv である。

    Examples:
        >>> config = NodeRuntimeConfig(
        ...     node_role=NodeRole.CLIENT,
        ...     interfaces=("eth0",),
        ...     ptp4l_service=None,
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
        >>> build_pmc_command(config, "GET PORT_PROPERTIES_NP")[-1]
        'GET PORT_PROPERTIES_NP'
    """
    #
    # pmc 基本オプションの設定
    #
    arguments = [
        config.pmc,
        "-u",
        "-b",
        "0",
        "-t",
        str(config.transport_specific),
    ]

    #
    # Unix Domain Socket 明示指定の追加
    #
    if config.pmc_socket is not None:
        arguments.extend(
            ("-s", config.pmc_socket)
        )

    #
    # Management command の追加
    #
    arguments.append(management_command)

    return tuple(arguments)


#
# pmc Management command 実行処理
#


def execute_pmc(
    config: NodeRuntimeConfig,
    management_command: str,
) -> str:
    """指定した pmc Management command を実行する.

    Args:
        config (NodeRuntimeConfig): pmc実行設定である。
        management_command (str): 実行する Management command である。

    Returns:
        str: pmc の標準出力である。

    Raises:
        PmcExecutionError: pmc コマンドを実行できない場合に送出する。
        PmcCommunicationError: pmc と ptp4l の通信に失敗した場合に送出する。

    Examples:
        >>> output = execute_pmc(config, "GET PORT_DATA_SET")  # doctest: +SKIP
        >>> "PORT_DATA_SET" in output  # doctest: +SKIP
        True
    """
    #
    # pmc コマンド存在確認
    #
    if shutil.which(config.pmc) is None:
        raise PmcExecutionError(
            f"pmc command not found: {config.pmc}"
        )

    #
    # pmc コマンドライン生成
    #
    command = build_pmc_command(
        config,
        management_command,
    )

    #
    # pmc コマンド実行
    #
    try:
        result = run_command(
            command,
            timeout=config.command_timeout,
        )
    except CommandExecutionError as exc:
        raise PmcCommunicationError(
            (
                f"Failed to communicate with ptp4l using pmc: "
                f"command={management_command}: {exc}"
            )
        ) from exc

    #
    # pmc 終了ステータス確認
    #
    if result.returncode != 0:
        raise PmcCommunicationError(
            (
                f"pmc command failed: "
                f"command={management_command}, "
                f"rc={result.returncode}, "
                f"stderr={result.stderr.strip()}"
            )
        )

    return result.stdout


#
# PORT_PROPERTIES_NP 解析処理
#


@dataclasses.dataclass
class _PortPropertiesFields:
    """PORT_PROPERTIES_NPの1応答を組み立てる途中状態を保持する.

    Attributes:
        port_identity (Optional[str]): PTPポート識別子である。
        port_state (Optional[PortState]): PTPポート状態である。
        timestamping (Optional[str]): timestamping方式である。
        interface (Optional[str]): Linuxネットワークインターフェース名である。

    Examples:
        >>> fields = _PortPropertiesFields()
        >>> fields.interface is None
        True
    """

    port_identity: Optional[str] = None
    port_state: Optional[PortState] = None
    timestamping: Optional[str] = None
    interface: Optional[str] = None


def _create_ptp_port(fields: _PortPropertiesFields) -> PtpPort:
    """PORT_PROPERTIES_NPの必須項目を検証してPTPポート情報を生成する.

    Args:
        fields (_PortPropertiesFields): 1応答から取得した項目である。

    Returns:
        PtpPort: 検証済みのPTPポート情報である。

    Raises:
        PmcResponseError: 必須項目が不足している場合に送出する。

    Examples:
        >>> fields = _PortPropertiesFields(
        ...     port_identity="245ebe.fffe.92091a-1",
        ...     port_state=PortState.SLAVE,
        ...     timestamping="HARDWARE",
        ...     interface="tsnnic0",
        ... )
        >>> _create_ptp_port(fields).interface
        'tsnnic0'
    """
    #
    # 不完全な応答を後段のノード判定へ渡さないため必須項目を個別に確認
    #
    if fields.port_identity is None:
        raise PmcResponseError(
            "PORT_PROPERTIES_NP response is missing required field: "
            "portIdentity"
        )

    if fields.port_state is None:
        raise PmcResponseError(
            "PORT_PROPERTIES_NP response is missing required field: portState"
        )

    if fields.timestamping is None:
        raise PmcResponseError(
            "PORT_PROPERTIES_NP response is missing required field: timestamping"
        )

    if fields.interface is None:
        raise PmcResponseError(
            "PORT_PROPERTIES_NP response is missing required field: interface"
        )

    return PtpPort(
        interface=fields.interface,
        port_identity=fields.port_identity,
        port_state=fields.port_state,
        timestamping=fields.timestamping,
    )


def iter_port_properties_np(
    output: str,
) -> collections.abc.Iterator[PtpPort]:
    """pmcのPORT_PROPERTIES_NP応答を順次解析する.

    Args:
        output (str): pmcが出力したPORT_PROPERTIES_NPのテキストである。

    Yields:
        PtpPort: 解析できたPTPポート情報である。

    Raises:
        PmcResponseError: 応答に必須項目がない場合または未知のportStateを
            検出した場合に送出する。

    Examples:
        >>> output = '''\n        ... 245ebe.fffe.92091a-1 seq 0 RESPONSE MANAGEMENT PORT_PROPERTIES_NP
        ...     portIdentity 245ebe.fffe.92091a-1
        ...     portState SLAVE
        ...     timestamping HARDWARE
        ...     interface tsnnic0
        ... '''\n        >>> port, = tuple(iter_port_properties_np(output))
        >>> port.port_state is PortState.SLAVE
        True
    """
    #
    # 管理応答の外側にあるsending行等を誤って解析しないため応答開始後だけ項目を収集
    #
    current_fields: Optional[_PortPropertiesFields] = None
    raw_line: str
    identity_match: Optional[re.Match[str]]
    state_match: Optional[re.Match[str]]
    timestamp_match: Optional[re.Match[str]]
    interface_match: Optional[re.Match[str]]

    for raw_line in output.splitlines():
        line: str = raw_line.strip()

        #
        # 次の応答へ移る前に直前の応答を必須項目まで含めて確定
        #
        if "RESPONSE MANAGEMENT PORT_PROPERTIES_NP" in line:
            if current_fields is not None:
                yield _create_ptp_port(current_fields)

            current_fields = _PortPropertiesFields()
            continue

        if current_fields is None:
            continue

        #
        # 行頭の"portIdentity", 1文字以上の空白, 続く非空白文字列を取得する。
        # 例: "portIdentity 245ebe.fffe.92091a-1"では識別子部分にマッチする。
        #
        if identity_match := re.match(r"portIdentity\s+(\S+)", line):
            current_fields.port_identity = identity_match.group(1)
            continue

        #
        # 行頭の"portState", 1文字以上の空白, 続く非空白文字列を取得する。
        # 例: "portState PASSIVE"では"PASSIVE"にマッチする。
        #
        if state_match := re.match(r"portState\s+(\S+)", line):
            current_fields.port_state = parse_port_state(state_match.group(1))
            continue

        #
        # 行頭の"timestamping", 1文字以上の空白, 続く非空白文字列を取得する。
        # 例: "timestamping HARDWARE"では"HARDWARE"にマッチする。
        #
        if timestamp_match := re.match(r"timestamping\s+(\S+)", line):
            current_fields.timestamping = timestamp_match.group(1)
            continue

        #
        # 行頭の"interface", 1文字以上の空白, 続く非空白文字列を取得する。
        # 例: "interface tsnnic0"では"tsnnic0"にマッチする。
        #
        if interface_match := re.match(r"interface\s+(\S+)", line):
            current_fields.interface = interface_match.group(1)

    #
    # 出力末尾の応答も次応答開始行がないため明示的に確定
    #
    if current_fields is not None:
        yield _create_ptp_port(current_fields)


def _validate_unique_ptp_ports(ports: Tuple[PtpPort, ...]) -> None:
    """PTPポート応答内で識別情報が重複していないことを確認する.

    Args:
        ports (Tuple[PtpPort, ...]): 検証対象のPTPポート情報である。

    Raises:
        PmcResponseError: interfaceまたはportIdentityが重複する場合に送出する。

    Examples:
        >>> port = PtpPort("tsnnic0", "clock-1", PortState.SLAVE, "HARDWARE")
        >>> _validate_unique_ptp_ports((port,))
    """
    #
    # 同一interfaceを異なるPTPポートへ誤対応させないため重複を検出
    #
    seen_interfaces: set[str] = set()
    seen_identities: set[str] = set()

    port: PtpPort
    for port in ports:
        if port.interface in seen_interfaces:
            raise PmcResponseError(
                f"Duplicate PORT_PROPERTIES_NP interface: {port.interface}"
            )

        if port.port_identity in seen_identities:
            raise PmcResponseError(
                "Duplicate PORT_PROPERTIES_NP portIdentity: "
                f"{port.port_identity}"
            )

        seen_interfaces.add(port.interface)
        seen_identities.add(port.port_identity)


def parse_port_properties_np(output: str) -> Tuple[PtpPort, ...]:
    """pmcのPORT_PROPERTIES_NP応答全体を解析する.

    Args:
        output (str): pmcが出力したPORT_PROPERTIES_NPのテキストである。

    Returns:
        Tuple[PtpPort, ...]: 応答順に並んだPTPポート情報である。

    Raises:
        PmcResponseError: 解析可能な応答がない場合, 必須項目が不足する場合,
            未知のportStateを検出した場合, または識別情報が重複する場合に
            送出する。

    Examples:
        >>> output = '''\n        ... RESPONSE MANAGEMENT PORT_PROPERTIES_NP
        ...     portIdentity clock-1
        ...     portState MASTER
        ...     timestamping HARDWARE
        ...     interface tsnnic0
        ... '''\n        >>> parse_port_properties_np(output)[0].interface
        'tsnnic0'
    """
    #
    # 後段が同じ観測集合を複数回利用できるよう解析結果をtupleへ確定
    #
    ports: Tuple[PtpPort, ...] = tuple(iter_port_properties_np(output))

    if not ports:
        raise PmcResponseError(
            "pmc returned no parsable PORT_PROPERTIES_NP"
        )

    _validate_unique_ptp_ports(ports)
    return ports


def query_port_properties(
    config: NodeRuntimeConfig,
) -> Tuple[PtpPort, ...]:
    """ptp4lからPORT_PROPERTIES_NPを1回取得して全PTPポートを返す.

    Args:
        config (NodeRuntimeConfig): ノード単位PTP readinessの実行設定である。

    Returns:
        Tuple[PtpPort, ...]: linuxptpが返した全PTPポート情報である。

    Raises:
        PmcExecutionError: pmcコマンドを実行できない場合に送出する。
        PmcCommunicationError: pmcとptp4lの通信に失敗した場合に送出する。
        PmcResponseError: PORT_PROPERTIES_NP応答を解析できない場合に送出する。

    Examples:
        >>> ports = query_port_properties(config)  # doctest: +SKIP
        >>> len(ports) >= 1  # doctest: +SKIP
        True
    """
    #
    # ポート件数に比例したpmc問い合わせを避けるため全ポートを1回で取得
    #
    output: str = execute_pmc(config, "GET PORT_PROPERTIES_NP")
    return parse_port_properties_np(output)


def select_configured_ports(
    interfaces: Tuple[str, ...],
    ports: Tuple[PtpPort, ...],
) -> PortSelection:
    """設定されたインターフェースと観測PTPポートを照合する.

    設定にないPTPポートは判定対象へ含めず, 設定にあるが観測できない
    インターフェースはmissing_interfacesとして保持する。

    Args:
        interfaces (Tuple[str, ...]): 設定された監視対象インターフェースである。
        ports (Tuple[PtpPort, ...]): PORT_PROPERTIES_NPから取得したポートである。

    Returns:
        PortSelection: 観測できた設定対象ポートと未検出IFの照合結果である。

    Examples:
        >>> port = PtpPort("tsnnic0", "clock-1", PortState.SLAVE, "HARDWARE")
        >>> result = select_configured_ports(("tsnnic0", "tsnnic1"), (port,))
        >>> result.missing_interfaces
        ('tsnnic1',)
    """
    #
    # 設定順を維持して後段のログや診断結果を運用者の指定順と一致させる
    #
    port_by_interface: dict[str, PtpPort] = {
        port.interface: port
        for port in ports
    }
    selected_ports: list[PtpPort] = []
    missing_interfaces: list[str] = []

    interface: str
    port: Optional[PtpPort]
    for interface in interfaces:
        if port := port_by_interface.get(interface):
            selected_ports.append(port)
        else:
            missing_interfaces.append(interface)

    return PortSelection(
        ports=tuple(selected_ports),
        missing_interfaces=tuple(missing_interfaces),
    )


#
# TIME_STATUS_NP 解析処理
#


def parse_time_status(output: str) -> TimeStatus:
    """pmc の TIME_STATUS_NP 応答を解析する.

    Args:
        output (str): pmc が出力した TIME_STATUS_NP のテキストである。

    Returns:
        TimeStatus: Master offset と診断用 Grandmaster 情報を保持する同期状態で
            ある。

    Raises:
        PmcResponseError: readiness 判定に必須の master_offset を TIME_STATUS_NP から
            取得できない場合に送出する。

    Examples:
        >>> output = '''
        ... RESPONSE MANAGEMENT TIME_STATUS_NP
        ...     master_offset              -25
        ...     gmPresent                  true
        ...     gmIdentity                 001122.fffe.334455
        ... '''
        >>> status = parse_time_status(output)
        >>> status.master_offset_ns
        -25
        >>> status.gm_present
        True
    """
    #
    # TIME_STATUS_NP 解析状態の初期化
    #
    master_offset: Optional[int] = None
    gm_present: Optional[bool] = None
    gm_identity: Optional[str] = None
    in_time_status = False

    #
    # TIME_STATUS_NP 応答解析処理
    #
    for raw_line in output.splitlines():
        line = raw_line.strip()

        #
        # TIME_STATUS_NP 応答開始位置の検出
        #
        if "RESPONSE MANAGEMENT TIME_STATUS_NP" in line:
            in_time_status = True
            continue

        #
        # TIME_STATUS_NP 応答外の行の除外
        #
        if not in_time_status:
            continue

        #
        # 行頭の "master_offset"、1文字以上の空白、その後の符号付き整数を取得する。
        # 例: "master_offset -25" では "-25" にマッチする。
        #
        if master_offset_match := re.match(
            r"master_offset\s+(-?\d+)",
            line,
        ):
            master_offset = int(
                master_offset_match.group(1)
            )
            continue

        #
        # 行頭の "gmPresent"、1文字以上の空白、その後の true/false を取得する。
        # 例: "gmPresent true" では "true" にマッチする。
        #
        if gm_present_match := re.match(
            r"gmPresent\s+(true|false)",
            line,
            re.IGNORECASE,
        ):
            gm_present = (
                gm_present_match.group(1).lower()
                == "true"
            )
            continue

        #
        # 行頭の "gmIdentity"、1文字以上の空白、その後の非空白文字列を取得する。
        # 例: "gmIdentity 001122.fffe.334455" では
        #     "001122.fffe.334455" にマッチする。
        #
        if gm_identity_match := re.match(
            r"gmIdentity\s+(\S+)",
            line,
        ):
            gm_identity = gm_identity_match.group(1)

    #
    # master_offset 取得確認
    #
    if master_offset is None:
        raise PmcResponseError(
            "TIME_STATUS_NP does not contain master_offset"
        )

    return TimeStatus(
        master_offset_ns=master_offset,
        gm_present=gm_present,
        gm_identity=gm_identity,
    )


#
# TIME_STATUS_NP 取得処理
#


def query_time_status(
    config: NodeRuntimeConfig,
) -> TimeStatus:
    """ptp4l から TIME_STATUS_NP を取得する.

    Args:
        config (NodeRuntimeConfig): PTP readiness確認用のpmc実行設定である。

    Returns:
        TimeStatus: ptp4l が保持する現在の同期状態である。

    Raises:
        PmcExecutionError: pmc コマンドを実行できない場合に送出する。
        PmcCommunicationError: pmc と ptp4l の通信に失敗した場合に送出する。
        PmcResponseError: TIME_STATUS_NP の解析に失敗した場合に送出する。

    Examples:
        >>> status = query_time_status(config)  # doctest: +SKIP
        >>> isinstance(status.master_offset_ns, int)  # doctest: +SKIP
        True
    """
    #
    # TIME_STATUS_NP の取得
    #
    output = execute_pmc(
        config,
        "GET TIME_STATUS_NP",
    )

    #
    # TIME_STATUS_NP の解析
    #
    return parse_time_status(output)


#
# SLAVE 同期品質判定処理
#


def is_master_offset_acceptable(
    time_status: TimeStatus,
    max_master_offset_ns: int,
) -> bool:
    """master_offset が許容範囲内であるか判定する.

    Args:
        time_status (TimeStatus): 現在の TIME_STATUS_NP 情報である。
        max_master_offset_ns (int): 許容する master_offset 絶対値の最大値で
            ある。単位はナノ秒である。

    Returns:
        bool: master_offset が許容範囲内の場合は True である。

    Examples:
        >>> status = TimeStatus(-100, True, "001122.fffe.334455")
        >>> is_master_offset_acceptable(status, 1000)
        True
        >>> is_master_offset_acceptable(status, 50)
        False
    """
    #
    # master_offset 絶対値の許容範囲判定
    #
    return (
        abs(time_status.master_offset_ns)
        <= max_master_offset_ns
    )


#
# FAULTY 遷移回数判定処理
#


def entered_faulty_state(
    current_state: PortState,
    previous_state: Optional[PortState],
) -> bool:
    """現在のサンプルで新たに FAULTY へ遷移したか判定する.

    Args:
        current_state (PortState): 現在の PTP portState である。
        previous_state (Optional[PortState]): 直前の PTP portState である。

    Returns:
        bool: 新しい FAULTY episode である場合は True である。

    Examples:
        >>> entered_faulty_state(PortState.FAULTY, PortState.LISTENING)
        True
        >>> entered_faulty_state(PortState.FAULTY, PortState.FAULTY)
        False
    """
    #
    # FAULTY への新規遷移判定
    #
    return (
        current_state is PortState.FAULTY
        and previous_state is not PortState.FAULTY
    )


#
# ノード単位readiness評価モデル定義
#


@dataclasses.dataclass(frozen=True)
class NodeReadinessResult:
    """ノード単位readiness成立時の最終結果を保持するデータクラスである.

    Attributes:
        observations (Tuple[InterfaceObservation, ...]): 最終観測周期のIF状態である。
        role_evaluation (NodeRoleEvaluation): 最終node role判定結果である。
        time_status (Optional[TimeStatus]): 最終同期品質情報である。

    Examples:
        >>> counts = PortStateCounts(master=1, slave=0, passive=0)
        >>> role = NodeRoleEvaluation(True, counts, 0, 0)
        >>> result = NodeReadinessResult((), role, None)
        >>> result.role_evaluation.ready
        True
    """

    observations: Tuple[InterfaceObservation, ...]
    role_evaluation: NodeRoleEvaluation
    time_status: Optional[TimeStatus]


#
# インターフェース障害状態更新処理
#


def mark_interface_failed(
    progress: InterfaceProgress,
    reason: InterfaceStatusReason,
) -> None:
    """インターフェースを最初の原因を保持したままFAILEDへ遷移させる.

    Args:
        progress (InterfaceProgress): 更新対象のIF単位進捗状態である。
        reason (InterfaceStatusReason): FAILEDへ遷移させた原因である。

    Examples:
        >>> progress = InterfaceProgress()
        >>> mark_interface_failed(progress, InterfaceStatusReason.LINK_TIMEOUT)
        >>> progress.failed
        True
        >>> mark_interface_failed(progress, InterfaceStatusReason.PORT_DISABLED)
        >>> progress.failure_reason is InterfaceStatusReason.LINK_TIMEOUT
        True
    """
    #
    # 最初の障害原因を維持して派生障害で根本原因を上書きしないための処理
    #
    if progress.failed:
        return

    progress.failed = True
    progress.failure_reason = reason


def update_fault_episode(
    port_state: PortState,
    progress: InterfaceProgress,
) -> None:
    """PTPポート状態に基づいてインターフェース単位のFAULTY episodeを更新する.

    Args:
        port_state (PortState): 現在のPTPポート状態である。
        progress (InterfaceProgress): 更新対象のIF単位進捗状態である。

    Examples:
        >>> progress = InterfaceProgress(previous_port_state=PortState.PASSIVE)
        >>> update_fault_episode(PortState.FAULTY, progress)
        >>> progress.fault_episodes
        1
        >>> update_fault_episode(PortState.FAULTY, progress)
        >>> progress.fault_episodes
        1
    """
    #
    # 同一FAULTY継続を複数episodeとして数えないため新規遷移時だけ加算する
    #
    if entered_faulty_state(port_state, progress.previous_port_state):
        progress.fault_episodes += 1

    progress.previous_port_state = port_state


def _failure_reason_text(reason: InterfaceStatusReason) -> str:
    """インターフェース障害理由を利用者向け英語メッセージへ変換する.

    Args:
        reason (InterfaceStatusReason): 障害理由である。

    Returns:
        str: ログへ出力する障害理由の英語文字列である。

    Examples:
        >>> _failure_reason_text(InterfaceStatusReason.LINK_TIMEOUT)
        'link timeout exceeded'
    """
    #
    # 判定ロジックとログ文言を分離して状態追加時の影響範囲を限定するための対応表
    #
    messages: dict[InterfaceStatusReason, str] = {
        InterfaceStatusReason.INTERFACE_NOT_FOUND: "network interface does not exist",
        InterfaceStatusReason.HARDWARE_TIMESTAMP_UNAVAILABLE: (
            "hardware timestamping is unavailable"
        ),
        InterfaceStatusReason.PHC_UNAVAILABLE: "PTP Hardware Clock is unavailable",
        InterfaceStatusReason.LINK_TIMEOUT: "link timeout exceeded",
        InterfaceStatusReason.PORT_REGISTRATION_TIMEOUT: (
            "PORT_PROPERTIES_NP registration timeout exceeded"
        ),
        InterfaceStatusReason.FAULT_LIMIT_EXCEEDED: (
            "FAULTY episode limit exceeded"
        ),
        InterfaceStatusReason.PORT_DISABLED: "PTP port is DISABLED",
    }
    return messages.get(reason, reason.value.lower().replace("_", " "))


def _initial_failure_reason(error: PtpWaitError) -> InterfaceStatusReason:
    """初期検査例外をIF単位障害理由へ変換する.

    Args:
        error (PtpWaitError): 初期検査で発生した運用上の異常である。

    Returns:
        InterfaceStatusReason: IF単位で保持する障害理由である。

    Examples:
        >>> error = PtpWaitError("missing", ExitCode.INTERFACE_NOT_FOUND)
        >>> _initial_failure_reason(error) is InterfaceStatusReason.INTERFACE_NOT_FOUND
        True
    """
    #
    # 既存終了コードを利用して初期検査の根本原因をIF単位状態へ保持するための変換
    #
    reason_by_exit_code: dict[ExitCode, InterfaceStatusReason] = {
        ExitCode.INTERFACE_NOT_FOUND: InterfaceStatusReason.INTERFACE_NOT_FOUND,
        ExitCode.PHC_NOT_FOUND: InterfaceStatusReason.PHC_UNAVAILABLE,
        ExitCode.TIMESTAMP_CAPABILITY_ERROR: (
            InterfaceStatusReason.HARDWARE_TIMESTAMP_UNAVAILABLE
        ),
    }
    return reason_by_exit_code.get(
        error.exit_code,
        InterfaceStatusReason.HARDWARE_TIMESTAMP_UNAVAILABLE,
    )


#
# ノード単位readiness初期化処理
#


def initialize_node_readiness(
    config: NodeRuntimeConfig,
) -> NodeReadinessProgress:
    """監視対象NICを初期検査してノード単位進捗状態を生成する.

    Args:
        config (NodeRuntimeConfig): ノード単位PTP readinessの実行設定である。

    Returns:
        NodeReadinessProgress: IF単位進捗を初期化したノード進捗状態である。

    Raises:
        CommandExecutionError: hardware timestamping確認コマンドの実行自体に
            失敗した場合に送出する。

    Examples:
        >>> progress = initialize_node_readiness(config)  # doctest: +SKIP
        >>> len(progress.interfaces) >= 1  # doctest: +SKIP
        True
    """
    #
    # 設定された全NICを同じ状態機械で追跡するための進捗格納先を初期化する
    #
    interface_progress: dict[str, InterfaceProgress] = {}
    interface: str
    for interface in config.interfaces:
        progress: InterfaceProgress = InterfaceProgress()
        interface_progress[interface] = progress

        #
        # 静的なNIC異常は待機で回復しないため初期検査でFAILEDへ確定する
        #
        try:
            check_interface_exists(interface)
            if not config.skip_hw_timestamp_check:
                check_hardware_timestamping(interface)
        except PtpWaitError as exc:
            mark_interface_failed(progress, _initial_failure_reason(exc))

    node_progress: NodeReadinessProgress = NodeReadinessProgress(
        interfaces=interface_progress,
    )
    return node_progress


#
# carrier待機状態評価処理
#


def _update_link_wait(
    config: NodeRuntimeConfig,
    progress: InterfaceProgress,
    now: float,
) -> None:
    """carrier DOWN状態のtimeout進捗を更新する補助関数である.

    Args:
        config (NodeRuntimeConfig): ノード単位PTP readinessの実行設定である。
        progress (InterfaceProgress): IF単位進捗状態である。
        now (float): ``time.monotonic()`` で取得した現在時刻である。

    Examples:
        >>> progress = InterfaceProgress(link_wait_started_at=1.0)
        >>> _update_link_wait  # doctest: +ELLIPSIS
        <function _update_link_wait at ...>
    """
    #
    # この補助関数は状態分類とinterface名の組み立てを分離するためタイマーだけを更新する
    #
    if progress.link_wait_started_at is None:
        progress.link_wait_started_at = now
        return

    elapsed: float = now - progress.link_wait_started_at
    if elapsed >= config.link_timeout:
        mark_interface_failed(
            progress,
            InterfaceStatusReason.LINK_TIMEOUT,
        )


def evaluate_interface_state(
    config: NodeRuntimeConfig,
    interface: str,
    port: Optional[PtpPort],
    progress: InterfaceProgress,
    now: float,
    carrier_up: bool,
) -> InterfaceObservation:
    """監視対象インターフェースの現在状態をreadiness用に分類する.

    Args:
        config (NodeRuntimeConfig): ノード単位PTP readinessの実行設定である。
        interface (str): 評価対象インターフェース名である。
        port (Optional[PtpPort]): PORT_PROPERTIES_NPで観測したPTPポートである。
        progress (InterfaceProgress): IF単位進捗状態である。
        now (float): ``time.monotonic()`` で取得した現在時刻である。
        carrier_up (bool): 現在のcarrier状態である。

    Returns:
        InterfaceObservation: 1観測周期のIF状態評価結果である。

    Examples:
        >>> config = NodeRuntimeConfig(  # doctest: +SKIP
        ...     NodeRole.CLIENT, ("eth0",), None, "pmc", None, 1,
        ...     30.0, 30.0, 30.0, 180.0, 5.0, 1.0, 3, 3, 1000, False, True,
        ... )
        >>> evaluate_interface_state  # doctest: +ELLIPSIS
        <function evaluate_interface_state at ...>
    """
    #
    # FAILEDは不可逆として最初の障害原因を保持するため以後の派生状態を評価しない
    #
    if progress.failed:
        reason: InterfaceStatusReason = (
            progress.failure_reason
            or InterfaceStatusReason.PORT_DISABLED
        )
        return InterfaceObservation(
            interface,
            InterfaceAvailability.FAILED,
            port,
            reason,
        )

    #
    # carrier異常をPTP登録消失より先に評価して派生現象を根本原因にしないための判定
    #
    if not carrier_up:
        _update_link_wait(config, progress, now)
        if progress.failed:
            return InterfaceObservation(
                interface,
                InterfaceAvailability.FAILED,
                port,
                progress.failure_reason or InterfaceStatusReason.LINK_TIMEOUT,
            )
        return InterfaceObservation(
            interface,
            InterfaceAvailability.TRANSITIONING,
            port,
            InterfaceStatusReason.LINK_WAIT,
        )

    progress.link_wait_started_at = None

    #
    # carrier確立後にPTPポート登録を待ち, 一時的な応答消失を直ちに故障扱いしない
    #
    if port is None:
        if progress.registration_wait_started_at is None:
            progress.registration_wait_started_at = now
        registration_elapsed: float = now - progress.registration_wait_started_at
        if registration_elapsed >= config.port_registration_timeout:
            mark_interface_failed(
                progress,
                InterfaceStatusReason.PORT_REGISTRATION_TIMEOUT,
            )
            return InterfaceObservation(
                interface,
                InterfaceAvailability.FAILED,
                None,
                progress.failure_reason
                or InterfaceStatusReason.PORT_REGISTRATION_TIMEOUT,
            )
        return InterfaceObservation(
            interface,
            InterfaceAvailability.TRANSITIONING,
            None,
            InterfaceStatusReason.PORT_REGISTRATION_WAIT,
        )

    progress.registration_wait_started_at = None

    #
    # FAULTY episodeはIF単位で独立して数え, 許容上限内ではlinuxptpの復旧を待つ
    #
    if port.port_state is PortState.FAULTY:
        update_fault_episode(port.port_state, progress)
        if progress.fault_episodes > config.max_fault_episodes:
            mark_interface_failed(
                progress,
                InterfaceStatusReason.FAULT_LIMIT_EXCEEDED,
            )
            return InterfaceObservation(
                interface,
                InterfaceAvailability.FAILED,
                port,
                progress.failure_reason
                or InterfaceStatusReason.FAULT_LIMIT_EXCEEDED,
            )
        return InterfaceObservation(
            interface,
            InterfaceAvailability.TRANSITIONING,
            port,
            InterfaceStatusReason.FAULT_RECOVERY,
        )

    progress.previous_port_state = port.port_state

    #
    # DISABLEDは自動復旧待ちの対象外として当該IFだけをFAILEDへ確定する
    #
    if port.port_state is PortState.DISABLED:
        mark_interface_failed(
            progress,
            InterfaceStatusReason.PORT_DISABLED,
        )
        return InterfaceObservation(
            interface,
            InterfaceAvailability.FAILED,
            port,
            progress.failure_reason or InterfaceStatusReason.PORT_DISABLED,
        )

    #
    # BMCA収束途中の状態は他NICのrole条件が成立していてもノードをreadyにしない
    #
    transitioning_states: frozenset[PortState] = frozenset(
        {
            PortState.INITIALIZING,
            PortState.LISTENING,
            PortState.PRE_MASTER,
            PortState.UNCALIBRATED,
        }
    )
    if port.port_state in transitioning_states:
        return InterfaceObservation(
            interface,
            InterfaceAvailability.TRANSITIONING,
            port,
            InterfaceStatusReason.PTP_STATE_TRANSITIONING,
        )

    #
    # MASTER, SLAVE, PASSIVEだけをnode role判定に使用できる安定状態として扱う
    #
    return InterfaceObservation(
        interface,
        InterfaceAvailability.AVAILABLE,
        port,
        InterfaceStatusReason.READY_FOR_EVALUATION,
    )


def evaluate_interface_states(
    config: NodeRuntimeConfig,
    selection: PortSelection,
    progress: NodeReadinessProgress,
    now: float,
) -> Tuple[InterfaceObservation, ...]:
    """設定された全インターフェースを1観測周期分評価する.

    Args:
        config (NodeRuntimeConfig): ノード単位PTP readinessの実行設定である。
        selection (PortSelection): 設定IFとPORT_PROPERTIES_NPの照合結果である。
        progress (NodeReadinessProgress): ノード単位進捗状態である。
        now (float): ``time.monotonic()`` で取得した現在時刻である。

    Returns:
        Tuple[InterfaceObservation, ...]: 設定順に並んだIF状態評価結果である。

    Examples:
        >>> evaluate_interface_states  # doctest: +ELLIPSIS
        <function evaluate_interface_states at ...>
    """
    #
    # 設定順を維持して運用者が指定したNIC順とログ上の評価順を一致させる
    #
    port_by_interface: dict[str, PtpPort] = {
        port.interface: port
        for port in selection.ports
    }
    observations: list[InterfaceObservation] = []

    interface: str
    for interface in config.interfaces:
        interface_progress: InterfaceProgress = progress.interfaces[interface]
        port: Optional[PtpPort] = port_by_interface.get(interface)
        carrier_up: bool = get_carrier(interface) if not interface_progress.failed else False
        observation: InterfaceObservation = evaluate_interface_state(
            config,
            interface,
            port,
            interface_progress,
            now,
            carrier_up,
        )
        observations.append(observation)

    return tuple(observations)


#
# node role判定処理
#


def count_available_port_states(
    observations: Tuple[InterfaceObservation, ...],
) -> PortStateCounts:
    """AVAILABLEなPTPポートのMASTER, SLAVE, PASSIVE数を集計する.

    Args:
        observations (Tuple[InterfaceObservation, ...]): IF状態評価結果である。

    Returns:
        PortStateCounts: AVAILABLEなPTPポート状態数である。

    Examples:
        >>> count_available_port_states(())
        PortStateCounts(master=0, slave=0, passive=0)
    """
    #
    # role条件に使用する3状態だけをAVAILABLE観測から数えて判定責務を単純化する
    #
    master_count: int = 0
    slave_count: int = 0
    passive_count: int = 0
    observation: InterfaceObservation
    for observation in observations:
        if observation.availability is not InterfaceAvailability.AVAILABLE:
            continue
        if observation.port is None:
            continue
        if observation.port.port_state is PortState.MASTER:
            master_count += 1
        elif observation.port.port_state is PortState.SLAVE:
            slave_count += 1
        elif observation.port.port_state is PortState.PASSIVE:
            passive_count += 1

    return PortStateCounts(
        master=master_count,
        slave=slave_count,
        passive=passive_count,
    )


def _grandmaster_role_ready(counts: PortStateCounts) -> bool:
    """GRANDMASTERのnode role条件を判定する.

    Args:
        counts (PortStateCounts): AVAILABLEなPTPポート状態数である。

    Returns:
        bool: GRANDMASTER条件が成立する場合はTrueである。

    Examples:
        >>> _grandmaster_role_ready(PortStateCounts(1, 0, 1))
        True
    """
    #
    # GRANDMASTERではSLAVEを許容せず1本以上のMASTERによる時刻供給を要求する
    #
    return counts.slave == 0 and counts.master >= 1


def _client_role_ready(counts: PortStateCounts) -> bool:
    """CLIENTのnode role条件を判定する.

    Args:
        counts (PortStateCounts): AVAILABLEなPTPポート状態数である。

    Returns:
        bool: CLIENT条件が成立する場合はTrueである。

    Examples:
        >>> _client_role_ready(PortStateCounts(0, 1, 2))
        True
    """
    #
    # CLIENTでは上流同期ポートをちょうど1本としMASTERポートを許容しない
    #
    return counts.slave == 1 and counts.master == 0


def _boundary_clock_role_ready(
    counts: PortStateCounts,
    require_master_port: bool,
) -> bool:
    """BOUNDARY_CLOCKのnode role条件を判定する.

    Args:
        counts (PortStateCounts): AVAILABLEなPTPポート状態数である。
        require_master_port (bool): MASTERポートを1本以上要求する指定である。

    Returns:
        bool: BOUNDARY_CLOCK条件が成立する場合はTrueである。

    Examples:
        >>> _boundary_clock_role_ready(PortStateCounts(1, 1, 0), True)
        True
        >>> _boundary_clock_role_ready(PortStateCounts(0, 1, 1), True)
        False
    """
    #
    # 上流SLAVEを1本要求し, MASTER必須条件だけを運用設定に応じて追加する
    #
    if counts.slave != 1:
        return False
    if require_master_port:
        return counts.master >= 1
    return True


def evaluate_node_role(
    config: NodeRuntimeConfig,
    observations: Tuple[InterfaceObservation, ...],
) -> NodeRoleEvaluation:
    """監視対象IFの観測結果からnode role条件を評価する.

    Args:
        config (NodeRuntimeConfig): ノード単位PTP readinessの実行設定である。
        observations (Tuple[InterfaceObservation, ...]): IF状態評価結果である。

    Returns:
        NodeRoleEvaluation: role条件と状態数を含む評価結果である。

    Examples:
        >>> evaluate_node_role  # doctest: +ELLIPSIS
        <function evaluate_node_role at ...>
    """
    #
    # BMCA収束途中のNICが後からrole構成を変える可能性があるため先に待機状態を数える
    #
    transitioning_count: int = sum(
        1
        for observation in observations
        if observation.availability is InterfaceAvailability.TRANSITIONING
    )
    failed_count: int = sum(
        1
        for observation in observations
        if observation.availability is InterfaceAvailability.FAILED
    )
    counts: PortStateCounts = count_available_port_states(observations)

    if transitioning_count > 0:
        return NodeRoleEvaluation(
            ready=False,
            counts=counts,
            failed_count=failed_count,
            transitioning_count=transitioning_count,
        )

    #
    # role固有条件を独立関数へ委譲して複合条件の増加を防ぐ
    #
    ready: bool
    if config.node_role is NodeRole.GRANDMASTER:
        ready = _grandmaster_role_ready(counts)
    elif config.node_role is NodeRole.CLIENT:
        ready = _client_role_ready(counts)
    else:
        ready = _boundary_clock_role_ready(
            counts,
            config.require_master_port,
        )

    return NodeRoleEvaluation(
        ready=ready,
        counts=counts,
        failed_count=failed_count,
        transitioning_count=transitioning_count,
    )


def build_role_signature(
    observations: Tuple[InterfaceObservation, ...],
) -> Tuple[Tuple[str, PortState], ...]:
    """AVAILABLEなポート構成を安定性判定用の正規化形式へ変換する.

    Args:
        observations (Tuple[InterfaceObservation, ...]): IF状態評価結果である。

    Returns:
        Tuple[Tuple[str, PortState], ...]: interface名順のポート状態構成である。

    Examples:
        >>> build_role_signature(())
        ()
    """
    #
    # 設定順やpmc応答順の差を状態変化と誤認しないためinterface名順へ正規化する
    #
    signature_items: list[Tuple[str, PortState]] = []
    observation: InterfaceObservation
    for observation in observations:
        if observation.availability is not InterfaceAvailability.AVAILABLE:
            continue
        if observation.port is None:
            continue
        signature_items.append(
            (observation.interface, observation.port.port_state)
        )

    signature_items.sort(key=lambda item: item[0])
    return tuple(signature_items)


def current_failed_interfaces(
    observations: Tuple[InterfaceObservation, ...],
) -> frozenset[str]:
    """現在FAILEDとして確定しているインターフェース集合を取得する.

    Args:
        observations (Tuple[InterfaceObservation, ...]): IF状態評価結果である。

    Returns:
        frozenset[str]: FAILEDインターフェース名の集合である。

    Examples:
        >>> current_failed_interfaces(())
        frozenset()
    """
    #
    # FAILED集合の変化を冗長性低下とstable samplesの両方で同じ基準にする
    #
    return frozenset(
        observation.interface
        for observation in observations
        if observation.availability is InterfaceAvailability.FAILED
    )


def all_interfaces_failed(
    observations: Tuple[InterfaceObservation, ...],
) -> bool:
    """監視対象インターフェースがすべてFAILEDであることを判定する.

    Args:
        observations (Tuple[InterfaceObservation, ...]): IF状態評価結果である。

    Returns:
        bool: 1本以上の対象があり全てFAILEDの場合はTrueである。

    Examples:
        >>> all_interfaces_failed(())
        False
    """
    #
    # 対象0件を全故障と誤認せず, 実際に全NICが失われた場合だけ即時異常終了する
    #
    if not observations:
        return False
    return all(
        observation.availability is InterfaceAvailability.FAILED
        for observation in observations
    )


#
# node readiness安定性更新処理
#


def update_node_stability(
    sample_ready: bool,
    failed_interfaces: frozenset[str],
    role_signature: Tuple[Tuple[str, PortState], ...],
    progress: NodeReadinessProgress,
) -> int:
    """node構成変化とサンプル成立状態から連続成立回数を更新する.

    Args:
        sample_ready (bool): 現在の観測周期でreadiness条件が成立した状態である。
        failed_interfaces (frozenset[str]): 現在のFAILED集合である。
        role_signature (Tuple[Tuple[str, PortState], ...]): AVAILABLEポート構成である。
        progress (NodeReadinessProgress): ノード単位進捗状態である。

    Returns:
        int: 更新後の連続成立回数である。

    Examples:
        >>> progress = NodeReadinessProgress()
        >>> update_node_stability(True, frozenset(), (("eth0", PortState.SLAVE),), progress)
        1
    """
    #
    # 判定対象集合やPTP role構成が変わった場合は新しい構成で安定性を確認し直す
    #
    configuration_changed: bool = (
        failed_interfaces != progress.previous_failed_interfaces
        or role_signature != progress.previous_role_signature
    )
    if configuration_changed:
        progress.stable_samples = 0

    #
    # 同じ観測周期がreadyなら構成変更直後でも1件目として有効に数える
    #
    if sample_ready:
        progress.stable_samples += 1
    else:
        progress.stable_samples = 0

    progress.previous_failed_interfaces = failed_interfaces
    progress.previous_role_signature = role_signature
    return progress.stable_samples


#
# インターフェース障害ログ出力処理
#


def report_new_interface_failures(
    config: NodeRuntimeConfig,
    observations: Tuple[InterfaceObservation, ...],
    progress: NodeReadinessProgress,
) -> None:
    """新しくFAILEDへ遷移したNICと冗長性低下を重複なくログ出力する.

    Args:
        config (NodeRuntimeConfig): ノード単位PTP readinessの実行設定である。
        observations (Tuple[InterfaceObservation, ...]): IF状態評価結果である。
        progress (NodeReadinessProgress): ノード単位進捗状態である。

    Examples:
        >>> report_new_interface_failures(config, (), progress)  # doctest: +SKIP
    """
    #
    # 最初の根本原因だけをERRORとして残し毎pollの同一エラーでログを埋めない
    #
    observation: InterfaceObservation
    for observation in observations:
        if observation.availability is not InterfaceAvailability.FAILED:
            continue
        interface_progress: InterfaceProgress = progress.interfaces[
            observation.interface
        ]
        if interface_progress.failure_reported:
            continue
        LOG.error(
            (
                f"PTP interface {observation.interface} is unavailable: "
                f"{_failure_reason_text(observation.reason)}"
            )
        )
        interface_progress.failure_reported = True

    #
    # FAILED集合が増えた時だけ冗長性低下を通知し同じWARNINGを繰り返さない
    #
    failed_interfaces: frozenset[str] = current_failed_interfaces(observations)
    if (
        failed_interfaces != progress.reported_failed_interfaces
        and failed_interfaces
    ):
        available_count: int = len(config.interfaces) - len(failed_interfaces)
        LOG.warning(
            (
                "Continuing PTP readiness evaluation with "
                f"{available_count} of {len(config.interfaces)} "
                "configured interfaces"
            )
        )
        progress.reported_failed_interfaces = failed_interfaces


#
# 同期品質確認対象role判定処理
#


def node_role_requires_sync_check(role: NodeRole) -> bool:
    """node roleでTIME_STATUS_NP同期品質確認が必要であることを判定する.

    Args:
        role (NodeRole): ノードに期待するPTP上の役割である。

    Returns:
        bool: CLIENTまたはBOUNDARY_CLOCKの場合はTrueである。

    Examples:
        >>> node_role_requires_sync_check(NodeRole.CLIENT)
        True
        >>> node_role_requires_sync_check(NodeRole.GRANDMASTER)
        False
    """
    #
    # 上流masterへ同期するroleだけでmaster_offsetをreadiness条件として使用する
    #
    return role in {NodeRole.CLIENT, NodeRole.BOUNDARY_CLOCK}


def evaluate_node_sync_quality(
    config: NodeRuntimeConfig,
) -> Tuple[bool, Optional[TimeStatus]]:
    """CLIENTまたはBOUNDARY_CLOCKの同期品質をTIME_STATUS_NPで評価する.

    Args:
        config (NodeRuntimeConfig): ノード単位PTP readinessの実行設定である。

    Returns:
        Tuple[bool, Optional[TimeStatus]]: 同期品質成立状態と取得できた同期情報である。

    Raises:
        PtpWaitError: pmc応答異常またはpmc実行不能を検出した場合に送出する。
        ConfigurationError: 同期品質閾値が設定されていない場合に送出する。

    Examples:
        >>> evaluate_node_sync_quality(config)  # doctest: +SKIP
    """
    #
    # v2意味検証後も内部不整合を早期検出できるよう同期roleでは閾値存在を再確認する
    #
    if config.max_master_offset_ns is None:
        raise ConfigurationError(
            "readiness.max_master_offset_ns is required for synchronized node roles"
        )

    #
    # 一時的なpmc通信失敗はノード全体を即時停止せず次pollで再試行する
    #
    try:
        time_status: TimeStatus = query_time_status(config)
    except PmcResponseError as exc:
        raise PtpWaitError(
            f"Invalid pmc TIME_STATUS_NP response: {exc}",
            ExitCode.PMC_OUTPUT_ERROR,
        ) from exc
    except PmcExecutionError as exc:
        raise PtpWaitError(
            str(exc),
            ExitCode.PMC_UNAVAILABLE,
        ) from exc
    except PmcCommunicationError as exc:
        check_ptp4l_service(config.ptp4l_service)
        LOG.warning(f"Temporary TIME_STATUS_NP query failure: {exc}")
        return False, None

    ready: bool = is_master_offset_acceptable(
        time_status,
        config.max_master_offset_ns,
    )
    if ready:
        LOG.info(
            (
                "Node synchronization sample OK: "
                f"offset={time_status.master_offset_ns} ns "
                f"gmPresent={time_status.gm_present} "
                f"gm={time_status.gm_identity}"
            )
        )
    else:
        LOG.info(
            (
                "Node synchronization not ready: "
                f"offset={time_status.master_offset_ns} ns "
                f"limit={config.max_master_offset_ns} ns "
                f"gmPresent={time_status.gm_present} "
                f"gm={time_status.gm_identity}"
            )
        )
    return ready, time_status


#
# pmc管理インターフェース利用可能状態待機処理
#


def wait_for_node_pmc(config: NodeRuntimeConfig) -> None:
    """pmcからPORT_PROPERTIES_NPを取得できるまで待機する.

    Args:
        config (NodeRuntimeConfig): ノード単位PTP readinessの実行設定である。

    Raises:
        PtpWaitError: pmcを実行できない場合, 応答を解析できない場合, または
            指定時間以内にPORT_PROPERTIES_NPを取得できない場合に送出する。

    Examples:
        >>> wait_for_node_pmc(config)  # doctest: +SKIP
    """
    #
    # ptp4l起動直後のUDS準備遅延を一時障害として再試行できるよう終了時刻を設定する
    #
    deadline: float = time.monotonic() + config.pmc_timeout
    last_error: Optional[PmcCommunicationError] = None

    while time.monotonic() < deadline:
        try:
            ports: Tuple[PtpPort, ...] = query_port_properties(config)
        except PmcResponseError as exc:
            raise PtpWaitError(
                f"Invalid pmc PORT_PROPERTIES_NP response: {exc}",
                ExitCode.PMC_OUTPUT_ERROR,
            ) from exc
        except PmcExecutionError as exc:
            raise PtpWaitError(str(exc), ExitCode.PMC_UNAVAILABLE) from exc
        except PmcCommunicationError as exc:
            last_error = exc
            check_ptp4l_service(config.ptp4l_service)
            LOG.info(f"Waiting for pmc response: {exc}")
        else:
            LOG.info(f"pmc available: ports={len(ports)}")
            return

        time.sleep(config.poll_interval)

    raise PtpWaitError(
        (
            f"Timed out waiting for pmc after {config.pmc_timeout:.1f}s: "
            f"{last_error}"
        ),
        ExitCode.PMC_UNAVAILABLE,
    )


#
# ノード単位readiness待機処理
#


def wait_for_node_readiness(
    config: NodeRuntimeConfig,
    progress: NodeReadinessProgress,
) -> NodeReadinessResult:
    """設定された複数NICでノード単位PTP readinessが成立するまで待機する.

    Args:
        config (NodeRuntimeConfig): ノード単位PTP readinessの実行設定である。
        progress (NodeReadinessProgress): 初期検査済みのノード進捗状態である。

    Returns:
        NodeReadinessResult: readiness成立時の最終観測結果である。

    Raises:
        PtpWaitError: 全NIC故障, pmc異常, またはreadiness timeoutを検出した場合に
            送出する。
        ConfigurationError: 同期roleの内部設定不整合を検出した場合に送出する。

    Examples:
        >>> wait_for_node_readiness(config, progress)  # doctest: +SKIP
    """
    #
    # PTP時刻補正の影響を受けずに全体timeoutを測定するため単調増加時計を使用する
    #
    deadline: float = time.monotonic() + config.sync_timeout
    last_time_status: Optional[TimeStatus] = None
    role_condition_seen: bool = False

    while True:
        now: float = time.monotonic()
        if now >= deadline:
            timeout_exit_code: ExitCode = (
                ExitCode.SYNC_QUALITY_TIMEOUT
                if role_condition_seen and node_role_requires_sync_check(config.node_role)
                else ExitCode.PTP_STATE_TIMEOUT
            )
            raise PtpWaitError(
                (
                    "Timed out waiting for node PTP readiness; "
                    f"stable_samples={progress.stable_samples}"
                ),
                timeout_exit_code,
            )

        #
        # 全PTPポートを1回のpmc問い合わせで取得して設定NICだけを照合する
        #
        try:
            ports: Tuple[PtpPort, ...] = query_port_properties(config)
        except PmcResponseError as exc:
            raise PtpWaitError(
                f"Invalid pmc PORT_PROPERTIES_NP response: {exc}",
                ExitCode.PMC_OUTPUT_ERROR,
            ) from exc
        except PmcExecutionError as exc:
            raise PtpWaitError(str(exc), ExitCode.PMC_UNAVAILABLE) from exc
        except PmcCommunicationError as exc:
            check_ptp4l_service(config.ptp4l_service)
            LOG.warning(f"Temporary PORT_PROPERTIES_NP query failure: {exc}")
            progress.stable_samples = 0
            time.sleep(config.poll_interval)
            continue

        selection: PortSelection = select_configured_ports(
            config.interfaces,
            ports,
        )
        observations: Tuple[InterfaceObservation, ...] = evaluate_interface_states(
            config,
            selection,
            progress,
            now,
        )

        #
        # FAILED初回ERRORと冗長性低下WARNINGをstable状態更新前に現在集合と比較して出力する
        #
        report_new_interface_failures(config, observations, progress)

        if all_interfaces_failed(observations):
            raise PtpWaitError(
                "All configured PTP interfaces are unavailable",
                ExitCode.PTP_STATE_TIMEOUT,
            )

        role_evaluation: NodeRoleEvaluation = evaluate_node_role(
            config,
            observations,
        )
        sample_ready: bool = role_evaluation.ready
        last_time_status = None
        if role_evaluation.ready:
            role_condition_seen = True

        #
        # role条件未成立時の不要なTIME_STATUS_NP問い合わせを避ける
        #
        if sample_ready and node_role_requires_sync_check(config.node_role):
            sample_ready, last_time_status = evaluate_node_sync_quality(config)

        failed_interfaces: frozenset[str] = current_failed_interfaces(observations)
        role_signature: Tuple[Tuple[str, PortState], ...] = build_role_signature(
            observations
        )
        stable_samples: int = update_node_stability(
            sample_ready,
            failed_interfaces,
            role_signature,
            progress,
        )

        LOG.info(
            (
                "Node readiness sample: "
                f"role={config.node_role.value} "
                f"master={role_evaluation.counts.master} "
                f"slave={role_evaluation.counts.slave} "
                f"passive={role_evaluation.counts.passive} "
                f"failed={role_evaluation.failed_count} "
                f"transitioning={role_evaluation.transitioning_count} "
                f"stable={stable_samples}/{config.stable_samples}"
            )
        )

        if stable_samples >= config.stable_samples:
            return NodeReadinessResult(
                observations=observations,
                role_evaluation=role_evaluation,
                time_status=last_time_status,
            )

        time.sleep(config.poll_interval)


#
# ノード単位PTP readiness全体処理
#


def run_node_readiness_check(
    config: NodeRuntimeConfig,
) -> NodeReadinessResult:
    """ノード単位PTP readiness確認処理全体を実行する.

    Args:
        config (NodeRuntimeConfig): ノード単位PTP readinessの実行設定である。

    Returns:
        NodeReadinessResult: readiness成立時の最終状態である。

    Raises:
        PtpWaitError: PTP readiness確認で運用上の異常を検出した場合に送出する。
        CommandExecutionError: 初期検査用外部コマンドの実行に失敗した場合に送出する。

    Examples:
        >>> run_node_readiness_check(config)  # doctest: +SKIP
    """
    #
    # NIC単位障害を残存NICで縮退評価できるよう静的検査をノード進捗へ集約する
    #
    progress: NodeReadinessProgress = initialize_node_readiness(config)

    #
    # 初期検査でFAILEDになったNICは共通観測基盤の確認前に根本原因を記録する
    #
    initial_observations: Tuple[InterfaceObservation, ...] = tuple(
        InterfaceObservation(
            interface,
            InterfaceAvailability.FAILED,
            None,
            interface_progress.failure_reason
            or InterfaceStatusReason.INTERFACE_NOT_FOUND,
        )
        for interface, interface_progress in progress.interfaces.items()
        if interface_progress.failed
    )
    report_new_interface_failures(config, initial_observations, progress)

    if len(initial_observations) == len(config.interfaces):
        raise PtpWaitError(
            "All configured PTP interfaces failed initial validation",
            ExitCode.PTP_STATE_TIMEOUT,
        )

    #
    # ptp4lとpmcは全NICに共通する観測基盤のため利用不能時はノード全体異常とする
    #
    check_ptp4l_service(config.ptp4l_service)
    wait_for_node_pmc(config)
    return wait_for_node_readiness(config, progress)


#
# ノード単位実行設定ログ出力処理
#


def log_node_runtime_config(
    config: NodeRuntimeConfig,
    config_path: Optional[str],
) -> None:
    """最終的に採用したノード単位実行設定をDEBUGログへ出力する.

    Args:
        config (NodeRuntimeConfig): 最終的なノード単位実行設定である。
        config_path (Optional[str]): 明示指定されたYAML設定ファイルである。

    Examples:
        >>> log_node_runtime_config(config, None)  # doctest: +SKIP
    """
    #
    # 設定dict全体をdumpせず既知の非機密項目だけを明示して将来の機密値追加に備える
    #
    LOG.debug(
        (
            "Effective node configuration: "
            f"config={config_path or '<none>'} "
            f"node_role={config.node_role.value} "
            f"interfaces={','.join(config.interfaces)} "
            f"ptp4l_service={config.ptp4l_service} "
            f"pmc={config.pmc} "
            f"pmc_socket={config.pmc_socket} "
            f"transport_specific={config.transport_specific} "
            f"link_timeout={config.link_timeout} "
            f"port_registration_timeout={config.port_registration_timeout} "
            f"pmc_timeout={config.pmc_timeout} "
            f"sync_timeout={config.sync_timeout} "
            f"command_timeout={config.command_timeout} "
            f"poll_interval={config.poll_interval} "
            f"max_fault_episodes={config.max_fault_episodes} "
            f"stable_samples={config.stable_samples} "
            f"max_master_offset_ns={config.max_master_offset_ns} "
            f"require_master_port={config.require_master_port} "
            f"skip_hw_timestamp_check={config.skip_hw_timestamp_check}"
        )
    )


def log_node_readiness_result(
    config: NodeRuntimeConfig,
    result: NodeReadinessResult,
) -> None:
    """ノード単位PTP readiness成立結果をログへ出力する.

    Args:
        config (NodeRuntimeConfig): ノード単位PTP readinessの実行設定である。
        result (NodeReadinessResult): readiness成立時の最終結果である。

    Examples:
        >>> log_node_readiness_result(config, result)  # doctest: +SKIP
    """
    #
    # roleと冗長性低下状態を1行で確認できるよう最終ポート数を集約して出力する
    #
    counts: PortStateCounts = result.role_evaluation.counts
    base_message: str = (
        "PTP ready: "
        f"role={config.node_role.value} "
        f"available={counts.master + counts.slave + counts.passive} "
        f"failed={result.role_evaluation.failed_count} "
        f"master={counts.master} "
        f"slave={counts.slave} "
        f"passive={counts.passive}"
    )
    if result.time_status is None:
        LOG.info(base_message)
        return

    LOG.info(
        (
            f"{base_message} "
            f"gm={result.time_status.gm_identity} "
            f"master_offset={result.time_status.master_offset_ns} ns"
        )
    )

#
# ノード単位コマンドライン引数解析処理
#


def parse_node_args(
    argv: Optional[collections.abc.Sequence[str]] = None,
) -> argparse.Namespace:
    """ノード単位readiness用コマンドライン引数を解析する.

    Args:
        argv (Optional[collections.abc.Sequence[str]]): 解析対象のCLI引数である。
            Noneの場合は``sys.argv``を使用する。

    Returns:
        argparse.Namespace: 解析済みCLI引数である。

    Raises:
        SystemExit: CLI引数の構文または型が不正な場合に送出される。

    Examples:
        >>> args = parse_node_args([
        ...     "--node-role", "CLIENT",
        ...     "--interface", "eth0",
        ...     "--max-master-offset-ns", "1000",
        ... ])
        >>> args.node_role
        'CLIENT'
    """
    #
    # YAMLとCLIのv2統合規則を単一実装へ集約するためconfiguration側の解析器を使用する
    #
    args: argparse.Namespace = parse_v2_args(argv)
    return args


def create_node_runtime_config(
    args: argparse.Namespace,
) -> NodeRuntimeConfig:
    """CLIとYAML設定からノード単位readiness実行設定を生成する.

    Args:
        args (argparse.Namespace): ``parse_node_args()`` の解析結果である。

    Returns:
        NodeRuntimeConfig: 意味検証済みのノード単位実行設定である。

    Raises:
        ConfigurationError: YAMLまたはCLI統合後の設定内容が不正な場合に送出する。
        SchemaResourceError: インストール済みJSON Schemaに異常がある場合に送出する。

    Examples:
        >>> args = parse_node_args([
        ...     "--node-role", "CLIENT",
        ...     "--interface", "eth0",
        ...     "--max-master-offset-ns", "1000",
        ... ])
        >>> create_node_runtime_config(args).node_role is NodeRole.CLIENT
        True
    """
    #
    # --config指定時だけYAMLを読み込みCLI単独実行では自動探索を行わない
    #
    file_settings: Optional[dict] = None
    config_path: Optional[str] = getattr(args, "config", None)
    if config_path is not None:
        file_settings = load_and_validate_configuration(config_path)

    #
    # CLI明示値だけをYAML階層へ変換してCLI > YAML > 既定値の順で統合する
    #
    cli_settings: dict = create_v2_cli_settings(args)
    config: NodeRuntimeConfig = create_v2_runtime_config(
        file_settings,
        cli_settings,
    )
    return config

#
# ロギング初期化処理
#


def configure_logging(verbose: bool) -> None:
    """プログラムのロギングを初期化する.

    壁時計の日時はアプリケーション側で生成せず、systemd journal 等の
    ログ収集基盤へ委ねる。

    Args:
        verbose (bool): True の場合は DEBUG レベルを有効化する。

    Examples:
        >>> configure_logging(False)  # doctest: +SKIP
    """
    #
    # ログレベルの選択
    #
    log_level = (
        logging.DEBUG
        if verbose
        else logging.INFO
    )

    #
    # ロギング設定
    #
    logging.basicConfig(
        level=log_level,
        format="{levelname} {name}: {message}",
        style="{",
    )


