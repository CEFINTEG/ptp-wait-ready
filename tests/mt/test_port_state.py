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

"""PTP ポート状態変換処理の単体テストを提供するモジュールである。"""

import pytest

from ptp_wait_ready.ptp_wait_ready import PmcResponseError, PortState, parse_port_state


def test_parse_port_state_accepts_known_state() -> None:
    """既知の portState を PortState へ変換できることを確認する。

    Examples:
        >>> True
        True
    """
    #
    # 小文字の既知状態を変換
    #
    assert parse_port_state("slave") is PortState.SLAVE


def test_parse_port_state_rejects_unknown_state() -> None:
    """未知の portState で PmcResponseError となることを確認する。

    Examples:
        >>> True
        True
    """
    #
    # 未知状態に対する例外確認
    #
    with pytest.raises(PmcResponseError, match="Unknown PTP portState"):
        parse_port_state("UNKNOWN")
