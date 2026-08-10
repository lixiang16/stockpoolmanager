"""条件选股公式结果解析与 TQ 调用封装（仅数据侧，无交易）。"""

from __future__ import annotations

from datetime import date
from typing import Any

# 返回结构中非股票键
_SKIP_KEYS = frozenset({"ErrorId", "Error", "error", "errorid", "Msg", "msg"})


def is_selected_value(value: Any) -> bool:
    """判断最新一根是否入选（1 / '1' / True）。"""
    if value is None:
        return False
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value == 1
    s = str(value).strip()
    if not s:
        return False
    try:
        return float(s) == 1.0
    except ValueError:
        return s == "1"


def latest_bar_selected(payload: Any) -> bool:
    """单票结果：任一输出序列最新一根为 1 则入选。"""
    if not isinstance(payload, dict):
        return False
    # 扁平多序列：任一最新为 1 即可
    data = payload.get("Data")
    candidates: list[list[Any]] = []
    if isinstance(data, dict):
        for v in data.values():
            if isinstance(v, list):
                candidates.append(v)
    for k, v in payload.items():
        if k in _SKIP_KEYS or k == "Data":
            continue
        if isinstance(v, list):
            candidates.append(v)
    if not candidates:
        return False
    for series in candidates:
        if not series:
            continue
        if is_selected_value(series[-1]):
            return True
    return False


def extract_hits(mul_result: Any) -> list[str]:
    """从 formula_process_mul_xg 返回值提取入选 TQ 代码列表（保序去重）。"""
    if not isinstance(mul_result, dict):
        return []
    hits: list[str] = []
    seen: set[str] = set()
    for key, payload in mul_result.items():
        if key in _SKIP_KEYS:
            continue
        if not isinstance(key, str) or not key.strip():
            continue
        if not latest_bar_selected(payload):
            continue
        code = key.strip().upper()
        if code not in seen:
            seen.add(code)
            hits.append(code)
    return hits


def format_default_arg_from_info(info: Any) -> str:
    """从 ``formula_get_info`` 的 Para.Default 拼出 ``arg1,arg2``。"""
    if not isinstance(info, dict):
        return ""
    paras = info.get("Para") or []
    if not isinstance(paras, list) or not paras:
        return ""
    parts: list[str] = []
    for p in paras:
        if not isinstance(p, dict):
            continue
        s = str(p.get("Default", "")).strip()
        if s.endswith(".0000"):
            s = s[:-5]
        elif "." in s:
            s = s.rstrip("0").rstrip(".")
        parts.append(s)
    return ",".join(parts)


def resolve_formula_arg(tq: Any, *, formula_name: str, formula_arg: str) -> tuple[str, str]:
    """解析实际调用参数。

    返回 ``(实际 arg, 来源说明)``：
    - 配置 ``arg`` 非空 → 用配置，来源 ``配置``
    - 否则 → ``formula_get_info`` 默认参数，来源 ``公式默认``
    - 无参/失败 → ``""``，来源 ``无参`` / ``公式默认失败``
    """
    configured = (formula_arg or "").strip()
    if configured:
        return configured, "配置"
    getter = getattr(tq, "formula_get_info", None)
    if getter is None:
        return "", "公式默认失败"
    try:
        info = getter(formula_type=1, formula_code=formula_name)
    except Exception:
        return "", "公式默认失败"
    default_arg = format_default_arg_from_info(info)
    if default_arg:
        return default_arg, "公式默认"
    return "", "无参"


def run_mul_xg(
    tq: Any,
    *,
    formula_name: str,
    formula_arg: str,
    stock_list: list[str],
    count: int,
    as_of: date | None = None,
) -> tuple[Any, str, str]:
    """调用批量条件选股。

    返回 ``(原始结果, 实际arg, 参数来源)``。
    ``arg`` 为空时默认取条件选股公式在通达信中的默认参数。

    - ``as_of is None``：取最新 ``count`` 根（当前默认）。
    - ``as_of`` 有值：用当前公式，截取到该交易日（``count=0`` + start/end），
      入选仍看返回序列最后一根（应为 as_of 日）。
    """
    if not stock_list:
        return {}, "", "无股票"
    fn = getattr(tq, "formula_process_mul_xg", None)
    if fn is None:
        raise RuntimeError("tqcenter 缺少 formula_process_mul_xg")
    arg, arg_source = resolve_formula_arg(
        tq, formula_name=formula_name, formula_arg=formula_arg
    )

    kwargs: dict[str, Any] = {
        "formula_name": formula_name,
        "formula_arg": arg,
        "return_count": 1,
        "return_date": False,
        "stock_list": list(stock_list),
        "stock_period": "1d",
        "dividend_type": 1,
    }
    if as_of is None:
        kwargs["count"] = int(count)
    else:
        # 与 end_time 互斥：count 须为 0；向前多取日历日以覆盖足够交易日
        from datetime import timedelta

        end = as_of.strftime("%Y%m%d")
        start = (as_of - timedelta(days=max(int(count) * 3, 120))).strftime("%Y%m%d")
        kwargs["count"] = 0
        kwargs["start_time"] = start
        kwargs["end_time"] = end

    result = fn(**kwargs)
    return result, arg, arg_source
