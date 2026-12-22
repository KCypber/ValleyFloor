"""Lists every automatic snow site near the mountains, with elevation and distance. Publishes nothing."""
import os, sys, math, requests
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from datetime import date, timedelta
B = "https://wcc.sc.egov.usda.gov/awdbRestApi/services/v1/"
def mi(a, b, c, d):
    x = math.radians(d - b) * math.cos(math.radians((a + c) / 2)); return 3959 * math.hypot(x, math.radians(c - a))
for name, la, lo in (("Adams", 46.2024, -121.4909), ("Hood", 45.3735, -121.6959)):
    for net in ("SNTL", "SNOW", "SNTLT", "MSNT", "COOP"):
        try:
            r = requests.get(B + "stations", params={"stationTriplets": f"*:WA:{net},*:OR:{net}", "activeOnly": "true"}, timeout=120)
            for s in sorted(r.json(), key=lambda s: -s["elevation"]):
                d = mi(la, lo, s["latitude"], s["longitude"])
                if d < 28 and s["elevation"] > 3900:
                    print("SITE", name, net, s["stationTriplet"], s["name"], s["elevation"], "ft", round(d, 1), "mi", s.get("beginDate", "")[:10])
        except Exception as e:
            print("SITE", name, net, "failed", str(e)[:150])
d = date.today()
for h in ("06", "12"):
    u = f"https://www.nohrsc.noaa.gov/nsa/discussions_text/Northwest/snowdepth/{d:%Y%m}/snowdepth_{d:%Y%m%d}{h}_e.txt"
    try:
        r = requests.get(u, timeout=60, headers={"User-Agent": "valleyfloor"}); print("SITE", u[-40:], r.status_code)
        for l in r.text.splitlines():
            p = l.split("|")
            try: la, lo = float(p[2]), float(p[3])
            except Exception: continue
            if min(mi(46.2024, -121.4909, la, lo), mi(45.3735, -121.6959, la, lo)) < 22: print("SITE NOAA", l)
    except Exception as e: print("SITE", h, e)
for q in ("https://www.nohrsc.noaa.gov/interactive/html/graph.html?ql=station&zoom=&loc=46.17%2C-121.50&units=0", "https://api.open-meteo.com/v1/forecast?latitude=46.17&longitude=-121.50&elevation=7500&hourly=snow_depth&forecast_days=1"):
    try:
        r = requests.get(q, timeout=60); print("SITE", r.status_code, r.text[:300].replace("\n", " "))
    except Exception as e: print("SITE", e)
