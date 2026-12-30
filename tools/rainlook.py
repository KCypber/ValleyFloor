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
    for _ in range(1):
        try:
            r = requests.get(f"https://mesonet.agron.iastate.edu/iemre/hourly/{d}/{la}/{lo}/json", headers=H, timeout=20)
            if r.ok: return r.json()["data"]
        except Exception: pass
    return None
def st4(d):
    for _ in range(1):
        try:
            r = requests.get("https://mesonet.agron.iastate.edu/json/stage4.py", params={"lat": LA, "lon": LO, "valid": str(d), "tz": "UTC"}, headers=H, timeout=20)
            if r.ok: return r.json()["data"]
            err = r.status_code, r.text[:200]
        except Exception as e: err = e
    P("st4", d, err); return None
from zoneinfo import ZoneInfo
PT = ZoneInfo("America/Los_Angeles"); UTC = ZoneInfo("UTC")
def corr(a, b):
    n = len(a); ma, mb = sum(a)/n, sum(b)/n; c = sum((p-ma)*(q-mb) for p, q in zip(a, b)); return c / ((sum((p-ma)**2 for p in a)*sum((q-mb)**2 for q in b))**.5 or 1)
gauge = {d: v["precip_in"] for d, v in neighbor.daily().items() if d < date(2026, 12, 20)}
T0 = time.time()
P("st4 sample", (st4("2026-11-30") or [])[:4], (st4("2026-12-10") or [])[-3:])
days = [date(2026, 10, 30) + timedelta(i) for i in range(53)]
H4, HI = {}, {}
with ThreadPoolExecutor(8) as ex:
    for d, v in zip(days, ex.map(st4, days)):
        for h in v or []:
            t = datetime.fromisoformat(h.get("end_valid", h.get("valid", "")).replace("Z", "+00:00")); q = h.get("p01m"); q = q / 25.4 if q is not None else h.get("p01i")
            if q is not None: H4[t] = q
    for d, v in zip(days, ex.map(lambda d: iem(d), map(str, days))):
        for h in v or []: HI[datetime.fromisoformat(h["valid_utc"].replace("Z", "+00:00"))] = h["hourly_precip_in"] or 0
r = requests.get("https://historical-forecast-api.open-meteo.com/v1/forecast", params={"latitude": LA, "longitude": LO, "hourly": "precipitation", "timezone": "UTC", "precipitation_unit": "inch", "start_date": "2026-10-30", "end_date": "2026-12-21", "models": "ncep_hrrr_conus"}, timeout=60).json()["hourly"]
HH = {datetime.fromisoformat(t).replace(tzinfo=UTC): v for t, v in zip(r["time"], r["precipitation"]) if v is not None}
P("secs", round(time.time() - T0)); P("hours", len(H4), len(HI), len(HH))
for n, S in (("st4", H4), ("iemre", HI), ("hrrr", HH)):
    if not S: continue
    for a0, b0 in ((date(2026, 11, 1), date(2026, 11, 25)), (date(2026, 11, 26), date(2026, 12, 19)), (date(2026, 11, 1), date(2026, 12, 19))):
        ds = [d for d in gauge if a0 <= d <= b0]; o = []
        for sh in range(-12, 31, 2):
            day = {}
            for t, v in S.items(): k = (t - timedelta(hours=sh + 1) + timedelta(minutes=30)).astimezone(PT).date(); day[k] = day.get(k, 0) + v
            o.append((sh, round(corr([gauge[d] for d in ds], [day.get(d, 0) for d in ds]), 2)))
        P(n, a0, b0, "best shift", max(o, key=lambda x: x[1]), "none", dict(o)[0], o)
def probe(a):
    (m, hr), d = a
    try:
        r = requests.get("https://single-runs-api.open-meteo.com/v1/forecast", params={"latitude": LA, "longitude": LO, "hourly": "precipitation,precipitation_probability", "models": m, "run": f"{d}T{hr:02d}:00"}, timeout=25)
        h = r.json().get("hourly", {}) if r.ok else {}
        return d[2:7], r.status_code, sum(v is not None for v in h.get("precipitation", [])), sum(v is not None for v in h.get("precipitation_probability", []))
    except Exception as e: return d[2:7], "slow"
D = ("2025-03-15", "2025-10-15", "2025-12-15", "2026-02-15", "2026-04-15", "2026-08-15", "2026-11-15", "2026-12-20")
with ThreadPoolExecutor(6) as ex:
    for m in (("ncep_nbm_conus", 12), ("ncep_nbm_conus", 6), ("ecmwf_ifs025", 6), ("gfs_global", 6), ("gem_global", 0), ("icon_global", 6), ("ncep_hrrr_conus", 12), ("ukmo_global_deterministic_10km", 0)):
        t = time.time(); P("runs", m, list(ex.map(probe, [(m, d) for d in D])), round(time.time() - t), "s")
