"""股票级注解：票池必填，策略/买卖可选；支持挂载。"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

from poolkit.classify import ClassifyResult
from poolkit.config import AppConfig
from poolkit.tdx_block import StockCode


@dataclass
class AnnotatedStock:
    market: str
    code: str
    symbol: str
    raw: str
    pools: list[str] = field(default_factory=list)
    strategies: list[str] = field(default_factory=list)
    trades: list[str] = field(default_factory=list)
    pools_with_mount: list[str] = field(default_factory=list)
    level_values: dict[str, list[str]] = field(default_factory=dict)
    data_date: date | None = None


@dataclass
class AnnotateResult:
    stocks: list[AnnotatedStock]
    orphan_no_pool: list[AnnotatedStock]
    block_rows: list[dict]
    warnings: list[str]


def _uniq_sorted(items: list[str]) -> list[str]:
    return sorted(set(items), key=lambda x: x)


def annotate_stocks(classified: ClassifyResult, cfg: AppConfig) -> AnnotateResult:
    by_key = cfg.level_by_key()
    pool_key = next(lv.key for lv in cfg.levels if lv.required)

    by_full = {b.full_name: b for b in classified.accepted}

    mount_map = {m.child: m.parent for m in cfg.mounts}
    warnings: list[str] = []
    for child, parent in mount_map.items():
        if child not in by_full:
            warnings.append(f"挂载 child 未找到板块：{child}")
        if parent not in by_full:
            warnings.append(f"挂载 parent 未找到板块：{parent}")

    bucket: dict[str, AnnotatedStock] = {}

    def ensure(stock: StockCode) -> AnnotatedStock:
        if stock.symbol not in bucket:
            bucket[stock.symbol] = AnnotatedStock(
                market=stock.market,
                code=stock.code,
                symbol=stock.symbol,
                raw=stock.raw,
                level_values={lv.key: [] for lv in cfg.levels},
            )
        return bucket[stock.symbol]

    block_rows: list[dict] = []
    for block in classified.accepted:
        for stock in block.stocks:
            ann = ensure(stock)
            ann.level_values.setdefault(block.level.key, []).append(block.full_name)

        date_str = block.data_date.isoformat() if block.data_date else ""
        block_rows.append(
            {
                "板块全名": block.full_name,
                "层级": block.level.label,
                "层级键": block.level.key,
                "短名称": block.short_name,
                "板块ID": block.block_id,
                "成分数量": len(block.stocks),
                "数据日期": date_str,
                "状态": "已采纳",
                "原因": "",
            }
        )

    for meta, reason in classified.skipped:
        block_rows.append(
            {
                "板块全名": meta.name,
                "层级": "",
                "层级键": "",
                "短名称": "",
                "板块ID": meta.block_id,
                "成分数量": "",
                "数据日期": "",
                "状态": "已跳过",
                "原因": reason,
            }
        )

    stocks_with_pool: list[AnnotatedStock] = []
    orphan_no_pool: list[AnnotatedStock] = []

    for ann in bucket.values():
        for key in list(ann.level_values.keys()):
            ann.level_values[key] = _uniq_sorted(ann.level_values[key])

        ann.pools = list(ann.level_values.get(pool_key, []))
        if "strategy" in by_key:
            ann.strategies = list(ann.level_values.get("strategy", []))
        if "trade" in by_key:
            ann.trades = list(ann.level_values.get("trade", []))

        mounted_pools = set(ann.pools)
        for level_key, names in ann.level_values.items():
            if level_key == pool_key:
                continue
            for full_name in names:
                parent = mount_map.get(full_name)
                if parent and parent in by_full and by_full[parent].level.key == pool_key:
                    mounted_pools.add(parent)
        ann.pools_with_mount = _uniq_sorted(list(mounted_pools))

        # 数据日期：所属票池（含挂载父票池）对应 .blk 日期的最大值
        dates: list[date] = []
        for pool_name in ann.pools_with_mount or ann.pools:
            block = by_full.get(pool_name)
            if block and block.data_date is not None:
                dates.append(block.data_date)
        ann.data_date = max(dates) if dates else None

        if ann.pools:
            stocks_with_pool.append(ann)
        else:
            orphan_no_pool.append(ann)

    stocks_with_pool.sort(key=lambda s: s.symbol)
    orphan_no_pool.sort(key=lambda s: s.symbol)
    block_rows.sort(key=lambda r: (r["状态"], r["层级"], r["板块全名"]))

    return AnnotateResult(
        stocks=stocks_with_pool,
        orphan_no_pool=orphan_no_pool,
        block_rows=block_rows,
        warnings=warnings,
    )
