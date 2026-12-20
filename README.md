# The Valley Floor

A daily local weather forecast for Trout Lake, WA, read by an AI presenter (the daily video is the "Floorcast").

The home page is built to be glanced at, not read. On a computer it's a collage: one big window top-left (today and the Floorcast), with smaller windows around it. On a phone the windows stack. a big temperature and icon, the Floorcast
video, Mount Adams with today's snow level drawn on it, colour-coded burning-and-air tiles,
quick ticks for how yesterday's forecast did, and one bar comparing today with the records.
All the tables and full text are folded under "More detail".

**The Mount Adams picture:** the snow-level graphic uses the illustration in `assets/adams.jpg`,
with its outline traced in `assets/adams.json` so each day's snow is painted onto the mountain
only. Set `MOUNTAIN_PHOTO = ""` in `config.py` to use the simple drawn mountain instead.

**Older note, for a different photo:** To use a real photo,
put it in `docs/` (e.g. `docs/adams.jpg`), set `MOUNTAIN_PHOTO = "adams.jpg"` in `config.py`,
and set `PHOTO_TOP_FT` / `PHOTO_BOTTOM_FT` to the elevations at the top and bottom edges of
the photo. The elevation lines, snow level and labels are then drawn over it.

Every morning it:
1. pulls the National Weather Service forecast for Trout Lake, plus readings from neighbours' backyard stations,
2. has Claude write a 60–90 second script in the presenter's voice,
3. has HeyGen turn the script into a video,
4. publishes it all to a free web page.

It also keeps **Trout Lake's weather records**, from NOAA's long-running station at the
Mount Adams Ranger Station in town (station USC00455659). The site shows:
- **On this day**: today's typical high and low, record high and low, and most rain and snow, each with the year.
- **Record watch**: a banner when the forecast comes within 2° of a record.
- **All-time records**: hottest, coldest, snowiest and wettest days, with dates.
- **A records page** with every day of the year.
The presenter also closes each forecast with a quick "on this day" note.
It also gives an **air and smoke outlook** for today and the next two days: is the air
mixing well, or is an inversion going to trap smoke in the valley? It uses the weather
service's mixing height and transport wind (the numbers fire crews use for smoke), and
gives the best window for burning. The cut-offs in `config.py` are starting values to
tune. Set `VALLEY_STATION` and `HILLSIDE_STATION` to two neighbourhood stations to spot
an inversion live (the hill being warmer than the valley).

**Air quality (AQI)**: a big colour-coded US AQI number for right now, plus the worst hour of
each of the next three days, with the EPA's plain advice. It comes free from Open-Meteo's
air quality service (the CAMS model; free for non-commercial use, no key). It's a model
estimate, not a monitor in town, so the page says so and links to AirNow for measured readings.

**Sno-Parks**: Flattop, Atkisson, Pineside, Snow King and Smith Butte are marked on the
Mount Adams picture at their elevations, and a strip underneath says whether each one gets
snow, rain or a mix today if it's falling, with the Sno-Park permit reminder. Edit the list
in `SNO_PARKS` in `config.py`.

**Snow level and SNOTEL**: the page shows where rain turns to snow today and tomorrow
(from the weather service), plus a "right now" estimate worked out from the temperature in
town and at the mountain snow sites. It also lists each SNOTEL site on Adams (Surprise Lakes
and Potato Hill to start) with snow depth, new snow, 7-day change, snowpack versus normal
and temperature. SNOTEL data is free from the USDA, no key needed. Add more sites in
`SNOTEL_STATIONS` in `config.py`.

**How'd we do?**: each morning the page puts yesterday's forecast high, low and snow
next to what was actually measured (neighbourhood stations if set up, otherwise NOAA's
Mount Adams Ranger Station), marks each one "Nailed it", "Close" or "Missed by…", and
keeps a running average of how far off the temperatures have been. Skye owns up to the
misses on air. It needs two days of running before the first full check appears.

Records are downloaded free from NOAA (no key) and refreshed once a week.

## Terms of use and safety notice
Every page carries a short, always-visible notice: estimates only, not an official forecast,
check the National Weather Service, call 911 in an emergency. It links to a full
**Terms of use** page (`terms.py`). Before going live, set `OPERATOR_NAME` and
`CONTACT_EMAIL` in `config.py`. The terms are a plain-language starting point, not legal
advice, so have a lawyer look them over.

## Setup (about 30 minutes)

1. **Make a GitHub account** and a new repository called `trout-lake-weather`. Upload all these files, keeping the `.github` folder.
2. **Get the keys** and add each one under the repository's *Settings → Secrets and variables → Actions → New repository secret*:
   - `ANTHROPIC_API_KEY` from console.anthropic.com (writes the script; a few cents a day).
   - `HEYGEN_API_KEY` from HeyGen's API page (makes the video; pay as you go, roughly $1–4 a minute of video).
   - `WU_API_KEY` *(optional)*: a Weather Underground key, which anyone who owns a station on Weather Underground can get for free.
3. **Choose the presenter.** In HeyGen, pick a stock avatar and voice, then paste their IDs into `config.py` (`HEYGEN_AVATAR_ID`, `HEYGEN_VOICE_ID`). Change the name and personality there too.
4. **Edit `config.py`**: put your email in `USER_AGENT` (the weather service asks for it), and add neighbours' station IDs to `WU_STATION_IDS` once they've said yes.
5. **Turn on the web page**: *Settings → Pages → Source: GitHub Actions*.
6. **Test it**: *Actions → Daily Trout Lake forecast → Run workflow*.

### Test cheaply first
Add a repository *variable* (not secret) `NO_VIDEO` = `true`. The daily run then writes and publishes the script only, which costs pennies. Read a week of scripts, tune the personality in `config.py`, then delete the variable to switch the video on.

On your own computer:
```
pip install -r requirements.txt
export ANTHROPIC_API_KEY=...
python main.py --sample --no-video   # sample weather, script only
python main.py --no-video            # live weather, script only
```

## Running costs
- GitHub hosting and the daily job: free.
- Script: a few cents a day.
- Video: depends on HeyGen's engine. A 75-second forecast is roughly $1.25–$5 a day. To save money, run on fewer days by changing the `cron` line in `.github/workflows/daily-forecast.yml`, e.g. `0 12 * * 1,3,5` for Monday, Wednesday and Friday.

## Notes
- Only today's video goes on the page. Past days show the written forecast, which keeps hosting free.
- Posting to YouTube or Facebook automatically can be added later. Both need a one-time account authorisation.
- The scheduled job runs at 12:00 UTC (4am Pacific in winter, 5am in summer).
