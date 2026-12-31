"""Shows today's "Good day for" picks and the data behind them. Publishes nothing."""
import sys, os, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT); os.chdir(ROOT)
from datetime import datetime
import net; net.install()
import config; config.GOOD_DAY = True
import weather, blocks, goodday, skyclock
today = datetime.now(blocks.TZ).date()
data = weather.gather(today)
import json as J
p = data["good_day"]; print("LOOK", J.dumps([p[k] for k in ("late","best","when","why","windows")], default=str)[:3000]); print("LOOK script", goodday.for_script(p)); print("LOOK card", len(goodday.card(p)))
import re; print("LOOK sky", re.sub(r"<[^>]+>", " ", skyclock.card(today)))
