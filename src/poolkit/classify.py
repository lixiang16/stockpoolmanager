"""按 {层级}_{名称} 严格分桶。"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

from poolkit.config import AppConfig, LevelDef
from poolkit.tdx_block import BlockMeta, StockCode


@dataclass
class ClassifiedBlock:
    full_name: str
    short_name: str
    level: LevelDef
    block_id: str
    stocks: list[StockCode]
    data_date: date | None = None


@dataclass
class ClassifyResult:
    accepted: list[ClassifiedBlock] = field(default_factory=list)
    skipped: list[tuple[BlockMeta, str]] = field(default_factory=list)


def classify_blocks(
    blocks: list[tuple[BlockMeta, list[StockCode], date | None]]
    | list[tuple[BlockMeta, list[StockCode]]],
    cfg: AppConfig,
) -> ClassifyResult:
    labels = sorted(cfg.level_by_label().keys(), key=len, reverse=True)
    result = ClassifyResult()

    for item in blocks:
        if len(item) == 3:
            meta, stocks, data_date = item  # type: ignore[misc]
        else:
            meta, stocks = item  # type: ignore[misc]
            data_date = None
        matched: LevelDef | None = None
        short_name = ""
        for label in labels:
            prefix = f"{label}_"
            if meta.name.startswith(prefix):
                rest = meta.name[len(prefix) :].strip()
                if not rest:
                    result.skipped.append(
                        (meta, f"名称只有层级前缀「{prefix}」，缺少具体名称")
                    )
                    matched = None
                    break
                matched = cfg.level_by_label()[label]
                short_name = rest
                break

        if matched is None:
            if not any(m.block_id == meta.block_id for m, _ in result.skipped):
                expect = " / ".join(f"{lb}_名称" for lb in cfg.level_by_label())
                result.skipped.append(
                    (meta, f"不符合命名规范（期望：{expect}）")
                )
            continue

        result.accepted.append(
            ClassifiedBlock(
                full_name=meta.name,
                short_name=short_name,
                level=matched,
                block_id=meta.block_id,
                stocks=stocks,
                data_date=data_date,
            )
        )
    return result
