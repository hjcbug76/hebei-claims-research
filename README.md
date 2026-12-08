# 千问研究轨留存包（2026-12-08）

> 用途：防止 QwenWork 平台工作区（临时目录 `C:\Users\Administrator\.qwenworkcn\workspace\2026-12-02\...`）停用后丢失分析能力。
> 本包只含**核心脚本 + 可复算底稿**，不是千问 175 个脚本的全量复制。复制日期 2026-12-08。

## 一、运行环境

| 项 | 值 |
|---|---|
| Python | 3.12.12 |
| 关键库 | pandas 3.1.2、numpy 2.5.5 |
| 工作目录 | 本目录（脚本均用相对路径读本目录的底稿） |
| 依赖源表 | 原始 xlsx 在 `D:\河北财险行业分析工作台\数据\202610\`，本包不含源表（体积原因） |

> 注意：WB 生产链是 Python 3.13 + 零 pandas，**不要**用 WB 环境跑这些脚本。本包用千问 3.12 环境。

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

### 证据底稿（17 个）
- **互审引用过的核心件**：`drill_data.json`、`claims_cube.json`、`biz_full.json`、`bench_co.txt`、`decomp_out.txt`、`oct_coef.txt`
- **脚本输入**：`fcx.json`、`dash.json`、`fcx_codemap.json`、`peer_newrenew.json`、`nov_trend.txt`、`cube_chk.txt`、`claims_bench.txt`、`drill_out.txt`
- **辅助底稿**：`county_channel.json`、`model.json`、`nov_nev.json`

> 这些底稿是 12/7–12/8 三方互审复算的凭证，数字可独立重算。明细见项目根 `回千问_改进专题终稿互审回执_20261208.md`。

## 三、最小复算命令

```bash
cd "D:\河北财险行业分析工作台\docs\千问研究轨留存"
python drill_build.py     # 下钻归因（读本目录底稿）
python render_v2.py       # 报告渲染
```

源表更新后重跑 `claims_cube.py` 会重建 `claims_cube.json`（需平台表 xlsx 在约定路径）。

## 四、明确不迁移的边界

- 175 个脚本中的一次性探针（`chk_*`、`*_chk`、`d_probe`、`diag*`、`_bk_*`、`dump_names*` 等）——不迁
- `.qoder-input-files/` 平台附件暂存、`outputs/` 多版 HTML、`.bak`/`.b2` 临时文件——不迁
- `uwpl.json`（3.8MB）等非复算必需大 json——不迁

## 五、GitHub 仓库

`https://github.com/hjcbug76/hebei-claims-research`（本目录独立建仓，非 freeman 子目录）
