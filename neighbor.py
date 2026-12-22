"""A neighbor's Davis weather station and hand-measured snow log in Trout Lake.
Used with his permission. He doesn't want a link (Dec 22, 2026), so the site only ever calls it
"a neighbor's weather station": never publish his name, web address or station number.

  - the current page: temperature and barometer, refreshed every few minutes
  - the month report: every day's high, low and rain
  - the snow log (PDF): new snow each day he measures it, and the depth on the ground now
"""
import functools
import io
import re
from datetime import date, datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

import requests

import config

BASE = config.NEIGHBOR_URL
SOURCE = "a neighbor's weather station in Trout Lake"


@functools.lru_cache(maxsize=None)
def _get(path):
    r = requests.get(BASE + path, headers={"User-Agent": config.USER_AGENT}, timeout=45)
    r.raise_for_status()
    return r


# ---------- right now ----------

def parse_current(html):
    t = re.sub(r"<[^>]+>", "|", html).replace("&nbsp;", " ")
    t = re.sub(r"[\s|]*\|[\s|]*", "|", t)
    m = re.search(r"\|Temperature\|\s*(-?[\d.]+)\s*°?F?", t)
    if not m or not -35 <= float(m[1]) <= 118:
        return None
    out = {"temp": round(float(m[1])), "pressure_in": None, "trend": None}
    b = re.search(r"\|Barometer\|\s*([\d.]+)\s*in\s*&(?:amp;)?\s*(\w+)", t)
    if b and 27 <= float(b[1]) <= 32:
        out["pressure_in"] = float(b[1])
        out["trend"] = b[2].lower() if b[2].lower() in ("rising", "falling", "steady") else None
    return out


def latest(max_age_min=75):
    """Current reading with its time (when the page was last uploaded), or None if stale."""
    r = _get("Current_Vantage_Pro.htm")
    r.encoding = r.apparent_encoding if "�" in r.text else r.encoding
    when = parsedate_to_datetime(r.headers["Last-Modified"])
    if datetime.now(timezone.utc) - when > timedelta(minutes=max_age_min):
        return None
    got = parse_current(r.text)
    return {**got, "time": when} if got else None


# ---------- daily highs and lows ----------

MONTHS = "JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split()
ROW = re.compile(r"^\s*(\d{1,2})\s+(-?[\d.]+)\s+(-?[\d.]+)\s+(\S+)\s+(-?[\d.]+)\s+(\S+)\s+"
                 r"[\d.]+\s+[\d.]+\s+([\d.]+)\s")


def parse_month(text):
    head = re.search(r"SUMMARY for ([A-Z]{3})\w*\.? (\d{4})", text, re.I)
    if not head:
        return {}
    month, year = MONTHS.index(head[1].upper()) + 1, int(head[2])
    out = {}
    for line in text.splitlines():
        m = ROW.match(line)
        if m:
            hi, lo = float(m[3]), float(m[5])
            if -35 <= lo <= hi <= 118:
                # A morning low counts as last night's. One late in the evening belongs to
                # the next night, so it isn't used to judge the forecast.
                t = re.match(r"(\d{1,2}):\d\d([ap])$", m[6])
                am = bool(t) and t[2] == "a" and (int(t[1]) % 12) <= 9
                out[date(year, month, int(m[1]))] = {"high": round(hi), "low": round(lo) if am else None,
                                                     "morning_low": lo if am else None,
                                                     "precip_in": float(m[7])}
    return out


def daily():
    out = {}
    for name in ("NOAAPRMO.TXT", "NOAAMO.TXT"):
        try:
            out.update(parse_month(_get(name).text))
        except Exception as e:
            print(f"Neighbor's {name} unavailable ({e}).")
    return out


def morning_lows():
    """{date: low} for mornings when the day's low came between midnight and 10am."""
    return {d: v["morning_low"] for d, v in daily().items() if v["morning_low"] is not None}


# ---------- snow log ----------

def parse_snow(text):
    """First page of the snow log: {"updated", "depth_in", "new": {date: inches}}."""
    yr = re.search(r"Snow Year (\d{4})-(\d{4})", text)
    up = re.search(r"Updated:\s*(\d{1,2})/(\d{1,2})/(\d{4})", text)
    if not yr or not up:
        return None
    # The number sits under its label, with other columns of the page in between.
    depth = re.search(r"Current Snow Depth:.*?(?<![\d.])(\d+(?:\.\d+)?)\s*[\"\u201d]", text[:text.find("Updated:")], re.S)
    new = {}
    for m in re.finditer(r"^\s*(\d{1,2})-([A-Z][a-z]{2})\s+([\d.]+|Trace|T)\b", text, re.M):
        mon = MONTHS.index(m[2].upper()) + 1
        d = date(int(yr[1]) if mon >= 7 else int(yr[2]), mon, int(m[1]))
        new[d] = 0.0 if m[3][0] == "T" else float(m[3])
    d = float(depth[1]) if depth else None
    return {"updated": date(int(up[3]), int(up[1]), int(up[2])),
            "depth_in": d if d is not None and 0 <= d <= 150 else None, "new": new}


@functools.lru_cache(maxsize=None)
def snow_log():
    import pypdf
    pdf = pypdf.PdfReader(io.BytesIO(_get("Trout%20Lake%20Snow%20Data.pdf").content))
    return parse_snow(pdf.pages[0].extract_text(extraction_mode="layout"))


def snow_for(day, log=None):
    """Snow that fell on `day`. Entries go by calendar day, and he adds to a day's number as
    more falls (Dec 21, 2026 went from 3 to 8.8 inches), so a day only counts once the log
    has been updated on a later day. No entry by then means no new snow."""
    log = log or snow_log()
    return log["new"].get(day, 0.0) if log and log["updated"] > day else None


def depth_now(today):
    """Measured depth on the ground in town, if the log was updated today or yesterday."""
    log = snow_log()
    return log["depth_in"] if log and (today - log["updated"]).days <= 1 else None


def day_actual(day):
    got = dict(daily().get(day) or {"high": None, "low": None, "precip_in": None})
    got.pop("morning_low", None)
    try:
        got["snow_in"] = snow_for(day)
    except Exception as e:
        print(f"Neighbor's snow log unavailable ({e}).")
        got["snow_in"] = None
    return {**got, "source": SOURCE} if any(v is not None for v in got.values()) else None
