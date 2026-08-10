"""行情日期解析（不依赖 TQ 连接）。"""

from __future__ import annotations

from datetime import date, datetime

import pandas as pd

from tdxselect.trade_date import trade_date_from_market_data


def test_trade_date_from_close_index() -> None:
    raw = {
        "Close": pd.DataFrame(
            {"000001.SZ": [11.29]},
            index=pd.DatetimeIndex(["2026-08-10"]),
        )
    }
    assert trade_date_from_market_data(raw) == date(2026, 8, 10)


def test_trade_date_from_close_index_datetime() -> None:
    raw = {
        "Close": pd.DataFrame(
            {"000001.SZ": [11.0]},
            index=[datetime(2026, 8, 10, 15, 0, 0)],
        )
    }
    assert trade_date_from_market_data(raw) == date(2026, 8, 10)


def test_trade_date_empty() -> None:
    assert trade_date_from_market_data(None) is None
    assert trade_date_from_market_data({}) is None
