"""历史模式：仅本地，强制不写通达信。"""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Any

from tdxselect.config import FormulaDef, FormulasByLevel, SelectConfig, UniverseDef
from tdxselect import service as service_mod
from tdxselect.service import run_select
from tdxselect.universe import UniverseLoadResult
from tdxwrite.adapter import WriteResult


def _cfg(tmp_path: Path) -> SelectConfig:
    return SelectConfig(
        config_path=tmp_path / "config.yaml",
        blocknew_dir=None,
        name_file=None,
        dayline_file=None,
        install_dir=None,
        export_dir=tmp_path,
        output_subdir="select",
        universes=[UniverseDef(name="选择范围", block_code="XZFW")],
        formulas=FormulasByLevel(
            pool=[
                FormulaDef(
                    name="MACD绿转红",
                    arg="",
                    block_code="PC_MACDLZH",
                    level_key="pool",
                )
            ],
        ),
        kline_count=120,
    )


class _PatchStack:
    def __init__(self) -> None:
        self._orig: list[tuple[Any, str, Any]] = []

    def set(self, obj: Any, name: str, value: Any) -> None:
        self._orig.append((obj, name, getattr(obj, name)))
        setattr(obj, name, value)

    def restore(self) -> None:
        for obj, name, value in reversed(self._orig):
            setattr(obj, name, value)


def test_historical_forces_local_only_even_without_dry_run(tmp_path: Path) -> None:
    cfg = _cfg(tmp_path)
    uni = UniverseLoadResult(
        name="选择范围",
        block_code="XZFW",
        stocks=["000001.SZ"],
        source="tq",
        status="已使用",
        reason="",
    )
    write_calls: list[dict] = []
    stack = _PatchStack()

    def _fake_write(**kwargs: Any) -> tuple[WriteResult, list[str]]:
        write_calls.append(kwargs)
        return WriteResult(ok=True, message="ok"), []

    def _fake_mul(*_a: Any, **_k: Any) -> tuple[dict, str, str]:
        return {"000001.SZ": {"X": [0, 1]}}, "120,0.5", "配置"

    try:
        stack.set(service_mod, "load_select_config", lambda *_a, **_k: cfg)
        stack.set(service_mod, "_open_tq", lambda *_a, **_k: (object(), None))
        stack.set(
            service_mod,
            "resolve_select_trade_date",
            lambda *_a, **_k: (date(2026, 8, 10), "mock-latest", []),
        )
        stack.set(service_mod, "load_universe", lambda **_k: uni)
        stack.set(service_mod, "run_mul_xg", _fake_mul)
        stack.set(service_mod, "write_block", _fake_write)
        stack.set(service_mod, "_load_names", lambda *_a, **_k: {})
        stack.set(service_mod, "_close_tq", lambda *_a, **_k: None)

        result = run_select(
            tmp_path / "config.yaml",
            dry_run=False,
            trade_date=date(2026, 8, 7),
        )
    finally:
        stack.restore()

    assert result.ok
    assert result.historical is True
    assert result.client_write_enabled is False
    assert write_calls == []
    assert result.write_ok == 0
    assert result.write_skip >= 1
    summary = (tmp_path / "select" / "选股汇总_2026-08-07.csv").read_text(
        encoding="utf-8-sig"
    )
    assert "跳过(历史仅本地)" in summary


def test_future_as_of_skips_select_and_write(tmp_path: Path) -> None:
    cfg = _cfg(tmp_path)
    write_calls: list[dict] = []
    load_calls: list[int] = []
    mul_calls: list[int] = []
    stack = _PatchStack()

    def _fake_write(**kwargs: Any) -> tuple[WriteResult, list[str]]:
        write_calls.append(kwargs)
        return WriteResult(ok=True, message="ok"), []

    def _fake_load(**_k: Any) -> UniverseLoadResult:
        load_calls.append(1)
        raise AssertionError("不应加载选股范围")

    def _fake_mul(*_a: Any, **_k: Any) -> tuple[dict, str, str]:
        mul_calls.append(1)
        raise AssertionError("不应执行公式")

    try:
        stack.set(service_mod, "load_select_config", lambda *_a, **_k: cfg)
        stack.set(service_mod, "_open_tq", lambda *_a, **_k: (object(), None))
        stack.set(
            service_mod,
            "resolve_select_trade_date",
            lambda *_a, **_k: (date(2026, 8, 10), "mock-latest", []),
        )
        stack.set(service_mod, "load_universe", _fake_load)
        stack.set(service_mod, "run_mul_xg", _fake_mul)
        stack.set(service_mod, "write_block", _fake_write)
        stack.set(service_mod, "_load_names", lambda *_a, **_k: {})
        stack.set(service_mod, "_close_tq", lambda *_a, **_k: None)

        result = run_select(
            tmp_path / "config.yaml",
            dry_run=False,
            trade_date=date(2026, 8, 20),
        )
    finally:
        stack.restore()

    assert result.ok is False
    assert result.historical is True
    assert result.client_write_enabled is False
    assert write_calls == []
    assert load_calls == []
    assert mul_calls == []
    assert any("晚于最新行情日" in e for e in result.errors)
