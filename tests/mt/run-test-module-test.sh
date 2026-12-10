#!/usr/bin/env bash
# -*- mode: bash; coding: utf-8; line-endings: unix -*-
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 National Institute of Advanced Industrial Science and Technology (AIST)
#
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
# run-test-module-test.sh - 単体試験スクリプト
# 使い方: 本ディレクトリで以下を実行
#   1) chmod +x run-test-module-test.sh
#   2) ./run-test-module-test.sh
set -Eeuo pipefail

# srcディレクトリ
TOP_DIR=../../
SRC_DIR=${TOP_DIR}/src
MT_DIR=${TOP_DIR}/tests/mt
PYTHONPATH=${SRC_DIR} python3 -m pytest -q ${MT_DIR}
echo "=== All test-framework tests finished ==="
