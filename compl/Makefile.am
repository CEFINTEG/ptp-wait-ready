# -*- mode: makefile; coding: utf-8; line-endings: unix -*-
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
## compl/Makefile.am - Command completion scripts directory

## bash / zsh 補完スクリプトのインストール先
bashcompletiondir = @BASH_COMPLETION_DIR@
zshcompletiondir  = @ZSH_COMPLETION_DIR@

## Bash補完スクリプト
## bash-completionはコマンド名と同名のファイルを読み込む。
dist_bashcompletion_DATA = \
	ptp-wait-ready

## Zsh補完スクリプト
## zshは _<command> 形式のファイルをsite-functionsから読み込む。
dist_zshcompletion_DATA = \
	_ptp-wait-ready

## 配布アーカイブに含めるファイル（プレースホルダー）
EXTRA_DIST =
