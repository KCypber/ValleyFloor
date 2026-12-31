"""Checks that the live page has the camera card and both pictures are current. Publishes nothing."""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import requests, roads
h = requests.get("https://troutlakeweather.com/", timeout=30, headers={"Cache-Control": "no-cache"}).text
print("LOOK card live:", "Highway 14 cameras" in h, "| best time:", re.sub(r"<[^>]+>", " ", (re.search(r'class="bw">(.*?)</p>', h) or ["", ""])[1]))
for n, _, u in roads.CAMERAS:
    r = requests.get(u + "?t=1", timeout=30, headers={"Referer": "https://troutlakeweather.com/"}); print("LOOK", n, u in h, r.status_code, r.headers.get("Content-Type"), len(r.content), r.headers.get("Last-Modified"), "now", r.headers.get("Date"))
print("LOOK map link", requests.get(roads.TRAVEL_URL, timeout=30).status_code)
