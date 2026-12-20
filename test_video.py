"""One-off: find the presenter's look ID, then make a ~15-second test clip on each engine
to compare look and cost. Saves test-videos/<engine>.mp4."""

import json
import os
import sys

import requests

import config
from video import API, _headers, make_video

SCRIPT = ("Good afternoon, Trout Lake. This is a quick test of your Floorcast. "
          "Snow's easing this evening, with another inch or two possible on the valley floor "
          "tonight. That's the weather from the valley floor. Have a good one, neighbours.")


def find_looks(needle_id, name="chester"):
    """Search the avatar looks for ones belonging to the given avatar ID or name."""
    # Quick tries: filter by group, or fetch the avatar group directly.
    for url, params in ((f"{API}/v3/avatars/looks", {"group_id": needle_id, "limit": 50}),
                        (f"{API}/v3/avatars/{needle_id}/looks", {"limit": 50}),
                        (f"{API}/v3/avatars/{needle_id}", {})):
        r = requests.get(url, headers=_headers(), params=params, timeout=30)
        print("try", url.replace(API, ""), params, r.status_code, r.text[:300])
        if r.status_code == 200:
            d = r.json().get("data", r.json())
            items = d if isinstance(d, list) else (d.get("looks") or [])
            found = [i for i in items if needle_id in json.dumps(i).lower()]
            if found:
                return found
    hits, token = [], None
    for _ in range(400):
        params = {"limit": 50}
        if token:
            params["token"] = token
        r = requests.get(f"{API}/v3/avatars/looks", headers=_headers(), params=params, timeout=30)
        if r.status_code != 200:
            print("looks:", r.status_code, r.text[:300])
            break
        j = r.json()
        d = j.get("data", j)
        items = d if isinstance(d, list) else (d.get("looks") or d.get("items") or d.get("data") or [])
        if items and not hits and _ == 0:
            print("sample look:", json.dumps(items[0])[:400])
        print(f"page {_}: {len(items)} looks, keys {list(j.keys())}")
        for it in items:
            blob = json.dumps(it).lower()
            if needle_id in blob or name in blob:
                hits.append(it)
        token = (j.get("next_token") or j.get("next_cursor") or
                 (d.get("next_token") if isinstance(d, dict) else None) or
                 (d.get("next_cursor") if isinstance(d, dict) else None))
        if not token or not items:
            break
    return hits


looks = find_looks(config.HEYGEN_AVATAR_ID)
print(f"Found {len(looks)} matching looks:")
for lk in looks[:12]:
    print("  ", json.dumps({k: lk.get(k) for k in ("id", "name", "avatar_type", "group_id",
                                                   "avatar_id", "supported_api_engines")}))
if not looks:
    sys.exit("No look found for the presenter.")

look_id = looks[0]["id"]
config.HEYGEN_AVATAR_ID = look_id
print("Using look", look_id)
os.makedirs("test-videos", exist_ok=True)
for engine in sys.argv[1:] or ["avatar_iv", "avatar_iii"]:
    try:
        path, _ = make_video(SCRIPT, f"test-videos/{engine}.mp4", engine=engine)
        print(f"{engine}: saved {path} ({os.path.getsize(path) // 1024} KB)")
    except Exception as e:
        print(f"{engine}: failed ({e})")
