"""Chance of rain or snow in town for four parts of the day: morning, afternoon, evening, overnight.

The chance is the highest hourly chance in the block from the National Blend of Models, the same
number that was tested on Nov-Dec 2026 mornings: wet or dry was called right in 86% of blocks, and
the percentages were honest (50-70% came true 11 times in 16, over 90% 21 in 22). Start times were
off by 2 hours or more half the time, so the page never gives an exact hour. Rain or snow comes
from the weather service's own hour-by-hour types and hasn't been tested, so it's worded as likely, not certain.

The morning's first numbers are kept in "blocks_first" and graded in docs/blocks.csv. Later
refreshes only change the blocks still ahead.
"""
import csv
import html
import os
from datetime import date, datetime, timedelta, timezone

import requests

import air
import config

TZ = air.TZ
PARTS = [("Morning", "6 AM–noon", 6), ("Afternoon", "noon–6 PM", 12),
         ("Evening", "6 PM–mid.", 18), ("Overnight", "mid.–6 AM", 24)]
LIVE = "https://api.open-meteo.com/v1/forecast"
PAST = "https://historical-forecast-api.open-meteo.com/v1/forecast"
SCORES = os.path.join(config.SITE_DIR, "blocks.csv")
GAUGE = os.path.join("data", "gauge.csv")
ODDS = {"isolated": .15, "slight_chance": .15, "patchy": .3, "scattered": .4, "chance": .4, "areas": .5,
        "occasional": .6, "numerous": .7, "likely": .7, "widespread": 1, "definite": 1}
WET = 0.02                       # inches in a block that count as wet, as in the test
COLS = ["date", "block", "said_chance", "said_kind", "said_from", "gauge_in", "coldest_f", "radar_model_in", "wet"]


def _start(day, hour):
    return datetime(day.year, day.month, day.day, tzinfo=TZ) + timedelta(hours=hour)


def _hours(url, what, **params):
    r = requests.get(url, timeout=45, params={"latitude": config.LAT, "longitude": config.LON,
                                              "hourly": what, "timezone": "UTC", **params})
    r.raise_for_status()
    h = r.json()["hourly"]
    return {datetime.fromisoformat(t).replace(tzinfo=timezone.utc): v
            for t, v in zip(h["time"], h[what]) if v is not None}


def _kind(types, snow_in, liquid_in, temp):
    """rain, snow, either or icy. "types" is the weather service's own list for each hour, the same one
    behind its wording; the amounts (about 10 inches of snow per inch of water) are only a fallback."""
    odds = lambda t, *w: max([o for k, o in t if any(x in k for x in w)], default=0)
    add = lambda *w: sum(odds(t, *w) for t in types)
    ice, snow, rain = add("freezing_rain", "freezing_drizzle", "sleet", "ice_pellets"), add("snow"), add("rain", "drizzle")
    if ice >= 0.8:
        return "icy mix"
    if snow or rain:
        return "rain or snow" if min(snow, rain) * 3 >= max(snow, rain) else "snow" if snow > rain else "rain"
    if liquid_in and liquid_in >= 0.01:
        share = snow_in / (liquid_in * 10)
        return "snow" if share >= 0.7 else "rain" if share <= 0.15 else "rain or snow"
    if temp is None:
        return "rain or snow"
    return "snow" if temp <= 31 else "rain" if temp >= 39 else "rain or snow"


_cache = {}


def hourly(grid):
    """Every hour's chance, type, temperature, sky and wind for the next few days (UTC keys)."""
    if id(grid) in _cache:
        return _cache[id(grid)]
    g = lambda k, f=lambda v: v, spread=False: {
        t.astimezone(timezone.utc): v for t, v in
        air._expand((grid.get(k) or {}).get("values"), f, spread).items()}
    source = "blend"
    try:
        # past_days: after 4pm here it is already tomorrow in UTC
        pop = _hours(LIVE, "precipitation_probability", models="ncep_nbm_conus", past_days=1, forecast_days=4)
    except Exception as e:                 # their server is down: the weather service's own chances
        print(f"Time blocks: using the weather service's chances ({type(e).__name__}).")
        source = "nws"
        pop = {t + timedelta(hours=1): v for t, v in g("probabilityOfPrecipitation").items()}
    # _expand does arithmetic on values, so hand it row numbers and look the words up afterwards.
    rows = [v for v in (grid.get("weather") or {}).get("values") or [] if v.get("value")]
    types = {t.astimezone(timezone.utc): [(x["weather"], ODDS.get(x.get("coverage"), 0.4))
                                          for x in rows[int(i)]["value"] if x.get("weather")] for t, i in
             air._expand([{"validTime": v["validTime"], "value": i} for i, v in enumerate(rows)]).items()}
    mph = lambda v: v * 0.621371
    _cache[id(grid)] = {
        "pop": pop, "source": source, "types": types,
        "snow": g("snowfallAmount", lambda v: v / 25.4, True), "wet": g("quantitativePrecipitation", lambda v: v / 25.4, True),
        "temp": g("temperature", lambda v: v * 9 / 5 + 32), "sky": g("skyCover"),
        "wind": g("windSpeed", mph), "gust": g("windGust", mph)}
    return _cache[id(grid)]


def forecast(grid, day, now=None):
    now = now or datetime.now(TZ)
    h_ = hourly(grid)
    pop, source, types, snow, wet, temp, sky = (h_[k] for k in ("pop", "source", "types", "snow", "wet", "temp", "sky"))
    out = []
    for name, when, h in PARTS:
        a = _start(day, h)
        hrs = [(a + timedelta(hours=i)).astimezone(timezone.utc) for i in range(6)]
        chance = [pop.get(t + timedelta(hours=1)) for t in hrs]       # an hour's chance is stamped at its end
        chance = [c for c in chance if c is not None]
        if len(chance) < 3 and a + timedelta(hours=6) > now + timedelta(hours=2):
            raise ValueError(f"no chance for {name}")       # a block that's over may have gaps; one ahead may not
        mean = lambda s: (lambda v: sum(v) / len(v) if v else None)([s[t] for t in hrs if t in s])
        out.append({"name": name, "when": when, "start": a.isoformat(), "end": (a + timedelta(hours=6)).isoformat(),
                    "chance": round(max(chance)) if chance else None, "source": source,
                    "kind": _kind([types.get(t) or [] for t in hrs], sum(snow.get(t, 0) for t in hrs), sum(wet.get(t, 0) for t in hrs), mean(temp)),
                    "sky": mean(sky)})
    return out


def merge(old, new, now=None):
    """A refresh changes only blocks with 2 hours or more left; the rest keep what they said."""
    now = now or datetime.now(TZ)
    if not old or not new:
        return new or old
    return [n if datetime.fromisoformat(n["end"]) - now >= timedelta(hours=2) else o for o, n in zip(old, new)]


def words(b):
    c, k = b["chance"], b["kind"]
    if c is None:
        return "No data"
    c = 5 * round(c / 5)                   # match the number shown beside it
    if c < 10:
        return "Dry"
    if c < 30:
        return "Slight chance"
    return f"Chance of {k}" if c < 55 else f"{k.capitalize()} likely"


def _icon(b):
    if (b["chance"] or 0) >= 30:
        return {"rain": "🌧️", "snow": "❄️"}.get(b["kind"], "🌨️")
    sky, night = b.get("sky"), b["name"] in ("Evening", "Overnight")
    if sky is None or sky > 65:
        return "☁️"
    return "🌙" if night else "⛅" if sky > 30 else "☀️"


def _pct(c):
    return "–" if c is None else "<5%" if c < 5 else ">95%" if c > 95 else f"{5 * round(c / 5)}%"


CSS = """
.arec{display:block;opacity:.75}
.tod{display:grid;grid-template-columns:repeat(4,1fr);gap:8px}
.tb{background:#eef3f7;border-radius:14px;padding:10px 2px 0;text-align:center;overflow:hidden;display:flex;flex-direction:column;align-items:center;min-width:0}
.tb b{font-size:.78rem} .tb small{font-size:.66rem;color:#5d6d7e;white-space:nowrap}
.tb .ti{font-size:28px;line-height:1.35} .tb .tp{font-size:1.3rem;font-weight:800;line-height:1.1}
.tb .tw{font-size:.74rem;line-height:1.2;min-height:2.4em;margin:2px 0 8px;padding:0 3px}
.tb .tbar{width:100%;height:6px;margin-top:auto;background:#d3dee7} .tb .tbar i{display:block;height:100%;background:#2e86c1}
.tb.on{outline:2px solid #f5b041} .tb.past{opacity:.5}
html[data-theme="dark"] .tb{background:#223040} html[data-theme="dark"] .tb small{color:#9fb3c4}
html[data-theme="dark"] .tb .tbar{background:#33475b} html[data-theme="dark"] .tb .tbar i{background:#5dade2}
@media (prefers-color-scheme:dark){
html:not([data-theme="light"]) .tb{background:#223040} html:not([data-theme="light"]) .tb small{color:#9fb3c4}
html:not([data-theme="light"]) .tb .tbar{background:#33475b} html:not([data-theme="light"]) .tb .tbar i{background:#5dade2}}
"""
JS = """<script>(function(){function t(){var n=Date.now();document.querySelectorAll(".tb").forEach(function(b){
var a=+b.dataset.a,z=+b.dataset.z;b.classList.toggle("past",n>=z);b.classList.toggle("on",n>=a&&n<z);});}
t();setInterval(t,60000);})();</script>"""


def card(blocks, now=None):
    if not blocks:
        return ""
    now = now or datetime.now(TZ)
    stamp = f'Updated {now:%-I:%M %p}.'
    ahead = [b for b in blocks if datetime.fromisoformat(b["end"]) > now]
    if max((b["chance"] or 0 for b in blocks), default=0) < 15:
        return (f'<div class="card"><h2>Rain &amp; snow today</h2><p style="margin:0">'
                f'{"☀️" if ahead and (ahead[0].get("sky") or 100) < 50 else "☁️"} Rain or snow isn\'t likely today or tonight.</p>'
                f'<p class="note">{stamp}</p></div>')
    tiles = ""
    for b in blocks:
        a, z = (int(datetime.fromisoformat(b[k]).timestamp() * 1000) for k in ("start", "end"))
        tiles += (f'<div class="tb" data-a="{a}" data-z="{z}"><b>{b["name"]}</b><small>{b["when"]}</small>'
                  f'<span class="ti">{_icon(b)}</span><span class="tp">{html.escape(_pct(b["chance"]))}</span>'
                  f'<span class="tw">{words(b)}</span><span class="tbar"><i style="width:{b["chance"] or 0}%"></i></span></div>')
    return (f'<div class="card"><h2>Rain &amp; snow today</h2><div class="tod">{tiles}</div>'
            f'<p class="note">Chance of rain or snow in town. Near freezing, it could be either. {stamp}</p></div>{JS}')


# ---------- grading ----------

def _gauge(a, z):
    """(rain between two times from the hourly gauge readings, coldest temperature), or (None, None)."""
    try:
        rows = [(datetime.fromisoformat(r["time"]), float(r["month_in"]), float(r["temp_f"]))
                for r in csv.DictReader(open(GAUGE))]
    except (OSError, ValueError, KeyError):
        return None, None
    near = lambda t: min((r for r in rows if abs(r[0] - t) <= timedelta(minutes=80)),
                         key=lambda r: abs(r[0] - t), default=None)
    s, e = near(a), near(z)
    inside = [r[2] for r in rows if a <= r[0] <= z]
    if not s or not e or s == e or len(inside) < 3 or e[1] < s[1]:      # e < s: the month rolled over
        return None, None
    return round(e[1] - s[1], 2), min(inside)


def grade(items, now=None):
    """Grade the locked morning chances. A block counts only when the gauge and the radar-fed model agree
    it was wet or dry; otherwise "wet" stays blank (a frozen gauge reads zero, then catches up)."""
    now = now or datetime.now(TZ)
    rows = {}
    if os.path.exists(SCORES):
        rows = {(r["date"], r["block"]): r for r in csv.DictReader(open(SCORES))}
    todo = [(i["date"], b) for i in items for b in i.get("blocks_first") or []
            if b["chance"] is not None and (i["date"], b["name"]) not in rows and datetime.fromisoformat(b["end"]) < now - timedelta(minutes=30)
            and date.fromisoformat(i["date"]) >= now.date() - timedelta(days=10)]
    if todo:
        first = min(d for d, _ in todo)
        fell = _hours(PAST, "precipitation", models="ncep_hrrr_conus", precipitation_unit="inch",
                      start_date=first, end_date=(now.date() + timedelta(days=1)).isoformat())
        for d, b in todo:
            a, z = datetime.fromisoformat(b["start"]), datetime.fromisoformat(b["end"])
            hrs = [fell.get((a + timedelta(hours=i + 1)).astimezone(timezone.utc)) for i in range(6)]
            model = None if None in hrs else round(sum(hrs), 2)
            got, cold = _gauge(a, z)
            agree = None not in (got, model) and (got >= WET) == (model >= WET)
            rows[d, b["name"]] = {"date": d, "block": b["name"], "said_chance": b["chance"], "said_kind": b["kind"], "said_from": b.get("source"),
                                  "gauge_in": got, "coldest_f": cold, "radar_model_in": model,
                                  "wet": ("yes" if got >= WET else "no") if agree else ""}
        order = [p[0] for p in PARTS]
        with open(SCORES, "w", newline="") as f:
            w = csv.DictWriter(f, COLS, lineterminator="\n")
            w.writeheader()
            w.writerows(rows[k] for k in sorted(rows, key=lambda k: (k[0], order.index(k[1]))))
    print(f"Time blocks: {len(todo)} graded now, {len(rows)} in all")
    return rows
