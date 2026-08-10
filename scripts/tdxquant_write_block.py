"""兼容入口：转发到 tdxwrite CLI。"""

from __future__ import annotations

from tdxwrite.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
