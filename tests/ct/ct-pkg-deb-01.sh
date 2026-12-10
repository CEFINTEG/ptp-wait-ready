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
# ct-pkg-deb-01.sh
#
# [コマンドライン書式]
# ct-pkg-deb-01.sh
#
# [位置引数の説明]
# なし。
#
# [オプション引数の説明]
# なし。
#
# [説明]
# DEBパッケージのメタデータ, 収録ファイル, 必須依存関係および推奨パッケージを確認する。
#
# [実行例]
# sudo tests/ct/ct-pkg-deb-01.sh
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

TEST_ID="CT-PKG-DEB-01"
ct_begin "${TEST_ID}" "DEB package contents"
ct_require_command "${TEST_ID}" dpkg-deb
ct_require_file "${TEST_ID}" "${CT_DEB_PACKAGE_PATH}"

name="$(dpkg-deb -f "${CT_DEB_PACKAGE_PATH}" Package)"
version="$(dpkg-deb -f "${CT_DEB_PACKAGE_PATH}" Version)"
arch="$(dpkg-deb -f "${CT_DEB_PACKAGE_PATH}" Architecture)"
depends="$(dpkg-deb -f "${CT_DEB_PACKAGE_PATH}" Depends)"
suggests="$(dpkg-deb -f "${CT_DEB_PACKAGE_PATH}" Suggests)"
files="$(dpkg-deb -c "${CT_DEB_PACKAGE_PATH}")"

ct_assert_text_equals "${name}" "${CT_PACKAGE_NAME}" "DEB package name"
ct_assert_text_equals "${version}" "${CT_PACKAGE_VERSION}-${CT_DEB_REVISION}" "DEB package version"
ct_assert_text_equals "${arch}" "all" "DEB package architecture"

for path in \
    "./etc/ptp-wait-ready/" \
    "./usr/bin/ptp-wait-ready" \
    "./usr/lib/systemd/system/${CT_SYSTEMD_UNIT}" \
    "./usr/share/bash-completion/completions/ptp-wait-ready" \
    "./usr/share/doc/ptp-wait-ready/" \
    "./usr/share/doc/ptp-wait-ready/examples/" \
    "./usr/share/doc/ptp-wait-ready/examples/boundary-clock.yaml" \
    "./usr/share/doc/ptp-wait-ready/examples/client.yaml" \
    "./usr/share/doc/ptp-wait-ready/examples/grandmaster.yaml" \
    "./usr/share/zsh/site-functions/_ptp-wait-ready"; do
    ct_assert_text_contains "${files}" "${path}" "DEB contains required path"
done
ct_assert_text_contains "${files}" "/ptp_wait_ready/schema/ptp-wait-ready.schema.json" \
    "DEB contains JSON Schema"

for dependency in python3 linuxptp ethtool systemd python3-yaml python3-jsonschema; do
    ct_assert_text_contains "${depends}" "${dependency}" "DEB depends on package"
done
for dependency in bash-completion zsh; do
    ct_assert_text_contains "${suggests}" "${dependency}" "DEB suggests package"
done

ct_finish "${TEST_ID}"
