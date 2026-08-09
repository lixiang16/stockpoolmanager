"""双击入口的实际逻辑：避免 cmd 中文乱码，用窗口提示结果。"""

from __future__ import annotations

import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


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
        # 无 GUI 时退回 stderr
        print(f"{title}: {text}", file=sys.stderr)


def main() -> int:
    os_chdir = ROOT
    import os

    os.chdir(os_chdir)
    sys.path.insert(0, str(ROOT / "src"))

    log = ROOT / "output" / "last_run.log"
    log.parent.mkdir(parents=True, exist_ok=True)

    try:
        from poolkit.generate import generate_pools

        result = generate_pools(ROOT / "config.yaml", open_output=True)
        report = result.exported.report_path
        lines = [
            "票池生成完成。",
            f"行情日期：{result.exported.trade_date}",
            f"已采纳板块：{len(result.classified.accepted)}",
            f"已跳过板块：{len(result.classified.skipped)}",
            f"主表股票：{len(result.annotated.stocks)}",
            f"报告：{report}",
        ]
        text = "\n".join(lines)
        log.write_text(text + "\n", encoding="utf-8-sig")
        _msg("票池整理", text, error=False)
        return 0
    except PermissionError as exc:
        tip = (
            "无法写入输出文件（文件可能正被 Excel/WPS 打开）。\n"
            "请先关闭 output 下相关 CSV，再重新双击生成。\n\n"
            f"{exc}"
        )
        log.write_text(tip + "\n", encoding="utf-8-sig")
        _msg("票池整理 - 失败", tip, error=True)
        return 1
    except Exception as exc:
        detail = f"{exc}\n\n{traceback.format_exc()}"
        log.write_text(detail, encoding="utf-8-sig")
        _msg("票池整理 - 失败", str(exc) + f"\n\n详情见：{log}", error=True)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
