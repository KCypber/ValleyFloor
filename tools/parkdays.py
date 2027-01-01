"""Prints the National Weather Service forecast at each Sno-Park, day by day. Publishes nothing."""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from datetime import datetime, timedelta
import weather, config
from weather import _get, NWS
import snow
P = {"Flattop": (46.0568, -121.6283, 2600), "Atkisson": (45.9604, -121.6156, 2760), "Pineside": (46.0486, -121.5010, 2800), "Snow King": (46.0541, -121.4720, 3225), "Smith Butte": (46.0789, -121.4540, 3850),
     "TOWN": (config.LAT, config.LON, 1900), "Little John": (45.3723, -121.5650, 3300), "Pocket Creek": (45.3290, -121.5868, 3800), "Cooper Spur": (45.4116, -121.6062, 4000), "Teacup Lake": (45.3205, -121.6192, 4250), "HR Meadows": (45.3263, -121.6415, 4500)}
today = datetime.now(snow.TZ).date(); print("LOOK now", datetime.now(snow.TZ))
E = snow._expand
for n, (la, lo, el) in P.items():
    try:
        pt = _get(f"{NWS}/points/{la},{lo}")["properties"]; g = _get(pt["forecastGridData"])["properties"]
        per = _get(pt["forecast"])["properties"]["periods"]
        print("LOOK", n, el, "ft | cell", pt["gridId"], pt["gridX"], pt["gridY"], "cell ft", round(g["elevation"]["value"] * 3.281), "updated", g["updateTime"][:16])
        s = E(g["snowfallAmount"]["values"], lambda v: v / 25.4, spread=True); q = E(g["quantitativePrecipitation"]["values"], lambda v: v / 25.4, spread=True)
        t = E(g["temperature"]["values"], lambda v: v * 1.8 + 32); lv = E(g["snowLevel"]["values"], lambda v: v * 3.281); w = E(g["windGust"]["values"], lambda v: v / 1.609)
        print("LOOK   snow through", max(s), "| rain through", max(q), "| level through", max(lv))
        for d in range(7):
            D = today + timedelta(days=d); f = lambda x: [v for h, v in x.items() if h.date() == D]
            a = lambda x, fn: round(fn(f(x)), 2) if f(x) else None
            print("LOOK   ", f"{D:%a}", "snow", a(s, sum), "hrs", len(f(s)), "precip", a(q, sum), "hi", a(t, max), "lo", a(t, min), "level", a(lv, min), a(lv, max), "gust", a(w, max), "|", [(p["shortForecast"], p["temperature"], (p["probabilityOfPrecipitation"] or {}).get("value")) for p in per if p["startTime"][:10] == D.isoformat()])
    except Exception as x: print("LOOK fail", n, repr(x)[:200])
