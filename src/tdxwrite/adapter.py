"""板块写入适配器：抽象接口 + TdxQuant 实现。"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

from tdxwrite.paths import inject_tqcenter


@dataclass
class WriteRequest:
    block_code: str
    block_name: str
    stocks: list[str] = field(default_factory=list)
    create: bool = True
    show: bool = False
    clear: bool = False


@dataclass
class WriteResult:
    ok: bool
    message: str
    create_info: str = ""
    send_result: object | None = None


class BlockWriter(Protocol):
    def write(self, req: WriteRequest, *, tq: Any | None = None) -> WriteResult: ...


def _send_user_block(tq: Any, *, block_code: str, stocks: list[str], show: bool) -> object:
    try:
        return tq.send_user_block(
            block_code=block_code,
            stock_list=stocks,
            show=bool(show),
        )
    except TypeError:
        return tq.send_user_block(
            block_code=block_code,
            stock_list=stocks,
        )


def write_block_on_tq(tq: Any, req: WriteRequest) -> WriteResult:
    """在已 initialize 的 tq 会话上写入（不 initialize / 不 close）。"""
    stocks = [] if req.clear else list(req.stocks)
    create_info = ""
    send_result = None
    try:
        if req.create:
            try:
                tq.create_sector(
                    block_code=req.block_code,
                    block_name=req.block_name,
                )
                create_info = f"create_sector 成功：{req.block_name}（{req.block_code}）"
            except Exception as exc:  # noqa: BLE001
                create_info = f"create_sector 提示（可能已存在）：{exc}"

        send_result = _send_user_block(
            tq,
            block_code=req.block_code,
            stocks=stocks,
            show=bool(req.show),
        )
    except Exception as exc:  # noqa: BLE001
        return WriteResult(
            ok=False,
            message=f"写入失败：{exc}",
            create_info=create_info,
            send_result=send_result,
        )

    return WriteResult(
        ok=True,
        message=f"send_user_block 完成（{len(stocks)} 只）",
        create_info=create_info,
        send_result=send_result,
    )


class TdxQuantWriter:
    """通过本机 tqcenter 写入客户端自定义板块。"""

    def __init__(self, install_dir: Path, *, caller_file: str | None = None) -> None:
        self.install_dir = install_dir
        self.caller_file = caller_file or __file__
        self.tq_dir = inject_tqcenter(install_dir)

    def write(self, req: WriteRequest, *, tq: Any | None = None) -> WriteResult:
        """写入板块。

        - ``tq is None``：自行 initialize，结束时 close（单次调用入口）。
        - 传入已连接的 ``tq``：复用会话，**不** close（由调用方管理生命周期）。
        """
        owns_session = tq is None
        if owns_session:
            from tqcenter import tq as tq_mod  # 动态路径注入后导入

            try:
                tq_mod.initialize(self.caller_file)
            except Exception as exc:  # noqa: BLE001
                return WriteResult(
                    ok=False,
                    message=f"tq.initialize 失败：{exc}（请先启动并登录通达信）",
                )
            tq = tq_mod

        try:
            return write_block_on_tq(tq, req)
        finally:
            if owns_session:
                try:
                    tq.close()
                except Exception:
                    pass
