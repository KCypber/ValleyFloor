"""'How'd we do?': yesterday's forecast next to what actually happened.

Each day we save what we predicted (today's high, tonight's low, snow in town).
The next morning we fetch what was measured and compare:
  - yesterday's high:  yesterday's forecast vs yesterday's measured high
  - yesterday's low:   the "tonight" low forecast two days ago vs yesterday's measured low
                       (in winter the day's low is usually just before dawn)
  - snow in town:      yesterday's forecast vs measured snowfall, when either is above zero

Measured values come from the neighbourhood stations on Weather Underground when
configured; otherwise from NOAA's station at the Mount Adams Ranger Station.
Every comparison is kept, so the page can show a running average of how far off we are.
This is also the raw material for teaching the forecast about the valley later.
"""

import os
from datetime import timedelta

import requests

import config

NCEI = "https://www.ncei.noaa.gov/access/services/data/v1"


def prediction(data, today):
    """What we're forecasting today, to be checked tomorrow."""
    periods = data["forecast"]["periods"]
    hi = next((p["temp"] for p in periods if p.get("is_daytime")), None)
    lo = next((p["temp"] for p in periods if p.get("is_daytime") is False), None)
    snow_fc = (data.get("snow") or {}).get("forecast") or []
    snow_today = next((f["town_snow_in"] for f in snow_fc if f["day"] == "Today"), None)
    return {"high": hi, "low": lo, "snow_in": snow_today}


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
            "snow_in": None, "source": "neighbourhood stations"}


def _noaa_actual(day):
    """NOAA's co-op station reports once a day, and can lag by a day or so."""
    try:
        rows = requests.get(NCEI, params={
            "dataset": "daily-summaries", "stations": config.RECORDS_STATION_ID,
            "dataTypes": "TMAX,TMIN,PRCP,SNOW", "startDate": day.isoformat(),
            "endDate": day.isoformat(), "units": "standard", "format": "json"},
            headers={"User-Agent": config.USER_AGENT}, timeout=60).json()
    except Exception as e:
        print(f"NOAA actuals unavailable: {e}")
        return None
    if not rows:
        return None
    r = rows[0]
    num = lambda k: float(r[k]) if r.get(k) not in (None, "") else None
    return {"high": num("TMAX"), "low": num("TMIN"), "precip_in": num("PRCP"),
            "snow_in": num("SNOW"), "source": "Mount Adams Ranger Station (NOAA)"}


def actual(day):
    wu, noaa = _wu_actual(day), _noaa_actual(day)
    if wu and noaa and noaa.get("snow_in") is not None:
        wu["snow_in"] = noaa["snow_in"]          # stations don't measure snowfall
    return wu or noaa


# ---------- compare ----------

def _verdict(miss, close=3, ok=6):
    if miss is None:
        return None
    if abs(miss) <= close:
        return "Nailed it"
    if abs(miss) <= ok:
        return "Close"
    return f"Missed by {abs(miss):.0f}°"


def check(items, today, fetch=actual):
    """items: saved forecasts, newest first. Fills in the result for yesterday and
    returns the scorecard for the page and the script (or None)."""
    by_date = {i["date"]: i for i in items}
    yday, two_ago = today - timedelta(days=1), today - timedelta(days=2)
    y_item, t_item = by_date.get(yday.isoformat()), by_date.get(two_ago.isoformat())
    if not y_item or not y_item.get("predicted"):
        return None

    measured = fetch(yday)
    if not measured:
        return {"date": yday.isoformat(), "status": "waiting",
                "note": "Measurements for yesterday aren't in yet."}

    rows = []
    hi_fc = y_item["predicted"].get("high")
    if hi_fc is not None and measured.get("high") is not None:
        miss = measured["high"] - hi_fc
        rows.append({"what": f"{yday:%A}'s high", "forecast": hi_fc,
                     "actual": measured["high"], "miss": miss, "verdict": _verdict(miss)})
    lo_fc = (t_item or {}).get("predicted", {}).get("low")
    if lo_fc is not None and measured.get("low") is not None:
        miss = measured["low"] - lo_fc
        rows.append({"what": f"{yday:%A} morning's low", "forecast": lo_fc,
                     "actual": measured["low"], "miss": miss, "verdict": _verdict(miss)})
    sn_fc, sn_act = y_item["predicted"].get("snow_in"), measured.get("snow_in")
    if sn_act is not None and sn_fc is not None and (sn_fc or sn_act):
        miss = sn_act - sn_fc
        rows.append({"what": f"{yday:%A}'s snow in town", "forecast": sn_fc,
                     "actual": sn_act, "miss": miss, "unit": "in",
                     "verdict": "Nailed it" if abs(miss) <= 1 else
                                ("Close" if abs(miss) <= 2 else f"Missed by {abs(miss):.0f}\"")})

    y_item["actual"] = measured
    y_item["score"] = rows
    return {"date": yday.isoformat(), "status": "done", "rows": rows,
            "source": measured["source"], "running": running_average(items)}


def running_average(items):
    """Average miss on highs and lows over everything we've kept."""
    temps = [abs(r["miss"]) for i in items for r in i.get("score", [])
             if r.get("unit") != "in"]
    if len(temps) < 3:
        return None
    return {"avg_miss_deg": round(sum(temps) / len(temps), 1), "checks": len(temps)}
