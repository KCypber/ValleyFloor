"""Two or three "Good day for..." ideas, picked by plain weather and season rules.

Nothing here says a place is safe or open. Snow ideas carry a note that plowing isn't confirmed,
and mushroom and berry ideas carry the permit note. On alert days it offers indoor ideas only, no jokes.
Built after 2pm, it looks at tomorrow instead, since the daylight is nearly gone.
"""
import re
from datetime import datetime, timedelta
from html import escape as esc

import config

SNOW_NOTE = "Sno-Park depths are estimates, and nobody confirms the plowing. Check road and avalanche conditions before you go."
PICK_NOTE = ("Gifford Pinchot National Forest requires a permit, and some areas are closed to picking. "
             "Many mushrooms are poisonous, so only eat what you can identify for certain.")
WATER_NOTE = "Rivers here run cold and fast, even in hot weather."
BERRY_NOTE = "Gifford Pinchot National Forest requires a permit, and some areas are closed to picking."


def _facts(data, today, now):
    late = now.hour >= 14
    n = 1 if late else 0
    day = today + timedelta(days=n)
    five = data.get("five_day") or []
    d = next((x for x in five if x["date"] == day.isoformat()), None)
    if not d or d.get("high") is None:
        return None
    blocks = data.get("blocks_tomorrow" if late else "blocks") or []
    part = {b["name"]: b for b in blocks}
    lit = [part[k] for k in ("Morning", "Afternoon") if part.get(k) and part[k]["chance"] is not None]
    wet = max((b["chance"] for b in lit), default=d.get("chance") or 0)
    skies = [b["sky"] for b in lit if b.get("sky") is not None]
    sn = data.get("snow") or {}
    level = next((f for f in sn.get("forecast") or [] if f["day"] == ("Tomorrow" if late else "Today")), {})
    parks = {k: v for k, v in (sn.get("park_depth_in") or {}).items() if v}
    elev = {p[0]: p[1] for p in getattr(config, "SNO_PARKS", [])}
    best = max(parks, key=parks.get, default=None)
    aq = (data.get("aqi") or {}).get("days") or []
    period = next((p for p in data["forecast"]["periods"] if p.get("is_daytime") and (p.get("start") or "")[:10] == day.isoformat()), {})
    eve = part.get("Evening") or {}
    return {"late": late, "day": day, "high": d["high"], "wet": wet, "sky": sum(skies) / len(skies) if skies else 60,
            "am": (part.get("Morning") or {}).get("chance"), "pm": (part.get("Afternoon") or {}).get("chance"),
            "kind": next((b["kind"] for b in sorted(lit, key=lambda b: -b["chance"])), "rain"),
            "wind": max([int(x) for x in re.findall(r"\d+", period.get("wind") or "")] or [0]),
            "aqi": aq[n]["worst_aqi"] if len(aq) > n and aq[n].get("worst_aqi") is not None else 0,
            "town": sn.get("town_depth_in") or 0, "parks": parks, "best": best,
            "park_rain": bool(best) and wet >= 40 and (level.get("lowest_ft") or 0) > elev.get(best, 9999),
            "new": max((s.get("new_snow_24h_in") or 0 for s in sn.get("snotel") or []), default=0),
            "night_sky": eve.get("sky"), "night_wet": eve.get("chance") or 0,
            "alerts": bool(data["forecast"].get("alerts"))}


def ideas(f):
    """Every idea that fits, as (score, outdoors, icon, name, [lines], note)."""
    d, md = f["day"], (f["day"].month, f["day"].day)
    sun, dry, wet = f["sky"] < 45, f["wet"] < 30, f["wet"]
    smoke = f["aqi"] > 100
    out = []

    def add(score, icon, name, lines, note=None, outdoors=True):
        if outdoors:
            score -= 60 if smoke else 0
            score -= 25 if f["wind"] >= 25 else 0
        out.append((score, outdoors, icon, name, lines if isinstance(lines, list) else [lines], note))

    timing = ("Go early, it gets wetter after noon." if f["am"] is not None and f["pm"] is not None and f["pm"] - f["am"] >= 30 else
              "Better after noon, once it dries out." if f["am"] is not None and f["pm"] is not None and f["am"] - f["pm"] >= 30 else "")
    # --- snow ---
    if f["parks"] and max(f["parks"].values()) >= 12:
        lo, hi = min(f["parks"].values()), max(f["parks"].values())
        base = 62 + (16 if f["new"] >= 3 else 0) + (12 if sun else 0) - (45 if f["park_rain"] else 0) - (12 if wet >= 60 else 0)
        fresh = f'About {f["new"]}" of new snow up high. ' if f["new"] >= 2 else ""
        add(base, "🎿", "Cross-country skiing", [f'{fresh}{timing}'.strip() or f'Roughly {lo}–{hi}" on the ground at the Sno-Parks.',
                                              f'{fresh}Bring the good wax and low expectations.' if not sun else f'{fresh}Sun, snow and no excuses.'], SNOW_NOTE)
        add(base - 4 + (6 if hi >= 48 else 0), "🏔️", "Snowmobiling", f'Deepest snow should be at {f["best"]}, roughly {hi}".', SNOW_NOTE)
        add(base - 6 + (4 if dry else 0), "🥾", "Snowshoeing", [f'{timing or "Slow, quiet and hard to get wrong."}', "Walking, but with bigger feet."], SNOW_NOTE)
    if f["town"] >= 5 and f["high"] <= 38:
        add(58 + (14 if dry else -20) + (8 if sun else 0), "🛷", "Sledding", ["Find a hill and a kid. The kid is optional.", f'About {f["town"]:.0f}" on the ground in town.'])
    if f["town"] >= 4 and 32 <= f["high"] <= 38 and wet < 60:
        add(60, "⛄", "Building a snowman", ["Sticky snow weather. Carrots are at the store.", "Just warm enough for the snow to pack."])
    # --- spring ---
    if (4, 15) <= md <= (6, 15) and 50 <= f["high"] <= 74 and wet < 60:
        add(68 + (8 if dry else 0), "🍄", "Looking for morels", ["Mild days bring them up. Nobody will tell you where.", "Cool nights, mild days. Look down."], PICK_NOTE)
    if (4, 10) <= md <= (7, 10) and dry and f["high"] >= 50:
        add(66 + (10 if sun else 0), "🌼", "Wildflowers", "Dry and mild. Stay on the trail so there are some next year.")
    # --- summer ---
    if (4, 15) <= md <= (11, 10) and dry and f["town"] == 0 and 48 <= f["high"] < 86:
        where = "Lower trails will be your best bet; it's still snowy up high." if md < (6, 25) else "Dry, with a high near %d°." % f["high"]
        add(72 + (12 if sun else 0), "🥾", "A hike", where)
    if (6, 1) <= md <= (9, 20) and f["high"] >= 86:
        add(74, "🌅", "An early hike", f'High near {f["high"]}°. Be done by lunch, and bring more water than you think.')
        add(80, "🏊", "Finding a swimming hole", ["Hot enough that the cold water sounds like a good idea.", "The water comes off a glacier. You'll notice."], WATER_NOTE)
    if (8, 1) <= md <= (9, 20) and wet < 50:
        add(78 + (6 if sun else 0), "🫐", "Huckleberries", ["Bring a bucket. Eat half on the way home, like everybody.", "Purple fingers are the only receipt you need."], BERRY_NOTE)
    # --- fall ---
    if (9, 15) <= md <= (11, 25) and f["town"] < 1 and 40 <= f["high"] <= 66 and wet < 70:
        add(74, "🍄", "Hunting mushrooms", ["Cool and damp, just how they like it.", "Good mushroom weather. Good luck getting anyone to share a spot."], PICK_NOTE)
    if (10, 1) <= md <= (11, 5) and dry:
        add(70 + (10 if sun else 0), "🍂", "Fall color", "Dry day for a slow drive with the leaves turning.")
    if (9, 1) <= md <= (11, 20) and dry:
        add(60, "🪵", "Stacking firewood", ["Warms you twice. Three times if you stack it wrong.", "Dry day to get ahead of it."])
    # --- any time ---
    if sun and wet < 20:
        add(66, "📷", "Mountain pictures", "Adams should be out for a good part of the day.")
    if dry and 30 <= f["high"] < 86:
        add(52 + (8 if sun else 0), "🚶", "A walk", "Nothing falling, nothing fancy.")
    if f["night_sky"] is not None and f["night_sky"] < 25 and f["night_wet"] < 15:
        add(64, "🔭", "Stargazing", "Skies look clear this evening. Dress warmer than you think." if f["high"] < 60 else "Skies look clear this evening.")
    add(88 if smoke else 45 + (35 if wet >= 60 else 18 if wet >= 40 else 0) + (8 if f["wind"] >= 25 else 0), "📖", "A long book",
        ["Smoky out there. Good day to keep the windows shut and read."] if smoke else
        ["Pick a long one. Then pick a backup.", "The couch has been asking about you.", "Nothing outside that won't keep until tomorrow."], outdoors=False)
    add(40 + (30 if wet >= 60 or smoke else 12 if wet >= 40 else 0), "🍲" if f["high"] < 55 else "🔧", "A pot of soup" if f["high"] < 55 else "Puttering in the shop",
        ["Low and slow, like the clouds.", "Make extra. It's better tomorrow anyway."] if f["high"] < 55 else ["Fix the thing you've been walking past."], outdoors=False)
    return out


def picks(data, today, now=None):
    now = now or datetime.now()
    f = _facts(data, today, now)
    if not f:
        return []
    if f["alerts"]:
        return [{"icon": "📖", "name": "A long book", "line": "There's a weather alert out, so it's a good day to stay close to home.", "note": None, "score": 0, "late": f["late"]},
                {"icon": "🍲" if f["high"] < 55 else "🔧", "name": "Something warm to eat" if f["high"] < 55 else "Indoor chores", "line": "Read the full alert at the top of the page first.", "note": None, "score": 0, "late": f["late"]}]
    ranked = sorted(ideas(f), key=lambda x: -x[0])
    chosen, indoor, snowy = [], 0, 0
    for s, outdoors, icon, name, lines, note in ranked:
        if s < 55 or len(chosen) == 3 or (not outdoors and indoor) or (note == SNOW_NOTE and snowy == 2):
            continue
        snowy += note == SNOW_NOTE
        indoor += not outdoors
        chosen.append({"icon": icon, "name": name, "line": lines[f["day"].toordinal() % len(lines)], "note": note, "score": s, "late": f["late"]})
    if len(chosen) < 2:                    # a gray, nothing sort of day
        have = {c["name"] for c in chosen}
        chosen += [{"icon": i, "name": n, "line": l[f["day"].toordinal() % len(l)], "note": t, "score": s, "late": f["late"]}
                   for s, o, i, n, l, t in ranked if n not in have][:2 - len(chosen)]
    return chosen


def for_script(chosen):
    """One idea for the Floorcast, only when the day really stands out."""
    top = next((c for c in chosen if c["score"] >= 82 and not c["late"]), None)
    return {k: top[k] for k in ("name", "line")} if top else None


CSS = """
.gd{display:grid;gap:8px} .gi{display:flex;align-items:center;gap:12px;background:#eef3f7;border-radius:14px;padding:10px 14px}
.gi .ge{font-size:30px;line-height:1.1} .gi b{display:block;font-size:.98rem} .gi span.gl{font-size:.86rem;color:#5d6d7e;line-height:1.35}
@media (min-width:900px){.gd{grid-template-columns:repeat(3,1fr)}}
html[data-theme="dark"] .gi{background:#223040} html[data-theme="dark"] .gi span.gl{color:#9fb3c4}
@media (prefers-color-scheme:dark){html:not([data-theme="light"]) .gi{background:#223040} html:not([data-theme="light"]) .gi span.gl{color:#9fb3c4}}
"""


def card(chosen):
    if not chosen:
        return ""
    rows = "".join(f'<div class="gi"><span class="ge">{c["icon"]}</span><div><b>{esc(c["name"])}</b>'
                   f'<span class="gl">{esc(c["line"])}</span></div></div>' for c in chosen)
    notes = list(dict.fromkeys(c["note"] for c in chosen if c["note"]))
    title = "Tomorrow's a good day for" if chosen[0]["late"] else "Good day for"
    return (f'<div class="card"><h2>{title}…</h2><div class="gd">{rows}</div>'
            + "".join(f'<p class="note">{esc(n)}</p>' for n in notes) + '</div>')
