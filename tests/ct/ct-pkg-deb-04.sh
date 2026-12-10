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
# ct-pkg-deb-04.sh
#
# [コマンドライン書式]
# ct-pkg-deb-04.sh
#
# [位置引数の説明]
# なし。
#
# [オプション引数の説明]
# なし。
#
# [説明]
# 利用者設定ファイルを作成してDEBパッケージを削除し, 利用者設定だけが保持されることを確認する。
#
# [実行例]
# sudo tests/ct/ct-pkg-deb-04.sh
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

TEST_ID="CT-PKG-DEB-04"
CREATED_CONFIG=0

cleanup() {
    local exit_status="$?"

    trap - EXIT
    if (( CREATED_CONFIG == 1 )); then
        if ! rm -f "${CT_CONFIG_FILE}"; then
            printf '[FAIL] Failed to remove test configuration: %s\n' \
                "${CT_CONFIG_FILE}" >&2
            exit_status=1
        fi
        if [[ -d "${CT_CONFIG_DIR}" ]] && ! rmdir "${CT_CONFIG_DIR}"; then
            printf '[FAIL] Failed to remove test configuration directory: %s\n' \
                "${CT_CONFIG_DIR}" >&2
            exit_status=1
        fi
    fi
    exit "${exit_status}"
}

trap cleanup EXIT
trap 'exit 129' HUP
trap 'exit 130' INT
trap 'exit 143' TERM

ct_begin "${TEST_ID}" "DEB package removal preserves user configuration"
ct_require_root "${TEST_ID}"
for command_name in apt dpkg-query; do
    ct_require_command "${TEST_ID}" "${command_name}"
done
for command_name in cat rm rmdir; do
    ct_require_command "${TEST_ID}" "${command_name}"
done
ct_require_file "${TEST_ID}" "${CT_DEB_PACKAGE_PATH}"

if dpkg-query -W "${CT_PACKAGE_NAME}" >/dev/null 2>&1; then
    ct_fatal "${TEST_ID}" "Package must be absent before this test: ${CT_PACKAGE_NAME}"
fi
ct_install_deb_package "${TEST_ID}"
if [[ -e "${CT_CONFIG_FILE}" ]]; then
    ct_fatal "${TEST_ID}" "User configuration already exists: ${CT_CONFIG_FILE}"
fi

cat >"${CT_CONFIG_FILE}" <<'EOF'
# user managed configuration
version: 2
EOF
CREATED_CONFIG=1
ct_assert_file_exists "${CT_CONFIG_FILE}"
ct_run_or_fatal "${TEST_ID}" "Removing DEB package ${CT_PACKAGE_NAME}" \
    apt remove -y "${CT_PACKAGE_NAME}"
ct_assert_directory_exists "${CT_CONFIG_DIR}"
ct_assert_file_exists "${CT_CONFIG_FILE}"
ct_assert_file_absent "${CT_DOC_DIR}"
ct_finish "${TEST_ID}"
