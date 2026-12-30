"""What does the state's road data have near Trout Lake? Publishes nothing."""
import sys, os, json, math
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
import requests, config
P = lambda *a: print("LOOK", *a, flush=True)
B = "https://data.wsdot.wa.gov/arcgis/rest/services/TravelInformation/TravelInfoCamerasWeather/FeatureServer"
H = {"User-Agent": config.USER_AGENT}
def km(a, b, c, d): return 111 * math.hypot(a - c, (b - d) * math.cos(math.radians(a)))
try:
    m = requests.get(B, params={"f": "json"}, headers=H, timeout=40).json(); P("layers", [(l["id"], l["name"]) for l in m["layers"]], (m.get("copyrightText") or "")[:200])
    for l in m["layers"]:
        r = requests.get(f"{B}/{l['id']}/query", headers=H, timeout=60, params={"f": "json", "where": "1=1", "outFields": "*", "outSR": 4326, "inSR": 4326, "geometryType": "esriGeometryEnvelope",
            "spatialRel": "esriSpatialRelIntersects", "geometry": f"{config.LON-.6},{config.LAT-.36},{config.LON+.5},{config.LAT+.3}"}).json()
        fs = r.get("features", []); P("layer", l["name"], len(fs), str(r.get("error"))[:200])
        for f in sorted(fs, key=lambda f: km(config.LAT, config.LON, f["geometry"]["y"], f["geometry"]["x"])):
            P(round(km(config.LAT, config.LON, f["geometry"]["y"], f["geometry"]["x"]), 1), "km", json.dumps({k: v for k, v in f["attributes"].items() if v not in (None, "", " ")})[:900])
except Exception as e: P("arcgis", repr(e)[:300])
for u in ("https://images.wsdot.wa.gov/sw/014vc06500.jpg", "https://images.wsdot.wa.gov/SW/014vc06500.jpg", "https://images.wsdot.wa.gov/sc/014vc06500.jpg"):
    try:
        r = requests.get(u, headers=H, timeout=20); P(u, r.status_code, r.headers.get("Content-Type"), len(r.content), r.headers.get("Last-Modified"))
    except Exception as e: P(u, type(e).__name__)
try:
    s = requests.get("https://api.weather.gov/points/%s,%s/stations" % (config.LAT, config.LON), headers=H, timeout=40).json()["features"]
    for f in s[:14]:
        g = f["geometry"]["coordinates"]; i = f["properties"]["stationIdentifier"]
        o = requests.get(f"https://api.weather.gov/stations/{i}/observations?limit=1", headers=H, timeout=30).json().get("features", [])
        q = o[0]["properties"] if o else {}
        P("nws", i, f["properties"]["name"], round(km(config.LAT, config.LON, g[1], g[0]), 1), "km", f["properties"]["elevation"]["value"], q.get("timestamp"), {k: (q.get(k) or {}).get("value") for k in ("temperature", "windSpeed", "relativeHumidity")})
except Exception as e: P("nws", repr(e)[:200])
