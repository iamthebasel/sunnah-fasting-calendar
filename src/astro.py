"""Crescent astronomy for Egypt.

For each new moon we look at the first evening on which the moon is already
born at sunset in Egypt and measure the moon's "lag" (minutes between sunset
and moonset) at several Egyptian sites.  The best (largest) lag decides:

* predicted month start: next day if lag >= PREDICT_LAG_MIN, else the day
  after (the month completes 30 days);
* status: "clear" when lag is far from the threshold, otherwise "critical"
  (the official announcement must decide).

Thresholds were fitted on 22 official Dar al-Ifta announcements (2019-2026);
see scripts/backtest.py.
"""
import datetime as dt
import math

import ephem

# Sites roughly spanning Egypt (north coast, capital, far south).
SITES = {
    "cairo": ("30.0444", "31.2357", 23),
    "aswan": ("24.0889", "32.8998", 90),
    "matrouh": ("31.3543", "27.2373", 10),
}

PREDICT_LAG_MIN = 12.0      # best-site lag needed to predict a sighting
CRITICAL_BAND = (3.0, 20.0)  # lags in this band are left to the announcement
EGYPT_UTC_OFFSET = 2         # only used to pick the local calendar day


def _observer(site, when):
    lat, lon, elev = SITES[site]
    o = ephem.Observer()
    o.lat, o.lon, o.elevation = lat, lon, elev
    o.pressure = 0
    o.horizon = "-0:34"
    o.date = ephem.Date(when)
    return o


def evening(site, day):
    """Sunset, moonset lag (minutes) and elongation on the evening of `day`."""
    o = _observer(site, dt.datetime(day.year, day.month, day.day, 10, 0))
    sun, moon = ephem.Sun(), ephem.Moon()
    sunset = o.next_setting(sun)
    moonset = o.next_setting(moon)
    lag = (moonset - sunset) * 24 * 60
    if lag > 23 * 60:   # moon had already set before sunset
        lag = -1.0
    o.date = sunset
    sun.compute(o)
    moon.compute(o)
    return {
        "sunset": ephem.Date(sunset).datetime(),
        "lag": lag,
        "elongation": math.degrees(ephem.separation(sun, moon)),
    }


def new_moons(start, end):
    """Conjunction times (UTC, naive) between two datetimes."""
    out, d = [], ephem.Date(start)
    while True:
        nm = ephem.next_new_moon(d)
        if nm.datetime() > end:
            return out
        out.append(nm.datetime())
        d = ephem.Date(nm + 1)


def assess(conjunction):
    """Predicted first day of the month after `conjunction`, with its status.

    Returns dict(start, status, observation_day, best_lag, best_site).
    """
    day = (conjunction + dt.timedelta(hours=EGYPT_UTC_OFFSET)).date()
    for k in range(3):
        obs_day = day + dt.timedelta(days=k)
        evs = {s: evening(s, obs_day) for s in SITES}
        born = {s: e for s, e in evs.items() if conjunction < e["sunset"]}
        if born:
            break
    best_site, best = max(born.items(), key=lambda kv: kv[1]["lag"])
    lag = best["lag"]
    seen = lag >= PREDICT_LAG_MIN
    start = obs_day + dt.timedelta(days=1 if seen else 2)
    lo, hi = CRITICAL_BAND
    status = "critical" if lo <= lag < hi else "clear"
    return {
        "start": start,
        "status": status,
        "observation_day": obs_day,
        "best_lag": round(lag, 1),
        "best_site": best_site,
    }
