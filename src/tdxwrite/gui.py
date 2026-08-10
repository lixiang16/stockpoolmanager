"""简易写入窗口：与 poolkit GUI 分离。"""

from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import messagebox, scrolledtext, ttk

from tdxwrite.service import probe_tqcenter, write_block


class WriteApp(tk.Tk):
    def __init__(self, config_path: Path | None = None) -> None:
        super().__init__()
        self.title("写入通达信板块 (TdxQuant)")
        self.geometry("640x420")
        self.config_path = (config_path or Path.cwd() / "config.yaml").resolve()

        self.code_var = tk.StringVar(value="PC_TEST")
        self.name_var = tk.StringVar(value="票池_测试写入")
        self.show_var = tk.BooleanVar(value=True)

        pad = {"padx": 10, "pady": 6}
        frm = ttk.Frame(self)
        frm.pack(fill=tk.BOTH, expand=True)

        ttk.Label(frm, text="板块简称 block_code").grid(row=0, column=0, sticky="w", **pad)
        ttk.Entry(frm, textvariable=self.code_var, width=40).grid(row=0, column=1, sticky="we", **pad)

        ttk.Label(frm, text="显示名 block_name").grid(row=1, column=0, sticky="w", **pad)
        ttk.Entry(frm, textvariable=self.name_var, width=40).grid(row=1, column=1, sticky="we", **pad)

        ttk.Label(frm, text="股票列表（每行一个，如 000001.SZ）").grid(
            row=2, column=0, sticky="nw", **pad
        )
        self.stocks = scrolledtext.ScrolledText(frm, height=10, width=50)
        self.stocks.grid(row=2, column=1, sticky="nsew", **pad)
        self.stocks.insert("1.0", "000001.SZ\n600000.SH\n")

        ttk.Checkbutton(frm, text="写入后弹出客户端窗口", variable=self.show_var).grid(
            row=3, column=1, sticky="w", **pad
        )

        btn = ttk.Frame(frm)
        btn.grid(row=4, column=0, columnspan=2, sticky="w", **pad)
        ttk.Button(btn, text="探测 TdxQuant", command=self._probe).pack(side=tk.LEFT, padx=4)
        ttk.Button(btn, text="写入板块", command=self._write).pack(side=tk.LEFT, padx=4)
        ttk.Button(btn, text="清空成分", command=self._clear).pack(side=tk.LEFT, padx=4)

        self.log = scrolledtext.ScrolledText(frm, height=8)
        self.log.grid(row=5, column=0, columnspan=2, sticky="nsew", **pad)

        frm.columnconfigure(1, weight=1)
        frm.rowconfigure(2, weight=1)
        frm.rowconfigure(5, weight=1)

    def _write_log(self, text: str) -> None:
        self.log.delete("1.0", tk.END)
        self.log.insert(tk.END, text)

    def _stock_list(self) -> list[str]:
        raw = self.stocks.get("1.0", tk.END)
        return [ln.strip() for ln in raw.splitlines() if ln.strip()]

    def _probe(self) -> None:
        p = probe_tqcenter(config_path=self.config_path)
        self._write_log(
            f"ok={p.ok}\ninstall={p.install_dir}\ntqcenter={p.tqcenter_dir}\n{p.message}"
        )
        if not p.ok:
            messagebox.showerror("探测失败", p.message)

    def _write(self) -> None:
        self._run_write(clear=False)

    def _clear(self) -> None:
        if not messagebox.askyesno("确认", "确定清空该板块全部成分？"):
            return
        self._run_write(clear=True)

    def _run_write(self, *, clear: bool) -> None:
        result, warnings = write_block(
            block_code=self.code_var.get().strip(),
            block_name=self.name_var.get().strip(),
            stocks=self._stock_list(),
            clear=clear,
            create=True,
            show=self.show_var.get(),
            config_path=self.config_path,
            caller_file=str(Path(__file__).resolve()),
        )
        lines = [*(f"[warn] {w}" for w in warnings)]
        if result.create_info:
            lines.append(result.create_info)
        lines.append(("OK: " if result.ok else "FAIL: ") + result.message)
        self._write_log("\n".join(lines))
        if result.ok:
            messagebox.showinfo("完成", result.message)
        else:
            messagebox.showerror("失败", result.message)


def run_write_gui(config_path: Path | str | None = None) -> None:
    path = Path(config_path) if config_path else Path.cwd() / "config.yaml"
    app = WriteApp(path)
    app.mainloop()
