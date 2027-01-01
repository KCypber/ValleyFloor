"""When to get outside today, and what it's a good time for.

Daylight is split into windows of about three hours. Each gets a score from the hourly chance of
rain or snow, temperature, wind and sky; every activity then picks its own best window (skiing likes it
cold, a hot-day hike likes it early). Tested start times are often off by an hour or two, so the
page says so. Nothing here says a place is safe or open. On alert days there are no picks.
Once less than two hours of daylight are left it looks at tomorrow.
"""
from datetime import datetime, timedelta, timezone
from html import escape as esc

import blocks
import config
import skyclock

SNOW_NOTE = "Sno-Park depths are estimates, and nobody confirms the plowing. Check road and avalanche conditions before you go."
PICK_NOTE = ("Gifford Pinchot National Forest requires a permit, and some areas are closed to picking. "
             "Many mushrooms are poisonous, so only eat what you can identify for certain.")
WATER_NOTE = "Rivers here run cold and fast, even in hot weather."
BERRY_NOTE = "Gifford Pinchot National Forest requires a permit, and some areas are closed to picking."


# Two crossed cross-country skis: straight and slim, seen from above, a boot binding on each.
_SKI = ('<path d="M-3 33Q-3 36 0 36Q3 36 3 33L2.5 0L3.3 -26Q3.2 -33 .8 -37.5Q0 -38.6 -.8 -37.5Q-3.2 -33 -3.3 -26L-2.5 0Z" fill="{c}" stroke="#fff" stroke-width=".9"/>'
        '<path d="M-3.1 -22H3.1M-3.2 -25.5H3.2" stroke="#fff" stroke-width="1.3"/>'
        '<rect x="-3.6" y="8" width="7.2" height="11" rx="1.8" fill="#aeb6bf" stroke="#fff" stroke-width=".8"/><rect x="-3.6" y="9.5" width="7.2" height="3" fill="#2c3e50"/>')
SKIS = ('<svg viewBox="0 0 64 64" width="36" height="36" role="img" aria-label="Crossed skis" style="display:block">'
        f'<g transform="translate(32 32) rotate(40)">{_SKI.format(c="#3498db")}</g>'
        f'<g transform="translate(32 32) scale(-1 1) rotate(40)">{_SKI.format(c="#e74c3c")}</g></svg>')


PARTS = [("early morning", 0, 9), ("late morning", 9, 12), ("early afternoon", 12, 15), ("late afternoon", 15, 24)]
SUMMER = [("early morning", 0, 9), ("late morning", 9, 12), ("early afternoon", 12, 15), ("late afternoon", 15, 18), ("evening", 18, 24)]


def sun_times(day):
    return skyclock.sun(day)


def _wet_words(kind):
    return {"icy mix": "ice"}.get(kind, kind)


def windows(h, day, now):
    """The day's daylight windows that still have an hour and a half or more left."""
    rise, down = sun_times(day)
    out = []
    parts = SUMMER if down.hour >= 19 else PARTS
    if rise.hour >= 7:                     # winter: an hour of early light isn't a window of its own
        parts = [("morning", 0, 12)] + parts[2:]
    for name, a, z in parts:
        t0 = datetime(day.year, day.month, day.day, tzinfo=blocks.TZ)
        s, e = max(t0 + timedelta(hours=a), rise), min(t0 + timedelta(hours=z), down)
        if day == now.date():
            s = max(s, now)
        if e - s < timedelta(minutes=90 if a else 60):
            continue
        hrs, t = [], s.replace(minute=0, second=0, microsecond=0)
        while t < e:
            hrs.append(t.astimezone(timezone.utc))
            t += timedelta(hours=1)
        get = lambda k, shift=0: [v for v in (h[k].get(x + timedelta(hours=shift)) for x in hrs) if v is not None]
        pop, temp, sky, wind, gust = get("pop", 1), get("temp"), get("sky"), get("wind"), get("gust")
        if not pop or not temp:
            continue
        mean = lambda v, d=0: sum(v) / len(v) if v else d
        near = lambda x: x + timedelta(minutes=30)
        clock = lambda x: "noon" if near(x).hour == 12 else f"{near(x):%-I %p}"
        # never promise light after sunset: round that end down to the half hour
        dusk = lambda x: f"{x:%-I}{':30' if x.minute >= 30 else ''} {x:%p}"
        out.append({"name": name, "from": clock(s), "to": dusk(e) if e == down else clock(e), "dusk": e == down, "hours": len(hrs), "wet": max(pop), "temp": mean(temp), "sky": mean(sky, 60),
                    "wind": max(mean(wind), max(gust, default=0) * 0.6), "gust": max(gust, default=0),
                    "kind": blocks._kind([h["types"].get(x) or [] for x in hrs], 0, 0, mean(temp))})
    return out


def comfort(w, low=45, high=75, snow_ok=False, cold=0.7, hot=1.8):
    """0 to 100: how good a window is to be out in. low/high is the comfortable range for the activity."""
    wet = w["wet"] * (0.35 if snow_ok and w["kind"] == "snow" else 0.55 if w["kind"] == "snow" else 0.8)
    s = 92 - wet + (45 - w["sky"]) * 0.18
    s -= max(0, low - w["temp"]) * cold + max(0, w["temp"] - high) * hot
    s -= max(0, w["wind"] - 10) * 1.4
    return max(0, min(100, round(s)))


def span(w):
    a, z = w["from"], w["to"]
    return f"{a[:-3]}–{z}" if a[-2:] == z[-2:] and "noon" not in (a, z) else f"{a}–{z}"


def stretch(ws, scores, k, total=None):
    """Window k, joined with any neighbors that score about the same, so we don't split hairs."""
    a = z = k
    while a > 0 and ws[a - 1]["to"] == ws[a]["from"] and scores[a - 1] >= scores[k] - 5:
        a -= 1
    while z < len(ws) - 1 and ws[z]["to"] == ws[z + 1]["from"] and scores[z + 1] >= scores[k] - 5:
        z += 1
    run = ws[a:z + 1]
    n = sum(w["hours"] for w in run)
    name = run[0]["name"] if len(run) == 1 else "most of the day" if n >= 0.75 * (total or sum(w["hours"] for w in ws)) else f'{run[0]["name"]} through {run[-1]["name"]}'
    if name.endswith("early morning through late morning"):
        name = "morning"
    if name == "early afternoon through evening":
        name = "afternoon and evening"
    if name == "early morning through early afternoon":
        name = "morning into early afternoon"
    if name == "early afternoon through late afternoon":
        name = "afternoon"
    return {**ws[k], "name": name, "names": [w["name"] for w in run], "from": run[0]["from"], "to": run[-1]["to"], "wet": max(w["wet"] for w in run),
            "temp": sum(w["temp"] * w["hours"] for w in run) / n, "sky": sum(w["sky"] * w["hours"] for w in run) / n}


def _why(best, ws):
    t = f'around {round(best["temp"])}°'
    if best["wet"] >= 60:
        return f'Still {round(best["wet"] / 5) * 5}% for {_wet_words(best["kind"])}, but it\'s the best of the day, {t}.'
    wetter = max((w["wet"] for w in ws), default=0) - best["wet"] >= 10
    if wetter:
        return f'Driest part of the day, {t}.'
    if best["temp"] >= 78:
        return f'Before the worst of the heat, {t}.' if best["name"].endswith("morning") else f'Warm, {t}.'
    if best["sky"] < 40:
        return f'Sun and {t}.' if len(best["names"]) == len(ws) else f'Best shot at sun, {t}.'
    if max(w["temp"] for w in ws) - best["temp"] <= 1 and best["temp"] < 60:
        return f'Warmest part of the day, {t}.'
    return f'Your best bet, {t}.'


def ideas(ws, day, data, late):
    """Outdoor activities that fit the season, each with its own best window: (score, icon, name, line, note, window)."""
    md, out = (day.month, day.day), []
    sn = data.get("snow") or {}
    town = sn.get("town_depth_in") or 0
    parks = {k: v for k, v in (sn.get("park_depth_in") or {}).items() if v}
    elev = {p[0]: p[1] for p in getattr(config, "SNO_PARKS", [])}
    deep = max(parks, key=parks.get, default=None)
    new = max((s.get("new_snow_24h_in") or 0 for s in sn.get("snotel") or []), default=0)
    level = next((f for f in sn.get("forecast") or [] if f["day"] == ("Tomorrow" if late else "Today")), {})
    hot, wettest = max(w["temp"] for w in ws), max(w["wet"] for w in ws)

    def add(bonus, icon, name, line, note=None, fits=lambda w: True, up=0, **kw):
        ok = [w for w in ws if fits(w)]
        if not ok:
            return
        seen = [{**w, "temp": w["temp"] - 3.5 * up / 1000} for w in ok]      # cooler up at the Sno-Parks
        if up and (level.get("lowest_ft") or 0) <= 1950 + up:
            seen = [{**w, "kind": "snow" if w["kind"] == "rain or snow" else w["kind"]} for w in seen]
        # a drive up to the snow shouldn't end in the dark
        scores = [comfort(w, **kw) - (14 if up and w["dusk"] else 0) for w in seen]
        k = max(range(len(ok)), key=lambda i: scores[i])
        out.append((scores[k] + bonus, icon, name, line, note, stretch(ok, scores, k, sum(w["hours"] for w in ws))))

    if deep and parks[deep] >= 12:
        up = elev.get(deep, 3000) - 1950
        fresh = 8 if new >= 3 else 0
        snow = dict(note=SNOW_NOTE, up=up, low=20, high=33, snow_ok=True, hot=3)
        if wettest >= 50 and any(w["kind"] == "rain or snow" for w in ws) and (level.get("lowest_ft") or 9999) <= 1950 + up:
            up_there = "Should be snow up there, not rain."
        else:
            up_there = None
        add(4 + fresh, SKIS, "Cross-country skiing", up_there or f'About {new}" of new snow up high.' if up_there or new >= 2 else f'Roughly {min(parks.values())}–{parks[deep]}" at the Sno-Parks.', **snow)
        add(3 + fresh, "🏔️", "Snowmobiling", f'Deepest snow should be at {deep}, roughly {parks[deep]}".', **snow)
        add(1, "🥾", "Snowshoeing", "Walking, but with bigger feet.", **snow)
    if town >= 5:
        add(2, "🛷", "Sledding", "Find a hill and a kid. The kid is optional.", fits=lambda w: w["temp"] <= 38, low=22, high=34, snow_ok=True, hot=3)
    if (4, 15) <= md <= (6, 15):
        add(4, "🍄", "Looking for morels", "Nobody will tell you where.", PICK_NOTE, lambda w: 45 <= w["temp"] <= 74, low=50, high=70)
    if (4, 10) <= md <= (7, 10):
        add(1, "🌼", "Wildflowers", "Stay on the trail so there are some next year.", fits=lambda w: w["temp"] >= 48 and w["wet"] < 40, low=52, high=74)
    if (4, 15) <= md <= (11, 10) and town == 0:
        add(5, "🥾", "A hike", "Lower trails will be your best bet; it's still snowy up high." if md < (6, 25) else "Bring more water than you think." if hot >= 80 else "Good day to see what's around the bend.",
            fits=lambda w: w["wet"] < 40 and w["temp"] < 86, low=45, high=72)
    if (6, 1) <= md <= (9, 20) and hot >= 82:
        add(12, "🏊", "A swimming hole", "The water comes off a glacier. You'll notice.", WATER_NOTE, lambda w: w["temp"] >= 78 and w["wet"] < 30, low=80, high=100)
    if (8, 1) <= md <= (9, 20):
        add(6, "🫐", "Huckleberries", "Bring a bucket. Eat half on the way home, like everybody.", BERRY_NOTE, lambda w: w["wet"] < 50, low=48, high=74)
    if (9, 15) <= md <= (11, 25) and town < 1:
        add(10, "🍄", "Hunting mushrooms", "Good luck getting anyone to share a spot.", PICK_NOTE, lambda w: w["wet"] < 65 and w["temp"] >= 36, low=40, high=64)
    if (10, 1) <= md <= (11, 5):
        add(4, "🍂", "Fall color", "Slow drive, leaves turning.", fits=lambda w: w["wet"] < 40, low=40, high=70)
    add(-2, "📷", "Mountain pictures", "Adams should be out.", fits=lambda w: w["sky"] < 35 and w["wet"] < 20, low=20, high=90)
    add(-9, "🚶", "A walk", "Nothing fancy, just get out in it." if wettest >= 40 else "No excuses today.", fits=lambda w: w["wet"] < 50, low=36, high=74)
    return sorted(out, key=lambda x: -x[0])


def plan(data, grid, today, now=None):
    """Everything the card and the Floorcast need, or None."""
    now = now or datetime.now(blocks.TZ)
    late = sun_times(today)[1] - now < timedelta(hours=2)
    day = today + timedelta(days=1) if late else today
    ws = windows(blocks.hourly(grid), day, now)
    if not ws and not late:                # not enough of today left for a real window
        late, day = True, today + timedelta(days=1)
        ws = windows(blocks.hourly(grid), day, now)
    if not ws:
        return None
    aq = (data.get("aqi") or {}).get("days") or []
    k = 1 if late else 0
    bad_air = len(aq) > k and (aq[k].get("worst_aqi") or 0) > 100
    for w in ws:
        w["score"] = comfort(w)
    best = max(ws, key=lambda w: w["score"])
    # winter days are judged against winter: a dry 33° morning is a good one here
    if max(w["temp"] for w in ws) < 45:
        for w in ws:
            w["score"] = comfort(w, low=30)
        best = max(ws, key=lambda w: w["score"])
    best = stretch(ws, [w["score"] for w in ws], ws.index(best))
    # nothing good today: say when the next good stretch is, instead of just "stay in"
    nxt = None
    if best["score"] < 45 or bad_air:
        for ahead in range(1, 4):
            d2 = day + timedelta(days=ahead)
            w2 = windows(blocks.hourly(grid), d2, now)
            if not w2 or (len(aq) > k + ahead and (aq[k + ahead].get("worst_aqi") or 0) > 100):
                continue
            sc = [comfort(w, low=30 if max(x["temp"] for x in w2) < 45 else 45) for w in w2]
            if max(sc) >= 60:
                b2 = stretch(w2, sc, sc.index(max(sc)))
                nxt = f"{d2:%A}" + ("" if b2["name"] == "most of the day" else f' {b2["name"]}')
                break
    out = {"next_good": nxt, "late": late, "day": day.isoformat(), "windows": ws, "best": best["name"], "names": best["names"], "when": span(best), "why": _why(best, ws),
           "score": best["score"], "picks": [], "alert": bool(data["forecast"].get("alerts")), "bad_air": bad_air}
    if out["alert"] or bad_air:
        return out
    snowy = 0
    for s, icon, name, line, note, w in ideas(ws, day, data, late):
        if s < 50 or len(out["picks"]) == 3 or (note == SNOW_NOTE and snowy == 2):
            continue
        snowy += note == SNOW_NOTE
        out["picks"].append({"icon": icon, "name": name, "line": line, "note": note, "when": span(w), "part": w["name"], "score": s})
    return out


def for_script(p):
    """The best part of the day to be outside, for one line in the Floorcast. None when there isn't a good one."""
    if not p or p["late"] or p["alert"] or p["bad_air"] or p["score"] < 50:
        return None
    top = p["picks"][0] if p["picks"] else None
    return {"best_part_of_the_day": p["best"], "why": p["why"],
            **({"good_for": top["name"], "best_part_for_that": top["part"]} if top else {})}


CSS = """
.bw{display:flex;align-items:baseline;gap:8px;flex-wrap:wrap;margin:0 0 2px} .bw b{font-size:1.45rem;line-height:1.15}
.bs{display:flex;gap:5px;margin:12px 0 14px} .bs div{flex:1;min-width:0;text-align:center;font-size:.68rem;color:#5d6d7e;line-height:1.25}
.bs i{display:block;height:10px;border-radius:5px;background:#d3dee7;margin-bottom:5px} .bs .g i{background:#27ae60} .bs .o i{background:#f5b041} .bs .p i{background:#c9786c}
.bs .top{font-weight:700;color:inherit}
.gd{display:grid;grid-template-columns:minmax(0,1fr);gap:8px} .gi{display:flex;align-items:center;gap:12px;background:#eef3f7;border-radius:14px;padding:10px 14px}
.gi .ge{font-size:30px;line-height:1.1} .gi>div{flex:1;min-width:0} .gi b{display:block;font-size:.98rem} .gi span.gl{font-size:.84rem;color:#5d6d7e;line-height:1.35}
.gi .gt{font-size:.84rem;font-weight:700;white-space:nowrap;text-align:right}
@media (max-width:350px){.gi{flex-wrap:wrap;padding:10px} .gi .gt{width:100%;text-align:left}}
@media (min-width:900px){.gd{grid-template-columns:repeat(3,1fr)} .gi{flex-wrap:wrap}}
html[data-theme="dark"] .gi{background:#223040} html[data-theme="dark"] .gi span.gl,html[data-theme="dark"] .bs div{color:#9fb3c4} html[data-theme="dark"] .bs .top{color:inherit}
@media (prefers-color-scheme:dark){html:not([data-theme="light"]) .gi{background:#223040} html:not([data-theme="light"]) .gi span.gl,html:not([data-theme="light"]) .bs div{color:#9fb3c4} html:not([data-theme="light"]) .bs .top{color:inherit}}
"""


def card(p):
    if not p:
        return ""
    title = "Best time outside tomorrow" if p["late"] else "Best time outside today"
    if p["alert"]:
        return (f'<div class="card"><h2>{title}</h2><p style="margin:0">There\'s a weather alert out. Read it at the top of the '
                f'page before you make plans.</p></div>')
    if p["bad_air"]:
        return (f'<div class="card"><h2>{title}</h2><p style="margin:0">Air quality looks poor, so it\'s a better day to take it '
                f'easy indoors.{" Next good one looks like <b>" + p["next_good"] + "</b>." if p.get("next_good") else ""}</p></div>')
    rate = lambda s: ("g", "Good") if s >= 65 else ("o", "OK") if s >= 45 else ("p", "Poor")
    strip = "".join(f'<div class="{rate(w["score"])[0]}{" top" if w["name"] in p["names"] else ""}"><i></i>{w["name"].capitalize()}<br>{rate(w["score"])[1]}</div>' for w in p["windows"])
    ahead = f'Next good one looks like <b>{p["next_good"]}</b>. ' if p.get("next_good") else ""
    if p["score"] >= 45:
        head = f'<div class="bw"><b>{p["when"]}</b></div><p style="margin:0">{esc(p["why"])}</p>'
    else:
        head = (f'<div class="bw"><b>No great window</b></div><p style="margin:0">Least bad is {p["when"]}. {ahead}Until then, pick a long book. Then pick a backup.</p>' if ahead else
                f'<div class="bw"><b>No great window</b></div><p style="margin:0">Least bad is {p["when"]}. Good day for a long book. Then pick a backup.</p>')
    rows = "".join(f'<div class="gi"><span class="ge">{c["icon"]}</span><div><b>{esc(c["name"])}</b><span class="gl">{esc(c["line"])}</span></div>'
                   f'<span class="gt">{c["when"]}</span></div>' for c in p["picks"])
    notes = list(dict.fromkeys(c["note"] for c in p["picks"] if c["note"]))
    return (f'<div class="card"><h2>{title}</h2>{head}<div class="bs">{strip}</div><div class="gd">{rows}</div>'
            f'<p class="note">Times are our best guess and can be off by an hour or two.</p>'
            + "".join(f'<p class="note">{esc(n)}</p>' for n in notes) + '</div>')
