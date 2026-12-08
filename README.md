# 千问研究轨留存包（2026-12-08）

> 用途：防止 QwenWork 平台工作区（临时目录 `C:\Users\Administrator\.qwenworkcn\workspace\2026-12-02\...`）停用后丢失分析能力。
> 本包只含**核心脚本 + 可复算底稿**，不是千问 175 个脚本的全量复制。复制日期 2026-12-08。

## 一、运行环境

| 项 | 值 |
|---|---|
| Python | 3.12.12 |
| 关键库 | pandas 3.1.2、numpy 2.5.5 |
| 工作目录 | 本目录（读底稿用相对路径；读源表由 `paths.py` 统一解析） |
| 依赖源表 | 原始 xlsx 不在包内（体积原因）；路径由 `paths.py` 解析：环境变量 `QWEN_DATA_DIR` → 相对 `../../数据/202610` → 原 D 盘默认 |
| 安装依赖 | 本目录 `requirements.txt`：`pip install -r requirements.txt`（只需 pandas） |

> 注意：WB 生产链是 Python 3.13 + 零 pandas，**不要**用 WB 环境跑这些脚本。本包用千问 3.12 环境。
> **换电脑注意**：8 个换期脚本的路径已集中到 `paths.py`（2026-12-08 改造），不再写死 D 盘。换机只需设一个环境变量 `QWEN_DATA_DIR` 指向本期数据目录；彻底离线复算可只跑 5 个纯底稿脚本。**跨机完整步骤见项目根 `跨机安装运行手册_P1_P2_20261208.md`。**
> **零漂移实测**：改造前后用同一 pandas 环境重跑，7 件底稿 MD5 逐位一致（claims_cube / drill_data / drill_out / decomp_out / nov_trend / nov_struct2 / cube_chk）。

## 二、文件清单与职责

### 核心脚本（14 个）
| 脚本 | 职责 |
|---|---|
| `claims_cube.py` | 从平台表抽取理赔立方（报案/立案/结案/赔款），生成 `claims_cube.json` |
| `claims_bench.py` | 公司级对标基准（件均/结案/LR），读 `fcx.json` / `dash.json` |
| `claims_deep.py` | 理赔深度分析主链 |
| `claims_audit.py` | 理赔数据审计 |
| `drill_build.py` | 下钻归因构建（结案强度≈频率、两把尺子），读 `claims_cube.json` / `drill_data.json` / `fcx_codemap.json` |
| `render_v2.py` | 深度报告 HTML 渲染，读 `drill_data.json` / `peer_newrenew.json` |
| `drill_html.py` | 下钻 HTML 渲染，读 `drill_data.json` |
| `decomp.py` | LR 价/频/损三因子分解，读 `claims_cube.json` / `decomp_out.txt` |
| `nov_extract.py` | 11 月承保统计取数（月签单块），读 `nov_trend.txt` |
| `nov_struct2.py` | 11 月结构分析 |
| `nowcast.py` | 趋势推演 |
| `city_drill.py` | 地市下钻 |
| `peer_newrenew.py` | 同业新车/续保对比 |
| `make_handover.py` | 交接材料生成，读 `dash.json` |
| `paths.py` | **统一数据路径配置**（本次新增）：换机只设 `QWEN_DATA_DIR` 一处；`python paths.py` 可自检选中了哪些源表 |

### 证据底稿（17 个）
- **互审引用过的核心件**：`drill_data.json`、`claims_cube.json`、`biz_full.json`、`bench_co.txt`、`decomp_out.txt`、`oct_coef.txt`
- **脚本输入**：`fcx.json`、`dash.json`、`fcx_codemap.json`、`peer_newrenew.json`、`nov_trend.txt`、`cube_chk.txt`、`claims_bench.txt`、`drill_out.txt`
- **辅助底稿**：`county_channel.json`、`model.json`、`nov_nev.json`

> 这些底稿是 12/7–12/8 三方互审复算的凭证，数字可独立重算。明细见项目根 `回千问_改进专题终稿互审回执_20261208.md`。

## 三、最小复算命令

**A. 纯底稿离线复算（不需源表，换机零配置，推荐先试）**：
```bash
cd <本目录>
python claims_bench.py    # 公司级基准 → claims_bench.txt
python claims_deep.py     # 理赔深度 → claims_deep.txt
python drill_html.py      # 下钻 HTML → outputs/
python render_v2.py       # 报告渲染 → outputs/
python make_handover.py   # 交接 JSON + MD5
```
> `claims_audit.py` 例外：它读 `outputs/202610_河北财险车险理赔深度分析报告.html`，该 HTML 不在包内，需先跑渲染脚本生成同名文件后才能跑。

**B. 换期重算（需源表 xlsx）**：
```bash
python paths.py           # 先自检：确认选中了正确的源表
python claims_cube.py     # 平台月报 → claims_cube.json
python drill_build.py     # 分车型解包 → drill_data.json
python decomp.py / nowcast.py / nov_extract.py / nov_struct2.py / city_drill.py / peer_newrenew.py
```
以上 8 个脚本的源表路径已统一由 `paths.py` 解析，**不再写死 D 盘**。换机只需：
```bash
set QWEN_DATA_DIR=D:\你的数据目录\202610     # Windows CMD
python paths.py                            # 自检源表
```
或把数据放到本包相对位置 `../../数据/202610/`，无需任何设置。

## 四、明确不迁移的边界

- 175 个脚本中的一次性探针（`chk_*`、`*_chk`、`d_probe`、`diag*`、`_bk_*`、`dump_names*` 等）——不迁
- `.qoder-input-files/` 平台附件暂存、`outputs/` 多版 HTML、`.bak`/`.b2` 临时文件——不迁
- `uwpl.json`（3.8MB）等非复算必需大 json——不迁

## 五、GitHub 仓库

`https://github.com/hjcbug76/hebei-claims-research`（本目录独立建仓，非 freeman 子目录）
