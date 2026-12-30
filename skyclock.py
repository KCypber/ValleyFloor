"""Sunrise, sunset, moonrise, moonset and moon phase for Trout Lake, worked out with the ephem library.
Times are for a flat horizon, so the sun really drops behind the hills a bit sooner."""
from datetime import datetime, timedelta, timezone

import ephem

import config
from air import TZ

PHASES = [(0.02, "🌑", "New moon"), (0.23, "🌒", "Waxing crescent"), (0.27, "🌓", "First quarter"), (0.48, "🌔", "Waxing gibbous"),
          (0.52, "🌕", "Full moon"), (0.73, "🌖", "Waning gibbous"), (0.77, "🌗", "Last quarter"), (0.98, "🌘", "Waning crescent"), (1.01, "🌑", "New moon")]


def _local(e):
    return e.datetime().replace(tzinfo=timezone.utc).astimezone(TZ)


def _utc(t):
    return ephem.Date(t.astimezone(timezone.utc).replace(tzinfo=None))


def _observer(t):
    o = ephem.Observer()
    o.lat, o.lon, o.pressure, o.horizon, o.date = str(config.LAT), str(config.LON), 0, "-0:34", _utc(t)
    return o


def _event(day, body, which):
    """A rising or setting on that local day, or the next one (the moon skips a day about once a month)."""
    t = datetime(day.year, day.month, day.day, tzinfo=TZ)
    o = _observer(t)
    x = _local(getattr(o, f"next_{which}")(body))
    return x


def sun(day):
    return _event(day, ephem.Sun(), "rising"), _event(day, ephem.Sun(), "setting")


def facts(day):
    rise, down = sun(day)
    eve = datetime(day.year, day.month, day.day, 21, tzinfo=TZ)
    a, b = ephem.previous_new_moon(_utc(eve)), ephem.next_new_moon(_utc(eve))
    age = (_utc(eve) - a) / (b - a)
    icon, name = next((i, n) for top, i, n in PHASES if age < top)
    m = ephem.Moon(_observer(eve))
    full = _local(ephem.next_full_moon(_utc(datetime(day.year, day.month, day.day, tzinfo=TZ))))
    y0, y1 = sun(day - timedelta(days=1))
    return {"sunrise": rise, "sunset": down, "daylight": down - rise, "change": (down - rise) - (y1 - y0),
            "moonrise": _event(day, ephem.Moon(), "rising"), "moonset": _event(day, ephem.Moon(), "setting"),
            "icon": icon, "phase": name, "lit": round(m.phase), "full": full}


CSS = """
.sk{display:grid;grid-template-columns:1fr 1fr;gap:10px} .sk>div{background:#eef3f7;border-radius:14px;padding:12px 14px}
.sk .st{display:flex;align-items:center;gap:8px;font-weight:700;font-size:.95rem;margin-bottom:6px;line-height:1.2} .sk .st span{font-size:26px;line-height:1}
.sk p{margin:0;display:flex;justify-content:space-between;gap:8px;font-size:.88rem;line-height:1.6} .sk p b{white-space:nowrap}
.sk small{display:block;margin-top:4px;font-size:.76rem;color:#5d6d7e;line-height:1.35}
html[data-theme="dark"] .sk>div{background:#223040} html[data-theme="dark"] .sk small{color:#9fb3c4}
@media (prefers-color-scheme:dark){html:not([data-theme="light"]) .sk>div{background:#223040} html:not([data-theme="light"]) .sk small{color:#9fb3c4}}
"""


def card(day):
    f = facts(day)
    at = lambda t: f"{t:%-I:%M %p}" + ("" if t.date() == day else f" {t:%a}")
    mins = int(f["daylight"].total_seconds() // 60)
    ch = round(f["change"].total_seconds() / 60)
    trend = f"{abs(ch)} min {'longer' if ch > 0 else 'shorter'} than yesterday" if ch else "about the same as yesterday"
    days = (f["full"].date() - day).days
    full = "Full moon tonight" if days == 0 else f'Next full moon {f["full"]:%a, %b %-d}'
    moon = sorted([("Moonrise", f["moonrise"]), ("Moonset", f["moonset"])], key=lambda x: x[1])
    return (f'<div class="card"><h2>Sun &amp; moon</h2><div class="sk"><div><div class="st"><span>☀️</span>{mins // 60} h {mins % 60} min of daylight</div>'
            f'<p>Sunrise <b>{at(f["sunrise"])}</b></p><p>Sunset <b>{at(f["sunset"])}</b></p><small>{trend.capitalize()}</small></div>'
            f'<div><div class="st"><span>{f["icon"]}</span>{f["phase"]}, {f["lit"]}% lit</div>'
            + "".join(f"<p>{n} <b>{at(t)}</b></p>" for n, t in moon) + f"<small>{full}</small></div></div></div>")
