"""Finds the USDA snow sites around Mount Hood and what Fifteenmile reports. Publishes nothing."""
import requests, time
B = "https://wcc.sc.egov.usda.gov/awdbRestApi/services/v1/"
for i in range(4):
    r = requests.get(B + "stations", params={"stationTriplets": "*:OR:SNTL"}, timeout=120)
    print("SITE", r.status_code, len(r.text))
    try: js = r.json(); break
    except ValueError: time.sleep(10); js = []
for s in js:
    if 45.1 < s["latitude"] < 45.7 and -122.1 < s["longitude"] < -121.3:
        print("SITE", s["stationTriplet"], s["name"], s["elevation"], s["latitude"], s["longitude"], s.get("endDate"))
        if "ifteen" in s["name"]:
            d = requests.get(B + "data", params={"stationTriplets": s["stationTriplet"], "elements": "SNWD,WTEQ,TOBS", "duration": "DAILY", "beginDate": "2026-12-15", "endDate": "2026-12-22", "centralTendencyType": "MEDIAN"}, timeout=120)
            print("SITE", d.text[:3000])
