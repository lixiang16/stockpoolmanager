"""双击入口：导出备用通达信（D:/TDX）自定义板块 → output/tdx_alt。"""

from __future__ import annotations

import os
import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# 本机第二套通达信；行情日优先用主盘 qtxd 日线（TDX 盘后常滞后）
DEFAULT_BLOCKNEW = Path(r"D:/TDX/T0002/blocknew")
DEFAULT_OUT = ROOT / "output" / "tdx_alt"
DEFAULT_DAYLINE = Path(r"D:/qtxd/vipdoc/sz/lday/sz000001.day")


def _msg(title: str, text: str, error: bool = False) -> None:
    try:
        import tkinter as tk
        from tkinter import messagebox

        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        if error:
            messagebox.showerror(title, text, parent=root)
        else:
            messagebox.showinfo(title, text, parent=root)
        root.destroy()
    except Exception:
        print(f"{title}: {text}", file=sys.stderr)


def main() -> int:
    os.chdir(ROOT)
    sys.path.insert(0, str(ROOT / "src"))

    log = ROOT / "output" / "tdx_alt" / "last_run.log"
    log.parent.mkdir(parents=True, exist_ok=True)

    dayline = DEFAULT_DAYLINE if DEFAULT_DAYLINE.is_file() else None

    try:
        from poolkit.export_blocks import export_all_blocks
        from poolkit.generate import open_folder

        result = export_all_blocks(
            DEFAULT_BLOCKNEW,
            DEFAULT_OUT,
            dayline_file=dayline,
        )
        lines = [
            "备用通达信板块导出完成。",
            f"来源：{DEFAULT_BLOCKNEW}",
            f"行情日期：{result.trade_date}",
            f"板块数：{result.block_count}",
            f"成分行合计：{result.stock_row_count}",
            f"TXT 目录：{result.blocks_dir}",
            f"Excel：{result.summary_xlsx}",
        ]
        if result.warnings:
            lines.append("警告：" + "；".join(result.warnings[:5]))
        text = "\n".join(lines)
        log.write_text(text + "\n", encoding="utf-8-sig")
        open_folder(result.output_dir)
        _msg("导出备用板块", text, error=False)
        return 0
    except PermissionError as exc:
        tip = (
            "无法写入输出文件（Excel/WPS 可能正打开汇总表）。\n"
            "请先关闭 output\\tdx_alt 下相关文件再重试。\n\n"
            f"{exc}"
        )
        log.write_text(tip + "\n", encoding="utf-8-sig")
        _msg("导出备用板块 - 失败", tip, error=True)
        return 1
    except Exception as exc:
        detail = f"{exc}\n\n{traceback.format_exc()}"
        log.write_text(detail, encoding="utf-8-sig")
        _msg("导出备用板块 - 失败", str(exc) + f"\n\n详情见：{log}", error=True)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
