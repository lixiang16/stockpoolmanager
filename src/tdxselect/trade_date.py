"""选股任务行情日期：优先 TQ 最新日 K，回退本地 vipdoc 日线。"""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

from poolkit.dayline import read_last_trade_date, resolve_dayline_file
from tdxselect.config import SelectConfig

# 用平安银行日 K 作全市场交易日锚点（与 poolkit 默认日线标的一致）
_REF_STOCK = "000001.SZ"


def _to_date(value: Any) -> date | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    s = str(value).strip()
    if not s:
        return None
    if len(s) >= 10 and s[4] == "-" and s[7] == "-":
        return date.fromisoformat(s[:10])
    digits = "".join(ch for ch in s if ch.isdigit())
    if len(digits) >= 8:
        ymd = digits[:8]
        return date(int(ymd[:4]), int(ymd[4:6]), int(ymd[6:8]))
    return None


def trade_date_from_market_data(raw: Any) -> date | None:
    """从 ``get_market_data`` 返回值解析最新行情日。"""
    if not isinstance(raw, dict) or not raw:
        return None
    close = raw.get("Close")
    if close is not None and hasattr(close, "index") and len(close.index) > 0:
        return _to_date(close.index[-1])
    for key in ("Date", "Time"):
        frame = raw.get(key)
        if frame is None or not hasattr(frame, "index"):
            continue
        if len(frame.index) > 0:
            # 有的版本 Date 在单元格而非 index
            try:
                cell = frame.iloc[-1, 0] if hasattr(frame, "iloc") else None
                d = _to_date(cell)
                if d is not None:
                    return d
            except Exception:
                pass
            return _to_date(frame.index[-1])
    return None


def resolve_trade_date_from_tq(tq: Any, *, ref_stock: str = _REF_STOCK) -> tuple[date | None, str]:
    """TQ ``get_market_data`` 最新一根日 K 的日期。"""
    fn = getattr(tq, "get_market_data", None)
    if fn is None:
        return None, "tqcenter 无 get_market_data"
    try:
        raw = fn(
            field_list=["Close"],
            stock_list=[ref_stock],
            period="1d",
            count=1,
            dividend_type="none",
            fill_data=True,
        )
    except Exception as exc:  # noqa: BLE001
        return None, f"TQ get_market_data 失败：{exc}"
    d = trade_date_from_market_data(raw)
    if d is None:
        return None, "TQ 日 K 未能解析行情日期"
    return d, f"TQ日K {ref_stock}"


def resolve_trade_date_from_dayline(cfg: SelectConfig) -> tuple[date | None, str]:
    """本地 vipdoc 日线最后一根（可能落后于客户端实时/盘后缓存）。"""
    if cfg.blocknew_dir is None:
        return None, "未配置 blocknew_dir，无法定位日线"
    day_path = resolve_dayline_file(cfg.blocknew_dir, cfg.dayline_file)
    if day_path is None or not day_path.is_file():
        return None, f"日线文件不可用：{day_path}"
    try:
        return read_last_trade_date(day_path), f"本地日线 {day_path}"
    except Exception as exc:  # noqa: BLE001
        return None, f"读取日线失败：{exc}"


def resolve_select_trade_date(
    cfg: SelectConfig,
    tq: Any | None,
) -> tuple[date, str, list[str]]:
    """选股行情日期：优先 TQ 最新交易日，回退本地日线，再回退今天。"""
    warnings: list[str] = []
    if tq is not None:
        d, src = resolve_trade_date_from_tq(tq)
        if d is not None:
            return d, src, warnings
        warnings.append(f"TQ 行情日期不可用，回退本地日线：{src}")
    d, src = resolve_trade_date_from_dayline(cfg)
    if d is not None:
        return d, src, warnings
    warnings.append(f"本地日线不可用，回退今天：{src}")
    return date.today(), "回退 today", warnings
