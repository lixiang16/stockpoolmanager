from pathlib import Path

from poolkit.annotate import annotate_stocks
from poolkit.classify import classify_blocks
from poolkit.config import AppConfig, LevelDef, MountDef, load_config
from poolkit.tdx_block import BlockMeta, StockCode


def _stock(raw: str) -> StockCode:
    market = {"0": "SZ", "1": "SH", "2": "BJ"}.get(raw[0], "UNK")
    code = raw[1:]
    return StockCode(market=market, code=code, symbol=f"{market}{code}", raw=raw)


def _cfg() -> AppConfig:
    return AppConfig(
        blocknew_dir=Path("."),
        levels=[
            LevelDef("pool", "票池", True),
            LevelDef("strategy", "策略", False),
            LevelDef("trade", "买卖", False),
        ],
        mounts=[MountDef(child="策略_回踩", parent="票池_MACD绿转红")],
    )


def test_strict_skip_and_accept() -> None:
    blocks = [
        (BlockMeta("票池_MACD绿转红", "P1"), [_stock("0300142")], None),
        (BlockMeta("自选ETF", "ZXETF"), [_stock("0159745")], None),
        (BlockMeta("策略_", "BAD"), [], None),
    ]
    result = classify_blocks(blocks, _cfg())
    assert len(result.accepted) == 1
    assert result.accepted[0].short_name == "MACD绿转红"
    assert len(result.skipped) == 2


def test_multi_pool_annotation() -> None:
    s = _stock("0300142")
    blocks = [
        (BlockMeta("票池_A", "PA"), [s], None),
        (BlockMeta("票池_B", "PB"), [s], None),
        (BlockMeta("票池_MACD绿转红", "P0"), [], None),
        (BlockMeta("策略_回踩", "ST"), [s], None),
    ]
    classified = classify_blocks(blocks, _cfg())
    annotated = annotate_stocks(classified, _cfg())
    assert len(annotated.stocks) == 1
    stock = annotated.stocks[0]
    assert stock.pools == ["票池_A", "票池_B"]
    assert stock.strategies == ["策略_回踩"]
    # 策略挂载到票池_MACD绿转红 后，展示列应并入
    assert "票池_MACD绿转红" in stock.pools_with_mount



def test_orphan_without_pool() -> None:
    blocks = [
        (BlockMeta("策略_单独", "ST"), [_stock("0300142")], None),
    ]
    classified = classify_blocks(blocks, _cfg())
    annotated = annotate_stocks(classified, _cfg())
    assert annotated.stocks == []
    assert len(annotated.orphan_no_pool) == 1


def test_load_config_roundtrip(tmp_path: Path) -> None:
    from poolkit.config import save_config

    p = tmp_path / "config.yaml"
    p.write_text(
        """
tdx:
  blocknew_dir: "E:/software/tdx/T0002/blocknew"
  name_file: ""
levels:
  - key: pool
    label: 票池
    required: true
  - key: strategy
    label: 策略
    required: false
export:
  dir: output
  formats: [csv]
""",
        encoding="utf-8",
    )
    cfg = load_config(p)
    assert cfg.levels[0].label == "票池"
    assert cfg.blocknew_dir == Path("E:/software/tdx/T0002/blocknew")
    assert cfg.name_file is None
    save_config(cfg, p)
    cfg2 = load_config(p)
    assert cfg2.name_file is None
    assert cfg2.blocknew_dir == cfg.blocknew_dir
