"""写入服务：编排规范化 + 适配器。"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from tdxwrite.adapter import TdxQuantWriter, WriteRequest, WriteResult
from tdxwrite.codes import normalize_stock_list
from tdxwrite.naming import naming_hint
from tdxwrite.paths import find_tqcenter_dir, resolve_install_dir


@dataclass
class ProbeResult:
    ok: bool
    install_dir: Path | None
    tqcenter_dir: Path | None
    message: str


def probe_tqcenter(
    *,
    install_dir: str | Path | None = None,
    config_path: Path | None = None,
) -> ProbeResult:
    root = resolve_install_dir(cli_dir=install_dir, config_path=config_path)
    if root is None or not root.is_dir():
        return ProbeResult(
            ok=False,
            install_dir=None,
            tqcenter_dir=None,
            message="无法确定通达信安装目录（--install-dir 或 config.yaml 的 tdx.install_dir）",
        )
    tq_dir = find_tqcenter_dir(root)
    if tq_dir is None:
        return ProbeResult(
            ok=False,
            install_dir=root,
            tqcenter_dir=None,
            message=f"未找到 PYPlugins/user/tqcenter：{root}",
        )
    return ProbeResult(
        ok=True,
        install_dir=root,
        tqcenter_dir=tq_dir,
        message=f"已找到 tqcenter：{tq_dir}",
    )


def write_block(
    *,
    block_code: str,
    block_name: str,
    stocks: list[str] | None = None,
    clear: bool = False,
    create: bool = True,
    show: bool = False,
    install_dir: str | Path | None = None,
    config_path: Path | None = None,
    caller_file: str | None = None,
    tq: object | None = None,
) -> tuple[WriteResult, list[str]]:
    """写入自定义板块。返回 ``(结果, 警告列表)``。

    传入已连接的 ``tq`` 时复用会话（不重复 initialize/close），供选股批量写入。
    """
    warnings: list[str] = []
    hint = naming_hint(block_name)
    if hint:
        warnings.append(hint)

    stock_list: list[str] = []
    if not clear and stocks:
        stock_list, code_warns = normalize_stock_list(list(stocks))
        warnings.extend(code_warns)

    probe = probe_tqcenter(install_dir=install_dir, config_path=config_path)
    if not probe.ok or probe.install_dir is None:
        return (
            WriteResult(ok=False, message=probe.message),
            warnings,
        )

    writer = TdxQuantWriter(probe.install_dir, caller_file=caller_file)
    req = WriteRequest(
        block_code=block_code.strip(),
        block_name=block_name.strip(),
        stocks=stock_list,
        create=create,
        show=show,
        clear=clear,
    )
    return writer.write(req, tq=tq), warnings
