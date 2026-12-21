"""One-off check of data sources: measured temps/snow for town, and distinct model ids."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from datetime import date, timedelta
import requests, config
today = date.today()
def t(name, f):
    try: print("DIAG", name, f())
    except Exception as e: print("DIAG", name, "ERR", str(e)[:200])
def ncei():
    r = requests.get("https://www.ncei.noaa.gov/access/services/data/v1", params={"dataset":"daily-summaries","stations":config.RECORDS_STATION_ID,"dataTypes":"TMAX,TMIN,PRCP,SNOW,SNWD","startDate":(today-timedelta(days=40)).isoformat(),"endDate":today.isoformat(),"units":"standard","format":"json"},timeout=60).json()
    return len(r), r[-4:]
def acis(sid):
    r = requests.post("https://data.rcc-acis.org/StnData", json={"sid":sid,"sdate":(today-timedelta(days=12)).isoformat(),"edate":today.isoformat(),"elems":["maxt","mint","pcpn","snow","snwd"],"meta":["name","ll","elev"]},timeout=60)
    return r.text[:1200]
def near():
    r = requests.post("https://data.rcc-acis.org/MultiStnData", json={"bbox":"-121.85,45.70,-121.15,46.25","sdate":(today-timedelta(days=3)).isoformat(),"edate":today.isoformat(),"elems":["maxt","mint","snow","snwd"],"meta":["name","ll","elev","sids"]},timeout=60).json()
    return "\n".join("DIAG   "+str((x["meta"].get("name"),x["meta"].get("elev"),x["meta"].get("ll"),x["meta"].get("sids",[None])[0],x["data"])) for x in r["data"] if any(v!="M" for d in x["data"] for v in d[:2]))
def nws():
    p=requests.get(f"https://api.weather.gov/points/{config.LAT},{config.LON}/stations",headers={"User-Agent":config.USER_AGENT},timeout=60).json()
    return [(f["properties"]["stationIdentifier"],f["properties"]["name"],f["geometry"]["coordinates"]) for f in p["features"][:12]]
def model(m):
    r=requests.get("https://api.open-meteo.com/v1/forecast",params={"latitude":config.LAT,"longitude":config.LON,"models":m,"daily":"temperature_2m_max,temperature_2m_min,snowfall_sum","temperature_unit":"fahrenheit","timezone":"America/Los_Angeles","forecast_days":3},timeout=45)
    return r.status_code, r.json().get("daily", r.text[:150])
t("ncei", ncei); t("acis", lambda: acis(config.RECORDS_STATION_ID)); t("acis near", near); t("nws stations", nws)
for m in ("gfs_seamless","gfs_global","gfs025","ncep_gfs_global","ncep_gfs013","ncep_hrrr_conus","gfs_hrrr","gem_seamless","ecmwf_ifs"): t(m, lambda: model(m))
