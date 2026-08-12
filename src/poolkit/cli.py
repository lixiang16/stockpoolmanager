"""命令行入口。"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="poolkit",
        description="通达信自定义板块 → 票池整理",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    gen = sub.add_parser("generate", help="生成票池导出文件")
    gen.add_argument(
        "-c",
        "--config",
        type=Path,
        default=None,
        help="配置文件路径（默认：当前目录 config.yaml）",
    )
    gen.add_argument(
        "--no-open",
        action="store_true",
        help="生成后不打开输出目录",
    )

    gui = sub.add_parser("gui", help="打开配置与生成窗口")
    gui.add_argument(
        "-c",
        "--config",
        type=Path,
        default=None,
        help="配置文件路径",
    )

    exp = sub.add_parser(
        "export-blocks",
        help="全量导出自定义板块（明细 TXT + 汇总 Excel，不写通达信）",
    )
    exp.add_argument(
        "--blocknew-dir",
        type=Path,
        required=True,
        help="通达信 blocknew 目录（含 blocknew.cfg）",
    )
    exp.add_argument(
        "--out-dir",
        type=Path,
        default=Path("output") / "tdx_alt",
        help="输出目录（默认 output/tdx_alt）",
    )
    exp.add_argument(
        "--name-file",
        type=Path,
        default=None,
        help="股票名称表（默认从 blocknew 上溯 hq_cache）",
    )
    exp.add_argument(
        "--dayline-file",
        type=Path,
        default=None,
        help="日线文件（默认 vipdoc/sz/lday/sz000001.day）",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "generate":
        from poolkit.generate import generate_pools

        try:
            result = generate_pools(
                args.config,
                open_output=not args.no_open,
            )
        except Exception as exc:  # noqa: BLE001 - CLI 需要友好中文错误
            print(f"生成失败：{exc}", file=sys.stderr)
            return 1

        print("生成完成。")
        print(f"输出目录：{result.exported.output_dir}")
        print(f"已采纳板块：{len(result.classified.accepted)}")
        print(f"已跳过板块：{len(result.classified.skipped)}")
        print(f"主表股票：{len(result.annotated.stocks)}")
        if result.exported.report_path:
            print(f"报告：{result.exported.report_path}")
        return 0

    if args.command == "gui":
        from poolkit.gui import run_gui

        run_gui(args.config)
        return 0

    if args.command == "export-blocks":
        from poolkit.export_blocks import export_all_blocks

        try:
            result = export_all_blocks(
                args.blocknew_dir,
                args.out_dir,
                name_file=args.name_file,
                dayline_file=args.dayline_file,
            )
        except Exception as exc:  # noqa: BLE001
            print(f"导出失败：{exc}", file=sys.stderr)
            return 1

        print("导出完成。")
        print(f"输出目录：{result.output_dir.resolve()}")
        print(f"板块数：{result.block_count}")
        print(f"成分行合计：{result.stock_row_count}")
        print(f"行情日期：{result.trade_date}")
        print(f"汇总：{result.summary_xlsx}")
        for w in result.warnings:
            print(f"[warn] {w}")
        return 0

    parser.print_help()
    return 2
