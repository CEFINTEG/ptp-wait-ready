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
# run-ct-deb.sh
#
# [コマンドライン書式]
# run-ct-deb.sh GRANDMASTER|CLIENT
#
# [位置引数の説明]
# GRANDMASTER|CLIENT: 試験対象ノードのnode roleを指定する。
#
# [オプション引数の説明]
# なし。
#
# [説明]
# DEB環境の実機試験を指定node roleに応じて一括実行し, PASS, FAIL, SKIP件数を集計する。
#
# [実行例]
# sudo tests/ct/run-ct-deb.sh CLIENT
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
# 試験対象固有値, 共通操作および一括集計処理を同じ定義から利用するため, 共通ファイルを読み込む。
#
# shellcheck source=tests/ct/ct-config.sh
source "${SCRIPT_DIR}/ct-config.sh"
# shellcheck source=tests/ct/ct-common.sh
source "${SCRIPT_DIR}/ct-common.sh"
# shellcheck source=tests/ct/ct-runner-common.sh
source "${SCRIPT_DIR}/ct-runner-common.sh"

if (( $# != 1 )); then
    printf 'Usage: %s GRANDMASTER|CLIENT\n' "${0##*/}" >&2
    exit 2
fi
NODE_ROLE="$1"
if [[ "${NODE_ROLE}" != "GRANDMASTER" && "${NODE_ROLE}" != "CLIENT" ]]; then
    printf 'Invalid node role: %s\n' "${NODE_ROLE}" >&2
    exit 2
fi

ct_require_root "CT-SUITE"
ct_require_command "CT-SUITE" apt
ct_suite_begin "ptp-wait-ready DEB CT" "${NODE_ROLE}"

ct_suite_run "CT-PKG-DEB-01" "${SCRIPT_DIR}/ct-pkg-deb-01.sh"
ct_suite_run "CT-PKG-DEB-02" "${SCRIPT_DIR}/ct-pkg-deb-02.sh"
if (( CT_LAST_RESULT == 0 )); then
    ct_suite_run "CT-PKG-DEB-03" "${SCRIPT_DIR}/ct-pkg-deb-03.sh"
    if (( CT_LAST_RESULT == 0 )); then
        ct_suite_run "CT-PKG-DEB-04" "${SCRIPT_DIR}/ct-pkg-deb-04.sh"
    else
        ct_suite_skip "CT-PKG-DEB-04" "Package removal test failed"
    fi
else
    ct_suite_skip "CT-PKG-DEB-03" "Package installation test failed"
    ct_suite_skip "CT-PKG-DEB-04" "Package installation test failed"
fi

#
# パッケージライフサイクル試験後は機能試験用に対象パッケージを再導入する。
# この処理は試験項目ではなく, 後続CTの前提状態を作るための試験環境設定である。
#
ct_info "Installing DEB package for functional test setup: ${CT_DEB_PACKAGE_PATH}"
if apt install -y "${CT_DEB_PACKAGE_PATH}"; then
    ct_pass "DEB package setup completed"
    setup_ok=1
else
    ct_fail "DEB package setup failed"
    setup_ok=0
fi

if (( setup_ok == 0 )); then
    ct_suite_skip "CT-PREREQUISITE" "Package setup for functional tests failed"
    if [[ "${NODE_ROLE}" == "GRANDMASTER" ]]; then
        ct_suite_skip "CT-FUNC-GM-01" "Package setup for functional tests failed"
        ct_suite_skip "CT-SYSTEMD-GM-01" "Package setup for functional tests failed"
    else
        ct_suite_skip "CT-FUNC-CLIENT-01" "Package setup for functional tests failed"
        ct_suite_skip "CT-SYSTEMD-CLIENT-01" "Package setup for functional tests failed"
    fi
    CT_SUITE_FAIL=$((CT_SUITE_FAIL + 1))
    ct_suite_finish
    exit $?
fi

ct_suite_run "CT-PREREQUISITE" "${SCRIPT_DIR}/ct-prerequisite.sh"
if (( CT_LAST_RESULT == 0 )); then
    prerequisite_ok=1
else
    prerequisite_ok=0
fi

if (( prerequisite_ok == 1 )); then
    if [[ "${NODE_ROLE}" == "GRANDMASTER" ]]; then
        ct_suite_run "CT-FUNC-GM-01" "${SCRIPT_DIR}/ct-func-gm-01.sh"
        if (( CT_LAST_RESULT == 0 )); then
            ct_suite_run "CT-SYSTEMD-GM-01" "${SCRIPT_DIR}/ct-systemd-gm-01.sh"
        else
            ct_suite_skip "CT-SYSTEMD-GM-01" "GRANDMASTER functional test failed"
        fi
    else
        ct_suite_run "CT-FUNC-CLIENT-01" "${SCRIPT_DIR}/ct-func-client-01.sh"
        if (( CT_LAST_RESULT == 0 )); then
            ct_suite_run "CT-SYSTEMD-CLIENT-01" "${SCRIPT_DIR}/ct-systemd-client-01.sh"
        else
            ct_suite_skip "CT-SYSTEMD-CLIENT-01" "CLIENT functional test failed"
        fi
    fi
else
    if [[ "${NODE_ROLE}" == "GRANDMASTER" ]]; then
        ct_suite_skip "CT-FUNC-GM-01" "Prerequisite test failed"
        ct_suite_skip "CT-SYSTEMD-GM-01" "Prerequisite test failed"
    else
        ct_suite_skip "CT-FUNC-CLIENT-01" "Prerequisite test failed"
        ct_suite_skip "CT-SYSTEMD-CLIENT-01" "Prerequisite test failed"
    fi
fi

ct_suite_finish
