"""列出本机条件选股公式（TdxQuant formula_get_all）。

依赖 config.yaml 的 tdx.install_dir（或常见默认安装路径）；通达信须已登录。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output" / "条件选股公式列表.json"


def main() -> int:
    sys.path.insert(0, str(ROOT / "src"))
    from tdxwrite.paths import inject_tqcenter, resolve_install_dir

    install = resolve_install_dir(config_path=ROOT / "config.yaml")
    if install is None:
        print("[fail] 无法确定通达信安装目录（请配置 config.yaml → tdx.install_dir）")
        return 1
    try:
        inject_tqcenter(install)
        from tqcenter import tq  # type: ignore
    except Exception as exc:  # noqa: BLE001
        print(f"[fail] 加载 tqcenter 失败：{exc}")
        return 1

    tq.initialize(__file__)
    try:
        items = tq.formula_get_all(formula_type=1)
    finally:
        try:
            tq.close()
        except Exception:
            pass

    if items is None:
        print("[fail] formula_get_all 返回 None（客户端是否已登录？）")
        return 2

    user = [x for x in items if int(x.get("isSys", 1)) == 0]
    system = [x for x in items if int(x.get("isSys", 1)) != 0]

    OUT.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "formula_type": 1,
        "formula_type_name": "条件选股公式",
        "note": (
            "官方 formula_get_all 仅区分种类(0/1/2)与 isSys；"
            "不返回「其他类型」分组名。isSys=0 一般为用户自编。"
        ),
        "total": len(items),
        "user_isSys0_count": len(user),
        "system_isSys1_count": len(system),
        "user_isSys0": user,
        "system_isSys1": system,
        "all": items,
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"[ok] total={len(items)} user(isSys0)={len(user)} system={len(system)}")
    print(f"[ok] wrote {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
