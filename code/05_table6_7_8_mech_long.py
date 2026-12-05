# -*- coding: utf-8 -*-
"""Paper Tables 9-11: size heterogeneity, bank relations, long window."""
import sys, json, os
os.environ["NUMBA_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"
from pathlib import Path
import numpy as np
import pandas as pd
import pyfixest as pf
from scipy import stats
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
    mfg = mfg.merge(sp[["stkcd6", "size_pre"]], on="stkcd6", how="left")
    med = early["size_pre"].median()
    early["small"] = (early["size_pre"] <= med).astype(float)
    for grp, name in [(1, "small"), (0, "nonsmall")]:
        d = early[early["small"] == grp]
        r = est(d, "pos_ov ~ tx | stkcd6 + cy + own_yr", "tx")
        rows.append({"table": "table9", "sample": name, **r})

    # Formal small/non-small interaction on the unified early-cohort sample.
    d_int = early.dropna(subset=["size_pre", "pos_ov", "tx"]).copy()
    d_int["tx_small"] = d_int["tx"] * d_int["small"]
    d_int["city_year_small"] = d_int["city_y"].astype(str) + "_" + d_int["year"].astype(str) + "_" + d_int["small"].astype(str)
    d_int["own_year_small"] = d_int["NonSOE_pre"].astype(str) + "_" + d_int["year"].astype(str) + "_" + d_int["small"].astype(str)
    m_int = pf.feols("pos_ov ~ tx + tx_small | stkcd6 + city_year_small + own_year_small",
                     data=d_int, vcov={"CRV1": "city_y"})
    rows.append({"table": "table9", "sample": "difference",
                 "coef": float(m_int.coef().get("tx_small", np.nan)),
                 "se": float(m_int.se().get("tx_small", np.nan)),
                 "p": float(m_int.pvalue().get("tx_small", np.nan)),
                 "N": int(m_int._N), "G": int(d_int["city_y"].nunique()), "status": "ok"})

    # Continuous negative-size interaction, with year-by-size controls.
    def _continuous(d, label):
        d = d.dropna(subset=["size_pre", "pos_ov", "tx"]).copy()
        mean_size = float(d["size_pre"].mean())
        d["post"] = ((d["g_pre"].notna()) & (d["year"] > d["g_pre"])).astype(int)
        d["negsize"] = -(d["size_pre"] - mean_size)
        d["tx"] = d["post"] * d["NonSOE_pre"]
        d["tx_negsize"] = d["tx"] * d["negsize"]
        d["post_negsize"] = d["post"] * d["negsize"]
        years = sorted(d["year"].unique())
        cols = []
        for y in years[1:]:
            c = f"neg_y_{y}"
            d[c] = d["negsize"] * (d["year"] == y).astype(int)
            cols.append(c)
        f = "pos_ov ~ tx + tx_negsize + post_negsize + " + " + ".join(cols) + " | stkcd6 + cy + own_yr"
        try:
            m = pf.feols(f, data=d, vcov={"CRV1": "city_y"}, fixef_rm="none",
                         collin_tol=1e-9, demeaner_backend="numba")
            return {"table": "table9", "sample": label, "status": "ok",
                    "coef": float(m.coef().get("tx", np.nan)),
                    "se": float(m.se().get("tx", np.nan)),
                    "p": float(m.pvalue().get("tx", np.nan)),
                    "interaction_coef": float(m.coef().get("tx_negsize", np.nan)),
                    "interaction_se": float(m.se().get("tx_negsize", np.nan)),
                    "interaction_p": float(m.pvalue().get("tx_negsize", np.nan)),
                    "N": int(m._N), "G": int(d["city_y"].nunique()),
                    "mean": float(m._data["pos_ov"].mean()),
                    "adj_r2": float(getattr(m, "_adj_r2", np.nan)),
                    "mean_size_pre": mean_size, "n_year_controls": len(cols)}
        except Exception as e:
            return {"table": "table9", "sample": label,
                    "status": f"failed:{type(e).__name__}:{str(e)[:80]}"}

    rows.append(_continuous(early, "continuous"))
    rows.append(_continuous(mfg, "continuous_baseline"))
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
