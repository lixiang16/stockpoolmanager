"""简易配置与生成窗口（tkinter）。"""

from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, scrolledtext, ttk

from poolkit.config import AppConfig, load_config, save_config
from poolkit.generate import generate_pools, open_folder


class PoolkitApp(tk.Tk):
    def __init__(self, config_path: Path | None = None) -> None:
        super().__init__()
        self.title("票池整理")
        self.geometry("720x520")
        self.minsize(640, 420)

        self.config_path = (config_path or Path.cwd() / "config.yaml").resolve()
        self.cfg: AppConfig | None = None

        self.dir_var = tk.StringVar()
        self.levels_var = tk.StringVar()

        self._build()
        self._load()

    def _build(self) -> None:
        pad = {"padx": 12, "pady": 6}
        frm = ttk.Frame(self)
        frm.pack(fill=tk.BOTH, expand=True)

        ttk.Label(frm, text="配置文件").grid(row=0, column=0, sticky="w", **pad)
        self.cfg_path_var = tk.StringVar(value=str(self.config_path))
        ttk.Label(frm, textvariable=self.cfg_path_var).grid(
            row=0, column=1, columnspan=2, sticky="w", **pad
        )

        ttk.Label(frm, text="通达信板块目录").grid(row=1, column=0, sticky="w", **pad)
        entr = ttk.Entry(frm, textvariable=self.dir_var, width=60)
        entr.grid(row=1, column=1, sticky="we", **pad)
        ttk.Button(frm, text="浏览…", command=self._browse).grid(row=1, column=2, **pad)

        ttk.Label(frm, text="当前层级").grid(row=2, column=0, sticky="nw", **pad)
        ttk.Label(frm, textvariable=self.levels_var, wraplength=480, justify="left").grid(
            row=2, column=1, columnspan=2, sticky="w", **pad
        )

        btn_row = ttk.Frame(frm)
        btn_row.grid(row=3, column=0, columnspan=3, sticky="w", **pad)
        ttk.Button(btn_row, text="保存配置", command=self._save).pack(side=tk.LEFT, padx=4)
        ttk.Button(btn_row, text="生成票池", command=self._generate).pack(side=tk.LEFT, padx=4)
        ttk.Button(btn_row, text="打开输出目录", command=self._open_out).pack(side=tk.LEFT, padx=4)

        ttk.Label(frm, text="结果 / 警告").grid(row=4, column=0, sticky="nw", **pad)
        self.log = scrolledtext.ScrolledText(frm, height=18, wrap=tk.WORD)
        self.log.grid(row=4, column=1, columnspan=2, sticky="nsew", **pad)

        frm.columnconfigure(1, weight=1)
        frm.rowconfigure(4, weight=1)

    def _load(self) -> None:
        try:
            self.cfg = load_config(self.config_path)
        except Exception as exc:  # noqa: BLE001
            self._write(f"加载配置失败：{exc}")
            messagebox.showerror("错误", f"加载配置失败：{exc}")
            return
        self.dir_var.set(str(self.cfg.blocknew_dir))
        labels = "、".join(f"{lv.label}（{'必填' if lv.required else '可选'}）" for lv in self.cfg.levels)
        self.levels_var.set(labels + "\n命名格式：层级_名称，例如 票池_MACD绿转红")
        self._write("配置已加载。可修改目录后点「保存配置」或直接「生成票池」。")

    def _browse(self) -> None:
        path = filedialog.askdirectory(title="选择通达信 blocknew 目录")
        if path:
            self.dir_var.set(path)

    def _apply_dir(self) -> AppConfig:
        if self.cfg is None:
            self.cfg = load_config(self.config_path)
        self.cfg.blocknew_dir = Path(self.dir_var.get().strip())
        return self.cfg

    def _save(self) -> None:
        try:
            cfg = self._apply_dir()
            save_config(cfg, self.config_path)
            self._write(f"已保存：{self.config_path}")
            messagebox.showinfo("保存成功", "配置已保存。")
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror("保存失败", str(exc))

    def _generate(self) -> None:
        try:
            cfg = self._apply_dir()
            save_config(cfg, self.config_path)
            result = generate_pools(cfg, open_output=False)
        except Exception as exc:  # noqa: BLE001
            self._write(f"生成失败：{exc}")
            messagebox.showerror("生成失败", str(exc))
            return

        lines = [
            "生成完成。",
            f"输出目录：{result.exported.output_dir}",
            f"已采纳板块：{len(result.classified.accepted)}",
            f"已跳过板块：{len(result.classified.skipped)}",
            f"主表股票：{len(result.annotated.stocks)}",
            f"无票池股票：{len(result.annotated.orphan_no_pool)}",
            "",
        ]
        if result.classified.skipped:
            lines.append("跳过的板块：")
            for meta, reason in result.classified.skipped:
                lines.append(f"  - {meta.name}：{reason}")
            lines.append("")
        if result.annotated.warnings:
            lines.append("警告：")
            lines.extend(f"  - {w}" for w in result.annotated.warnings)

        self._write("\n".join(lines))
        if cfg.open_after_generate:
            open_folder(result.exported.output_dir)
        messagebox.showinfo("完成", "票池已生成，请查看 output 目录。")

    def _open_out(self) -> None:
        try:
            cfg = self._apply_dir()
            open_folder(cfg.export_dir)
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror("错误", str(exc))

    def _write(self, text: str) -> None:
        self.log.delete("1.0", tk.END)
        self.log.insert(tk.END, text)


def run_gui(config_path: Path | str | None = None) -> None:
    path = Path(config_path) if config_path else Path.cwd() / "config.yaml"
    app = PoolkitApp(path)
    app.mainloop()
