"""Prints the two Gorge road camera pictures so they can be looked at. Publishes nothing."""
import base64, requests
for n in ("014vc06504", "014vc06663"):
    r = requests.get(f"https://images.wsdot.wa.gov/sw/{n}.jpg", timeout=30); print("LOOK", n, r.status_code, len(r.content), r.headers.get("Last-Modified"))
    z = base64.b64encode(r.content).decode()
    for i in range(0, len(z), 3000): print("PK", n, z[i:i+3000])
