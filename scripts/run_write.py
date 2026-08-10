"""bat 入口：打开写入 GUI。"""

from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    os.chdir(ROOT)
    sys.path.insert(0, str(ROOT / "src"))
    from tdxwrite.gui import run_write_gui

    run_write_gui(ROOT / "config.yaml")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
