"""通达信 blocknew.cfg / *.blk 只读解析。"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

CFG_RECORD_SIZE = 120
CFG_NAME_SIZE = 50
CFG_ID_SIZE = 50
GBK = "gbk"

# 通达信市场码 → 交易所前缀
MARKET_MAP = {
    "0": "SZ",
    "1": "SH",
    "2": "BJ",
}


@dataclass(frozen=True)
class BlockMeta:
    name: str
    block_id: str


@dataclass(frozen=True)
class StockCode:
    market: str  # SZ / SH / BJ / UNK
    code: str  # 6 位
    symbol: str  # 如 SZ300142
    raw: str  # 原始 7 位


def parse_blocknew_cfg(cfg_path: Path | str) -> list[BlockMeta]:
    path = Path(cfg_path)
    data = path.read_bytes()
    if len(data) % CFG_RECORD_SIZE != 0:
        raise ValueError(
            f"blocknew.cfg 长度异常：{len(data)} 字节，应为 {CFG_RECORD_SIZE} 的整数倍"
        )

    blocks: list[BlockMeta] = []
    for offset in range(0, len(data), CFG_RECORD_SIZE):
        chunk = data[offset : offset + CFG_RECORD_SIZE]
        name = chunk[:CFG_NAME_SIZE].split(b"\x00", 1)[0].decode(GBK, errors="replace").strip()
        block_id = (
            chunk[CFG_NAME_SIZE : CFG_NAME_SIZE + CFG_ID_SIZE]
            .split(b"\x00", 1)[0]
            .decode(GBK, errors="replace")
            .strip()
        )
        if not name and not block_id:
            continue
        blocks.append(BlockMeta(name=name, block_id=block_id))
    return blocks


def parse_blk_file(blk_path: Path | str) -> list[StockCode]:
    path = Path(blk_path)
    if not path.is_file():
        return []
    text = path.read_bytes().decode("ascii", errors="ignore")
    stocks: list[StockCode] = []
    seen: set[str] = set()
    for line in text.splitlines():
        raw = line.strip()
        if not raw:
            continue
        if len(raw) != 7 or not raw.isdigit():
            continue
        if raw in seen:
            continue
        seen.add(raw)
        market_digit, code = raw[0], raw[1:]
        market = MARKET_MAP.get(market_digit, "UNK")
        symbol = f"{market}{code}" if market != "UNK" else raw
        stocks.append(StockCode(market=market, code=code, symbol=symbol, raw=raw))
    return stocks


def blk_data_date(blk_path: Path | str) -> date | None:
    """取 .blk 最后修改日（本地时区，仅日期）。文件不存在则返回 None。"""
    path = Path(blk_path)
    if not path.is_file():
        return None
    return datetime.fromtimestamp(path.stat().st_mtime).date()


def load_blocks(
    blocknew_dir: Path | str,
) -> list[tuple[BlockMeta, list[StockCode], date | None]]:
    root = Path(blocknew_dir)
    cfg = root / "blocknew.cfg"
    if not cfg.is_file():
        raise FileNotFoundError(f"找不到 blocknew.cfg：{cfg}")

    result: list[tuple[BlockMeta, list[StockCode], date | None]] = []
    for meta in parse_blocknew_cfg(cfg):
        blk = root / f"{meta.block_id}.blk"
        stocks = parse_blk_file(blk) if blk.is_file() else []
        result.append((meta, stocks, blk_data_date(blk)))
    return result
