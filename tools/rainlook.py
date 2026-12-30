"""Pull past morning rain forecasts, politely (one at a time), and print them. Publishes nothing."""
import sys, os, json, time, collections
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from datetime import date, timedelta
import requests, config
P = lambda *a: print("LOOK", *a, flush=True)
T0 = time.time(); codes = collections.Counter()
span = lambda a, b: [a + timedelta(i) for i in range((b - a).days + 1)][::-1]
NOVDEC, OCT, REST = span(date(2026, 11, 1), date(2026, 12, 28)), span(date(2026, 10, 1), date(2026, 10, 31)), span(date(2026, 4, 1), date(2026, 5, 31))
jobs = [(m, d) for d in NOVDEC for m in ("ncep_nbm_conus", "ncep_hrrr_conus")] + [("ncep_nbm_conus", d) for d in OCT + REST]
wait = 8
for m, d in jobs:
    for go in range(4):
        if time.time() - T0 > 2200: break
        try:
            r = requests.get("https://single-runs-api.open-meteo.com/v1/forecast", timeout=20, params={
                "latitude": config.LAT, "longitude": config.LON, "timezone": "UTC", "models": m, "run": f"{d}T12:00", "forecast_days": 3,
                "hourly": "precipitation" + (",precipitation_probability" if "nbm" in m else "")})
            codes[r.status_code] += 1
            if r.ok:
                h = r.json()["hourly"]; k = lambda v, s: [None if x is None else round(x * s) for x in v[:46]]
                print("PK", json.dumps([m, str(d), h["time"][0], k(h["precipitation"], 100), k(h.get("precipitation_probability", []), 1)], separators=(",", ":")), flush=True); break
            if r.status_code == 429: codes[r.text[:90]] += 1; time.sleep(wait * (go + 1)); continue
            break
        except Exception as e: codes[type(e).__name__] += 1
    time.sleep(.5)
P("codes", dict(codes), round(time.time() - T0), "s")
