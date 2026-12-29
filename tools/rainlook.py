"""What rain history is available by the hour? Publishes nothing."""
import sys, os, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT); os.chdir(ROOT)
import requests, config, neighbor
P = lambda *a: print("LOOK", *a)
H = {"User-Agent": config.USER_AGENT}
seen = set()
def links(page):
    try: r = requests.get(neighbor.BASE + page, headers=H, timeout=30)
    except Exception as e: P(page, e); return []
    P("page", page or "(home)", r.status_code, len(r.text), r.headers.get("Last-Modified"))
    return re.findall(r'(?:href|src)\s*=\s*"([^"#]+)"', r.text, re.I) if r.ok else []
todo = ["", "Current_Vantage_Pro.htm"]
while todo and len(seen) < 25:
    p = todo.pop(0)
    if p in seen: continue
    seen.add(p); l = sorted(set(links(p))); P("  links", l[:70])
    todo += [x for x in l if re.search(r"\.html?$", x, re.I) and not x.startswith("http")]
for f in ("downld02.txt", "downld08.txt", "downld.txt", "Rain_History.htm", "Rain.htm", "OutsideTempHistory.gif", "RainHistory.gif", "NOAAPRYR.TXT", "NOAAYR.TXT"):
    r = requests.get(neighbor.BASE + f, headers=H, timeout=30); P("file", f, r.status_code, len(r.content), r.headers.get("Last-Modified"))
    if r.ok and f.endswith(".txt"): P(r.text[:600]); P(r.text[-500:])
t = re.sub(r"[\s|]*\|[\s|]*", "|", re.sub(r"<[^>]+>", "|", neighbor._get("Current_Vantage_Pro.htm").text.replace("&nbsp;", " "))); P("current", t[:1800])
j = requests.get("https://api.weather.gov/stations/C4887/observations", params={"limit": 500}, headers=H, timeout=45).json()["features"]
P("C4887", len(j), [(f["properties"]["timestamp"], {k: v.get("value") for k, v in f["properties"].items() if "recip" in k}) for f in (j[:3] + j[-2:])])
s = requests.get("https://api.weather.gov/points/%s,%s/stations" % (config.LAT, config.LON), headers=H, timeout=45).json()["features"]
P("stations", [(f["properties"]["stationIdentifier"], f["properties"]["name"], f["geometry"]["coordinates"]) for f in s[:25]])
W = "https://wcc.sc.egov.usda.gov/awdbRestApi/services/v1/"
for x in requests.get(W + "stations", params={"stationTriplets": "*:WA:SNTL", "elements": "PREC", "durations": "HOURLY"}, timeout=60).json():
    if abs(x["latitude"] - config.LAT) < .4 and abs(x["longitude"] - config.LON) < .6: P("snotel", x["stationTriplet"], x["name"], x["elevation"], x["latitude"], x["longitude"])
for url, p in (("https://single-runs-api.open-meteo.com/v1/forecast", {"run": "2026-12-20T12:00"}), ("https://historical-forecast-api.open-meteo.com/v1/forecast", {"start_date": "2026-12-20", "end_date": "2026-12-20"})):
    for m in ("ncep_nbm_conus", "ecmwf_ifs025", "gfs_global", "ncep_hrrr_conus"):
        r = requests.get(url, params={"latitude": config.LAT, "longitude": config.LON, "hourly": "precipitation,precipitation_probability", "models": m, "timezone": "UTC", **p}, timeout=60)
        P(url[8:30], m, r.status_code, r.text[:200] if not r.ok else [(k, v[:30]) for k, v in r.json()["hourly"].items() if k != "time"])
