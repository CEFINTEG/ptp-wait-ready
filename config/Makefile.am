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

examplesdir = $(docdir)/examples

dist_examples_DATA = \
	grandmaster.yaml \
	client.yaml \
	boundary-clock.yaml

install-data-local:
	$(MKDIR_P) $(DESTDIR)$(sysconfdir)/ptp-wait-ready

uninstall-local:
	@# 利用者が追加した設定ファイルや文書を削除しないため, 非空の場合だけ削除失敗を許容する。
	@if test -d "$(DESTDIR)$(sysconfdir)/ptp-wait-ready"; then \
		rmdir --ignore-fail-on-non-empty "$(DESTDIR)$(sysconfdir)/ptp-wait-ready"; \
	fi
	@if test -d "$(DESTDIR)$(examplesdir)"; then \
		rmdir --ignore-fail-on-non-empty "$(DESTDIR)$(examplesdir)"; \
	fi
	@if test -d "$(DESTDIR)$(docdir)"; then \
		rmdir --ignore-fail-on-non-empty "$(DESTDIR)$(docdir)"; \
	fi
