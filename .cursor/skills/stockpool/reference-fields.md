# 字段与命名标准（须镜像）

## 命名（硬约束）

格式：`{层级}_{名称}`

| 层级标签 | key | 说明 |
|----------|-----|------|
| 票池 | pool | 必填归属；poolkit 按票池建 `output/{短名}/` |
| 策略 | strategy | 可选多值 |
| 观测 | observe | 选股可用；`output/select/观测/` |
| 买卖 | trade | 可选多值（标注，非交易） |

- `block_name` = 显示名；`block_code` = 英文数字 ID（如 `PC_MACDLZH`）。
- TQ 股票代码：`000001.SZ`；API 写入参数名 **`stock_list`**。
- 自定义板块约 **400** 上限；批量 create 前估存量。
- 多值分隔默认 `｜`（`export.multi_value_sep`）。

## poolkit 导出列

**股票明细**：股票代码、股票名称、市场、代码全称、所属票池、所属策略、所属买卖、所属票池_含挂载、行情日期  

**板块清单**：板块全名、层级、层级键、短名称、板块ID、成分数量、行情日期、状态、原因  

**票池目录内成分**：股票代码、股票名称、市场、行情日期  

**无票池股票**：股票代码、股票名称、市场、代码全称、所属策略、所属买卖、说明  

## tdxselect 导出列（精简版，须对齐）

**公式成分** `DETAIL`：股票代码、股票名称、TQ代码、层级、公式名称、板块ID、行情日期  

**选股汇总** `SUMMARY`：行情日期、选股范围名称、选股范围ID、选股范围成分数、层级、公式名称、板块ID、入选数量、本地文件、客户端写入、备注  

**选股范围** `UNIVERSE`：行情日期、选股范围名称、选股范围ID、成分数量、数据来源、状态、原因  

**选股明细** `STOCK_ROLLUP`：股票代码、股票名称、TQ代码、所属票池、所属策略、所属观测、所属买卖、行情日期  

推导约定：`板块全名={层级}_{公式名称}`；市场/代码全称可由 TQ代码 拆出。

路径：`output/select/{层级}/{公式}/{公式}_{日期}.csv`；另有 `选股汇总_*`、`选股范围_*`、`选股明细_*`、`运行报告_*.txt`。

## 默认 select 公式示例（须本机通达信已存在同名条件选股）

```yaml
formulas:
  pool:
    - { name: "MACD红1区", arg: "", block_code: "PC_MACDH1" }
    - { name: "MACD红2区", arg: "", block_code: "PC_MACDH2" }
    - { name: "MACD红3区", arg: "", block_code: "PC_MACDH3" }
    - { name: "MACD绿1区", arg: "", block_code: "PC_MACDG1" }
    - { name: "MACD绿2区", arg: "", block_code: "PC_MACDG2" }
    - { name: "MACD绿3区", arg: "", block_code: "PC_MACDG3" }
    - { name: "MACD绿转红", arg: "", block_code: "PC_MACDLZH" }
  strategy: []
  observe: []
  trade: []
```

公式源码不在仓库；可改配置换名，但须本机有对应公式。
