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
# ct-pkg-deb-02.sh
#
# [コマンドライン書式]
# ct-pkg-deb-02.sh
#
# [位置引数の説明]
# なし。
#
# [オプション引数の説明]
# なし。
#
# [説明]
# DEBパッケージを新規導入し, 導入直後に対象systemd service unitが自動有効化または自動起動されないことを確認する。
#
# [実行例]
# sudo tests/ct/ct-pkg-deb-02.sh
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

TEST_ID="CT-PKG-DEB-02"
ct_begin "${TEST_ID}" "DEB package installation and service state"
ct_require_root "${TEST_ID}"
ct_require_command "${TEST_ID}" apt
ct_require_command "${TEST_ID}" dpkg-query
ct_require_command "${TEST_ID}" systemctl
ct_require_file "${TEST_ID}" "${CT_DEB_PACKAGE_PATH}"

if dpkg-query -W "${CT_PACKAGE_NAME}" >/dev/null 2>&1; then
    ct_fatal "${TEST_ID}" "Package is already installed: ${CT_PACKAGE_NAME}"
fi

ct_install_deb_package "${TEST_ID}"
installed_version="$(dpkg-query -W -f='${Version}' "${CT_PACKAGE_NAME}")"
ct_assert_text_equals "${installed_version}" "${CT_PACKAGE_VERSION}-${CT_DEB_REVISION}" \
    "Installed DEB version"
ct_assert_service_disabled_inactive "${CT_SYSTEMD_UNIT}"
ct_finish "${TEST_ID}"
