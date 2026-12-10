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
# ct-func-client-01.sh
#
# [コマンドライン書式]
# ct-func-client-01.sh
#
# [位置引数の説明]
# なし。
#
# [オプション引数の説明]
# なし。
#
# [説明]
# CLIENT実機のPTPポート状態と同期品質を確認し, 配布設定でreadinessが成立することを確認する。
#
# [実行例]
# sudo tests/ct/ct-func-client-01.sh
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

TEST_ID="CT-FUNC-CLIENT-01"
ct_begin "${TEST_ID}" "CLIENT readiness"
ct_require_root "${TEST_ID}"
for command_name in pmc ptp-wait-ready awk ip ethtool grep; do
    ct_require_command "${TEST_ID}" "${command_name}"
done
ct_require_file "${TEST_ID}" "${CT_EXAMPLES_DIR}/client.yaml"

port_output="$(pmc -u -b 0 -t 1 'GET PORT_PROPERTIES_NP')"
primary_state="$(ct_get_port_state "${port_output}" "${CT_INTERFACE_PRIMARY}")"
secondary_state="$(ct_get_port_state "${port_output}" "${CT_INTERFACE_SECONDARY}")"
ct_assert_text_equals "${primary_state}" "PASSIVE" "${CT_INTERFACE_PRIMARY} PTP port state"
ct_assert_text_equals "${secondary_state}" "SLAVE" "${CT_INTERFACE_SECONDARY} PTP port state"
ct_check_timestamping_interface "${CT_INTERFACE_PRIMARY}"
ct_check_timestamping_interface "${CT_INTERFACE_SECONDARY}"

time_output="$(pmc -u -b 0 -t 1 'GET TIME_STATUS_NP')"
master_offset="$(awk '$1 == "master_offset" { print $2; exit }' <<<"${time_output}")"
# 先頭に任意のマイナス符号があり, その後に1文字以上の数字が続く整数を確認する。
# 例: "-25" または "10" に一致する。
if [[ "${master_offset}" =~ ^-?[0-9]+$ ]]; then
    absolute_offset="${master_offset}"
    if (( absolute_offset < 0 )); then
        absolute_offset=$((-absolute_offset))
    fi
    if (( absolute_offset <= CT_MASTER_OFFSET_LIMIT_NS )); then
        ct_pass "master_offset is within ${CT_MASTER_OFFSET_LIMIT_NS} ns: ${master_offset} ns"
    else
        ct_fail "master_offset exceeds ${CT_MASTER_OFFSET_LIMIT_NS} ns: ${master_offset} ns"
    fi
else
    ct_fail "TIME_STATUS_NP does not contain a valid master_offset"
fi

ct_assert_command_succeeds "ptp-wait-ready accepts CLIENT readiness" \
    ptp-wait-ready --config "${CT_EXAMPLES_DIR}/client.yaml"
ct_finish "${TEST_ID}"
