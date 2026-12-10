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

"""ノード単位PTP readiness設定形式v2の単体テストを提供する."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

import argparse
import pytest

from ptp_wait_ready.configuration import (
    ConfigurationError,
    create_v2_cli_settings,
    create_v2_default_settings,
    create_v2_effective_settings,
    create_v2_runtime_config,
    load_and_validate_configuration,
    parse_v2_args,
    validate_v2_effective_settings,
)
from ptp_wait_ready.model import NodeRole, RuntimeConfig


def _write_v2_yaml(tmp_path: Path, contents: str) -> Path:
    """テスト用のv2 YAML設定ファイルを作成する.

    Args:
        tmp_path (Path): pytestが提供する一時ディレクトリである。
        contents (str): YAMLファイル内容である。

    Returns:
        Path: 作成したYAML設定ファイルである。

    Examples:
        >>> True
        True
    """
    #
    # 各試験を独立させて同じファイル名を安全に再利用するため一時領域へ出力
    #
    path: Path = tmp_path / "v2.yaml"
    path.write_text(contents, encoding="utf-8")
    return path


def _create_valid_client_settings() -> Dict[str, Any]:
    """CLIENT用の最小v2設定値を生成する.

    Returns:
        Dict[str, Any]: CLIENT固有の必須値を含むv2設定値である。

    Examples:
        >>> settings = _create_valid_client_settings()
        >>> settings["node_role"]
        'CLIENT'
    """
    #
    # role固有検証だけを変化させられるよう共通の正常設定を1か所で生成
    #
    settings: Dict[str, Any] = {
        "version": 2,
        "node_role": "CLIENT",
        "interfaces": ["tsnnic0", "tsnnic1"],
        "readiness": {
            "max_master_offset_ns": 1000,
        },
    }
    return settings


def test_node_role_values() -> None:
    """NodeRoleが仕様で定めた3種類だけを持つことを確認する.

    Examples:
        >>> True
        True
    """
    #
    # CLIとYAMLの列挙値が異ならないよう公開値を集合として比較
    #
    roles: set[str] = {
        NodeRole.GRANDMASTER.value,
        NodeRole.CLIENT.value,
        NodeRole.BOUNDARY_CLOCK.value,
    }
    assert roles == {"GRANDMASTER", "CLIENT", "BOUNDARY_CLOCK"}


def test_v2_defaults_do_not_select_node_configuration() -> None:
    """v2既定値がnode roleとinterfacesを暗黙指定しないことを確認する.

    Examples:
        >>> True
        True
    """
    #
    # ノード構成の誤推定を防ぐため必須構成値が既定値にないことを確認
    #
    settings: Dict[str, Any] = create_v2_default_settings()
    assert settings["version"] == 2
    assert "node_role" not in settings
    assert "interfaces" not in settings
    assert settings["timeout"]["port_registration"] == 30.0


def test_parse_v2_args_accepts_multiple_interfaces() -> None:
    """v2 CLIが複数の--interfaceを指定順に保持することを確認する.

    Examples:
        >>> True
        True
    """
    #
    # CLI指定集合でYAMLのinterfaces全体を置換するため指定順を保持して解析
    #
    args: argparse.Namespace = parse_v2_args(
        (
            "--node-role", "CLIENT",
            "--interface", "tsnnic0",
            "--interface", "tsnnic1",
        )
    )
    assert args.interfaces == ["tsnnic0", "tsnnic1"]
    assert args.node_role == "CLIENT"


def test_parse_v2_args_rejects_unknown_node_role() -> None:
    """v2 CLIが未定義のnode roleを拒否することを確認する.

    Examples:
        >>> True
        True
    """
    #
    # node roleの表記誤りを設定統合前に検出するためargparseのchoicesを確認
    #
    with pytest.raises(SystemExit):
        parse_v2_args(("--node-role", "SLAVE",))


def test_create_v2_cli_settings_replaces_interfaces_as_one_set() -> None:
    """CLIの複数interface指定が1つの設定集合として生成されることを確認する.

    Examples:
        >>> True
        True
    """
    #
    # YAML側の監視対象を部分追加せずCLI指定集合で置換できる構造を確認
    #
    args: argparse.Namespace = parse_v2_args(
        (
            "--interface", "tsnnic2",
            "--interface", "tsnnic3",
        )
    )
    cli_settings: Dict[str, Any] = create_v2_cli_settings(args)
    assert cli_settings["interfaces"] == ["tsnnic2", "tsnnic3"]


def test_v2_cli_settings_do_not_include_omitted_values() -> None:
    """CLI未指定値がYAML設定を上書きしないことを確認する.

    Examples:
        >>> True
        True
    """
    #
    # argparse既定値によるYAML上書きを防止するため空CLIから空設定を生成
    #
    args: argparse.Namespace = parse_v2_args(())
    cli_settings: Dict[str, Any] = create_v2_cli_settings(args)
    assert cli_settings == {}


def test_v2_cli_overrides_yaml_and_preserves_other_defaults() -> None:
    """v2設定の優先順位がCLI, YAML, 組み込み既定値の順になることを確認する.

    Examples:
        >>> True
        True
    """
    #
    # 同一階層の一部だけをCLIで上書きして他の既定値が失われないことを確認
    #
    file_settings: Dict[str, Any] = _create_valid_client_settings()
    file_settings["timeout"] = {"sync": 60.0}
    cli_settings: Dict[str, Any] = {
        "interfaces": ["tsnnic2"],
        "timeout": {"sync": 30.0},
    }
    effective_settings: Dict[str, Any] = create_v2_effective_settings(
        file_settings,
        cli_settings,
    )
    assert effective_settings["interfaces"] == ["tsnnic2"]
    assert effective_settings["timeout"]["sync"] == 30.0
    assert effective_settings["timeout"]["link"] == 30.0


def test_load_valid_v2_yaml(tmp_path: Path) -> None:
    """正常なv2 YAMLをDraft 7スキーマで検証できることを確認する.

    Args:
        tmp_path (Path): pytestの一時ディレクトリである。

    Examples:
        >>> True
        True
    """
    #
    # スキーマv2で必須となるversion, node_role, interfacesを含む最小設定を読込
    #
    path: Path = _write_v2_yaml(
        tmp_path,
        "version: 2\n"
        "node_role: CLIENT\n"
        "interfaces:\n"
        "  - tsnnic0\n"
        "readiness:\n"
        "  max_master_offset_ns: 1000\n",
    )
    settings: Dict[str, Any] = load_and_validate_configuration(str(path))
    assert settings["version"] == 2
    assert settings["interfaces"] == ["tsnnic0"]


def test_v2_schema_rejects_duplicate_interfaces(tmp_path: Path) -> None:
    """v2 YAMLが重複interfaceをスキーマ段階で拒否することを確認する.

    Args:
        tmp_path (Path): pytestの一時ディレクトリである。

    Examples:
        >>> True
        True
    """
    #
    # 同一NICの二重計数を防止するuniqueItems制約を実ファイル経路で確認
    #
    path: Path = _write_v2_yaml(
        tmp_path,
        "version: 2\n"
        "node_role: CLIENT\n"
        "interfaces:\n"
        "  - tsnnic0\n"
        "  - tsnnic0\n",
    )
    with pytest.raises(ConfigurationError, match="non-unique"):
        load_and_validate_configuration(str(path))


def test_v2_schema_rejects_empty_interfaces(tmp_path: Path) -> None:
    """v2 YAMLが空のinterfacesをスキーマ段階で拒否することを確認する.

    Args:
        tmp_path (Path): pytestの一時ディレクトリである。

    Examples:
        >>> True
        True
    """
    #
    # 監視対象が0本の状態でreadinessを成立させないためminItems制約を確認
    #
    path: Path = _write_v2_yaml(
        tmp_path,
        "version: 2\nnode_role: CLIENT\ninterfaces: []\n",
    )
    with pytest.raises(ConfigurationError) as exc_info:
        load_and_validate_configuration(str(path))

    message: str = str(exc_info.value)
    assert "interfaces" in message
    assert str(path) in message


def test_validate_v2_client_requires_master_offset() -> None:
    """CLIENTがmaster_offset許容値を必須とすることを確認する.

    Examples:
        >>> True
        True
    """
    #
    # CLIENTの同期品質を未確認のままreadiness判定へ進めない制約を確認
    #
    file_settings: Dict[str, Any] = {
        "version": 2,
        "node_role": "CLIENT",
        "interfaces": ["tsnnic0"],
    }
    settings: Dict[str, Any] = create_v2_effective_settings(file_settings, {})
    with pytest.raises(ConfigurationError, match="required for CLIENT"):
        validate_v2_effective_settings(settings)


def test_validate_v2_client_rejects_require_master_port() -> None:
    """CLIENTがrequire_master_port=trueを拒否することを確認する.

    Examples:
        >>> True
        True
    """
    #
    # CLIENTでMASTERポートを要求するとrole定義と矛盾するため意味検証で拒否
    #
    file_settings: Dict[str, Any] = _create_valid_client_settings()
    file_settings["readiness"]["require_master_port"] = True
    settings: Dict[str, Any] = create_v2_effective_settings(file_settings, {})
    with pytest.raises(ConfigurationError, match="only valid for BOUNDARY_CLOCK"):
        validate_v2_effective_settings(settings)


def test_validate_v2_grandmaster_rejects_master_offset() -> None:
    """GRANDMASTERがmax_master_offset_nsの数値指定を拒否することを確認する.

    Examples:
        >>> True
        True
    """
    #
    # GRANDMASTERでは上流masterへの同期品質を判定しないため不要な閾値を拒否
    #
    file_settings: Dict[str, Any] = {
        "version": 2,
        "node_role": "GRANDMASTER",
        "interfaces": ["tsnnic0"],
        "readiness": {"max_master_offset_ns": 1000},
    }
    settings: Dict[str, Any] = create_v2_effective_settings(file_settings, {})
    with pytest.raises(ConfigurationError, match="must be null for GRANDMASTER"):
        validate_v2_effective_settings(settings)


def test_validate_v2_grandmaster_accepts_defaults() -> None:
    """GRANDMASTERがrole固有の追加設定なしで成立することを確認する.

    Examples:
        >>> True
        True
    """
    #
    # GRANDMASTERにはSLAVE用同期品質設定を要求しないことを確認
    #
    file_settings: Dict[str, Any] = {
        "version": 2,
        "node_role": "GRANDMASTER",
        "interfaces": ["tsnnic0", "tsnnic1"],
    }
    settings: Dict[str, Any] = create_v2_effective_settings(file_settings, {})
    validate_v2_effective_settings(settings)


def test_validate_v2_boundary_clock_accepts_master_requirement() -> None:
    """BOUNDARY_CLOCKがrequire_master_port=trueを受理することを確認する.

    Examples:
        >>> True
        True
    """
    #
    # 下流MASTERポートを必須とするBoundary Clock構成を表現できることを確認
    #
    file_settings: Dict[str, Any] = {
        "version": 2,
        "node_role": "BOUNDARY_CLOCK",
        "interfaces": ["tsnnic0", "tsnnic1"],
        "readiness": {
            "max_master_offset_ns": 1000,
            "require_master_port": True,
        },
    }
    settings: Dict[str, Any] = create_v2_effective_settings(file_settings, {})
    validate_v2_effective_settings(settings)


def test_validate_v2_rejects_duplicate_cli_interfaces() -> None:
    """CLI統合後にも重複interfaceを拒否することを確認する.

    Examples:
        >>> True
        True
    """
    #
    # JSON Schemaを通らないCLI上書きにもYAMLと同じ重複制約を適用
    #
    file_settings: Dict[str, Any] = _create_valid_client_settings()
    cli_settings: Dict[str, Any] = {
        "interfaces": ["tsnnic0", "tsnnic0"],
    }
    settings: Dict[str, Any] = create_v2_effective_settings(
        file_settings,
        cli_settings,
    )
    with pytest.raises(ConfigurationError, match="duplicate"):
        validate_v2_effective_settings(settings)


@pytest.mark.parametrize("transport_specific", [-1, 16, True])
def test_validate_v2_transport_specific_range(
    transport_specific: object,
) -> None:
    """transport_specificの範囲外値と真偽値を拒否することを確認する.

    Args:
        transport_specific (object): 検証対象値である。

    Examples:
        >>> True
        True
    """
    #
    # YAML Schemaを経由しないCLI上書きでも4bit値の範囲を保証
    #
    file_settings: Dict[str, Any] = _create_valid_client_settings()
    cli_settings: Dict[str, Any] = {
        "pmc": {"transport_specific": transport_specific},
    }
    settings: Dict[str, Any] = create_v2_effective_settings(
        file_settings,
        cli_settings,
    )
    with pytest.raises(ConfigurationError, match="between 0 and 15"):
        validate_v2_effective_settings(settings)


@pytest.mark.parametrize("transport_specific", [0, 15])
def test_validate_v2_transport_specific_boundaries(
    transport_specific: int,
) -> None:
    """transport_specificの下限値と上限値を受理することを確認する.

    Args:
        transport_specific (int): 検証対象値である。

    Examples:
        >>> True
        True
    """
    #
    # 仕様で許可する値域の両端を受理して境界条件を確認
    #
    file_settings: Dict[str, Any] = _create_valid_client_settings()
    cli_settings: Dict[str, Any] = {
        "pmc": {"transport_specific": transport_specific},
    }
    settings: Dict[str, Any] = create_v2_effective_settings(
        file_settings,
        cli_settings,
    )
    validate_v2_effective_settings(settings)


def test_validate_v2_stable_samples_lower_boundary() -> None:
    """stable_samples=1を有効な下限値として受理することを確認する.

    Examples:
        >>> True
        True
    """
    #
    # 仕様上の最小連続観測回数を受理して境界条件を確認
    #
    file_settings: Dict[str, Any] = _create_valid_client_settings()
    file_settings["readiness"]["stable_samples"] = 1
    settings: Dict[str, Any] = create_v2_effective_settings(file_settings, {})
    validate_v2_effective_settings(settings)


def test_validate_v2_fault_episodes_lower_boundary() -> None:
    """max_fault_episodes=0を有効な下限値として受理することを確認する.

    Examples:
        >>> True
        True
    """
    #
    # FAULTY episodeを許容しない運用を表現できるよう0を受理することを確認
    #
    file_settings: Dict[str, Any] = _create_valid_client_settings()
    file_settings["readiness"]["max_fault_episodes"] = 0
    settings: Dict[str, Any] = create_v2_effective_settings(file_settings, {})
    validate_v2_effective_settings(settings)


@pytest.mark.parametrize(
    "timeout_name",
    ["link", "port_registration", "pmc", "sync", "command"],
)
def test_validate_v2_rejects_zero_timeouts(timeout_name: str) -> None:
    """各timeoutが0を拒否することを確認する.

    Args:
        timeout_name (str): 0を設定するtimeoutキー名である。

    Examples:
        >>> True
        True
    """
    #
    # 待機処理を無制御または即時失敗にしないよう全timeoutの0境界を拒否
    #
    file_settings: Dict[str, Any] = _create_valid_client_settings()
    file_settings["timeout"] = {timeout_name: 0}
    settings: Dict[str, Any] = create_v2_effective_settings(file_settings, {})
    with pytest.raises(ConfigurationError, match=f"timeout.{timeout_name}"):
        validate_v2_effective_settings(settings)


def test_create_v2_runtime_config_converts_interfaces_to_tuple() -> None:
    """v2 RuntimeConfigがinterfacesを不変のtupleとして保持することを確認する.

    Examples:
        >>> True
        True
    """
    #
    # frozenデータクラス内の監視対象集合を後続処理から変更できない形へ変換
    #
    file_settings: Dict[str, Any] = _create_valid_client_settings()
    config: RuntimeConfig = create_v2_runtime_config(file_settings, {})
    assert config.node_role is NodeRole.CLIENT
    assert config.interfaces == ("tsnnic0", "tsnnic1")
    assert config.port_registration_timeout == 30.0


def test_create_v2_runtime_config_applies_cli_interface_replacement() -> None:
    """v2 RuntimeConfig生成時にCLI指定interfacesがYAML全体を置換することを確認する.

    Examples:
        >>> True
        True
    """
    #
    # 診断実行でYAMLの一部NICだけを使用できるようCLI集合を最終値として採用
    #
    file_settings: Dict[str, Any] = _create_valid_client_settings()
    args: argparse.Namespace = parse_v2_args(
        ("--interface", "tsnnic3",)
    )
    cli_settings: Dict[str, Any] = create_v2_cli_settings(args)
    config: RuntimeConfig = create_v2_runtime_config(
        file_settings,
        cli_settings,
    )
    assert config.interfaces == ("tsnnic3",)
