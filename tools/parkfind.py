"""Finds map positions for the Sno-Parks. Publishes nothing."""
import requests, json
H = {"User-Agent": "troutlakeweather.com hello@troutlakeweather.com"}
q = '''[out:json][timeout:60];(nwr["name"~"sno.?park|snowpark|flattop|flat top|atkisson|pineside|pine side|snow king|smith butte|little john|pocket creek|cooper spur|teacup|hood river meadows|bennett pass|white river",i](45.25,-121.80,46.15,-121.30););out center tags;'''
for u in ("https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter"):
    try:
        r = requests.post(u, data={"data": q}, headers=H, timeout=90); print("LOOK", u, r.status_code)
        for e in r.json()["elements"]:
            t = e["tags"]; c = e.get("center", e); print("LOOK", t.get("name"), "|", {k: v for k, v in t.items() if k in ("amenity", "tourism", "highway", "natural", "leisure", "ele", "waterway", "parking")}, c["lat"], c["lon"])
        break
    except Exception as x: print("LOOK fail", u, x)
# official layers, if they answer
for name in ("Flattop", "Atkisson", "Pineside", "Snow King", "Smith Butte", "Little John", "Pocket Creek", "Cooper Spur", "Teacup Lake"):
    try:
        r = requests.get("https://nominatim.openstreetmap.org/search", params={"q": name + " Sno-Park", "format": "json", "viewbox": "-121.9,46.2,-121.2,45.2", "bounded": 1}, headers=H, timeout=30)
        print("LOOK nom", name, [(x["display_name"][:60], x["lat"], x["lon"]) for x in r.json()[:3]])
    except Exception as x: print("LOOK nom fail", name, x)
