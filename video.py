"""HeyGen reads the script on camera and hands back an MP4."""

import os
import time

import requests

import config

API = "https://api.heygen.com"


def _headers():
    return {"X-Api-Key": os.environ["HEYGEN_API_KEY"],
            "Content-Type": "application/json"}


def make_video(script, out_path, timeout_min=30):
    body = {
        "video_inputs": [{
            "character": {"type": "avatar",
                          "avatar_id": config.HEYGEN_AVATAR_ID,
                          "avatar_style": "normal"},
            "voice": {"type": "text",
                      "voice_id": config.HEYGEN_VOICE_ID,
                      "input_text": script},
        }],
        "dimension": {"width": 1280, "height": 720},
    }
    if config.HEYGEN_BACKGROUND:
        body["video_inputs"][0]["background"] = {"type": "color", "value": config.HEYGEN_BACKGROUND}
    r = requests.post(f"{API}/v2/video/generate", json=body,
                      headers=_headers(), timeout=60)
    r.raise_for_status()
    video_id = r.json()["data"]["video_id"]
    print(f"HeyGen video started: {video_id}")

    deadline = time.time() + timeout_min * 60
    while time.time() < deadline:
        time.sleep(20)
        s = requests.get(f"{API}/v1/video_status.get",
                         params={"video_id": video_id},
                         headers=_headers(), timeout=30).json()["data"]
        if s["status"] == "completed":
            with requests.get(s["video_url"], stream=True, timeout=120) as v:
                v.raise_for_status()
                with open(out_path, "wb") as f:
                    for chunk in v.iter_content(1 << 20):
                        f.write(chunk)
            return out_path, s["video_url"]
        if s["status"] == "failed":
            raise RuntimeError(f"HeyGen failed: {s.get('error')}")
        print(f"  ...{s['status']}")
    raise TimeoutError("HeyGen took too long")
