"""Minimal, deterministic iCalendar (RFC 5545) writer for all-day events."""
import datetime as dt

DTSTAMP = "20261215T000000Z"   # fixed so the output only changes with content


def _escape(text):
    return (text.replace("\\", "\\\\").replace(";", "\\;")
                .replace(",", "\\,").replace("\r\n", "\n").replace("\n", "\\n"))


def _fold(line):
    """Fold to 75 octets without splitting a UTF-8 character."""
    out, cur, size = [], "", 0
    for ch in line:
        n = len(ch.encode("utf-8"))
        limit = 75 if not out else 74   # continuation lines start with a space
        if size + n > limit:
            out.append(cur)
            cur, size = "", 0
        cur += ch
        size += n
    out.append(cur)
    return "\r\n ".join(out)


def event(uid, start, end_inclusive, summary, description, categories=None):
    end = end_inclusive + dt.timedelta(days=1)    # DTEND is exclusive
    lines = [
        "BEGIN:VEVENT",
        f"UID:{uid}",
        f"DTSTAMP:{DTSTAMP}",
        f"DTSTART;VALUE=DATE:{start:%Y%m%d}",
        f"DTEND;VALUE=DATE:{end:%Y%m%d}",
        f"SUMMARY:{_escape(summary)}",
        f"DESCRIPTION:{_escape(description)}",
        "TRANSP:TRANSPARENT",
    ]
    if categories:
        lines.append(f"CATEGORIES:{_escape(categories)}")
    lines.append("END:VEVENT")
    return lines


def calendar(name, description, events, color=None):
    head = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//iamthebasel//sunnah-fasting-calendar//AR",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        f"X-WR-CALNAME:{_escape(name)}",
        f"X-WR-CALDESC:{_escape(description)}",
        "X-WR-TIMEZONE:Africa/Cairo",
        "REFRESH-INTERVAL;VALUE=DURATION:PT6H",
        "X-PUBLISHED-TTL:PT6H",
    ]
    if color:
        head.append(f"X-APPLE-CALENDAR-COLOR:{color}")
    body = [line for ev in events for line in ev]
    return "\r\n".join(_fold(l) for l in head + body + ["END:VCALENDAR"]) + "\r\n"
