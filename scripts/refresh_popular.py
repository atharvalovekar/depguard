"""Refresh the PyPI popular list from hugovk's monthly top-packages dataset.

python scripts/refresh_popular.py --top 1000
The npm list stays hand-curated (npm publishes no official top list).
"""
from __future__ import annotations

import argparse
import json
import urllib.request
from pathlib import Path

URL = "https://hugovk.github.io/top-pypi-packages/top-pypi-packages-30-days.min.json"

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--top", type=int, default=1000)
    a = ap.parse_args()
    with urllib.request.urlopen(URL, timeout=30) as r:
        rows = json.load(r)["rows"][: a.top]
    out = Path(__file__).resolve().parents[1] / "depguard" / "data" / "popular_pypi.txt"
    out.write_text("# Top PyPI packages by downloads (hugovk/top-pypi-packages), refreshed by scripts/refresh_popular.py\n"
                   + "\n".join(r["project"] for r in rows) + "\n")
    print(f"wrote {len(rows)} names to {out}")
