---
name: stockpool
description: >-
  Blueprint to recreate or extend the Tongdaxin (通达信) stock-pool toolkit
  (poolkit read-export, tdxwrite sector write, tdxselect formula select).
  Use when rebuilding 票池整理 on a new machine/empty repo, or when changing
  block naming, CSV fields, TdxQuant write/select boundaries, or agent ops rules.
  Keywords: stockpool, 票池整理, blocknew, TdxQuant, tqcenter, tdxselect, poolkit.
---

# stockpool — 票池整理复现蓝图

## 成功标准（混合）

- **必须镜像**：读写边界、命名约定、导出字段、红线、CLI/bat 职责、验收清单。
- **允许自选**：内部函数拆分、测试编排细节——只要行为与字段对齐且测试通过。

## 何时读哪些文件

| 需要 | 打开 |
|------|------|
| 模块与数据流 | [reference-architecture.md](reference-architecture.md) |
| CSV / 命名 / 配置字段 | [reference-fields.md](reference-fields.md) |
| 通达信环境与已知坑 | [reference-environment.md](reference-environment.md) |
| 人操作 + Agent 允许/禁止 | [reference-runtime.md](reference-runtime.md) |
| 配置样例 | [samples/config.example.yaml](samples/config.example.yaml) |
| 双份同步 | [SYNC.md](SYNC.md) |

## 空目录重建步骤（Agent）

1. 确认目标为空目录或新 git 仓；**Windows only**；装好 **uv**。
2. 读完本文件 + 全部 `reference-*.md` + `samples/config.example.yaml`。
3. 搭工程：`pyproject.toml`（`requires-python >=3.12`，可选依赖 `tdxquant`=numpy/pandas，清华 `tool.uv.index`），包布局：
   - `src/poolkit/` — 只读解析 blocknew → 注解 → `output/`
   - `src/tdxwrite/` — TdxQuant `create_sector` / `send_user_block`（参数名 **`stock_list`**）
   - `src/tdxselect/` — 条件选股 → `output/select/` + 可选写板块
   - `scripts/` 薄入口 + 根目录 bat；`tests/`；`AGENTS.md`；`docs/板块约定.md`；`config.example.yaml`
4. **禁止**接入任何交易/下单 API。
5. 实现后跑验收（见下）；写客户端仅用户明确同意。
6. 完成后提醒用户：复制 `config.example.yaml` → `config.yaml`，填本机 `install_dir` / `blocknew_dir`。

## 硬红线（不可破）

- 不交易：下单、撤单、持仓下单、自动买卖 — 一律拒绝。
- `poolkit` **永不**写回通达信；写入只走 `tdxwrite` / `tdxselect` 显式写路径。
- 不提交本机 `config.yaml`、密钥、绝对路径进公开仓。
- 改命名 / 导出列 / 行情日期逻辑：先改 `docs/板块约定.md` 或 spec，再改代码。
- 历史选股 `--trade-date`：**只写本地**，禁止写通达信板块。
- 「买卖」是层级标签，不是交易能力。

## 验收（重建完成宣称前）

1. **必过**：`uv run --extra tdxquant pytest`（无通达信也应绿；优先 Python 3.13 若 3.12 遇 DLL 问题）。
2. **有通达信且已登录**：`poolkit generate --no-open`；可选 `tdxselect run --dry-run` 先看本地。
3. **写客户端**：`tdxselect run` / `选股票池.bat` 默认覆盖写板块；仅本地时显式 `--dry-run`。

## 同步义务

本仓与 `~/.cursor/skills/stockpool/` 双份；命中 [SYNC.md](SYNC.md) 触发表时必须提醒用户更新两边。
