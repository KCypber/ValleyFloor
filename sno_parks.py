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
.sp{display:grid;grid-template-columns:minmax(0,1fr);gap:10px} .spk{background:#eef2f5;border-radius:12px;padding:10px}
.spk>b{display:block;line-height:1.3} .spk>small{display:block;color:#5d6d7e;margin:1px 0 8px}
.spd{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:4px;text-align:center}
.spd div{border-radius:8px;padding:5px 1px;line-height:1.3} .spd small{display:block;font-size:.74rem;color:#5d6d7e} .spd i{display:block;font-style:normal;font-size:20px;line-height:1.25}
.spd b{display:block;font-size:.95rem} .spd .sn{background:#cfe4f5;color:#123c5c} .spd .sn small{color:#33566f}
@media (min-width:900px){.sp{grid-template-columns:repeat(2,minmax(0,1fr))}}
html[data-theme="dark"] .spk{background:#223040} html[data-theme="dark"] .spk>small,html[data-theme="dark"] .spd small{color:#9fb3c4} html[data-theme="dark"] .spd .sn{background:#2d5675;color:#fff} html[data-theme="dark"] .spd .sn small{color:#d3e4f1}
@media (prefers-color-scheme:dark){html:not([data-theme="light"]) .spk{background:#223040} html:not([data-theme="light"]) .spk>small,html:not([data-theme="light"]) .spd small{color:#9fb3c4} html:not([data-theme="light"]) .spd .sn{background:#2d5675;color:#fff} html:not([data-theme="light"]) .spd .sn small{color:#d3e4f1}}
"""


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


def headline(parks, today):
    """One plain line: the biggest day of new snow, then the first day rain reaches every park."""
    best = max(((d["snow_in"], n, d["date"]) for n, ds in parks.items() for d in ds if not _rainy(d)), default=(0, "", ""))
    days = [d["date"] for d in next(iter(parks.values()))]
    rain = next((day for i, day in enumerate(days) if all(_rainy(ds[i]) for ds in parks.values())), None)
    full = lambda s: "today" if datetime.fromisoformat(s).date() == today else f"{datetime.fromisoformat(s):%A}"
    out = f'Most new snow: {full(best[2])}, about {round(best[0])}" at {esc(best[1])}.' if best[0] >= 1 else "Little or no new snow in the next 5 days."
    return out + (f" Rain reaches every Sno-Park {full(rain)}." if rain else "")


def card(parks, depths, icon, today):
    """The section under the mountain picture, or "" so the old "if it's falling today" tiles stay."""
    if not getattr(config, "SNO_PARK_DAYS", False) or not parks:
        return ""
    cells = ""
    for n, (name, elev, _) in enumerate(config.SNO_PARKS, 1):
        if name not in parks:
            continue
        col = config.PARK_COLORS[(n - 1) % len(config.PARK_COLORS)]
        deep = f' · ~{depths[name]}" on the ground' if (depths or {}).get(name) is not None else ""
        cells += (f'<div class="spk" style="border-left:6px solid {col}"><b><span class="pbadge" style="background:{col}">{n}</span>{esc(name)}</b>'
                  f'<small>{elev:,} ft{deep}</small><div class="spd">{"".join(_cell(d, today, icon) for d in parks[name])}</div></div>')
    return (f'<h2 style="margin-top:14px">Sno-Parks · next 5 days</h2><p style="margin:0 0 10px"><b>{headline(parks, today)}</b></p>'
            f'<div class="sp">{cells}</div><p class="note">Inches are new snow that day; 🌨️ means rain mixes in. National Weather Service forecast '
            f'for each spot. Amounts more than a couple of days out can change a lot. Snow on the ground is our estimate from the depth in town '
            f'and the mountain snow sites, so treat it as a rough guide.')
