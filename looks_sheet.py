"""One-off: make a contact sheet of the presenter's looks (numbered, with IDs) so the
good backgrounds can be picked. Saves test-videos/looks.jpg and looks.json."""

import io
import json
import os

import requests
from PIL import Image, ImageDraw, ImageFont

from video import API, _headers

GROUP = "ff954e3f752640d9b1ef8fe81e60c458"   # Chester

r = requests.get(f"{API}/v3/avatars/looks", headers=_headers(),
                 params={"group_id": GROUP, "limit": 50}, timeout=30)
r.raise_for_status()
looks = r.json()["data"]
os.makedirs("test-videos", exist_ok=True)
thumbs = []
for n, lk in enumerate(looks, 1):
    try:
        img = Image.open(io.BytesIO(requests.get(lk["preview_image_url"], timeout=30).content))
        img = img.convert("RGB")
        img.thumbnail((480, 270))
    except Exception as e:
        print(n, lk["id"], "no preview", e)
        img = Image.new("RGB", (480, 270), "grey")
    d = ImageDraw.Draw(img)
    try:
        font = ImageFont.load_default(size=40)
    except TypeError:
        font = ImageFont.load_default()
    d.text((12, 8), str(n), font=font, fill="yellow", stroke_width=4, stroke_fill="black")
    thumbs.append(img)
    print(n, lk["id"], lk.get("name"))
cols = 3
rows = (len(thumbs) + cols - 1) // cols
sheet = Image.new("RGB", (cols * 490, rows * 280), "white")
for i, t in enumerate(thumbs):
    sheet.paste(t, ((i % cols) * 490, (i // cols) * 280))
sheet.save("test-videos/looks.jpg", quality=85)
json.dump([{"n": n, "id": lk["id"]} for n, lk in enumerate(looks, 1)],
          open("test-videos/looks.json", "w"), indent=1)
