"""'How'd we do?': yesterday's forecast next to what actually happened.

Each day we save what we predicted (today's high, tonight's low, snow in town).
The next morning we fetch what was measured and compare:
  - yesterday's high:  yesterday's forecast vs yesterday's measured high
  - yesterday's low:   the "tonight" low forecast two days ago vs yesterday's measured low
                       (in winter the day's low is usually just before dawn)
  - snow in town:      yesterday's forecast vs measured snowfall, when either is above zero

Measured values come from the neighborhood stations on Weather Underground when
configured; otherwise from NOAA's station at the Mount Adams Ranger Station.
Every comparison is kept, so the page can show a running average of how far off we are.
This is also the raw material for teaching the forecast about the valley later.
"""

import os
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import requests

import config

ACIS = "https://data.rcc-acis.org/StnData"


def prediction(data, today):
    """What we're forecasting for today's high, tonight's low and today's snow. Anything that
    has already gone by (a build run in the evening) is left empty, never borrowed from tomorrow."""
    def temp(daytime):
        return next((p["temp"] for p in data["forecast"]["periods"]
                     if p.get("is_daytime") is daytime and (p.get("start") or "")[:10] == today.isoformat()
                     and (daytime or int(p["start"][11:13]) >= 12)), None)
    # Before 11am only: by midday the high and most of the day's snow are no longer a forecast.
    early = datetime.now(ZoneInfo("America/Los_Angeles")).hour < 11
    hi = temp(True) if early else None
    snow_fc = (data.get("snow") or {}).get("forecast") or []
    snow_today = next((f["town_snow_in"] for f in snow_fc if f["day"] == "Today"), None)
    return {"high": hi, "low": temp(False), "snow_in": snow_today if hi is not None else None}


# ---------- what actually happened ----------

def _wu_actual(day):
    key = os.environ.get("WU_API_KEY")
    if not key or not config.WU_STATION_IDS:
        return None
    highs, lows, precip = [], [], []
    for sid in config.WU_STATION_IDS:
        try:
            rows = requests.get(
                "https://api.weather.com/v2/pws/dailysummary/7day",
                params={"stationId": sid, "format": "json", "units": "e", "apiKey": key},
                timeout=20).json()["summaries"]
            row = next(r for r in rows if r["obsTimeLocal"][:10] == day.isoformat())
            highs.append(row["imperial"]["tempHigh"])
            lows.append(row["imperial"]["tempLow"])
            precip.append(row["imperial"]["precipTotal"] or 0)
        except Exception as e:
            print(f"No summary from {sid} for {day}: {e}")
    if not highs:
        return None
    avg = lambda xs: round(sum(xs) / len(xs))
    return {"high": avg(highs), "low": avg(lows), "precip_in": round(sum(precip) / len(precip), 2),
            "snow_in": None, "source": "neighborhood stations"}


def _station_actual(day):
    """High and low from the thermometer in town (station CW4887)."""
    try:
        import station
        got = station.day_actual(day)
    except Exception as e:
        print(f"Trout Lake station has no {day}: {e}")
        return None
    return {**got, "precip_in": None, "snow_in": None,
            "source": "the Trout Lake weather station (CW4887)"} if got else None


def _noaa_actual(day):
    """The Mount Adams Ranger Station's daily report, which runs a few days behind.
    It's read once a day; when that's in the morning, the high, rain and snow it reports
    fell mostly on the day before, so they are matched to that day."""
    try:
        r = requests.post(ACIS, json={
            "sid": config.RECORDS_STATION_ID, "sdate": day.isoformat(),
            "edate": (day + timedelta(days=1)).isoformat(),
            "elems": [{"name": n, "add": "t"} for n in ("maxt", "mint", "pcpn", "snow")]}, timeout=60)
        r.raise_for_status()
        rows = {d[0]: d[1:] for d in r.json()["data"]}
    except Exception as e:
        print(f"NOAA actuals unavailable: {e}")
        return None
    same, nxt = rows.get(day.isoformat()), rows.get((day + timedelta(days=1)).isoformat())

    def num(row, i):
        try:
            return 0.0 if row[i][0] == "T" else float(row[i][0])
        except (TypeError, ValueError, IndexError):
            return None

    def morning(row, i):
        try:
            return 0 <= int(row[i][1]) <= 12
        except (TypeError, ValueError, IndexError):
            return False

    def pick(i):
        return num(nxt, i) if morning(nxt, i) or morning(same, i) else num(same, i)

    def snowfall():
        """Snow for the whole day. An afternoon reading can't see what falls that evening (Dec 23,
        2026: 0 inches at 2:30pm, 3 inches overnight), so it only counts when the next one is 0 too."""
        s, n = num(same, 3), num(nxt, 3)
        if morning(nxt, 3) or morning(same, 3):
            return n
        try:
            if int(same[3][1]) >= 22:
                return s
        except (TypeError, ValueError, IndexError):
            pass
        return 0.0 if s == 0 and n == 0 else None
    out = {"high": pick(0), "low": num(same, 1), "precip_in": pick(2), "snow_in": snowfall(),
           "source": "Mount Adams Ranger Station (NOAA)"}
    return out if any(out[k] is not None for k in ("high", "low", "snow_in")) else None


def _neighbor_actual(day):
    """A neighbor's Davis station (complete days) and his hand-measured snow."""
    try:
        import neighbor
        return neighbor.day_actual(day)
    except Exception as e:
        print(f"Neighbor's station has no {day}: {e}")
        return None


SNOW_WAIT_DAYS = 4


def actual(day, today=None):
    """Best measurement for each number: the neighbor's station and snow log, then the backups.
    Snow is always the neighbor's number. If his log hasn't covered a day yet we wait for it, and
    only borrow the ranger station's after a few days ("snow_from" marks it, so his can replace it)."""
    today = today or datetime.now(ZoneInfo("America/Los_Angeles")).date()
    sources = [x for x in (_neighbor_actual(day), _wu_actual(day), _station_actual(day), _noaa_actual(day)) if x]
    if not sources:
        return None
    out = dict(sources[0])
    for x in sources[1:]:
        for k in ("high", "low", "precip_in"):
            if out.get(k) is None:
                out[k] = x.get(k)
    try:
        import neighbor
        out["snow_in"] = neighbor.snow_for(day)
    except Exception as e:
        print(f"Neighbor's snow log unavailable ({e}).")
        out["snow_in"] = None
    if out["snow_in"] is None and (today - day).days >= SNOW_WAIT_DAYS:
        out["snow_in"] = next((x["snow_in"] for x in sources if x.get("snow_in") is not None), None)
        if out["snow_in"] is not None:
            out["snow_from"] = "backup"
    return out


# ---------- compare ----------

def _verdict(miss, close=2, ok=5):
    if miss is None:
        return None
    if abs(miss) <= close:
        return "Nailed it"
    if abs(miss) <= ok:
        return "Close"
    return f"Missed by {abs(miss):.0f}°"


def _rows(item, before, measured, day):
    rows = []
    said, said_before = item.get("predicted") or {}, (before or {}).get("predicted") or {}
    for what, fc, key in ((f"{day:%A}'s high", said.get("high"), "high"),
                          (f"{day:%A} morning's low", said_before.get("low"), "low")):
        if fc is not None and measured.get(key) is not None:
            miss = measured[key] - fc
            rows.append({"what": what, "forecast": fc, "actual": measured[key], "miss": miss,
                         "verdict": _verdict(miss)})
    fc, got = said.get("snow_in"), measured.get("snow_in")
    if got is not None and fc is not None and (fc or got):
        miss = got - fc
        rows.append({"what": f"{day:%A}'s snow in town", "forecast": fc, "actual": got,
                     "miss": miss, "unit": "in",
                     "verdict": "Nailed it" if abs(miss) <= 0.5 else
                                ("Close" if abs(miss) <= 1.5 else f'Missed by {round(abs(miss), 1):g}"')})
    return rows


def check(items, today, fetch=actual):
    """items: saved forecasts, newest first. Scores yesterday, and goes back over the last two
    weeks for days whose measurements came in late. Returns the newest result (or None)."""
    by_date = {i["date"]: i for i in items}
    for back in range(1, 15):
        day = today - timedelta(days=back)
        item, before = by_date.get(day.isoformat()), by_date.get((day - timedelta(days=1)).isoformat())
        if not item or not item.get("predicted"):
            continue
        have = item.get("actual") or {}
        # The last few days are read again even when complete: the snow log gets added to.
        if back > 3 and have.get("snow_from") != "backup" and all(have.get(k) is not None for k in ("high", "low", "snow_in")):
            continue
        measured = fetch(day)
        if measured:
            for k in ("high", "low", "precip_in", "snow_in"):      # keep what we had; only snow is revised
                if measured.get(k) is None or (k != "snow_in" and have.get(k) is not None):
                    measured[k] = have.get(k)
                    if k == "snow_in" and have.get("snow_from"):
                        measured["snow_from"] = have["snow_from"]
            item["actual"] = measured
            item["score"] = _rows(item, before, measured, day)
            print(f"Measured {day}: high {measured['high']}, low {measured['low']}, "
                  f"snow {measured['snow_in']}")
    for back in range(1, 4):
        day = today - timedelta(days=back)
        item = by_date.get(day.isoformat()) or {}
        if item.get("score"):
            return {"date": day.isoformat(), "status": "done", "rows": item["score"],
                    "source": item["actual"]["source"], "running": running_average(items)}
    return {"date": (today - timedelta(days=1)).isoformat(), "status": "waiting",
            "note": "Measurements for yesterday aren't in yet."}


def running_average(items):
    """Average miss on highs and lows over everything we've kept."""
    temps = [abs(r["miss"]) for i in items for r in i.get("score", [])
             if r.get("unit") != "in"]
    if len(temps) < 3:
        return None
    return {"avg_miss_deg": round(sum(temps) / len(temps), 1), "checks": len(temps)}
