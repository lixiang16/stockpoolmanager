"""加载与校验用户配置。"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml


@dataclass(frozen=True)
class LevelDef:
    key: str
    label: str
    required: bool = False


@dataclass(frozen=True)
class MountDef:
    child: str
    parent: str


@dataclass
class AppConfig:
    blocknew_dir: Path
    levels: list[LevelDef]
    mounts: list[MountDef] = field(default_factory=list)
    export_dir: Path = Path("output")
    export_formats: list[str] = field(default_factory=lambda: ["csv", "json"])
    open_after_generate: bool = True
    multi_value_sep: str = "｜"
    name_file: Path | None = None
    dayline_file: Path | None = None
    config_path: Path | None = None

    def level_by_label(self) -> dict[str, LevelDef]:
        return {lv.label: lv for lv in self.levels}

    def level_by_key(self) -> dict[str, LevelDef]:
        return {lv.key: lv for lv in self.levels}

    def required_level(self) -> LevelDef | None:
        for lv in self.levels:
            if lv.required:
                return lv
        return None


def default_config_path() -> Path:
    return Path.cwd() / "config.yaml"


def load_config(path: Path | str | None = None) -> AppConfig:
    cfg_path = Path(path) if path else default_config_path()
    if not cfg_path.is_file():
        raise FileNotFoundError(f"找不到配置文件：{cfg_path}")

    with cfg_path.open("r", encoding="utf-8") as f:
        raw: dict[str, Any] = yaml.safe_load(f) or {}

    tdx = raw.get("tdx") or {}
    blocknew_dir = Path(str(tdx.get("blocknew_dir") or "")).expanduser()
    if not str(blocknew_dir):
        raise ValueError("config.yaml 缺少 tdx.blocknew_dir")

    name_raw = tdx.get("name_file")
    name_file: Path | None = None
    if name_raw is not None and str(name_raw).strip():
        name_file = Path(str(name_raw)).expanduser()

    day_raw = tdx.get("dayline_file")
    dayline_file: Path | None = None
    if day_raw is not None and str(day_raw).strip():
        dayline_file = Path(str(day_raw)).expanduser()

    levels_raw = raw.get("levels") or []
    if not levels_raw:
        raise ValueError("config.yaml 缺少 levels")

    levels: list[LevelDef] = []
    seen_keys: set[str] = set()
    seen_labels: set[str] = set()
    for item in levels_raw:
        key = str(item.get("key", "")).strip()
        label = str(item.get("label", "")).strip()
        required = bool(item.get("required", False))
        if not key or not label:
            raise ValueError("levels 每一项需要 key 与 label")
        if key in seen_keys:
            raise ValueError(f"levels.key 重复：{key}")
        if label in seen_labels:
            raise ValueError(f"levels.label 重复：{label}")
        seen_keys.add(key)
        seen_labels.add(label)
        levels.append(LevelDef(key=key, label=label, required=required))

    if sum(1 for lv in levels if lv.required) != 1:
        raise ValueError("levels 中必须恰好有一个 required: true（票池级）")

    mounts: list[MountDef] = []
    for item in raw.get("mounts") or []:
        child = str(item.get("child", "")).strip()
        parent = str(item.get("parent", "")).strip()
        if not child or not parent:
            raise ValueError("mounts 每一项需要 child 与 parent")
        mounts.append(MountDef(child=child, parent=parent))

    export = raw.get("export") or {}
    export_dir = Path(str(export.get("dir") or "output"))
    if not export_dir.is_absolute():
        export_dir = (cfg_path.parent / export_dir).resolve()

    formats = list(export.get("formats") or ["csv", "json"])
    formats = [str(x).lower() for x in formats]

    return AppConfig(
        blocknew_dir=blocknew_dir,
        levels=levels,
        mounts=mounts,
        export_dir=export_dir,
        export_formats=formats,
        open_after_generate=bool(export.get("open_after_generate", True)),
        multi_value_sep=str(export.get("multi_value_sep") or "｜"),
        name_file=name_file,
        dayline_file=dayline_file,
        config_path=cfg_path.resolve(),
    )


def save_config(cfg: AppConfig, path: Path | str | None = None) -> Path:
    """把当前配置写回 YAML（GUI 保存用）。"""
    cfg_path = Path(path) if path else (cfg.config_path or default_config_path())
    data = {
        "tdx": {
            "blocknew_dir": str(cfg.blocknew_dir).replace("\\", "/"),
            "name_file": (
                str(cfg.name_file).replace("\\", "/") if cfg.name_file else ""
            ),
            "dayline_file": (
                str(cfg.dayline_file).replace("\\", "/") if cfg.dayline_file else ""
            ),
        },
        "levels": [
            {"key": lv.key, "label": lv.label, "required": lv.required} for lv in cfg.levels
        ],
        "mounts": [{"child": m.child, "parent": m.parent} for m in cfg.mounts],
        "export": {
            "dir": "output" if cfg.export_dir.name == "output" else str(cfg.export_dir).replace("\\", "/"),
            "formats": cfg.export_formats,
            "open_after_generate": cfg.open_after_generate,
            "multi_value_sep": cfg.multi_value_sep,
        },
    }
    # 相对 output 时保持简洁
    if cfg.config_path and cfg.export_dir == (cfg.config_path.parent / "output").resolve():
        data["export"]["dir"] = "output"

    with cfg_path.open("w", encoding="utf-8") as f:
        yaml.safe_dump(data, f, allow_unicode=True, sort_keys=False)
    return cfg_path
