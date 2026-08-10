"""选股层级命名：客户端显示名 = {层级}_{名称}。"""

from __future__ import annotations

from tdxselect.config import FormulaDef, FormulasByLevel

# 与 docs/板块约定.md 对齐；观测为选股任务新增层级
LEVEL_LABELS: dict[str, str] = {
    "pool": "票池",
    "strategy": "策略",
    "observe": "观测",
    "trade": "买卖",
}

# S 模式下遍历公式的固定顺序
LEVEL_ORDER: tuple[str, ...] = ("pool", "strategy", "observe", "trade")


def level_label(level_key: str) -> str:
    key = level_key.strip()
    if key not in LEVEL_LABELS:
        raise ValueError(f"未知层级键：{level_key!r}（期望：{', '.join(LEVEL_ORDER)}）")
    return LEVEL_LABELS[key]


def block_display_name(level_key: str, formula_name: str) -> str:
    """客户端板块显示名，不含选股范围前缀。"""
    name = formula_name.strip()
    if not name:
        raise ValueError("公式名称不能为空")
    return f"{level_label(level_key)}_{name}"


def iter_formulas(formulas: FormulasByLevel) -> list[FormulaDef]:
    """按层级顺序展开全部已配公式。"""
    out: list[FormulaDef] = []
    for key in LEVEL_ORDER:
        out.extend(getattr(formulas, key))
    return out
