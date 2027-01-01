"""Two state highway cameras in the Gorge: "Camera image provided by WSDOT".

WSDOT gave Kevin permission by email (Dec 31, 2026): show for information only, don't alter the
pictures, credit them, don't claim or imply they're ours or that WSDOT endorses us. So the pictures load
straight from their server, whole, with their own copyright and time stamp showing. They can switch them
off at any time, and a picture that fails to load is simply hidden."""
import config

CAMERAS = [("Hood River Bridge", "SR 14, milepost 65", "https://images.wsdot.wa.gov/sw/014vc06504.jpg"),
           ("Bingen roundabout", "SR 14, milepost 66.6", "https://images.wsdot.wa.gov/sw/014vc06663.jpg")]
TRAVEL_URL = "https://wsdot.com/travel/real-time/map/"

CSS = """
.rc{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px} .rc a{color:inherit;text-decoration:none;display:block;min-width:0}
.rc img{width:100%;height:auto;display:block;background:#d3dee7} .rc b{display:block;font-size:.88rem;margin-top:6px;line-height:1.25} .rc small{font-size:.74rem;opacity:.75}
"""
# A fresh copy each time the page is opened or looked at again, at most every 3 minutes.
JS = """<script>(function(){var last=0;function go(){var n=Date.now();if(document.hidden||n-last<180000)return;last=n;
document.querySelectorAll(".rc img").forEach(function(i){i.src=i.dataset.src+"?t="+Math.floor(n/180000);});}
document.querySelectorAll(".rc img").forEach(function(i){i.onerror=function(){i.parentNode.style.display="none";};i.onload=function(){i.parentNode.style.display="";};});
go();setInterval(go,60000);document.addEventListener("visibilitychange",go);})();</script>"""


def card():
    if not getattr(config, "ROAD_CAMERAS", False):
        return ""
    pics = "".join(f'<a href="{u}" target="_blank" rel="noopener"><img data-src="{u}" alt="Current view of {n}, {w}">'
                   f'<b>{n}</b><small>{w}</small></a>' for n, w, u in CAMERAS)
    return (f'<div class="card"><h2>Highway 14 cameras</h2><div class="rc">{pics}</div>'
            f'<p class="note">Camera image provided by WSDOT. Check the time on the picture; it can be old or missing. These are down in the '
            f'Gorge, so Trout Lake and Highway 141 can be much snowier. '
            f'<a href="{TRAVEL_URL}" target="_blank" rel="noopener">See WSDOT\'s travel map</a> before you drive.</p></div>{JS}')
