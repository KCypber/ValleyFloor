"""Does an hourly rain estimate match the neighbor's gauge? How far back do past runs go? Publishes nothing."""
import sys, os, re, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT); os.chdir(ROOT)
from datetime import date, timedelta, datetime
from concurrent.futures import ThreadPoolExecutor
import requests, config, neighbor
P = lambda *a: print("LOOK", *a, flush=True)
H = {"User-Agent": config.USER_AGENT}
LA, LO = config.LAT, config.LON
def iem(d, la=LA, lo=LO):
    for _ in range(3):
        try:
            r = requests.get(f"https://mesonet.agron.iastate.edu/iemre/hourly/{d}/{la}/{lo}/json", headers=H, timeout=60)
            if r.ok: return r.json()["data"]
        except Exception: time.sleep(2)
    return None
x = iem("2026-12-20"); P("iem sample", len(x or []), (x or [])[:2])
gauge = {d: v["precip_in"] for d, v in neighbor.daily().items() if d < date.today()}
P("gauge days", len(gauge), min(gauge), max(gauge), "total", round(sum(gauge.values()), 2))
src = {}
if x:
    k = next(k for k in x[0] if "precip" in k)
    with ThreadPoolExecutor(4) as ex: got = dict(zip(gauge, ex.map(iem, map(str, gauge))))
    src["iem"] = {d: (sum(h[k] or 0 for h in v) if v else None) for d, v in got.items()}
def om(url, m=None):
    p = {"latitude": LA, "longitude": LO, "hourly": "precipitation", "timezone": "America/Los_Angeles", "precipitation_unit": "inch", "start_date": min(gauge), "end_date": max(gauge)}
    if m: p["models"] = m
    r = requests.get(url, params=p, timeout=60); h = r.json()["hourly"]; o = {}
    for t, v in zip(h["time"], h["precipitation"]):
        if v is not None: o[date.fromisoformat(t[:10])] = o.get(date.fromisoformat(t[:10]), 0) + v
    return o
for n, u, m in (("era5land", "https://archive-api.open-meteo.com/v1/archive", "era5_land"), ("hrrr", "https://historical-forecast-api.open-meteo.com/v1/forecast", "ncep_hrrr_conus")):
    try: src[n] = om(u, m)
    except Exception as e: P(n, e)
W = "https://wcc.sc.egov.usda.gov/awdbRestApi/services/v1/data"
for t in ("804:WA:SNTL", "1104:WA:SNTL", "702:WA:SNTL"):
    try:
        v = requests.get(W, params={"stationTriplets": t, "elements": "PRCPSA", "duration": "DAILY", "beginDate": str(min(gauge)), "endDate": str(max(gauge))}, timeout=60).json()[0]["data"][0]["values"]
        src[t] = {date.fromisoformat(q["date"][:10]): q.get("value") for q in v}
    except Exception as e: P(t, e)
def corr(a, b):
    n = len(a); ma, mb = sum(a)/n, sum(b)/n; c = sum((p-ma)*(q-mb) for p, q in zip(a, b)); return c / ((sum((p-ma)**2 for p in a)*sum((q-mb)**2 for q in b))**.5 or 1)
for n, s in src.items():
    ds = [d for d in gauge if s.get(d) is not None]
    if len(ds) < 10: P(n, "too few", len(ds)); continue
    agree = sum((gauge[d] >= .02) == (s[d] >= .02) for d in ds)
    P(n, "days", len(ds), "corr", round(corr([gauge[d] for d in ds], [s[d] for d in ds]), 2), "total", round(sum(s[d] for d in ds), 2), "gauge", round(sum(gauge[d] for d in ds), 2), "wet/dry agree", agree, "said wet, gauge dry", sum(s[d] >= .02 > gauge[d] for d in ds), "missed", sum(gauge[d] >= .02 > s[d] for d in ds))
for d in sorted(gauge): P(d, "gauge", gauge[d], {n: (round(s[d], 2) if s.get(d) is not None else None) for n, s in src.items()})
for m, hr in (("ncep_nbm_conus", 12), ("ncep_nbm_conus", 11), ("ecmwf_ifs025", 6), ("gfs_global", 6), ("gem_seamless", 0), ("gem_global", 0), ("icon_global", 6), ("ncep_hrrr_conus", 12), ("ukmo_global_deterministic_10km", 0)):
    o = []
    for d in ("2025-01-15", "2025-06-15", "2025-10-15", "2025-12-15", "2026-02-15", "2026-04-15", "2026-08-15", "2026-11-15", "2026-12-20"):
        r = requests.get("https://single-runs-api.open-meteo.com/v1/forecast", params={"latitude": LA, "longitude": LO, "hourly": "precipitation,precipitation_probability", "models": m, "run": f"{d}T{hr:02d}:00"}, timeout=60)
        h = r.json().get("hourly", {}) if r.ok else {}
        o.append((d[2:7], r.status_code, sum(v is not None for v in h.get("precipitation", [])), sum(v is not None for v in h.get("precipitation_probability", []))))
    P("runs", m, hr, o)
