"""Corre todo de punta a punta, con un solo comando:

    python src/pipeline.py            # baja la historia, la normaliza y la analiza
    python src/pipeline.py --sin-bajar  # sólo normaliza y analiza lo que ya está en data/historia
"""
import subprocess
import sys
from pathlib import Path

here = Path(__file__).parent
steps = ["fetch_history.py", "normalize.py", "analyze.py"]
if "--sin-bajar" in sys.argv:
    steps = steps[1:]
for s in steps:
    print(f"\n=== {s}", flush=True)
    subprocess.run([sys.executable, str(here / s)], check=True)
