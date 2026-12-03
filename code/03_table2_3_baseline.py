# -*- coding: utf-8 -*-
"""Paper Tables 5-6: baseline DDD and ownership sub-sample DiD."""
import sys
from pathlib import Path
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import TABLES, est, load_panel

p, mode = load_panel()
s = p[(p["批次组"] != "2019批") & (p["year"] <= 2019)].copy()
mfg = s[s["行业首字母"] == "C"].copy()
non = s[s["行业首字母"] != "C"].copy()

rows = []
for name, d in [("full", s), ("manufacturing", mfg), ("nonmanufacturing", non)]:
    r = est(d, "pos_ov ~ tx | stkcd6 + cy + own_yr", "tx")
    rows.append({"table": "table5", "sample": name, "term": "tx", **r})
pd.DataFrame(rows).to_csv(TABLES / "table5_baseline.csv", index=False, encoding="utf-8-sig")

rows = []
for own, name in [(1, "nonstate"), (0, "state")]:
    d = mfg[mfg["NonSOE_pre"] == own].copy()
    d["post"] = ((d["g_pre"].notna()) & (d["year"] > d["g_pre"])).astype(float)
    r = est(d, "pos_ov ~ post | stkcd6 + year", "post")
    rows.append({"table": "table6", "sample": name, "term": "post", **r})
pd.DataFrame(rows).to_csv(TABLES / "table6_ownership.csv", index=False, encoding="utf-8-sig")
print(f"Tables 5-6 written ({mode})")
