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

"""YAML設定ファイルおよびJSON Schema検証処理の単体テストを提供する。"""

from pathlib import Path

import pytest

from ptp_wait_ready.configuration import (
    ConfigurationError,
    load_and_validate_configuration,
    load_configuration_document,
)
from ptp_wait_ready.model import NodeRole
from ptp_wait_ready.ptp_wait_ready import (
    create_node_runtime_config,
    parse_node_args,
)


def _write_yaml(tmp_path: Path, contents: str) -> Path:
    """テスト用YAML設定ファイルを作成する.

    Args:
        tmp_path (Path): pytestが提供する一時ディレクトリである。
        contents (str): YAMLファイル内容である。

    Returns:
        Path: 作成した設定ファイルである。

    Examples:
        >>> True
        True
    """
    #
    # テスト用YAML設定ファイルをUTF-8で作成
    #
    path = tmp_path / "test.yaml"
    path.write_text(contents, encoding="utf-8")
    return path


def test_load_valid_client_configuration(tmp_path: Path) -> None:
    """正常なCLIENT設定をスキーマ検証できることを確認する.

    Args:
        tmp_path (Path): pytestの一時ディレクトリである。

    Examples:
        >>> True
        True
    """
    #
    # 最小CLIENT設定を作成して読込
    #
    path = _write_yaml(
        tmp_path,
        "version: 2\n"
        "node_role: CLIENT\n"
        "interfaces:\n"
        "  - eth0\n"
        "readiness:\n"
        "  max_master_offset_ns: 1000\n",
    )
    settings = load_and_validate_configuration(str(path))

    assert settings["version"] == 2
    assert settings["node_role"] == "CLIENT"
    assert settings["readiness"]["max_master_offset_ns"] == 1000


def test_schema_error_contains_yaml_location(tmp_path: Path) -> None:
    """型不正時にYAMLの行番号と設定キーを報告することを確認する.

    Args:
        tmp_path (Path): pytestの一時ディレクトリである。

    Examples:
        >>> True
        True
    """
    #
    # stable_samplesの型を意図的に不正化
    #
    path = _write_yaml(
        tmp_path,
        "version: 2\nnode_role: CLIENT\ninterfaces: [eth0]\n"
        "readiness:\n  max_master_offset_ns: 1000\n  stable_samples: many\n",
    )

    with pytest.raises(ConfigurationError) as exc_info:
        load_and_validate_configuration(str(path))

    message = str(exc_info.value)
    assert f"{path}:6:3" in message
    assert "readiness.stable_samples" in message


def test_unknown_key_contains_yaml_location(tmp_path: Path) -> None:
    """未知キーを行番号付きで拒否することを確認する.

    Args:
        tmp_path (Path): pytestの一時ディレクトリである。

    Examples:
        >>> True
        True
    """
    #
    # typoを含む未知キーを作成
    #
    path = _write_yaml(
        tmp_path,
        "version: 2\nnode_role: CLIENT\ninterfaces: [eth0]\n"
        "readiness:\n  max_master_offset_ns: 1000\n  stable_sampels: 3\n",
    )

    with pytest.raises(ConfigurationError) as exc_info:
        load_and_validate_configuration(str(path))

    message = str(exc_info.value)
    assert f"{path}:6:3" in message
    assert "readiness.stable_sampels" in message


def test_empty_configuration_is_rejected(tmp_path: Path) -> None:
    """コメントだけの空設定ファイルを拒否することを確認する.

    Args:
        tmp_path (Path): pytestの一時ディレクトリである。

    Examples:
        >>> True
        True
    """
    #
    # コメントだけの設定ファイルを作成
    #
    path = _write_yaml(tmp_path, "# comment only\n")

    with pytest.raises(ConfigurationError, match="configuration file is empty"):
        load_configuration_document(str(path))


def test_multiple_yaml_documents_are_rejected(tmp_path: Path) -> None:
    """複数YAML文書を含む設定ファイルを拒否することを確認する.

    Args:
        tmp_path (Path): pytestの一時ディレクトリである。

    Examples:
        >>> True
        True
    """
    #
    # 2文書を含むYAMLファイルを作成
    #
    path = _write_yaml(tmp_path, "version: 2\n---\nversion: 2\n")

    with pytest.raises(ConfigurationError, match="exactly one YAML document"):
        load_configuration_document(str(path))


def test_node_cli_overrides_yaml_configuration(tmp_path: Path) -> None:
    """ノード単位CLI指定値がYAML設定値より優先されることを確認する.

    Args:
        tmp_path (Path): pytestの一時ディレクトリである。

    Examples:
        >>> True
        True
    """
    #
    # GRANDMASTER設定をYAMLへ記載
    #
    path = _write_yaml(
        tmp_path,
        "version: 2\n"
        "node_role: GRANDMASTER\n"
        "interfaces:\n"
        "  - eth9\n"
        "timeout:\n"
        "  sync: 60.0\n",
    )

    #
    # CLIでCLIENT, 監視対象NIC, 同期品質閾値およびtimeoutを上書き
    #
    args = parse_node_args(
        (
            "--interface", "eth0",
            "--config", str(path),
            "--node-role", "CLIENT",
            "--max-master-offset-ns", "1000",
            "--sync-timeout", "30",
        )
    )
    config = create_node_runtime_config(args)

    assert config.node_role is NodeRole.CLIENT
    assert config.interfaces == ("eth0",)
    assert config.max_master_offset_ns == 1000
    assert config.sync_timeout == 30.0


def test_missing_configuration_file_is_rejected(tmp_path: Path) -> None:
    """明示指定した設定ファイルが存在しない場合にエラーとすることを確認する.

    Args:
        tmp_path (Path): pytestの一時ディレクトリである。

    Examples:
        >>> True
        True
    """
    #
    # 存在しない設定ファイルを指定
    #
    missing_path = tmp_path / "missing.yaml"

    with pytest.raises(ConfigurationError, match="Failed to read configuration file"):
        load_and_validate_configuration(str(missing_path))


def test_yaml_syntax_error_contains_location(tmp_path: Path) -> None:
    """YAML構文不正時にファイル位置を報告することを確認する.

    Args:
        tmp_path (Path): pytestの一時ディレクトリである。

    Examples:
        >>> True
        True
    """
    #
    # 閉じていないシーケンスでYAML構文エラーを生成
    #
    path = _write_yaml(tmp_path, "version: 2\nreadiness: [1, 2\n")

    with pytest.raises(ConfigurationError) as exc_info:
        load_and_validate_configuration(str(path))

    message = str(exc_info.value)
    assert str(path) in message
    assert "YAML syntax error" in message


def test_unsupported_version_is_rejected(tmp_path: Path) -> None:
    """未対応設定形式versionをスキーマで拒否することを確認する.

    Args:
        tmp_path (Path): pytestの一時ディレクトリである。

    Examples:
        >>> True
        True
    """
    #
    # 未対応versionを指定
    #
    path = _write_yaml(tmp_path, "version: 3\n")

    with pytest.raises(ConfigurationError) as exc_info:
        load_and_validate_configuration(str(path))

    assert "version" in str(exc_info.value)


def test_yaml_boolean_alias_is_rejected(tmp_path: Path) -> None:
    """YAML 1.1のyes表記を真偽値として許可しないことを確認する.

    Args:
        tmp_path (Path): pytestの一時ディレクトリである。

    Examples:
        >>> True
        True
    """
    #
    # PyYAMLが真偽値として扱うyes表記を設定
    #
    path = _write_yaml(
        tmp_path,
        "version: 2\n"
        "node_role: GRANDMASTER\n"
        "interfaces: [eth0]\n"
        "hardware_timestamp:\n  check: yes\n",
    )

    with pytest.raises(ConfigurationError, match="true or false"):
        load_and_validate_configuration(str(path))
