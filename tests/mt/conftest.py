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

"""pytestの共通fixtureを定義するモジュールである."""

import pytest

from ptp_wait_ready.model import NodeRole, RuntimeConfig


@pytest.fixture
def client_config() -> RuntimeConfig:
    """CLIENT node readiness試験用設定を生成する.

    Returns:
        RuntimeConfig: CLIENT試験用のノード単位設定である。

    Examples:
        >>> True
        True
    """
    #
    # pmcと同期品質を使用するCLIENT用の共通設定を提供する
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
        pmc_timeout=2.0,
        sync_timeout=10.0,
        command_timeout=1.0,
        poll_interval=0.01,
        max_fault_episodes=2,
        stable_samples=2,
        max_master_offset_ns=1000,
        require_master_port=False,
        skip_hw_timestamp_check=False,
    )
    return config
