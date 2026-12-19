"""The visual home page. Built to be glanced at, not read:
  1. Hero: big temperature, an icon, one line, and the Floorcast video
  2. Mount Adams with today's snow level drawn on it
  3. Burn and air: three days, colour-coded
  4. How'd we do?: three quick ticks
  5. Today vs the record books: one bar
  6. Everything else (tables, full text) folded away under "More detail"
"""

from datetime import date
from html import escape as esc

import config
import mountain
import terms

CSS = terms.NOTICE_CSS + """
*{box-sizing:border-box}
body{font-family:system-ui,-apple-system,sans-serif;margin:0;background:#eef2f5;color:#1c2833}
.wrap{max-width:860px;margin:0 auto;padding:0 12px 30px}
.hero{background:linear-gradient(160deg,#1b2f45,#2e5e7e);color:#fff;padding:18px 18px 22px;
      border-radius:0 0 22px 22px;margin:0 -12px 14px}
.brand{display:flex;justify-content:space-between;align-items:baseline;opacity:.9}
.brand b{font-size:1.05rem;letter-spacing:.04em} .brand a{color:#aed6f1;text-decoration:none;font-weight:600}
.now{display:flex;align-items:center;gap:16px;margin-top:10px}
.icon{font-size:72px;line-height:1}
.temp{font-size:72px;font-weight:800;line-height:1}
.temp small{font-size:28px;font-weight:600;opacity:.75}
.cond{font-size:1.25rem;font-weight:600;margin-top:6px}
.day{opacity:.8}
.alertbar{background:#c0392b;border-radius:10px;padding:8px 12px;margin-top:12px;font-weight:700}
video{width:100%;border-radius:14px;margin-top:14px;background:#000;display:block}
.cast{font-size:.8rem;text-transform:uppercase;letter-spacing:.12em;opacity:.7;margin-top:14px}
.card{background:#fff;border-radius:18px;padding:14px;margin:14px 0;box-shadow:0 2px 6px #0001}
.card h2{margin:0 0 10px;font-size:1rem;text-transform:uppercase;letter-spacing:.08em;color:#5d6d7e}
.mtn{width:100%;display:block;border-radius:14px}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin-top:10px}
.chip{background:#eef2f5;border-radius:999px;padding:6px 12px;font-weight:600}
.tiles{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}
.tile{border-radius:14px;padding:12px 8px;text-align:center;color:#fff}
.tile .big{font-size:40px;line-height:1.1} .tile b{display:block;font-size:1rem;margin-top:4px}
.tile small{display:block;opacity:.9;font-size:.8rem;margin-top:2px}
.good{background:#27ae60} .fair{background:#e67e22} .poor{background:#c0392b} .unknown{background:#95a5a6}
.score{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px}
.sc{border-radius:14px;padding:10px;background:#eef2f5;text-align:center}
.sc .v{font-size:28px} .sc b{display:block} .sc small{color:#5d6d7e}
.bar{position:relative;height:16px;border-radius:8px;margin:34px 6px 12px;
     background:linear-gradient(90deg,#2471a3,#85c1e9,#f9e79f,#f5b041,#c0392b)}
.mk{position:absolute;top:-30px;transform:translateX(-50%);text-align:center;font-weight:700;
    font-size:.85rem;white-space:nowrap}
.tick{position:absolute;top:-4px;width:3px;height:24px;background:#1c2833;opacity:.5;transform:translateX(-50%)}
.legend{display:flex;justify-content:space-between;gap:8px;margin:0 2px 6px}
.legend span{text-align:center;font-size:.8rem;color:#5d6d7e}
.legend span:first-child{text-align:left} .legend span:last-child{text-align:right}
.legend b{display:block;font-size:1.3rem;color:#1c2833} .legend small{display:block} .mk i{display:block;width:3px;height:22px;background:#1c2833;margin:2px auto 0}
.mk.below i{margin:0 auto 2px}
.mk.today{color:#1c2833} .mk.today i{width:6px;border-radius:3px}
details{margin:14px 0} summary{cursor:pointer;font-weight:700;color:#2e86c1;padding:8px 0}
table{border-collapse:collapse;width:100%;font-size:.9rem}
th,td{padding:6px;border-bottom:1px solid #e5e8e8;text-align:left} th{background:#f4f6f8}
.note{color:#5d6d7e;font-size:.8rem}
.why{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}
.why div{background:#eef2f5;border-radius:14px;padding:12px;text-align:center}
.why .big{font-size:34px} .why b{display:block;margin:4px 0} .why small{color:#5d6d7e}
@media(max-width:520px){.why{grid-template-columns:1fr}.why div{display:grid;grid-template-columns:44px 1fr;
 text-align:left;align-items:center;column-gap:8px}.why .big{grid-row:span 2;font-size:30px}.why b{margin:0}}
@media(max-width:520px){.icon,.temp{font-size:54px}.tile .big{font-size:30px}}
"""


def _icon(text):
    t = text.lower()
    for words, icon in ((("thunder",), "⛈️"), (("snow", "flurr"), "❄️"), (("rain", "shower", "drizzle"), "🌧️"),
                        (("fog",), "🌫️"), (("cloudy", "overcast"), "☁️"), (("partly", "mostly sunny"), "⛅"),
                        (("sunny", "clear"), "☀️")):
        if any(w in t for w in words):
            return icon
    return "🌤️"


def _hero(data, day, video_file):
    periods = data["forecast"]["periods"]
    p = periods[0]
    low = next((q["temp"] for q in periods if q.get("is_daytime") is False), None)
    short = p.get("short") or (p.get("detail") or "").split(".")[0]
    alerts = "".join(f'<div class="alertbar">⚠ {esc(a["event"])}</div>'
                     for a in data["forecast"]["alerts"])
    video = (f'<div class="cast">Today\'s Floorcast</div>'
             f'<video controls playsinline preload="metadata" src="{video_file}"></video>'
             if video_file else "")
    low_html = f" <small>/ {low}°</small>" if low is not None else ""
    return f"""<div class="hero">
 <div class="brand"><b>{esc(config.SITE_NAME.upper())}</b><span><a href="#why">About</a> · <a href="records.html">Records →</a></span></div>
 <div class="day">{day:%A, %B %-d} · {esc(config.TOWN)}</div>
 <div class="now"><div class="icon">{_icon(short + ' ' + p.get('detail', ''))}</div>
  <div><div class="temp">{p["temp"]}°{low_html}</div><div class="cond">{esc(short)}</div></div></div>
 {alerts}{video}
</div>"""


def _mountain(data):
    sn = data.get("snow") or {}
    if not (sn.get("forecast") or sn.get("snotel")):
        return ""
    chips = ""
    for f in sn.get("forecast", []):
        if f["town_snow_in"]:
            chips += f'<span class="chip">❄️ {f["day"]} in town: {f["town_snow_in"]:.0f}"</span>'
    for s in sn.get("snotel", []):
        bits = []
        if s.get("snow_depth_in") is not None:
            bits.append(f'{s["snow_depth_in"]:.0f}" deep')
        if s.get("new_snow_24h_in"):
            bits.append(f'+{s["new_snow_24h_in"]:.0f}" new')
        if s.get("pct_of_normal") is not None:
            bits.append(f'{s["pct_of_normal"]}% of normal')
        if bits:
            chips += f'<span class="chip">🏔️ {esc(s["name"])}: {" · ".join(bits)}</span>'
    return (f'<div class="card"><h2>Snow on the mountain</h2>{mountain.svg(data)}'
            f'<div class="chips">{chips}</div></div>')


AIR = {"good": ("💨", "Burn OK", "Smoke clears"), "fair": ("🌥️", "So-so", "Smoke lingers"),
       "poor": ("🌫️", "Don't burn", "Inversion"), "unknown": ("❔", "No data", "")}


def _air(data):
    air = data.get("air") or {}
    if not air.get("outlook"):
        return ""
    tiles = ""
    for d in air["outlook"]:
        r = d["rating"] or "unknown"
        icon, word, sub = AIR[r]
        window = f'<small>Best {d["best_window"]}</small>' if d.get("best_window") else f"<small>{sub}</small>"
        tiles += (f'<div class="tile {r}"><div class="big">{icon}</div><b>{esc(d["day"])}</b>'
                  f'<small>{word}</small>{window}</div>')
    live = air.get("live")
    live_html = (f'<p class="chip" style="margin-top:10px">🌫️ {esc(live["note"])}</p>'
                 if live and live["inversion_now"] else "")
    return (f'<div class="card"><h2>Burning &amp; air</h2><div class="tiles">{tiles}</div>{live_html}'
            '<p class="note">Check current burn restrictions before burning.</p></div>')


def _score(check):
    if not check or check.get("status") != "done" or not check.get("rows"):
        return ""
    cells = ""
    for r in check["rows"]:
        unit = '"' if r.get("unit") == "in" else "°"
        v = {"Nailed it": "✅", "Close": "👍"}.get(r["verdict"], "🙈")
        cells += (f'<div class="sc"><div class="v">{v}</div><b>{esc(r["what"])}</b>'
                  f'<small>Said {r["forecast"]:.0f}{unit} · got {r["actual"]:.0f}{unit}</small></div>')
    return f'<div class="card"><h2>How\'d we do yesterday?</h2><div class="score">{cells}</div></div>'


def _records_bar(data):
    otd = data.get("on_this_day")
    if not otd or not otd.get("record_high") or not otd.get("record_low"):
        return ""
    lo, hi = otd["record_low"], otd["record_high"]
    span = (hi["value"] - lo["value"]) or 1
    pos = lambda v: max(0, min(100, (v - lo["value"]) / span * 100))
    today_hi = next((p["temp"] for p in data["forecast"]["periods"] if p.get("is_daytime")), None)
    marks = ""
    if today_hi is not None:
        marks += (f'<div class="mk today" style="left:{pos(today_hi):.0f}%">today {today_hi}°<i></i></div>')
    if otd.get("typical_high") is not None:
        marks += f'<div class="tick" style="left:{pos(otd["typical_high"]):.0f}%"></div>'
    legend = (f'<div class="legend"><span>🥶 Record low<b>{lo["value"]:.0f}°</b><small>{lo["years"][0]}</small></span>'
              + (f'<span>Normal high<b>{otd["typical_high"]}°</b><small>1991–2020</small></span>'
                 if otd.get("typical_high") is not None else "")
              + f'<span>🔥 Record high<b>{hi["value"]:.0f}°</b><small>{hi["years"][0]}</small></span></div>')
    watch = "".join(f'<p class="chip">🚨 {esc(w)}</p>' for w in otd.get("record_watch", []))
    return (f'<div class="card"><h2>Today vs the record books · {esc(otd["date"])}</h2>'
            f'<div class="bar">{marks}</div>{legend}{watch}'
            f'<p class="note">Temperatures on this date since {otd["records_since"]}. '
            f'<a href="records.html">Every day of the year →</a></p></div>')


def _why():
    return """<div class="card" id="why"><h2>Built for Trout Lake</h2><div class="why">
 <div><span class="big">🏔️</span><b>Made for the valley</b>
  <small>Big apps forecast a smoothed-out grid. We start there, then add what's measured right here.</small></div>
 <div><span class="big">🔥</span><b>What locals ask</b>
  <small>Burn days and inversions, the snow line on Adams, snow depth up high. Stuff big apps skip.</small></div>
 <div><span class="big">✅</span><b>We show our misses</b>
  <small>Every day we check yesterday's forecast against what really happened, right on the page.</small></div>
</div></div>"""


def _detail(data, items, all_time_html, snotel_table):
    script = esc(items[0]["script"]).replace("\n", "<br>") if items else ""
    periods = "".join(f'<tr><td><b>{esc(p["name"])}</b></td><td>{esc(p["detail"])}</td></tr>'
                      for p in data["forecast"]["periods"])
    past = "".join(f'<tr><td>{date.fromisoformat(i["date"]):%a %b %-d}</td>'
                   f'<td>{esc(i["headline"])}</td></tr>'
                   for i in items[1:config.SHOW_RECENT + 1])
    return f"""<details><summary>More detail</summary>
<div class="card"><h2>Today's Floorcast, written out</h2><p>{script}</p></div>
<div class="card"><h2>Forecast</h2><table>{periods}</table></div>
{snotel_table}{all_time_html}
{'<div class="card"><h2>Recent days</h2><table>' + past + '</table></div>' if past else ''}
<p class="note">Forecasts: National Weather Service and neighbourhood stations. Snow: USDA SNOTEL.
Records: NOAA, {esc(config.RECORDS_STATION_NAME)}. The presenter is AI-generated.</p>
</details>"""


def render(data, day, items, video_file, all_time_html="", snotel_table=""):
    body = (_hero(data, day, video_file) + _mountain(data) + _air(data)
            + _score(data.get("yesterday_check")) + _records_bar(data) + _why()
            + terms.notice() + _detail(data, items, all_time_html, snotel_table))
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(config.SITE_NAME)} · {esc(config.TOWN)} weather</title><style>{CSS}</style></head>
<body><div class="wrap">{body}</div></body></html>"""
