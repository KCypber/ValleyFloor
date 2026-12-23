"""The About page: what The Valley Floor is, why it exists, and how it works."""
from html import escape as esc

import config
import terms


def page():
    name, town = esc(config.SITE_NAME), esc(config.TOWN)
    op = esc(config.OPERATOR_NAME)
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>About · {name}</title>
<link rel="canonical" href="https://troutlakeweather.com/about.html">
<meta name="description" content="{name} is a free community weather site for {town}, Washington: a daily forecast, snow levels on Mount Adams, air quality and a short video Floorcast.">
<style>
 body{{font-family:system-ui,sans-serif;max-width:820px;margin:0 auto;padding:1rem 1rem 3rem;
      color:#1c2833;line-height:1.6;background:#eef2f5}}
 main{{background:#fff;border-radius:18px;padding:1.4rem 1.6rem;box-shadow:0 2px 6px #0001}}
 h1{{margin:.2rem 0 .4rem;font-size:2rem}} h2{{font-size:1.2rem;margin:2rem 0 .4rem}}
 a{{color:#2e86c1}} .lead{{font-size:1.15rem;color:#34495e}}
 .grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px;margin-top:.8rem}}
 .tile{{background:#f4f8fb;border-radius:14px;padding:14px 16px}}
 .tile .big{{font-size:30px}} .tile b{{display:block;margin:.2rem 0}}
 .tile small{{color:#5d6d7e;font-size:.9rem;line-height:1.45;display:block}}
 .steps{{counter-reset:s;list-style:none;padding:0}}
 .steps li{{counter-increment:s;position:relative;padding:.2rem 0 .6rem 2.6rem}}
 .steps li:before{{content:counter(s);position:absolute;left:0;top:.15rem;width:1.9rem;height:1.9rem;
   border-radius:50%;background:#2e86c1;color:#fff;font-weight:700;text-align:center;line-height:1.9rem}}
 .src li{{margin:.2rem 0}} small{{color:#5d6d7e}}
{terms.NOTICE_CSS}
</style></head><body>
<p><a href="index.html">← Back to today's forecast</a></p>
<main>
<h1>About {name}</h1>
<p class="lead">A free weather site for {town} and the valley below Mount Adams. It's made by a
neighbor, for neighbors.</p>

<h2>Why it exists</h2>
<p>{town} sits on a valley floor at about {config.TOWN_ELEVATION_FT:,} feet, tucked under a
12,000-foot volcano. Weather here doesn't behave like the weather in Hood River or White
Salmon. Cold air pools on the valley floor on clear nights. Woodsmoke gets trapped under
inversions. Snow can be falling at the house and raining at the river. The big national
apps lump us in with the whole Gorge and get those details wrong.</p>
<p>We wanted one page that answers the questions people here actually ask. Will it snow
at my place or just up the mountain? Is it a good day to light the woodstove? Is there
snow at the Sno-Parks? How cold will it get tonight?</p>

<h2>What you'll find here</h2>
<div class="grid">
 <div class="tile"><div class="big">🎬</div><b>The Floorcast</b><small>A short video
 forecast on Mondays and Wednesdays, plus a weekend edition on Fridays. A written forecast
 goes up every day.</small></div>
 <div class="tile"><div class="big">🌤️</div><b>Next 5 days</b><small>Highs, lows, sky and
 the chance of rain or snow at a glance.</small></div>
 <div class="tile"><div class="big">🏔️</div><b>Snow on Mount Adams</b><small>Where the
 snow line sits today and tomorrow, with readings from the mountain snow sensors and
 estimated depth at the local Sno-Parks.</small></div>
 <div class="tile"><div class="big">🛰️</div><b>Satellite loop</b><small>An infrared loop
 that shows storms heading our way, day and night.</small></div>
 <div class="tile"><div class="big">🌫️</div><b>Air quality and burning</b><small>Measured
 air quality from nearby sensors, whether smoke will clear, and the best time of day to
 burn.</small></div>
 <div class="tile"><div class="big">✅</div><b>How'd we do?</b><small>Each day we check
 yesterday's forecast against what really happened, and we post the result even when we
 miss.</small></div>
</div>

<h2>How it works</h2>
<ol class="steps">
 <li>Every morning, we gather the forecast from six major forecast models.</li>
 <li>We compare them. When they agree, you can trust the forecast more. When they don't,
 we tell you so and give you the range.</li>
 <li>We add local readings: mountain snow sensors, neighborhood air quality sensors, and
 the weather records kept at the Mount Adams Ranger Station since the early 1900s.</li>
 <li>Every forecast is checked against what actually happened on the ground. We learn which ones get
 the valley right, and adjust our prediction models accordingly.</li>
 <li>An AI writes the script from all of that, and an AI presenter reads it for the video.
 A person built the system and keeps an eye on it, but the daily forecast itself is
 automated.</li>
</ol>

<h2>Who's behind it</h2>
<p>{name} is run by {op} as a community project. It's free, there are no ads, and we don't
collect or sell personal data. We count visits with GoatCounter, which doesn't use cookies. It isn't a business, and it isn't connected to the National
Weather Service or any government agency.</p>

<h2>Please use it wisely</h2>
<p>This site gives estimates, and estimates can be wrong. For warnings, travel and
backcountry decisions, always check the official sources linked at the bottom of every
page. See the <a href="terms.html">terms of use</a> for the details.</p>

<h2>Where the data comes from</h2>
<ul class="src">
 <li>Forecasts and alerts: <a href="https://www.weather.gov/pqr/">National Weather Service</a></li>
 <li>Forecast models: <a href="https://open-meteo.com">Open-Meteo</a> (ECMWF, GFS, HRRR, NBM, GEM, ICON, UK Met Office) and Google Weather</li>
 <li>Mountain snow sensors: <a href="https://www.nrcs.usda.gov/wps/portal/wcc/home/">USDA SNOTEL</a></li>
 <li>Weather records: <a href="https://www.ncei.noaa.gov">NOAA NCEI</a>, Mount Adams Ranger Station</li>
 <li>Trout Lake temperature, barometer and measured snow: a neighbor's weather station, used with permission</li>
 <li>Backup snow measurements in town: Mount Adams Ranger Station and a <a href="https://www.cocorahs.org">CoCoRaHS</a> volunteer, by way of NOAA</li>
 <li>Air quality: <a href="https://www2.purpleair.com">PurpleAir</a> sensors (EPA-corrected) and Copernicus CAMS</li>
 <li>Satellite: <a href="https://www.star.nesdis.noaa.gov/GOES/">NOAA GOES-West</a> and <a href="https://worldview.earthdata.nasa.gov">NASA</a></li>
</ul>
</main>
{terms.notice()}
</body></html>"""
