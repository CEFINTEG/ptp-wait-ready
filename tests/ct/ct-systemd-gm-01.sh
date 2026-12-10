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
# ct-systemd-gm-01.sh
#
# [コマンドライン書式]
# ct-systemd-gm-01.sh
#
# [位置引数の説明]
# なし。
#
# [オプション引数の説明]
# なし。
#
# [説明]
# GRANDMASTER実機へ配布設定を配置し, ptp-wait-ready.serviceがoneshot正常終了後にactive (exited)となることを確認する。
#
# [実行例]
# sudo tests/ct/ct-systemd-gm-01.sh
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

TEST_ID="CT-SYSTEMD-GM-01"
CREATED_CONFIG=0

cleanup() {
    local exit_status="$?"

    trap - EXIT
    if systemctl is-active "${CT_SYSTEMD_UNIT}" >/dev/null 2>&1; then
        if ! systemctl stop "${CT_SYSTEMD_UNIT}" >/dev/null 2>&1; then
            printf '[FAIL] Failed to stop systemd unit during cleanup: %s\n' \
                "${CT_SYSTEMD_UNIT}" >&2
            exit_status=1
        fi
    fi
    if (( CREATED_CONFIG == 1 )); then
        if ! rm -f "${CT_CONFIG_FILE}"; then
            printf '[FAIL] Failed to remove test configuration during cleanup: %s\n' \
                "${CT_CONFIG_FILE}" >&2
            exit_status=1
        fi
    fi
    exit "${exit_status}"
}

trap cleanup EXIT
trap 'exit 129' HUP
trap 'exit 130' INT
trap 'exit 143' TERM

ct_begin "${TEST_ID}" "GRANDMASTER systemd integration"
ct_require_root "${TEST_ID}"
for command_name in systemctl journalctl install grep rm; do
    ct_require_command "${TEST_ID}" "${command_name}"
done
ct_require_file "${TEST_ID}" "${CT_EXAMPLES_DIR}/grandmaster.yaml"
if [[ -e "${CT_CONFIG_FILE}" ]]; then
    ct_fatal "${TEST_ID}" "Configuration already exists: ${CT_CONFIG_FILE}"
fi

install -m 0644 "${CT_EXAMPLES_DIR}/grandmaster.yaml" "${CT_CONFIG_FILE}"
CREATED_CONFIG=1
ct_reset_failed_unit_if_needed "${TEST_ID}" "${CT_SYSTEMD_UNIT}"
ct_run_or_fatal "${TEST_ID}" "Starting systemd unit ${CT_SYSTEMD_UNIT}" \
    systemctl start "${CT_SYSTEMD_UNIT}"
active_state=""
active_status=0
if active_state="$(systemctl is-active "${CT_SYSTEMD_UNIT}" 2>/dev/null)"; then
    :
else
    active_status=$?
    ct_info "systemctl is-active exited with status ${active_status}"
fi
sub_state="$(systemctl show --property=SubState --value "${CT_SYSTEMD_UNIT}")"
ct_assert_text_equals "${active_state}" "active" "systemd unit active state"
ct_assert_text_equals "${sub_state}" "exited" "systemd unit sub state"
journal_output="$(journalctl -u "${CT_SYSTEMD_UNIT}" -b --no-pager)"
ct_assert_text_contains "${journal_output}" "PTP ready:" "journal contains readiness completion message"
ct_finish "${TEST_ID}"
