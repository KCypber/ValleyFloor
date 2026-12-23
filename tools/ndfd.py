"""The weather service's own past high and low forecasts at both towns, from NOAA's public archive
of its forecast grids: the last issuance before 4:30am each day. Publishes nothing."""
import base64, json, lzma, os, re, sys
from datetime import date, timedelta
import requests, eccodes as ec
P = lambda *a: print("LOOK", *a, flush=True)
B = "https://noaa-ndfd-pds.s3.amazonaws.com/"
SITES = {"TL": (45.9993, -121.5281), "PD": (45.5444, -121.6167)}
y, m = map(int, os.environ["WHAT"].split("-")); d = date(y, m, 1); out = {}; idx = {}; shown = 0
while d.month == m and d <= date(2026, 12, 21):
    for el in ("maxt", "mint"):
        try:
            x = requests.get(B, params={"list-type": "2", "prefix": f"wmo/{el}/{d:%Y/%m/%d}/"}, timeout=60).text
            keys = [k for k in re.findall(r"<Key>([^<]+)</Key>", x) if re.search(r"/Y[A-Z]UZ98_KWBN_\d{12}$", k)]
            if shown < 2: P(d, el, len(keys), re.findall(r"<Key>([^<]+)</Key>", x)[:3]); shown += 1
            keys = sorted((k for k in keys if k[-4:] <= "1230"), key=lambda k: k[-12:])
            if not keys: continue
            raw = requests.get(B + keys[-1], timeout=120).content
            open("/tmp/f.grb", "wb").write(raw)
            with open("/tmp/f.grb", "rb") as f:
                while (h := ec.codes_grib_new_from_file(f)) is not None:
                    n = ec.codes_get(h, "numberOfDataPoints"); 
                    for s, (la, lo) in SITES.items():
                        if (s, n) not in idx: idx[s, n] = ec.codes_grib_find_nearest(h, la, lo)[0]; P(s, n, dict(idx[s, n]))
                        v = ec.codes_get_values(h)[idx[s, n]["index"]] if False else ec.codes_get_double_element(h, "values", idx[s, n]["index"])
                        out.setdefault(s, {}).setdefault(d.isoformat(), []).append([el, f'{ec.codes_get(h, "validityDate")}{ec.codes_get(h, "validityTime"):04d}', round((v - 273.15) * 9 / 5 + 32, 1) if 200 < v < 340 else None])
                    ec.codes_release(h)
        except Exception as e: P("miss", d, el, repr(e)[:150])
    d += timedelta(days=1)
P("days", {k: len(v) for k, v in out.items()}, list(out.get("TL", {}).items())[:1])
s = base64.b64encode(lzma.compress(json.dumps(out, separators=(",", ":")).encode())).decode()
for i in range(0, len(s), 4000): print("BLOB", s[i:i + 4000])
