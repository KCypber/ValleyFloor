"""Snow on the ground at each Sno-Park, with and without the depth reported at Snow King. Publishes nothing."""
import builtins, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from datetime import datetime
import config, snow, snowmap, neighbor
p = builtins.print; builtins.print = lambda *a, **k: p("LOOK", *a, **k)
today = datetime.now(snow.TZ).date(); s = snow.snotel(today); t = neighbor.depth_now(today)
print("town", t, [(x["name"], x["snow_depth_in"], x["latlon"]) for x in s])
print("old line", snow.park_depths(t, s)); snowmap.park_depths(t, s, today)
config.SNO_PARK_REPORTS = {}; print("without the report:"); snowmap.park_depths(t, s, today)
