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

"""ethtool および pmc 応答パーサの単体テストを提供するモジュールである。"""

import pytest

from ptp_wait_ready.ptp_wait_ready import (
    ExitCode,
    PmcResponseError,
    PtpWaitError,
    find_missing_timestamp_capabilities,
    parse_phc_index,
    parse_time_status,
)


def test_find_missing_timestamp_capabilities_all_present() -> None:
    """必須 capability が揃う場合に不足なしとなることを確認する。

    Examples:
        >>> True
        True
    """
    #
    # 必須 capability を含む ethtool 出力の作成
    #
    output = """
hardware-transmit
hardware-receive
hardware-raw-clock
"""

    #
    # 不足 capability がないことを確認
    #
    assert find_missing_timestamp_capabilities(output) == ()


def test_find_missing_timestamp_capabilities_reports_missing() -> None:
    """不足 capability が定義順で返ることを確認する。

    Examples:
        >>> True
        True
    """
    #
    # hardware-receive のみを含む出力を検査
    #
    assert find_missing_timestamp_capabilities("hardware-receive") == (
        "hardware-transmit",
        "hardware-raw-clock",
    )


@pytest.mark.parametrize("value", ("none", "-1"))
def test_parse_phc_index_rejects_missing_phc(value: str) -> None:
    """PHC 非対応値を PHC_NOT_FOUND として扱うことを確認する。

    Args:
        value (str): PTP Hardware Clock 行へ設定する値である。

    Examples:
        >>> True
        True
    """
    #
    # PHC 非対応値に対する終了コード確認
    #
    with pytest.raises(PtpWaitError) as exc_info:
        parse_phc_index(f"PTP Hardware Clock: {value}", "tsnnic0")

    assert exc_info.value.exit_code == ExitCode.PHC_NOT_FOUND


def test_parse_phc_index_returns_index() -> None:
    """有効な PHC インデックスを取得できることを確認する。

    Examples:
        >>> True
        True
    """
    #
    # 実機形式の PHC 行を解析
    #
    assert parse_phc_index("PTP Hardware Clock: 1", "tsnnic0") == 1


def test_parse_time_status_accepts_optional_gm_fields() -> None:
    """GM 情報がなくても master_offset を解析できることを確認する。

    Examples:
        >>> True
        True
    """
    #
    # master_offset のみを含む TIME_STATUS_NP 応答を解析
    #
    status = parse_time_status(
        "RESPONSE MANAGEMENT TIME_STATUS_NP\n    master_offset -25\n"
    )

    assert status.master_offset_ns == -25
    assert status.gm_present is None
    assert status.gm_identity is None


def test_parse_time_status_parses_master_diagnostic_fields() -> None:
    """MASTER 側で観測した GM 診断情報を解析できることを確認する。

    Examples:
        >>> True
        True
    """
    #
    # master_offset と GM 診断情報を含む応答を解析
    #
    status = parse_time_status(
        """
RESPONSE MANAGEMENT TIME_STATUS_NP
    master_offset 0
    gmPresent false
    gmIdentity 245ebe.fffe.920af2
"""
    )

    assert status.master_offset_ns == 0
    assert status.gm_present is False
    assert status.gm_identity == "245ebe.fffe.920af2"


def test_parse_time_status_requires_master_offset() -> None:
    """master_offset 欠落時に PmcResponseError となることを確認する。

    Examples:
        >>> True
        True
    """
    #
    # readiness 必須情報を欠く応答に対する例外確認
    #
    with pytest.raises(PmcResponseError, match="master_offset"):
        parse_time_status(
            "RESPONSE MANAGEMENT TIME_STATUS_NP\n    gmPresent true\n"
        )
