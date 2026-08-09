"""导出 CSV / JSON / 中文报告（按票池目录 + 按行情日期命名）。"""

from __future__ import annotations

import csv
import json
import re
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path

from poolkit.annotate import AnnotateResult
from poolkit.classify import ClassifyResult
from poolkit.config import AppConfig

_INVALID_PATH_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


def safe_path_name(name: str) -> str:
    """将票池短名转为安全的目录/文件名片段（非法字符替换为 ``_``）。"""
    cleaned = _INVALID_PATH_CHARS.sub("_", name).rstrip(" .")
    return cleaned or "_"


@dataclass
class ExportResult:
    output_dir: Path
    files: list[Path]
    stock_csv: Path | None
    report_path: Path | None
    pool_csvs: list[Path] = field(default_factory=list)
    missing_name_count: int = 0
    trade_date: date | None = None


def _join(values: list[str], sep: str) -> str:
    return sep.join(values)


def export_results(
    annotated: AnnotateResult,
    classified: ClassifyResult,
    cfg: AppConfig,
    *,
    skipped_count: int,
    accepted_count: int,
    generated_at: datetime,
    trade_date: date | None,
    dayline_path: Path | None = None,
    name_map: dict[str, str] | None = None,
    name_warnings: list[str] | None = None,
) -> ExportResult:
    out_dir = cfg.export_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    files: list[Path] = []
    pool_csvs: list[Path] = []
    stock_csv: Path | None = None
    sep = cfg.multi_value_sep
    names = name_map or {}
    warnings = list(annotated.warnings)
    if name_warnings:
        warnings.extend(name_warnings)

    missing_name_count = sum(1 for s in annotated.stocks if not names.get(s.code))
    if missing_name_count:
        warnings.append(f"无股票名称：{missing_name_count} 只（名称表缺失或未加载）")

    trade_date_str = trade_date.isoformat() if trade_date else "unknown"
    if trade_date is None:
        warnings.append("未能读取日线行情日期，文件名使用 unknown")

    stock_headers = [
        "股票代码",
        "股票名称",
        "市场",
        "代码全称",
        "所属票池",
        "所属策略",
        "所属买卖",
        "所属票池_含挂载",
        "行情日期",
    ]
    stock_rows = [
        {
            "股票代码": s.code,
            "股票名称": names.get(s.code, ""),
            "市场": s.market,
            "代码全称": s.symbol,
            "所属票池": _join(s.pools, sep),
            "所属策略": _join(s.strategies, sep),
            "所属买卖": _join(s.trades, sep),
            "所属票池_含挂载": _join(s.pools_with_mount, sep),
            "行情日期": trade_date_str if trade_date else "",
        }
        for s in annotated.stocks
    ]

    # 板块清单：统一行情日期；保留原数据日期列位改为行情日期
    block_headers = [
        "板块全名",
        "层级",
        "层级键",
        "短名称",
        "板块ID",
        "成分数量",
        "行情日期",
        "状态",
        "原因",
    ]
    block_rows = []
    for row in annotated.block_rows:
        new_row = dict(row)
        if "数据日期" in new_row:
            del new_row["数据日期"]
        new_row["行情日期"] = trade_date_str if trade_date else ""
        block_rows.append(new_row)

    detail_dir = out_dir / "股票明细"
    detail_dir.mkdir(parents=True, exist_ok=True)

    if "csv" in cfg.export_formats:
        stock_csv = detail_dir / f"股票明细_{trade_date_str}.csv"
        _write_csv(stock_csv, stock_rows, fieldnames=stock_headers)
        files.append(stock_csv)

        blocks_csv = out_dir / "板块清单.csv"
        _write_csv(blocks_csv, block_rows, fieldnames=block_headers)
        files.append(blocks_csv)

        if annotated.orphan_no_pool:
            orphan_rows = [
                {
                    "股票代码": s.code,
                    "股票名称": names.get(s.code, ""),
                    "市场": s.market,
                    "代码全称": s.symbol,
                    "所属策略": _join(s.strategies, sep),
                    "所属买卖": _join(s.trades, sep),
                    "说明": "未归入任何票池_*，未写入主表",
                }
                for s in annotated.orphan_no_pool
            ]
            orphan_csv = out_dir / "无票池股票.csv"
            _write_csv(
                orphan_csv,
                orphan_rows,
                fieldnames=[
                    "股票代码",
                    "股票名称",
                    "市场",
                    "代码全称",
                    "所属策略",
                    "所属买卖",
                    "说明",
                ],
            )
            files.append(orphan_csv)

    if "json" in cfg.export_formats:
        payload = {
            "exported_at": generated_at.isoformat(timespec="seconds"),
            "trade_date": trade_date_str,
            "dayline_file": str(dayline_path) if dayline_path else "",
            "stocks": [
                {
                    "code": s.code,
                    "name": names.get(s.code, ""),
                    "market": s.market,
                    "symbol": s.symbol,
                    "raw": s.raw,
                    "pools": s.pools,
                    "strategies": s.strategies,
                    "trades": s.trades,
                    "pools_with_mount": s.pools_with_mount,
                    "trade_date": trade_date_str if trade_date else "",
                }
                for s in annotated.stocks
            ],
            "blocks": block_rows,
            "orphan_no_pool": [
                {
                    "code": s.code,
                    "name": names.get(s.code, ""),
                    "symbol": s.symbol,
                    "strategies": s.strategies,
                    "trades": s.trades,
                }
                for s in annotated.orphan_no_pool
            ],
            "warnings": warnings,
            "missing_name_count": missing_name_count,
        }
        json_path = detail_dir / f"股票明细_{trade_date_str}.json"
        json_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        files.append(json_path)

    pool_headers = ["股票代码", "股票名称", "市场", "行情日期"]
    for block in classified.accepted:
        if not block.level.required:
            continue
        short = safe_path_name(block.short_name)
        if short != block.short_name:
            warnings.append(
                f"票池短名含非法路径字符，已替换：{block.short_name!r} → {short!r}"
            )
        pool_dir = out_dir / short
        pool_dir.mkdir(parents=True, exist_ok=True)

        seen: set[str] = set()
        pool_rows: list[dict] = []
        for stock in block.stocks:
            if stock.code in seen:
                continue
            seen.add(stock.code)
            pool_rows.append(
                {
                    "股票代码": stock.code,
                    "股票名称": names.get(stock.code, ""),
                    "市场": stock.market,
                    "行情日期": trade_date_str if trade_date else "",
                }
            )
        pool_rows.sort(key=lambda r: r["股票代码"])
        pool_csv = pool_dir / f"{short}_{trade_date_str}.csv"
        _write_csv(pool_csv, pool_rows, fieldnames=pool_headers)
        files.append(pool_csv)
        pool_csvs.append(pool_csv)

    report_lines = [
        "票池生成报告",
        f"导出时刻：{generated_at.strftime('%Y-%m-%d %H:%M:%S')}",
        f"行情日期：{trade_date_str}",
        f"日线文件：{dayline_path if dayline_path else '（未找到）'}",
        f"通达信目录：{cfg.blocknew_dir}",
        "",
        f"已采纳板块：{accepted_count}",
        f"已跳过板块：{skipped_count}",
        f"主表股票数（有票池）：{len(annotated.stocks)}",
        f"无票池股票数：{len(annotated.orphan_no_pool)}",
        f"无股票名称数：{missing_name_count}",
        "",
        "行情日期 = 日线最后一根 K 线日期（默认平安银行）。同日再次生成会覆盖同名 CSV。",
        "",
    ]
    if warnings:
        report_lines.append("警告：")
        report_lines.extend(f"  - {w}" for w in warnings)
        report_lines.append("")

    if skipped_count:
        report_lines.append("跳过的板块（请按「层级_名称」改名，例如 票池_MACD绿转红）：")
        for row in block_rows:
            if row.get("状态") == "已跳过":
                report_lines.append(f"  - {row['板块全名']}（{row['板块ID']}）：{row['原因']}")
        report_lines.append("")

    if annotated.orphan_no_pool:
        report_lines.append(
            "以下股票出现在策略/买卖等板块中，但不在任何「票池_*」中，未写入股票明细："
        )
        for s in annotated.orphan_no_pool[:50]:
            report_lines.append(f"  - {s.symbol}")
        if len(annotated.orphan_no_pool) > 50:
            report_lines.append(f"  ... 另有 {len(annotated.orphan_no_pool) - 50} 只，见 无票池股票.csv")
        report_lines.append("")

    report_lines.append("输出文件：")
    for p in files:
        try:
            rel = p.relative_to(out_dir)
        except ValueError:
            rel = p
        report_lines.append(f"  - {rel.as_posix()}")

    report_path = out_dir / "生成报告.txt"
    # utf-8-sig：记事本双击不乱码
    report_path.write_text("\n".join(report_lines) + "\n", encoding="utf-8-sig")
    files.append(report_path)

    return ExportResult(
        output_dir=out_dir,
        files=files,
        stock_csv=stock_csv,
        report_path=report_path,
        pool_csvs=pool_csvs,
        missing_name_count=missing_name_count,
        trade_date=trade_date,
    )


def _write_csv(
    path: Path,
    rows: list[dict],
    fieldnames: list[str] | None = None,
) -> None:
    names = fieldnames or (list(rows[0].keys()) if rows else [])
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=names, extrasaction="ignore")
        if names:
            writer.writeheader()
        if rows:
            writer.writerows(rows)
