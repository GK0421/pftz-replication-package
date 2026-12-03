# -*- coding: utf-8 -*-
"""Generate 300-DPI replication figures from output tables or locked truth."""
import sys, json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import TABLES, FIGURES, DATA_DERIVED, load_panel

plt.rcParams.update({"font.sans-serif": ["SimHei", "Microsoft YaHei", "DejaVu Sans"],
                     "font.family": "sans-serif", "axes.unicode_minus": False,
                     "figure.dpi": 300, "savefig.dpi": 300, "savefig.bbox": "tight"})
p, mode = load_panel()

def read(name):
    f = TABLES / name
    return __import__("pandas").read_csv(f) if f.exists() else None

# Figure 5: forest
t5 = read("table5_baseline.csv")
if t5 is None or "coef" not in t5:
    v = json.loads((DATA_DERIVED / "verified_stats.json").read_text(encoding="utf-8")) if (DATA_DERIVED / "verified_stats.json").exists() else None
    rows = []
    if v:
        for k, lab in [("全样本", "全样本"), ("制造业", "制造业"), ("非制造业", "非制造业")]:
            c = v["tables"]["表5"]["columns"][k]
            rows.append({"sample": lab, "coef": c["coef"], "se": c["se"]})
    t5 = __import__("pandas").DataFrame(rows)
if t5 is not None and len(t5):
    d = t5[t5.get("status", "ok") == "ok"] if "status" in t5 else t5
    fig, ax = plt.subplots(figsize=(7.0, 3.2))
    labels = {"full": "全样本", "manufacturing": "制造业", "nonmanufacturing": "非制造业"}
    for i, (_, r) in enumerate(d.iterrows()):
        ax.errorbar(float(r["coef"]), i, xerr=1.96*float(r["se"]), fmt="o", color="#1F4E79", capsize=3)
    ax.axvline(0, color="#4D565E", lw=.8)
    ax.set_yticks(range(len(d))); ax.set_yticklabels([labels.get(x, x) for x in d["sample"]])
    ax.set_xlabel("三重差分系数与95%置信区间")
    fig.savefig(FIGURES / "fig5_forest.png"); plt.close(fig)

# Figure 6: event
t7 = read("table7_event.csv")
if t7 is not None and "term" in t7:
    d = t7[t7.get("status", "ok") == "ok"] if "status" in t7 else t7
    mapping = {"ev_m4": -4, "ev_m3": -3, "ev_m2": -2, "ev_0": 0, "ev_1": 1, "ev_2": 2, "ev_3": 3}
    d = d[d["term"].isin(mapping)].copy(); d["x"] = d["term"].map(mapping)
    if len(d):
        fig, ax = plt.subplots(figsize=(7.0, 3.6))
        ax.errorbar(d["x"], d["coef"], yerr=1.96*d["se"], fmt="-o", color="#1F4E79", capsize=3)
        ax.axhline(0, color="#4D565E", lw=.8); ax.axvline(-.5, ls=":", color="#9E3A33")
        ax.set_xlabel("相对处理首年的事件时间 τ"); ax.set_ylabel("三重差分系数")
        fig.savefig(FIGURES / "fig6_event.png"); plt.close(fig)

# Figure 7: long window
t11 = read("table11_long.csv")
if t11 is not None and "outcome" in t11:
    d = t11[t11.get("status", "ok") == "ok"] if "status" in t11 else t11
    d = d[d["outcome"].isin(["ovshare", "pos", "ppml"])]
    if len(d):
        fig, ax = plt.subplots(figsize=(6.8, 2.8))
        for i, (_, r) in enumerate(d.iterrows()):
            ax.errorbar(float(r["coef"]), i, xerr=1.96*float(r["se"]), fmt="s", color="#9E3A33", capsize=3)
        ax.axvline(0, color="#4D565E", lw=.8)
        ax.set_yticks(range(len(d))); ax.set_yticklabels(["占比", "报告概率", "PPML"][:len(d)])
        ax.set_xlabel("系数与95%置信区间")
        fig.savefig(FIGURES / "fig7_long.png"); plt.close(fig)
print(f"Figures written ({mode})")
