"""How high the hills stand in every direction from town, from public elevation tiles. Prints the angles; publishes nothing."""
import io, math, os, sys, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from concurrent.futures import ThreadPoolExecutor
import requests
from PIL import Image
import config
Z, R = 12, 6371000.0
def xy(la, lo):
    n = 2 ** Z * 256; s = math.sin(math.radians(la)); return (lo + 180) / 360 * n, (0.5 - math.log((1 + s) / (1 - s)) / (4 * math.pi)) * n
tiles = {}
def load(t):
    r = requests.get(f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{Z}/{t[0]}/{t[1]}.png", timeout=60); r.raise_for_status()
    tiles[t] = Image.open(io.BytesIO(r.content)).convert("RGB").load()
def dest(la, lo, az, d):
    a, b, q, e = math.radians(la), math.radians(lo), math.radians(az), d / R
    p = math.asin(math.sin(a) * math.cos(e) + math.cos(a) * math.sin(e) * math.cos(q))
    return math.degrees(p), math.degrees(b + math.atan2(math.sin(q) * math.sin(e) * math.cos(a), math.cos(e) - math.sin(a) * math.sin(p)))
def elev(la, lo):
    x, y = xy(la, lo); r, g, b = tiles[int(x // 256), int(y // 256)][int(x) % 256, int(y) % 256]; return r * 256 + g + b / 256 - 32768
D = []; d = 250.0
while d < 32000: D.append(d); d += max(35, d * 0.012)
LA, LO = config.LAT, config.LON
pts = {az: [dest(LA, LO, az, d) for d in D] for az in range(0, 360)}
need = {(int(x // 256), int(y // 256)) for v in pts.values() for p in v for x, y in [xy(*p)]} | {tuple(int(c // 256) for c in xy(LA, LO))}
with ThreadPoolExecutor(8) as ex: list(ex.map(load, need))
h0 = elev(LA, LO) + 1.7
out, far = [], []
for az in range(360):
    best = max((math.degrees(math.atan2(elev(*p) - h0 - d * d * (1 - 0.13) / (2 * R), d)), d) for p, d in zip(pts[az], D))
    out.append(round(best[0], 2)); far.append(round(best[1] / 1000, 1))
print("LOOK town elevation ft", round((h0 - 1.7) * 3.28084), "tiles", len(tiles))
print("LOOK angles", json.dumps(out, separators=(",", ":"))); print("LOOK km", [(a, far[a]) for a in range(0, 360, 20)])
