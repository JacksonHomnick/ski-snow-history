"""Copy the marts the dashboard needs from DuckDB into small CSV files in app/data/.

The dashboard reads these files, so it runs anywhere without the warehouse.
Run after `dbt build`:

    python app/export_marts.py
"""

from pathlib import Path

import duckdb

PROJECT_DIR = Path(__file__).resolve().parent.parent
OUT_DIR = PROJECT_DIR / "app" / "data"

QUERIES = {
    "dim_resort": "select * from dim_resort",
    "week_history": "select * from fct_resort_week_history",
    "best_weeks": "select * from mart_best_weeks",
    "enso_effect": "select * from mart_enso_effect",
    "source_agreement": "select * from mart_source_agreement",
    "resort_season": "select * from fct_resort_season",
    "oni_latest": """
        select season_code, center_year, oni_anomaly_c
        from stg_noaa__oni
        order by center_year desc, center_month desc
        limit 1
    """,
}


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(str(PROJECT_DIR / "ski_snow_history.duckdb"), read_only=True) as con:
        for name, query in QUERIES.items():
            frame = con.sql(query).df()
            frame.to_csv(OUT_DIR / f"{name}.csv", index=False)
            print(f"{name}: {len(frame):,} rows")


if __name__ == "__main__":
    main()
