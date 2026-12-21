# The Valley Floor: roadmap

A free community weather site for Trout Lake, WA (and Klickitat County), with an AI
presenter ("Skye") delivering a daily "Floorcast". Domain to use: troutlakeweather.com.

## Live now
- Daily forecast from the National Weather Service, written up by Claude as Skye's script
  (capped at 60 seconds, up to 90 on big days: alerts, records, 6"+ snow, AQI over 100)
- Collage layout on computers (big "today" window top-left), stacked on phones
- Mount Adams picture with the day's snow painted down to the snow level; elevation lines;
  SNOTEL sites (Surprise Lakes, Potato Hill); Sno-Parks (Flattop, Atkisson, Pineside,
  Snow King, Smith Butte) with snow / rain / mix for each
- Air quality: AQI (modelled, CAMS via Open-Meteo), "Will smoke clear?" inversion outlook,
  woodstove-friendly burning tips
- Zoomed GOES-West satellite loop around Trout Lake, refreshed every 20 minutes
- Records from NOAA's Mount Adams Ranger Station, "on this day", records page
- "How'd we do?" scorecard: yesterday's forecast vs what was measured (logged every day)
- Terms of use and an always-visible safety notice

- PurpleAir: measured AQI from the sensors nearest Trout Lake (EPA wood-smoke correction),
  model AQI as backup and for the 3-day outlook
- Forecast models compared every day (NWS, European ECMWF, American GFS, Canadian GEM,
  high-res HRRR), logged to docs/model_log.json and scored against the ranger station's
  measurements; "Tomorrow by model" card with an average-miss ranking

## Next
1. **Google's model** (WeatherNext via the Google Maps Weather API): needs a Google Cloud
   key; add as a sixth model in models.py.
2. **Valley correction** (after a few weeks of logged forecasts vs actuals): post-process
   the forecast with local data, e.g. "lows run 4° too warm on clear, calm nights".
   Keeps learning through the seasons.
3. **Local readings**: a friend's Weather Underground key (`WU_API_KEY` + station IDs in
   `config.py`), and later Kevin's own station and webcam with a view of Adams.

## When ready
- **Video**: pick a presenter in HeyGen (desktop site, not the phone app), add
  `HEYGEN_API_KEY`, delete the `NO_VIDEO` variable. Background idea: today's Mount Adams
  picture or satellite behind Skye.
- **Custom domain**: buy troutlakeweather.com (e.g. Porkbun) and point it at GitHub Pages.
- Operator name and contact email in `config.py` for the terms page.

## Ideas parked for later
- What to wear (jacket / layers / muck boots)
- Community weather reports ("6 inches at my place"), auto-screened
- Local webcam grid (invite-only; mtadams.tv owner is open to contact)
- Second forecast blend (Open-Meteo models, Google's Weather API) and the Portland
  forecasters' discussion in Skye's script
- Wind in town vs up on the mountain; satellite fog product for inversions
- Permits sold at Trout Lake Grocery line on the Sno-Parks strip

## Pinned for later
- **"How we stack up" comparison.** Score our forecast against the other services by name
  (Weather Service, Google, etc.). Wait until the valley correction is running and there is about
  a month of scores. Only publish it if we are winning; otherwise keep tuning.
- **Install as an app (PWA).** Add app icons, a manifest file and an offline service worker so
  people can add The Valley Floor to their home screen.
- **Valley correction, first test (Dec 21, 2026).** Day-ahead model forecasts vs the neighbor's
  station, 50 days (Nov 1 to Dec 20): overnight lows run 3 to 5 degrees too warm in ECMWF, GFS,
  GEM and HRRR; the NBM is nearly unbiased. Correcting each model from its previous 30 days cut the
  average miss on lows from 3.2 to 2.1 degrees (36 days tested). Highs did not improve. So: correct
  lows only, and consider adding the NBM.
- **UW WRF.** Regional high-resolution model suggested by the neighbor. The public pages are maps,
  not numbers; ask the department about point data for Trout Lake.
- **Stricter test of the low correction (Dec 21).** Using only true overnight lows: the NBM alone
  missed by 2.2, our gentle blend 2.3, the other models 3.5. The weather service's own forecast
  can't be tested on past days, so docs/model_log.json ("low_duel") now scores ours against it
  every night. Revisit after about 30 nights: keep ours only if it wins. Consider the NBM alone.

## Parkdale Weather (separate site, separate repo)
Free for now, possibly with a voluntary "support" button. No "free" or "no ads" wording.
Data found Dec 21, 2026:
- Town station: AgriMet PARO (1,480 ft, about 2 miles from town), every 15 minutes: temperature,
  humidity, wind, gusts, rain. CSV: usbr.gov/pn-bin/instant.pl and daily.pl (MX, MN, PP).
  Backups: DEFO (Dee Flat), MMRO3 (Middle Mountain).
- Snow: SNOTEL 712 Red Hill 4,410 ft; 504 Greenpoint 3,320 ft; 651 Mt Hood Test Site 5,380 ft.
- Air: PurpleAir at Parkdale Elementary, 0.6 km from town.
- Records: NOAA co-op stations 356464 (1912-69), 356468 (1969-81), 356466 (1981-2013).
- No live measured snow in town yet: a neighbor or CoCoRaHS volunteer would fill that.
