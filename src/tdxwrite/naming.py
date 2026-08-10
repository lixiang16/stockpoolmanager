"""与 poolkit 共用的命名约定（不依赖 TQ）。"""

from __future__ import annotations

DEFAULT_LEVEL_LABELS = ("票池", "策略", "观测", "买卖")


def naming_hint(block_name: str, labels: tuple[str, ...] = DEFAULT_LEVEL_LABELS) -> str | None:
    """若显示名不符合 ``层级_名称``，返回提示文案。"""
    name = block_name.strip()
    for label in labels:
        prefix = f"{label}_"
        if name.startswith(prefix) and name[len(prefix) :].strip():
            return None
    expect = " / ".join(f"{lb}_名称" for lb in labels)
    return f"显示名「{block_name}」不符合票池整理命名（期望：{expect}），导出时可能被跳过"
