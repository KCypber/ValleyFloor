"""Settings for the Trout Lake weather forecast. Edit these to taste."""

SITE_NAME = "The Valley Floor"
# Shown on the terms of use page.
OPERATOR_NAME = "a Trout Lake resident"     # e.g. your name
CONTACT_EMAIL = "hello@troutlakeweather.com"
TERMS_UPDATED = "December 19, 2026"
TOWN = "Trout Lake"
REGION = "Klickitat County, Washington"
LAT, LON = 45.9993, -121.5281          # Trout Lake, WA
TOWN_ELEVATION_FT = 1950

# Weather.gov asks every caller to identify itself with a contact address.
USER_AGENT = "TroutLakeWeather (hello@troutlakeweather.com)"

# Neighbors' backyard stations on Weather Underground (station IDs from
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

# Snow-level picture. Set MOUNTAIN_PHOTO = "" for the drawn Mount Adams instead.
# To swap in another picture: put it in assets/, trace its outline into a .json like
# assets/adams.json, and set the elevations at its top and bottom edges. Older note:
# "adams.jpg", and set the elevations at the very top and bottom edges of the photo.
MOUNTAIN_PHOTO = "adams.jpg"          # served from docs/; copied from assets/ each run
MOUNTAIN_OUTLINE = "assets/adams.json"  # traced outline of the mountain in that picture
MOUNTAIN_TRUE_SCALE = True   # every 1,000 ft the same height. False stretches the lower slopes.
PHOTO_TOP_FT = 15660      # elevation at the top edge of the picture (summit lines up with 12,276 ft)
PHOTO_BOTTOM_FT = 1500    # elevation at the bottom edge

# Months when the yard and slash pile burning tip is hidden (snow on the ground).
NO_PILE_BURNING_MONTHS = (12, 1, 2)

# Forecast models compared and scored each day (models.py).
MODEL_LOG_DAYS = 400            # keep a bit over a year so seasons can be compared

# PurpleAir: measured air quality from neighborhood sensors (needs PURPLEAIR_API_KEY).
PURPLEAIR_RADIUS_KM = 15        # only sensors within this distance of Trout Lake
PURPLEAIR_MAX_SENSORS = 3       # use the nearest few and take the middle reading

# Satellite picture: NOAA's GOES-West, Pacific Northwest view, GeoColor (true color by day,
# infrared clouds at night). Free, public domain, updates every few minutes.
SATELLITE_IMAGE = "https://cdn.star.nesdis.noaa.gov/GOES18/ABI/SECTOR/pnw/GEOCOLOR/1200x1200.jpg"
# Zoomed satellite loop (satellite.py). Box and Trout Lake position are in pixels of
# NOAA's 1200x1200 Pacific Northwest picture.
SAT_CROP = (212, 141, 452, 381)        # x0, y0, x1, y1: Puget Sound to the Gorge, Portland to Yakima
SAT_TROUT_LAKE_XY = (332, 261)         # calibrated against the WA/OR border and city lights
SAT_BAND = "13"                        # infrared band 13: clouds day and night ("GEOCOLOR" = true color)
SAT_FRAMES = 18                        # frames in the loop
SAT_FRAME_STEP = 2                     # take every 2nd frame (frames come every 5 min)
SAT_FRAME_MS = 180                     # how long each frame shows
SAT_OUT_PX = 720                       # size of the saved loop
# Daily NASA picture of Adams (nasa.py): south, west, north, east
SPACE_BOX = (45.80, -121.95, 46.40, -121.05)
SATELLITE_LOOP_PAGE = ("https://www.star.nesdis.noaa.gov/GOES/sector_band.php"
                       "?sat=G18&sector=pnw&band=GEOCOLOR&length=12")

# Sno-Parks around Trout Lake: (name, elevation in ft, x position on the mountain picture).
# Elevations from Washington State Parks (Flattop from the Columbian). x runs west to east.
SNO_PARKS = [
    ("Flattop", 2600, 130),
    ("Atkisson", 2760, 300),
    ("Pineside", 2800, 410),
    ("Snow King", 3225, 505),
    ("Smith Butte", 3850, 680),
]
SNO_PARK_SPOTS = {"Flattop": (46.0568, -121.6283), "Atkisson": (45.9604, -121.6156), "Pineside": (46.0486, -121.5010),
                  "Snow King": (46.0541, -121.4720), "Smith Butte": (46.0789, -121.4540)}
# Depths somebody measured at a Sno-Park: {name: (inches, date)}. Each corrects the snow map for two weeks (snowmap.py).
SNO_PARK_REPORTS = {"Snow King": (20, "2027-01-01")}
SNO_PARK_DAYS = True            # the 5-day view for each Sno-Park (sno_parks.py)
PARK_COLORS = ["#e67e22", "#8e44ad", "#16a085", "#c0392b", "#2471a3"]   # one per Sno-Park, in order
ROAD_CAMERAS = True             # WSDOT's two Highway 14 cameras (roads.py)
GOOD_DAY = True                 # the "Best time outside" card and its Floorcast line
SNO_PARK_INFO_URL = "https://parks.wa.gov/find-sno-parks"

# Historical records come from NOAA's long-running station in Trout Lake.
RECORDS_STATION_ID = "USC00455659"
RECORDS_STATION_NAME = "Mount Adams Ranger Station, Trout Lake (1,950 ft)"

# Presenter personality. This is what makes it feel like a real local show.
PRESENTER_NAME = ""          # leave empty for no name; set one later, e.g. "Chester"
PRESENTER_STYLE = (
    "Warm, calm and quick-witted, like a forecaster the whole valley has listened to for years. Knows "
    "Trout Lake: Mount Adams, the valley floor, frost on the fields, the road to Glenwood. "
    "The daily forecast is called the 'Floorcast'; say 'Here's your Floorcast for' and the day in "
    "the first two or three sentences, though it doesn't have to be the very first line. Signs off with: "
    "'That's the weather from the valley floor. Have a good one, neighbors.'"
)
SCRIPT_SECONDS = 60                     # normal cap for the spoken script
SHORT_DAYS = ("2026-12-25", "2026-12-26")         # Kevin asked for a one-minute Floorcast even with an alert
SCRIPT_SECONDS_BIG_DAY = 90             # allowed when there's something worth the extra time:
                                        # weather alerts, a possible record, 6"+ of snow in town,
                                        # or unhealthy air (AQI over 100)

# Claude writes the script.
CLAUDE_MODEL = "claude-sonnet-5-5"
SCRIPT_MODEL = "claude-opus-5-6"       # writes the spoken forecast; CLAUDE_MODEL does the fact check and cards

# HeyGen presenter. Pick a stock avatar and voice in HeyGen and paste their IDs.
HEYGEN_AVATAR_ID = "f5a6876ca495497bb565aef133c8cb4f"   # Chester, porch look (group ff954e3f...)
HEYGEN_VOICE_ID = "8807de164201496482502ea08a26fd9c"
HEYGEN_BACKGROUND = ""                  # empty keeps the avatar's own scene (Chester's porch)
# The weather picks Chester's look for each video (see video.pick_look). Only the wide
# (16:9) looks are used; the city apartment and the tall portrait shots are left out.
HEYGEN_LOOKS = {
    "porch":    ["f5a6876ca495497bb565aef133c8cb4f"],                 # porch with firewood
    "fireside": ["b8515cc1efb54267ad566f2b4b9ea575"],                 # living room, stone fireplace
    "kitchen":  ["dcfaaf1197bc40a394bfef4f1f77256a",                  # cabin kitchen, skillets
                 "a5da1bf14ca44dda978b6c22a5ddb7df"],                 # cabin kitchen, stove
    "mountain": ["21b0705bfd024eb3a4d205b55c419436"],                 # camping up in the mountains
}
HEYGEN_ENGINE = "avatar_iii"   # cheaper engine; "" = HeyGen default (Avatar IV)
# Video days (Monday = 0). Friday's covers the weekend. Other days get the written Floorcast.
VIDEO_DAYS = ()                # no HeyGen video for now (was Mon, Wed, Fri: (0, 2, 4))
AUDIO_DAILY = True
TTS_PROVIDER = "heygen"        # "heygen" = the presenter's own voice; "google" = Google Text-to-Speech             # audio-only Floorcast every day, read by Google Text-to-Speech
TTS_VOICE = "en-US-Chirp3-HD-Achird"  # Google Chirp 3 HD voice "Achird"; any Google voice name works here
TTS_RATE = 1.0

# Where the finished site goes (served by GitHub Pages from /docs).
SITE_DIR = "docs"
KEEP_DAYS = 60                          # how long to keep past forecasts and scores
SHOW_RECENT = 7                         # past forecasts shown on the home page

# Visitor counts: the name picked at goatcounter.com (e.g. "valleyfloor" for valleyfloor.goatcounter.com).
# Leave empty to switch counting off.
GOATCOUNTER_CODE = "troutlakeweather"

# Real thermometer in Trout Lake on the weather service feed (CW4887).
TOWN_STATION = "C4887"

# Neighbor's station and snow log, used with his permission.
NEIGHBOR_URL = "https://deardenweather.com/"

# Other people who measure snow in town, shared through NOAA. Used in this order when the
# neighbor's log is quiet. WA-KL-7 is a CoCoRaHS volunteer; we never look up or name them.
TOWN_SNOW_BACKUPS = [("the ranger station", "MTAW1"), ("a volunteer observer", "WA-KL-7")]

# Our own highs and lows (blend.py): where they're checked, and what they're called in the log.
OUR_NAME = "The Valley Floor (ours)"
BLEND_LATLON = (LAT, LON)
BLEND_STATION = "neighbor"
