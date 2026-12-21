import os, requests, json, math, datetime as dt
H={"User-Agent":"TheValleyFloor (troutlakeweather.com)"}; LAT,LON=45.5170,-121.5960
P=lambda *a: print("DIAG",*a)
def t(n,f):
    try: f()
    except Exception as e: P(n,"ERR",str(e)[:200])
def km(a,b): return round(math.hypot((a-LAT)*111,(b-LON)*78),1)
today=dt.date.today()
def dom():
    for d in ("parkdaleweather.com","parkdaleoptimizedweather.com","upperhoodweather.com","troutlakeweather.com"):
        P("domain",d,requests.get("https://rdap.verisign.com/com/v1/domain/"+d,headers=H,timeout=30).status_code)
def agri():
    for u in ("https://www.usbr.gov/pn-bin/agrimet.pl?cbtt=PARO&interval=daily&format=2&back=60","https://www.usbr.gov/pn-bin/instant.pl?station=PARO&year=2026&month=12&day=20&year=2026&month=12&day=21&pcode=OB&pcode=TU&pcode=WS&pcode=PC",
      f"https://www.usbr.gov/pn-bin/daily.pl?station=PARO&format=csv&year=2026&month=11&day=1&year=2026&month=12&day=21&pcode=MX&pcode=MN&pcode=PP",
      f"https://www.usbr.gov/pn-bin/instant.pl?station=PARO&format=csv&back=6&pcode=OB&pcode=TU&pcode=WS&pcode=WG&pcode=PC"):
        r=requests.get(u,headers=H,timeout=60); P("agri",r.status_code,u[-90:],"|",r.text[:200].replace("\n"," / "),"...",r.text[-500:].replace("\n"," / "))
def nws():
    p=requests.get(f"https://api.weather.gov/points/{LAT},{LON}",headers=H,timeout=60).json()["properties"]; P("nws",p["cwa"],p["gridX"],p["gridY"],p["forecastZone"])
    g=requests.get(p["forecastGridData"],headers=H,timeout=60).json()["properties"]; P("grid elev ft",g["elevation"]["value"]*3.28)
    for f in requests.get(f"https://api.weather.gov/points/{LAT},{LON}/stations",headers=H,timeout=60).json()["features"][:8]:
        c=f["geometry"]["coordinates"]; i=f["properties"]["stationIdentifier"]
        o=requests.get(f"https://api.weather.gov/stations/{i}/observations?limit=3",headers=H,timeout=60).json().get("features",[])
        P("nws stn",i,f["properties"]["name"],round(f["properties"]["elevation"]["value"]*3.28),km(c[1],c[0]),"km",[(x["properties"]["timestamp"][5:16],x["properties"]["temperature"]["value"]) for x in o])
def snotel():
    s=requests.get("https://wcc.sc.egov.usda.gov/awdbRestApi/services/v1/stations?stationTriplets=*:OR:SNTL&activeOnly=true",headers=H,timeout=90).json()
    n=sorted((km(x["latitude"],x["longitude"]),x["stationTriplet"],x["name"],x["elevation"],x["latitude"],x["longitude"]) for x in s)[:7]
    for x in n: P("snotel",x)
    r=requests.get("https://wcc.sc.egov.usda.gov/awdbRestApi/services/v1/data",params={"stationTriplets":",".join(x[1] for x in n[:5]),"elements":"SNWD,WTEQ","duration":"DAILY","beginDate":str(today-dt.timedelta(days=2)),"endDate":str(today)},headers=H,timeout=90).json()
    for x in r: P("sn",x["stationTriplet"],[(e["stationElement"]["elementCode"],[v.get("value") for v in e["values"]]) for e in x["data"]])
def acis():
    r=requests.post("https://data.rcc-acis.org/StnMeta",json={"bbox":"-121.80,45.35,-121.40,45.75","meta":["name","ll","elev","sids","valid_daterange"],"elems":["maxt","snow","snwd"]},timeout=60).json()
    for m in r["meta"]:
        if m.get("ll") and m.get("valid_daterange") and any(m["valid_daterange"]): P("acis",m["name"],m.get("elev"),km(m["ll"][1],m["ll"][0]),"km",[s for s in m["sids"] if s.endswith((" 6"," 2"))],m["valid_daterange"])
def pa():
    r=requests.get("https://api.purpleair.com/v1/sensors",headers={"X-API-Key":os.environ["PURPLEAIR_API_KEY"]},params={"fields":"name,latitude,longitude,altitude,last_seen,pm2.5_cf_1,confidence","location_type":0,"nwlng":-121.75,"nwlat":45.66,"selng":-121.45,"selat":45.40},timeout=60).json()
    P("purpleair",r.get("error") or [(x[r["fields"].index("name")],km(x[r["fields"].index("latitude")],x[r["fields"].index("longitude")])) for x in r["data"]])
for n,f in (("dom",dom),("agri",agri),("nws",nws),("snotel",snotel),("acis",acis),("pa",pa)): t(n,f)
