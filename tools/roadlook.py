"""Prints ODOT's two Parkdale-area pictures. Publishes nothing."""
import base64, requests, urllib.parse
for k, f in (("odot35", "ORE35 at Parkdale Maint SB_pid4121.jpg"), ("odot84", "Hood River Exit 64a_pid1863.JPG")):
    for host in ("https://tripcheck.com", "https://www.tripcheck.com"):
        u = f"{host}/RoadCams/cams/" + urllib.parse.quote(f); r = requests.get(u, timeout=30, headers={"Referer": "https://parkdaleweather.com/"})
        print("LOOK", r.status_code, r.headers.get("Content-Type"), len(r.content), "picture", r.headers.get("Last-Modified"), "now", r.headers.get("Date"), u, r.url == u, r.headers.get("Cross-Origin-Resource-Policy"))
    z = base64.b64encode(r.content).decode()
    for i in range(0, len(z), 3000): print("PK", k, z[i:i+3000])
r = requests.get("https://tripcheck.com/Pages/ATFAQ.asp", timeout=30); i = r.text.find("available for private use"); print("LOOK faq", r.status_code, r.text[i:i+1100].replace("\n", " "))
