"""Every weather alert in force for both towns and the Sno-Parks, and what each live page shows. Publishes nothing."""
import requests, re
H = {"User-Agent": "troutlakeweather.com hello@troutlakeweather.com"}
for n, p in {"Trout Lake": "45.9993,-121.5281", "Parkdale": "45.517,-121.596", "Smith Butte": "46.0789,-121.4540", "Mount Hood Meadows": "45.3263,-121.6415", "Flattop": "46.0568,-121.6283", "Atkisson": "45.9604,-121.6156", "Pineside": "46.0486,-121.5010", "Snow King": "46.0541,-121.4720", "Cooper Spur": "45.4116,-121.6062", "Little John": "45.3723,-121.5650", "Pocket Creek": "45.3290,-121.5868", "Teacup": "45.3205,-121.6192", "Surprise Lakes": "46.095,-121.763"}.items():
    r = requests.get("https://api.weather.gov/alerts/active", params={"point": p}, headers=H, timeout=40); fs = r.json().get("features", [])
    print("LOOK", n, r.status_code, len(fs), "alerts")
    for f in fs:
        a = f["properties"]; print("LOOK   ", a["event"], "| sent", a["sent"], "| onset", a["onset"], "| ends", a["ends"] or a["expires"], "|", a["areaDesc"][:160]); print("LOOK     ", " ".join((a["description"] or "").split())[:1100])
    z = requests.get("https://api.weather.gov/points/" + p, headers=H, timeout=40).json()["properties"]["forecastZone"]; print("LOOK   zone", z[-6:], requests.get(z, headers=H, timeout=40).json()["properties"]["name"])
