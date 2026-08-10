# 架构与业务

## 一句话

Windows 上整理通达信**自定义板块**：只读导出票池 CSV；可选经 TdxQuant 写入板块；可选条件选股归档。读与写解耦。

## 模块

```text
blocknew.cfg/.blk ──► poolkit ──► output/（股票明细、票池目录、板块清单）
                                      │
config select.formulas ──► tdxselect ──► output/select/ +（可选）tdxwrite
                                      │
显式写入任务 ──────────► tdxwrite ──► 客户端自定义板块
```

| 包 | 职责 | 依赖 TQ |
|----|------|---------|
| `poolkit` | 解析 cfg/blk、层级分类、挂载、行情日、导出 | 否 |
| `tdxwrite` | create_sector / send_user_block；探测安装目录 | 是（写入时） |
| `tdxselect` | 加载选股范围 → formula_process_mul_xg → CSV → 可选覆盖板块；整次共用一次 TQ 会话 | 选股需要 |

## 业务规则（要点）

- 板块显示名：`{层级}_{名称}`（票池/策略/观测/买卖）；无前缀严格跳过。
- 选股结果板块名：**不加**选股范围前缀（例 `票池_MACD绿转红`）。
- 多 `universes` = 语义 **S**：每个范围各跑全部公式；当前默认一套「选择范围」/`XZFW`。
- 空入选：仍写空 CSV；写客户端时仍 create + 空 `stock_list`。
- 公式 `arg` 空：用 `formula_get_info` 默认参数。
- 行情日：选股优先 TQ 日 K（如 `000001.SZ`），回退本地 vipdoc；poolkit 导出用日线最后一根。
- 历史：`--trade-date` = 当前公式 + 当前范围成分 + 截到该日行情；非公式/板块快照重放。

## 入口

| 用户 | 命令 |
|------|------|
| 整理导出 | `生成票池.bat` / `uv run poolkit generate` |
| 写板块 | `写入板块.bat` / `uv run tdxwrite ...` |
| 条件选股 | `选股票池.bat`（默认 dry-run；`--write` 写客户端；`--trade-date` 历史仅本地） |
| 配置 GUI | `打开配置窗口.bat`（若实现） |

## CLI 包名

`pyproject` scripts：`poolkit`、`tdxwrite`、`tdxselect`。项目名可叫 `poolkit`，技能名 `stockpool`。
