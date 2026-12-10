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
# Dockerfiles/Makefile.am for Python Autotools Project Template
#
# ここでは Docker コンテナを使った RPM / DEB パッケージビルドのみ扱う。
# 通常のビルド (make, make install など) とは完全に独立。

## docker 実行コマンド (必要なら環境変数で上書き可能)
DOCKER ?= docker

## Dockerfile パス (このディレクトリからの相対パス)
RPM_DOCKERFILE = rpm.almalinux9.Dockerfile
DEB_DOCKERFILE = deb.ubuntu24.04.Dockerfile

## ネットワークの設定
DOCKER_NETWORK_OPTS=--network=host

## 生成する Docker イメージ名
RPM_IMAGE = project-$(PACKAGE_NAME)-rpm-build
DEB_IMAGE = project-$(PACKAGE_NAME)-deb-build

.PHONY: rpm deb

## ----------------------------------------
## make -C Dockerfile rpm
## ----------------------------------------
rpm:
	@mkdir -p "$(top_builddir)/dist"
	$(DOCKER) build $(DOCKER_NETWORK_OPTS) -f $(RPM_DOCKERFILE) -t $(RPM_IMAGE) .
	$(DOCKER) run $(DOCKER_NETWORK_OPTS) --rm \
	-v "$(abs_top_srcdir)":/src \
	-v "$(abs_top_builddir)/dist":/dist \
	  $(RPM_IMAGE)

## ----------------------------------------
## make -C Dockerfile deb
## ----------------------------------------
deb:
	@mkdir -p "$(top_builddir)/dist"
	$(DOCKER) build $(DOCKER_NETWORK_OPTS) -f $(DEB_DOCKERFILE) -t $(DEB_IMAGE) .
	$(DOCKER) run $(DOCKER_NETWORK_OPTS) --rm \
	-v "$(abs_top_srcdir)":/src \
	-v "$(abs_top_builddir)/dist":/dist \
	  $(DEB_IMAGE)

## 配布アーカイブに含めたい Docker 関連ファイル
EXTRA_DIST = \
	rpm.almalinux9.Dockerfile \
	deb.ubuntu24.04.Dockerfile \
	entrypoint-rpm.sh \
	entrypoint-deb.sh
