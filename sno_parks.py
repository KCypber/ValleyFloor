"""The next 5 days at each Sno-Park, from the National Weather Service forecast for that exact spot.

The weather service forecasts the whole country on a grid of squares about a mile and a half wide. Each Sno-Park
sits in its own square, near its own elevation, so this is a forecast for the park and not for town.
Positions: Washington State Parks where published, otherwise OpenStreetMap (the two agree)."""
from datetime import datetime, timedelta
from html import escape as esc

import config
from snow import TZ, _expand
from weather import NWS, _get

MM = 25.4
RAIN_MARGIN_FT = 300        # rain counts when the snow level is this far above the park


def _day(grid, periods, day, elev):
    hrs = lambda key, f, spread=False: {h: v for h, v in _expand((grid.get(key) or {}).get("values"), f, spread=spread).items() if h.date() == day}
    snow, wet = hrs("snowfallAmount", lambda v: v / MM, True), hrs("quantitativePrecipitation", lambda v: v / MM, True)
    level = hrs("snowLevel", lambda v: v * 3.281)
    mine = [p for p in periods if p["startTime"][:10] == day.isoformat()]
    main = next((p for p in mine if p["isDaytime"]), mine[0] if mine else None)
    if not main or not snow or not wet:
        return None
    return {"date": day.isoformat(), "high": main["temperature"] if main["isDaytime"] else None, "short": main.get("shortForecast") or "",
            "snow_in": round(sum(snow.values()), 1),
            "rain_in": round(sum(v for h, v in wet.items() if level.get(h) is not None and level[h] > elev + RAIN_MARGIN_FT), 2)}


def gather(today=None, days=5):
    """{park name: [one entry a day]}. A park that can't be read is left out."""
    today, out = today or datetime.now(TZ).date(), {}
    elevs = {p[0]: p[1] for p in config.SNO_PARKS}
    for name, (lat, lon) in config.SNO_PARK_SPOTS.items():
        try:
            point = _get(f"{NWS}/points/{lat},{lon}")["properties"]
            grid = _get(point["forecastGridData"])["properties"]
            periods = _get(point["forecast"])["properties"]["periods"]
            got = [d for d in (_day(grid, periods, today + timedelta(days=i), elevs[name]) for i in range(days)) if d]
            if len(got) == days:
                out[name] = got
        except Exception as e:
            print(f"Sno-Park forecast for {name} unavailable ({e}).")
    return out


CSS = """
.parks{grid-auto-flow:dense} button.park{font:inherit;color:inherit;text-align:left;border:0;cursor:pointer;width:100%;min-width:0;display:flex;flex-direction:column;align-items:stretch;justify-content:flex-start}
button.park em{display:block;font-style:normal;font-size:.8rem;font-weight:700;color:#1f6fa8;margin-top:5px} button.park em::after{content:" \\25BE"} button.park[aria-expanded="true"] em::after{content:" \\25B4"}
button.park[aria-expanded="true"]{box-shadow:0 0 0 2px #2e86c1}
.spx{grid-column:1/-1;background:#eef2f5;border-radius:12px;padding:10px} .spx[hidden]{display:none} .spx>b{display:block;margin-bottom:6px}
.spd{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:4px;text-align:center}
.spd div{border-radius:8px;padding:5px 1px;line-height:1.3} .spd small{display:block;font-size:.74rem;color:#5d6d7e} .spd i{display:block;font-style:normal;font-size:20px;line-height:1.25}
.spd b{display:block;font-size:.95rem} .spd .sn{background:#cfe4f5;color:#123c5c} .spd .sn small{color:#33566f} .spx p{font-size:.78rem;color:#5d6d7e;margin:8px 0 0;line-height:1.35}
html[data-theme="dark"] .spx{background:#223040} html[data-theme="dark"] .spd small,html[data-theme="dark"] .spx p{color:#9fb3c4} html[data-theme="dark"] button.park em{color:#7db8e0} html[data-theme="dark"] .spd .sn{background:#2d5675;color:#fff} html[data-theme="dark"] .spd .sn small{color:#d3e4f1}
@media (prefers-color-scheme:dark){html:not([data-theme="light"]) .spx{background:#223040} html:not([data-theme="light"]) .spd small,html:not([data-theme="light"]) .spx p{color:#9fb3c4} html:not([data-theme="light"]) button.park em{color:#7db8e0} html:not([data-theme="light"]) .spd .sn{background:#2d5675;color:#fff} html:not([data-theme="light"]) .spd .sn small{color:#d3e4f1}}
"""
# Tapping a Sno-Park opens its 5 days right under it and closes any other.
JS = """<script>(function(){var b=document.querySelectorAll("button.park");b.forEach(function(x){x.onclick=function(){var open=x.getAttribute("aria-expanded")==="true";
b.forEach(function(y){y.setAttribute("aria-expanded","false");document.getElementById(y.getAttribute("aria-controls")).hidden=true;});
if(!open){x.setAttribute("aria-expanded","true");var p=document.getElementById(x.getAttribute("aria-controls"));p.hidden=false;p.scrollIntoView({block:"nearest",behavior:"smooth"});}};});})();</script>"""


def _name(d, today):
    d = datetime.fromisoformat(d).date()
    return "Today" if d == today else f"{d:%a}"


def _rainy(d):
    """More rain than snow that day (10" of snow is about 1" of rain), so an inch of slush never reads as new snow."""
    return d["rain_in"] >= 0.1 and d["rain_in"] > d["snow_in"] / 10


def _cell(d, today, icon):
    rain = d["rain_in"] >= 0.1
    snow = 0 if _rainy(d) else d["snow_in"]
    if snow >= 0.5:
        pic, what = ("🌨️" if rain else "❄️"), f'{max(1, round(snow))}"'
    elif rain:
        pic, what = "🌧️", "Rain"
    else:
        pic, what = icon(d["short"].split(" then ")[0]), "–"
    hi = f'{d["high"]}°' if d["high"] is not None else "&nbsp;"
    return f'<div{" class=sn" if snow >= 0.5 else ""}><small>{_name(d["date"], today)}</small><i>{pic}</i><b>{what}</b><small>{hi}</small></div>'


def days(parks, name, n, icon, today):
    """The hidden 5-day panel for one Sno-Park, or "" so its box stays a plain box."""
    if not getattr(config, "SNO_PARK_DAYS", False) or name not in (parks or {}):
        return ""
    return (f'<div class="spx" id="spx{n}" hidden><b>{esc(name)} · next 5 days</b><div class="spd">'
            f'{"".join(_cell(d, today, icon) for d in parks[name])}</div><p>Inches are new snow, day and night. 🌨️ means rain mixes in. '
            f'National Weather Service forecast for this spot; amounts more than a couple of days out can change a lot.</p></div>')
