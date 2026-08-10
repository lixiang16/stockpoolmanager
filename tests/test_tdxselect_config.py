"""tdxselect 配置解析与命名。"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from tdxselect.config import load_select_config
from tdxselect.naming import block_display_name, iter_formulas, level_label


def _write_cfg(tmp_path: Path, select: dict | None = None, *, with_observe: bool = True) -> Path:
    data = {
        "tdx": {
            "install_dir": "E:/software/tdx",
            "blocknew_dir": "E:/software/tdx/T0002/blocknew",
        },
        "levels": [
            {"key": "pool", "label": "票池", "required": True},
            {"key": "strategy", "label": "策略", "required": False},
        ],
        "export": {"dir": "output"},
        "select": select
        if select is not None
        else {
            "universes": [{"name": "选择范围", "block_code": "XZFW"}],
            "kline_count": 120,
            "output_subdir": "select",
            "formulas": {
                "pool": [
                    {"name": "MACD绿转红", "arg": "", "block_code": "PC_MACDLZH"},
                ],
                "strategy": [],
                "observe": [],
                "trade": [],
            },
        },
    }
    if with_observe:
        data["levels"].append({"key": "observe", "label": "观测", "required": False})
        data["levels"].append({"key": "trade", "label": "买卖", "required": False})
    path = tmp_path / "config.yaml"
    path.write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")
    return path


def test_load_select_config_defaults(tmp_path: Path) -> None:
    path = _write_cfg(tmp_path)
    cfg = load_select_config(path)
    assert cfg.kline_count == 120
    assert cfg.output_subdir == "select"
    assert len(cfg.universes) == 1
    assert cfg.universes[0].name == "选择范围"
    assert cfg.universes[0].block_code == "XZFW"
    assert len(cfg.formulas.pool) == 1
    assert cfg.formulas.pool[0].name == "MACD绿转红"
    assert cfg.formulas.pool[0].block_code == "PC_MACDLZH"
    assert cfg.export_dir.name == "output" or "output" in str(cfg.export_dir)
    assert cfg.select_output_dir.name == "select"


def test_load_select_config_missing_select(tmp_path: Path) -> None:
    path = _write_cfg(tmp_path, select=None)
    # 覆盖：写入不含 select 的配置
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    del raw["select"]
    path.write_text(yaml.safe_dump(raw, allow_unicode=True), encoding="utf-8")
    with pytest.raises(ValueError, match="select"):
        load_select_config(path)


def test_load_select_config_empty_universes(tmp_path: Path) -> None:
    path = _write_cfg(
        tmp_path,
        {
            "universes": [],
            "formulas": {"pool": [{"name": "A", "block_code": "PC_A"}]},
        },
    )
    with pytest.raises(ValueError, match="universes"):
        load_select_config(path)


def test_block_display_name_and_levels() -> None:
    assert level_label("pool") == "票池"
    assert level_label("observe") == "观测"
    assert block_display_name("pool", "MACD绿转红") == "票池_MACD绿转红"
    assert block_display_name("observe", "量能观察") == "观测_量能观察"


def test_iter_formulas_order(tmp_path: Path) -> None:
    path = _write_cfg(
        tmp_path,
        {
            "universes": [{"name": "U", "block_code": "U1"}],
            "formulas": {
                "pool": [{"name": "P1", "block_code": "PC_P1"}],
                "strategy": [{"name": "S1", "block_code": "PC_S1"}],
                "observe": [{"name": "O1", "block_code": "PC_O1"}],
                "trade": [{"name": "T1", "block_code": "PC_T1"}],
            },
        },
    )
    cfg = load_select_config(path)
    items = list(iter_formulas(cfg.formulas))
    assert [x.level_key for x in items] == ["pool", "strategy", "observe", "trade"]
    assert [x.name for x in items] == ["P1", "S1", "O1", "T1"]
