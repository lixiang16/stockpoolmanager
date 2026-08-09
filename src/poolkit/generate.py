"""端到端生成：解析 → 分桶 → 注解 → 导出。"""

from __future__ import annotations

import os
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from poolkit.annotate import AnnotateResult, annotate_stocks
from poolkit.classify import ClassifyResult, classify_blocks
from poolkit.config import AppConfig, load_config
from poolkit.dayline import read_last_trade_date, resolve_dayline_file
from poolkit.export import ExportResult, export_results
from poolkit.names import load_stock_names, resolve_name_file
from poolkit.tdx_block import load_blocks


@dataclass
class GenerateResult:
    config: AppConfig
    classified: ClassifyResult
    annotated: AnnotateResult
    exported: ExportResult


def generate_pools(
    config: AppConfig | Path | str | None = None,
    *,
    open_output: bool | None = None,
) -> GenerateResult:
    if isinstance(config, AppConfig):
        cfg = config
    else:
        cfg = load_config(config)

    if not cfg.blocknew_dir.is_dir():
        raise FileNotFoundError(f"通达信板块目录不存在：{cfg.blocknew_dir}")

    blocks = load_blocks(cfg.blocknew_dir)
    classified = classify_blocks(blocks, cfg)
    annotated = annotate_stocks(classified, cfg)

    generated_at = datetime.now()
    name_warnings: list[str] = []
    name_map: dict[str, str] = {}
    name_path = resolve_name_file(cfg.blocknew_dir, cfg.name_file)
    if name_path is None:
        name_warnings.append(
            "无法推导股票名称文件（未找到 T0002，且未配置 tdx.name_file）"
        )
    elif not name_path.is_file():
        name_warnings.append(f"股票名称文件不存在：{name_path}")
    else:
        try:
            name_map = load_stock_names(name_path)
        except OSError as exc:
            name_warnings.append(f"读取股票名称文件失败：{name_path}（{exc}）")

    trade_date = None
    dayline_path = resolve_dayline_file(cfg.blocknew_dir, cfg.dayline_file)
    if dayline_path is None:
        name_warnings.append(
            "无法推导日线文件（未找到 vipdoc，且未配置 tdx.dayline_file）"
        )
    elif not dayline_path.is_file():
        name_warnings.append(f"日线文件不存在：{dayline_path}")
    else:
        try:
            trade_date = read_last_trade_date(dayline_path)
        except (OSError, ValueError) as exc:
            name_warnings.append(f"读取行情日期失败：{dayline_path}（{exc}）")

    exported = export_results(
        annotated,
        classified,
        cfg,
        skipped_count=len(classified.skipped),
        accepted_count=len(classified.accepted),
        generated_at=generated_at,
        trade_date=trade_date,
        dayline_path=dayline_path,
        name_map=name_map,
        name_warnings=name_warnings,
    )

    should_open = cfg.open_after_generate if open_output is None else open_output
    if should_open:
        open_folder(exported.output_dir)
        if exported.stock_csv and exported.stock_csv.is_file():
            open_file(exported.stock_csv)

    return GenerateResult(
        config=cfg,
        classified=classified,
        annotated=annotated,
        exported=exported,
    )


def open_folder(path: Path) -> None:
    path = path.resolve()
    path.mkdir(parents=True, exist_ok=True)
    if sys.platform.startswith("win"):
        os.startfile(str(path))  # type: ignore[attr-defined]
    elif sys.platform == "darwin":
        subprocess.run(["open", str(path)], check=False)
    else:
        subprocess.run(["xdg-open", str(path)], check=False)


def open_file(path: Path) -> None:
    path = path.resolve()
    if not path.is_file():
        return
    if sys.platform.startswith("win"):
        os.startfile(str(path))  # type: ignore[attr-defined]
    elif sys.platform == "darwin":
        subprocess.run(["open", str(path)], check=False)
    else:
        subprocess.run(["xdg-open", str(path)], check=False)
