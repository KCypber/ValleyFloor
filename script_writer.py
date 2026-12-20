"""Claude turns the raw weather data into a presenter's script."""

import json
from datetime import date

import anthropic

import config


def big_day(data):
    """True when there's extra content worth a longer Floorcast."""
    fc = data.get("forecast", {})
    snow = (data.get("snow") or {}).get("forecast") or []
    aq = data.get("aqi") or {}
    return bool(fc.get("alerts")
                or (data.get("on_this_day") or {}).get("record_watch")
                or any((f.get("town_snow_in") or 0) >= 6 for f in snow)
                or any(d.get("worst_aqi", 0) > 100 for d in aq.get("days", [])))


def build_prompt(data, today=None):
    today = today or date.today()
    seconds = config.SCRIPT_SECONDS_BIG_DAY if big_day(data) else config.SCRIPT_SECONDS
    words = int(seconds * 2.5)                     # ~150 spoken words a minute
    return f"""You are writing today's TV weather script for {config.TOWN}, {config.REGION}.
Date: {today:%A, %B %-d, %Y}.
{("Presenter's name: " + config.PRESENTER_NAME + ".") if config.PRESENTER_NAME else "The presenter has no name yet: never introduce them by name or say who is speaking."} Style: {config.PRESENTER_STYLE}

Rules:
- No more than {words} words (about {seconds} seconds). Shorter is fine; never pad. Written to be spoken aloud. No headings, no stage directions, no emoji.
- Open with a greeting and the date, then today, tonight, and a quick look at the next day or two.
- If there are weather alerts, lead with them clearly and calmly, and tell people to follow
  the National Weather Service warnings. Never tell anyone a trip, climb, drive or burn is
  safe; describe the weather and leave the decision to them.
- When the neighbourhood station readings differ from the regional forecast, trust them
  for what is happening right now, and say so in a natural way ("our station on the valley floor is reading...").
- Always include a short "air and smoke" line from "air": is the air mixing well today, and
  is an inversion coming in the next two days? People use this to decide whether to burn
  or be outside. Most homes here heat with woodstoves, so frame it as burning smarter, not
  "don't burn": when an inversion is likely, say so plainly and which day, and suggest
  small hot fires with dry wood (in winter, don't mention yard or slash piles). If there's a best
  window for lighting up, give it. If "live" says there's an inversion right now, mention it.
- Use "aqi" (US Air Quality Index): give today's number and category in one short line.
  If it's above 100 on any day, say which day and give its advice plainly.
- Use "snow": when rain or snow is in the forecast, say where the snow level sits
  ("rain in town, snow above about 3,500 feet") and how much snow is expected in town.
  In winter, add a quick line on the mountain snowpack from the SNOTEL sites (depth,
  new snow, and how it compares with normal). Round elevations to the nearest 500 ft.
- "models" has tomorrow's numbers from several forecast models. If "agree" is false, say
  in one line that the models disagree and give the range (e.g. "anywhere from two to nine
  inches"), so people know it's a tough call. If they agree, you can say confidence is high.
  Don't list every model.
- If "yesterday_check" has results, include one quick, good-humoured line on how
  yesterday's forecast did ("I said thirty-eight, we hit forty-one"). Own the misses.
- If "weekend_edition" is true, this is the Friday weekend Floorcast: cover today, then
  Saturday and Sunday in a bit more detail (snow at the Sno-Parks, the drive up, burning),
  and call it the weekend Floorcast.
- If "on_this_day" is present, close with one short "on this day" note: the record high or
  low for today's date and the year it happened. If "record_watch" has anything, mention it
  earlier as a possible record. Keep it to a sentence or two.
- Spell numbers the way a presenter would say them ("twenty-eight degrees").
- Only use facts in the data below. Never invent readings.

Weather data:
{json.dumps(data, indent=2)}
"""


def write_script(data):
    client = anthropic.Anthropic()                  # reads ANTHROPIC_API_KEY
    msg = client.messages.create(
        model=config.CLAUDE_MODEL,
        max_tokens=4000,
        messages=[{"role": "user", "content": build_prompt(data)}],
    )
    return "".join(b.text for b in msg.content if b.type == "text").strip()
