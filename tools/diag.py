import requests, re, sys
from collections import defaultdict
H={"User-Agent":"TheValleyFloor (troutlakeweather.com)"}
def month(p,ym):
    out={}
    for l in requests.get("https://deardenweather.com/"+p,headers=H,timeout=60).text.splitlines():
        m=re.match(r"\s*(\d{1,2})\s+(-?[\d.]+)\s+(-?[\d.]+)\s+\S+\s+(-?[\d.]+)\s",l)
        if m: out[f"{ym}-{int(m[1]):02d}"]=(float(m[3]),float(m[4]))
    return out
obs={**month("NOAAPRMO.TXT","2026-11"),**month("NOAAMO.TXT","2026-12")}
obs.pop("2026-12-21",None); print("DIAG days",len(obs))
def stats(e):
    n=len(e)
    if not n: return "none"
    b=sum(e)/n; mae=sum(map(abs,e))/n
    # leave-one-out corrected
    c=sum(abs(x-(sum(e)-x)/(n-1)) for x in e)/n
    return f"n={n} bias={b:+.1f} miss={mae:.1f} miss_after_simple_correction={c:.1f}"
for m in ("ecmwf_ifs","ecmwf_ifs025","gfs_global","gem_seamless","ncep_hrrr_conus","ncep_nbm_conus"):
    r=requests.get("https://previous-runs-api.open-meteo.com/v1/forecast",params={"latitude":45.9993,"longitude":-121.5281,"hourly":"temperature_2m_previous_day1","models":m,"temperature_unit":"fahrenheit","timezone":"America/Los_Angeles","past_days":60,"forecast_days":1},timeout=90)
    if r.status_code!=200: print("DIAG",m,r.status_code,r.text[:200]); continue
    h=r.json()["hourly"]; k=[x for x in h if x!="time"][0]
    d=defaultdict(list)
    for t,v in zip(h["time"],h[k]):
        if v is not None: d[t[:10]].append(v)
    hi=[max(d[x])-obs[x][0] for x in obs if len(d.get(x,[]))>=23]; lo=[min(d[x])-obs[x][1] for x in obs if len(d.get(x,[]))>=23]
    print("DIAG",m,"HIGH",stats(hi)); print("DIAG",m,"LOW ",stats(lo))
for u in ("https://a.atmos.washington.edu/wrfrt/gfsinit.html","https://a.atmos.washington.edu/robots.txt","https://a.atmos.washington.edu/wrfrt/data/"):
    r=requests.get(u,headers=H,timeout=60); print("DIAG UW",u,r.status_code,len(r.text)); 
    if "robots" in u: print("DIAG",r.text[:600].replace("\n"," / "))
    else: print("DIAG links",sorted(set(re.findall(r'(?:href|src)="?([^"\s>]+)',r.text,re.I)))[:120])
