from tdxwrite.codes import normalize_stock_code, normalize_stock_list
from tdxwrite.naming import naming_hint


def test_normalize_stock_code() -> None:
    assert normalize_stock_code("000001.SZ")[0] == "000001.SZ"
    assert normalize_stock_code("sz000001")[0] == "000001.SZ"
    code, warn = normalize_stock_code("600000")
    assert code == "600000.SH"
    assert warn is not None


def test_normalize_stock_list_dedupe() -> None:
    codes, _ = normalize_stock_list(["000001.SZ", "000001.sz", "600000.SH"])
    assert codes == ["000001.SZ", "600000.SH"]


def test_naming_hint() -> None:
    assert naming_hint("票池_测试") is None
    assert naming_hint("测试写入") is not None
