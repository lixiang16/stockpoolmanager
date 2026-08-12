"""备用通达信全量板块导出。"""

from __future__ import annotations

from pathlib import Path

from openpyxl import load_workbook

from poolkit.export_blocks import export_all_blocks
from poolkit.tdx_block import CFG_ID_SIZE, CFG_NAME_SIZE, CFG_RECORD_SIZE


def _pad(text: str, size: int) -> bytes:
    raw = text.encode("gbk")
    if len(raw) > size:
        raw = raw[:size]
    return raw + b"\x00" * (size - len(raw))


def _write_cfg(path: Path, blocks: list[tuple[str, str]]) -> None:
    data = b""
    for name, bid in blocks:
        rec = _pad(name, CFG_NAME_SIZE) + _pad(bid, CFG_ID_SIZE)
        rec += b"\x00" * (CFG_RECORD_SIZE - len(rec))
        data += rec
    path.write_bytes(data)


def _write_blk(path: Path, codes: list[str]) -> None:
    path.write_text("\r\n".join(codes) + "\r\n", encoding="ascii")


def _write_name_file(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("000001|平安银行|1\r\n600000|浦发银行|1\r\n", encoding="gbk")


def _write_day_file(path: Path, ymd: int = 20260811) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    import struct

    rec = struct.pack("<I", ymd) + b"\x00" * 28
    path.write_bytes(rec)


def test_export_all_blocks_txt_and_xlsx(tmp_path: Path) -> None:
    tdx = tmp_path / "tdx"
    blocknew = tdx / "T0002" / "blocknew"
    blocknew.mkdir(parents=True)
    _write_cfg(
        blocknew / "blocknew.cfg",
        [("自选范围", "ZXFW"), ("票池_测试", "PC_TEST")],
    )
    _write_blk(blocknew / "ZXFW.blk", ["0000001", "1600000"])
    _write_blk(blocknew / "PC_TEST.blk", ["0000001"])
    _write_name_file(tdx / "T0002" / "hq_cache" / "infoharbor_ex.code")
    _write_day_file(tdx / "vipdoc" / "sz" / "lday" / "sz000001.day")

    out = tmp_path / "out"
    result = export_all_blocks(blocknew, out)

    assert result.block_count == 2
    assert result.trade_date is not None
    assert result.trade_date.isoformat() == "2026-08-11"
    assert result.summary_xlsx.is_file()
    assert len(result.detail_txts) == 2

    wb = load_workbook(result.summary_xlsx)
    assert wb.sheetnames == ["板块汇总", "股票明细"]
    ws = wb["板块汇总"]
    rows = list(ws.iter_rows(values_only=True))
    assert rows[0] == ("板块名称", "板块ID", "成分数量", "行情日期")
    assert ("自选范围", "ZXFW", "2", "2026-08-11") in rows
    assert ("票池_测试", "PC_TEST", "1", "2026-08-11") in rows

    detail = list(wb["股票明细"].iter_rows(values_only=True))
    assert detail[0] == ("板块名称", "板块ID", "股票代码", "股票名称", "行情日期")
    assert ("自选范围", "ZXFW", "000001", "平安银行", "2026-08-11") in detail
    assert ("自选范围", "ZXFW", "600000", "浦发银行", "2026-08-11") in detail

    zxfw = out / "板块" / "自选范围_2026-08-11.txt"
    lines = zxfw.read_text(encoding="utf-8").splitlines()
    assert lines == ["000001", "600000"]
    assert not (out / "板块" / "自选范围_2026-08-11.csv").exists()
