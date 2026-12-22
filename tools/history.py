"""What past measurements and past forecasts exist for the weights test. Publishes nothing."""
import requests, json
UA = {"User-Agent": "TroutLakeWeather (hello@troutlakeweather.com)"}
P = lambda *a: print("LOOK", *a)
for name, box in (("TL", "-121.70,45.90,-121.40,46.08"), ("PD", "-121.72,45.42,-121.48,45.62")):
    r = requests.get("https://data.rcc-acis.org/StnMeta", params={"bbox": box, "elems": "maxt,mint,snow", "sdate": "2024-01-01", "edate": "2026-12-20", "meta": "name,sids,ll,elev,valid_daterange"}, timeout=60)
    for m in r.json()["meta"]: P(name, m["name"], m["sids"][:2], m["ll"], m.get("elev"), m["valid_daterange"])
for name, la, lo in (("TL", 45.9993, -121.5281), ("PD", 45.517, -121.596)):
    p = requests.get(f"https://api.weather.gov/points/{la},{lo}", headers=UA, timeout=60).json()["properties"]
    z = requests.get(p["forecastZone"], headers=UA, timeout=60).json()["properties"]; P(name, p["cwa"], p["gridX"], p["gridY"], z["id"], z["name"])
for m in ("ecmwf_ifs", "ecmwf_ifs025", "ecmwf_aifs025_single", "gfs_global", "gfs_graphcast025", "gem_seamless", "ncep_hrrr_conus", "ncep_nbm_conus", "icon_seamless", "ukmo_seamless", "meteofrance_seamless", "jma_seamless", "google_weathernext2", "weathernext2"):
    for d in ("2024-02-10", "2024-12-10", "2025-06-10", "2026-02-10", "2026-12-10"):
        r = requests.get("https://previous-runs-api.open-meteo.com/v1/forecast", params={"latitude": 45.9993, "longitude": -121.5281, "models": m, "start_date": d, "end_date": d, "timezone": "America/Los_Angeles", "hourly": "temperature_2m_previous_day1,temperature_2m_previous_day2,snowfall_previous_day1,snowfall_previous_day2"}, timeout=60)
        if not r.ok: P(m, d, r.status_code, r.text[:120]); break
        h = r.json()["hourly"]; P(m, d, *[sum(v is not None for v in h[k]) for k in h if k != "time"])
r = requests.get("https://www.usbr.gov/pn-bin/daily.pl?station=PARO&format=csv&year=2024&month=2&day=1&year=2024&month=2&day=5&pcode=MX&pcode=MN", timeout=60); P("usbr", r.status_code, r.text[:300].replace("\n", " / "))
