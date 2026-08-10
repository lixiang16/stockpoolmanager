"""选股编排：范围 → 公式 → 本地 CSV →（可选）tdxwrite 覆盖板块。"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Any

from poolkit.names import load_stock_names, resolve_name_file
from tdxselect.config import FormulaDef, SelectConfig, load_select_config
from tdxselect.export import (
    build_detail_row,
    build_stock_rollup_rows,
    detail_relpath,
    format_report_header,
    write_detail_csv,
    write_run_report,
    write_stock_rollup_csv,
    write_summary_csv,
    write_universe_csv,
)
from tdxselect.formula import extract_hits, run_mul_xg
from tdxselect.naming import block_display_name, iter_formulas, level_label
from tdxselect.trade_date import resolve_select_trade_date
from tdxselect.universe import UniverseLoadResult, load_universe
from tdxwrite.paths import inject_tqcenter, resolve_install_dir
from tdxwrite.service import write_block


@dataclass
class _FormulaJob:
    """单次「范围 × 公式」的本地结果，供第二阶段写客户端。"""

    universe: UniverseLoadResult
    formula: FormulaDef
    level_label: str
    block_full_name: str
    hits: list[str]
    rel_path: Path
    remark: str = ""
    formula_error: str = ""


@dataclass
class SelectRunResult:
    ok: bool
    trade_date: date | None
    output_dir: Path
    summary_path: Path | None = None
    universe_path: Path | None = None
    stock_rollup_path: Path | None = None
    report_path: Path | None = None
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    formula_runs: int = 0
    write_ok: int = 0
    write_skip: int = 0
    write_fail: int = 0
    historical: bool = False
    client_write_enabled: bool = False


def _load_names(cfg: SelectConfig) -> dict[str, str]:
    if cfg.blocknew_dir is None:
        return {}
    name_path = resolve_name_file(cfg.blocknew_dir, cfg.name_file)
    if name_path is None or not name_path.is_file():
        return {}
    try:
        return load_stock_names(name_path)
    except Exception:
        return {}


def _open_tq(cfg: SelectConfig, *, caller_file: str) -> tuple[Any | None, str | None]:
    install = resolve_install_dir(
        cli_dir=cfg.install_dir,
        config_path=cfg.config_path,
    )
    if install is None:
        return None, "无法确定通达信安装目录（tdx.install_dir）"
    try:
        inject_tqcenter(install)
        from tqcenter import tq  # type: ignore

        tq.initialize(caller_file)
        return tq, None
    except Exception as exc:  # noqa: BLE001
        return None, f"tqcenter 初始化失败：{exc}（请先启动并登录通达信）"


def _close_tq(tq: Any | None) -> None:
    if tq is None:
        return
    try:
        tq.close()
    except Exception:
        pass


def _universe_row(trade_date: date, loaded: UniverseLoadResult) -> dict[str, str]:
    return {
        "行情日期": trade_date.isoformat(),
        "选股范围名称": loaded.name,
        "选股范围ID": loaded.block_code,
        "成分数量": str(loaded.count),
        "数据来源": loaded.source,
        "状态": loaded.status,
        "原因": loaded.reason,
    }


def run_select(
    config_path: Path | str | None = None,
    *,
    dry_run: bool = False,
    trade_date: date | None = None,
    caller_file: str | None = None,
) -> SelectRunResult:
    """执行条件选股全流程。

    - ``trade_date is None``：行情取最新交易日；``dry_run=False`` 时可写通达信板块。
    - ``trade_date`` 指定：用**当前公式**按该历史日计算；**只写本地**，绝不写通达信板块。
    """
    started = datetime.now()
    cfg = load_select_config(config_path)
    out_dir = cfg.select_output_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    warnings: list[str] = []
    errors: list[str] = []
    report_lines: list[str] = []

    historical = trade_date is not None
    # 历史回放禁止写客户端（即使未传 --dry-run / 传了 --write）
    client_write_enabled = (not dry_run) and (not historical)
    if historical:
        warnings.append(
            f"历史模式 as_of={trade_date.isoformat()}：只用当前公式回放行情，结果仅本地，不写通达信板块"
        )

    name_map = _load_names(cfg)
    caller = caller_file or __file__
    formulas = iter_formulas(cfg.formulas)

    tq, tq_err = _open_tq(cfg, caller_file=caller)
    if tq is None:
        warnings.append(tq_err or "TQ 不可用")

    if historical:
        assert trade_date is not None
        date_src = f"指定历史日 as_of={trade_date.isoformat()}"
        # 仍探测最新日，便于报告对照
        latest, latest_src, latest_warns = resolve_select_trade_date(cfg, tq)
        warnings.extend(latest_warns)
        if latest is not None and trade_date > latest:
            errors.append(
                f"指定日期 {trade_date.isoformat()} 晚于最新行情日 {latest.isoformat()}（{latest_src}）"
            )
        elif latest is not None and trade_date == latest:
            warnings.append(
                "指定日期与最新行情日相同；因显式指定 as_of，仍按历史模式仅本地归档"
            )
    else:
        trade_date, date_src, date_warns = resolve_select_trade_date(cfg, tq)
        warnings.extend(date_warns)

    assert trade_date is not None

    universe_rows: list[dict[str, str]] = []
    jobs: list[_FormulaJob] = []
    formula_runs = 0
    summary_rows: list[dict[str, str]] = []
    write_ok = write_skip = write_fail = 0

    try:
        if errors:
            report_lines.append("日期或前置校验失败，跳过选股与客户端写入。")
        else:
            report_lines.append("选股范围：")
            for uni in cfg.universes:
                loaded = load_universe(
                    name=uni.name,
                    block_code=uni.block_code,
                    tq=tq,
                    blocknew_dir=cfg.blocknew_dir,
                )
                universe_rows.append(_universe_row(trade_date, loaded))
                report_lines.append(
                    f"  - {loaded.name}（{loaded.block_code}）："
                    f"{loaded.count} 只，来源={loaded.source}，状态={loaded.status}"
                    + (f"，原因={loaded.reason}" if loaded.reason else "")
                )

                if loaded.status != "已使用":
                    msg = loaded.reason or loaded.status
                    warnings.append(f"选股范围「{loaded.name}」跳过：{msg}")
                    for fdef in formulas:
                        lbl = level_label(fdef.level_key)
                        full = block_display_name(fdef.level_key, fdef.name)
                        jobs.append(
                            _FormulaJob(
                                universe=loaded,
                                formula=fdef,
                                level_label=lbl,
                                block_full_name=full,
                                hits=[],
                                rel_path=Path(""),
                                remark=f"选股范围未使用：{msg}",
                                formula_error="skip_universe",
                            )
                        )
                    continue

                if tq is None:
                    err = tq_err or "TQ 不可用，无法执行条件选股公式"
                    errors.append(err)
                    for fdef in formulas:
                        lbl = level_label(fdef.level_key)
                        full = block_display_name(fdef.level_key, fdef.name)
                        jobs.append(
                            _FormulaJob(
                                universe=loaded,
                                formula=fdef,
                                level_label=lbl,
                                block_full_name=full,
                                hits=[],
                                rel_path=Path(""),
                                remark=err,
                                formula_error="no_tq",
                            )
                        )
                    continue

                report_lines.append(f"公式（范围 {loaded.name}）：")
                for fdef in formulas:
                    formula_runs += 1
                    lbl = level_label(fdef.level_key)
                    full = block_display_name(fdef.level_key, fdef.name)
                    rel = detail_relpath(lbl, fdef.name, trade_date)
                    abs_csv = out_dir / rel

                    try:
                        raw, used_arg, arg_source = run_mul_xg(
                            tq,
                            formula_name=fdef.name,
                            formula_arg=fdef.arg,
                            stock_list=loaded.stocks,
                            count=cfg.kline_count,
                            as_of=trade_date if historical else None,
                        )
                        hits = extract_hits(raw)
                    except Exception as exc:  # noqa: BLE001
                        err = f"公式「{fdef.name}」执行失败：{exc}"
                        errors.append(err)
                        write_detail_csv(abs_csv, [])
                        jobs.append(
                            _FormulaJob(
                                universe=loaded,
                                formula=fdef,
                                level_label=lbl,
                                block_full_name=full,
                                hits=[],
                                rel_path=rel,
                                remark=err,
                                formula_error="formula_failed",
                            )
                        )
                        report_lines.append(f"  - {full}：失败 {exc}")
                        continue

                    detail_rows = [
                        build_detail_row(
                            tq_code=code,
                            stock_name=name_map.get(code.split(".", 1)[0], ""),
                            level_label=lbl,
                            formula_name=fdef.name,
                            block_id=fdef.block_code,
                            trade_date=trade_date,
                        )
                        for code in hits
                    ]
                    write_detail_csv(abs_csv, detail_rows)
                    arg_note = f"参数={used_arg or '（无）'}（{arg_source}）"
                    remark = "入选为空仍建板块" if not hits else ""
                    if remark:
                        remark = f"{remark}；{arg_note}"
                    else:
                        remark = arg_note
                    jobs.append(
                        _FormulaJob(
                            universe=loaded,
                            formula=fdef,
                            level_label=lbl,
                            block_full_name=full,
                            hits=hits,
                            rel_path=rel,
                            remark=remark,
                        )
                    )
                    report_lines.append(f"  - {full}：入选 {len(hits)}，{arg_note}")

            # 第二阶段：同一 TQ 会话写客户端（或 dry-run / 历史跳过）
            report_lines.append("")
            report_lines.append("客户端写入：")
            for job in jobs:
                fdef = job.formula
                loaded = job.universe
                local_file = job.rel_path.as_posix() if str(job.rel_path) else ""

                if job.formula_error:
                    client_status = "跳过"
                    write_skip += 1
                elif not client_write_enabled:
                    client_status = (
                        "跳过(历史仅本地)" if historical else "跳过(dry-run)"
                    )
                    write_skip += 1
                elif tq is None:
                    client_status = f"失败：{tq_err or 'TQ 不可用'}"
                    write_fail += 1
                    errors.append(f"{job.block_full_name} 写入失败：TQ 不可用")
                else:
                    result, w_list = write_block(
                        block_code=fdef.block_code,
                        block_name=job.block_full_name,
                        stocks=job.hits,
                        clear=not bool(job.hits),
                        create=True,
                        show=False,
                        install_dir=cfg.install_dir,
                        config_path=cfg.config_path,
                        caller_file=caller,
                        tq=tq,
                    )
                    warnings.extend(w_list)
                    if result.ok:
                        client_status = "成功"
                        write_ok += 1
                    else:
                        client_status = f"失败：{result.message}"
                        write_fail += 1
                        errors.append(
                            f"{job.block_full_name} 写入失败：{result.message}"
                        )

                summary_rows.append(
                    {
                        "行情日期": trade_date.isoformat(),
                        "选股范围名称": loaded.name,
                        "选股范围ID": loaded.block_code,
                        "选股范围成分数": str(loaded.count),
                        "层级": job.level_label,
                        "公式名称": fdef.name,
                        "板块ID": fdef.block_code,
                        "入选数量": str(len(job.hits)),
                        "本地文件": local_file,
                        "客户端写入": client_status,
                        "备注": job.remark,
                    }
                )
                report_lines.append(
                    f"  - {job.block_full_name}：入选 {len(job.hits)}，写入={client_status}"
                    + (f"，{job.remark}" if job.remark else "")
                )
    finally:
        _close_tq(tq)
        tq = None

    ended = datetime.now()
    universe_path = out_dir / f"选股范围_{trade_date.isoformat()}.csv"
    summary_path = out_dir / f"选股汇总_{trade_date.isoformat()}.csv"
    stock_rollup_path = out_dir / f"选股明细_{trade_date.isoformat()}.csv"
    report_path = out_dir / f"运行报告_{trade_date.isoformat()}.txt"

    sep = "｜"
    try:
        import yaml

        if cfg.config_path and cfg.config_path.is_file():
            raw = yaml.safe_load(cfg.config_path.read_text(encoding="utf-8")) or {}
            export = raw.get("export") or {}
            if export.get("multi_value_sep"):
                sep = str(export["multi_value_sep"])
    except Exception:
        pass

    rollup_rows = build_stock_rollup_rows(
        jobs,
        name_map=name_map,
        trade_date=trade_date,
        sep=sep,
    )
    write_universe_csv(universe_path, universe_rows)
    write_summary_csv(summary_path, summary_rows)
    write_stock_rollup_csv(stock_rollup_path, rollup_rows)

    header = format_report_header(
        started_at=started,
        ended_at=ended,
        trade_date=trade_date,
        trade_date_source=date_src,
        dry_run=not client_write_enabled,
        historical=historical,
    )
    full_report = header + report_lines
    full_report.append("")
    full_report.append(
        f"选股明细（按股票汇总）：{len(rollup_rows)} 只 → {stock_rollup_path.name}"
    )
    if warnings:
        full_report.append("")
        full_report.append("警告：")
        full_report.extend(f"  - {w}" for w in warnings)
    if errors:
        full_report.append("")
        full_report.append("错误：")
        full_report.extend(f"  - {e}" for e in errors)
    write_run_report(report_path, full_report)

    return SelectRunResult(
        ok=not errors,
        trade_date=trade_date,
        output_dir=out_dir,
        summary_path=summary_path,
        universe_path=universe_path,
        stock_rollup_path=stock_rollup_path,
        report_path=report_path,
        warnings=warnings,
        errors=errors,
        formula_runs=formula_runs,
        write_ok=write_ok,
        write_skip=write_skip,
        write_fail=write_fail,
        historical=historical,
        client_write_enabled=client_write_enabled,
    )
