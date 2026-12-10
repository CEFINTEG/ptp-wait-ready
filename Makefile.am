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
## Top-level Makefile.am for Python Autotools Project Template

.PHONY: cloc coverage rpm deb

## ビルド対象のサブディレクトリ
## gettext を含む po を先頭付近に置いておく
SUBDIRS = \
	po \
	src \
	compl \
	config \
	systemd \
	docs \
	tests \
	scripts

## 配布アーカイブに含めたい追加ファイル・ディレクトリ
EXTRA_DIST = \
	autogen.sh \
	requirements.txt \
	Readme.md \
	LICENSE	\
	debian \
	rpm/ptp-wait-ready.spec.in

# Dockerfiles
EXTRA_DIST += \
    Dockerfiles/Makefile.am \
    Dockerfiles/rpm.almalinux9.Dockerfile \
    Dockerfiles/deb.ubuntu24.04.Dockerfile \
    Dockerfiles/entrypoint-rpm.sh \
    Dockerfiles/entrypoint-deb.sh

##
## sphinxの生成物は含めない
##
dist-hook:
	@test -f rpm/ptp-wait-ready.spec || { \
	  echo "ERROR: rpm/ptp-wait-ready.spec is not generated; run ./configure first" >&2; \
	  exit 1; \
	}
	$(MKDIR_P) $(distdir)/rpm
	$(INSTALL_DATA) rpm/ptp-wait-ready.spec $(distdir)/rpm/ptp-wait-ready.spec
#	$(RM) -r $(distdir)/docs/sphinx/_build

## ----------------------------------------
## Lines of Code 集計 (make cloc)
## ----------------------------------------
cloc:
	@if test "x$(CLOC)" = "x:"; then \
	  echo "cloc not found; skipping line count"; \
	else \
	  echo "Running cloc on src/ tests/ compl/ scripts/ ..."; \
	  $(CLOC) src tests compl scripts; \
	fi

## ----------------------------------------
## Python coverage (make coverage)
## 実処理は tests/Makefile.am の coverage ターゲットに委譲
## ----------------------------------------
coverage:
	$(MAKE) -C tests coverage

## docker コマンド (必要なら環境変数で上書き可能)
DOCKER ?= docker

RPM_SUBDIR = Dockerfiles
DEB_SUBDIR = Dockerfiles

rpm:
	$(MAKE) -C $(RPM_SUBDIR) rpm

deb:
	$(MAKE) -C $(DEB_SUBDIR) deb
