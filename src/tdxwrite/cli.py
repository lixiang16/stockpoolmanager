"""tdxwrite 命令行：写入通达信自定义板块（与 poolkit 解耦）。"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from tdxwrite.service import probe_tqcenter, write_block


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="tdxwrite",
        description="通过 TdxQuant 写入通达信自定义板块（可选写能力）",
    )
    p.add_argument("--install-dir", default=None, help="通达信安装根目录")
    p.add_argument(
        "-c",
        "--config",
        type=Path,
        default=None,
        help="config.yaml 路径（默认当前目录）",
    )
    p.add_argument("--block-code", required=True, help="板块简称/ID，如 PC_TEST")
    p.add_argument("--block-name", required=True, help="显示名，建议 票池_xxx")
    p.add_argument(
        "--stocks",
        nargs="*",
        default=[],
        help="股票列表 000001.SZ 600000.SH；不传则创建空板块",
    )
    p.add_argument("--clear", action="store_true", help="清空该板块成分")
    p.add_argument("--no-create", action="store_true", help="不 create_sector，仅写入")
    p.add_argument("--show", action="store_true", help="写入后弹出客户端窗口")
    p.add_argument("--probe-only", action="store_true", help="只探测 tqcenter")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    cfg = args.config

    if args.probe_only:
        probe = probe_tqcenter(install_dir=args.install_dir, config_path=cfg)
        print(f"[info] install_dir = {probe.install_dir}")
        print(f"[info] tqcenter_dir = {probe.tqcenter_dir}")
        print(("[OK] " if probe.ok else "[FAIL] ") + probe.message)
        return 0 if probe.ok else 3

    result, warnings = write_block(
        block_code=args.block_code,
        block_name=args.block_name,
        stocks=list(args.stocks),
        clear=args.clear,
        create=not args.no_create,
        show=args.show,
        install_dir=args.install_dir,
        config_path=cfg,
        caller_file=str(Path(__file__).resolve()),
    )
    for w in warnings:
        print(f"[warn] {w}")
    if result.create_info:
        print(f"[info] {result.create_info}")
    if result.ok:
        print(f"[OK] {result.message} result={result.send_result!r}")
        print("[next] 可运行 poolkit generate / 生成票池.bat 导出")
        return 0
    print(f"[FAIL] {result.message}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
