"""Prints the 5-day forecast at each Sno-Park, ours and the weather service's. Publishes nothing."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import sno_parks
for n, ds in sno_parks.gather().items(): print("LOOK", n, [(d["date"][5:], "ours", d["snow_in"], "nws", d["nws_snow_in"], d["ours"], "rain", d["rain_in"], d["high"]) for d in ds])
