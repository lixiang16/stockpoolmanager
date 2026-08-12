"""bat 入口：条件选股。

最新行情默认覆盖写通达信板块；仅本地时加 --dry-run。
历史回放：加 --trade-date YYYY-MM-DD（仅本地，绝不写客户端）。
兼容：仍接受 --write（与默认写入相同，可省略）。
"""

from __future__ import annotations

import os
import sys
import traceback
from datetime import date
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
        print(f"{title}: {text}", file=sys.stderr)


def _parse_trade_date_from_argv(argv: list[str]) -> date | None:
    for i, a in enumerate(argv):
        if a == "--trade-date" and i + 1 < len(argv):
            return date.fromisoformat(argv[i + 1])
        if a.startswith("--trade-date="):
            return date.fromisoformat(a.split("=", 1)[1])
    return None


def main() -> int:
    os.chdir(ROOT)
    sys.path.insert(0, str(ROOT / "src"))

    log = ROOT / "output" / "select" / "last_run.log"
    log.parent.mkdir(parents=True, exist_ok=True)

    as_of = _parse_trade_date_from_argv(sys.argv[1:])
    # 历史模式强制仅本地；最新日默认写客户端覆盖板块，--dry-run 才只写本地
    dry_run = True if as_of is not None else ("--dry-run" in sys.argv)

    try:
        from tdxselect.service import run_select

        result = run_select(
            ROOT / "config.yaml",
            dry_run=dry_run,
            trade_date=as_of,
            caller_file=str(Path(__file__).resolve()),
        )
        if result.historical:
            mode = "历史仅本地"
        elif dry_run or not result.client_write_enabled:
            mode = "dry-run（仅本地）"
        else:
            mode = "写入客户端"
        lines = [
            "条件选股完成。" if result.ok else "条件选股结束（有错误）。",
            f"行情日期：{result.trade_date}",
            f"模式：{mode}",
            f"公式执行：{result.formula_runs}",
            f"写入成功/跳过/失败：{result.write_ok}/{result.write_skip}/{result.write_fail}",
            f"输出目录：{result.output_dir}",
            f"选股明细：{result.stock_rollup_path}",
            f"报告：{result.report_path}",
        ]
        if result.warnings:
            lines.append("警告：" + "；".join(result.warnings[:5]))
        if result.errors:
            lines.append("错误：" + "；".join(result.errors[:5]))
        text = "\n".join(lines)
        log.write_text(text + "\n", encoding="utf-8-sig")
        _msg("条件选股", text, error=not result.ok)
        return 0 if result.ok else 1
    except Exception as exc:
        detail = f"{exc}\n\n{traceback.format_exc()}"
        log.write_text(detail, encoding="utf-8-sig")
        _msg("条件选股 - 失败", str(exc) + f"\n\n详情见：{log}", error=True)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
