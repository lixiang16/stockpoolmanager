"""备用通达信：全量导出自定义板块 TXT（导入用）+ 汇总/明细 Excel。"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from openpyxl import Workbook

from poolkit.dayline import read_last_trade_date, resolve_dayline_file
from poolkit.export import safe_path_name
from poolkit.names import load_stock_names, resolve_name_file
from poolkit.tdx_block import load_blocks

SUMMARY_HEADERS = ["板块名称", "板块ID", "成分数量", "行情日期"]
DETAIL_HEADERS = ["板块名称", "板块ID", "股票代码", "股票名称", "行情日期"]


@dataclass
class BlockExportResult:
    output_dir: Path
    blocks_dir: Path
    summary_xlsx: Path
    trade_date: date | None
    block_count: int
    stock_row_count: int
    detail_txts: list[Path] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def export_all_blocks(
    blocknew_dir: Path | str,
    out_dir: Path | str,
    *,
    name_file: Path | str | None = None,
    dayline_file: Path | str | None = None,
) -> BlockExportResult:
    """只读解析 ``blocknew``，写出每个板块 TXT 与含汇总/明细的 xlsx。"""
    root = Path(blocknew_dir).expanduser()
    if not root.is_dir():
        raise FileNotFoundError(f"通达信板块目录不存在：{root}")

    output = Path(out_dir).expanduser()
    blocks_dir = output / "板块"
    blocks_dir.mkdir(parents=True, exist_ok=True)

    warnings: list[str] = []
    name_map: dict[str, str] = {}
    name_path = resolve_name_file(root, name_file)
    if name_path is None:
        warnings.append("无法推导股票名称文件（未找到 T0002/hq_cache）")
    elif not name_path.is_file():
        warnings.append(f"股票名称文件不存在：{name_path}")
    else:
        try:
            name_map = load_stock_names(name_path)
        except OSError as exc:
            warnings.append(f"读取股票名称失败：{name_path}（{exc}）")

    trade_date: date | None = None
    dayline_path = resolve_dayline_file(root, dayline_file)
    if dayline_path is None:
        warnings.append("无法推导日线文件（未找到 vipdoc）")
    elif not dayline_path.is_file():
        warnings.append(f"日线文件不存在：{dayline_path}")
    else:
        try:
            trade_date = read_last_trade_date(dayline_path)
        except (OSError, ValueError) as exc:
            warnings.append(f"读取行情日期失败：{dayline_path}（{exc}）")

    trade_date_str = trade_date.isoformat() if trade_date else "unknown"
    if trade_date is None:
        warnings.append("未能读取日线行情日期，文件名使用 unknown")

    loaded = load_blocks(root)
    missing_names = 0
    detail_txts: list[Path] = []
    summary_rows: list[dict[str, str]] = []
    detail_rows: list[dict[str, str]] = []
    stock_row_count = 0
    used_names: dict[str, int] = {}

    for meta, stocks, _mtime in loaded:
        safe = safe_path_name(meta.name)
        key = safe.lower()
        if key in used_names:
            safe = f"{safe}_{safe_path_name(meta.block_id)}"
        used_names[key] = used_names.get(key, 0) + 1

        date_cell = trade_date_str if trade_date else ""
        for s in stocks:
            name = name_map.get(s.code, "")
            if not name:
                missing_names += 1
            detail_rows.append(
                {
                    "板块名称": meta.name,
                    "板块ID": meta.block_id,
                    "股票代码": s.code,
                    "股票名称": name,
                    "行情日期": date_cell,
                }
            )

        txt_path = blocks_dir / f"{safe}_{trade_date_str}.txt"
        body = "\r\n".join(s.code for s in stocks)
        if stocks:
            body += "\r\n"
        txt_path.write_bytes(body.encode("utf-8"))
        detail_txts.append(txt_path)
        stock_row_count += len(stocks)
        summary_rows.append(
            {
                "板块名称": meta.name,
                "板块ID": meta.block_id,
                "成分数量": str(len(stocks)),
                "行情日期": date_cell,
            }
        )

    if missing_names and name_map:
        warnings.append(f"无股票名称：{missing_names} 只（TXT 仍写出代码；Excel 名称列留空）")

    summary_xlsx = output / f"板块汇总_{trade_date_str}.xlsx"
    _write_workbook(summary_xlsx, summary_rows, detail_rows)

    return BlockExportResult(
        output_dir=output,
        blocks_dir=blocks_dir,
        summary_xlsx=summary_xlsx,
        trade_date=trade_date,
        block_count=len(loaded),
        stock_row_count=stock_row_count,
        detail_txts=detail_txts,
        warnings=warnings,
    )


def _autosize(ws, headers: list[str]) -> None:
    for idx, header in enumerate(headers, start=1):
        letter = chr(64 + idx) if idx <= 26 else "A"
        ws.column_dimensions[letter].width = max(12, len(header) + 4)


def _write_workbook(
    path: Path,
    summary_rows: list[dict[str, str]],
    detail_rows: list[dict[str, str]],
) -> None:
    wb = Workbook()
    ws_sum = wb.active
    ws_sum.title = "板块汇总"
    ws_sum.append(SUMMARY_HEADERS)
    for row in summary_rows:
        ws_sum.append([row.get(h, "") for h in SUMMARY_HEADERS])
    _autosize(ws_sum, SUMMARY_HEADERS)

    ws_det = wb.create_sheet("股票明细")
    ws_det.append(DETAIL_HEADERS)
    for row in detail_rows:
        ws_det.append([row.get(h, "") for h in DETAIL_HEADERS])
    _autosize(ws_det, DETAIL_HEADERS)

    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
