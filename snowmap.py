"""Snow on the ground at each Sno-Park, from NOAA's daily snow map (SNODAS) corrected with depths measured nearby.

The map gives a depth for every half mile or so, so it knows the west side of Mount Adams is wetter than the east. It still
runs high near town and low by the mountain stations. So: compare it with every spot where somebody or something measured
(town, the two mountain stations, and any depth reported at a Sno-Park), and correct each Sno-Park mostly by its
nearest measurements. Jan 1, 2027: this gave 22" at Snow King before using the 20" reported there; a straight line by elevation said 43"."""
import array
import gzip
import io
import tarfile
from datetime import date, timedelta
from math import cos, radians

import requests

import config

COLS, ROWS, WEST, NORTH = 6935, 3351, -124.7337, 52.8754      # the map's grid: 1/120 of a degree, depth in millimeters
REPORT_DAYS = 14             # how long a depth reported at a Sno-Park keeps correcting the map


def _map(day):
    r = requests.get(f"https://noaadata.apps.nsidc.org/NOAA/G02158/masked/{day:%Y}/{day:%m_%b}/SNODAS_{day:%Y%m%d}.tar",
                     headers={"User-Agent": config.USER_AGENT}, timeout=120)
    if r.status_code == 404:
        return None
    r.raise_for_status()
    t = tarfile.open(fileobj=io.BytesIO(r.content))
    a = array.array("h")
    a.frombytes(gzip.decompress(t.extractfile(next(n for n in t.getnames() if "1036" in n and n.endswith(".dat.gz"))).read()))
    a.byteswap()
    if len(a) != COLS * ROWS:
        raise ValueError("unexpected map size")
    return a


def _at(a, spot):
    v = a[int((NORTH - spot[0]) * 120) * COLS + int((spot[1] - WEST) * 120)]
    if v < 0:
        raise ValueError("off the map")
    return v / 25.4


def _miles(a, b):
    return ((69 * (a[0] - b[0])) ** 2 + (69.2 * cos(radians(a[0])) * (a[1] - b[1])) ** 2) ** .5


def correct(spots, said, anchors):
    """spots {name: (lat, lon)}, said {name: map inches}, anchors [((lat, lon), measured / map)] -> {name: inches}"""
    out = {}
    for name, here in spots.items():
        w = [(1 / max(_miles(here, at), .5) ** 2, ratio) for at, ratio in anchors]
        out[name] = round(said[name] * sum(a * b for a, b in w) / sum(a for a, _ in w))
    return out


def park_depths(town_depth, sites, today):
    """{Sno-Park: inches}. Raises if the map or the measurements can't support it; the caller falls back."""
    maps, newest = {}, None
    for back in range(3):
        d = today - timedelta(days=back)
        maps[d] = _map(d)
        if maps[d]:
            newest = d
            break
    if not newest:
        raise ValueError("no recent snow map")
    a, anchors = maps[newest], []

    def anchor(spot, measured, m=a):
        if measured is not None and _at(m, spot) >= 3:
            anchors.append((spot, min(max(measured / _at(m, spot), .2), 2)))
    anchor((config.LAT, config.LON), town_depth)
    for s in sites:
        if s.get("latlon"):
            anchor(s["latlon"], s.get("snow_depth_in"))
    if len(anchors) < 2:
        raise ValueError("too few measurements to check the map against")
    for name, (inches, day) in getattr(config, "SNO_PARK_REPORTS", {}).items():
        day = date.fromisoformat(day)
        if 0 <= (today - day).days <= REPORT_DAYS:
            try:
                m = maps.get(day) or _map(day)
                if m:
                    anchor(config.SNO_PARK_SPOTS[name], inches, m)
            except Exception as e:
                print(f"Couldn't use the depth reported at {name} ({e}).")
    said = {n: _at(a, s) for n, s in config.SNO_PARK_SPOTS.items()}
    out = correct(config.SNO_PARK_SPOTS, said, anchors)
    print(f"Sno-Park depths from NOAA's snow map of {newest}: map { {k: round(v) for k, v in said.items()} }, "
          f"corrections {[round(r, 2) for _, r in anchors]}, ours {out}")
    return out
