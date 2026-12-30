"""Pull past morning rain forecasts and what fell, by the hour, and print them packed. Publishes nothing."""
import sys, os, json, time, zlib, base64
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT); os.chdir(ROOT)
from datetime import date, timedelta
from concurrent.futures import ThreadPoolExecutor
import requests, config, neighbor
P = lambda *a: print("LOOK", *a, flush=True)
LA, LO = config.LAT, config.LON; T0 = time.time()
A, B = date(2026, 4, 1), date(2026, 12, 28); DAYS = [A + timedelta(i) for i in range((B - A).days + 1)]
out = {"gauge": {str(d): v["precip_in"] for d, v in neighbor.daily().items()}}
def om(host, **p):
    for w in (15, 30, 60, 0):
        try:
            r = requests.get(f"https://{host}/v1/forecast", params={"latitude": LA, "longitude": LO, "timezone": "UTC", **p}, timeout=30)
            if r.ok: return r.json()["hourly"]
            if r.status_code != 429: return None
        except Exception: pass
        time.sleep(w if time.time() - T0 < 650 else 0)
def pack(v, k): return [None if x is None else round(x * k) for x in v]
h = om("historical-forecast-api.open-meteo.com", hourly="precipitation", models="ncep_hrrr_conus", start_date=A, end_date=B + timedelta(1))
out["truth"] = [h["time"][0], pack(h["precipitation"], 100)]          # hundredths of a mm, hour ending
def run(a):
    m, hr, d = a
    if time.time() - T0 > 640: return None
    h = om("single-runs-api.open-meteo.com", hourly="precipitation,precipitation_probability", models=m, run=f"{d}T{hr:02d}:00")
    return h and [h["time"][0], pack(h["precipitation"][:46], 100), pack(h["precipitation_probability"][:46], 1) if m.startswith("ncep_nbm") else None]
def iem(d):
    if time.time() - T0 > 640: return None
    try:
        time.sleep(.3); r = requests.get(f"https://mesonet.agron.iastate.edu/iemre/hourly/{d}/{LA}/{LO}/json", headers={"User-Agent": config.USER_AGENT}, timeout=20)
        x = r.json()["data"]; return [x[0]["valid_utc"], [round((q["hourly_precip_in"] or 0) * 100) for q in x]]
    except Exception: return None
def iems(): 
    with ThreadPoolExecutor(2) as ex: return dict(zip(map(str, DAYS), ex.map(iem, [d for d in DAYS if d < date(2026, 11, 27)])))
with ThreadPoolExecutor(1) as bg:
    f = bg.submit(iems)
    for m, hr in (("ncep_nbm_conus", 6), ("ncep_nbm_conus", 12), ("ncep_hrrr_conus", 12), ("ukmo_global_deterministic_10km", 0)):
        with ThreadPoolExecutor(4) as ex: got = list(ex.map(run, [(m, hr, d) for d in DAYS]))
        out[f"{m}{hr:02d}"] = dict(zip(map(str, DAYS), got)); P(m, hr, sum(g is not None for g in got), "of", len(DAYS), round(time.time() - T0), "s")
    out["iem"] = f.result(); P("iem", sum(v is not None for v in out["iem"].values()), round(time.time() - T0))
z = base64.b64encode(zlib.compress(json.dumps(out, separators=(",", ":")).encode(), 9)).decode(); P("size", len(z))
for i in range(0, len(z), 3000): print("PACK", z[i:i + 3000], flush=True)
print("PACKEND", flush=True)
