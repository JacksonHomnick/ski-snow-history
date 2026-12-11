"""Pull daily weather and hourly snow depth from the Open Meteo history API.

One request per resort per season. Each answer is cached as JSON in
data/raw/openmeteo/cache/, so a stopped run picks up where it left off.
Then every cached answer is combined into two CSV files that dbt reads:
daily_weather.csv and hourly_snow_depth.csv. They keep the API's own
names and units (cm, mm, °C, km/h, m); dbt staging renames and converts.

    python -m extract.openmeteo                      # every resort, every full season
    python -m extract.openmeteo --current            # also the season in progress
    python -m extract.openmeteo --resorts Alta --seasons 2025
"""

import argparse
import json
import time
from datetime import date, datetime, timedelta, timezone

from extract.common import (FIRST_SEASON, LAST_SEASON, RAW_DIR, get_json,
                            load_resorts, season_range, write_csv)

API_URL = "https://archive-api.open-meteo.com/v1/archive"
DAILY_VARIABLES = [
    "snowfall_sum",
    "rain_sum",
    "temperature_2m_max",
    "temperature_2m_min",
    "wind_gusts_10m_max",
]
OUT_DIR = RAW_DIR / "openmeteo"
CACHE_DIR = OUT_DIR / "cache"
PAUSE_SECONDS = 1.5  # stays well under the free tier's hourly limit
ARCHIVE_LAG_DAYS = 6  # the history API runs about 5 days behind today


def current_season():
    today = date.today()
    return today.year if today.month >= 11 else today.year - 1


def cache_path(resort, season):
    return CACHE_DIR / f"{resort['name'].replace(' ', '_')}_{season}.json"


def fetch(resort, season):
    start, end = season_range(season)
    # A season in progress stops a few days before today, where the archive ends.
    end = min(end, (date.today() - timedelta(days=ARCHIVE_LAG_DAYS)).isoformat())
    result = get_json(API_URL, {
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
    })
    result["extracted_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return result


def combine(resorts, seasons):
    daily_rows, hourly_rows = [], []
    for resort in resorts:
        for season in seasons:
            path = cache_path(resort, season)
            if not path.exists():
                continue
            try:
                result = json.loads(path.read_text())
            except json.JSONDecodeError:
                # A run stopped mid write; delete it so the next run fetches it again.
                print(f"Skipping broken cache file {path.name}; it will be fetched again")
                path.unlink()
                continue
            daily = result["daily"]
            for i, day in enumerate(daily["time"]):
                row = {"resort_name": resort["name"], "date": day}
                row.update({name: daily[name][i] for name in DAILY_VARIABLES})
                row["grid_elevation_m"] = result["elevation"]
                row["extracted_at"] = result["extracted_at"]
                daily_rows.append(row)
            hourly = result["hourly"]
            for hour, depth in zip(hourly["time"], hourly["snow_depth"]):
                hourly_rows.append({
                    "resort_name": resort["name"],
                    "time": hour,
                    "snow_depth": depth,
                    "extracted_at": result["extracted_at"],
                })
    write_csv(OUT_DIR / "daily_weather.csv", daily_rows)
    write_csv(OUT_DIR / "hourly_snow_depth.csv", hourly_rows)
    print(f"Wrote {len(daily_rows):,} daily rows and {len(hourly_rows):,} hourly rows")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--resorts", nargs="+", help="resort names; default is every resort")
    parser.add_argument("--seasons", nargs="+", type=int,
                        help="first year of each season, like 2025 for 2025 to 26")
    parser.add_argument("--current", action="store_true",
                        help="also pull the season in progress, fresh every run")
    args = parser.parse_args()

    resorts = load_resorts()
    if args.resorts:
        resorts = [r for r in resorts if r["name"] in args.resorts]
    seasons = args.seasons or list(range(FIRST_SEASON, LAST_SEASON + 1))

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    if args.current:
        season = current_season()
        for resort in resorts:
            cache_path(resort, season).unlink(missing_ok=True)
        if season not in seasons:
            seasons.append(season)
    todo = [(r, s) for r in resorts for s in seasons if not cache_path(r, s).exists()]
    print(f"{len(todo)} of {len(resorts) * len(seasons)} resort seasons to fetch")
    for n, (resort, season) in enumerate(todo, 1):
        # Check again: another run sharing the cache may have fetched it meanwhile.
        if cache_path(resort, season).exists():
            continue
        print(f"[{n}/{len(todo)}] {resort['name']} {season}", flush=True)
        cache_path(resort, season).write_text(json.dumps(fetch(resort, season)))
        time.sleep(PAUSE_SECONDS)

    combine(resorts, seasons)


if __name__ == "__main__":
    main()
