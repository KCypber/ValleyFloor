"""Shows today's "Good day for" picks and the data behind them. Publishes nothing."""
import sys, os, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT); os.chdir(ROOT)
from datetime import datetime
import net; net.install()
import weather, blocks
today = datetime.now(blocks.TZ).date()
data = weather.gather(today)
for k in ("five_day", "blocks", "snow", "aqi", "air"): print("LOOK", k, json.dumps(data.get(k), default=str)[:3800])
print("LOOK period", json.dumps(data["forecast"]["periods"][:2], default=str))
try:
    import goodday
    for p in goodday.picks(data, today): print("LOOK PICK", p)
except ImportError: pass
