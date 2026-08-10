# TdxQuant 写入自定义板块（读写解耦）

日期：2026-08-10  
状态：已落地

## 结构

```text
src/poolkit/     # 只读：解析 blocknew → 导出
src/tdxwrite/    # 可选写：TdxQuant 适配器 → 客户端板块
  codes.py       # 代码规范化
  naming.py      # 票池_/策略_/买卖_ 提示
  paths.py       # 安装目录 / tqcenter 定位
  adapter.py     # BlockWriter + TdxQuantWriter
  service.py     # write_block / probe_tqcenter
  cli.py         # uv run tdxwrite
  gui.py         # 写入板块.bat
```

## 运行

```text
uv sync --extra tdxquant
uv run tdxwrite --block-code PC_TEST --block-name 票池_测试写入 --stocks 000001.SZ --show
# 或双击 写入板块.bat
```

## 边界

- `poolkit` 不依赖 `tdxwrite`，也不 `import tqcenter`
- numpy/pandas 在 optional-extra `tdxquant`，避免只做导出时强制安装
- 本机 API 参数为 `stock_list`
