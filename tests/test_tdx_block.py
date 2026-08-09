from pathlib import Path

from poolkit.tdx_block import parse_blk_file, parse_blocknew_cfg


def _cfg_record(name: str, block_id: str) -> bytes:
    name_b = name.encode("gbk")[:50].ljust(50, b"\x00")
    id_b = block_id.encode("gbk")[:50].ljust(50, b"\x00")
    extra = b"\x00" * 20
    return name_b + id_b + extra


def test_parse_blocknew_cfg(tmp_path: Path) -> None:
    data = _cfg_record("票池_测试A", "POOLA") + _cfg_record("策略_测试B", "STRB")
    cfg = tmp_path / "blocknew.cfg"
    cfg.write_bytes(data)
    blocks = parse_blocknew_cfg(cfg)
    assert len(blocks) == 2
    assert blocks[0].name == "票池_测试A"
    assert blocks[0].block_id == "POOLA"
    assert blocks[1].name == "策略_测试B"


def test_parse_blk_file(tmp_path: Path) -> None:
    blk = tmp_path / "POOLA.blk"
    blk.write_text("\r\n0300142\r\n1688019\r\n0002384\r\n", encoding="ascii")
    stocks = parse_blk_file(blk)
    assert [s.symbol for s in stocks] == ["SZ300142", "SH688019", "SZ002384"]
    assert stocks[0].code == "300142"
    assert stocks[1].market == "SH"
