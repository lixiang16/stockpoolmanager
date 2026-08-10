"""条件选股：本地 CSV 归档 + 通达信板块覆盖（与 poolkit 只读导出解耦）。"""

from tdxselect.service import run_select

__all__ = ["run_select"]
