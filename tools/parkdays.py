"""Prints the 5-day forecast at each Sno-Park. Publishes nothing."""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import sno_parks
print("LOOK data", json.dumps(sno_parks.gather()))
