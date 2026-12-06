import json
import math
import os
import urllib.parse
import urllib.request

from datetime import datetime
from zoneinfo import ZoneInfo


# ==========================================
# CONFIGURATION
# ==========================================

LATITUDE = 51.5074
LONGITUDE = -0.1278

TIMEZONE = ZoneInfo("Europe/London")

API_URL = (
    "https://api.met.no/weatherapi/"
    "sunrise/3.0/moon"
)

OUTPUT_FILE = "luna.json"

# Replace with your own contact email
USER_AGENT = (
    "AthenaeumObscura-Luna/1.0 "
    "(contact: valedorian1@gmail.com)"
)


# ==========================================
# TIME FORMATTING
# ==========================================

def format_time(value):

    if not value:
        return None

    dt = datetime.fromisoformat(
        value.replace("Z", "+00:00")
    )

    dt = dt.astimezone(TIMEZONE)

    return dt.strftime("%H:%M")


# ==========================================
# LUNAR PHASE CALCULATIONS
# ==========================================

def calculate_phase(angle):

    angle = angle % 360

    illumination = (
        (1 - math.cos(math.radians(angle))) / 2
    ) * 100

    waxing = angle < 180

    if illumination < 1:
        phase = "New Moon"

    elif illumination > 99:
        phase = "Full Moon"

    elif waxing:

        if angle < 90:
            phase = "Waxing Crescent"
        elif angle < 100:
            phase = "First Quarter"
        else:
            phase = "Waxing Gibbous"

    else:

        if angle < 270:
            phase = "Waning Gibbous"
        elif angle < 280:
            phase = "Last Quarter"
        else:
            phase = "Waning Crescent"

    return phase, illumination, waxing


# ==========================================
# IMAGE SELECTION
# ==========================================

def select_image(illumination, waxing):

    # Nearest 10% illumination
    rounded = int(
        math.floor(illumination / 10 + 0.5)
    ) * 10

    rounded = max(0, min(100, rounded))

    if rounded == 0:
        return "NM.png"

    if rounded == 100:
        return "FM.png"

    if waxing:
        return f"{rounded}wx.png"

    # Waning filenames describe darkness
    darkness = 100 - rounded

    return f"{darkness}wn.png"


# ==========================================
# API REQUEST
# ==========================================

def fetch_lunar_data():

    today = datetime.now(
        TIMEZONE
    ).date()

    # Use London's current GMT/BST offset
    local_now = datetime.now(TIMEZONE)
    offset = local_now.strftime("%z")
    offset = offset[:3] + ":" + offset[3:]

    params = urllib.parse.urlencode({
        "lat": LATITUDE,
        "lon": LONGITUDE,
        "date": today.isoformat(),
        "offset": offset
    })

    url = f"{API_URL}?{params}"

    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/json"
        }
    )

    with urllib.request.urlopen(
        request,
        timeout=30
    ) as response:

        return json.load(response)


# ==========================================
# PROCESS DATA
# ==========================================

def build_lunar_json(data):

    properties = data["properties"]

    moonphase = properties["moonphase"]

    angle = (
        moonphase["value"]
        if isinstance(moonphase, dict)
        else float(moonphase)
    )

    phase, illumination, waxing = (
        calculate_phase(angle)
    )

    image = select_image(
        illumination,
        waxing
    )

    moonrise = properties.get("moonrise") or {}
    moonset = properties.get("moonset") or {}
    high_moon = properties.get("high_moon") or {}

    result = {

        "date": datetime.now(
            TIMEZONE
        ).strftime("%Y-%m-%d"),

        "location": "London, England",

        "phase": phase,

        "status": (
            "Waxing" if waxing else "Waning"
        ),

        "illumination": round(
            illumination, 1
        ),

        "phase_angle": round(angle, 2),

        "image": (
            "/images/lunar/" + image
        ),

        "moonrise": format_time(
            moonrise.get("time")
        ),

        "moonset": format_time(
            moonset.get("time")
        ),

        "highest_time": format_time(
            high_moon.get("time")
        ),

        "highest_elevation": (
            high_moon.get(
                "disc_centre_elevation"
            )
        ),

        "moonrise_azimuth": (
            moonrise.get("azimuth")
        ),

        "moonset_azimuth": (
            moonset.get("azimuth")
        ),

        "source": "MET Norway"
    }

    return result


# ==========================================
# MAIN
# ==========================================

def main():

    print("Fetching lunar observations...")

    raw_data = fetch_lunar_data()

    lunar_data = build_lunar_json(
        raw_data
    )

    with open(
        OUTPUT_FILE,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            lunar_data,
            file,
            indent=2
        )

    print("Lunar data generated successfully.")

    print(
        json.dumps(
            lunar_data,
            indent=2
        )
    )


if __name__ == "__main__":
    main()
