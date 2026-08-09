# 票池整理

从通达信「自定义板块」只读解析股票范围，按命名规范整理成票池，并导出给 Excel 使用。

> **运行环境：仅支持 Windows。**  
> 依赖本机通达信目录、`.bat` 一键入口与 Windows 路径；不支持 macOS / Linux。

## 三步上手（不用写代码）

1. **改通达信板块名**（必须）  
   格式：`层级_名称`，例如：
   - `票池_MACD绿转红`
   - `策略_突破回踩`
   - `买卖_短线观察`  
   不符合该格式的板块会被跳过，并写在生成报告里。

2. **确认路径**  
   若还没有 `config.yaml`：复制 `config.example.yaml` 为 `config.yaml`，再改 `tdx.blocknew_dir`。  
   也可以双击「打开配置窗口.bat」用界面选择目录。

3. **生成**  
   双击 **`生成票池.bat`**（黑窗口为英文提示，成功/失败会弹出中文对话框）。主要看：
   - `股票明细/股票明细_YYYY-MM-DD.csv`（全量主表；日期=日线最新行情日）
   - `{票池短名}/{短名}_YYYY-MM-DD.csv`（每个票池一份；同行情日再生成会覆盖）
   - `板块清单.csv`、`生成报告.txt`（UTF-8，记事本可直接打开）

## 字段说明

| 列名 | 是否必填 | 说明 |
|------|----------|------|
| 股票代码 / 股票名称 / 市场 | — | 名称来自通达信 `hq_cache/infoharbor_ex.code`，缺失留空 |
| 所属票池 | 必填 | 可多个，用 `｜` 分隔 |
| 所属策略 | 可选 | 可多个 |
| 所属买卖 | 可选 | 可多个 |
| 行情日期 | — | 日线最后一根 K 线日期（默认 `vipdoc/sz/lday/sz000001.day`，周末多为上周五） |

没有归入任何「票池_*」的股票不会出现在主表，会记入报告。策略/买卖不单独建目录。

## 首次环境（仅一次）

本工具用 [uv](https://github.com/astral-sh/uv) 管理 Python 环境。若双击 bat 提示未安装 uv：

1. 打开 PowerShell，执行：  
   `irm https://astral.sh/uv/install.ps1 | iex`
2. 关闭并重新打开文件资源管理器/终端
3. 再双击 `生成票池.bat`

## 进阶（可选）

```text
uv sync
uv run poolkit generate
uv run poolkit gui
uv run pytest
```

## 注意

- **仅支持 Windows**（通达信客户端与 bat 入口均面向 Windows）。
- 只读通达信文件，不会写回板块。
- 默认层级：票池 / 策略 / 买卖，可在 `config.yaml` 的 `levels` 中扩展。
