"""Regression test: the prediction must keep matching past announcements.

Exits non-zero if fewer than MIN_EXACT of the official dates are reproduced.
Run:  python scripts/backtest.py
"""
import datetime as dt
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src import astro  # noqa: E402

MIN_EXACT = 20
ROOT = Path(__file__).resolve().parent.parent


def main():
    data = yaml.safe_load((ROOT / "data" / "announcements.yaml").read_text(encoding="utf-8"))
    conjs = astro.new_moons(dt.datetime(2019, 1, 1), dt.datetime(2030, 1, 1))
    exact, rows = 0, []
    for key, v in data["announcements"].items():
        official = dt.date.fromisoformat(str(v["start"]))
        conj = max(c for c in conjs if c.date() <= official)
        a = astro.assess(conj)
        diff = (a["start"] - official).days
        exact += diff == 0
        rows.append(f"{key}  official {official}  predicted {a['start']}  "
                    f"diff {diff:+d}  lag {a['best_lag']:5.1f}  {a['status']}")
    print("\n".join(rows))
    print(f"\n{exact}/{len(rows)} exact (minimum {MIN_EXACT})")
    sys.exit(0 if exact >= MIN_EXACT else 1)


if __name__ == "__main__":
    main()
