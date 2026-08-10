"""入选判定解析（不依赖 TQ）。"""

from __future__ import annotations

from datetime import date

from tdxselect.formula import (
    extract_hits,
    format_default_arg_from_info,
    is_selected_value,
    latest_bar_selected,
    resolve_formula_arg,
    run_mul_xg,
)


def test_is_selected_value() -> None:
    assert is_selected_value("1") is True
    assert is_selected_value(1) is True
    assert is_selected_value(1.0) is True
    assert is_selected_value("0") is False
    assert is_selected_value(0) is False
    assert is_selected_value(None) is False
    assert is_selected_value("") is False


def test_latest_bar_selected_flat_series() -> None:
    assert latest_bar_selected({"SIG": ["0", "1"]}) is True
    assert latest_bar_selected({"SIG": ["0", "0"]}) is False
    assert latest_bar_selected({"SIG": []}) is False


def test_latest_bar_selected_nested_data() -> None:
    payload = {"Data": {"MACD绿转红": ["0", "1"]}}
    assert latest_bar_selected(payload) is True


def test_extract_hits_skips_error_id() -> None:
    result = {
        "ErrorId": "0",
        "000001.SZ": {"X": ["0", "1"]},
        "600000.SH": {"X": ["0", "0"]},
        "300001.SZ": {"Data": {"Y": [0, 1]}},
    }
    hits = extract_hits(result)
    assert hits == ["000001.SZ", "300001.SZ"]


def test_extract_hits_empty_or_invalid() -> None:
    assert extract_hits(None) == []
    assert extract_hits({}) == []
    assert extract_hits("bad") == []


def test_format_default_arg_from_info() -> None:
    info = {
        "ParaNum": 2,
        "Para": [
            {"ParaName": "统计天数", "Default": "120.0000"},
            {"ParaName": "T值", "Default": "0.5000"},
        ],
    }
    assert format_default_arg_from_info(info) == "120,0.5"


def test_resolve_formula_arg_prefers_config() -> None:
    class _Tq:
        def formula_get_info(self, **_kwargs):  # noqa: ANN003
            raise AssertionError("should not call when arg set")

    arg, src = resolve_formula_arg(_Tq(), formula_name="X", formula_arg="120,0.5")
    assert arg == "120,0.5"
    assert src == "配置"


def test_resolve_formula_arg_fills_defaults_when_empty() -> None:
    class _Tq:
        def formula_get_info(self, **_kwargs):  # noqa: ANN003
            return {
                "Para": [
                    {"Default": "120.0000"},
                    {"Default": "0.5000"},
                ]
            }

    arg, src = resolve_formula_arg(_Tq(), formula_name="MACD红1区", formula_arg="")
    assert arg == "120,0.5"
    assert src == "公式默认"


def test_resolve_formula_arg_no_params() -> None:
    class _Tq:
        def formula_get_info(self, **_kwargs):  # noqa: ANN003
            return {"ParaNum": 0, "Para": []}

    arg, src = resolve_formula_arg(_Tq(), formula_name="MACD绿转红", formula_arg="")
    assert arg == ""
    assert src == "无参"


def test_run_mul_xg_latest_uses_count() -> None:
    captured: dict = {}

    class _Tq:
        def formula_get_info(self, **_kwargs):  # noqa: ANN003
            return {"Para": []}

        def formula_process_mul_xg(self, **kwargs):  # noqa: ANN003
            captured.update(kwargs)
            return {}

    run_mul_xg(
        _Tq(),
        formula_name="X",
        formula_arg="",
        stock_list=["000001.SZ"],
        count=120,
        as_of=None,
    )
    assert captured["count"] == 120
    assert "start_time" not in captured
    assert "end_time" not in captured


def test_run_mul_xg_as_of_uses_date_window() -> None:
    captured: dict = {}

    class _Tq:
        def formula_get_info(self, **_kwargs):  # noqa: ANN003
            return {"Para": []}

        def formula_process_mul_xg(self, **kwargs):  # noqa: ANN003
            captured.update(kwargs)
            return {}

    as_of = date(2026, 8, 7)
    run_mul_xg(
        _Tq(),
        formula_name="X",
        formula_arg="120,0.5",
        stock_list=["000001.SZ"],
        count=120,
        as_of=as_of,
    )
    assert captured["count"] == 0
    assert captured["end_time"] == "20260807"
    assert captured["start_time"] < captured["end_time"]
    assert captured["formula_arg"] == "120,0.5"
