"""Saves the neighbor's rain gauge reading about once an hour to data/gauge.csv, so the
time blocks can be graded against rain that was really measured. Never publishes where it's from."""
import csv
import os
import re
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

import neighbor

FILE = os.path.join("data", "gauge.csv")
COLS = ["time", "month_in", "today_in", "rate_in_hr", "temp_f"]


def parse(html):
    t = re.sub(r"<[^>]+>", "|", html).replace("&nbsp;", " ")
    t = re.sub(r"[\s|]*\|[\s|]*", "|", t)
    got = {}
    for col, label in (("month_in", "Monthly Rain"), ("today_in", "Today's Rain"), ("rate_in_hr", "Rain Rate"),
                       ("temp_f", "Temperature")):
        m = re.search(r"\|" + label + r"\|\s*(-?[\d.]+)", t)
        if not m:
            return None
        got[col] = float(m[1])
    return got if 0 <= got["month_in"] < 60 and -35 <= got["temp_f"] <= 118 else None


def save(row, when, path=FILE):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    rows = list(csv.DictReader(open(path))) if os.path.exists(path) else []
    if rows and when - datetime.fromisoformat(rows[-1]["time"]) < timedelta(minutes=20):
        return False
    rows.append({"time": when.isoformat(timespec="minutes"), **row})
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, COLS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    return True


def main():
    r = neighbor._get("Current_Vantage_Pro.htm")
    when = parsedate_to_datetime(r.headers["Last-Modified"]).astimezone(timezone.utc)
    row = parse(r.text)
    if not row or datetime.now(timezone.utc) - when > timedelta(hours=2):
        print("Gauge: no fresh reading.")
    else:
        print("Gauge:", row, "saved" if save(row, when) else "already saved")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:             # a missed hour is fine
        print("Gauge skipped:", type(e).__name__)
