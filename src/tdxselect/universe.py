"""选股范围成分加载：优先 TQ 自定义板块，失败回退 blocknew。"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from poolkit.tdx_block import load_blocks
from tdxwrite.codes import normalize_stock_code

Source = Literal["tq", "blocknew", "失败"]
Status = Literal["已使用", "为空跳过", "读取失败"]


@dataclass
class UniverseLoadResult:
    name: str
    block_code: str
    stocks: list[str]  # TQ 格式 000001.SZ
    source: Source
    status: Status
    reason: str = ""

    @property
    def count(self) -> int:
        return len(self.stocks)


def _normalize_tq_list(raw: Any) -> list[str]:
    """把 TQ 返回的成分规范为 ``code.MKT`` 列表。"""
    if raw is None:
        return []
    items: list[Any]
    if isinstance(raw, list):
        items = raw
    elif isinstance(raw, dict):
        # 偶发 {code: ...} 或 Value 包裹
        if "Value" in raw and isinstance(raw["Value"], list):
            items = raw["Value"]
        else:
            items = list(raw.keys())
    else:
        return []

    out: list[str] = []
    seen: set[str] = set()
    for item in items:
        if item is None:
            continue
        if isinstance(item, dict):
            code = item.get("code") or item.get("stock_code") or item.get("Code")
            if code is None:
                continue
            raw_s = str(code)
        else:
            raw_s = str(item).strip()
        if not raw_s:
            continue
        try:
            code, _ = normalize_stock_code(raw_s, infer_market=True)
        except ValueError:
            continue
        if code not in seen:
            seen.add(code)
            out.append(code)
    return out


def load_universe_from_tq(tq: Any, block_code: str) -> list[str]:
    """``get_stock_list_in_sector(..., block_type=1)``。"""
    fn = getattr(tq, "get_stock_list_in_sector", None)
    if fn is None:
        raise RuntimeError("tqcenter 缺少 get_stock_list_in_sector")
    raw = fn(block_code=block_code, block_type=1)
    return _normalize_tq_list(raw)


def load_universe_from_blocknew(blocknew_dir: Path, block_code: str) -> list[str]:
    """从本地 ``{block_code}.blk`` 读取成分。"""
    root = Path(blocknew_dir)
    if not root.is_dir():
        raise FileNotFoundError(f"blocknew 目录不存在：{root}")

    code_u = block_code.strip().upper()
    for meta, stocks, _mtime in load_blocks(root):
        if meta.block_id.strip().upper() != code_u:
            continue
        out: list[str] = []
        seen: set[str] = set()
        for s in stocks:
            if s.market not in {"SZ", "SH", "BJ"}:
                continue
            tq_code = f"{s.code}.{s.market}"
            if tq_code not in seen:
                seen.add(tq_code)
                out.append(tq_code)
        return out
    raise FileNotFoundError(f"blocknew 中未找到板块 ID：{block_code}")


def load_universe(
    *,
    name: str,
    block_code: str,
    tq: Any | None,
    blocknew_dir: Path | None,
) -> UniverseLoadResult:
    """优先 TQ，失败则 blocknew；仍失败则 status=读取失败。"""
    errors: list[str] = []

    if tq is not None:
        try:
            stocks = load_universe_from_tq(tq, block_code)
            if stocks:
                return UniverseLoadResult(
                    name=name,
                    block_code=block_code,
                    stocks=stocks,
                    source="tq",
                    status="已使用",
                )
            # TQ 返回空：仍记 tq，由上层决定是否跳过
            return UniverseLoadResult(
                name=name,
                block_code=block_code,
                stocks=[],
                source="tq",
                status="为空跳过",
                reason="TQ 自定义板块成分为空",
            )
        except Exception as exc:  # noqa: BLE001
            errors.append(f"TQ：{exc}")

    if blocknew_dir is not None:
        try:
            stocks = load_universe_from_blocknew(blocknew_dir, block_code)
            if stocks:
                return UniverseLoadResult(
                    name=name,
                    block_code=block_code,
                    stocks=stocks,
                    source="blocknew",
                    status="已使用",
                    reason="；".join(errors) if errors else "",
                )
            return UniverseLoadResult(
                name=name,
                block_code=block_code,
                stocks=[],
                source="blocknew",
                status="为空跳过",
                reason="blocknew 成分为空"
                + (f"；此前：{'；'.join(errors)}" if errors else ""),
            )
        except Exception as exc:  # noqa: BLE001
            errors.append(f"blocknew：{exc}")

    return UniverseLoadResult(
        name=name,
        block_code=block_code,
        stocks=[],
        source="失败",
        status="读取失败",
        reason="；".join(errors) or "无法加载选股范围（TQ 与 blocknew 均不可用）",
    )
