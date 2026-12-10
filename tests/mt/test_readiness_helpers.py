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

"""readiness判定用純粋関数の単体テストを提供するモジュールである."""

from typing import Optional

import pytest

from ptp_wait_ready.model import PortState
from ptp_wait_ready.ptp_wait_ready import (
    TimeStatus,
    entered_faulty_state,
    is_master_offset_acceptable,
)


def test_is_master_offset_acceptable_includes_boundary() -> None:
    """master_offsetの絶対値が閾値と等しい場合に成立することを確認する.

    Examples:
        >>> True
        True
    """
    #
    # 正負双方の境界値をreadiness成立として確認する
    #
    assert is_master_offset_acceptable(TimeStatus(1000, None, None), 1000)
    assert is_master_offset_acceptable(TimeStatus(-1000, None, None), 1000)


def test_is_master_offset_acceptable_rejects_excess() -> None:
    """master_offsetの絶対値が閾値を超える場合に不成立となることを確認する.

    Examples:
        >>> True
        True
    """
    #
    # 閾値を1ns超過した値をreadiness不成立として確認する
    #
    assert not is_master_offset_acceptable(TimeStatus(-1001, None, None), 1000)


@pytest.mark.parametrize(
    ("current_state", "previous_state", "expected"),
    (
        (PortState.FAULTY, PortState.LISTENING, True),
        (PortState.FAULTY, PortState.FAULTY, False),
        (PortState.SLAVE, PortState.FAULTY, False),
        (PortState.FAULTY, None, True),
    ),
)
def test_entered_faulty_state(
    current_state: PortState,
    previous_state: Optional[PortState],
    expected: bool,
) -> None:
    """FAULTY episodeの開始判定が期待どおりであることを確認する.

    Args:
        current_state (PortState): 現在状態である。
        previous_state (Optional[PortState]): 直前状態である。
        expected (bool): 期待する判定結果である。

    Examples:
        >>> True
        True
    """
    #
    # FAULTYへの新規遷移だけをepisode開始として数えることを確認する
    #
    assert entered_faulty_state(current_state, previous_state) is expected
