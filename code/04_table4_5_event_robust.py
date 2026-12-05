# -*- coding: utf-8 -*-
"""Paper Tables 7-8: event study and robustness matrix."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import pyfixest as pf
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import DATA_DERIVED, DATA_RAW, TABLES, est, load_panel, load_aux

p, mode = load_panel()
mfg = p[(p["批次组"] != "2019批") & (p["year"] <= 2019) & (p["行业首字母"] == "C")].copy()
early = mfg[mfg["g_pre"].isna() | (mfg["g_pre"] <= 2018)].copy()

# Policy-pre frozen city for the second clustering layer. Public/synthetic runs
# without the raw CSMAR panel simply skip this layer.
pre_path = DATA_RAW / "S1_统一面板.parquet"
if pre_path.exists():
    _pre = pd.read_parquet(pre_path, columns=["stkcd6", "pre_city"]).drop_duplicates("stkcd6")
    _pre["stkcd6"] = _pre["stkcd6"].astype(str).str.zfill(6)
    _pre["pre_city"] = _pre["pre_city"].astype(str).str.zfill(6)
    mfg = mfg.merge(_pre, on="stkcd6", how="left")
else:
    mfg["pre_city"] = np.nan
early["tau"] = np.where(early["g_pre"].notna(), early["year"] - (early["g_pre"] + 1), np.nan)
for b in [-4, -3, -2, 0, 1, 2, 3]:
    nm = f"ev_m{-b}" if b < 0 else f"ev_{b}"
    if b == -4:
        early[nm] = ((early["g_pre"].isin([2013, 2015, 2017, 2018])) & (early["tau"] <= -4)).astype(float) * early["NonSOE_pre"]
    elif b == 3:
        early[nm] = ((early["g_pre"].isin([2013, 2015, 2017, 2018])) & (early["tau"] >= 3)).astype(float) * early["NonSOE_pre"]
    else:
        early[nm] = ((early["g_pre"].isin([2013, 2015, 2017, 2018])) & (early["tau"] == b)).astype(float) * early["NonSOE_pre"]
ev = ["ev_m4", "ev_m3", "ev_m2", "ev_0", "ev_1", "ev_2", "ev_3"]
rows = []
try:
    m = pf.feols("pos_ov ~ " + " + ".join(ev) + " | stkcd6 + cy + own_yr", data=early,
                 vcov={"CRV1": "city_y"})
    for v in ev:
        rows.append({"table": "table7", "term": v,
                     "coef": float(m.coef().get(v, np.nan)), "se": float(m.se().get(v, np.nan)),
                     "p": float(m.pvalue().get(v, np.nan)), "N": int(m._N),
                     "G": int(early["city_y"].nunique()), "mean": float(early["pos_ov"].mean()),
                     "adj_r2": float(getattr(m, "_adj_r2", np.nan)), "status": "ok"})
except Exception as e:
    rows.append({"table": "table7", "term": "event_model", "status": f"failed:{type(e).__name__}:{str(e)[:80]}"})
pd.DataFrame(rows).to_csv(TABLES / "table7_event.csv", index=False, encoding="utf-8-sig")

aux = load_aux()
use = mfg.merge(aux, on=["stkcd6", "year", "city_y"], how="left")
for c in ["unstable", "mover"]:
    if c not in use.columns:
        use[c] = 0
use[["unstable", "mover"]] = use[["unstable", "mover"]].fillna(0)

rows = []
specs = [
    ("baseline", use, "pos_ov ~ tx | stkcd6 + cy + own_yr", "tx"),
    ("drop_unstable", use[use["unstable"] == 0], "pos_ov ~ tx | stkcd6 + cy + own_yr", "tx"),
    ("drop_mover", use[use["mover"] == 0], "pos_ov ~ tx | stkcd6 + cy + own_yr", "tx"),
    ("drop_shenzhen", use[use["city_y"].astype(str) != "440300"], "pos_ov ~ tx | stkcd6 + cy + own_yr", "tx"),
    ("drop_shanghai", use[use["city_y"].astype(str) != "310000"], "pos_ov ~ tx | stkcd6 + cy + own_yr", "tx"),
    ("drop_beijing", use[use["city_y"].astype(str) != "110000"], "pos_ov ~ tx | stkcd6 + cy + own_yr", "tx"),
]
use["post_start"] = ((use["g_pre"].notna()) & (use["year"] >= use["g_pre"])).astype(float) * use["NonSOE_pre"]
specs.append(("start_year", use, "pos_ov ~ post_start | stkcd6 + cy + own_yr", "post_start"))
allm = p[(p["year"] <= 2019) & (p["行业首字母"] == "C")].copy()
specs.append(("include_2019", allm, "pos_ov ~ tx | stkcd6 + cy + own_yr", "tx"))
specs.append(("industry_fe", use, "pos_ov ~ tx | stkcd6 + cy + own_yr + 行业代码^year", "tx"))
keep = DATA_DERIVED / "panel_keepST.csv"
if keep.exists():
    k = pd.read_csv(keep, low_memory=False, dtype={"stkcd6": str})
    k["stkcd6"] = k["stkcd6"].str.zfill(6)
    k = k.rename(columns={"pos": "pos_ov"})
    k["cy"] = k["city_y"].astype(str) + "_" + k["year"].astype(str)
    k["own_yr"] = k["NonSOE_pre"].astype(str) + "_" + k["year"].astype(str)
    specs.append(("keep_st", k, "pos_ov ~ tx | stkcd6 + cy + own_yr", "tx"))
for name, d, fml, term in specs:
    r = est(d, fml, term)
    rows.append({"table": "table8", "spec": name, "term": term, **r})
pd.DataFrame(rows).to_csv(TABLES / "table8_robustness.csv", index=False, encoding="utf-8-sig")
# Stacked DDD: clean batch stacks with stack-specific three-way FE.
def _make_stack(mode_stack):
    frames = []
    for g in [2013, 2015, 2017, 2018]:
        treated = mfg[mfg["g_pre"] == g]
        if mode_stack == "A":
            controls = mfg[mfg["g_pre"].isna()]
        else:
            controls = mfg[mfg["g_pre"].isna() | mfg["g_pre"].isin([2020, 2023])]
        d = pd.concat([treated, controls], ignore_index=True).dropna(subset=["pos_ov", "tx"]).copy()
        d["stack_id"] = g
        d["firm_stack"] = d["stack_id"].astype(str) + "_" + d["stkcd6"]
        d["city_year_stack"] = d["stack_id"].astype(str) + "_" + d["city_y"].astype(str) + "_" + d["year"].astype(str)
        d["own_year_stack"] = d["stack_id"].astype(str) + "_" + d["NonSOE_pre"].astype(str) + "_" + d["year"].astype(str)
        frames.append(d)
    return pd.concat(frames, ignore_index=True)

stack_rows = []
for mode_stack in ["A", "B"]:
    st = _make_stack(mode_stack)
    for cluster in ["city_y", "pre_city"]:
        if cluster == "pre_city" and st["pre_city"].isna().any():
            continue
        try:
            m = pf.feols("pos_ov ~ tx | firm_stack + city_year_stack + own_year_stack",
                         data=st, vcov={"CRV1": cluster})
            stack_rows.append({
                "table": "table8", "spec": f"stacked_{mode_stack}", "mode": mode_stack,
                "cluster": cluster, "coef": float(m.coef().get("tx", np.nan)),
                "se": float(m.se().get("tx", np.nan)), "p": float(m.pvalue().get("tx", np.nan)),
                "N": int(m._N), "G": int(st[cluster].nunique()),
                "mean": float(m._data["pos_ov"].mean()),
                "adj_r2": float(getattr(m, "_adj_r2", np.nan)), "status": "ok",
            })
        except Exception as e:
            stack_rows.append({"table": "table8", "spec": f"stacked_{mode_stack}",
                               "mode": mode_stack, "cluster": cluster,
                               "status": f"failed:{type(e).__name__}:{str(e)[:80]}"})
pd.DataFrame(stack_rows).to_csv(TABLES / "table8_stacked.csv", index=False, encoding="utf-8-sig")

print(f"Tables 7-8 written ({mode}); event_rows={len(ev)}, robustness_rows={len(rows)}, stacked_rows={len(stack_rows)}")
