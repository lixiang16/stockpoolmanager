"""解析 config.yaml 的 select 节（及关联路径）。"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

# 与 naming.LEVEL_ORDER 保持一致（避免循环导入）
_LEVEL_ORDER = ("pool", "strategy", "observe", "trade")


@dataclass(frozen=True)
class UniverseDef:
    name: str
    block_code: str


@dataclass(frozen=True)
class FormulaDef:
    name: str
    block_code: str
    arg: str = ""
    level_key: str = "pool"


@dataclass
class FormulasByLevel:
    pool: list[FormulaDef] = field(default_factory=list)
    strategy: list[FormulaDef] = field(default_factory=list)
    observe: list[FormulaDef] = field(default_factory=list)
    trade: list[FormulaDef] = field(default_factory=list)


@dataclass
class SelectConfig:
    """选股运行配置。"""

    universes: list[UniverseDef]
    formulas: FormulasByLevel
    kline_count: int = 120
    output_subdir: str = "select"
    export_dir: Path = Path("output")
    blocknew_dir: Path | None = None
    install_dir: Path | None = None
    name_file: Path | None = None
    dayline_file: Path | None = None
    config_path: Path | None = None

    @property
    def select_output_dir(self) -> Path:
        return self.export_dir / self.output_subdir


def default_config_path() -> Path:
    return Path.cwd() / "config.yaml"


def _parse_formula_item(item: Any, level_key: str) -> FormulaDef:
    if not isinstance(item, dict):
        raise ValueError(f"formulas.{level_key} 每一项须为映射")
    name = str(item.get("name", "")).strip()
    block_code = str(item.get("block_code", "")).strip()
    arg = str(item.get("arg", "") if item.get("arg") is not None else "")
    if not name:
        raise ValueError(f"formulas.{level_key} 缺少 name")
    if not block_code:
        raise ValueError(f"formulas.{level_key}「{name}」缺少 block_code")
    return FormulaDef(name=name, block_code=block_code, arg=arg, level_key=level_key)


def load_select_config(path: Path | str | None = None) -> SelectConfig:
    cfg_path = Path(path) if path else default_config_path()
    if not cfg_path.is_file():
        raise FileNotFoundError(f"找不到配置文件：{cfg_path}")

    with cfg_path.open("r", encoding="utf-8") as f:
        raw: dict[str, Any] = yaml.safe_load(f) or {}

    select = raw.get("select")
    if not isinstance(select, dict):
        raise ValueError("config.yaml 缺少 select 节（条件选股配置）")

    universes_raw = select.get("universes") or []
    if not universes_raw:
        raise ValueError("select.universes 不能为空")
    universes: list[UniverseDef] = []
    for item in universes_raw:
        if not isinstance(item, dict):
            raise ValueError("select.universes 每一项须为映射")
        name = str(item.get("name", "")).strip()
        block_code = str(item.get("block_code", "")).strip()
        if not name or not block_code:
            raise ValueError("select.universes 每一项需要 name 与 block_code")
        universes.append(UniverseDef(name=name, block_code=block_code))

    formulas_raw = select.get("formulas") or {}
    if not isinstance(formulas_raw, dict):
        raise ValueError("select.formulas 须为映射")

    formulas = FormulasByLevel()
    total = 0
    for key in _LEVEL_ORDER:
        items = formulas_raw.get(key) or []
        parsed = [_parse_formula_item(it, key) for it in items]
        setattr(formulas, key, parsed)
        total += len(parsed)
    if total == 0:
        raise ValueError("select.formulas 下至少配置一个公式")

    kline_count = int(select.get("kline_count") or 120)
    if kline_count <= 0:
        raise ValueError("select.kline_count 须为正整数")
    output_subdir = str(select.get("output_subdir") or "select").strip() or "select"

    export = raw.get("export") or {}
    export_dir = Path(str(export.get("dir") or "output"))
    if not export_dir.is_absolute():
        export_dir = (cfg_path.parent / export_dir).resolve()

    tdx = raw.get("tdx") or {}
    blocknew_raw = tdx.get("blocknew_dir")
    blocknew_dir = Path(str(blocknew_raw)).expanduser() if blocknew_raw else None
    install_raw = tdx.get("install_dir")
    install_dir = Path(str(install_raw)).expanduser() if install_raw else None

    name_raw = tdx.get("name_file")
    name_file: Path | None = None
    if name_raw is not None and str(name_raw).strip():
        name_file = Path(str(name_raw)).expanduser()

    day_raw = tdx.get("dayline_file")
    dayline_file: Path | None = None
    if day_raw is not None and str(day_raw).strip():
        dayline_file = Path(str(day_raw)).expanduser()

    return SelectConfig(
        universes=universes,
        formulas=formulas,
        kline_count=kline_count,
        output_subdir=output_subdir,
        export_dir=export_dir,
        blocknew_dir=blocknew_dir,
        install_dir=install_dir,
        name_file=name_file,
        dayline_file=dayline_file,
        config_path=cfg_path.resolve(),
    )
