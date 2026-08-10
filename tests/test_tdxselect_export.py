"""本地 CSV 表头与路径安全。"""

from __future__ import annotations

import csv
from datetime import date
from pathlib import Path

from poolkit.export import safe_path_name
from tdxselect.export import (
    DETAIL_HEADERS,
    STOCK_ROLLUP_HEADERS,
    SUMMARY_HEADERS,
    UNIVERSE_HEADERS,
    build_detail_row,
    build_stock_rollup_rows,
    detail_relpath,
    write_detail_csv,
    write_stock_rollup_csv,
    write_summary_csv,
    write_universe_csv,
)


def test_safe_path_name_reuse() -> None:
    assert safe_path_name("MACD绿转红") == "MACD绿转红"
    assert "_" in safe_path_name("a/b:c*d")


def test_detail_relpath() -> None:
    p = detail_relpath("票池", "MACD绿转红", date(2026, 8, 10))
    assert p == Path("票池") / "MACD绿转红" / "MACD绿转红_2026-08-10.csv"


def test_write_empty_detail_csv_headers(tmp_path: Path) -> None:
    out = tmp_path / "empty.csv"
    write_detail_csv(out, [])
    with out.open("r", encoding="utf-8", newline="") as f:
        rows = list(csv.reader(f))
    assert rows == [list(DETAIL_HEADERS)]


def test_write_detail_csv_one_row(tmp_path: Path) -> None:
    out = tmp_path / "one.csv"
    row = build_detail_row(
        tq_code="000001.SZ",
        stock_name="平安银行",
        level_label="票池",
        formula_name="MACD绿转红",
        block_id="PC_MACDLZH",
        trade_date=date(2026, 8, 10),
    )
    write_detail_csv(out, [row])
    with out.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        assert reader.fieldnames == list(DETAIL_HEADERS)
        data = list(reader)
    assert len(data) == 1
    assert data[0]["股票代码"] == "000001"
    assert data[0]["TQ代码"] == "000001.SZ"
    assert "市场" not in data[0]
    assert "板块全名" not in DETAIL_HEADERS


def test_write_summary_and_universe_headers(tmp_path: Path) -> None:
    s = tmp_path / "summary.csv"
    u = tmp_path / "universe.csv"
    write_summary_csv(s, [])
    write_universe_csv(u, [])
    with s.open("r", encoding="utf-8", newline="") as f:
        assert next(csv.reader(f)) == list(SUMMARY_HEADERS)
    with u.open("r", encoding="utf-8", newline="") as f:
        assert next(csv.reader(f)) == list(UNIVERSE_HEADERS)
    assert "层级键" not in SUMMARY_HEADERS
    assert "板块全名" not in SUMMARY_HEADERS


def test_stock_rollup_aggregates_levels(tmp_path: Path) -> None:
    class _F:
        def __init__(self, name: str, level_key: str) -> None:
            self.name = name
            self.level_key = level_key

    class _J:
        def __init__(self, formula: _F, hits: list[str], formula_error: str = "") -> None:
            self.formula = formula
            self.hits = hits
            self.formula_error = formula_error

    jobs = [
        _J(_F("MACD红1区", "pool"), ["000001.SZ", "600000.SH"]),
        _J(_F("MACD绿转红", "pool"), ["000001.SZ"]),
        _J(_F("某策略", "strategy"), ["000001.SZ"]),
        _J(_F("跳过", "pool"), ["000002.SZ"], formula_error="skip"),
    ]
    rows = build_stock_rollup_rows(
        jobs,
        name_map={"000001": "平安银行", "600000": "浦发银行"},
        trade_date=date(2026, 8, 10),
        sep="｜",
    )
    assert len(rows) == 2
    by_code = {r["股票代码"]: r for r in rows}
    assert by_code["000001"]["所属票池"] == "MACD红1区｜MACD绿转红"
    assert by_code["000001"]["所属策略"] == "某策略"
    assert by_code["000001"]["所属观测"] == ""
    assert by_code["000001"]["股票名称"] == "平安银行"
    assert by_code["000001"]["TQ代码"] == "000001.SZ"
    assert "市场" not in by_code["000001"]
    assert by_code["600000"]["所属票池"] == "MACD红1区"

    out = tmp_path / "rollup.csv"
    write_stock_rollup_csv(out, rows)
    with out.open("r", encoding="utf-8", newline="") as f:
        assert next(csv.reader(f)) == list(STOCK_ROLLUP_HEADERS)
