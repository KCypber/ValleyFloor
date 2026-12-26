"""Prints the active alerts and the snow forecast for town. Publishes nothing."""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import requests, config
H = {"User-Agent": config.USER_AGENT}
g = lambda u, **p: requests.get(u, params=p, headers=H, timeout=45).json()
for a in g("https://api.weather.gov/alerts/active", point=f"{config.LAT},{config.LON}")["features"]:
    p = a["properties"]; print("LOOK alert", json.dumps({k: p[k] for k in ("event", "headline", "sent", "onset", "ends", "areaDesc", "description", "instruction")}))
pt = g(f"https://api.weather.gov/points/{config.LAT},{config.LON}")["properties"]
for z in {pt["forecastZone"], pt["county"], pt["fireWeatherZone"]}: print("LOOK zone", z)
for p in g(pt["forecast"])["properties"]["periods"][:8]: print("LOOK", p["name"], "|", p["detailedForecast"])
import neighbor
l = neighbor.snow_log(); print("LOOK snow log", l["updated"], l["depth_in"], {str(k): v for k, v in l["new"].items()})
