"""Lists weather stations on and around Mount Adams that public feeds carry. Publishes nothing."""
import requests, math, re
H = {"User-Agent": "TroutLakeWeather (hello@troutlakeweather.com)"}
def mi(la, lo): return 3959 * math.hypot(math.radians(la - 46.2024), math.radians(lo + 121.4909) * math.cos(math.radians(46.2)))
seen = {}
url = "https://api.weather.gov/stations?state=WA&limit=500"
for _ in range(20):
    r = requests.get(url, headers=H, timeout=60)
    if not r.ok: print("SITE nws", r.status_code); break
    j = r.json()
    if not j["features"]: break
    for f in j["features"]:
        lo, la = f["geometry"]["coordinates"]; p = f["properties"]
        ft = (p["elevation"]["value"] or 0) * 3.281
        if mi(la, lo) < 16: seen[p["stationIdentifier"]] = (round(ft), round(mi(la, lo), 1), p["name"], p.get("provider"), p.get("subProvider"))
    url = (j.get("pagination") or {}).get("next")
    if not url: break
print("SITE nws stations within 16 mi:", len(seen))
for k, v in sorted(seen.items(), key=lambda x: -x[1][0]): print("SITE", k, *v)
for u in ("https://www.nohrsc.noaa.gov/nsa/discussions_text/Northwest/snowdepth/202612/snowdepth_2026122212_e.txt",):
    r = requests.get(u, headers=H, timeout=60)
    for l in r.text.splitlines():
        p = l.split("|")
        try:
            if mi(float(p[2]), float(p[3])) < 16: print("SITE snowdepth", l)
        except Exception: pass
for u in ("https://explore.synopticdata.com/metadata/map/4d?bbox=-121.8,46.0,-121.2,46.4", "https://api.synopticdata.com/v2/stations/metadata?radius=46.2024,-121.4909,16&token=demotoken"):
    try:
        r = requests.get(u, headers=H, timeout=40); print("SITE", u[:60], r.status_code, re.sub(r"\s+", " ", r.text)[:1500])
    except Exception as e: print("SITE", u[:60], str(e)[:120])
