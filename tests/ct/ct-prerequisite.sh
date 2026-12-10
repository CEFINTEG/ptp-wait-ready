#!/usr/bin/env bash
# -*- coding:utf-8-unix mode:bash -*-
# SPDX-License-Identifier: BSD-2-Clause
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
#
# [名前]
# ct-prerequisite.sh
#
# [コマンドライン書式]
# ct-prerequisite.sh
#
# [位置引数の説明]
# なし。
#
# [オプション引数の説明]
# なし。
#
# [説明]
# 機能試験に必要なlinuxptp版数, 必須コマンド, ptp4l serviceの稼働状態および
# systemd unit間の依存関係と起動順序を確認する。
#
# [実行例]
# sudo tests/ct/ct-prerequisite.sh
#
set -euo pipefail

SCRIPT_PATH="${BASH_SOURCE[0]}"
if [[ "${SCRIPT_PATH}" == */* ]]; then
    SCRIPT_DIR="${SCRIPT_PATH%/*}"
else
    SCRIPT_DIR="."
fi
SCRIPT_DIR="$(cd -- "${SCRIPT_DIR}" && pwd)"

#
# 試験対象固有値と共通判定処理を同じ定義から利用するため, 共通ファイルを読み込む。
#
# shellcheck source=tests/ct/ct-config.sh
source "${SCRIPT_DIR}/ct-config.sh"
# shellcheck source=tests/ct/ct-common.sh
source "${SCRIPT_DIR}/ct-common.sh"

TEST_ID="CT-PREREQUISITE"
ct_begin "${TEST_ID}" "Functional test prerequisites"
ct_require_root "${TEST_ID}"
for command_name in ptp4l pmc systemctl ip ethtool ptp-wait-ready awk grep tr; do
    ct_require_command "${TEST_ID}" "${command_name}"
done

ptp4l_version="$(ptp4l -v)"
pmc_version="$(pmc -v)"
ct_assert_text_equals "${ptp4l_version}" "4.4" "ptp4l version"
ct_assert_text_equals "${pmc_version}" "4.4" "pmc version"

service_state=""
service_status=0
if service_state="$(systemctl is-active "${CT_PTP4L_UNIT}" 2>/dev/null)"; then
    :
else
    service_status=$?
    ct_info "systemctl is-active exited with status ${service_status}"
fi
ct_assert_text_equals "${service_state}" "active" "ptp4l service state"

#
# ptp-wait-readyの起動に必要な依存関係と起動順序がsystemdへ
# 意図した内容で登録されていることを確認する。
#
ct_assert_systemd_property_contains \
    "${TEST_ID}" \
    "${CT_SYSTEMD_UNIT}" \
    "Requires" \
    "network-online.target"
ct_assert_systemd_property_contains \
    "${TEST_ID}" \
    "${CT_SYSTEMD_UNIT}" \
    "Requires" \
    "${CT_PTP4L_UNIT}"
ct_assert_systemd_property_contains \
    "${TEST_ID}" \
    "${CT_SYSTEMD_UNIT}" \
    "After" \
    "network-online.target"
ct_assert_systemd_property_contains \
    "${TEST_ID}" \
    "${CT_SYSTEMD_UNIT}" \
    "After" \
    "${CT_PTP4L_UNIT}"

#
# ptp4lがネットワーク初期化完了後に起動するordering edgeを持つことを
# 確認し, 全体の起動順序が成立する前提を検証する。
#
ct_assert_systemd_property_contains \
    "${TEST_ID}" \
    "${CT_PTP4L_UNIT}" \
    "After" \
    "network-online.target"

ct_finish "${TEST_ID}"
