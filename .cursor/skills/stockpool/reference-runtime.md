# 运行期：人检查清单 + Agent 执行边界

## 人：开机 / 按需检查

1. 通达信已启动并登录（要写板块或跑选股时）。
2. `config.yaml` 存在且 `install_dir` / `blocknew_dir` 指向本机。
3. 需要的条件选股公式已在通达信公式管理器中（名称与配置一致）。
4. 选股范围自定义板块存在（默认 `XZFW` /「选择范围」）。
5. 看结果：
   - 整理：`output/股票明细/`、`output/{票池}/`、`板块清单.csv`
   - 选股：`output/select/`（明细总表、汇总、范围、运行报告）

## 人：常用操作

| 目的 | 做法 |
|------|------|
| 只整理导出 | `生成票池.bat` 或 `uv run poolkit generate` |
| 选股只看本地 | `选股票池.bat` 或 `tdxselect run --dry-run` |
| 选股并写客户端 | `选股票池.bat --write` 或 `tdxselect run`（无 dry-run） |
| 历史日回放 | `tdxselect run --trade-date YYYY-MM-DD`（**绝不**写板块） |
| 单独写/测板块 | `tdxwrite` / `写入板块.bat`（显式任务） |

## Agent：允许自动执行（低风险）

- 读仓库代码/文档；改代码与测试（遵守红线）。
- `uv sync` / `uv sync --extra tdxquant`；`pytest`。
- `poolkit generate --no-open`（只写 `output/`）。
- `tdxselect run --dry-run`；带 `--trade-date` 的历史仅本地。
- `tdxwrite --probe-only`（若存在，仅探测不写成分）。

## Agent：必须用户明确同意后才执行

- 任何会 `create_sector` / `send_user_block` 的命令（含 `tdxselect` 非 dry-run、`--write`、`写入板块.bat`）。
- `--clear`、清空成分、批量覆盖多板块、删除客户端板块。
- 提交 git（仅用户要求时）；push 更要明确要求。
- 改本机通达信目录下的文件（应用不直接改 blocknew；禁止手改扫盘）。

## Agent：禁止

- 交易类 API / 模块 / 脚本 / 依赖。
- 让 poolkit 默认写回通达信。
- 提交 `config.yaml`、密钥、本机绝对路径。
- 未改约定文档就改命名规则或导出列语义。
- 把历史选股结果写入通达信板块。

## 决策速查

```text
只要导出 → 只动 poolkit
建/改客户端板块 → tdxwrite，命名过约定
条件选股 → tdxselect；默认最新；历史仅本地
要下单 → 拒绝
```
