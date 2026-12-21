import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from datetime import datetime, date, timedelta
from zoneinfo import ZoneInfo
import requests, config
H={"User-Agent":config.USER_AGENT}
Z=ZoneInfo("America/Los_Angeles")
r=requests.get("https://api.weather.gov/stations/C4887",headers=H,timeout=60).json()
print("DIAG meta", r["properties"].get("name"), r["properties"].get("elevation"), r["geometry"])
start=(datetime.now(Z)-timedelta(days=7)).isoformat(timespec="seconds")
r=requests.get("https://api.weather.gov/stations/C4887/observations",headers=H,params={"start":start,"limit":500},timeout=60)
print("DIAG status",r.status_code, r.headers.get("access-control-allow-origin"))
fs=r.json().get("features",[])
print("DIAG n",len(fs))
if fs: print("DIAG sample",{k:v for k,v in fs[0]["properties"].items() if k not in("station",)})
days={}
for f in fs:
    p=f["properties"]; t=datetime.fromisoformat(p["timestamp"]).astimezone(Z); v=p["temperature"]["value"]
    days.setdefault(t.date().isoformat(),[]).append((t.strftime("%H:%M"),v,p["temperature"].get("qualityControl"),p["windSpeed"]["value"]))
for d,x in sorted(days.items()):
    vs=[a[1] for a in x if a[1] is not None]
    print("DIAG day",d,"n",len(x),"temps",len(vs),"max/min F",(round(max(vs)*1.8+32),round(min(vs)*1.8+32)) if vs else None, x[0],x[-1], {a[2] for a in x}, "maxwind",max([a[3] or 0 for a in x]))
r=requests.post("https://data.rcc-acis.org/StnData", json={"sid":config.RECORDS_STATION_ID,"sdate":(date.today()-timedelta(days=12)).isoformat(),"edate":date.today().isoformat(),"elems":["maxt","mint","pcpn","snow","snwd"],"meta":["name"]},timeout=60).json()
print("DIAG acis",r["data"])
o=requests.get("https://archive-api.open-meteo.com/v1/archive",params={"latitude":config.LAT,"longitude":config.LON,"start_date":(date.today()-timedelta(days=7)).isoformat(),"end_date":date.today().isoformat(),"daily":"temperature_2m_max,temperature_2m_min","temperature_unit":"fahrenheit","timezone":"America/Los_Angeles"},timeout=60).json()
print("DIAG reanalysis",o.get("daily"))
