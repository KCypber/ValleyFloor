import requests, io, re, time
B="https://deardenweather.com/"
H={"User-Agent":"TheValleyFloor (troutlakeweather.com)"}
def g(p):
    r=requests.get(B+p,headers=H,timeout=60); print(f"DIAG ## {p} {r.status_code} len {len(r.content)} modified {r.headers.get('last-modified')} cors {r.headers.get('access-control-allow-origin')} now {r.headers.get('date')}"); return r
for p in ("NOAAMO.TXT","NOAAPRMO.TXT"):
    for l in g(p).text.splitlines()[:50]: print("DIAG |"+l)
h=g("Current_Vantage_Pro.htm").text
t=re.sub(r"<(script|style).*?</\1>","",h,flags=re.S|re.I)
t=re.sub(r"<[^>]+>","|",t); t=re.sub(r"(\s*\|\s*)+"," | ",t)
print("DIAG CUR", " ".join(t.split())[:3500])
import pypdf
rd=pypdf.PdfReader(io.BytesIO(g("Trout%20Lake%20Snow%20Data.pdf").content))
print("DIAG pages",len(rd.pages), rd.metadata)
for n in range(len(rd.pages)):
    for l in rd.pages[n].extract_text(extraction_mode="layout").splitlines()[:75 if n<2 else 8]: print(f"DIAG p{n}|"+l[:230])
