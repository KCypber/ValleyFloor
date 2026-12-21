import requests, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from collections import defaultdict
import neighbour
from datetime import date
obs=neighbour.daily(); obs.pop(date.today(),None); obs={d.isoformat():v for d,v in obs.items()}
F={}
for m in ("ecmwf_ifs","gfs_global","gem_seamless","ncep_hrrr_conus","ncep_nbm_conus"):
    h=requests.get("https://previous-runs-api.open-meteo.com/v1/forecast",params={"latitude":45.9993,"longitude":-121.5281,"hourly":"temperature_2m_previous_day1","models":m,"temperature_unit":"fahrenheit","timezone":"America/Los_Angeles","past_days":60,"forecast_days":1},timeout=90).json()["hourly"]
    k=[x for x in h if x!="time"][0]; d=defaultdict(list)
    for t,v in zip(h["time"],h[k]):
        if v is not None: d[t[:10]].append(v)
    F[m]={x:(max(v),min(v)) for x,v in d.items() if len(v)>=23}
days=sorted(x for x in obs if x!="2026-12-21" and all(x in f for f in F.values()))
mae=lambda e: round(sum(map(abs,e))/len(e),2)
for name,ix,key in (("HIGH",0,"high"),("LOW",1,"low")):
    # honest test: each day is corrected using only the days before it (after 14 days of history)
    raw,cor=[],[]; single={m:[] for m in F}; within=0
    for i,x in enumerate(days):
        if i<14: continue
        past=days[max(0,i-30):i]
        bias={m:sum(F[m][p][ix]-obs[p][key] for p in past)/len(past) for m in F}
        r=sum(F[m][x][ix] for m in F)/len(F)-obs[x][key]; c=sum(F[m][x][ix]-bias[m] for m in F)/len(F)-obs[x][key]
        raw.append(r); cor.append(c)
        for m in F: single[m].append(F[m][x][ix]-obs[x][key])
    print("DIAG",name,"days tested",len(raw),"plain average miss",mae(raw),"corrected blend miss",mae(cor),{m:mae(e) for m,e in single.items()},"within3 raw",sum(abs(e)<=3 for e in raw),"cor",sum(abs(e)<=3 for e in cor))
r=requests.get("https://a.atmos.washington.edu/wrfrt/gfsinit.html",headers={"User-Agent":"TheValleyFloor (troutlakeweather.com)"},timeout=60); print("DIAG UW"," ".join(r.text.split()))
