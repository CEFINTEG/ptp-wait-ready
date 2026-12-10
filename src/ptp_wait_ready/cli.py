# -*- mode: python; coding: utf-8; line-endings: unix -*-
# SPDX-License-Identifier: BSD-2-Clause
#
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

from __future__ import annotations
from typing import Optional

import argparse
import collections.abc
import logging
import sys

from .core_i18n import setup_gettext
from .ptp_wait_ready import (
    configure_logging,
    create_node_runtime_config,
    log_node_readiness_result,
    log_node_runtime_config,
    NodeReadinessResult,
    parse_node_args,
    run_node_readiness_check,
)
from .ptp_wait_ready import PtpWaitError, ExitCode, ConfigurationError, SchemaResourceError
from .model import RuntimeConfig as NodeRuntimeConfig

LOG = logging.getLogger("ptp-wait-ready")


#
# メイン処理
#


def main(
    argv: Optional[collections.abc.Sequence[str]] = None,
) -> int:
    """PTP readiness の確認処理を実行する.

    Args:
        argv (Optional[collections.abc.Sequence[str]]):
            コマンドライン引数である。None の場合は ``sys.argv`` を使用する。

    Returns:
        int: 正常終了時は ``ExitCode.SUCCESS``、異常時は異常種別に対応する
           終了コードである。

    Examples:
        >>> result = main([  # doctest: +SKIP
        ...     "--node-role", "CLIENT",
        ...     "--interface", "eth0",
        ...     "--max-master-offset-ns", "1000",
        ... ])
        >>> isinstance(result, int)  # doctest: +SKIP
        True
    """

    #
    # 国際化
    #
    setup_gettext()

    #
    # コマンドライン引数解析
    #
    args: argparse.Namespace = parse_node_args(argv)

    #
    # ロギング初期化
    #
    configure_logging(args.verbose)

    #
    # 実行設定生成およびPTP readiness確認処理
    #
    try:
        config: NodeRuntimeConfig = create_node_runtime_config(args)
        log_node_runtime_config(config, args.config)
        result: NodeReadinessResult = run_node_readiness_check(config)
    except ConfigurationError as exc:
        LOG.error(str(exc))
        return int(ExitCode.CONFIGURATION_ERROR)
    except SchemaResourceError as exc:
        LOG.exception(str(exc))
        return int(ExitCode.INTERNAL_ERROR)
    except PtpWaitError as exc:
        LOG.error(str(exc))
        return int(exc.exit_code)
    except KeyboardInterrupt:
        LOG.error("Interrupted")
        return 130
    except RuntimeError as exc:
        LOG.exception(
            f"Runtime error: {exc}"
        )
        return int(ExitCode.INTERNAL_ERROR)
    except Exception as exc:
        LOG.exception(
            f"Unexpected internal error: {exc}"
        )
        return int(ExitCode.INTERNAL_ERROR)
    else:
        #
        # readiness 成立結果のログ出力
        #
        log_node_readiness_result(config, result)

        return int(ExitCode.SUCCESS)
    finally:
        #
        # プロセス終了時のデバッグログ出力
        #
        LOG.debug(
            "PTP readiness check finished"
        )
