"""打开配置窗口（供 bat 调用）。"""

from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    os.chdir(ROOT)
    sys.path.insert(0, str(ROOT / "src"))
    from poolkit.gui import run_gui

    run_gui(ROOT / "config.yaml")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
