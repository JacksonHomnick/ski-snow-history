"""Match each resort to a NOAA GHCN Daily station and pull its snow records.

GHCN Daily includes the NRCS SNOTEL mountain stations (IDs starting USS),
so one source covers resorts in the East and the West.

How a station is chosen for a resort:
1. Candidates report snow depth (SNWD) from 2006 or earlier through 2026,
   and sit within 50 km.
2. Each gets a score: distance in km, plus 1 for every 100 m of elevation
   gap, since snow changes faster with height than with distance.
3. The 3 best scoring candidates are pulled. The best one that reported
   snow depth on at least 70% of season days (Nov to Apr) is kept.

Writes seeds/resort_stations.csv (committed, so the choice is visible and
reviewed) and data/raw/ghcn/daily_snow.csv (raw, not committed).

    python -m extract.ghcn                           # match stations, pull every season
    python -m extract.ghcn --from-seed --seasons 2025   # seeded stations, some seasons
"""

import argparse
import csv
import io
import math
from datetime import date

from extract.common import (FIRST_SEASON, LAST_SEASON, RAW_DIR, SEEDS_DIR, get,
                            load_resorts, write_csv)

META_URL = "https://www.ncei.noaa.gov/pub/data/ghcn/daily/"
DATA_URL = "https://www.ncei.noaa.gov/access/services/data/v1"
OUT_DIR = RAW_DIR / "ghcn"
MAX_KM = 50
CANDIDATES_PULLED = 3
MIN_COVERAGE = 0.70


def download_metadata():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for name in ("ghcnd-stations.txt", "ghcnd-inventory.txt"):
        path = OUT_DIR / name
        if not path.exists():
            print(f"Downloading {name}")
            path.write_bytes(get(META_URL + name, timeout=300))


def read_stations():
    """Stations that reported snow depth from 2006 or earlier through 2026."""
    covered = set()
    with open(OUT_DIR / "ghcnd-inventory.txt", encoding="utf-8") as f:
        for line in f:
            if line[31:35] == "SNWD" and int(line[36:40]) <= FIRST_SEASON and int(line[41:45]) >= LAST_SEASON + 1:
                covered.add(line[0:11])
    stations = []
    with open(OUT_DIR / "ghcnd-stations.txt", encoding="utf-8") as f:
        for line in f:
            station_id = line[0:11]
            if station_id in covered:
                stations.append({
                    "id": station_id,
                    "latitude": float(line[12:20]),
                    "longitude": float(line[21:30]),
                    "elevation_m": float(line[31:37]),
                    "name": line[41:71].strip().title(),
                })
    return stations


def km_between(lat1, lon1, lat2, lon2):
    """Great circle distance in km."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(a))


def candidates_for(resort, stations):
    lat, lon, elev = float(resort["latitude"]), float(resort["longitude"]), float(resort["elevation_m"])
    found = []
    for s in stations:
        km = km_between(lat, lon, s["latitude"], s["longitude"])
        if km <= MAX_KM:
            gap = s["elevation_m"] - elev
            found.append({**s, "distance_km": round(km, 1), "elevation_gap_m": round(gap),
                          "score": round(km + abs(gap) / 100, 1)})
    return sorted(found, key=lambda c: c["score"])[:CANDIDATES_PULLED]


def pull(station_id, first=FIRST_SEASON, last=LAST_SEASON):
    body = get(DATA_URL, {
        "dataset": "daily-summaries",
        "stations": station_id,
        "dataTypes": "SNOW,SNWD",
        "startDate": f"{first}-11-01",
        "endDate": f"{last + 1}-04-30",
        "format": "csv",
        "units": "standard",
    }, timeout=300).decode("utf-8")
    return list(csv.DictReader(io.StringIO(body)))


def season_day_count():
    days = 0
    for season in range(FIRST_SEASON, LAST_SEASON + 1):
        days += (date(season + 1, 4, 30) - date(season, 11, 1)).days + 1
    return days


def in_season(day):
    return int(day[5:7]) in (11, 12, 1, 2, 3, 4)


def raw_row(r):
    return {"station_id": r["STATION"], "date": r["DATE"],
            "snowfall": r.get("SNOW", ""), "snow_depth": r.get("SNWD", "")}


def pull_from_seed(seasons):
    """Pull only the stations already in the seed, for the given seasons. Used by CI."""
    with open(SEEDS_DIR / "resort_stations.csv", newline="", encoding="utf-8") as f:
        station_ids = sorted({row["station_id"] for row in csv.DictReader(f)})
    raw_rows = []
    for station_id in station_ids:
        rows = pull(station_id, min(seasons), max(seasons))
        raw_rows += [raw_row(r) for r in rows if in_season(r["DATE"])]
    write_csv(OUT_DIR / "daily_snow.csv", raw_rows)
    print(f"Pulled {len(station_ids)} stations; wrote {len(raw_rows):,} station days")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--from-seed", action="store_true",
                        help="skip matching; pull the stations in seeds/resort_stations.csv")
    parser.add_argument("--seasons", nargs="+", type=int, help="with --from-seed: seasons to pull")
    args = parser.parse_args()
    if args.from_seed:
        pull_from_seed(args.seasons or list(range(FIRST_SEASON, LAST_SEASON + 1)))
        return

    download_metadata()
    stations = read_stations()
    print(f"{len(stations):,} stations report snow depth for every season")
    total_days = season_day_count()

    matches, raw_rows, pulled = [], [], set()
    for resort in load_resorts():
        chosen = None
        for c in candidates_for(resort, stations):
            rows = [r for r in pull(c["id"]) if in_season(r["DATE"])]
            coverage = sum(1 for r in rows if r.get("SNWD")) / total_days
            print(f"{resort['name']}: {c['id']} {c['name']} {c['distance_km']} km, "
                  f"gap {c['elevation_gap_m']} m, coverage {coverage:.0%}")
            if coverage >= MIN_COVERAGE:
                chosen = {**c, "coverage": coverage, "rows": rows}
                break
        if not chosen:
            print(f"{resort['name']}: no station passes")
            continue
        matches.append({
            "resort_name": resort["name"],
            "station_id": chosen["id"],
            "station_name": chosen["name"],
            "station_network": "SNOTEL" if chosen["id"].startswith("USS") else "Cooperative or other",
            "distance_km": chosen["distance_km"],
            "elevation_gap_m": chosen["elevation_gap_m"],
            "snow_depth_coverage_pct": round(100 * chosen["coverage"]),
        })
        # Several resorts can share one station; keep its rows once.
        if chosen["id"] not in pulled:
            pulled.add(chosen["id"])
            raw_rows += [raw_row(r) for r in chosen["rows"]]

    write_csv(SEEDS_DIR / "resort_stations.csv", matches)
    write_csv(OUT_DIR / "daily_snow.csv", raw_rows)
    print(f"Matched {len(matches)} of {len(load_resorts())} resorts; wrote {len(raw_rows):,} station days")


if __name__ == "__main__":
    main()
