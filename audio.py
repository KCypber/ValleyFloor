"""Audio-only Floorcast: reads the script aloud with Google Cloud Text-to-Speech.

Uses GOOGLE_WEATHER_API_KEY (the same Google Cloud project), so the Text-to-Speech API has to
be switched on in that project. The free tier covers a daily forecast many times over.
Writes docs/floorcast.mp3. Not stored in git: both deploy jobs carry it forward.
"""
import base64
import os

import requests

import config

URL = "https://texttospeech.googleapis.com/v1/text:synthesize"


def make_audio(script, out_path):
    key = os.environ.get("GOOGLE_TTS_API_KEY") or os.environ.get("GOOGLE_WEATHER_API_KEY")
    if not key:
        raise RuntimeError("no Google API key")
    r = requests.post(URL, params={"key": key}, timeout=90, json={
        "input": {"text": script},
        "voice": {"languageCode": "en-US", "name": config.TTS_VOICE},
        "audioConfig": {"audioEncoding": "MP3", "sampleRateHertz": 24000,
                        **({"speakingRate": config.TTS_RATE} if config.TTS_RATE != 1.0 else {})}})
    if r.status_code >= 400:
        raise RuntimeError(f"Text-to-Speech {r.status_code}: {" ".join(r.text.split())[:900]}")
    with open(out_path, "wb") as f:
        f.write(base64.b64decode(r.json()["audioContent"]))
    return out_path
