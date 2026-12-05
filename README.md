# 自贸试验区设立与同城企业境外收入差距：可复现数据包

**Replication Package: PFTZ Establishment and the Within-City Overseas-Revenue Gap**

版本 / Version: 1.0.4（2026-12-05）

公开版本 / Public release: https://github.com/GK0421/pftz-replication-package/releases/tag/v1.0.4

## 1. 数据可得性与合规边界 / Data Availability and Compliance

本包分为**公开代码包**与**内审完整包**。

- **公开包**：`data/public/pftz_city_batches.csv`（公开政策表）、`data/public/sample_synthetic.csv`（50 行合成样本，仅用于检查代码语法）、`code/`、`output/` 的空目录与 `README`。公开包**不包含** CSMAR 原始数据、清洗面板、企业层面派生结果或可反推企业记录的表格。
- **内审完整包**：在 `data/raw_csmar/` 放置 CSMAR 统一面板，在 `data/derived/` 放置清洗面板、`size_pre.csv`、`bank_panel.csv`、`panel_keepST.csv` 与 `verified_stats.json`。这些目录已被 `.gitignore` 排除，**不得提交到公开仓库**，仅按期刊编辑部要求加密或受限传输。

CSMAR（国泰安）数据受商业许可约束。代码采用 MIT 协议；**商业数据不适用 MIT 协议，也不得再分发**。

## 2. 目录 / Structure

```text
04_可复现数据包/
├── README.md
├── LICENSE
├── .gitignore
├── requirements.txt
├── 00_master.py
├── data/
│   ├── public/
│   │   ├── pftz_city_batches.csv
│   │   └── sample_synthetic.csv
│   ├── raw_csmar/          # internal only, gitignored
│   └── derived/            # internal only, gitignored
├── code/
│   ├── common.py
│   ├── 01_clean_panel.py
│   ├── 02_table1_desc.py
│   ├── 03_table2_3_baseline.py
│   ├── 04_table4_5_event_robust.py
│   ├── 05_table6_7_8_mech_long.py
│   ├── 06_ppml_and_boottest.do
│   ├── 07_make_figures.py
│   └── 08_verify_replication.py
└── output/
    ├── tables/
    ├── figures/
    └── logs/
```

### 论文表号与脚本对应 / Paper-to-code mapping

| 论文表 | 脚本 | 输出 |
|---|---|---|
| 表 4 描述性统计 | `02_table1_desc.py` | `output/tables/table4_descriptives.csv`、`table4_ownership_balance.csv` |
| 表 5 基准 DDD | `03_table2_3_baseline.py` | `table5_baseline.csv` |
| 表 6 分所有制 DiD | `03_table2_3_baseline.py` | `table6_ownership.csv` |
| 表 7 事件研究 | `04_table4_5_event_robust.py` | `table7_event.csv` |
| 表 8 稳健性矩阵 | `04_table4_5_event_robust.py` | `table8_robustness.csv`、`table8_stacked.csv` |
| 表 9 规模异质性（含连续规模交互） | `05_table6_7_8_mech_long.py` | `table9_size.csv` |
| 表 10 银行贷款 | `05_table6_7_8_mech_long.py` | `table10_bank.csv` |
| 表 11 长窗口 | `05_table6_7_8_mech_long.py` | `table11_long.csv` |
| 表 11 PPML / 野聚类自助 | `06_ppml_and_boottest.do` | Stata 日志（外部锁定） |


### 期刊稿与博士论文表号对照 / Journal vs. dissertation table map

| 期刊投稿稿表 | 博士论文表 | 输出脚本 |
|---|---|---|
| 表 1 描述性统计 | 表 4 | `02_table1_desc.py` |
| 表 2 基准 DDD | 表 5 | `03_table2_3_baseline.py` |
| 表 3 分所有制 DiD | 表 6 | `03_table2_3_baseline.py` |
| 表 4 事件研究 | 表 7 | `04_table4_5_event_robust.py` |
| 表 5 稳健性（含堆叠式分批 DDD） | 表 8 | `04_table4_5_event_robust.py` |
| 表 6 规模异质性（含连续规模交互） | 表 9 | `05_table6_7_8_mech_long.py` |
| 表 7 银行贷款 | 表 10 | `05_table6_7_8_mech_long.py` |
| 表 8 长窗口 | 表 11 | `05_table6_7_8_mech_long.py` |

> 期刊稿表号用于配发短文；博士论文表号用于本地终稿。两套表号不同，但锁定系数与对账值完全一致。

脚本文件名沿用“表 1/2/3”的内部编号，实际输出按论文最终表号命名，避免与论文表 1 政策表混淆。

## 3. 运行 / How to Run

### 3.1 完整内审包

```bash
python -m pip install -r requirements.txt
python 00_master.py
```

`00_master.py` 依次执行清洗、描述统计、基准/分所有制、事件研究/稳健性（含堆叠式分批 DDD）、规模异质性与连续规模交互、长窗口、绘图与对账。输出写入 `output/tables/`、`output/figures/`、`output/logs/`。若 `data/raw_csmar/S1_统一面板.parquet` 存在，`01_clean_panel.py` 会重建清洗面板；否则会自动复制合成样本并进入 **SMOKE_ONLY** 语法试跑。

### 3.2 公开包语法试跑

公开包不含 CSMAR 数据。直接运行：

```bash
python 00_master.py
```

脚本会复制 `sample_synthetic.csv` 到 `data/derived/`，执行尽可能多的代码路径。合成样本只有 50 行，不能用于估计论文结果；`output/logs/replication_verify.json` 会标记 `SMOKE_ONLY`，不会伪造锁定系数。

### 3.3 Stata 伴随脚本

`code/06_ppml_and_boottest.do` 需要 Stata 17+、`ppmlhdfe` 与 `boottest`。在包根目录运行：

```bash
stata -b do code/06_ppml_and_boottest.do
```

该脚本复现表 11 第 (3) 列 PPML 长窗口与短窗口野聚类自助。Python 端将 PPML 标记为 `locked_external_stata_ppml`，不使用替代估计量冒充。

本地 Stata 18 实测：`ppmlhdfe` 长窗口系数 0.2999、短窗口 LPM 系数 0.0731993；`boottest` 在多重高维固定效应下报 r(198)（`boottest` 不支持多组 absorbed FE 的约束重估），脚本已捕获并明确提示，不伪称自助 p 值已重跑。


## 4. 对账 / Verification

`code/08_verify_replication.py` 将重跑输出与 `data/derived/verified_stats.json` 逐项比较，输出 `output/logs/replication_verify.json`。完整内审包本次实跑结果为：

- `status: FULL_REPLICATION`
- `checks: 37`
- `total_failures: 0`
- 表 11 第 (3) 列 PPML 标记 `locked_external_stata_ppml`
- 表 8 新增堆叠式 DDD（口径 A/B；当前城市与冻结城市两种聚类）
- 表 9 新增中位数分组全交互差异与连续规模交互（含 `NegSize×year` 控制）

对账容差为系数/标准误 0.0006（论文三位小数舍入范围内）；不修改锁定系数，不用合成数据替代真实结果。

## 5. 公开政策表 / Public Policy Table

`data/public/pftz_city_batches.csv` 覆盖 2013—2023 年七批自贸试验区政策暴露，字段包括：

`city_code, city_name, pftz_name, batch, approval_year, first_treatment_year, site, source_document, source_note`

- 城市为论文“政策前冻结注册城市”口径；`site` 保留公开片区名称。
- 已核实文号直接列出；同批未逐城列文号的，写“国务院同批批复”，并以国务院公报为准。
- 海南 2018 年全岛政策单列一行（`460000`），估计样本无匹配制造业企业时不影响回归。
- 本表不含企业数据，可公开发布。

## 6. 复现环境 / Environment

- Python 3.11
- pandas 3.0.1, numpy 2.4.3, pyfixest 0.60.0, matplotlib 3.10.8, scipy 1.17.1, statsmodels 0.14.6, pyarrow 24.0.0
- Stata 17+（仅 `06_ppml_and_boottest.do`）
- 随机种子：合成样本 `20261203`；安慰剂日志见原始内审包 `reinforce_log.json`。

## 7. 引用与联系 / Citation and Contact

如使用本包，请引用论文与本文档。公开仓库不包含个人联系方式；审稿问题请通过期刊系统或仓库 Issue 联系。

## 8. 已知边界 / Known Limitations

- CSMAR 原始数据、清洗面板与企业级派生表不公开，公开包只能做语法试跑。
- 表 11 PPML 与部分银行/锁定结果依赖 Stata 或锁定输出，Python 端明确标记为外部锁定，不伪造。
- 政策表为论文估计口径的公开整理，不替代国务院公报原文；引用具体文号时请以公报为准。
- 本包不重新论证论文识别假设；复现的是论文锁定规格，不改变研究设计。

## 9. 双盲评审提示 / Double-Blind Review Note

公开仓库地址包含账号名 `GK0421`，具有个人标识。**匿名评审阶段请勿把仓库链接写入正文、脚注、致谢或数据声明**；送审稿只需平实写明“代码、公开政策底表与复现说明已备妥，可按编辑部要求提供”。论文正式录用后再补公开 URL/DOI。

The public repository URL contains the account name `GK0421`. Do **not** include it in a blinded manuscript, footnote, acknowledgment, or data statement. State only that code and the public policy table are available on request; add the URL/DOI after acceptance.
