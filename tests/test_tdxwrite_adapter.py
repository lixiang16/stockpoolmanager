"""写入适配器：复用已有 TQ 会话。"""

from __future__ import annotations

from tdxwrite.adapter import WriteRequest, write_block_on_tq


class _FakeTq:
    def __init__(self) -> None:
        self.created: list[tuple[str, str]] = []
        self.sent: list[tuple[str, list[str], bool]] = []
        self.closed = False

    def create_sector(self, *, block_code: str, block_name: str) -> None:
        self.created.append((block_code, block_name))

    def send_user_block(self, *, block_code: str, stock_list: list[str], show: bool = False):
        self.sent.append((block_code, list(stock_list), show))
        return {"ok": True}

    def close(self) -> None:
        self.closed = True


def test_write_block_on_tq_reuses_session_without_close() -> None:
    tq = _FakeTq()
    req = WriteRequest(
        block_code="PC_T",
        block_name="票池_测试",
        stocks=["000001.SZ"],
        create=True,
        clear=False,
    )
    result = write_block_on_tq(tq, req)
    assert result.ok is True
    assert tq.created == [("PC_T", "票池_测试")]
    assert tq.sent == [("PC_T", ["000001.SZ"], False)]
    assert tq.closed is False


def test_write_block_on_tq_clear_sends_empty() -> None:
    tq = _FakeTq()
    req = WriteRequest(
        block_code="PC_T",
        block_name="票池_测试",
        stocks=["000001.SZ"],
        clear=True,
    )
    result = write_block_on_tq(tq, req)
    assert result.ok is True
    assert tq.sent[0][1] == []
