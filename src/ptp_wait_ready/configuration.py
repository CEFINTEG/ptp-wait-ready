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

"""ptp-wait-ready のYAML設定ファイル読込および検証処理を提供する.

YAML設定ファイルはPyYAMLで読み込み、JSON Schema Draft 7で検証する。
スキーマ違反時にはYAMLノードが保持する位置情報を利用して、可能な限り
ファイル名、行番号、列番号および対象キーを含むエラーを生成する。

Examples:
    >>> defaults = create_v2_default_settings()
    >>> defaults["version"]
    2
"""

from __future__ import annotations

from typing import Any, Dict, Mapping, MutableMapping, Optional, Tuple

import argparse
import collections.abc
import copy
import dataclasses
import json
import pathlib
import sys

import yaml
from jsonschema import Draft7Validator
from jsonschema.exceptions import SchemaError, ValidationError

#
# パッケージ実行時と単独doctest実行時で同じモデル定義を使用
#
if __package__:
    from .model import NodeRole, RuntimeConfig
else:
    from model import NodeRole, RuntimeConfig


SCHEMA_FILE_NAME = "ptp-wait-ready.schema.json"


class ConfigurationError(RuntimeError):
    """利用者が指定した設定内容の誤りを表す例外である.

    Examples:
        >>> error = ConfigurationError("invalid configuration")
        >>> str(error)
        'invalid configuration'
    """


class SchemaResourceError(RuntimeError):
    """インストール済み設定スキーマの異常を表す例外である.

    Examples:
        >>> error = SchemaResourceError("schema not found")
        >>> str(error)
        'schema not found'
    """


@dataclasses.dataclass(frozen=True)
class SourceLocation:
    """YAML要素のソース位置を保持するデータクラスである.

    Attributes:
        line (int): 1から始まる行番号である。
        column (int): 1から始まる列番号である。

    Examples:
        >>> location = SourceLocation(3, 5)
        >>> location.line
        3
    """

    line: int
    column: int


@dataclasses.dataclass(frozen=True)
class ConfigurationDocument:
    """読込済みYAML設定と位置情報を保持するデータクラスである.

    Attributes:
        path (pathlib.Path): 読み込んだ設定ファイルである。
        data (Dict[str, Any]): YAMLから生成した設定データである。
        locations (Dict[Tuple[Any, ...], SourceLocation]): YAMLキーへのパスと
            ソース位置の対応表である。

    Examples:
        >>> document = ConfigurationDocument(
        ...     pathlib.Path("sample.yaml"),
        ...     {"version": 1},
        ...     {("version",): SourceLocation(1, 1)},
        ... )
        >>> document.data["version"]
        1
    """

    path: pathlib.Path
    data: Dict[str, Any]
    locations: Dict[Tuple[Any, ...], SourceLocation]


def get_schema_path() -> pathlib.Path:
    """インストール済みJSON Schemaのパスを取得する.

    Returns:
        pathlib.Path: ptp-wait-ready設定スキーマのパスである。

    Examples:
        >>> get_schema_path().name
        'ptp-wait-ready.schema.json'
    """
    #
    # Pythonモジュールと同じディレクトリ配下にあるスキーマを解決
    #
    return (
        pathlib.Path(__file__).resolve().parent
        / "schema"
        / SCHEMA_FILE_NAME
    )


def _deep_merge(
    base: MutableMapping[str, Any],
    overlay: Mapping[str, Any],
) -> None:
    """階層化された設定値を再帰的に上書きする.

    Args:
        base (MutableMapping[str, Any]): 上書き対象の設定である。
        overlay (Mapping[str, Any]): 上書きする設定である。

    Examples:
        >>> base = {"timeout": {"sync": 180.0, "link": 30.0}}
        >>> _deep_merge(base, {"timeout": {"sync": 60.0}})
        >>> base["timeout"]
        {'sync': 60.0, 'link': 30.0}
    """
    #
    # オーバーレイ設定をキー単位で既定値へ反映
    #
    for key, value in overlay.items():
        current_value = base.get(key)

        #
        # 双方がマッピングの場合のみ階層を維持して再帰的に統合
        #
        if isinstance(current_value, collections.abc.MutableMapping) and isinstance(value, Mapping):
            _deep_merge(current_value, value)
            continue

        #
        # スカラー値または異なる型の値をそのまま上書き
        #
        base[key] = copy.deepcopy(value)


def _record_node_locations(
    node: yaml.nodes.Node,
    path: Tuple[Any, ...],
    locations: Dict[Tuple[Any, ...], SourceLocation],
) -> None:
    """YAMLノードツリーから設定パスと位置情報を収集する.

    Args:
        node (yaml.nodes.Node): 走査対象のYAMLノードである。
        path (Tuple[Any, ...]): 現在ノードに対応する設定パスである。
        locations (Dict[Tuple[Any, ...], SourceLocation]): 位置情報の格納先である。

    Examples:
        >>> node = yaml.compose("version: 1\\n", Loader=yaml.SafeLoader)
        >>> locations = {}
        >>> _record_node_locations(node, tuple(), locations)
        >>> locations[("version",)].line
        1
    """
    #
    # マッピングノード配下のキーと値の位置情報を収集
    #
    if isinstance(node, yaml.nodes.MappingNode):
        for key_node, value_node in node.value:
            key = key_node.value
            child_path = path + (key,)
            locations[child_path] = SourceLocation(
                key_node.start_mark.line + 1,
                key_node.start_mark.column + 1,
            )
            _record_node_locations(value_node, child_path, locations)
        return

    #
    # シーケンスノード配下の要素位置を収集
    #
    if isinstance(node, yaml.nodes.SequenceNode):
        for index, value_node in enumerate(node.value):
            child_path = path + (index,)
            locations[child_path] = SourceLocation(
                value_node.start_mark.line + 1,
                value_node.start_mark.column + 1,
            )
            _record_node_locations(value_node, child_path, locations)


def _validate_boolean_literals(
    node: yaml.nodes.Node,
    path: pathlib.Path,
) -> None:
    """YAMLの真偽値表記を``true``または``false``に限定する.

    PyYAML 5系はYAML 1.1として``yes``、``no``、``on``、``off``等も
    真偽値として解釈するため、本設定仕様ではそれらを明示的に拒否する。

    Args:
        node (yaml.nodes.Node): 検証対象のYAMLノードである。
        path (pathlib.Path): 設定ファイルのパスである。

    Raises:
        ConfigurationError: ``true``または``false``以外の真偽値表記を検出した
            場合に送出する。

    Examples:
        >>> node = yaml.compose("check: true\\n", Loader=yaml.SafeLoader)
        >>> _validate_boolean_literals(node, pathlib.Path("sample.yaml"))
    """
    #
    # 真偽値ノードでは仕様上許可した小文字表記だけを受理
    #
    if isinstance(node, yaml.nodes.ScalarNode):
        if node.tag == "tag:yaml.org,2002:bool" and node.value not in {"true", "false"}:
            raise ConfigurationError(
                (
                    f"{path}:{node.start_mark.line + 1}:{node.start_mark.column + 1}: "
                    "boolean values must be written as true or false"
                )
            )
        return

    #
    # マッピングノード配下の値を再帰的に検証
    #
    if isinstance(node, yaml.nodes.MappingNode):
        for _, value_node in node.value:
            _validate_boolean_literals(value_node, path)
        return

    #
    # シーケンスノード配下の要素を再帰的に検証
    #
    if isinstance(node, yaml.nodes.SequenceNode):
        for value_node in node.value:
            _validate_boolean_literals(value_node, path)


def _format_yaml_error(path: pathlib.Path, error: yaml.YAMLError) -> str:
    """PyYAML例外を利用者向けメッセージへ変換する.

    Args:
        path (pathlib.Path): 読込対象の設定ファイルである。
        error (yaml.YAMLError): PyYAMLが送出した例外である。

    Returns:
        str: ファイル名と可能な場合は行列情報を含むメッセージである。

    Examples:
        >>> message = _format_yaml_error(
        ...     pathlib.Path("sample.yaml"), yaml.YAMLError("bad yaml")
        ... )
        >>> "sample.yaml" in message
        True
    """
    #
    # PyYAML例外が位置情報を持つ場合はファイル名と行列を付加
    #
    if mark := getattr(error, "problem_mark", None):
        detail = getattr(error, "problem", None) or str(error)
        return (
            f"{path}:{mark.line + 1}:{mark.column + 1}: "
            f"YAML syntax error: {detail}"
        )

    #
    # 位置情報を取得できない場合はファイル名と例外内容のみを付加
    #
    return f"{path}: YAML syntax error: {error}"


def load_configuration_document(path_value: str) -> ConfigurationDocument:
    """YAML設定ファイルを読み込み、位置情報付き文書として返す.

    Args:
        path_value (str): 読み込むYAML設定ファイルのパスである。

    Returns:
        ConfigurationDocument: 設定値とYAML位置情報である。

    Raises:
        ConfigurationError: ファイル不存在、読込失敗、YAML構文不正、空文書、
            または複数YAML文書を検出した場合に送出する。

    Examples:
        >>> # 実ファイルを必要とするため実行例のみを示す。
        >>> load_configuration_document("/etc/ptp-wait-ready/eth0.yaml")  # doctest: +SKIP
    """
    #
    # 設定ファイルのパスを確定
    #
    path = pathlib.Path(path_value)

    #
    # UTF-8テキストとして設定ファイルを読込
    #
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        raise ConfigurationError(
            f"Failed to read configuration file {path}: {exc}"
        ) from exc

    #
    # YAMLデータおよび位置情報用ノードツリーをそれぞれ安全に解析
    #
    try:
        documents = list(yaml.safe_load_all(text))
        nodes = list(yaml.compose_all(text, Loader=yaml.SafeLoader))
    except yaml.YAMLError as exc:
        raise ConfigurationError(
            _format_yaml_error(path, exc)
        ) from exc

    #
    # 空ファイルおよびコメントだけのファイルを拒否
    #
    if not documents or not nodes:
        raise ConfigurationError(
            f"{path}: configuration file is empty"
        )

    #
    # 1ファイル1YAML文書の制約を検証
    #
    if len(documents) != 1 or len(nodes) != 1:
        raise ConfigurationError(
            f"{path}: exactly one YAML document is required"
        )

    #
    # nullだけのYAML文書も空設定として拒否
    #
    document = documents[0]
    node = nodes[0]
    if document is None or node is None:
        raise ConfigurationError(
            f"{path}: configuration file is empty"
        )

    #
    # トップレベルをマッピングに限定
    #
    if not isinstance(document, dict):
        raise ConfigurationError(
            f"{path}: configuration root must be a mapping"
        )

    #
    # YAML設定パスとソース位置の対応表を生成
    #
    locations: Dict[Tuple[Any, ...], SourceLocation] = {}
    _record_node_locations(node, tuple(), locations)

    #
    # YAML 1.1の拡張真偽値表記を拒否
    #
    _validate_boolean_literals(node, path)

    return ConfigurationDocument(path, document, locations)


def load_configuration_schema() -> Dict[str, Any]:
    """インストール済みJSON Schema Draft 7を読み込む.

    Returns:
        Dict[str, Any]: JSON Schemaのデータである。

    Raises:
        SchemaResourceError: スキーマを読み込めない場合、JSONとして不正な場合、
            またはDraft 7スキーマ自体が不正な場合に送出する。

    Examples:
        >>> schema = load_configuration_schema()
        >>> schema["$schema"]
        'http://json-schema.org/draft-07/schema#'
    """
    #
    # Pythonモジュール配下のスキーマファイルを解決
    #
    schema_path = get_schema_path()

    #
    # JSONスキーマファイルを読込
    #
    try:
        with schema_path.open("r", encoding="utf-8") as stream:
            schema = json.load(stream)
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise SchemaResourceError(
            f"Failed to load configuration schema {schema_path}: {exc}"
        ) from exc

    #
    # Draft 7スキーマ自体の妥当性を検証
    #
    try:
        Draft7Validator.check_schema(schema)
    except SchemaError as exc:
        raise SchemaResourceError(
            f"Invalid configuration schema {schema_path}: {exc.message}"
        ) from exc

    return schema


def _validation_error_path(error: ValidationError) -> Tuple[Any, ...]:
    """JSON Schema検証エラーに対応する設定パスを取得する.

    additionalProperties違反では未知キー自身までパスを拡張する。

    Args:
        error (ValidationError): jsonschemaの検証エラーである。

    Returns:
        Tuple[Any, ...]: YAML位置情報の検索に使用する設定パスである。

    Examples:
        >>> validator = Draft7Validator({"type": "integer"})
        >>> error = next(validator.iter_errors("x"))
        >>> _validation_error_path(error)
        ()
    """
    #
    # 通常の検証エラーはjsonschemaが保持する絶対パスを使用
    #
    path = tuple(error.absolute_path)

    #
    # 未知キー違反では親オブジェクトから未知キーを特定してパスを補完
    #
    if (
        error.validator == "additionalProperties"
        and isinstance(error.instance, dict)
        and isinstance(error.schema, dict)
    ):
        known_properties = set(error.schema.get("properties", {}))
        unknown_properties = sorted(
            key for key in error.instance
            if key not in known_properties
        )
        if len(unknown_properties) == 1:
            return path + (unknown_properties[0],)

    return path


def _find_nearest_location(
    path: Tuple[Any, ...],
    locations: Mapping[Tuple[Any, ...], SourceLocation],
) -> Optional[SourceLocation]:
    """設定パスに対応する最も近いYAML位置情報を取得する.

    Args:
        path (Tuple[Any, ...]): JSON Schema検証エラーの設定パスである。
        locations (Mapping[Tuple[Any, ...], SourceLocation]): 位置情報表である。

    Returns:
        Optional[SourceLocation]: 対応位置である。取得できない場合はNoneである。

    Examples:
        >>> locations = {("a",): SourceLocation(2, 1)}
        >>> _find_nearest_location(("a", "b"), locations).line
        2
    """
    #
    # 完全一致から親方向へ順番に位置情報を検索
    #
    candidate = path
    while candidate:
        if location := locations.get(candidate):
            return location
        candidate = candidate[:-1]

    return None


def _format_configuration_path(path: Tuple[Any, ...]) -> str:
    """設定パスを利用者向けのドット区切り文字列へ変換する.

    Args:
        path (Tuple[Any, ...]): 設定キーまたは配列インデックスの並びである。

    Returns:
        str: ドット区切りの設定パスである。ルートの場合は``<root>``である。

    Examples:
        >>> _format_configuration_path(("readiness", "stable_samples"))
        'readiness.stable_samples'
    """
    #
    # ルート要素は明示的な名称で表現
    #
    if not path:
        return "<root>"

    #
    # 各パス要素を文字列化してドット区切りで結合
    #
    return ".".join(str(part) for part in path)


def _format_schema_validation_error(
    document: ConfigurationDocument,
    error: ValidationError,
) -> str:
    """JSON Schema検証エラーをYAML位置情報付きメッセージへ変換する.

    Args:
        document (ConfigurationDocument): 検証対象のYAML文書である。
        error (ValidationError): jsonschemaの検証エラーである。

    Returns:
        str: ファイル名、行列、設定パスおよびエラー内容を含む文字列である。

    Examples:
        >>> document = ConfigurationDocument(
        ...     pathlib.Path("sample.yaml"), {"version": "one"},
        ...     {("version",): SourceLocation(1, 1)},
        ... )
        >>> validator = Draft7Validator({"properties": {"version": {"type": "integer"}}})
        >>> error = next(validator.iter_errors(document.data))
        >>> "sample.yaml:1:1" in _format_schema_validation_error(document, error)
        True
    """
    #
    # jsonschemaのエラーパスからYAML上の対象位置を特定
    #
    error_path = _validation_error_path(error)
    location = _find_nearest_location(error_path, document.locations)
    path_text = _format_configuration_path(error_path)

    #
    # 行列情報がある場合はファイル名とともに付加
    #
    if location is not None:
        prefix = f"{document.path}:{location.line}:{location.column}"
    else:
        prefix = str(document.path)

    return f"{prefix}: {path_text}: {error.message}"


def validate_configuration_document(
    document: ConfigurationDocument,
    schema: Mapping[str, Any],
) -> None:
    """YAML設定文書をJSON Schema Draft 7で検証する.

    Args:
        document (ConfigurationDocument): 検証対象のYAML設定文書である。
        schema (Mapping[str, Any]): Draft 7設定スキーマである。

    Raises:
        ConfigurationError: 1件以上のスキーマ違反を検出した場合に送出する。

    Examples:
        >>> document = ConfigurationDocument(
        ...     pathlib.Path("sample.yaml"), {"version": 1},
        ...     {("version",): SourceLocation(1, 1)},
        ... )
        >>> validate_configuration_document(
        ...     document,
        ...     {"type": "object", "required": ["version"]},
        ... )
    """
    #
    # Draft 7スキーマ検証エラーをすべて収集
    #
    validator = Draft7Validator(schema)
    errors = list(validator.iter_errors(document.data))
    if not errors:
        return

    #
    # YAML上の位置順でエラーを並べ替える
    #
    def error_sort_key(error: ValidationError) -> Tuple[int, int, str]:
        """JSON SchemaエラーをYAML位置順に並べるキーを生成する.

        Args:
            error (ValidationError): 並べ替え対象の検証エラーである。

        Returns:
            Tuple[int, int, str]: 行番号、列番号、設定パスである。

        Examples:
            >>> validator = Draft7Validator({"type": "integer"})
            >>> error = next(validator.iter_errors("x"))
            >>> len(error_sort_key(error))
            3
        """
        #
        # 検証エラーに対応するYAML位置を取得
        #
        error_path = _validation_error_path(error)
        location = _find_nearest_location(error_path, document.locations)

        #
        # 位置情報がないエラーは末尾へ配置
        #
        if location is None:
            return (sys.maxsize, sys.maxsize, _format_configuration_path(error_path))

        return (
            location.line,
            location.column,
            _format_configuration_path(error_path),
        )

    #
    # 位置順に整列した検証エラーを利用者向け文字列へ変換
    #
    sorted_errors = sorted(errors, key=error_sort_key)
    messages = [
        _format_schema_validation_error(document, error)
        for error in sorted_errors
    ]

    raise ConfigurationError(
        "Configuration validation failed:\n" + "\n".join(messages)
    )


def load_and_validate_configuration(path_value: str) -> Dict[str, Any]:
    """YAML設定ファイルを読み込み、Draft 7スキーマ検証後の値を返す.

    Args:
        path_value (str): YAML設定ファイルのパスである。

    Returns:
        Dict[str, Any]: 検証済みのYAML設定データである。

    Raises:
        ConfigurationError: 設定ファイルまたは設定内容が不正な場合に送出する。
        SchemaResourceError: インストール済みスキーマに異常がある場合に送出する。

    Examples:
        >>> load_and_validate_configuration("sample.yaml")  # doctest: +SKIP
    """
    #
    # YAML設定文書およびインストール済みスキーマを読込
    #
    document = load_configuration_document(path_value)
    schema = load_configuration_schema()

    #
    # YAML設定文書をDraft 7スキーマで検証
    #
    validate_configuration_document(document, schema)

    return copy.deepcopy(document.data)



#
# ノード単位readiness設定形式v2の設定生成処理
#


def create_v2_default_settings() -> Dict[str, Any]:
    """ノード単位readiness設定形式v2の組み込み既定値を生成する.

    ``node_role`` と ``interfaces`` はノード構成そのものを表すため,
    組み込み既定値を持たせない。``version`` はCLI単独実行でも内部設定形式を
    識別できるように設定する。

    Returns:
        Dict[str, Any]: 設定形式v2と同じ階層構造を持つ既定値である。

    Examples:
        >>> settings = create_v2_default_settings()
        >>> settings["version"]
        2
        >>> "node_role" in settings
        False
    """
    #
    # ノード構成を暗黙決定せずに共通設定だけを既定値として提供するための設定
    #
    settings: Dict[str, Any] = {
        "version": 2,
        "ptp4l": {
            "service": "ptp4l.service",
        },
        "pmc": {
            "command": "pmc",
            "socket": None,
            "transport_specific": 1,
        },
        "readiness": {
            "stable_samples": 3,
            "max_fault_episodes": 3,
            "max_master_offset_ns": None,
            "require_master_port": False,
        },
        "timeout": {
            "link": 30.0,
            "port_registration": 30.0,
            "pmc": 30.0,
            "sync": 180.0,
            "command": 5.0,
        },
        "poll_interval": 1.0,
        "hardware_timestamp": {
            "check": True,
        },
    }
    return settings


def create_v2_argument_parser() -> argparse.ArgumentParser:
    """ノード単位readiness設定形式v2用のCLI解析器を生成する.

    YAML設定とCLI明示指定値を同じ優先順位規則で統合できるよう,
    ノード単位readiness用の解析器を提供する。

    Returns:
        argparse.ArgumentParser: 設定形式v2用のCLI解析器である。

    Examples:
        >>> parser = create_v2_argument_parser()
        >>> args = parser.parse_args(["--node-role", "CLIENT", "--interface", "eth0"])
        >>> args.node_role
        'CLIENT'
    """
    #
    # YAML設定値とCLI明示指定値を区別できるよう既定値をNamespaceへ設定しない解析器
    #
    parser: argparse.ArgumentParser = argparse.ArgumentParser(
        description="Prepare node-level linuxptp readiness configuration.",
    )

    #
    # ノード構成は暗黙決定せず, CLIで指定された場合だけYAMLを置換するための引数
    #
    parser.add_argument(
        "--config",
        help="YAML configuration file",
    )
    parser.add_argument(
        "--node-role",
        choices=("GRANDMASTER", "CLIENT", "BOUNDARY_CLOCK"),
        default=argparse.SUPPRESS,
        help="Expected node PTP role",
    )
    parser.add_argument(
        "--interface",
        dest="interfaces",
        action="append",
        default=argparse.SUPPRESS,
        help="Network interface included in node readiness evaluation",
    )

    #
    # ptp4lとpmcの設定をYAMLと同じ優先順位で上書きできるようにするための引数
    #
    parser.add_argument(
        "--ptp4l-service",
        default=argparse.SUPPRESS,
        help=(
            "systemd service checked with systemctl is-active. "
            "Use an empty string to disable this check."
        ),
    )
    parser.add_argument(
        "--pmc",
        default=argparse.SUPPRESS,
        help="pmc executable",
    )
    parser.add_argument(
        "--pmc-socket",
        default=argparse.SUPPRESS,
        help="Unix domain socket passed to pmc with -s",
    )
    parser.add_argument(
        "--transport-specific",
        type=int,
        default=argparse.SUPPRESS,
        help="pmc transportSpecific value supplied with -t (0-15)",
    )

    #
    # 待機時間は実行環境に依存するためCLIから個別に上書きできるようにするための引数
    #
    parser.add_argument(
        "--link-timeout",
        type=float,
        default=argparse.SUPPRESS,
    )
    parser.add_argument(
        "--port-registration-timeout",
        type=float,
        default=argparse.SUPPRESS,
    )
    parser.add_argument(
        "--pmc-timeout",
        type=float,
        default=argparse.SUPPRESS,
    )
    parser.add_argument(
        "--sync-timeout",
        type=float,
        default=argparse.SUPPRESS,
    )
    parser.add_argument(
        "--command-timeout",
        type=float,
        default=argparse.SUPPRESS,
    )
    parser.add_argument(
        "--poll-interval",
        type=float,
        default=argparse.SUPPRESS,
    )

    #
    # node role判定条件を実行環境に応じて調整できるようにするための引数
    #
    parser.add_argument(
        "--max-fault-episodes",
        type=int,
        default=argparse.SUPPRESS,
    )
    parser.add_argument(
        "--stable-samples",
        type=int,
        default=argparse.SUPPRESS,
    )
    parser.add_argument(
        "--max-master-offset-ns",
        type=int,
        default=argparse.SUPPRESS,
    )
    parser.add_argument(
        "--require-master-port",
        action="store_true",
        default=argparse.SUPPRESS,
        help="Require at least one MASTER port for BOUNDARY_CLOCK",
    )

    #
    # hardware timestamping確認を診断目的で省略できる従来の操作性を維持するための引数
    #
    parser.add_argument(
        "--skip-hw-timestamp-check",
        action="store_true",
        default=argparse.SUPPRESS,
        help="Skip ethtool/PHC hardware timestamping checks",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable debug logging",
    )

    return parser


def parse_v2_args(
    argv: Optional[collections.abc.Sequence[str]] = None,
) -> argparse.Namespace:
    """ノード単位readiness設定形式v2用のCLI引数を解析する.

    Args:
        argv (Optional[collections.abc.Sequence[str]]): 解析対象のCLI引数である。
            Noneの場合は ``sys.argv`` を使用する。

    Returns:
        argparse.Namespace: 解析済みCLI引数である。

    Raises:
        SystemExit: CLI引数の構文または型が不正な場合にargparseから送出される。

    Examples:
        >>> args = parse_v2_args([
        ...     "--node-role", "CLIENT",
        ...     "--interface", "eth0",
        ...     "--interface", "eth1",
        ... ])
        >>> args.interfaces
        ['eth0', 'eth1']
    """
    #
    # CLIとYAMLの統合規則を単一の解析器へ集約するためv2解析器を生成
    #
    parser: argparse.ArgumentParser = create_v2_argument_parser()
    args: argparse.Namespace = parser.parse_args(argv)
    return args


def create_v2_cli_settings(args: argparse.Namespace) -> Dict[str, Any]:
    """CLIで明示されたv2設定値をYAMLと同じ階層構造へ変換する.

    ``--interface`` が1回以上指定された場合は, YAMLの ``interfaces`` 全体を
    CLI指定値で置換する。

    Args:
        args (argparse.Namespace): ``parse_v2_args()`` の解析結果である。

    Returns:
        Dict[str, Any]: YAML設定へ上書きするCLI設定値である。

    Examples:
        >>> args = parse_v2_args([
        ...     "--node-role", "CLIENT",
        ...     "--interface", "eth0",
        ...     "--interface", "eth1",
        ... ])
        >>> settings = create_v2_cli_settings(args)
        >>> settings["interfaces"]
        ['eth0', 'eth1']
    """
    #
    # 指定されていないCLI値でYAMLを上書きしないための空設定
    #
    settings: Dict[str, Any] = {}

    #
    # ノード構成はCLI指定時にYAMLの同一項目を全体置換するための変換
    #
    if hasattr(args, "node_role"):
        settings["node_role"] = args.node_role
    if hasattr(args, "interfaces"):
        settings["interfaces"] = list(args.interfaces)
    if hasattr(args, "poll_interval"):
        settings["poll_interval"] = args.poll_interval

    #
    # ptp4l設定は空文字列を明示的な確認省略としてnullへ変換するための処理
    #
    if hasattr(args, "ptp4l_service"):
        ptp4l_service: str = args.ptp4l_service
        settings["ptp4l"] = {
            "service": ptp4l_service if ptp4l_service else None,
        }

    #
    # pmc設定は未指定の同一階層キーを保持したまま上書きするための部分設定
    #
    pmc_settings: Dict[str, Any] = {}
    if hasattr(args, "pmc"):
        pmc_settings["command"] = args.pmc
    if hasattr(args, "pmc_socket"):
        pmc_settings["socket"] = args.pmc_socket
    if hasattr(args, "transport_specific"):
        pmc_settings["transport_specific"] = args.transport_specific
    if pmc_settings:
        settings["pmc"] = pmc_settings

    #
    # readiness設定はrole判定に必要な値だけをCLI指定時に上書きするための部分設定
    #
    readiness_settings: Dict[str, Any] = {}
    if hasattr(args, "stable_samples"):
        readiness_settings["stable_samples"] = args.stable_samples
    if hasattr(args, "max_fault_episodes"):
        readiness_settings["max_fault_episodes"] = args.max_fault_episodes
    if hasattr(args, "max_master_offset_ns"):
        readiness_settings["max_master_offset_ns"] = args.max_master_offset_ns
    if hasattr(args, "require_master_port"):
        readiness_settings["require_master_port"] = args.require_master_port
    if readiness_settings:
        settings["readiness"] = readiness_settings

    #
    # timeout設定は指定された値だけを同一階層へ集約して既定値の消失を防ぐための変換
    #
    timeout_settings: Dict[str, Any] = {}
    timeout_arguments: Tuple[Tuple[str, str], ...] = (
        ("link", "link_timeout"),
        ("port_registration", "port_registration_timeout"),
        ("pmc", "pmc_timeout"),
        ("sync", "sync_timeout"),
        ("command", "command_timeout"),
    )
    timeout_name: str
    argument_name: str
    for timeout_name, argument_name in timeout_arguments:
        if hasattr(args, argument_name):
            timeout_settings[timeout_name] = getattr(args, argument_name)
    if timeout_settings:
        settings["timeout"] = timeout_settings

    #
    # CLIの否定形オプションをYAMLの正方向設定へ変換して意味を一致させるための処理
    #
    if hasattr(args, "skip_hw_timestamp_check"):
        skip_hw_timestamp_check: bool = args.skip_hw_timestamp_check
        settings["hardware_timestamp"] = {
            "check": not skip_hw_timestamp_check,
        }

    return settings


def create_v2_effective_settings(
    file_settings: Optional[Mapping[str, Any]],
    cli_settings: Mapping[str, Any],
) -> Dict[str, Any]:
    """v2組み込み既定値, YAML設定値, CLI指定値を優先順位に従って統合する.

    Args:
        file_settings (Optional[Mapping[str, Any]]): スキーマ検証済みYAML設定値である。
        cli_settings (Mapping[str, Any]): CLIから明示指定された設定値である。

    Returns:
        Dict[str, Any]: 最終的に採用するv2設定値である。

    Examples:
        >>> settings = create_v2_effective_settings(
        ...     {
        ...         "version": 2,
        ...         "node_role": "CLIENT",
        ...         "interfaces": ["eth0"],
        ...         "readiness": {"max_master_offset_ns": 1000},
        ...         "timeout": {"sync": 60.0},
        ...     },
        ...     {"timeout": {"sync": 30.0}},
        ... )
        >>> settings["timeout"]["sync"]
        30.0
    """
    #
    # v1既定値と混在させずにv2だけの設定階層を生成するための初期化
    #
    effective_settings: Dict[str, Any] = create_v2_default_settings()

    #
    # YAMLよりCLIを優先しつつ, 未指定の同一階層値を保持するための階層統合
    #
    if file_settings is not None:
        _deep_merge(effective_settings, file_settings)
    _deep_merge(effective_settings, cli_settings)

    return effective_settings


def _validate_v2_interfaces(settings: Mapping[str, Any]) -> Tuple[str, ...]:
    """v2設定の監視対象インターフェース集合を検証する.

    Args:
        settings (Mapping[str, Any]): CLI統合後のv2設定値である。

    Returns:
        Tuple[str, ...]: 重複がなく1本以上の監視対象インターフェースである。

    Raises:
        ConfigurationError: インターフェース指定がない, 型が不正, 空文字列を含む,
            または重複を含む場合に送出する。

    Examples:
        >>> _validate_v2_interfaces({"interfaces": ["eth0", "eth1"]})
        ('eth0', 'eth1')
    """
    #
    # ノード構成を暗黙決定しないため監視対象の明示指定を必須として検証
    #
    raw_interfaces: Any = settings.get("interfaces")
    if not isinstance(raw_interfaces, (list, tuple)) or not raw_interfaces:
        raise ConfigurationError(
            "interfaces must contain at least one interface"
        )

    raw_interface_values: Tuple[Any, ...] = tuple(raw_interfaces)
    interface_names: list[str] = []
    raw_interface_name: Any
    for raw_interface_name in raw_interface_values:
        if not isinstance(raw_interface_name, str) or not raw_interface_name:
            raise ConfigurationError(
                "interfaces must contain only non-empty strings"
            )
        interface_names.append(raw_interface_name)

    interfaces: Tuple[str, ...] = tuple(interface_names)

    #
    # 同一NICを複数回評価してrole別本数を誤計数しないため重複を拒否
    #
    if len(set(interfaces)) != len(interfaces):
        raise ConfigurationError(
            "interfaces must not contain duplicate entries"
        )

    return interfaces


def _validate_v2_positive_number(name: str, value: Any) -> float:
    """v2設定の正の数値を検証する.

    Args:
        name (str): エラーメッセージに使用する設定キー名である。
        value (Any): 検証対象値である。

    Returns:
        float: 検証済みの正の数値である。

    Raises:
        ConfigurationError: 真偽値, 数値以外, または0以下の場合に送出する。

    Examples:
        >>> _validate_v2_positive_number("timeout.link", 1)
        1.0
    """
    #
    # boolを整数として受理すると設定誤りを見逃すため数値判定より先に除外
    #
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ConfigurationError(f"{name} must be greater than 0")
    if value <= 0:
        raise ConfigurationError(f"{name} must be greater than 0")

    validated_value: float = float(value)
    return validated_value


def _validate_v2_non_negative_integer(name: str, value: Any) -> int:
    """v2設定の0以上の整数を検証する.

    Args:
        name (str): エラーメッセージに使用する設定キー名である。
        value (Any): 検証対象値である。

    Returns:
        int: 検証済みの0以上の整数である。

    Raises:
        ConfigurationError: 真偽値, 整数以外, または負数の場合に送出する。

    Examples:
        >>> _validate_v2_non_negative_integer("readiness.max_fault_episodes", 0)
        0
    """
    #
    # boolを整数として受理しないことでYAMLとCLIの型制約を一致させるための検証
    #
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ConfigurationError(
            f"{name} must be a non-negative integer"
        )

    validated_value: int = value
    return validated_value


def _validate_v2_positive_integer(name: str, value: Any) -> int:
    """v2設定の1以上の整数を検証する.

    Args:
        name (str): エラーメッセージに使用する設定キー名である。
        value (Any): 検証対象値である。

    Returns:
        int: 検証済みの1以上の整数である。

    Raises:
        ConfigurationError: 真偽値, 整数以外, または1未満の場合に送出する。

    Examples:
        >>> _validate_v2_positive_integer("readiness.stable_samples", 1)
        1
    """
    #
    # 連続成立回数を0回にするとreadiness確認を省略してしまうため1以上を要求
    #
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ConfigurationError(
            f"{name} must be an integer greater than or equal to 1"
        )

    validated_value: int = value
    return validated_value


def _validate_v2_optional_non_negative_integer(
    name: str,
    value: Any,
) -> Optional[int]:
    """v2設定のnullまたは0以上の整数を検証する.

    Args:
        name (str): エラーメッセージに使用する設定キー名である。
        value (Any): 検証対象値である。

    Returns:
        Optional[int]: nullまたは検証済みの0以上の整数である。

    Raises:
        ConfigurationError: nullでも0以上の整数でもない場合に送出する。

    Examples:
        >>> _validate_v2_optional_non_negative_integer("offset", None) is None
        True
    """
    #
    # roleによって未使用となるoffset値をnullで表現できるようにするための分岐
    #
    if value is None:
        return None

    validated_value: int = _validate_v2_non_negative_integer(name, value)
    return validated_value


def _is_valid_v2_transport_specific(value: Any) -> bool:
    """transportSpecific値がv2仕様の値域に含まれることを判定する.

    Args:
        value (Any): 検証対象値である。

    Returns:
        bool: 真偽値ではない整数で0から15の場合はTrue, それ以外はFalseである。

    Examples:
        >>> _is_valid_v2_transport_specific(15)
        True
        >>> _is_valid_v2_transport_specific(True)
        False
    """
    # transportSpecificは真偽値ではない整数で, 4bit値の0から15までを許可する。
    valid_transport_specific: bool = (
        not isinstance(value, bool)
        and isinstance(value, int)
        and 0 <= value <= 15
    )
    return valid_transport_specific


def _validate_v2_common_settings(settings: Mapping[str, Any]) -> None:
    """node roleに依存しないv2設定制約を検証する.

    Args:
        settings (Mapping[str, Any]): CLI統合後のv2設定値である。

    Raises:
        ConfigurationError: 共通設定の型または値域が不正な場合に送出する。

    Examples:
        >>> settings = create_v2_effective_settings(
        ...     {"version": 2, "node_role": "GRANDMASTER", "interfaces": ["eth0"]},
        ...     {},
        ... )
        >>> _validate_v2_common_settings(settings)
    """
    #
    # 設定形式の混在を早期検出してv1/v2の意味を取り違えないための検証
    #
    version: Any = settings.get("version")
    if isinstance(version, bool) or version != 2:
        raise ConfigurationError("version must be 2")

    _validate_v2_interfaces(settings)

    #
    # transportSpecificはPTPメッセージ上の4bit値であるため0から15だけを許容
    #
    pmc_settings: Any = settings.get("pmc")
    if not isinstance(pmc_settings, Mapping):
        raise ConfigurationError("pmc must be a mapping")
    transport_specific: Any = pmc_settings.get("transport_specific")
    if not _is_valid_v2_transport_specific(transport_specific):
        raise ConfigurationError(
            "pmc.transport_specific must be an integer between 0 and 15"
        )

    #
    # 外部コマンドの指定誤りをreadiness待機開始前に検出するための文字列検証
    #
    pmc_command: Any = pmc_settings.get("command")
    if not isinstance(pmc_command, str) or not pmc_command:
        raise ConfigurationError("pmc.command must be a non-empty string")
    pmc_socket: Any = pmc_settings.get("socket")
    if pmc_socket is not None:
        if not isinstance(pmc_socket, str) or not pmc_socket:
            raise ConfigurationError(
                "pmc.socket must be a non-empty string or null"
            )

    ptp4l_settings: Any = settings.get("ptp4l")
    if not isinstance(ptp4l_settings, Mapping):
        raise ConfigurationError("ptp4l must be a mapping")
    ptp4l_service: Any = ptp4l_settings.get("service")
    if ptp4l_service is not None:
        if not isinstance(ptp4l_service, str) or not ptp4l_service:
            raise ConfigurationError(
                "ptp4l.service must be a non-empty string or null"
            )

    #
    # 待機処理が停止しないようすべての時間指定を正数として保証するための検証
    #
    timeout_settings: Any = settings.get("timeout")
    if not isinstance(timeout_settings, Mapping):
        raise ConfigurationError("timeout must be a mapping")
    timeout_names: Tuple[str, ...] = (
        "link",
        "port_registration",
        "pmc",
        "sync",
        "command",
    )
    timeout_name: str
    for timeout_name in timeout_names:
        _validate_v2_positive_number(
            f"timeout.{timeout_name}",
            timeout_settings.get(timeout_name),
        )
    _validate_v2_positive_number(
        "poll_interval",
        settings.get("poll_interval"),
    )

    readiness_settings: Any = settings.get("readiness")
    if not isinstance(readiness_settings, Mapping):
        raise ConfigurationError("readiness must be a mapping")
    _validate_v2_positive_integer(
        "readiness.stable_samples",
        readiness_settings.get("stable_samples"),
    )
    _validate_v2_non_negative_integer(
        "readiness.max_fault_episodes",
        readiness_settings.get("max_fault_episodes"),
    )
    _validate_v2_optional_non_negative_integer(
        "readiness.max_master_offset_ns",
        readiness_settings.get("max_master_offset_ns"),
    )

    require_master_port: Any = readiness_settings.get("require_master_port")
    if not isinstance(require_master_port, bool):
        raise ConfigurationError(
            "readiness.require_master_port must be a boolean"
        )

    hardware_timestamp: Any = settings.get("hardware_timestamp")
    if not isinstance(hardware_timestamp, Mapping):
        raise ConfigurationError("hardware_timestamp must be a mapping")
    hardware_timestamp_check: Any = hardware_timestamp.get("check")
    if not isinstance(hardware_timestamp_check, bool):
        raise ConfigurationError("hardware_timestamp.check must be a boolean")


def _validate_v2_grandmaster_settings(settings: Mapping[str, Any]) -> None:
    """GRANDMASTER固有のv2設定制約を検証する.

    Args:
        settings (Mapping[str, Any]): CLI統合後のv2設定値である。

    Raises:
        ConfigurationError: GRANDMASTERで使用しない同期条件が有効な場合に送出する。

    Examples:
        >>> settings = create_v2_effective_settings(
        ...     {"version": 2, "node_role": "GRANDMASTER", "interfaces": ["eth0"]},
        ...     {},
        ... )
        >>> _validate_v2_grandmaster_settings(settings)
    """
    #
    # GRANDMASTERは上流masterへ同期しないためSLAVE用offset条件を受理しない検証
    #
    readiness_settings: Mapping[str, Any] = settings["readiness"]
    max_master_offset_ns: Any = readiness_settings["max_master_offset_ns"]
    if max_master_offset_ns is not None:
        raise ConfigurationError(
            "readiness.max_master_offset_ns must be null for GRANDMASTER"
        )

    #
    # MASTERポート要求はBOUNDARY_CLOCKだけの意味を持つため誤設定を早期検出
    #
    require_master_port: bool = readiness_settings["require_master_port"]
    if require_master_port:
        raise ConfigurationError(
            "readiness.require_master_port is only valid for BOUNDARY_CLOCK"
        )


def _validate_v2_client_settings(settings: Mapping[str, Any]) -> None:
    """CLIENT固有のv2設定制約を検証する.

    Args:
        settings (Mapping[str, Any]): CLI統合後のv2設定値である。

    Raises:
        ConfigurationError: CLIENTに必要な同期品質条件がない場合, または
            BOUNDARY_CLOCK専用条件が有効な場合に送出する。

    Examples:
        >>> settings = create_v2_effective_settings(
        ...     {
        ...         "version": 2,
        ...         "node_role": "CLIENT",
        ...         "interfaces": ["eth0"],
        ...         "readiness": {"max_master_offset_ns": 1000},
        ...     },
        ...     {},
        ... )
        >>> _validate_v2_client_settings(settings)
    """
    #
    # CLIENTのreadinessには選択されたmasterとの同期品質確認が必要なためoffsetを必須化
    #
    readiness_settings: Mapping[str, Any] = settings["readiness"]
    max_master_offset_ns: Any = readiness_settings["max_master_offset_ns"]
    if max_master_offset_ns is None:
        raise ConfigurationError(
            "readiness.max_master_offset_ns is required for CLIENT"
        )

    #
    # CLIENTではMASTERポートを許容しないためBOUNDARY_CLOCK専用設定を拒否
    #
    require_master_port: bool = readiness_settings["require_master_port"]
    if require_master_port:
        raise ConfigurationError(
            "readiness.require_master_port is only valid for BOUNDARY_CLOCK"
        )


def _validate_v2_boundary_clock_settings(settings: Mapping[str, Any]) -> None:
    """BOUNDARY_CLOCK固有のv2設定制約を検証する.

    Args:
        settings (Mapping[str, Any]): CLI統合後のv2設定値である。

    Raises:
        ConfigurationError: BOUNDARY_CLOCKに必要な同期品質条件がない場合に送出する。

    Examples:
        >>> settings = create_v2_effective_settings(
        ...     {
        ...         "version": 2,
        ...         "node_role": "BOUNDARY_CLOCK",
        ...         "interfaces": ["eth0", "eth1"],
        ...         "readiness": {"max_master_offset_ns": 1000},
        ...     },
        ...     {},
        ... )
        >>> _validate_v2_boundary_clock_settings(settings)
    """
    #
    # BOUNDARY_CLOCKも上流masterへ同期するためoffset条件を必須化する検証
    #
    readiness_settings: Mapping[str, Any] = settings["readiness"]
    max_master_offset_ns: Any = readiness_settings["max_master_offset_ns"]
    if max_master_offset_ns is None:
        raise ConfigurationError(
            "readiness.max_master_offset_ns is required for BOUNDARY_CLOCK"
        )


def validate_v2_effective_settings(settings: Mapping[str, Any]) -> None:
    """CLI統合後のノード単位readiness設定形式v2を意味検証する.

    Args:
        settings (Mapping[str, Any]): CLI統合後のv2設定値である。

    Raises:
        ConfigurationError: 共通制約またはnode role固有制約に違反する場合に送出する。

    Examples:
        >>> settings = create_v2_effective_settings(
        ...     {
        ...         "version": 2,
        ...         "node_role": "CLIENT",
        ...         "interfaces": ["eth0"],
        ...         "readiness": {"max_master_offset_ns": 1000},
        ...     },
        ...     {},
        ... )
        >>> validate_v2_effective_settings(settings)
    """
    #
    # role固有条件より先に共通設定を検証して利用者へ根本原因を先に報告するための順序
    #
    _validate_v2_common_settings(settings)

    raw_node_role: Any = settings.get("node_role")
    try:
        node_role: NodeRole = NodeRole(raw_node_role)
    except (TypeError, ValueError) as exc:
        raise ConfigurationError(
            "node_role must be GRANDMASTER, CLIENT, or BOUNDARY_CLOCK"
        ) from exc

    #
    # 各roleの意味を独立関数へ分離して条件追加時の複雑化を防ぐための分岐
    #
    if node_role is NodeRole.GRANDMASTER:
        _validate_v2_grandmaster_settings(settings)
    elif node_role is NodeRole.CLIENT:
        _validate_v2_client_settings(settings)
    else:
        _validate_v2_boundary_clock_settings(settings)


def create_v2_runtime_config(
    file_settings: Optional[Mapping[str, Any]],
    cli_settings: Mapping[str, Any],
) -> RuntimeConfig:
    """YAMLとCLIからノード単位readiness用RuntimeConfigを生成する.

    Args:
        file_settings (Optional[Mapping[str, Any]]): スキーマ検証済みYAML設定値である。
        cli_settings (Mapping[str, Any]): CLIから明示指定されたv2設定値である。

    Returns:
        RuntimeConfig: 意味検証済みのノード単位readiness実行設定である。

    Raises:
        ConfigurationError: CLI統合後の設定値がv2の意味制約に違反する場合に送出する。

    Examples:
        >>> config = create_v2_runtime_config(
        ...     {
        ...         "version": 2,
        ...         "node_role": "CLIENT",
        ...         "interfaces": ["eth0", "eth1"],
        ...         "readiness": {"max_master_offset_ns": 1000},
        ...     },
        ...     {},
        ... )
        >>> config.node_role is NodeRole.CLIENT
        True
    """
    #
    # CLI > YAML > 組み込み既定値の優先順位を確定してから意味検証するための統合
    #
    settings: Dict[str, Any] = create_v2_effective_settings(
        file_settings,
        cli_settings,
    )
    validate_v2_effective_settings(settings)

    #
    # 検証済み値だけを不変RuntimeConfigへ変換して後続処理で再解釈させないための生成
    #
    interfaces: Tuple[str, ...] = _validate_v2_interfaces(settings)
    node_role: NodeRole = NodeRole(settings["node_role"])
    ptp4l_settings: Mapping[str, Any] = settings["ptp4l"]
    pmc_settings: Mapping[str, Any] = settings["pmc"]
    timeout_settings: Mapping[str, Any] = settings["timeout"]
    readiness_settings: Mapping[str, Any] = settings["readiness"]
    hardware_timestamp: Mapping[str, Any] = settings["hardware_timestamp"]

    runtime_config: RuntimeConfig = RuntimeConfig(
        node_role=node_role,
        interfaces=interfaces,
        ptp4l_service=ptp4l_settings["service"],
        pmc=pmc_settings["command"],
        pmc_socket=pmc_settings["socket"],
        transport_specific=pmc_settings["transport_specific"],
        link_timeout=float(timeout_settings["link"]),
        port_registration_timeout=float(
            timeout_settings["port_registration"]
        ),
        pmc_timeout=float(timeout_settings["pmc"]),
        sync_timeout=float(timeout_settings["sync"]),
        command_timeout=float(timeout_settings["command"]),
        poll_interval=float(settings["poll_interval"]),
        max_fault_episodes=readiness_settings["max_fault_episodes"],
        stable_samples=readiness_settings["stable_samples"],
        max_master_offset_ns=readiness_settings["max_master_offset_ns"],
        require_master_port=readiness_settings["require_master_port"],
        skip_hw_timestamp_check=not hardware_timestamp["check"],
    )
    return runtime_config
