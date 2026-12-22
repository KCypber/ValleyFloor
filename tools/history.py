"""Collects past day-ahead forecasts and past measurements for the weights test, as one compact
block in the run log. Publishes nothing."""
import base64, json, lzma, time, sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
import requests
UA = {"User-Agent": "TroutLakeWeather (hello@troutlakeweather.com)"}
P = lambda *a: print("LOOK", *a, flush=True)
START, END = date(2024, 10, 1), date(2026, 12, 21)
SITES = {"TL": (45.9993, -121.5281), "PD": (45.5444, -121.6167)}
MODELS = {"ecmwf_ifs": date(2025, 7, 1), "ecmwf_ifs025": START, "ecmwf_aifs025_single": date(2025, 2, 20), "gfs_global": START,
          "gfs_graphcast025": START, "gem_seamless": START, "ncep_hrrr_conus": START, "ncep_nbm_conus": START,
          "icon_seamless": START, "ukmo_seamless": START}
def get(url, **kw):
    for w in (5, 20, 60, 90, 120, None):
        try:
            r = requests.get(url, headers=UA, timeout=90, **kw)
            if r.ok: return r
            why = f"{r.status_code} {r.text[:100]}"
            if r.status_code == 400: break
        except Exception as e: why = type(e).__name__
        if w is None: break
        time.sleep(w)
    raise RuntimeError(why)
def days(t, T, S, R):
    """{day: [calendar high, midnight-9am low, high and low over 2pm-2pm, snow and rain 7am-7am, cold-hours rain]}"""
    ix = {x: i for i, x in enumerate(t)}; out = {}
    d = date.fromisoformat(t[0][:10])
    def hrs(a, n):
        i = ix.get(a.strftime("%Y-%m-%dT%H:%M"))
        return range(i, min(i + n, len(t))) if i is not None else range(0)
    while d.isoformat() <= t[-1][:10]:
        m = datetime(d.year, d.month, d.day)
        def agg(V, r, f, n): 
            v = [V[i] for i in r if V and V[i] is not None]; return round(f(v), 2) if len(v) >= n else None
        cal, mor, win, snw = hrs(m, 24), hrs(m, 10), hrs(m - timedelta(hours=10), 25), hrs(m - timedelta(hours=16), 24)
        cold = [R[i] for i in snw if R and R[i] is not None and T[i] is not None and T[i] <= 33.5] if len(snw) == 24 else []
        row = [agg(T, cal, max, 23), agg(T, mor, min, 10), agg(T, win, max, 24), agg(T, win, min, 24), agg(S, snw, sum, 23), agg(R, snw, sum, 23), round(sum(cold), 2)]
        if any(v is not None for v in row[:6]): out[d.isoformat()] = row
        d += timedelta(days=1)
    return out
def one(job):
    site, m = job; la, lo = SITES[site]; res = {1: {}, 2: {}}
    a = MODELS[m]
    while a <= END:
        b = min(a + timedelta(days=91), END)
        v = [f"{x}_previous_day{n}" for n in (1, 2) for x in ("temperature_2m", "snowfall", "precipitation")]
        try:
            h = get("https://previous-runs-api.open-meteo.com/v1/forecast", params={"latitude": la, "longitude": lo, "models": m, "start_date": (a - timedelta(days=1)).isoformat(), "end_date": b.isoformat(), "timezone": "America/Los_Angeles", "temperature_unit": "fahrenheit", "hourly": ",".join(v)}).json()["hourly"]
            for n in (1, 2):
                g = days(h["time"], *[h.get(f"{x}_previous_day{n}") for x in ("temperature_2m", "snowfall", "precipitation")])
                res[n].update({k: x for k, x in g.items() if k >= a.isoformat()})
        except Exception as e: P("miss", site, m, a, e)
        a = b + timedelta(days=1)
    P("got", site, m, len(res[1]), len(res[2])); return f"{site}|{m}", res
D = {"f": {}, "obs": {}}
def acis(sid, el): 
    r = requests.post("https://data.rcc-acis.org/StnData", json={"sid": sid, "sdate": START.isoformat(), "edate": END.isoformat(), "elems": [{"name": n, "add": "t"} for n in el]}, timeout=90); return r.json()["data"]
D["obs"]["ranger"] = acis("USC00455659", ("maxt", "mint", "pcpn", "snow"))
D["obs"]["coco"] = acis("US1WAKL0007", ("snow", "snwd", "pcpn"))
sys.path.insert(0, ".")
import neighbor
D["obs"]["neighbor"] = {str(k): [v["high"], v["morning_low"]] for k, v in neighbor.daily().items()}
def agri():
    by = {}; a = START
    while a <= END:
        b = min(a + timedelta(days=29), END)
        try:
            t = get(f"https://www.usbr.gov/pn-bin/instant.pl?station=PARO&format=csv&year={a.year}&month={a.month}&day={a.day}&year={b.year}&month={b.month}&day={b.day}&pcode=OB").text
            for l in t.splitlines()[1:]:
                p = l.split(",")
                try: v = float(p[1])
                except Exception: continue
                if -35 <= v <= 118: by.setdefault(p[0][:10], []).append((int(p[0][11:13]), v))
        except Exception as e: P("usbr miss", a, e)
        a = b + timedelta(days=1)
    return {d: [max(v for _, v in r) if len({h for h, _ in r}) >= 23 else None, min((v for h, v in r if h <= 9), default=None) if len({h for h, _ in r if h <= 9}) == 10 else None] for d, r in by.items()}
with ThreadPoolExecutor(3) as ex:
    ag = ex.submit(agri); D["f"] = dict(ex.map(one, [(s, m) for s in SITES for m in MODELS])); D["obs"]["agrimet"] = ag.result()
P("obs", {k: len(v) for k, v in D["obs"].items()})
s = base64.b64encode(lzma.compress(json.dumps(D, separators=(",", ":")).encode())).decode(); P("size", len(s))
for i in range(0, len(s), 4000): print("BLOB", s[i:i + 4000])
