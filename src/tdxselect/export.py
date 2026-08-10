"""选股结果本地 CSV / 运行报告导出（字段与规格 §4 一字对齐）。"""

from __future__ import annotations

import csv
from datetime import date, datetime
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

from poolkit.export import safe_path_name

# 人读精简：市场/代码全称可由 TQ代码 拆出；板块全名={层级}_{公式名称}；范围见汇总/范围表
DETAIL_HEADERS: tuple[str, ...] = (
    "股票代码",
    "股票名称",
    "TQ代码",
    "层级",
    "公式名称",
    "板块ID",
    "行情日期",
)

SUMMARY_HEADERS: tuple[str, ...] = (
    "行情日期",
    "选股范围名称",
    "选股范围ID",
    "选股范围成分数",
    "层级",
    "公式名称",
    "板块ID",
    "入选数量",
    "本地文件",
    "客户端写入",
    "备注",
)

UNIVERSE_HEADERS: tuple[str, ...] = (
    "行情日期",
    "选股范围名称",
    "选股范围ID",
    "成分数量",
    "数据来源",
    "状态",
    "原因",
)

# 当日选股总表：一股一行，多归属用 multi_value_sep（默认｜）
# 「所属观测」= 配置层级 observe（口语可称监测）
STOCK_ROLLUP_HEADERS: tuple[str, ...] = (
    "股票代码",
    "股票名称",
    "TQ代码",
    "所属票池",
    "所属策略",
    "所属观测",
    "所属买卖",
    "行情日期",
)

_LEVEL_TO_ROLLUP_COL: dict[str, str] = {
    "pool": "所属票池",
    "strategy": "所属策略",
    "observe": "所属观测",
    "trade": "所属买卖",
}


def detail_relpath(level_label: str, formula_name: str, trade_date: date) -> Path:
    safe = safe_path_name(formula_name)
    return Path(safe_path_name(level_label)) / safe / f"{safe}_{trade_date.isoformat()}.csv"


def _write_csv(
    path: Path,
    headers: Sequence[str],
    rows: Iterable[Mapping[str, Any]],
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(headers), extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({h: row.get(h, "") for h in headers})


def write_detail_csv(path: Path, rows: Sequence[Mapping[str, Any]]) -> None:
    _write_csv(path, DETAIL_HEADERS, rows)


def write_summary_csv(path: Path, rows: Sequence[Mapping[str, Any]]) -> None:
    _write_csv(path, SUMMARY_HEADERS, rows)


def write_universe_csv(path: Path, rows: Sequence[Mapping[str, Any]]) -> None:
    _write_csv(path, UNIVERSE_HEADERS, rows)


def write_stock_rollup_csv(path: Path, rows: Sequence[Mapping[str, Any]]) -> None:
    _write_csv(path, STOCK_ROLLUP_HEADERS, rows)


def build_stock_rollup_rows(
    jobs: Sequence[Any],
    *,
    name_map: Mapping[str, str],
    trade_date: date,
    sep: str = "｜",
) -> list[dict[str, str]]:
    """按股票汇总当日入选归属（票池/策略/观测/买卖）。

    ``jobs`` 项需具备：``hits``、``formula_error``、``formula.level_key``、``formula.name``。
    """
    # tq_code -> level_key -> ordered unique formula names
    buckets: dict[str, dict[str, list[str]]] = {}
    for job in jobs:
        if getattr(job, "formula_error", ""):
            continue
        hits = getattr(job, "hits", None) or []
        if not hits:
            continue
        fdef = job.formula
        level_key = str(getattr(fdef, "level_key", "") or "")
        col = _LEVEL_TO_ROLLUP_COL.get(level_key)
        if col is None:
            continue
        fname = str(getattr(fdef, "name", "") or "").strip()
        if not fname:
            continue
        for tq_code in hits:
            code = str(tq_code).strip().upper()
            if not code:
                continue
            by_level = buckets.setdefault(code, {k: [] for k in _LEVEL_TO_ROLLUP_COL})
            names = by_level[level_key]
            if fname not in names:
                names.append(fname)

    rows: list[dict[str, str]] = []
    for tq_code in sorted(buckets.keys()):
        code, market, _full = split_tq_code(tq_code)
        by_level = buckets[tq_code]
        rows.append(
            {
                "股票代码": code,
                "股票名称": name_map.get(code, "") or "",
                "TQ代码": f"{code}.{market}" if market else tq_code,
                "所属票池": sep.join(by_level.get("pool") or []),
                "所属策略": sep.join(by_level.get("strategy") or []),
                "所属观测": sep.join(by_level.get("observe") or []),
                "所属买卖": sep.join(by_level.get("trade") or []),
                "行情日期": trade_date.isoformat(),
            }
        )
    return rows


def write_run_report(path: Path, lines: Sequence[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = "\n".join(lines).rstrip() + "\n"
    path.write_text(text, encoding="utf-8")


def split_tq_code(tq_code: str) -> tuple[str, str, str]:
    """``000001.SZ`` → (代码, 市场, 代码全称)。"""
    s = tq_code.strip().upper()
    if "." in s:
        code, mkt = s.split(".", 1)
        return code, mkt, f"{mkt}{code}"
    return s, "", s


def build_detail_row(
    *,
    tq_code: str,
    stock_name: str,
    level_label: str,
    formula_name: str,
    block_id: str,
    trade_date: date,
) -> dict[str, str]:
    code, market, _full = split_tq_code(tq_code)
    return {
        "股票代码": code,
        "股票名称": stock_name or "",
        "TQ代码": f"{code}.{market}" if market else tq_code,
        "层级": level_label,
        "公式名称": formula_name,
        "板块ID": block_id,
        "行情日期": trade_date.isoformat(),
    }


def format_report_header(
    *,
    started_at: datetime,
    ended_at: datetime,
    trade_date: date | None,
    trade_date_source: str,
    dry_run: bool,
    historical: bool = False,
) -> list[str]:
    if historical:
        mode = "历史回放（仅本地，不写通达信）"
    elif dry_run:
        mode = "dry-run（仅本地）"
    else:
        mode = "正式写入客户端"
    return [
        "条件选股运行报告",
        f"开始时间：{started_at.isoformat(sep=' ', timespec='seconds')}",
        f"结束时间：{ended_at.isoformat(sep=' ', timespec='seconds')}",
        f"行情日期：{trade_date.isoformat() if trade_date else 'unknown'}（{trade_date_source}）",
        f"模式：{mode}",
        "",
    ]
