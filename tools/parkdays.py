"""Would an average of the models beat the weather service's blend (NBM) up where the Sno-Parks are, 1 to 4 days out?
Replays past forecasts at the mountain snow sites and scores them on what those sites measured. Publishes nothing."""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from collections import defaultdict
from datetime import date, timedelta
from statistics import mean
import requests
import snow
from blend import PAST, MODELS
NBM = "ncep_nbm_conus"; MODELS = [m for m in MODELS if m != "ncep_hrrr_conus"]; LEADS = (1, 2, 3, 4)
SPANS = [("2025-11-01", "2025-11-30"), ("2025-12-01", "2025-12-31"), ("2026-01-01", "2026-01-31"), ("2026-02-01", "2026-02-28"), ("2026-03-01", "2026-03-31"), ("2026-11-01", "2026-11-30"), ("2026-12-01", "2026-12-31")]
IDS = sys.argv[1:] or ["804:WA:SNTL", "702:WA:SNTL"] + [s for s in os.environ.get("MORE", "").split(",") if s]
IDS += ["504:OR:SNTL", "712:OR:SNTL"]      # Mount Hood, if they answer
meta = {s["stationTriplet"]: s for s in snow._get("stations", stationTriplets=",".join(IDS))}
said, got, jobs, STOP = defaultdict(dict), {}, [], time.time() + 1500
for sid, m in meta.items():
    print("LOOK site", sid, m["name"], m["elevation"], m["latitude"], m["longitude"])
    for a, b in SPANS:
        end = (date.fromisoformat(b) + timedelta(days=1)).isoformat()
        for go in range(4):
            try: d = snow._get("data", stationTriplets=sid, elements="SNWD,PREC,TMAX", duration="DAILY", beginDate=a, endDate=end)[0]; break
            except Exception as e: d = None; time.sleep(8)
        if not d: print("LOOK no data", sid, a); continue
        ser = {k: {v["date"][:10]: v["value"] for v in snow._series(d, k)} for k in ("SNWD", "PREC", "TMAX")}
        for k in ("SNWD", "PREC"):
            for x in ser[k]:
                n = (date.fromisoformat(x) + timedelta(days=1)).isoformat()
                if n in ser[k]:
                    g = ser[k][n] - ser[k][x]
                    if k == "SNWD" and -12 <= g <= 40: got[("snow", sid, x)] = max(0, g)
                    if k == "PREC" and 0 <= g <= 8: got[("precip", sid, x)] = g
        # the day's highest temperature is filed under the next morning on these sites
        for x, v in ser["TMAX"].items():
            if -20 < v < 90: got[("high", sid, (date.fromisoformat(x) - timedelta(days=1)).isoformat())] = v; got[("highsame", sid, x)] = v
        jobs += [(sid, m, a, b, mod) for mod in MODELS]
def pull(job):
    sid, m, a, b, mod = job
    for go in range(3):
        if time.time() > STOP: return "out of time"
        try:
            h = requests.get(PAST, timeout=75, params={"latitude": m["latitude"], "longitude": m["longitude"], "elevation": round(m["elevation"] / 3.281), "models": mod, "start_date": a, "end_date": b,
                "temperature_unit": "fahrenheit", "precipitation_unit": "inch", "timezone": "Etc/GMT+8", "hourly": ",".join(f"{v}_previous_day{n}" for v in ("temperature_2m", "precipitation", "snowfall") for n in LEADS)}).json()
            if "hourly" not in h: err = str(h)[:140]; time.sleep(15); continue
            h = h["hourly"]
            for v, k, f in (("temperature_2m", "high", max), ("precipitation", "precip", sum), ("snowfall", "snow", sum)):
                for n in LEADS:
                    by = defaultdict(list)
                    for t, x in zip(h["time"], h.get(f"{v}_previous_day{n}") or []):
                        if x is not None: by[t[:10]].append(x)
                    for day, xs in by.items():
                        if len(xs) >= 23: said[(k, n, mod)][(sid, day)] = f(xs)
            return None
        except Exception as e: err = repr(e)[-60:]
    return err
from concurrent.futures import ThreadPoolExecutor
for k in ("high", "precip", "snow"):
    for n in LEADS:
        for mod in MODELS: said[(k, n, mod)]
with ThreadPoolExecutor(6) as ex: res = list(ex.map(pull, jobs))
print("LOOK pulled", sum(r is None for r in res), "of", len(jobs), [(j[0][:3], j[2], j[4], r) for j, r in zip(jobs, res) if r][:6])
for k in ("high", "precip", "snow"):
    for n in LEADS: print("LOOK have", k, n, {m.split("_")[0] + "_" + m.split("_")[1][:5]: len(said[(k, n, m)]) for m in MODELS})
for tag in ("high", "highsame"):       # which filing of the measured high is right
    z = [abs(f - got[(tag, s, d)]) for (s, d), f in said[("high", 1, "ecmwf_ifs025")].items() if (tag, s, d) in got]; print("LOOK filing", tag, round(mean(z), 2) if z else None)
HI = min(("high", "highsame"), key=lambda tag: mean([abs(f - got[(tag, s, d)]) for (s, d), f in said[("high", 1, "ecmwf_ifs025")].items() if (tag, s, d) in got] or [99]))
def score(k, n, sites, label):
    g = HI if k == "high" else k; rows = []
    for s in sites:
        days = sorted({d for m in MODELS for (x, d) in said[(k, n, m)] if x == s and (g, s, d) in got})
        past = defaultdict(list)
        for d in days:
            f = {m: said[(k, n, m)][(s, d)] for m in MODELS if (s, d) in said[(k, n, m)]}; t = got[(g, s, d)]
            cut = (date.fromisoformat(d) - timedelta(days=n + 1)).isoformat(); old = (date.fromisoformat(d) - timedelta(days=45)).isoformat()
            hab = {m: [e for x, e in past[m] if old <= x <= cut] for m in f}
            if NBM in f and len(f) >= 5:
                o = {"NBM": f[NBM], "avg": mean(f.values()), "avg no NBM": mean(v for m, v in f.items() if m != NBM)}; o["half"] = (o["NBM"] + o["avg no NBM"]) / 2
                if all(len(h) >= 10 for h in hab.values()):
                    if k == "high":
                        fix = {m: v - mean(hab[m]) for m, v in f.items()}; o["NBM fixed"] = fix[NBM]; o["avg fixed"] = mean(fix.values())
                    rows.append((t, o, f))
            for m, v in f.items(): past[m].append((d, v - t))
    if k != "high": rows_all = rows; rows = [r for r in rows if r[0] >= (1 if k == "snow" else .1) or max(r[1].values()) >= (1 if k == "snow" else .1)]
    if len(rows) < 15: print("LOOK", label, k, n, "too few", len(rows)); return
    names = rows[0][1].keys()
    print("LOOK", label, k, "lead", n, "days", len(rows), "| miss", {m: round(mean(abs(r[1][m] - r[0]) for r in rows), 2) for m in names}, "| lean", {m: round(mean(r[1][m] - r[0] for r in rows), 2) for m in names})
    if k == "snow":
        big = [r for r in rows if r[0] >= 6]
        if big: print("LOOK    6+ inch days", len(big), {m: round(mean(abs(r[1][m] - r[0]) for r in big), 2) for m in names}, "inside models' low-high", round(mean(min(r[2].values()) <= r[0] <= max(r[2].values()) for r in rows), 2))
for k in ("high", "snow", "precip"):
    for n in LEADS:
        score(k, n, [s for s in meta if ":WA:" in s], "ADAMS"); score(k, n, list(meta), "ALL")
