"""Opens both live sites in WebKit (Safari's engine) as an iPhone and an iPad, and lists ODOT cameras near Parkdale. Publishes nothing."""
import base64, json, subprocess, sys
P = lambda *a: print("LOOK", *a, flush=True)
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "playwright", "pillow", "requests"], check=True)
import requests
H = {"User-Agent": "parkdaleweather.com (hello@parkdaleweather.com)"}
for u in ("https://www.tripcheck.com/Scripts/map/data/cctvinventory.js", "https://tripcheck.com/Scripts/map/data/cctvinventory.js"):
    try:
        r = requests.get(u, headers=H, timeout=40); P("odot", r.status_code, len(r.text))
        for f in json.loads(r.text[r.text.index("{"):r.text.rindex("}") + 1]).get("features", []):
            a = f["attributes"]; s = json.dumps(a)
            if any(k in s for k in ("Parkdale", "Hood River", "Exit 64", "ORE35", "Bennett", "Meadows")): P("odot cam", s[:600])
        break
    except Exception as e: P("odot", u, repr(e)[:200])
subprocess.run([sys.executable, "-m", "playwright", "install", "--with-deps", "webkit"], check=True, stdout=subprocess.DEVNULL)
from playwright.sync_api import sync_playwright
CHECK = """async()=>{const o={};const w=document.documentElement.clientWidth;o.width=w;o.scroll=document.documentElement.scrollWidth;
o.spill=[...document.querySelectorAll('body *')].filter(e=>{const r=e.getBoundingClientRect();return r.width&&r.right>w+1&&!e.closest('svg')&&getComputedStyle(e).position!=='fixed'}).slice(0,6).map(e=>e.tagName+'.'+e.className);
o.broken=[...document.images].filter(i=>i.complete&&!i.naturalWidth&&i.getAttribute('src')).map(i=>i.src.slice(0,90));
o.small=[...document.querySelectorAll('a,button,summary')].filter(e=>{const r=e.getBoundingClientRect();return r.width&&r.height<28}).length;
const a=document.querySelector('audio');if(a){o.src=(a.currentSrc||a.src).slice(-40);o.can=a.canPlayType('audio/mpeg');}
o.sw='serviceWorker' in navigator;o.text=[...document.querySelectorAll('#snowsoon,#nowx,#alertbars')].map(e=>e.innerText.slice(0,90));return o}"""
with sync_playwright() as p:
    b = p.webkit.launch(); P("webkit", b.version)
    for site in ("https://troutlakeweather.com/", "https://parkdaleweather.com/"):
        for dev in ("iPhone 13", "iPhone SE", "iPad (gen 7)"):
            c = b.new_context(**p.devices[dev], timezone_id="America/Los_Angeles", color_scheme="dark" if dev == "iPhone SE" else "light"); g = c.new_page()
            errs = []; g.on("pageerror", lambda e: errs.append("error: " + str(e)[:200])); g.on("console", lambda m: m.type == "error" and errs.append("console: " + m.text[:200])); g.on("requestfailed", lambda r: errs.append("failed: " + r.url[:100] + " " + str(r.failure)[:60]))
            g.route("**/*goatcounter*/**", lambda r: r.abort()); g.route("**/gc.zgo.at/**", lambda r: r.abort())
            g.goto(site, wait_until="load", timeout=90000); g.wait_for_timeout(5000)
            g.evaluate("async()=>{for(let y=0;y<document.body.scrollHeight;y+=600){scrollTo(0,y);await new Promise(r=>setTimeout(r,120))}scrollTo(0,0)}")
            g.wait_for_timeout(2500)
            t = g.evaluate("()=>{const n=performance.getEntriesByType('navigation')[0];return [Math.round(n.domContentLoadedEventEnd),Math.round(n.loadEventEnd)]}")
            P(site[8:20], dev, json.dumps(g.evaluate(CHECK)), "ms", t); P("  problems", [e for e in errs if "goatcounter" not in e and "zgo" not in e][:8])
            if dev == "iPhone 13":
                f = g.query_selector("#play, .play, button[aria-label*=lay]")
                P("  play button", bool(f))
                if f:
                    f.click(); g.wait_for_timeout(5000)
                    P("  after tap", g.evaluate("()=>{const a=document.querySelector('audio');return a?{t:a.currentTime,paused:a.paused,err:a.error&&a.error.message,ready:a.readyState,dur:a.duration}:null}"))
                    f.click()
            if dev != "iPad (gen 7)" or "trout" in site:
                n = ("tl" if "trout" in site else "pd") + dev.split()[0].lower() + dev.split()[1].strip("(").lower()
                g.screenshot(path=n + ".png", full_page=True)
                from PIL import Image
                i = Image.open(n + ".png").convert("RGB"); k = 300 / i.width; i.resize((300, int(i.height * k))).save(n + ".jpg", quality=50)
                z = base64.b64encode(open(n + ".jpg", "rb").read()).decode()
                for j in range(0, len(z), 3000): print("PK", n, z[j:j + 3000])
            c.close()
    b.close()
