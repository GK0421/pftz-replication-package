# -*- coding: utf-8 -*-
"""Root entry point; delegates to code/00_master.py."""
import sys, subprocess
from pathlib import Path
ROOT = Path(__file__).resolve().parent
raise SystemExit(subprocess.call([sys.executable, "-I", str(ROOT / "code" / "00_master.py")], cwd=ROOT))
