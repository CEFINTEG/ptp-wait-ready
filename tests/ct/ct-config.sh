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
# 実機試験で共通利用する試験対象固有値を一箇所で管理し, 個別試験間の表記差を防ぐ。
#
CT_PACKAGE_NAME="ptp-wait-ready"
CT_PACKAGE_VERSION="0.1.0"
CT_RPM_RELEASE="1.el9"
CT_DEB_REVISION="1"
CT_RPM_PACKAGE_FILE="ptp-wait-ready-0.1.0-1.el9.noarch.rpm"
CT_DEB_PACKAGE_FILE="ptp-wait-ready_0.1.0-1_all.deb"
CT_PACKAGE_DIR="${CT_PACKAGE_DIR:-.}"
CT_SYSTEMD_UNIT="ptp-wait-ready.service"
CT_PTP4L_UNIT="ptp4l.service"
CT_CONFIG_DIR="/etc/ptp-wait-ready"
CT_CONFIG_FILE="${CT_CONFIG_DIR}/ptp-wait-ready.yaml"
CT_DOC_DIR="/usr/share/doc/ptp-wait-ready"
CT_EXAMPLES_DIR="${CT_DOC_DIR}/examples"
CT_RPM_PACKAGE_PATH="${CT_PACKAGE_DIR%/}/${CT_RPM_PACKAGE_FILE}"
CT_DEB_PACKAGE_PATH="${CT_PACKAGE_DIR%/}/${CT_DEB_PACKAGE_FILE}"
CT_INTERFACE_PRIMARY="tsnnic0"
CT_INTERFACE_SECONDARY="tsnnic1"
CT_MASTER_OFFSET_LIMIT_NS=1000
