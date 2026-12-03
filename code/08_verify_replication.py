# -*- coding: utf-8 -*-
"""Compare reproduced tables with verified_stats.json and write replication_verify.json."""
import sys, json
from pathlib import Path
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import DATA_DERIVED, TABLES, LOGS

st = DATA_DERIVED / "verified_stats.json"
out = []
if not st.exists():
    mode = (DATA_DERIVED / "_mode.txt").read_text(encoding="utf-8").strip() if (DATA_DERIVED / "_mode.txt").exists() else "synthetic"
    result = {"status": "SMOKE_ONLY" if mode == "synthetic" else "NO_VERIFIED_STATS", "total_failures": 0, "checks": []}
else:
    v = json.loads(st.read_text(encoding="utf-8"))["tables"]
    def get(name, key):
        f = TABLES / name
        if not f.exists(): return None
        d = pd.read_csv(f)
        return d
    def cmp(table, key, got, exp, tol=0.0006):
        if got is None or pd.isna(got.get("coef", float("nan"))):
            out.append({"table": table, "key": key, "status": "not_reproduced", "expected": exp})
            return 0
        ok = abs(float(got["coef"]) - float(exp["coef"])) <= tol and abs(float(got["se"]) - float(exp["se"])) <= tol
        out.append({"table": table, "key": key, "status": "match" if ok else "mismatch",
                    "coef_reproduced": float(got["coef"]), "coef_expected": float(exp["coef"]),
                    "se_reproduced": float(got["se"]), "se_expected": float(exp["se"]),
                    "N_reproduced": int(got["N"]) if "N" in got and pd.notna(got["N"]) else None,
                    "N_expected": exp.get("N")})
        return 0 if ok else 1
    fails = 0
    # table5
    d = get("table5_baseline.csv", None)
    if d is not None:
        for sample, key in [("full", "全样本"), ("manufacturing", "制造业"), ("nonmanufacturing", "非制造业")]:
            r = d[d["sample"] == sample]
            fails += cmp("table5", sample, r.iloc[0] if len(r) else None, v["表5"]["columns"][key])
    # table6
    d = get("table6_ownership.csv", None)
    if d is not None:
        for sample, key in [("nonstate", "非国有企业"), ("state", "国有企业")]:
            r = d[d["sample"] == sample]
            fails += cmp("table6", sample, r.iloc[0] if len(r) else None, v["表6"]["columns"][key])
    # table7
    d = get("table7_event.csv", None)
    if d is not None:
        for term, key in [("ev_m4","ev_m4"),("ev_m3","ev_m3"),("ev_m2","ev_m2"),("ev_0","ev_0"),("ev_1","ev_1"),("ev_2","ev_2"),("ev_3","ev_3")]:
            r = d[d["term"] == term]
            exp = v["表7"]["terms"][key]
            fails += cmp("table7", term, r.iloc[0] if len(r) else None, {"coef": exp["coef"], "se": exp["se"]})
    # table8
    d = get("table8_robustness.csv", None)
    if d is not None:
        mapping = {"baseline":"基准","drop_unstable":"剔除75家披露开关企业","drop_mover":"剔除19家跨城迁址企业",
                   "drop_shenzhen":"剔除深圳","drop_shanghai":"剔除上海","drop_beijing":"剔除北京",
                   "start_year":"获批当年起计","include_2019":"含2019批全批次","industry_fe":"控制二位码行业×年份固定效应",
                   "keep_st":"保留ST/*ST/PT样本"}
        for spec, key in mapping.items():
            r = d[d["spec"] == spec]
            exp = next((x for x in v["表8"]["rows"] if x["setting"] == key), None)
            if exp:
                fails += cmp("table8", spec, r.iloc[0] if len(r) else None, exp)
    # table9
    d = get("table9_size.csv", None)
    if d is not None:
        for sample, key in [("small","小规模企业"),("nonsmall","非小规模企业")]:
            r = d[d["sample"] == sample]
            fails += cmp("table9", sample, r.iloc[0] if len(r) else None, v["表9"]["columns"][key])
    # table10
    d = get("table10_bank.csv", None)
    if d is not None and len(d) and d.iloc[0].get("status") == "ok":
        fails += cmp("table10", "2020cohort", d.iloc[0], v["表10"]["columns"]["全样本"])
    # table11
    d = get("table11_long.csv", None)
    if d is not None:
        for outcome, key in [("ovshare","(1)境外收入占比"),("pos","(2)报告正收入概率")]:
            r = d[d["outcome"] == outcome]
            fails += cmp("table11", outcome, r.iloc[0] if len(r) else None, v["表11"]["columns"][key])
        out.append({"table":"table11","key":"ppml","status":"locked_external_stata_ppml"})
    mode = (DATA_DERIVED / "_mode.txt").read_text(encoding="utf-8").strip() if (DATA_DERIVED / "_mode.txt").exists() else "full"
    result = {"status": "FULL_REPLICATION" if mode == "full" and any(x["status"] == "match" for x in out) else "SMOKE_ONLY",
              "total_failures": fails, "checks": out}
(LOGS / "replication_verify.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({"status": result["status"], "total_failures": result["total_failures"],
                  "checks": len(result["checks"])}, ensure_ascii=False, indent=2))
