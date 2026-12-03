# -*- coding: utf-8 -*-
"""Paper Table 4: descriptive statistics and ownership mean tests."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT, DATA_DERIVED, TABLES, load_panel

p, mode = load_panel()
if "批次组" not in p.columns:
    p["批次组"] = "从未处理"
s = p[(p["批次组"] != "2019批") & (p["year"] <= 2019)].copy()
mfg = s[s["行业首字母"] == "C"].copy()

size = DATA_DERIVED / "size_pre.csv"
if size.exists():
    sp = pd.read_csv(size, dtype={"stkcd6": str})
    sp["stkcd6"] = sp["stkcd6"].str.zfill(6)
    s = s.merge(sp[["stkcd6", "size_pre"]], on="stkcd6", how="left")
    mfg = mfg.merge(sp[["stkcd6", "size_pre"]], on="stkcd6", how="left")

variables = [("ov_share", "境外收入占比"), ("pos_ov", "报告正收入概率"),
             ("ln1p_ov", "ln(1+境外收入)"), ("ov_raw", "境外收入（元）")]
rows = []
for sample_name, d in [("全样本", s), ("制造业", mfg)]:
    for col, label in variables:
        x = pd.to_numeric(d[col], errors="coerce").dropna()
        if len(x) == 0:
            continue
        rows.append({"panel": "A", "variable": label, "sample": sample_name, "N": len(x),
                     "mean": x.mean(), "sd": x.std(), "p25": x.quantile(.25),
                     "median": x.median(), "p75": x.quantile(.75)})
    if "size_pre" in d.columns:
        x = pd.to_numeric(d["size_pre"], errors="coerce").dropna()
        if len(x):
            rows.append({"panel": "A", "variable": "企业规模ln(总资产)（企业层面）",
                         "sample": sample_name, "N": len(x), "mean": x.mean(), "sd": x.std(),
                         "p25": x.quantile(.25), "median": x.median(), "p75": x.quantile(.75)})
pd.DataFrame(rows).to_csv(TABLES / "table4_descriptives.csv", index=False, encoding="utf-8-sig")

brows = []
for col, label in variables:
    g1 = pd.to_numeric(mfg.loc[mfg["NonSOE_pre"] == 1, col], errors="coerce").dropna()
    g0 = pd.to_numeric(mfg.loc[mfg["NonSOE_pre"] == 0, col], errors="coerce").dropna()
    if len(g1) < 2 or len(g0) < 2:
        continue
    t, pv = stats.ttest_ind(g1, g0, equal_var=False)
    brows.append({"panel": "B", "variable": label, "nonstate_mean": g1.mean(),
                  "state_mean": g0.mean(), "diff": g1.mean() - g0.mean(), "t": t, "p": pv})
pd.DataFrame(brows).to_csv(TABLES / "table4_ownership_balance.csv", index=False, encoding="utf-8-sig")
print(f"Table 4 written ({mode}); rows={len(rows)}/{len(brows)}")
