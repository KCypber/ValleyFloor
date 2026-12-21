"""The real thermometer in Trout Lake: station CW4887, read free from the weather service.

Used for the 'Right now' temperature and to score forecasts against what really happened.
It reports about every 15 minutes and sometimes drops out, so every reading is checked and
a day only counts when the hours that matter were covered.
"""
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

import requests

import config

TZ = ZoneInfo("America/Los_Angeles")
URL = f"https://api.weather.gov/stations/{config.TOWN_STATION}/observations"
GOOD_QC = {"V", "S", "C", "G"}          # verified / screened / coarse pass / subjective good


def _clean(features):
    """[(local time, °F)] oldest first, without failed, impossible or one-off spike readings."""
    rows = []
    for f in features:
        p = f["properties"]
        t = p.get("temperature") or {}
        if t.get("value") is None or t.get("qualityControl") not in GOOD_QC:
            continue
        f_deg = t["value"] * 9 / 5 + 32
        if -35 <= f_deg <= 118:
            rows.append((datetime.fromisoformat(p["timestamp"]).astimezone(TZ), f_deg))
    rows.sort()
    out = []
    for i, (t, v) in enumerate(rows):
        near = [rows[j][1] for j in (i - 1, i + 1)
                if 0 <= j < len(rows) and abs(rows[j][0] - t) <= timedelta(minutes=45)]
        if len(near) == 2 and all(abs(v - n) > 10 for n in near):
            continue                      # a single jump away from both neighbours
        out.append((t, v))
    return out


def readings(start, end=None):
    params = {"start": start.isoformat(timespec="seconds"), "limit": 500}
    if end:
        params["end"] = end.isoformat(timespec="seconds")
    r = requests.get(URL, params=params, headers={"User-Agent": config.USER_AGENT}, timeout=45)
    r.raise_for_status()
    return _clean(r.json().get("features", []))


def day_from(rows, day):
    """Measured high and morning low (midnight to 10am) for `day`. Each is None unless its key hours were covered."""
    rows = [(t, v) for t, v in rows if t.date() == day]
    hours = {t.hour for t, _ in rows}
    ok = len(hours) >= 14
    return {"high": round(max(v for _, v in rows)) if ok and len(hours & {12, 13, 14, 15, 16}) >= 4 else None,
            "low": round(min(v for t, v in rows if t.hour <= 9)) if ok and len(hours & {2, 3, 4, 5, 6, 7}) >= 4 else None}


def day_actual(day):
    rows = readings(datetime.combine(day, time(0), TZ), datetime.combine(day + timedelta(days=1), time(0), TZ))
    got = day_from(rows, day)
    return got if got["high"] is not None or got["low"] is not None else None


def latest(max_age_min=75):
    """(°F, time) of the newest good reading, or None if the station has gone quiet."""
    now = datetime.now(TZ)
    rows = readings(now - timedelta(hours=3))
    if rows and now - rows[-1][0] <= timedelta(minutes=max_age_min):
        return round(rows[-1][1]), rows[-1][0]
    return None
