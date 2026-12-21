"""Checks tonight's low and the scoring log with live data. Publishes nothing."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import valley, neighbour, weather, scorecard, models, webpage

today = datetime.now(ZoneInfo("America/Los_Angeles")).date()
meas, past = neighbour.morning_lows(), valley.past_lows([1])
err = []
for d in sorted(meas):
    v = valley.blend({m: {d: p[1][d]} for m, p in past.items() if d in p[1]}, past, meas, d, 1, d)
    if v is not None:
        err.append(v - meas[d])
print("DRY nights", len(err), "miss", round(sum(map(abs, err)) / len(err), 2))
data = weather.gather(today)
print("DRY nights shown", [(p["name"], p["temp"], p.get("nws_temp")) for p in data["forecast"]["periods"] if not p["is_daytime"]])
print("DRY tonight:", next(p["detail"] for p in data["forecast"]["periods"] if not p["is_daytime"])[:160])
log = models.load_log(); log["runs"].pop(today.isoformat(), None); models.save_log(log, today)
models.run(data, today, webpage.load_items())
print("DRY log", {k: [x["low"] for x in v] for k, v in models.load_log()["runs"][today.isoformat()].items()})
import home
html = home.render(data, today, webpage.load_items(), None)
print("DRY page note:", "low is our own" in html)
