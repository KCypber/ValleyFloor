"""Air Quality Index (US AQI) for Trout Lake: right now, and the worst hour of each of the next three days.

Source: Open-Meteo's free air quality service (no key needed for non-commercial use),
which serves the European CAMS air quality model. It's a model estimate for the area,
not a monitor in town, so the page says so and links to AirNow for measured readings.
Open-Meteo asks that CAMS and Open-Meteo be credited, which the page does.
"""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import requests

import config

URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
TZ = ZoneInfo("America/Los_Angeles")

# EPA categories: (top of range, name, colour, text colour, advice)
CATEGORIES = [
    (50, "Good", "#00b050", "#fff", "Air is clean. Enjoy being outside."),
    (100, "Moderate", "#f4d03f", "#1c2833",
     "Fine for most. Unusually sensitive people may want to take it easier outdoors."),
    (150, "Unhealthy for sensitive groups", "#ff7e00", "#fff",
     "People with heart or lung conditions, older adults and kids should limit long or hard outdoor activity."),
    (200, "Unhealthy", "#e74c3c", "#fff",
     "Everyone should cut back on long or hard outdoor activity. Sensitive groups should avoid it."),
    (300, "Very unhealthy", "#8f3f97", "#fff",
     "Everyone should avoid long or hard outdoor activity. Keep windows closed if you can."),
    (10_000, "Hazardous", "#7e0023", "#fff",
     "Health alert. Everyone should stay indoors and keep activity low."),
]


def category(aqi):
    for top, name, colour, text, advice in CATEGORIES:
        if aqi <= top:
            return {"name": name, "colour": colour, "text": text, "advice": advice}
    return None


def fetch(today):
    r = requests.get(URL, params={
        "latitude": config.LAT, "longitude": config.LON,
        "hourly": "us_aqi,pm2_5", "timezone": "America/Los_Angeles", "forecast_days": 3,
    }, headers={"User-Agent": config.USER_AGENT}, timeout=30)
    r.raise_for_status()
    return summarise(r.json()["hourly"], today, datetime.now(TZ))


def summarise(hourly, today, now):
    rows = [(datetime.fromisoformat(t), a, p) for t, a, p in
            zip(hourly["time"], hourly["us_aqi"], hourly.get("pm2_5", [None] * len(hourly["time"])))
            if a is not None]
    if not rows:
        return None
    hour = now.replace(minute=0, second=0, microsecond=0, tzinfo=None)
    current = min(rows, key=lambda r: abs((r[0] - hour).total_seconds()))
    out = {"now": {"aqi": round(current[1]), "pm2_5": current[2], **category(current[1])},
           "days": [],
           "source": "CAMS air quality model via Open-Meteo (an estimate, not a local monitor)"}
    for offset, label in enumerate(["Today", "Tomorrow", f"{today + timedelta(days=2):%A}"]):
        day = today + timedelta(days=offset)
        vals = [a for t, a, _ in rows if t.date() == day]
        if vals:
            worst = round(max(vals))
            out["days"].append({"day": label, "worst_aqi": worst, **category(worst)})
    return out
