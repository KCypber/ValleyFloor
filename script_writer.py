"""Claude turns the raw weather data into a presenter's script."""

import json
from datetime import date

import anthropic

import config


def build_prompt(data, today=None):
    today = today or date.today()
    words = int(config.SCRIPT_SECONDS * 2.5)       # ~150 spoken words a minute
    return f"""You are writing today's TV weather script for {config.TOWN}, {config.REGION}.
Date: {today:%A, %B %-d, %Y}.
Presenter: {config.PRESENTER_NAME}. Style: {config.PRESENTER_STYLE}

Rules:
- About {words} words, written to be spoken aloud. No headings, no stage directions, no emoji.
- Open with a greeting and the date, then today, tonight, and a quick look at the next day or two.
- If there are weather alerts, lead with them clearly and calmly, and tell people to follow
  the National Weather Service warnings. Never tell anyone a trip, climb, drive or burn is
  safe; describe the weather and leave the decision to them.
- When the neighbourhood station readings differ from the regional forecast, trust them
  for what is happening right now, and say so in a natural way ("our station on the valley floor is reading...").
- Always include a short "air and smoke" line from "air": is the air mixing well today, and
  is an inversion coming in the next two days? People use this to decide whether to burn
  or be outside. If an inversion is likely, say so plainly and say which day. If there's a
  best window for burning, give it. If "live" says there's an inversion right now, mention it.
- Use "snow": when rain or snow is in the forecast, say where the snow level sits
  ("rain in town, snow above about 3,500 feet") and how much snow is expected in town.
  In winter, add a quick line on the mountain snowpack from the SNOTEL sites (depth,
  new snow, and how it compares with normal). Round elevations to the nearest 500 ft.
- If "yesterday_check" has results, include one quick, good-humoured line on how
  yesterday's forecast did ("I said thirty-eight, we hit forty-one"). Own the misses.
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
        max_tokens=1000,
        messages=[{"role": "user", "content": build_prompt(data)}],
    )
        return "".join(b.text for b in msg.content if b.type == "text").strip()
