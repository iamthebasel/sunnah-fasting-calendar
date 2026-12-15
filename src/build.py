"""Generate the subscribable calendars into docs/.

Run:  python -m src.build
"""
import datetime as dt
import json
from pathlib import Path

import yaml

from . import ics, months as M

ROOT = Path(__file__).resolve().parent.parent
DATA, DOCS = ROOT / "data", ROOT / "docs"
LAST_HIJRI_YEAR = 1452
UID_DOMAIN = "sunnah-fasting-calendar.iamthebasel.github.io"
ONE = dt.timedelta(days=1)

CALENDARS = {
    "occasions": ("صيام التطوع: المناسبات",
                  "عرفة، تاسوعاء وعاشوراء، الست من شوال، المحرم، شعبان، عشر ذي الحجة — بتوقيت مصر.",
                  "#2E7D32"),
    "white-days": ("صيام التطوع: الأيام البيض",
                   "13 و14 و15 من كل شهر هجري — بتوقيت مصر.", "#F9A825"),
    "monday-thursday": ("صيام التطوع: الاثنين والخميس",
                        "كل اثنين وخميس، مع استبعاد رمضان والعيدين وأيام التشريق.", "#1565C0"),
    "forbidden": ("أيام يحرم صيامها",
                  "عيد الفطر، عيد الأضحى، وأيام التشريق — بتوقيت مصر.", "#C62828"),
}
ALL = ("صيام التطوع: كل التقاويم", "كل الأيام المستحب صيامها والأيام المنهي عنها — بتوقيت مصر.", "#2E7D32")


def describe(content, item, month=None, extra_note=None):
    parts = [content[item]["evidence"].strip()]
    for note in (content[item].get("note"), extra_note):
        if note:
            parts.append(note.strip())
    if month is not None:
        parts.append(content["status_notes"][month.status].strip())
    parts.append(content["footer"])
    return "\n\n".join(parts)


def title(content, item, month=None, suffix=""):
    t = content[item]["title"] + suffix
    if month is not None and month.status == "critical":
        t += " (تقريبي)"
    return t


def uid(*parts):
    return "-".join(str(p) for p in parts) + "@" + UID_DOMAIN


def generate(table, content):
    cal = {k: [] for k in CALENDARS}
    listing = []   # flat list for the web page

    def add(calname, key, start, end, summary, desc, month=None):
        cal[calname].append(ics.event(uid(key), start, end, summary, desc))
        listing.append({"calendar": calname, "start": start.isoformat(),
                        "end": end.isoformat(), "title": summary,
                        "status": month.status if month else None})

    no_fast = set()   # days excluded from the weekly calendar
    for mo in table:
        y, m, k = mo.year, mo.month, mo.key
        last = mo.day(mo.length)
        if m == 1:
            add("occasions", f"muharram-{k}", mo.start, last,
                title(content, "muharram", mo), describe(content, "muharram", mo), mo)
            add("occasions", f"tasua-{k}", mo.day(9), mo.day(9),
                title(content, "tasua", mo), describe(content, "tasua", mo), mo)
            add("occasions", f"ashura-{k}", mo.day(10), mo.day(10),
                title(content, "ashura", mo), describe(content, "ashura", mo), mo)
        if m == 8:
            add("occasions", f"shaban-{k}", mo.start, last,
                title(content, "shaban", mo), describe(content, "shaban", mo), mo)
        if m == 9:
            no_fast.update(mo.day(i) for i in range(1, mo.length + 1))
        if m == 10:
            add("occasions", f"shawwal6-{k}", mo.day(2), last,
                title(content, "shawwal6", mo), describe(content, "shawwal6", mo), mo)
            add("forbidden", f"eid-fitr-{k}", mo.start, mo.start,
                title(content, "eid_fitr", mo), describe(content, "eid_fitr", mo), mo)
            no_fast.add(mo.start)
        if m == 12:
            add("occasions", f"dhulhijja10-{k}", mo.start, mo.day(9),
                title(content, "dhulhijja10", mo), describe(content, "dhulhijja10", mo), mo)
            add("occasions", f"arafah-{k}", mo.day(9), mo.day(9),
                title(content, "arafah", mo), describe(content, "arafah", mo), mo)
            add("forbidden", f"eid-adha-{k}", mo.day(10), mo.day(10),
                title(content, "eid_adha", mo), describe(content, "eid_adha", mo), mo)
            add("forbidden", f"tashreeq-{k}", mo.day(11), mo.day(13),
                title(content, "tashreeq", mo), describe(content, "tashreeq", mo), mo)
            no_fast.update(mo.day(i) for i in (10, 11, 12, 13))
        # White days (not in Ramadan; 13 Dhu al-Hijja is a Tashreeq day)
        if m != 9:
            first = 14 if m == 12 else 13
            extra = content["white_days"]["note_dhulhijja"] if m == 12 else None
            add("white-days", f"white-{k}", mo.day(first), mo.day(15),
                title(content, "white_days", mo, f" — {mo.name}"),
                describe(content, "white_days", mo, extra), mo)

    # Weekly Monday / Thursday
    d, end = table[0].start, table[-1].day(table[-1].length)
    while d <= end:
        wd = d.weekday()   # Mon=0 … Thu=3
        if wd in (0, 3) and d not in no_fast:
            item = "monday" if wd == 0 else "thursday"
            add("monday-thursday", f"{item}-{d:%Y%m%d}", d, d,
                content[item]["title"],
                content[item]["evidence"].strip() + "\n\n" + content["footer"])
        d += ONE
    return cal, listing


def main():
    content = yaml.safe_load((DATA / "content.yaml").read_text(encoding="utf-8"))
    overrides = M.load_overrides(DATA / "overrides.yaml")
    ay, am = min(overrides)                     # earliest override = anchor
    table = M.build((ay, am, overrides[(ay, am)]["start"]), LAST_HIJRI_YEAR, overrides)
    cal, listing = generate(table, content)

    DOCS.mkdir(exist_ok=True)
    all_events = []
    for key, (name, desc, color) in CALENDARS.items():
        events = sorted(cal[key], key=lambda e: e[3])   # by DTSTART line
        all_events += events
        (DOCS / f"{key}.ics").write_text(ics.calendar(name, desc, events, color),
                                         encoding="utf-8", newline="")
    all_events.sort(key=lambda e: e[3])
    (DOCS / "all.ics").write_text(ics.calendar(*ALL[:2], all_events, ALL[2]),
                                  encoding="utf-8", newline="")
    (DOCS / "months.json").write_text(
        json.dumps([mo.to_json() for mo in table], ensure_ascii=False, indent=1),
        encoding="utf-8")
    listing.sort(key=lambda e: (e["start"], e["calendar"]))
    (DOCS / "events.json").write_text(json.dumps(listing, ensure_ascii=False),
                                      encoding="utf-8")
    crit = [mo.key for mo in table if mo.status == "critical"]
    print(f"{len(table)} months ({table[0].key} → {table[-1].key}); "
          f"{len(listing)} events; critical months: {crit}")


if __name__ == "__main__":
    main()
