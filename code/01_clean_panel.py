# -*- coding: utf-8 -*-
"""Build the cleaned firm-year panel from the internal unified CSMAR panel.

Public users without data/raw_csmar/S1_统一面板.parquet get the synthetic
sample copied into data/derived/ so that downstream syntax checks can run.
"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw_csmar" / "S1_统一面板.parquet"
PUBLIC = ROOT / "data" / "public" / "sample_synthetic.csv"
OUTD = ROOT / "data" / "derived"
OUTD.mkdir(parents=True, exist_ok=True)

if not RAW.exists():
    df = pd.read_csv(PUBLIC, low_memory=False, dtype={"stkcd6": str})
    df.to_csv(OUTD / "panel_clean.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(columns=["stkcd6", "year", "city_y", "unstable", "mover"]).to_csv(
        OUTD / "aux_flags.csv", index=False, encoding="utf-8-sig")
    (OUTD / "_mode.txt").write_text("synthetic", encoding="utf-8")
    print("No raw CSMAR panel found; synthetic sample copied for smoke test.")
    sys.exit(0)

p = pd.read_parquet(RAW)
p["stkcd6"] = p["stkcd6"].astype(str).str.zfill(6)
p["year"] = pd.to_numeric(p["year"], errors="coerce").astype(int)
p["ov"] = pd.to_numeric(p["ov"], errors="coerce")
p["rev"] = pd.to_numeric(p["rev"], errors="coerce")
p["行业代码"] = p["行业代码"].astype(str)
p.loc[p["状态"] == "有年报但未列示境外分部", "ov"] = 0.0
p["ov_clean"] = p["ov"].clip(lower=0)
p["ov_share"] = np.where(p["rev"] > 0, p["ov_clean"] / p["rev"], np.nan)
p["pos_ov"] = np.where(p["ov_clean"].notna(), (p["ov_clean"] > 0).astype(float), np.nan)
p["ln_ov_pos"] = np.nan
_mask = p["ov_clean"] > 0
p.loc[_mask, "ln_ov_pos"] = np.log(p.loc[_mask, "ov_clean"])
p["ln1p_ov"] = np.log1p(p["ov_clean"])
p["ov_raw"] = p["ov_clean"]
p["tx"] = ((p["g_pre"].notna()) & (p["year"] > p["g_pre"])).astype(float) * p["NonSOE_pre"]
p["cy"] = p["city_y"].astype(str) + "_" + p["year"].astype(str)
p["own_yr"] = p["NonSOE_pre"].astype(str) + "_" + p["year"].astype(str)
p["批次组"] = np.where(p["g_pre"].isna(), "从未处理",
              np.where(p["g_pre"].isin([2013, 2015, 2017, 2018]), "早期批次",
              np.where(p["g_pre"].eq(2019), "2019批",
              np.where(p["g_pre"].eq(2020), "2020批", "2023批"))))
p["行业首字母"] = p["行业代码"].str[0]

flow = [{"step": "raw_unified_panel", "N": len(p), "firms": p["stkcd6"].nunique()}]
p = p[~p["行业首字母"].isin(["J", "K"])].copy()
flow.append({"step": "drop_finance_realestate", "N": len(p), "firms": p["stkcd6"].nunique()})
p["is_st"] = p["证券简称"].astype(str).str.contains("ST", case=False, na=False)
p = p[~p["is_st"]].copy()
flow.append({"step": "drop_ST", "N": len(p), "firms": p["stkcd6"].nunique()})
bad = (p["ov_share"] > 1) | (p["rev"] <= 0) | p["rev"].isna()
p = p[~bad].copy()
flow.append({"step": "drop_accounting_anomaly", "N": len(p), "firms": p["stkcd6"].nunique()})
for c in ["ov_share", "ln_ov_pos", "ov_raw"]:
    lo, hi = p[c].quantile(0.01), p[c].quantile(0.99)
    p[c + "_w"] = p[c].clip(lo, hi)
    lo2, hi2 = p[c].quantile(0.025), p[c].quantile(0.975)
    p[c + "_w25"] = p[c].clip(lo2, hi2)
flow.append({"step": "winsor_1_99", "N": len(p), "firms": p["stkcd6"].nunique()})

cols = ["stkcd6", "year", "city_y", "NonSOE_pre", "g_pre", "批次组",
        "ov_share", "ov_share_w", "ov_share_w25", "pos_ov",
        "ln_ov_pos", "ln_ov_pos_w", "ln_ov_pos_w25", "ln1p_ov", "ov_raw",
        "ov_raw_w", "ov_raw_w25", "tx", "cy", "own_yr", "行业代码", "行业首字母"]
p[cols].to_csv(OUTD / "panel_clean.csv", index=False, encoding="utf-8-sig")
pd.DataFrame(flow).to_csv(ROOT / "output" / "logs" / "cleaning_flow.csv", index=False, encoding="utf-8-sig")

# auxiliary firm flags
sw = p.groupby("stkcd6")["pos_ov"].apply(lambda x: (x.diff().abs() > 0).sum())
unstable = set(sw[sw >= 3].index)
mover = set(p.loc[p["迁址"] == 1, "stkcd6"]) if "迁址" in p.columns else set()
aux = p[["stkcd6", "year", "city_y"]].copy()
aux["unstable"] = aux["stkcd6"].isin(unstable).astype(int)
aux["mover"] = aux["stkcd6"].isin(mover).astype(int)
aux.to_csv(OUTD / "aux_flags.csv", index=False, encoding="utf-8-sig")
ascii = p[["stkcd6", "year", "city_y", "pos_ov", "tx", "cy", "own_yr", "批次组", "行业首字母"]].copy()
ascii.columns = ["firm", "year", "city", "pos", "tx", "cy", "own_yr", "cohort", "ind"]
ascii.to_csv(OUTD / "panel_ascii.csv", index=False, encoding="utf-8-sig")
(OUTD / "_mode.txt").write_text("full", encoding="utf-8")
print("Cleaned panel:", len(p), "obs,", p["stkcd6"].nunique(), "firms")
print("Unstable firms:", len(unstable), "Mover firms:", len(mover))
