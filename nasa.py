"""Daily true-colour picture of Mount Adams from NASA satellites ("snow on the mountain
from space").

GOES (the live loop) sees the area every few minutes but only at about half a mile to a
mile per pixel. NASA's polar-orbiting satellites pass once or twice a day and see much
finer detail (MODIS: about 250 m, VIIRS: about 375 m), enough to see the snow line on
Adams on a clear day.

Pictures come from NASA GIBS (the service behind NASA Worldview): free, no key. Because the
area is given in latitude and longitude, Trout Lake and the summit are marked exactly.
Saves docs/space-snow.jpg and docs/space-snow.json (which day and satellite).
"""

import io
import json
import os
from datetime import date, timedelta

import requests
from PIL import Image, ImageDraw, ImageFont, ImageStat

import config

WMS = "https://gibs.earthdata.nasa.gov/wms/epsg4326/best/wms.cgi"
# Sharpest first; the next is tried when a picture is missing (gaps between passes).
LAYERS = [
    ("MODIS_Terra_CorrectedReflectance_TrueColor", "NASA Terra (MODIS)"),
    ("MODIS_Aqua_CorrectedReflectance_TrueColor", "NASA Aqua (MODIS)"),
    ("VIIRS_NOAA20_CorrectedReflectance_TrueColor", "NOAA-20 (VIIRS)"),
    ("VIIRS_SNPP_CorrectedReflectance_TrueColor", "Suomi NPP (VIIRS)"),
]
SUMMIT = (46.2025, -121.4909)
W = 900


def _box():
    s, w, n, e = config.SPACE_BOX          # south, west, north, east
    # keep the picture's shape true to the ground (a degree of longitude is shorter here)
    import math
    km_w = (e - w) * 111.0 * math.cos(math.radians((s + n) / 2))
    km_h = (n - s) * 111.0
    return s, w, n, e, round(W * km_h / km_w)


def _xy(lat, lon, s, w, n, e, h):
    return (lon - w) / (e - w) * W, (n - lat) / (n - s) * h


def fetch(day, layer, s, w, n, e, h):
    r = requests.get(WMS, params={
        "SERVICE": "WMS", "VERSION": "1.3.0", "REQUEST": "GetMap", "LAYERS": layer,
        "STYLES": "", "CRS": "EPSG:4326", "BBOX": f"{s},{w},{n},{e}",
        "WIDTH": W, "HEIGHT": h, "FORMAT": "image/jpeg", "TIME": day.isoformat()},
        headers={"User-Agent": config.USER_AGENT}, timeout=60)
    if r.status_code != 200 or not r.headers.get("content-type", "").startswith("image"):
        return None
    img = Image.open(io.BytesIO(r.content)).convert("RGB")
    # Missing swaths come back black; skip pictures that are mostly empty.
    dark = sum(1 for p in img.resize((60, 60)).getdata() if sum(p) < 30) / 3600
    return None if dark > 0.25 else img


def mark(img, s, w, n, e, h, caption):
    d = ImageDraw.Draw(img)
    try:
        font = ImageFont.load_default(size=22)
        small = ImageFont.load_default(size=17)
    except TypeError:                     # older Pillow
        font = small = ImageFont.load_default()
    tx, ty = _xy(config.LAT, config.LON, s, w, n, e, h)
    d.ellipse((tx - 9, ty - 9, tx + 9, ty + 9), outline="white", width=3)
    d.ellipse((tx - 4, ty - 4, tx + 4, ty + 4), fill="#f5b041")
    d.text((tx + 14, ty - 12), config.TOWN, font=font, fill="white",
           stroke_width=3, stroke_fill="black")
    sx, sy = _xy(*SUMMIT, s, w, n, e, h)
    d.polygon([(sx, sy - 10), (sx - 9, sy + 7), (sx + 9, sy + 7)], outline="white", width=3)
    d.text((sx + 14, sy - 12), "Mount Adams", font=font, fill="white",
           stroke_width=3, stroke_fill="black")
    d.text((10, h - 28), caption, font=small, fill="white", stroke_width=3, stroke_fill="black")
    return img


def main(today=None):
    today = today or date.today()
    s, w, n, e, h = _box()
    for back in range(0, 4):                       # newest picture in the last few days
        day = today - timedelta(days=back)
        for layer, name in LAYERS:
            try:
                img = fetch(day, layer, s, w, n, e, h)
            except Exception as ex:
                print(f"NASA {layer} {day}: {ex}")
                continue
            if img:
                caption = f"{name} · {day:%b %-d, %Y}"
                mark(img, s, w, n, e, h, caption).save(
                    os.path.join(config.SITE_DIR, "space-snow.jpg"), quality=88)
                json.dump({"date": day.isoformat(), "satellite": name},
                          open(os.path.join(config.SITE_DIR, "space-snow.json"), "w"))
                print(f"Saved NASA picture: {caption}.")
                return
    print("No NASA picture available in the last few days.")


if __name__ == "__main__":
    os.makedirs(config.SITE_DIR, exist_ok=True)
    main()
