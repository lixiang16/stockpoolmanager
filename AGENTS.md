# AGENTS.md — 票池整理（Agent 协作说明）

本文件是 Agent 进入本仓库的**冷启动入口**。多人/多 Agent 协作时先读这里，再按需打开专项文档。

## 1. 项目一句话

在 **Windows** 上只读解析通达信自定义板块（`blocknew`），按可配置层级整理票池并导出 CSV；可选经 **TdxQuant** 向客户端写入板块。读与写解耦。

## 2. 冷启动读序

1. 本文件 `AGENTS.md`
2. [README.md](README.md)（用户上手）
3. [docs/板块约定.md](docs/板块约定.md)（命名 / 上限 / 字段 — **硬约束**）
4. 按任务再打开 `docs/superpowers/specs/*.md`

## 3. 仓库地图

| 路径 | 职责 |
|------|------|
| `src/poolkit/` | **只读**：解析 cfg/blk → 注解 → 导出 `output/` |
| `src/tdxwrite/` | **可选写**：TdxQuant 适配器（`create_sector` / `send_user_block`） |
| `src/tdxselect/` | **条件选股**：TQ 公式 → `output/select/` CSV + 复用 `tdxwrite` 覆盖板块 |
| `scripts/` | bat 调用的 Python 薄入口、`write_bats.py` |
| `docs/` | 约定与设计规格 |
| `.cursor/skills/stockpool/` | 跨设备复现蓝图（与个人 skills 双份） |
| `config.example.yaml` | 配置模板；本机 `config.yaml` 已 gitignore |
| `output/` | 生成物（gitignore） |

## 4. 环境与命令

- 包管理：**uv**（已配清华镜像 `tool.uv.index`）
- Python：`>=3.12`
- 仅 Windows；依赖本机通达信目录

```text
uv sync                      # 只读导出
uv sync --extra tdxquant     # 需要写入/选股时（numpy/pandas）
uv run poolkit generate --no-open
uv run tdxwrite --probe-only --block-code PC_TEST --block-name 票池_测试写入
uv run tdxselect run                     # 最新行情 + 覆盖通达信板块
uv run tdxselect run --dry-run           # 仅本地
uv run tdxselect run --trade-date 2026-08-07   # 历史仅本地，不写通达信
uv run pytest
```

一键：`生成票池.bat` / `打开配置窗口.bat` / `写入板块.bat` / `选股票池.bat`

备用通达信全量板块（只读）：

```text
uv run poolkit export-blocks --blocknew-dir D:/TDX/T0002/blocknew --out-dir output/tdx_alt
```

一键：`生成票池.bat` / `打开配置窗口.bat` / `写入板块.bat` / `选股票池.bat` / `导出备用板块.bat`

## 5. 数据边界（Human Gate）

| 动作 | 允许 |
|------|------|
| 读 `T0002/blocknew`、`hq_cache`、`vipdoc` 日线 | ✅ |
| 写 `output/`、本仓库代码/文档 | ✅ |
| 经 `tdxwrite` 写客户端自定义板块 | ✅ 仅显式写入任务 |
| 行情/分时等**数据获取**（未来扩展） | ✅ 仅数据，须另开设计确认 |
| 默认 `poolkit generate` 写回通达信 | ❌ |
| 提交 `config.yaml`、密钥、本机绝对路径到公开仓库 | ❌（用 example） |
| **任何交易下单能力**（下单、撤单、持仓下单、自动买卖） | ❌ **严禁** |

**红线**：本仓库不接入、不封装、不依赖通达信/TdxQuant 的交易接口；不得新增交易相关模块、脚本或依赖。发现 PR/改动含交易能力一律拒绝。

架构级变更（读写边界、数据源替换、批量覆盖 blocknew）须先征得用户确认。

## 6. Agent 行为约定

- 改板块命名 / 导出列 / 行情日期逻辑前：先改 [docs/板块约定.md](docs/板块约定.md) 或对应 spec，再改代码。
- 中文用户文档与注释优先；提交信息简洁说明「为什么」。
- 验证：相关 `pytest` + 必要时对本机 `blocknew` 冒烟；声称完成须有命令证据。
- 高风险：删除板块、清空成分、`--clear`、批量 `tdxwrite` — 先确认。
- 勿编辑用户未要求的 markdown；本文件与板块约定除外（本次任务明确要求）。

## 7. 与通达信官方能力的关系

- 导出不依赖 TdxQuant；写入依赖 `PYPlugins/user/tqcenter` 且客户端已登录。
- 官方文档入口：[TdxQuant 简介](https://help.tdx.com.cn/quant/docs/markdown/mindoc-1cfsjkbf8f3is/)
- 本机 API 写入成分参数名为 **`stock_list`**（不是部分文档中的 `stocks`）。
- 可参考官方行情/板块/公式能力做**数据侧**扩展；**交易类 API 一律不在范围内**。

## 8. 快捷决策

- 「只要导出」→ 只动 `poolkit`，不要引入 tqcenter。
- 「建/改客户端板块」→ `tdxwrite`，显示名遵守板块约定。
- 「条件选股归档+覆盖」→ `tdxselect`（配置 `select:`）；默认最新行情并覆盖写板块；`--dry-run` 仅本地；`--trade-date` 历史仅本地且禁止写板块；`arg` 留空则用通达信公式默认参数；整次运行共用一次 TQ 会话；`poolkit` 仍不写通达信。
- 「周末生成日期」→ 行情日期来自日线最后一根 K，不是 `.blk` mtime。
- 「要不要加下单」→ **不要**；直接拒绝并指向本节红线。

## 9. stockpool 复现 Skill（跨设备）

权威副本：`~/.cursor/skills/stockpool/`；本仓镜像：`.cursor/skills/stockpool/`。  
空目录重建或扩展本项目时先读该 skill。字段/命名/红线/CLI 变更须按 skill 内 `SYNC.md` 回写**双份**。
