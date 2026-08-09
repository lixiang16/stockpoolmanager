import struct
from datetime import date
from pathlib import Path

from poolkit.config import AppConfig, LevelDef
from poolkit.dayline import read_last_trade_date, resolve_dayline_file
from poolkit.export import safe_path_name
from poolkit.generate import generate_pools
from poolkit.names import load_stock_names, resolve_name_file
from poolkit.tdx_block import blk_data_date


def _cfg_record(name: str, block_id: str) -> bytes:
    name_b = name.encode("gbk")[:50].ljust(50, b"\x00")
    id_b = block_id.encode("gbk")[:50].ljust(50, b"\x00")
    return name_b + id_b + (b"\x00" * 20)


def _write_day_file(path: Path, ymd: int = 20260807) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    # 32 字节/根：首字段 YYYYMMDD，其余填 0
    rec = struct.pack("<I", ymd) + b"\x00" * 28
    path.write_bytes(rec + rec)  # 两根，取最后一根


def _make_blocknew(tmp_path: Path) -> Path:
    tdx_root = tmp_path / "tdx"
    block_dir = tdx_root / "T0002" / "blocknew"
    block_dir.mkdir(parents=True)
    (block_dir / "blocknew.cfg").write_bytes(
        _cfg_record("票池_测试池", "POOL1")
        + _cfg_record("策略_观察", "ST1")
        + _cfg_record("旧板块名", "OLD1")
    )
    (block_dir / "POOL1.blk").write_text("0300142\r\n1688019\r\n", encoding="ascii")
    (block_dir / "ST1.blk").write_text("0300142\r\n", encoding="ascii")
    (block_dir / "OLD1.blk").write_text("0159745\r\n", encoding="ascii")
    _write_day_file(tdx_root / "vipdoc" / "sz" / "lday" / "sz000001.day")
    return block_dir


def _write_name_file(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    content = "300142|沃森生物|测试\n688019|安集科技|测试\n"
    path.write_text(content, encoding="gbk")


def _base_cfg(block_dir: Path, out: Path, name_file: Path | None = None) -> AppConfig:
    return AppConfig(
        blocknew_dir=block_dir,
        levels=[
            LevelDef("pool", "票池", True),
            LevelDef("strategy", "策略", False),
            LevelDef("trade", "买卖", False),
        ],
        export_dir=out,
        export_formats=["csv", "json"],
        open_after_generate=False,
        name_file=name_file,
    )


def test_safe_path_name() -> None:
    assert safe_path_name("0807macd绿缩多区") == "0807macd绿缩多区"
    assert safe_path_name("a/b:c*d?") == "a_b_c_d_"


def test_blk_data_date(tmp_path: Path) -> None:
    blk = tmp_path / "x.blk"
    blk.write_text("0300142\n", encoding="ascii")
    assert blk_data_date(blk) == date.today()


def test_read_last_trade_date(tmp_path: Path) -> None:
    day = tmp_path / "sz000001.day"
    _write_day_file(day, 20260807)
    assert read_last_trade_date(day) == date(2026, 8, 7)


def test_resolve_dayline(tmp_path: Path) -> None:
    block_dir = _make_blocknew(tmp_path)
    path = resolve_dayline_file(block_dir)
    assert path is not None
    assert path.name == "sz000001.day"
    assert read_last_trade_date(path) == date(2026, 8, 7)


def test_resolve_and_load_names(tmp_path: Path) -> None:
    t0002 = tmp_path / "T0002"
    name_path = t0002 / "hq_cache" / "infoharbor_ex.code"
    _write_name_file(name_path)
    block_dir = t0002 / "blocknew"
    block_dir.mkdir(parents=True)
    assert resolve_name_file(block_dir) == name_path.resolve()
    assert load_stock_names(name_path)["300142"] == "沃森生物"


def test_generate_uses_trade_date_not_today(tmp_path: Path) -> None:
    block_dir = _make_blocknew(tmp_path)
    _write_name_file(tmp_path / "tdx" / "T0002" / "hq_cache" / "infoharbor_ex.code")

    out = tmp_path / "output"
    result = generate_pools(_base_cfg(block_dir, out), open_output=False)
    assert result.exported.trade_date == date(2026, 8, 7)

    trade_day = "2026-08-07"
    stock_csv = out / "股票明细" / f"股票明细_{trade_day}.csv"
    pool_csv = out / "测试池" / f"测试池_{trade_day}.csv"
    assert stock_csv.is_file()
    assert pool_csv.is_file()
    # 不应按「今天」命名（除非今天碰巧是 8/7）
    assert not (out / "股票明细" / f"股票明细_{date.today().isoformat()}.csv").exists() or trade_day == date.today().isoformat()

    text = stock_csv.read_text(encoding="utf-8-sig")
    assert "行情日期" in text.splitlines()[0]
    assert "数据日期" not in text.splitlines()[0]
    assert "生成时间" not in text.splitlines()[0]
    assert trade_day in text
    assert "沃森生物" in text

    pool_text = pool_csv.read_text(encoding="utf-8-sig")
    assert pool_text.splitlines()[0] == "股票代码,股票名称,市场,行情日期"


def test_same_day_overwrite(tmp_path: Path) -> None:
    block_dir = _make_blocknew(tmp_path)
    _write_name_file(tmp_path / "tdx" / "T0002" / "hq_cache" / "infoharbor_ex.code")
    out = tmp_path / "output"
    cfg = _base_cfg(block_dir, out)
    generate_pools(cfg, open_output=False)
    generate_pools(cfg, open_output=False)
    assert len(list((out / "股票明细").glob("股票明细_*.csv"))) == 1
    assert len(list((out / "测试池").glob("*.csv"))) == 1


def test_missing_name_left_blank(tmp_path: Path) -> None:
    block_dir = _make_blocknew(tmp_path)
    name_path = tmp_path / "tdx" / "T0002" / "hq_cache" / "infoharbor_ex.code"
    name_path.parent.mkdir(parents=True, exist_ok=True)
    name_path.write_text("300142|沃森生物|x\n", encoding="gbk")

    out = tmp_path / "output"
    result = generate_pools(_base_cfg(block_dir, out), open_output=False)
    assert result.exported.missing_name_count == 1
    rows = (out / "股票明细" / "股票明细_2026-08-07.csv").read_text(encoding="utf-8-sig").splitlines()
    hit = [r for r in rows if r.startswith("688019,")]
    assert hit
    assert hit[0].startswith("688019,,SH")
