"""Build the table of Hijri month starts for Egypt.

Priority for each month's first day:
    1. data/overrides.yaml  (manual or announcement-based correction)
    2. astronomical prediction (src/astro.py)
"""
import datetime as dt
from dataclasses import dataclass, asdict

import yaml

from . import astro

MONTH_NAMES = {
    1: "المحرم", 2: "صفر", 3: "ربيع الأول", 4: "ربيع الآخر",
    5: "جمادى الأولى", 6: "جمادى الآخرة", 7: "رجب", 8: "شعبان",
    9: "رمضان", 10: "شوال", 11: "ذو القعدة", 12: "ذو الحجة",
}


@dataclass
class Month:
    year: int
    month: int
    start: dt.date
    status: str          # confirmed | clear | critical
    source: str
    best_lag: float | None = None
    observation_day: dt.date | None = None
    length: int | None = None   # filled once the next month is known

    @property
    def key(self):
        return f"{self.year}-{self.month:02d}"

    @property
    def name(self):
        return MONTH_NAMES[self.month]

    def day(self, n):
        return self.start + dt.timedelta(days=n - 1)

    def to_json(self):
        d = asdict(self)
        for k in ("start", "observation_day"):
            if d[k]:
                d[k] = d[k].isoformat()
        d["key"], d["name"] = self.key, self.name
        return d


def _next(year, month):
    return (year + 1, 1) if month == 12 else (year, month + 1)


def load_overrides(path):
    with open(path, encoding="utf-8") as f:
        raw = yaml.safe_load(f) or {}
    out = {}
    for key, v in (raw.get("months") or {}).items():
        y, m = (int(x) for x in str(key).split("-"))
        out[(y, m)] = {
            "start": dt.date.fromisoformat(str(v["start"])),
            "source": v.get("source", "manual"),
        }
    return out


def build(anchor, last_year, overrides):
    """Month table from `anchor` ((year, month, official_start)) to the end
    of Hijri year `last_year`."""
    ay, am, astart = anchor
    conjs = astro.new_moons(
        dt.datetime.combine(astart - dt.timedelta(days=5), dt.time()),
        dt.datetime.combine(astart, dt.time()) + dt.timedelta(days=355 * (last_year - ay + 2)),
    )
    # first conjunction belongs to the anchor month
    months, (y, m) = [], (ay, am)
    for c in conjs:
        if (y, m) == (last_year + 1, 2):   # one extra month, for lengths
            break
        if (y, m) in overrides:
            ov = overrides[(y, m)]
            months.append(Month(y, m, ov["start"], "confirmed", ov["source"]))
        else:
            a = astro.assess(c)
            months.append(Month(y, m, a["start"], a["status"], "astronomical",
                                a["best_lag"], a["observation_day"]))
        y, m = _next(y, m)

    # A lunar month is 29 or 30 days.  If an override makes a neighbouring
    # *predicted* month impossible, pull/push the prediction into range.
    def gap(a, b):
        return (b.start - a.start).days

    # backward pass: a confirmed month moves the predicted month before it
    for prev, cur in reversed(list(zip(months, months[1:]))):
        g = gap(prev, cur)
        if g not in (29, 30) and prev.status != "confirmed" and cur.status == "confirmed":
            prev.start = cur.start - dt.timedelta(days=30 if g > 30 else 29)
            prev.source += " (adjusted to 29/30-day rule)"
    # forward pass: predicted months follow the month before them
    for prev, cur in zip(months, months[1:]):
        g = gap(prev, cur)
        if g in (29, 30):
            continue
        if cur.status != "confirmed":
            cur.start = prev.start + dt.timedelta(days=29 if g < 29 else 30)
            cur.source += " (adjusted to 29/30-day rule)"
        else:
            raise ValueError(f"{prev.key}->{cur.key}: {g}-day month; check overrides")
    for prev, cur in zip(months, months[1:]):
        prev.length = (cur.start - prev.start).days
    return months[:-1]   # drop the helper month (its length is unknown)
