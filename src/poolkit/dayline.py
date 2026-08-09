"""从通达信日线文件读取最新行情交易日。"""

from __future__ import annotations

import struct
from datetime import date
from pathlib import Path

DAY_RECORD_SIZE = 32
DEFAULT_DAYLINE_REL = Path("vipdoc") / "sz" / "lday" / "sz000001.day"


def resolve_tdx_root(blocknew_dir: Path | str) -> Path | None:
    """上溯查找含 vipdoc 的通达信根目录。"""
    current = Path(blocknew_dir).expanduser().resolve()
    for candidate in (current, *current.parents):
        if (candidate / "vipdoc").is_dir():
            return candidate
    return None


def resolve_dayline_file(
    blocknew_dir: Path | str,
    dayline_file: Path | str | None = None,
) -> Path | None:
    if dayline_file is not None and str(dayline_file).strip():
        return Path(str(dayline_file)).expanduser()
    root = resolve_tdx_root(blocknew_dir)
    if root is None:
        return None
    return root / DEFAULT_DAYLINE_REL


def read_last_trade_date(path: Path | str) -> date:
    """读取 .day 最后一根 K 线日期（YYYYMMDD → date）。"""
    p = Path(path)
    raw = p.read_bytes()
    if len(raw) < DAY_RECORD_SIZE:
        raise ValueError(f"日线文件过短或为空：{p}")
    n = len(raw) // DAY_RECORD_SIZE
    ymd = struct.unpack_from("<I", raw, (n - 1) * DAY_RECORD_SIZE)[0]
    year, month, day = ymd // 10000, (ymd // 100) % 100, ymd % 100
    return date(year, month, day)
