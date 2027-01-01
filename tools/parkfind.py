"""Snow on the ground at each Sno-Park from NOAA's daily snow map (SNODAS, half-mile squares). Publishes nothing."""
import gzip, io, os, sys, tarfile, requests
import array
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from datetime import date, timedelta
P = {"Town": (45.9993, -121.5281), "Flattop": (46.0568, -121.6283), "Atkisson": (45.9604, -121.6156), "Pineside": (46.0486, -121.5010), "Snow King": (46.0541, -121.4720), "Smith Butte": (46.0789, -121.4540),
     "Surprise Lakes SNOTEL": (46.09497, -121.76345), "Potato Hill SNOTEL": (46.3497, -121.51415), "| Parkdale": (45.517, -121.596), "Little John": (45.3723, -121.5650), "Pocket Creek": (45.3290, -121.5868), "Cooper Spur": (45.4116, -121.6062), "Teacup": (45.3205, -121.6192), "HR Meadows": (45.3263, -121.6415), "Greenpoint SNOTEL": (45.62237, -121.70415), "Red Hill SNOTEL": (45.4643, -121.70428)}
def grab(d):
    u = f"https://noaadata.apps.nsidc.org/NOAA/G02158/masked/{d:%Y}/{d:%m_%b}/SNODAS_{d:%Y%m%d}.tar"
    r = requests.get(u, timeout=120); print("LOOK", r.status_code, len(r.content), u)
    if r.status_code != 200: return None
    t = tarfile.open(fileobj=io.BytesIO(r.content)); n = next(x for x in t.getnames() if "1036" in x and x.endswith(".dat.gz"))
    a = array.array("h"); a.frombytes(gzip.decompress(t.extractfile(n).read())); a.byteswap(); return a
# masked grid: 6935 x 3351, top left -124.7337, 52.8754, 1/120 degree, depth in mm
def at(a, la, lo): return a[int((52.8754 - la) * 120) * 6935 + int((lo + 124.7337) * 120)] / 25.4
for back in (0, 1, 4, 8):
    a = grab(date.today() - timedelta(days=back))
    if a: print("LOOK", date.today() - timedelta(days=back), len(a) == 6935 * 3351, {k: round(at(a, *v), 1) for k, v in P.items()})
import snow, config, json, weather
for s in snow.snotel(date.today()): print("LOOK snotel", s["name"], s["elevation_ft"], s["snow_depth_in"])
import neighbor; print("LOOK town", neighbor.depth_now(date.today()))
for w, i, t in snow.public_town_depths(): print("LOOK public", w, i, t)
for s in snow._get("data", stationTriplets="804:WA:SNTL,702:WA:SNTL,504:OR:SNTL,712:OR:SNTL", elements="SNWD", duration="DAILY", beginDate=(date.today() - timedelta(days=8)).isoformat(), endDate=date.today().isoformat()): print("LOOK snotel days", s["stationTriplet"], [(v["date"][5:10], v["value"]) for v in snow._series(s, "SNWD")])
m = requests.get("https://api.open-meteo.com/v1/forecast", params={"latitude": ",".join(str(v[0]) for v in P.values()), "longitude": ",".join(str(v[1]) for v in P.values()), "current": "snow_depth"}, timeout=60).json()
print("LOOK open-meteo", {k: round((x["current"]["snow_depth"] or 0) * 39.37) for k, x in zip(P, m)})
