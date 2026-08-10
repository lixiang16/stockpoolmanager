"""通达信安装路径与 tqcenter 定位。"""

from __future__ import annotations

import sys
from pathlib import Path


def resolve_install_dir(
    *,
    cli_dir: str | Path | None = None,
    config_path: Path | None = None,
    defaults: tuple[Path, ...] = (
        Path(r"E:/software/tdx"),
        Path(r"D:/new_tdx"),
        Path(r"C:/new_tdx"),
    ),
) -> Path | None:
    if cli_dir is not None and str(cli_dir).strip():
        return Path(str(cli_dir)).expanduser()

    cfg = config_path or (Path.cwd() / "config.yaml")
    if cfg.is_file():
        try:
            import yaml

            raw = yaml.safe_load(cfg.read_text(encoding="utf-8")) or {}
            tdx = raw.get("tdx") or {}
            if tdx.get("install_dir"):
                return Path(str(tdx["install_dir"])).expanduser()
            blocknew = Path(str(tdx.get("blocknew_dir") or "")).expanduser()
            if str(blocknew):
                for p in (blocknew, *blocknew.parents):
                    if (p / "TdxW.exe").is_file() or (p / "PYPlugins").is_dir():
                        return p
                    if p.name.upper() == "T0002":
                        return p.parent
        except Exception:
            pass

    for cand in defaults:
        if cand.is_dir():
            return cand
    return None


def find_tqcenter_dir(install_dir: Path) -> Path | None:
    user = install_dir / "PYPlugins" / "user"
    if (user / "tqcenter.py").is_file() or (user / "tqcenter").is_dir():
        return user
    for p in install_dir.rglob("tqcenter.py"):
        # 优先 user，其次任意
        if "PYPlugins" in p.parts:
            return p.parent
    return None


def inject_tqcenter(install_dir: Path) -> Path:
    tq_dir = find_tqcenter_dir(install_dir)
    if tq_dir is None:
        raise FileNotFoundError(
            "未找到 TdxQuant 插件目录 PYPlugins/user（tqcenter）。\n"
            f"已检查：{install_dir}\n"
            "请安装/启用支持 TQ 的通达信版本，并确认存在 PYPlugins\\user\\tqcenter.py\n"
            "文档：https://help.tdx.com.cn/quant/docs/markdown/mindoc-1cfsjkbf8f3is/"
        )
    path_str = str(tq_dir.resolve())
    if path_str not in sys.path:
        sys.path.insert(0, path_str)
    return tq_dir
