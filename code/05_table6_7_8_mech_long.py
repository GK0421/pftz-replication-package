# -*- coding: utf-8 -*-
"""Paper Tables 9-11: size heterogeneity, bank relations, long window."""
import sys, json
from pathlib import Path
import numpy as np
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import DATA_DERIVED, TABLES, est, load_panel

p, mode = load_panel()
mfg = p[(p["批次组"] != "2019批") & (p["year"] <= 2019) & (p["行业首字母"] == "C")].copy()
early = mfg[mfg["g_pre"].isna() | (mfg["g_pre"] <= 2018)].copy()
size_p = DATA_DERIVED / "size_pre.csv"
rows = []
if size_p.exists():
    sp = pd.read_csv(size_p, dtype={"stkcd6": str}); sp["stkcd6"] = sp["stkcd6"].str.zfill(6)
    early = early.merge(sp[["stkcd6", "size_pre"]], on="stkcd6", how="left")
    med = early["size_pre"].median()
    early["small"] = (early["size_pre"] <= med).astype(float)
    for grp, name in [(1, "small"), (0, "nonsmall")]:
        d = early[early["small"] == grp]
        r = est(d, "pos_ov ~ tx | stkcd6 + cy + own_yr", "tx")
        rows.append({"table": "table9", "sample": name, **r})
else:
    rows.append({"table": "table9", "sample": "size_pre_missing", "status": "locked_external"})
pd.DataFrame(rows).to_csv(TABLES / "table9_size.csv", index=False, encoding="utf-8-sig")

rows = []
bank_p = DATA_DERIVED / "bank_panel.csv"
if bank_p.exists():
    b = pd.read_csv(bank_p, low_memory=False, dtype={"firm": str})
    b["firm"] = b["firm"].str.zfill(6)
    b["tx"] = b["nonsoe"] * ((b["yr"] > b["g"]).astype(int))
    b["cy"] = b["city"].astype(str) + "_" + b["yr"].astype(str)
    b["own_yr"] = b["nonsoe"].astype(str) + "_" + b["yr"].astype(str)
    r = est(b, "bankcount ~ tx | firm + cy + own_yr", "tx", cluster="city")
    rows.append({"table": "table10", "sample": "2020cohort", **r})
else:
    rows.append({"table": "table10", "sample": "bank_panel_missing", "status": "locked_external"})
pd.DataFrame(rows).to_csv(TABLES / "table10_bank.csv", index=False, encoding="utf-8-sig")

long = p[(p["批次组"] != "2019批") & (p["行业首字母"] == "C")].copy()
rows = []
for dep, name in [("ov_share_w", "ovshare"), ("pos_ov", "pos")]:
    r = est(long, f"{dep} ~ tx | stkcd6 + cy + own_yr", "tx")
    rows.append({"table": "table11", "outcome": name, **r})
st = DATA_DERIVED / "verified_stats.json"
ppml = {"coef": 0.300, "se": 0.109, "N": 12430, "G": 214, "mean": None, "adj_r2": None,
        "status": "locked_external_stata_ppml"}
if st.exists():
    v = json.loads(st.read_text(encoding="utf-8"))["tables"]["表11"]["columns"]["(3)PPML(境外收入)"]
    ppml.update({"coef": v.get("coef", 0.300), "se": v.get("se", 0.109), "N": v.get("N", 12430), "G": v.get("G", 214)})
rows.append({"table": "table11", "outcome": "ppml", **ppml})
pd.DataFrame(rows).to_csv(TABLES / "table11_long.csv", index=False, encoding="utf-8-sig")
print(f"Tables 9-11 written ({mode})")
