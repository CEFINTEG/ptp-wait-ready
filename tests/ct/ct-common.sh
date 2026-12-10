#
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

set -euo pipefail


#
# 各試験が同じ出力形式と判定方法を利用できるよう, 合否判定処理を共通化する。
#
CT_FAILURE_COUNT=0

ct_begin() {
    local test_id="$1"
    local description="$2"
    printf '[TEST] %s %s\n' "${test_id}" "${description}"
}

ct_info() {
    local message="$1"
    printf '[INFO] %s\n' "${message}"
}

ct_pass() {
    local message="$1"
    printf '[PASS] %s\n' "${message}"
}

ct_fail() {
    local message="$1"
    CT_FAILURE_COUNT=$((CT_FAILURE_COUNT + 1))
    printf '[FAIL] %s\n' "${message}" >&2
}

ct_fatal() {
    local test_id="$1"
    local message="$2"
    printf '[FAIL] %s\n' "${message}" >&2
    printf '[RESULT] %s FAIL\n' "${test_id}" >&2
    exit 1
}

ct_finish() {
    local test_id="$1"

    if (( CT_FAILURE_COUNT == 0 )); then
        printf '[RESULT] %s PASS\n' "${test_id}"
        return 0
    fi

    printf '[RESULT] %s FAIL\n' "${test_id}" >&2
    return 1
}

ct_require_root() {
    local test_id="$1"

    if (( EUID == 0 )); then
        return 0
    fi

    ct_fatal "${test_id}" "This test must be run as root"
}

ct_require_command() {
    local test_id="$1"
    local command_name="$2"

    if command -v "${command_name}" >/dev/null 2>&1; then
        return 0
    fi

    ct_fatal "${test_id}" "Required command is not available: ${command_name}"
}

ct_require_file() {
    local test_id="$1"
    local path="$2"

    if [[ -f "${path}" ]]; then
        ct_pass "Required file exists: ${path}"
        return 0
    fi

    ct_fatal "${test_id}" "Required file does not exist: ${path}"
}

ct_require_directory() {
    local test_id="$1"
    local path="$2"

    if [[ -d "${path}" ]]; then
        ct_pass "Required directory exists: ${path}"
        return 0
    fi

    ct_fatal "${test_id}" "Required directory does not exist: ${path}"
}

ct_assert_file_absent() {
    local path="$1"

    if [[ ! -e "${path}" ]]; then
        ct_pass "Path does not exist: ${path}"
        return 0
    fi

    ct_fail "Path still exists: ${path}"
    return 0
}

ct_assert_file_exists() {
    local path="$1"

    if [[ -f "${path}" ]]; then
        ct_pass "File exists: ${path}"
        return 0
    fi

    ct_fail "File does not exist: ${path}"
    return 0
}

ct_assert_directory_exists() {
    local path="$1"

    if [[ -d "${path}" ]]; then
        ct_pass "Directory exists: ${path}"
        return 0
    fi

    ct_fail "Directory does not exist: ${path}"
    return 0
}

ct_assert_text_equals() {
    local actual="$1"
    local expected="$2"
    local description="$3"

    if [[ "${actual}" == "${expected}" ]]; then
        ct_pass "${description}: ${actual}"
        return 0
    fi

    ct_fail "${description}: expected '${expected}', got '${actual}'"
    return 0
}

ct_assert_text_contains() {
    local actual="$1"
    local expected="$2"
    local description="$3"

    if [[ "${actual}" == *"${expected}"* ]]; then
        ct_pass "${description}: ${expected}"
        return 0
    fi

    ct_fail "${description}: missing '${expected}'"
    return 0
}

ct_assert_command_succeeds() {
    local description="$1"
    shift

    if "$@"; then
        ct_pass "${description}"
        return 0
    fi

    ct_fail "${description}"
    return 0
}

ct_assert_systemd_property_contains() {
    local test_id="$1"
    local unit_name="$2"
    local property_name="$3"
    local expected_unit="$4"
    local property_value=""

    #
    # systemdが解決した依存関係を取得し, 表示順ではなく依存先unitの
    # 存在そのものを確認するため, 属性値だけを取得する。
    #
    if property_value="$(
        systemctl show \
            --property="${property_name}" \
            --value \
            "${unit_name}"
    )"; then
        ct_info \
            "systemd property: ${unit_name} ${property_name}=${property_value}"
    else
        ct_fatal \
            "${test_id}" \
            "Failed to query systemd property: ${unit_name} ${property_name}"
    fi

    #
    # systemdの属性値をunit名ごとに分割し, 部分一致による誤判定を
    # 防止するため完全一致で期待するunit名を確認する。
    #
    if printf '%s\n' "${property_value}" |
        tr ' ' '\n' |
        grep -Fxq -- "${expected_unit}"; then
        ct_pass \
            "${unit_name} ${property_name} contains ${expected_unit}"
        return 0
    fi

    ct_fail \
        "${unit_name} ${property_name} does not contain ${expected_unit}"
    return 0
}

ct_run_or_fatal() {
    local test_id="$1"
    local description="$2"
    shift 2

    ct_info "${description}"
    if "$@"; then
        ct_pass "${description}"
        return 0
    fi

    ct_fatal "${test_id}" "${description} failed"
}

ct_reset_failed_unit_if_needed() {
    local test_id="$1"
    local unit_name="$2"
    local active_state=""

    #
    # failed状態以外のunitへreset-failedを実行すると未ロード時に失敗するため,
    # systemdが報告する現在状態を確認してからfailed状態だけを解除する。
    #
    if active_state="$(systemctl show --property=ActiveState --value "${unit_name}")"; then
        ct_info "Current systemd unit state: ${unit_name}=${active_state}"
    else
        ct_fatal "${test_id}" "Failed to query systemd unit state: ${unit_name}"
    fi

    if [[ "${active_state}" == "failed" ]]; then
        ct_run_or_fatal "${test_id}" "Resetting failed state for ${unit_name}" \
            systemctl reset-failed "${unit_name}"
    else
        ct_info "Resetting failed state is not required for ${unit_name}"
    fi
}

ct_assert_service_disabled_inactive() {
    local unit_name="$1"
    local enabled_state=""
    local active_state=""
    local enabled_status=0
    local active_status=0

    if enabled_state="$(systemctl is-enabled "${unit_name}" 2>/dev/null)"; then
        :
    else
        enabled_status=$?
        ct_info "systemctl is-enabled exited with status ${enabled_status}"
    fi
    if active_state="$(systemctl is-active "${unit_name}" 2>/dev/null)"; then
        :
    else
        active_status=$?
        ct_info "systemctl is-active exited with status ${active_status}"
    fi
    ct_assert_text_equals "${enabled_state}" "disabled" "Service is not enabled"
    ct_assert_text_equals "${active_state}" "inactive" "Service is not active"
}

ct_install_rpm_package() {
    local test_id="$1"
    ct_run_or_fatal "${test_id}" "Installing RPM package ${CT_RPM_PACKAGE_PATH}" \
        dnf install -y "${CT_RPM_PACKAGE_PATH}"
}

ct_install_deb_package() {
    local test_id="$1"
    ct_run_or_fatal "${test_id}" "Installing DEB package ${CT_DEB_PACKAGE_PATH}" \
        apt install -y "${CT_DEB_PACKAGE_PATH}"
}

ct_get_port_state() {
    local output="$1"
    local interface_name="$2"
    awk -v target="${interface_name}" \
        '$1 == "portState" { state = $2 } $1 == "interface" && $2 == target { print state; exit }' \
        <<<"${output}"
}

ct_check_timestamping_interface() {
    local interface_name="$1"
    local link_output=""
    local timestamp_output=""

    link_output="$(ip link show dev "${interface_name}")"
    timestamp_output="$(ethtool -T "${interface_name}")"
    ct_assert_text_contains "${link_output}" "LOWER_UP" "${interface_name} link is up"
    ct_assert_text_contains "${timestamp_output}" "hardware-transmit" \
        "${interface_name} supports hardware transmit timestamping"
    ct_assert_text_contains "${timestamp_output}" "hardware-receive" \
        "${interface_name} supports hardware receive timestamping"
    ct_assert_text_contains "${timestamp_output}" "hardware-raw-clock" \
        "${interface_name} supports a hardware raw clock"

    # "PTP Hardware Clock:" の後に0以上の整数が続く行を確認する。
    # 例: "PTP Hardware Clock: 1" に一致する。
    if grep -Eq '^PTP Hardware Clock: [0-9]+$' <<<"${timestamp_output}"; then
        ct_pass "${interface_name} has a PTP Hardware Clock"
    else
        ct_fail "${interface_name} does not report a PTP Hardware Clock"
    fi
}
