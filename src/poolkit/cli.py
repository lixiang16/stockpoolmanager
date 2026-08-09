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

    parser.print_help()
    return 2
