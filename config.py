"""Settings for the Trout Lake weather forecast. Edit these to taste."""

SITE_NAME = "The Valley Floor"
# Shown on the terms of use page.
OPERATOR_NAME = "a Trout Lake resident"     # e.g. your name
CONTACT_EMAIL = "your-email@example.com"
TERMS_UPDATED = "December 19, 2026"
TOWN = "Trout Lake"
REGION = "Klickitat County, Washington"
LAT, LON = 45.9993, -121.5281          # Trout Lake, WA
TOWN_ELEVATION_FT = 1950

# Weather.gov asks every caller to identify itself with a contact address.
USER_AGENT = "TroutLakeWeather (your-email@example.com)"

# Neighbours' backyard stations on Weather Underground (station IDs from
# wunderground.com, e.g. "KWATROUT12"). Leave empty until you have permission.
WU_STATION_IDS: list[str] = []

# Inversion / air-mixing outlook.
# Ventilation index = mixing height (ft) x transport wind (mph). These cut-offs are
# starting values; tune them once you've seen how they match real days in the valley.
VENT_GOOD = 60000          # e.g. smoke can rise 3,000 ft and a 20 mph breeze carries it off
VENT_FAIR = 25000
DAYLIGHT_HOURS = (9, 15)   # hours checked for the burning window (9am to 4pm)
# Optional live inversion check: one station on the valley floor, one up the slope.
VALLEY_STATION = ""        # Weather Underground ID, e.g. "KWATROUT3"
HILLSIDE_STATION = ""

# SNOTEL snow sites on and around Mount Adams ("ID:STATE:SNTL").
# Surprise Lakes (4,280 ft) and Potato Hill (4,480 ft). Add others from the
# NRCS map at nwcc-apps.sc.egov.usda.gov in the same format.
SNOTEL_STATIONS = ["804:WA:SNTL", "702:WA:SNTL"]

# Snow-level picture. Leave MOUNTAIN_PHOTO empty for the drawn Mount Adams.
# To use your own photo: put it in docs/ (e.g. docs/adams.jpg), set MOUNTAIN_PHOTO =
# "adams.jpg", and set the elevations at the very top and bottom edges of the photo.
MOUNTAIN_PHOTO = ""
MOUNTAIN_TRUE_SCALE = True   # every 1,000 ft the same height. False stretches the lower slopes.
PHOTO_TOP_FT = 13000
PHOTO_BOTTOM_FT = 1500

# Historical records come from NOAA's long-running station in Trout Lake.
RECORDS_STATION_ID = "USC00455659"
RECORDS_STATION_NAME = "Mount Adams Ranger Station, Trout Lake (1,950 ft)"

# Presenter personality. This is what makes it feel like a real local show.
PRESENTER_NAME = "Skye"
PRESENTER_STYLE = (
    "Warm, upbeat small-town TV weather presenter. Plain words, a little humour, "
    "no jargon. Mentions Mount Adams, the valley floor, and practical things "
    "locals care about: frost on the fields, snow on the road to Glenwood, "
    "whether it's a good day to be out on the mountain. Calls the daily forecast "
    "the 'Floorcast' and opens with 'Here's your Floorcast for' and the day. Signs off with: "
    "'That's the weather from the valley floor. Have a good one, neighbours.'"
)
SCRIPT_SECONDS = 75                     # target length of the spoken script

# Claude writes the script.
CLAUDE_MODEL = "claude-sonnet-5-5"

# HeyGen presenter. Pick a stock avatar and voice in HeyGen and paste their IDs.
HEYGEN_AVATAR_ID = "REPLACE_WITH_AVATAR_ID"
HEYGEN_VOICE_ID = "REPLACE_WITH_VOICE_ID"
HEYGEN_BACKGROUND = "#1f3b57"           # plain studio-blue backdrop

# Where the finished site goes (served by GitHub Pages from /docs).
SITE_DIR = "docs"
KEEP_DAYS = 60                          # how long to keep past forecasts and scores
SHOW_RECENT = 7                         # past forecasts shown on the home page
