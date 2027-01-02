"""Every weather alert in force for both towns and the Sno-Parks, and what each live page shows. Publishes nothing."""
import requests, re
H = {"User-Agent": "troutlakeweather.com hello@troutlakeweather.com"}
for n, p in {"Trout Lake": "45.9993,-121.5281", "Parkdale": "45.517,-121.596", "Smith Butte": "46.0789,-121.4540", "Mount Hood Meadows": "45.3263,-121.6415"}.items():
    r = requests.get("https://api.weather.gov/alerts/active", params={"point": p}, headers=H, timeout=40); fs = r.json().get("features", [])
    print("LOOK", n, r.status_code, len(fs), "alerts")
    for f in fs:
        a = f["properties"]; print("LOOK   ", a["event"], "| sent", a["sent"], "| onset", a["onset"], "| ends", a["ends"] or a["expires"], "|", a["areaDesc"][:160]); print("LOOK     ", " ".join((a["description"] or "").split())[:1100])
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.webkit.launch()
    for u in ("https://troutlakeweather.com/", "https://parkdaleweather.com/"):
        g = b.new_page(viewport={"width": 390, "height": 800}); g.goto(u, wait_until="load"); g.wait_for_timeout(6000); t = g.inner_text("body")
        print("LOOK page", u, "|", " ".join(t.split())[:500]); print("LOOK   mentions", [t[max(0, m.start() - 60):m.end() + 90].replace("\n", " ") for m in re.finditer(r"Advisory|Warning|Watch\b", t)][:6])
