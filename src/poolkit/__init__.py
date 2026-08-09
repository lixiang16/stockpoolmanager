"""票池整理：通达信自定义板块解析与导出。"""

from poolkit.config import AppConfig, load_config, save_config
from poolkit.generate import generate_pools

__all__ = [
    "AppConfig",
    "load_config",
    "save_config",
    "generate_pools",
    "main",
]


def main() -> None:
    from poolkit.cli import main as cli_main

    raise SystemExit(cli_main())
