"""Prints what the measuring stations say right now. Publishes nothing."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
import neighbor, scorecard, station
today = datetime.now(ZoneInfo("America/Los_Angeles")).date()
y = today - timedelta(days=1)
def show(name, fn):
    try:
        print("LOOK", name, fn())
    except Exception as e:
        print("LOOK", name, "failed", e)
show("neighbor now", neighbor.latest)
show("CW4887 now", station.latest)
show("CW4887 today", lambda: [station.day_actual(d) for d in (today, y)])
show("neighbor days", lambda: {str(k): v for k, v in neighbor.daily().items() if k >= today - timedelta(days=4)})
def log():
    l = neighbor.snow_log()
    return {"updated": str(l["updated"]), "depth": l["depth_in"], "new": {str(k): v for k, v in list(l["new"].items())}}
show("snow log", log)
show("snow log file", lambda: neighbor._get("Trout%20Lake%20Snow%20Data.pdf").headers.get("Last-Modified"))
import snow
show("other snow depths", lambda: [(w, i, str(t)) for w, i, t in snow.public_town_depths()])
def quiet():
    neighbor.depth_now = lambda t: None
    snow.snotel = lambda t: []
    snow.forecast_snow_level = lambda g, t: []
    o = snow.gather({}, today, None)
    return o["town_depth_in"], o.get("town_depth_by")
show("if the neighbor went quiet", quiet)
show("NOAA yesterday", lambda: scorecard._noaa_actual(y))
show("NOAA day before", lambda: scorecard._noaa_actual(y - timedelta(days=1)))
import io, pypdf
raw = neighbor._get("Trout%20Lake%20Snow%20Data.pdf").content
for l in pypdf.PdfReader(io.BytesIO(raw)).pages[0].extract_text(extraction_mode="layout").splitlines()[:90]:
    if l.strip(): print("LOOK|", l)
import requests
for d in ("troutlakeweather.com", "parkdaleweather.com"):
    for t in ("MX", "TXT"):
        r = requests.get("https://dns.google/resolve", params={"name": d, "type": t}, timeout=30).json()
        print("LOOK mail", d, t, [a["data"] for a in r.get("Answer", [])])
