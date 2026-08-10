"""股票代码规范化（不依赖 TdxQuant）。"""

from __future__ import annotations


def normalize_stock_code(raw: str, *, infer_market: bool = True) -> tuple[str, str | None]:
    """规范化为 ``000001.SZ`` 形式。

    返回 ``(code, warning)``；无法解析则抛 ``ValueError``。
    """
    s = raw.strip().upper().replace("，", ",")
    if not s:
        raise ValueError("空股票代码")

    warning: str | None = None
    if "." in s:
        code, mkt = s.split(".", 1)
        if len(code) != 6 or not code.isdigit() or mkt not in {"SH", "SZ", "BJ"}:
            raise ValueError(f"无法解析股票代码：{raw!r}（请用 000001.SZ）")
        return f"{code}.{mkt}", None

    if len(s) == 8 and s[:2] in {"SH", "SZ", "BJ"} and s[2:].isdigit():
        return f"{s[2:]}.{s[:2]}", None

    if len(s) == 6 and s.isdigit():
        if not infer_market:
            raise ValueError(f"缺少市场后缀：{raw!r}（请用 000001.SZ）")
        mkt = "SH" if s.startswith(("5", "6", "9")) else "SZ"
        warning = f"{s} 未带市场后缀，按 {mkt} 推断为 {s}.{mkt}"
        return f"{s}.{mkt}", warning

    raise ValueError(f"无法解析股票代码：{raw!r}（请用 000001.SZ）")


def normalize_stock_list(
    items: list[str],
    *,
    infer_market: bool = True,
) -> tuple[list[str], list[str]]:
    """批量规范化；返回 ``(codes, warnings)``，去重保序。"""
    out: list[str] = []
    warnings: list[str] = []
    seen: set[str] = set()
    for item in items:
        for part in item.replace("，", ",").split(","):
            part = part.strip()
            if not part:
                continue
            code, warn = normalize_stock_code(part, infer_market=infer_market)
            if warn:
                warnings.append(warn)
            if code not in seen:
                seen.add(code)
                out.append(code)
    return out, warnings
