"""Compares the neighbor's snow log with the CoCoRaHS and ranger station reports, day by day."""
import os, sys, requests
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from datetime import datetime, timedelta, timezone
import config, neighbor
log = neighbor.snow_log()
print("LOOK log", log["updated"], {str(k): v for k, v in log["new"].items()})
now = datetime.now(timezone.utc); seen = {}
for kind in ("snowfall", "snowdepth"):
    t = now.replace(hour=now.hour // 6 * 6, minute=0, second=0, microsecond=0)
    for _ in range(4 * 9):
        r = requests.get(f"https://www.nohrsc.noaa.gov/nsa/discussions_text/Northwest/{kind}/{t:%Y%m}/{kind}_{t:%Y%m%d%H}_e.txt", headers={"User-Agent": config.USER_AGENT}, timeout=60)
        if r.ok:
            for l in r.text.splitlines():
                p = l.split("|")
                if p[0] in ("WA-KL-7", "WA-KL-21", "MTAW1"): seen[l] = 1
        t -= timedelta(hours=6)
for l in sorted(seen): print("LOOK noaa", l)
for sid in ("US1WAKL0007", "US1WAKL0021"):
    r = requests.post("https://data.rcc-acis.org/StnData", json={"sid": sid, "sdate": "2026-11-20", "edate": "2026-12-22", "elems": [{"name": n, "add": "t"} for n in ("snow", "snwd", "pcpn")]}, timeout=60)
    try: print("LOOK acis", sid, [d for d in r.json()["data"] if d[1][0] not in ("M", "0.0")])
    except Exception as e: print("LOOK acis", sid, r.status_code, r.text[:200])
