# -*- coding: utf-8 -*-
"""One-click pipeline: clean, describe, estimate, plot, verify."""
import sys, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CODE = ROOT / "code"
LOGS = ROOT / "output" / "logs"
LOGS.mkdir(parents=True, exist_ok=True)
steps = ["01_clean_panel.py", "02_table1_desc.py", "03_table2_3_baseline.py",
         "04_table4_5_event_robust.py", "05_table6_7_8_mech_long.py",
         "07_make_figures.py", "08_verify_replication.py"]
log = []
for s in steps:
    cmd = [sys.executable, "-I", str(CODE / s)]
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    log.append(f"===== {s} (exit {r.returncode}) =====\n{r.stdout}\n{r.stderr}")
    print(log[-1])
    if r.returncode != 0:
        (LOGS / "00_master.log").write_text("\n".join(log), encoding="utf-8")
        raise SystemExit(r.returncode)
(LOGS / "00_master.log").write_text("\n".join(log), encoding="utf-8")
print("Stata do-file provided separately: code/06_ppml_and_boottest.do")
