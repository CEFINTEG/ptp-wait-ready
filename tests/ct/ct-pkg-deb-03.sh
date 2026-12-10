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
# ct-pkg-deb-03.sh
#
# [コマンドライン書式]
# ct-pkg-deb-03.sh
#
# [位置引数の説明]
# なし。
#
# [オプション引数の説明]
# なし。
#
# [説明]
# DEBパッケージを削除し, パッケージ管理対象のファイルと空ディレクトリが残存しないことを確認する。
#
# [実行例]
# sudo tests/ct/ct-pkg-deb-03.sh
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

TEST_ID="CT-PKG-DEB-03"
ct_begin "${TEST_ID}" "DEB package removal with empty directories"
ct_require_root "${TEST_ID}"
ct_require_command "${TEST_ID}" apt
ct_require_command "${TEST_ID}" dpkg-query

if ! dpkg-query -W "${CT_PACKAGE_NAME}" >/dev/null 2>&1; then
    ct_fatal "${TEST_ID}" "Package is not installed: ${CT_PACKAGE_NAME}"
fi
ct_require_directory "${TEST_ID}" "${CT_CONFIG_DIR}"
ct_require_directory "${TEST_ID}" "${CT_DOC_DIR}"

ct_run_or_fatal "${TEST_ID}" "Removing DEB package ${CT_PACKAGE_NAME}" \
    apt remove -y "${CT_PACKAGE_NAME}"
ct_assert_file_absent "${CT_CONFIG_DIR}"
ct_assert_file_absent "${CT_DOC_DIR}"
ct_assert_file_absent "/usr/bin/ptp-wait-ready"
ct_assert_file_absent "/usr/lib/systemd/system/${CT_SYSTEMD_UNIT}"
ct_finish "${TEST_ID}"
