# 环境与资源

## 硬需求

| 场景 | 需要 |
|------|------|
| 仅 `poolkit` 导出 | Windows；本机通达信 `T0002/blocknew`（及可选 hq_cache 名称表、vipdoc 日线） |
| `tdxwrite` / `tdxselect` | 另需 **TdxQuant / PYPlugins**（`PYPlugins/user/tqcenter`），客户端**已启动并登录** |

不强制通达信小版本一致；缺 tqcenter 则写入/选股失败并提示，不要伪造。

## 参考已验证环境（快照，非强制）

| 项 | 参考值 |
|----|--------|
| OS | Windows 10/11 |
| 安装根（形态） | `{盘符}:/software/tdx` 或自选；含 `TdxW.exe` |
| blocknew | `{install}/T0002/blocknew` |
| Quant | `{install}/PYPlugins/user/tqcenter.py`（或包目录） |
| 包管理 | **uv**；国内可用清华 PyPI index |
| Python | `>=3.12`；本机若 3.12 遇 `_overlapped`/`_socket` DLL 策略拦截，改用 **3.13** |
| 可选依赖 | `uv sync --extra tdxquant`（numpy/pandas，供 TQ） |

`TdxW.exe` 文件版本资源可能无意义（曾见 `1.0.0.1`）；以「能登录 + tqcenter 可 import」为准。

## 已知坑

1. **vipdoc 日线可能落后于 TQ**：选股行情日优先 TQ `get_market_data`，勿只信本地 day 文件。
2. **公式缺默认 arg**：部分 MACD 区公式需要参数；`arg: ""` 时应拉 `formula_get_info` 默认（如 `120,0.5`）。
3. **Python 3.12 + 安全软件**：可能阻断 asyncio/`unittest.mock`；重建与 CI 优先 3.13。
4. **send_user_block** 参数名是 `stock_list`，不是部分文档写的 `stocks`。
5. 本机 `config.yaml` gitignore；只提交 `config.example.yaml`。

## TQ 能力清单（写入/选股最低）

- `tq.initialize` / `tq.close`
- `create_sector`、`send_user_block`
- `formula_process_mul_xg`、`formula_get_info`（选股）
- `get_market_data`（选股行情日，推荐）
- 读取自定义板块成分（选股范围；失败可回退读 blocknew）
