## src/Makefile.am

## Python モジュールのインストール先
pythondir = @pythondir@/ptp_wait_ready

## インストールする Python ファイル群
python_PYTHON = \
	ptp_wait_ready/__init__.py	\
	ptp_wait_ready/cli.py \
	ptp_wait_ready/core_i18n.py \
	ptp_wait_ready/configuration.py \
	ptp_wait_ready/model.py \
	ptp_wait_ready/ptp_wait_ready.py

## configure で生成される _config.py
## ソースツリーに _config.py.in がある場合, 配布対象だが,
## _config.py 自体はビルド時生成なので nodist 扱いにする
nodist_python_PYTHON = \
	ptp_wait_ready/_config.py

## 配布に含めたい追加ファイル
schemadir = $(pythondir)/schema

dist_schema_DATA = \
	ptp_wait_ready/schema/ptp-wait-ready.schema.json

EXTRA_DIST = \
	ptp_wait_ready/_config.py.in

## インストールする CLI ラッパースクリプト
bin_SCRIPTS = \
	ptp-wait-ready

## 生成物の掃除
CLEANFILES = \
	ptp-wait-ready

## ----------------------------------------
## ptp-wait-ready の生成ルール
## /usr/bin/env python3 経由で ptp_wait_ready.cli.main() を呼び出す
## ----------------------------------------

ptp-wait-ready: Makefile
	@echo "Generating $@"
	@{ \
	  echo '#!/usr/bin/env python3'; \
	  echo '# -*- mode: python; coding: utf-8; line-endings: unix -*-'; \
	  echo '# SPDX-License-Identifier: BSD-2-Clause'; \
	  echo '# Copyright (c) 2026 National Institute of Advanced Industrial Science and Technology (AIST)'; \
	  echo '#'; \
	  echo '# This file is distributed under the two-clause BSD license.'; \
	  echo '# For the full text of the license, see the LICENSE file in the project root directory.'; \
	  echo '# このファイルは2条項BSDライセンスの下で配布されています。'; \
	  echo '# ライセンス全文はプロジェクト直下の LICENSE を参照してください。'; \
	  echo '#'; \
	  echo "# OpenAI's ChatGPT partially generated this code."; \
	  echo '# Author has modified some parts.'; \
	  echo '# OpenAIのChatGPTがこのコードの一部を生成しました。'; \
	  echo '# 著者が修正している部分があります。'; \
	  echo ''; \
	  echo 'from ptp_wait_ready.cli import main'; \
	  echo ''; \
	  echo 'if __name__ == "__main__":'; \
	  echo '    raise SystemExit(main())'; \
	} > $@
	@chmod +x $@
