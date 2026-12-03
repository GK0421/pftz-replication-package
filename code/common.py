# -*- coding: utf-8 -*-
"""Shared paths and estimation helpers for the replication package."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import pyfixest as pf
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
DATA_PUBLIC = ROOT / "data" / "public"
DATA_DERIVED = ROOT / "data" / "derived"
DATA_RAW = ROOT / "data" / "raw_csmar"
OUT = ROOT / "output"
TABLES = OUT / "tables"
FIGURES = OUT / "figures"
LOGS = OUT / "logs"
for p in (TABLES, FIGURES, LOGS, DATA_DERIVED):
    p.mkdir(parents=True, exist_ok=True)


def load_panel():
    p = DATA_DERIVED / "panel_clean.csv"
    if p.exists():
        df = pd.read_csv(p, low_memory=False, dtype={"stkcd6": str})
        df["stkcd6"] = df["stkcd6"].astype(str).str.zfill(6)
        df["year"] = pd.to_numeric(df["year"], errors="coerce").astype("Int64")
        mode = (DATA_DERIVED / "_mode.txt").read_text(encoding="utf-8").strip() if (DATA_DERIVED / "_mode.txt").exists() else "full"
        return df, mode
    s = DATA_PUBLIC / "sample_synthetic.csv"
    df = pd.read_csv(s, low_memory=False, dtype={"stkcd6": str})
    df["stkcd6"] = df["stkcd6"].astype(str).str.zfill(6)
    df["year"] = pd.to_numeric(df["year"], errors="coerce").astype("Int64")
    return df, "synthetic"


def load_aux():
    p = DATA_DERIVED / "aux_flags.csv"
    if p.exists():
        return pd.read_csv(p, dtype={"stkcd6": str})
    return pd.DataFrame(columns=["stkcd6", "year", "city_y", "unstable", "mover"])


def est(data, formula, term, cluster="city_y"):
    """Fit one FE model and return a tidy one-row dict; never raises."""
    try:
        dep = formula.split("~")[0].strip()
        d = data.dropna(subset=[dep, term]).copy()
        if len(d) < 80:
            return {"coef": np.nan, "se": np.nan, "p": np.nan, "N": len(d),
                    "G": d[cluster].nunique() if cluster in d else np.nan,
                    "mean": d[term].mean(), "adj_r2": np.nan,
                    "status": "skipped_small_sample"}
        m = pf.feols(formula, data=d, vcov={"CRV1": cluster})
        b = float(m.coef().get(term, np.nan))
        se = float(m.se().get(term, np.nan))
        p = float(m.pvalue().get(term, np.nan))
        return {"coef": b, "se": se, "p": p, "N": int(m._N),
                "G": int(d[cluster].nunique()), "mean": float(d[dep].mean()),
                "adj_r2": float(getattr(m, "_adj_r2", np.nan)),
                "status": "ok"}
    except Exception as e:
        return {"coef": np.nan, "se": np.nan, "p": np.nan, "N": len(data),
                "G": data[cluster].nunique() if cluster in data else np.nan,
                "mean": data[term].mean() if term in data else np.nan,
                "adj_r2": np.nan, "status": f"failed:{type(e).__name__}:{str(e)[:80]}"}


def save_json(obj, name):
    p = LOGS / name
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
    return p
