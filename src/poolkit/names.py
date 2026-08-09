"""从通达信行情缓存加载股票名称。"""

from __future__ import annotations

from pathlib import Path


def resolve_name_file(
    blocknew_dir: Path,
    name_file: Path | str | None = None,
) -> Path | None:
    """解析名称文件路径。

    优先使用显式 ``name_file``；否则从 ``blocknew_dir`` 上溯到名为
    ``T0002`` 的目录，再拼接 ``hq_cache/infoharbor_ex.code``。
    """
    if name_file is not None and str(name_file).strip():
        return Path(str(name_file)).expanduser()

    current = Path(blocknew_dir).expanduser().resolve()
    for candidate in (current, *current.parents):
        if candidate.name.upper() == "T0002":
            return candidate / "hq_cache" / "infoharbor_ex.code"
    return None


def load_stock_names(path: Path | str) -> dict[str, str]:
    """读取 ``infoharbor_ex.code``（GBK，``代码|名称|...``）→ ``{6位代码: 名称}``。"""
    p = Path(path)
    mapping: dict[str, str] = {}
    with p.open("r", encoding="gbk", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line or "|" not in line:
                continue
            code, name, *_rest = line.split("|")
            code = code.strip()
            name = name.strip()
            if len(code) == 6 and name:
                mapping[code] = name
    return mapping
