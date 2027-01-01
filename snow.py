"""Snow level and snowpack: where rain turns to snow, and how much is up on Adams.

Two parts:
1. Forecast snow level from the National Weather Service grid (the height snow reaches,
   about 1,000 ft below the freezing level).
2. Proof from SNOTEL: the automatic snow sites run by the USDA's Natural Resources
   Conservation Service. Free, no key. For each nearby site we pull snow depth, new snow,
   snow water and air temperature, and compare the snowpack with its normal (median).
   Using the temperature in town and at the SNOTEL sites, we also estimate where the
   freezing level is right now.
"""

from datetime import date, datetime, timedelta, timezone

import requests

import config
from air import _expand, TZ, M_TO_FT

AWDB = "https://wcc.sc.egov.usda.gov/awdbRestApi/services/v1"


# ---------- forecast snow level ----------

def forecast_snow_level(grid, today):
    """Lowest and highest forecast snow level for today and tomorrow, plus expected snow."""
    level = _expand(grid.get("snowLevel", {}).get("values"), lambda v: v * M_TO_FT)
    snowfall = _expand(grid.get("snowfallAmount", {}).get("values"), lambda v: v / 25.4,
                       spread=True)
    out = []
    now = datetime.now(TZ).replace(minute=0, second=0, microsecond=0)
    for offset, label in ((0, "Today"), (1, "Tomorrow")):
        day = today + timedelta(days=offset)
        hrs = [h for h in level if h.date() == day]
        if not hrs:
            continue
        snow_in_town = sum(v for h, v in snowfall.items() if h.date() == day)
        out.append({
            "day": label,
            "lowest_ft": round(min(level[h] for h in hrs), -2),
            "highest_ft": round(max(level[h] for h in hrs), -2),
            "town_snow_in": round(snow_in_town, 1),         # the whole day, midnight to midnight
            "town_snow_still_to_come_in": round(sum(v for h, v in snowfall.items() if h.date() == day
                                                    and h >= now), 1),
            "town_elevation_ft": config.TOWN_ELEVATION_FT,
        })
    return out


# ---------- SNOTEL ----------

def _get(path, **params):
    r = requests.get(f"{AWDB}/{path}", params=params,
                     headers={"User-Agent": config.USER_AGENT}, timeout=60)
    r.raise_for_status()
    return r.json()


def _series(station_json, element):
    for block in station_json.get("data", []):
        if block["stationElement"]["elementCode"] == element:
            return [v for v in block.get("values", []) if v.get("value") is not None]
    return []


def _day(v):
    return date.fromisoformat(v["date"][:10])


def bad_pair(d, swe):
    """Does this depth fit the snow's water content that day (a separate sensor)? Settled or
    fresh, real snow is roughly 3% to 60% water; outside that, the depth reading is wrong."""
    w = next((x["value"] for x in swe if _day(x) == _day(d)), None)
    if w is None or w < 1:
        return False
    return d["value"] <= 0 or not 0.03 <= w / d["value"] <= 0.60


def depth_problem(depth, swe, today):
    """Why the newest depth can't be trusted, or None if it looks right."""
    if not depth:
        return None
    if (today - _day(depth[-1])).days > 2:
        return "no recent depth reading"
    if bad_pair(depth[-1], swe):
        return "depth reading looks wrong"
    if (len(depth) >= 4 and len({d["value"] for d in depth[-4:]}) == 1 and len(swe) >= 4
            and swe[-1]["value"] - swe[-4]["value"] >= 0.5):
        return "depth sensor not updating"
    return None


def snotel(today):
    triplets = ",".join(config.SNOTEL_STATIONS)
    meta = {s["stationTriplet"]: s for s in _get("stations", stationTriplets=triplets)}
    begin = (today - timedelta(days=8)).isoformat()

    daily = {s["stationTriplet"]: s for s in _get(
        "data", stationTriplets=triplets, elements="SNWD,WTEQ",
        duration="DAILY", beginDate=begin, endDate=today.isoformat(),
        centralTendencyType="MEDIAN")}
    hourly = {s["stationTriplet"]: s for s in _get(
        "data", stationTriplets=triplets, elements="TOBS", duration="HOURLY",
        beginDate=(today - timedelta(days=1)).isoformat(), endDate=today.isoformat())}

    sites = []
    for t in config.SNOTEL_STATIONS:
        m = meta.get(t, {})
        depth = _series(daily.get(t, {}), "SNWD")
        swe = _series(daily.get(t, {}), "WTEQ")
        temp = _series(hourly.get(t, {}), "TOBS")
        site = {"name": m.get("name", t), "elevation_ft": m.get("elevation"),
                "latlon": (m["latitude"], m["longitude"]) if m.get("latitude") else None,
                "snow_depth_in": depth[-1]["value"] if depth else None,
                "new_snow_24h_in": (max(0, depth[-1]["value"] - depth[-2]["value"])
                                    if len(depth) >= 2 else None),
                "depth_change_7d_in": (depth[-1]["value"] - depth[-8]["value"]
                                       if len(depth) >= 8 else None),
                "snow_water_in": swe[-1]["value"] if swe else None,
                "pct_of_normal": None,
                "temp_f": temp[-1]["value"] if temp else None,
                "temp_time": temp[-1]["date"] if temp else None}
        if swe and swe[-1].get("median"):
            site["pct_of_normal"] = round(100 * swe[-1]["value"] / swe[-1]["median"])
        note = depth_problem(depth, swe, today)
        if note:
            print(f"{site['name']}: {note}; last depths {[d['value'] for d in depth[-4:]]}, "
                  f"water {[w['value'] for w in swe[-4:]]}")
            site.update(snow_depth_in=None, new_snow_24h_in=None, depth_change_7d_in=None,
                        depth_note=note)
        elif len(depth) >= 2 and (_day(depth[-1]) - _day(depth[-2]) != timedelta(days=1)
                                  or bad_pair(depth[-2], swe)):
            site["new_snow_24h_in"] = None       # nothing trustworthy to compare against
        sites.append(site)
    return sorted(sites, key=lambda s: s["elevation_ft"] or 0)


def observed_snow_level(town_temp_f, sites):
    """Estimate the freezing level from the town temperature and the SNOTEL temperatures,
    then put the snow level about 1,000 ft below it."""
    points = [(config.TOWN_ELEVATION_FT, town_temp_f)] if town_temp_f is not None else []
    points += [(s["elevation_ft"], s["temp_f"]) for s in sites
               if s["elevation_ft"] and s["temp_f"] is not None]
    points.sort()
    if len(points) < 2:
        return None
    if all(t <= 32 for _, t in points):
        return {"freezing_level_ft": None, "snow_level_ft": None,
                "note": "Below freezing at every height, from town up the mountain."}
    if all(t > 32 for _, t in points):
        # Above freezing everywhere: extend the usual 3.5°F per 1,000 ft cooling upward.
        top_elev, top_t = points[-1]
        fl = top_elev + (top_t - 32) / 3.5 * 1000
    else:
        fl = None
        for (e1, t1), (e2, t2) in zip(points, points[1:]):
            if (t1 > 32) != (t2 > 32) and t1 != t2:
                fl = e1 + (t1 - 32) * (e2 - e1) / (t1 - t2)
                break
        if fl is None:
            return None
    fl = round(fl, -2)
    return {"freezing_level_ft": fl, "snow_level_ft": max(0, fl - 1000),
            "note": "Estimated from temperatures in town and at the mountain snow sites."}


def town_snow_depth(today):
    """Latest snow depth on the ground in town, from NOAA's ranger station (reported by hand
    once a day, so it can lag a day or two)."""
    r = requests.get("https://www.ncei.noaa.gov/access/services/data/v1", params={
        "dataset": "daily-summaries", "stations": config.RECORDS_STATION_ID,
        "dataTypes": "SNWD", "startDate": (today - timedelta(days=1)).isoformat(),   # older is no use after a storm
        "endDate": today.isoformat(), "units": "standard", "format": "json"},
        headers={"User-Agent": config.USER_AGENT}, timeout=60)
    r.raise_for_status()
    rows = [x for x in r.json() if x.get("SNWD") not in (None, "")]
    return (float(rows[-1]["SNWD"]), rows[-1]["DATE"][:10]) if rows else (None, None)


def park_depths(town_depth, sites):
    """Estimate snow on the ground at each Sno-Park by elevation: a straight line between
    the town's measured depth and the average of the mountain snow sites. A rough guide."""
    up = [s for s in sites if s.get("elevation_ft") and s.get("snow_depth_in") is not None]
    if town_depth is None or not up:
        return {}
    top_elev = sum(s["elevation_ft"] for s in up) / len(up)
    top_depth = sum(s["snow_depth_in"] for s in up) / len(up)
    out = {}
    for name, elev, _ in config.SNO_PARKS:
        f = min(max((elev - config.TOWN_ELEVATION_FT) / (top_elev - config.TOWN_ELEVATION_FT), 0), 1)
        out[name] = round(town_depth + f * (top_depth - town_depth))
    return out


def _noaa_depth(station, when):
    """Newest snow depth from NOAA's 6-hourly snow reports at or before `when`: (inches, feet, time)."""
    when = when.astimezone(timezone.utc)
    t = when.replace(hour=when.hour // 6 * 6, minute=0, second=0, microsecond=0)
    for _ in range(4):
        r = requests.get("https://www.nohrsc.noaa.gov/nsa/discussions_text/Northwest/snowdepth/"
                         f"{t:%Y%m}/snowdepth_{t:%Y%m%d%H}_e.txt",
                         headers={"User-Agent": config.USER_AGENT}, timeout=60)
        if r.ok:
            for line in r.text.splitlines():
                p = line.split("|")
                if len(p) > 7 and p[0] == station and p[5] == "snowdepth" and p[8] == "in":
                    at = datetime.strptime(p[6], "%Y-%m-%d %H").replace(tzinfo=timezone.utc)
                    if when - at <= timedelta(hours=26) and 0 <= float(p[7]) <= 400:
                        return float(p[7]), int(p[4].split()[0]), at
        t -= timedelta(hours=6)
    return None


def public_town_depths(now=None):
    """Snow on the ground at the two public measuring spots in town: [(who, inches, when)]."""
    now, out = now or datetime.now(timezone.utc), []
    for who, station in config.TOWN_SNOW_BACKUPS:
        got = _noaa_depth(station, now)
        if got:
            out.append((who, round(got[0], 1), got[2]))
    return out


def gather(grid, today, town_temp_f):
    out = {"forecast": forecast_snow_level(grid, today), "snotel": [], "observed": None,
           "town_depth_in": None, "park_depth_in": {}}
    try:
        out["snotel"] = snotel(today)
        out["observed"] = observed_snow_level(town_temp_f, out["snotel"])
    except Exception as e:
        print(f"SNOTEL unavailable today ({e}).")
    depth = None
    try:                                        # measured by a neighbor most mornings
        import neighbor
        depth = neighbor.depth_now(today)
        if depth is not None:
            out["town_depth_source"] = "measured"
            print(f"Town snow depth measured by a neighbor: {depth}\"")
    except Exception as e:
        print(f"Neighbor's snow depth unavailable ({e}).")
    try:                                        # the ranger station and a volunteer observer
        others = public_town_depths()
        for who, inches, at in others:
            print(f"Town snow depth, {who}: {inches}\" at {at:%b %-d %H}:00 UTC")
        if depth is None and others:
            who, depth, at = others[0]
            out["town_depth_at"] = at
            out["town_depth_source"] = "measured"
            out["town_depth_by"] = who
            print(f"Using {who} for the town snow depth.")
        # Compare with the ranger station only: the neighbor reports to CoCoRaHS too, so the
        # volunteer's number may well be his own.
        ranger = next((o[1] for o in others if o[0] == "the ranger station"), None)
        if depth is not None and ranger is not None and abs(depth - ranger) > max(6, ranger / 2):
            print(f"CHECK: town snow depth {depth} is far from the ranger station's {ranger}.")
    except Exception as e:
        print(f"Public town snow depths unavailable ({e}).")
    try:
        if depth is None:
            depth, _ = town_snow_depth(today)       # NOAA's measured depth: often days late
    except Exception as e:
        print(f"NOAA town snow depth unavailable ({e}).")
    if depth is None:
        try:
            depth = model_town_depth()
            out["town_depth_source"] = "model"
            print(f"Town snow depth from the forecast model: {depth}\"")
        except Exception as e:
            print(f"Model town snow depth unavailable ({e}).")
    out["town_depth_in"] = depth
    try:
        import snowmap
        out["park_depth_in"] = snowmap.park_depths(depth, out["snotel"], today)
        out["park_depth_by"] = "map"
    except Exception as e:
        print(f"NOAA's snow map unavailable ({e}); using a straight line by elevation.")
        out["park_depth_in"] = park_depths(depth, out["snotel"])
    if getattr(config, "SNO_PARK_DAYS", False):
        import sno_parks
        out["park_days"] = sno_parks.gather(today)
    return out


def model_town_depth():
    """Snow on the ground in town right now, from the forecast model (Open-Meteo), in inches."""
    for attempt in range(3):
        try:
            r = requests.get("https://api.open-meteo.com/v1/forecast", params={
                "latitude": config.LAT, "longitude": config.LON, "current": "snow_depth"},
                timeout=45)
            r.raise_for_status()
            m = r.json()["current"]["snow_depth"]
            if m is None:
                raise ValueError("no value")
            return round(m * 39.37)
        except Exception as e:
            err = e
    raise err
