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
# ct-pkg-rpm-01.sh
#
# [コマンドライン書式]
# ct-pkg-rpm-01.sh
#
# [位置引数の説明]
# なし。
#
# [オプション引数の説明]
# なし。
#
# [説明]
# RPMパッケージのメタデータ, 収録ファイル, 必須依存関係および弱依存関係を確認する。
#
# [実行例]
# sudo tests/ct/ct-pkg-rpm-01.sh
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

TEST_ID="CT-PKG-RPM-01"
ct_begin "${TEST_ID}" "RPM package contents"
ct_require_command "${TEST_ID}" rpm
ct_require_file "${TEST_ID}" "${CT_RPM_PACKAGE_PATH}"

name="$(rpm -qp --queryformat '%{NAME}' "${CT_RPM_PACKAGE_PATH}")"
version="$(rpm -qp --queryformat '%{VERSION}' "${CT_RPM_PACKAGE_PATH}")"
release="$(rpm -qp --queryformat '%{RELEASE}' "${CT_RPM_PACKAGE_PATH}")"
arch="$(rpm -qp --queryformat '%{ARCH}' "${CT_RPM_PACKAGE_PATH}")"
files="$(rpm -qlp "${CT_RPM_PACKAGE_PATH}")"
requires="$(rpm -qp --requires "${CT_RPM_PACKAGE_PATH}")"
suggests="$(rpm -qp --suggests "${CT_RPM_PACKAGE_PATH}")"

ct_assert_text_equals "${name}" "${CT_PACKAGE_NAME}" "RPM package name"
ct_assert_text_equals "${version}" "${CT_PACKAGE_VERSION}" "RPM package version"
ct_assert_text_equals "${release}" "${CT_RPM_RELEASE}" "RPM package release"
ct_assert_text_equals "${arch}" "noarch" "RPM package architecture"

for path in \
    "${CT_CONFIG_DIR}" \
    "/usr/bin/ptp-wait-ready" \
    "/usr/lib/systemd/system/${CT_SYSTEMD_UNIT}" \
    "/usr/share/bash-completion/completions/ptp-wait-ready" \
    "${CT_DOC_DIR}" \
    "${CT_EXAMPLES_DIR}" \
    "${CT_EXAMPLES_DIR}/boundary-clock.yaml" \
    "${CT_EXAMPLES_DIR}/client.yaml" \
    "${CT_EXAMPLES_DIR}/grandmaster.yaml" \
    "/usr/share/zsh/site-functions/_ptp-wait-ready"; do
    ct_assert_text_contains "${files}" "${path}" "RPM contains required path"
done
ct_assert_text_contains "${files}" "/ptp_wait_ready/schema/ptp-wait-ready.schema.json" \
    "RPM contains JSON Schema"

for dependency in linuxptp ethtool systemd python3-jsonschema python3-pyyaml; do
    ct_assert_text_contains "${requires}" "${dependency}" "RPM requires dependency"
done
for dependency in bash-completion zsh; do
    ct_assert_text_contains "${suggests}" "${dependency}" "RPM suggests dependency"
done

ct_finish "${TEST_ID}"
