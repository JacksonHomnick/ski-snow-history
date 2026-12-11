"""Pull NOAA's Oceanic Nino Index (ONI): El Nino and La Nina strength by month.

The source is a text table with columns SEAS YR TOTAL ANOM. Each row is a
3 month window, such as DJF (Dec, Jan, Feb), labeled with the year of its
middle month. This writes it unchanged as data/raw/noaa/oni.csv.

    python -m extract.oni
"""

from extract.common import RAW_DIR, get, write_csv

URL = "https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt"


def main():
    lines = get(URL).decode("utf-8").splitlines()
    rows = []
    for line in lines[1:]:
        parts = line.split()
        if len(parts) == 4:
            rows.append({"season_code": parts[0], "year": parts[1],
                         "total_c": parts[2], "anomaly_c": parts[3]})
    write_csv(RAW_DIR / "noaa" / "oni.csv", rows)
    print(f"Wrote {len(rows)} rows, {rows[0]['year']} to {rows[-1]['year']}")


if __name__ == "__main__":
    main()
