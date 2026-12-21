import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
import valley, neighbour, weather, scorecard, models, webpage
today=datetime.now(ZoneInfo("America/Los_Angeles")).date()
meas=neighbour.morning_lows(); past=valley.past_lows(range(1,6))
print("DRY mornings", len(meas))
for lead in range(1,6):
    raw,cor,nbm,ncor=[],[],[],[]
    for d in sorted(meas):
        now={m:{d:past[m][lead][d]} for m in past if d in past[m].get(lead,{})}
        v=valley.blend(now,past,meas,d,lead,d-timedelta(days=lead-1))
        if v is None: continue
        raw.append(sum(x[d] for x in now.values())/len(now)-meas[d]); cor.append(v-meas[d])
        if "ncep_nbm_conus" in now: nbm.append(now["ncep_nbm_conus"][d]-meas[d])
    a=lambda e: round(sum(map(abs,e))/len(e),2) if e else None
    print("DRY lead",lead,"nights",len(cor),"plain avg",a(raw),"ours",a(cor),"NBM alone",a(nbm),"ours bias",round(sum(cor)/len(cor),1) if cor else None,"ours within3",sum(abs(x)<=3 for x in cor),"plain within3",sum(abs(x)<=3 for x in raw),"models",len(now))
data=weather.gather(today)
for p in data["forecast"]["periods"]:
    if "nws_temp" in p: print("DRY",p["name"],p["temp"],"nws",p["nws_temp"],"|",p["detail"][:170])
print("DRY five",[(d["label"],d["high"],d["low"]) for d in data["five_day"]])
items=webpage.load_items(); print("DRY pred",scorecard.prediction(data,today))
log=models.load_log(); log["runs"].pop(today.isoformat(),None); models.save_log(log,today)
models.run(data,today,items); r=models.load_log()["runs"][today.isoformat()]
print("DRY log",{k:[x["low"] for x in v] for k,v in r.items()})
