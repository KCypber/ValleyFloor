"""One-off: make a ~15-second test clip of the presenter on each engine, to compare
look and cost. Saves test-videos/<engine>.mp4."""

import os
import sys

from video import make_video

SCRIPT = ("Good afternoon, Trout Lake. This is a quick test of your Floorcast. "
          "Snow's easing this evening, with another inch or two possible on the valley floor "
          "tonight. That's the weather from the valley floor. Have a good one, neighbours.")

os.makedirs("test-videos", exist_ok=True)
for engine in sys.argv[1:] or ["avatar_iv", "avatar_iii"]:
    try:
        path, _ = make_video(SCRIPT, f"test-videos/{engine}.mp4", engine=engine)
        print(f"{engine}: saved {path} ({os.path.getsize(path) // 1024} KB)")
    except Exception as e:
        print(f"{engine}: failed ({e})")
