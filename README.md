# 票池整理

从通达信「自定义板块」只读解析股票范围，按命名规范整理成票池，并导出给 Excel 使用。

> **运行环境：仅支持 Windows。**  
> 依赖本机通达信目录、`.bat` 一键入口与 Windows 路径；不支持 macOS / Linux。

**Agent / 协作开发**：先读根目录 [AGENTS.md](AGENTS.md)，板块命名与上限见 [docs/板块约定.md](docs/板块约定.md)。  
跨设备空仓复现蓝图：[`.cursor/skills/stockpool/`](.cursor/skills/stockpool/)（与个人 `~/.cursor/skills/stockpool/` 双份同步）。

## 能力拆分

| 能力 | 入口 | 说明 |
|------|------|------|
| **读 / 导出** | `生成票池.bat` / `poolkit generate` | 只读 `blocknew`，写 `output/` |
| **写 / 入客户端** | `写入板块.bat` / `tdxwrite` | 可选，经 TdxQuant 写自定义板块 |
| **条件选股** | `选股票池.bat` / `tdxselect run` | 公式选股 → `output/select/`，并可覆盖板块 |

读写与选股解耦：不做写入也能整理导出；没有 `PYPlugins` 时不影响 `poolkit`。

## 三步上手（导出，不用写代码）

1. **改通达信板块名**（必须）  
   格式与上限见 [docs/板块约定.md](docs/板块约定.md)。示例：
   - `票池_MACD绿转红`
   - `策略_突破回踩`
   - `买卖_短线观察`  
   不符合规范的板块会被跳过；自定义板块总数常见上限约 **400** 个。

2. **确认路径**  
   若还没有 `config.yaml`：复制 `config.example.yaml` 为 `config.yaml`，再改 `tdx.blocknew_dir`。  
   也可以双击「打开配置窗口.bat」用界面选择目录。

3. **生成**  
   双击 **`生成票池.bat`**（黑窗口为英文提示，成功/失败会弹出中文对话框）。主要看：
   - `股票明细/股票明细_YYYY-MM-DD.csv`（全量主表；日期=日线最新行情日）
   - `{票池短名}/{短名}_YYYY-MM-DD.csv`（每个票池一份；同行情日再生成会覆盖）
   - `板块清单.csv`、`生成报告.txt`（UTF-8，记事本可直接打开）

## 写入自定义板块（可选）

1. 通达信已启动并登录；安装目录含 `PYPlugins\user`（TdxQuant）  
2. `config.yaml` 中配置 `tdx.install_dir`  
3. 任选：

**界面：** 双击 **`写入板块.bat`**

**命令行：**

```text
uv sync --extra tdxquant
uv run tdxwrite --probe-only --block-code PC_TEST --block-name 票池_测试写入
uv run tdxwrite --block-code PC_TEST --block-name 票池_测试写入 --stocks 000001.SZ 600000.SH --show
uv run tdxwrite --block-code PC_TEST --block-name 票池_测试写入 --clear
```

兼容旧入口：`uv run python scripts/tdxquant_write_block.py ...`（已转发到 `tdxwrite`）。

参考：[TdxQuant 简介](https://help.tdx.com.cn/quant/docs/markdown/mindoc-1cfsjkbf8f3is/)、[选股入板块示例](https://help.tdx.com.cn/quant/docs/markdown/mindoc-1h1525ci3mnkc/mindoc-1h15262vnafcc.html)。

## 条件选股（可选）

在 `config.yaml` 配置 `select:`（示例见 `config.example.yaml`）：选股范围自定义板块 + 按票池/策略/观测/买卖分类的公式列表。  
公式 `arg` **推荐留空**，运行时自动使用通达信公式管理器里该条件选股的**默认参数**；仅在需要覆盖默认时再填写（如 `120,0.5`）。  
**行情日期**优先取 TQ 最新日 K（与公式同源）；本地 `vipdoc` 日线仅作回退（未盘后下载时可能偏旧）。

```text
uv sync --extra tdxquant
uv run tdxselect run --dry-run                     # 最新行情，只写本地
uv run tdxselect run                               # 最新行情 + 覆盖通达信板块
uv run tdxselect run --trade-date 2026-08-07       # 历史日：仅本地，绝不写板块
```

双击 **`选股票池.bat`** 默认最新行情 dry-run；加 `--write` 才写客户端。加 `--trade-date YYYY-MM-DD` 为历史回放（**仅本地**，`--write` 无效）。历史 = 当前公式 + 当前选股范围成分 + 该日行情，不是公式/板块快照重放。

本地产出在 `output/select/`（各公式成分 / **选股明细总表** / 选股汇总 / 选股范围 / 运行报告）。  
选股 CSV 为**精简表头**（详见 [选股设计规格](docs/superpowers/specs/2026-08-10-macd七区选股票池-design.md) §4）：公式成分含代码/名称/TQ代码/层级/公式/板块ID/日期；选股明细为人读总表。

## 字段说明（poolkit 导出主表）

| 列名 | 是否必填 | 说明 |
|------|----------|------|
| 股票代码 / 股票名称 / 市场 | — | 名称来自通达信 `hq_cache/infoharbor_ex.code`，缺失留空 |
| 所属票池 | 必填 | 可多个，用 `｜` 分隔 |
| 所属策略 | 可选 | 可多个 |
| 所属买卖 | 可选 | 可多个（标注层级，非交易） |
| 行情日期 | — | 日线最后一根 K 线日期（默认 `vipdoc/sz/lday/sz000001.day`，周末多为上周五） |

没有归入任何「票池_*」的股票不会出现在主表，会记入报告。策略/买卖不单独建目录。选股侧字段见上一节规格，勿与本表混用。

## 首次环境（仅一次）

本工具用 [uv](https://github.com/astral-sh/uv) 管理 Python 环境。项目已配置清华 PyPI 镜像（`pyproject.toml` → `tool.uv.index`）。

若双击 bat 提示未安装 uv：

1. 打开 PowerShell，执行：  
   `irm https://astral.sh/uv/install.ps1 | iex`
2. 关闭并重新打开文件资源管理器/终端
3. 再双击 `生成票池.bat`

同步依赖：

```text
uv sync                 # 只读导出足够
uv sync --extra tdxquant  # 需要写入板块时再装 numpy/pandas
```

## 进阶

```text
uv run poolkit generate
uv run poolkit gui
uv run tdxwrite --help
uv run tdxselect run --dry-run
uv run pytest
```

## 注意

- **仅支持 Windows**（通达信客户端与 bat 入口均面向 Windows）。
- **默认只读**通达信文件；写入仅通过 `tdxwrite` / `tdxselect` / 对应 bat。
- 默认层级：票池 / 策略 / 观测 / 买卖，可在 `config.yaml` 的 `levels` 中扩展。
