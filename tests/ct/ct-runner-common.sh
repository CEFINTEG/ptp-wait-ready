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
# 一括実行スクリプトで個別CTの結果を同じ形式で集計するため, 集計処理を共通化する。
#
CT_SUITE_PASS=0
CT_SUITE_FAIL=0
CT_SUITE_SKIP=0
CT_LAST_RESULT=0

ct_suite_begin() {
    local suite_name="$1"
    local node_role="$2"
    printf '[SUITE] %s\n' "${suite_name}"
    printf '[INFO] Node role: %s\n' "${node_role}"
}

ct_suite_run() {
    local test_id="$1"
    local script_path="$2"

    printf '[SUITE-TEST] %s\n' "${test_id}"
    if "${script_path}"; then
        CT_SUITE_PASS=$((CT_SUITE_PASS + 1))
        CT_LAST_RESULT=0
    else
        CT_SUITE_FAIL=$((CT_SUITE_FAIL + 1))
        CT_LAST_RESULT=1
    fi
    return 0
}

ct_suite_skip() {
    local test_id="$1"
    local reason="$2"
    CT_SUITE_SKIP=$((CT_SUITE_SKIP + 1))
    printf '[RESULT] %s SKIP\n' "${test_id}"
    printf '[INFO] Skip reason: %s\n' "${reason}"
}

ct_suite_finish() {
    printf '[SUMMARY] PASS=%d FAIL=%d SKIP=%d\n' \
        "${CT_SUITE_PASS}" "${CT_SUITE_FAIL}" "${CT_SUITE_SKIP}"

    if (( CT_SUITE_FAIL == 0 )); then
        printf '[SUITE-RESULT] PASS\n'
        return 0
    fi

    printf '[SUITE-RESULT] FAIL\n' >&2
    return 1
}
