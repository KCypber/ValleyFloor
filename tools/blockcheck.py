"""Live check of the time blocks, the 5-day chances and the rain gauge. Publishes nothing."""
import sys, os, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT); os.chdir(ROOT)
from datetime import datetime, timedelta
import net; net.install()
import blocks, gauge, neighbor, weather
now = datetime.now(blocks.TZ); P = lambda *a: print("LOOK", *a)
grid = weather.nws_forecast()["_grid"]
for d in (0, 1, 2):
    for b in blocks.forecast(grid, now.date() + timedelta(days=d)): P(d, b["name"], b["chance"], blocks.words(b), b["kind"], b["sky"], b["start"])
P("types", [(v["validTime"][5:22], [(x["coverage"], x["weather"]) for x in v["value"]]) for v in grid["weather"]["values"][:22]])
P("gauge", gauge.parse(neighbor._get("Current_Vantage_Pro.htm").text))
data = weather.gather(now.date()); P("in data", bool(data["blocks"]))
for x in data["five_day"]: P(x["label"], x["high"], x["low"], x["short"], x["chance"], "night", x["night_chance"], x["night_short"])
