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

## Next
1. **PurpleAir** (tomorrow): real AQI from the sensors nearest Trout Lake, with the EPA
   wood-smoke correction. Kevin to create a free PurpleAir developer account and a "read"
   key; add it as the repository secret `PURPLEAIR_API_KEY`. Keep the modelled AQI as the
   backup and for the 3-day outlook.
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
