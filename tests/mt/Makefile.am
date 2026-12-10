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

## pytest 単体テスト一式を配布 tarball に含める
EXTRA_DIST = \
	run-test-module-test.sh \
    conftest.py \
    test_port_state.py \
    test_parsers.py \
    test_readiness_helpers.py \
    test_configuration.py \
    test_configuration_v2.py \
    test_port_properties_np.py \
    test_node_readiness_v2.py \
    test_commands.py \
    test_pmc.py \
    test_cli.py \
    test_core_i18n.py \
    test_package_init.py

## automake の標準 TESTS 機構は使わず check-local から pytest を実行する
TESTS =

.PHONY: coverage

## ----------------------------------------
## make check: pytest 単体テスト実行
## ----------------------------------------
check-local:
	@echo "Running pytest module tests..."
	@PYTHONPATH=$(top_srcdir)/src \
	    $(PYTHON) -m pytest -q $(srcdir)

## ----------------------------------------
## make coverage: Python カバレッジ計測
## ----------------------------------------
coverage:
	@echo "Checking for Python coverage module..."
	@if $(PYTHON) -m coverage --version >/dev/null 2>&1; then \
	  echo "coverage module found; running coverage"; \
	  rm -f .coverage; \
	  PYTHONPATH=$(top_srcdir)/src \
	    $(PYTHON) -m coverage run \
	      --source=ptp_wait_ready \
	      -m pytest -q $(srcdir); \
	  $(PYTHON) -m coverage report -m; \
	else \
	  echo "coverage module not available; skipping coverage"; \
	fi

#------------------------------------------------------
# Clean up test logs and coverage data
#------------------------------------------------------
CLEANFILES = \
    *.log \
    .coverage
