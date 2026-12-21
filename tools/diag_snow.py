"""One-off check: recent snow readings from SNOTEL, NOAA (town) and Open-Meteo."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from datetime import date, timedelta
import requests, config, snow

today = date.today()
for t in config.SNOTEL_STATIONS:
    d = snow._get("data", stationTriplets=t, elements="SNWD,WTEQ,PREC", duration="DAILY",
                  beginDate=(today - timedelta(days=10)).isoformat(), endDate=today.isoformat())
    for st in d:
        for blk in st["data"]:
            vals = [(v["date"], v.get("value")) for v in blk["values"]]
            print(t, blk["stationElement"]["elementCode"], vals)
    h = snow._get("data", stationTriplets=t, elements="SNWD", duration="HOURLY",
                  beginDate=(today - timedelta(days=2)).isoformat(), endDate=today.isoformat())
    for st in h:
        for blk in st["data"]:
            print(t, "hourly SNWD last 12:", [(v["date"][5:], v.get("value")) for v in blk["values"]][-12:])
print("NOAA town:", snow.town_snow_depth(today))
r = requests.get("https://api.open-meteo.com/v1/forecast", params={
    "latitude": config.LAT, "longitude": config.LON, "hourly": "snow_depth", "past_days": 2,
    "forecast_days": 1, "timezone": "America/Los_Angeles"}, timeout=60).json()
print("Open-Meteo town snow_depth (m):", list(zip(r["hourly"]["time"], r["hourly"]["snow_depth"]))[::6])
