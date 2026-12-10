"""Pull daily weather and hourly snow depth from the Open Meteo history API.

Writes raw CSV files to data/raw/openmeteo/. dbt reads them as sources.
The files keep the API's own names and units (cm, mm, °C, km/h, m), so
every rename and unit change happens in dbt staging, where it is tested.

Week 1 default: 3 resorts, the 2025 to 26 season.

    .venv/bin/python extract.py
    .venv/bin/python extract.py --all --start 2006-11-01 --end 2026-04-30
"""

import argparse
import csv
import json
import ssl
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import certifi

API_URL = "https://archive-api.open-meteo.com/v1/archive"
DAILY_VARIABLES = [
    "snowfall_sum",
    "rain_sum",
    "temperature_2m_max",
    "temperature_2m_min",
    "wind_gusts_10m_max",
]

PROJECT_DIR = Path(__file__).parent
RESORTS_FILE = PROJECT_DIR / "seeds" / "resorts.csv"
RAW_DIR = PROJECT_DIR / "data" / "raw" / "openmeteo"

WEEK_1_RESORTS = ["Snowshoe", "Killington", "Alta"]

# The python.org build of Python ships without root certificates, so use certifi's.
SSL_CONTEXT = ssl.create_default_context(cafile=certifi.where())


def load_resorts(names=None):
    """Read the resorts seed. With names, keep only those resorts, in seed order."""
    with open(RESORTS_FILE, newline="", encoding="utf-8") as f:
        resorts = list(csv.DictReader(f))
    if names:
        unknown = set(names) - {r["name"] for r in resorts}
        if unknown:
            raise SystemExit(f"Not in seeds/resorts.csv: {', '.join(sorted(unknown))}")
        resorts = [r for r in resorts if r["name"] in names]
    return resorts


def fetch(resort, start, end):
    """Ask the API for one resort. Returns the parsed JSON.

    One resort per request keeps each answer small. The API allows several
    thousand requests a day, far more than 32 resorts need.
    """
    params = {
        "latitude": resort["latitude"],
        "longitude": resort["longitude"],
        # Model the weather at the resort's elevation, not the grid cell's average.
        "elevation": resort["elevation_m"],
        "start_date": start,
        "end_date": end,
        "daily": ",".join(DAILY_VARIABLES),
        "hourly": "snow_depth",
        # Days and hours in the resort's own time zone.
        "timezone": "auto",
    }
    url = API_URL + "?" + urllib.parse.urlencode(params)
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url, timeout=120, context=SSL_CONTEXT) as response:
                return json.load(response)
        except OSError as error:
            if attempt == 2:
                raise
            print(f"  retrying {resort['name']} after: {error}")
            time.sleep(5 * (attempt + 1))


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--resorts", nargs="+", default=WEEK_1_RESORTS,
                        help="resort names from seeds/resorts.csv")
    parser.add_argument("--all", action="store_true", help="every resort in the seed")
    parser.add_argument("--start", default="2025-11-01", help="first day, YYYY-MM-DD")
    parser.add_argument("--end", default="2026-04-30", help="last day, YYYY-MM-DD")
    args = parser.parse_args()

    resorts = load_resorts(None if args.all else args.resorts)
    extracted_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    daily_rows, hourly_rows = [], []
    for resort in resorts:
        print(f"Fetching {resort['name']} {args.start} to {args.end}")
        result = fetch(resort, args.start, args.end)
        daily = result["daily"]
        for i, day in enumerate(daily["time"]):
            row = {"resort_name": resort["name"], "date": day}
            row.update({name: daily[name][i] for name in DAILY_VARIABLES})
            row["grid_elevation_m"] = result["elevation"]
            row["extracted_at"] = extracted_at
            daily_rows.append(row)
        hourly = result["hourly"]
        for hour, depth in zip(hourly["time"], hourly["snow_depth"]):
            hourly_rows.append({
                "resort_name": resort["name"],
                "time": hour,
                "snow_depth": depth,
                "extracted_at": extracted_at,
            })

    write_csv(RAW_DIR / "daily_weather.csv", daily_rows)
    write_csv(RAW_DIR / "hourly_snow_depth.csv", hourly_rows)
    print(f"Wrote {len(daily_rows)} daily rows and {len(hourly_rows)} hourly rows to {RAW_DIR}")


def write_csv(path, rows):
    """Replace the file with these rows. A missing value is written as an empty cell."""
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
