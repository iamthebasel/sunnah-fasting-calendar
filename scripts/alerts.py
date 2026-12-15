"""Daily check for critical months (run by .github/workflows/alerts.yml).

* On the 29th of the month before a *critical* month, open a GitHub issue
  that asks for the official announcement, with a ready-to-paste snippet.
* Two days later, if the month is still not confirmed, comment a reminder.
* Once the month is confirmed in data/overrides.yaml, close the issue.

Usage:  python scripts/alerts.py [--today YYYY-MM-DD] [--dry-run]
Needs the `gh` CLI with GH_TOKEN set (provided by GitHub Actions).
"""
import argparse
import datetime as dt
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LABEL = "رؤية-الهلال"


def gh(*args, dry=False):
    if dry:
        print("[dry-run] gh", " ".join(args))
        return ""
    return subprocess.run(["gh", *args], check=True, capture_output=True, text=True).stdout


def issue_title(mo):
    return f"استطلاع هلال {mo['name']} {mo['year']}هـ"


def find_issue(title, dry):
    if dry:
        return None
    out = gh("issue", "list", "--state", "open", "--label", LABEL,
             "--search", f'"{title}" in:title', "--json", "number,title")
    for it in json.loads(out or "[]"):
        if it["title"] == title:
            return it["number"]
    return None


def body(mo, obs):
    start = dt.date.fromisoformat(mo["start"])
    other = start + dt.timedelta(days=-1 if (start - obs).days == 2 else 1)
    dh = ("\n> في ذي الحجة اعتمدت دار الإفتاء في السنوات الأخيرة على قرار المحكمة العليا "
          "السعودية؛ راجع إعلانها أيضًا.\n") if mo["month"] == 12 else ""
    snippet = lambda d: (f'  "{mo["key"]}":\n    start: {d.isoformat()}\n'
                         f'    source: "دار الإفتاء المصرية — بيان رؤية هلال {mo["name"]} {mo["year"]}"')
    return f"""الليلة ({obs.isoformat()}) تستطلع دار الإفتاء المصرية هلال **{mo['name']} {mo['year']}هـ**.
هذا الشهر **حرج فلكيًا** (أقصى مكث للهلال بعد الغروب في مصر ≈ {mo['best_lag']} دقيقة)، فالتاريخ في التقويم تقريبي.

- التاريخ المحسوب الآن: **{start.isoformat()}**
- الاحتمال الآخر: **{other.isoformat()}**
{dh}
**المطلوب بعد الإعلان:** افتح `data/overrides.yaml` وأضف تحت `months:` أحد السطرين:

```yaml
{snippet(start)}
```
أو
```yaml
{snippet(other)}
```

بعد الحفظ يُعاد بناء التقويم تلقائيًا، وتُغلق هذه المسألة عند التشغيل التالي.
لو لم يُضف شيء يبقى التاريخ المحسوب كما هو."""


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--today", type=dt.date.fromisoformat, default=dt.date.today())
    p.add_argument("--dry-run", action="store_true")
    a = p.parse_args()
    months = json.loads((ROOT / "docs" / "months.json").read_text(encoding="utf-8"))
    if not a.dry_run:
        subprocess.run(["gh", "label", "create", LABEL, "--color", "F9A825", "--force"],
                       capture_output=True)
    for prev, mo in zip(months, months[1:]):
        obs = dt.date.fromisoformat(prev["start"]) + dt.timedelta(days=28)  # 29th
        title = issue_title(mo)
        if mo["status"] == "critical":
            if a.today == obs and not find_issue(title, a.dry_run):
                gh("issue", "create", "--title", title, "--label", LABEL,
                   "--body", body(mo, obs), dry=a.dry_run)
                print("opened:", title)
            elif a.today == obs + dt.timedelta(days=2):
                n = find_issue(title, a.dry_run)
                if n or a.dry_run:
                    gh("issue", "comment", str(n), "--body",
                       "تذكير: لم يُؤكَّد هذا الشهر بعد في `data/overrides.yaml`.", dry=a.dry_run)
                    print("reminded:", title)
        elif mo["status"] == "confirmed" and obs <= a.today <= obs + dt.timedelta(days=40):
            n = find_issue(title, a.dry_run)
            if n:
                gh("issue", "close", str(n), "--comment", f"✓ أُكِّد: {mo['start']}")
                print("closed:", title)


if __name__ == "__main__":
    main()
