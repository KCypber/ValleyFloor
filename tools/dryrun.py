import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from datetime import timedelta
import valley, neighbour
meas=neighbour.morning_lows(); past=valley.past_lows(range(1,6)); N="ncep_nbm_conus"
for lead in range(1,6):
    E={}; add=lambda k,v: E.setdefault(k,[]).append(v)
    for d in sorted(meas):
        now={m:past[m][lead][d] for m in past if d in past[m].get(lead,{})}
        before=d-timedelta(days=lead-1)
        b={m:valley.habit(past[m][lead],meas,before) for m in now}
        if N not in now or any(v is None for v in b.values()): continue
        o=meas[d]; rest=[m for m in now if m!=N]; mean=lambda x: sum(x)/len(x)
        cr=mean([now[m]-b[m] for m in rest]); hr=mean([now[m]-b[m]/2 for m in rest])
        add("plain rest",mean([now[m] for m in rest])-o); add("NBM",now[N]-o)
        add("all corrected",mean([now[m]-b[m] for m in now])-o)
        add("half NBM + half corrected rest",(now[N]+cr)/2-o)
        add("half NBM + half half-corrected rest",(now[N]+hr)/2-o)
        add("all half-corrected",mean([now[m]-b[m]/2 for m in now])-o)
    print("DRY lead",lead,"nights",len(E["NBM"]))
    for k,e in E.items(): print(f"DRY    {k:38s} miss {sum(map(abs,e))/len(e):.2f} bias {sum(e)/len(e):+.1f} within3 {sum(abs(x)<=3 for x in e)} worst {max(map(abs,e)):.0f}")
