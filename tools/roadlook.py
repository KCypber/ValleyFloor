"""Is a camera problem ours or WSDOT's? Checks the live page, the pictures, and WSDOT's own list. Publishes nothing."""
import base64, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import requests, roads
h = requests.get("https://troutlakeweather.com/", timeout=30, headers={"Cache-Control": "no-cache"}).text
print("LOOK card live:", "Highway 14 cameras" in h)
for n, _, u in roads.CAMERAS + [("compare: another WSDOT camera", "", "https://images.wsdot.wa.gov/nw/005vc16557.jpg")]:
    for ref in ({}, {"Referer": "https://troutlakeweather.com/"}):
        try:
            r = requests.get(u + "?t=2", timeout=30, headers=ref)
            print("LOOK", n, "from our page" if ref else "direct", "in page:", u in h, r.status_code, r.headers.get("Content-Type"), len(r.content), "picture from", r.headers.get("Last-Modified"), "now", r.headers.get("Date"))
        except Exception as e: print("LOOK", n, type(e).__name__, str(e)[:150])
    if r.ok and "compare" not in n:
        z = base64.b64encode(r.content).decode(); k = u[-14:-4]
        for i in range(0, len(z), 3000): print("PK", k, z[i:i+3000])
B = "https://data.wsdot.wa.gov/arcgis/rest/services/TravelInformation/TravelInfoCamerasWeather/FeatureServer/0/query"
try:
    f = requests.get(B, timeout=40, params={"f": "json", "where": "1=1", "outFields": "*", "returnGeometry": "false", "outSR": 4326, "inSR": 4326, "geometryType": "esriGeometryEnvelope", "geometry": "-121.56,45.68,-121.42,45.75"}).json().get("features", [])
    for x in f: print("LOOK list", {k: v for k, v in x["attributes"].items() if v not in (None, "")})
except Exception as e: print("LOOK list", type(e).__name__)
