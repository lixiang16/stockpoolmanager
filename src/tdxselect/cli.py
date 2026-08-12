"""tdxselect 命令行：条件选股 → 本地 CSV +（可选）通达信板块覆盖。"""

from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

from tdxselect.service import run_select


def _parse_trade_date(text: str) -> date:
    s = text.strip()
    try:
        return date.fromisoformat(s)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(
            f"无效日期 {text!r}，期望 YYYY-MM-DD"
        ) from exc


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="tdxselect",
        description="条件选股：写入 output/select CSV，并可覆盖通达信自定义板块",
    )
    sub = p.add_subparsers(dest="command", required=True)

    run_p = sub.add_parser(
        "run",
        help="执行选股（默认最新行情并覆盖写板块；--dry-run 仅本地；--trade-date 历史仅本地）",
    )
    run_p.add_argument(
        "-c",
        "--config",
        type=Path,
        default=None,
        help="config.yaml 路径（默认当前目录）",
    )
    run_p.add_argument(
        "--dry-run",
        action="store_true",
        help="只写本地 CSV，不 create_sector / send_user_block",
    )
    run_p.add_argument(
        "--trade-date",
        type=_parse_trade_date,
        default=None,
        metavar="YYYY-MM-DD",
        help="指定历史交易日：用当前公式回放该日行情；结果仅本地，绝不写通达信板块",
    )
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command != "run":
        return 2

    try:
        result = run_select(
            args.config,
            dry_run=bool(args.dry_run),
            trade_date=args.trade_date,
            caller_file=str(Path(__file__).resolve()),
        )
    except Exception as exc:  # noqa: BLE001
        print(f"[FAIL] {exc}", file=sys.stderr)
        return 1

    print(f"[info] output = {result.output_dir}")
    print(f"[info] trade_date = {result.trade_date}")
    if result.historical:
        print("[info] mode = historical (local only, no TDX write)")
    print(
        f"[info] formula_runs={result.formula_runs} "
        f"write_ok={result.write_ok} write_skip={result.write_skip} "
        f"write_fail={result.write_fail}"
    )
    if result.summary_path:
        print(f"[info] summary = {result.summary_path}")
    if getattr(result, "stock_rollup_path", None):
        print(f"[info] stock_rollup = {result.stock_rollup_path}")
    if result.report_path:
        print(f"[info] report = {result.report_path}")
    for w in result.warnings:
        print(f"[warn] {w}")
    for e in result.errors:
        print(f"[error] {e}", file=sys.stderr)

    if result.ok:
        if result.historical:
            mode = "historical-local"
        elif args.dry_run or not result.client_write_enabled:
            mode = "dry-run"
        else:
            mode = "write"
        print(f"[OK] select finished ({mode})")
        return 0
    print("[FAIL] select finished with errors", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
