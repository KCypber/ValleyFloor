"""Writes docs/now.json with the current temperature, so the page can show 'right now'.

Runs every 20 minutes with the satellite job. The page reads this file in the browser,
so the number stays fresh between the once-a-day forecast builds.
"""
import json
import os
from datetime import datetime, timezone

import requests

import config


def main():
    r = requests.get("https://api.open-meteo.com/v1/forecast", params={
        "latitude": config.LAT, "longitude": config.LON,
        "current": "temperature_2m,apparent_temperature",
        "temperature_unit": "fahrenheit", "timezone": "UTC"}, timeout=30)
    r.raise_for_status()
    cur = r.json()["current"]
    out = {"temp": round(cur["temperature_2m"]),
           "feels": round(cur["apparent_temperature"]),
           "time": datetime.now(timezone.utc).isoformat(timespec="minutes")}
    os.makedirs(config.SITE_DIR, exist_ok=True)
    with open(os.path.join(config.SITE_DIR, "now.json"), "w") as f:
        json.dump(out, f)
    print(f"Now: {out['temp']}°F (feels {out['feels']}°F)")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:          # never break the site over this
        print("Current temperature skipped:", e)
