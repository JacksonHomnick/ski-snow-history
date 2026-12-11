# Ski Snow History

A dbt and DuckDB project that models 20 seasons (2006 to 07 through 2025 to 26) of daily snow and weather for 32 Ikon and Epic ski resorts. It combines three public sources: modeled weather from Open Meteo, measured snow from NOAA weather stations, and NOAA's El Nino index. A Streamlit dashboard reads the results.

**Live dashboard:** [ski-snow-history.streamlit.app](https://ski-snow-history.streamlit.app) · **dbt docs and lineage:** [jacksonhomnick.github.io/ski-snow-history](https://jacksonhomnick.github.io/ski-snow-history/)

## What it found

**1. Which weeks are best at each resort?** (`mart_best_weeks`)
The best week depends on the region. The Sierra peaks in early January (Mammoth and Heavenly), and Palisades Tahoe in late February. Utah's Alta and Snowbird peak in mid February, and Vermont in mid to late February. Five of Colorado's seven resorts peak in mid April, which is real (March and April are Colorado's snowiest months up high), though some close by then; Steamboat peaks in late December and Keystone in mid February. The small mid Atlantic resorts peak between mid January and early February, and their natural snow never builds a base of 12 inches, so they run on snowmaking.

**2. How often does an East Coast trip get rained on?** (`fct_resort_week_history`)
Often. From December through March, an East resort week gets a quarter inch of rain or more in 53% of seasons. A West resort week, 3%.

**3. Does an El Nino winter help Utah or Vermont more?** (`mart_enso_effect`)
Neither. In El Nino winters, Utah and California average about 9% less snow than usual, while Vermont and Colorado barely change. La Nina winters run about 5 to 7% above average in Utah and California. These rest on only 7 El Nino and 8 La Nina seasons, so they're leanings, not rules. Fall 2026 reads +2.73 °C, a very strong El Nino.

**4. How far off is modeled snow from what a station measured?** (`mart_source_agreement`)
Far. Where a station sits near the resort's height, the model shows 45 to 70% of the measured base (Snowbird 0.45, Alta 0.50, Heavenly 0.68). The model works on a grid about 25 km wide, which smooths mountains away. Stations in valleys flip the ratio, because they get less snow than the slopes: Mammoth's station sits 828 m lower, and the model shows 6.4 times its depth. So the modeled data is good for timing (which weeks snow most) and weak for amounts.

## How it works

```
extract/ (Python)  →  data/raw/*.csv  →  staging  →  intermediate  →  marts  →  app/ (Streamlit)
```

| Source | Extract | What it gives |
|---|---|---|
| [Open Meteo](https://open-meteo.com) Historical Weather API | `extract/openmeteo.py` | Daily snowfall, rain, temperature, and wind, plus hourly snow depth, modeled at each resort's elevation |
| [NOAA GHCN Daily](https://www.ncei.noaa.gov/products/land-based-station/global-historical-climatology-network-daily) | `extract/ghcn.py` | Measured snowfall and snow depth at weather stations, including the SNOTEL mountain network |
| [NOAA Oceanic Nino Index](https://www.cpc.ncep.noaa.gov/products/analysis_monitoring/ensostuff/ONI_v5.php) | `extract/oni.py` | El Nino and La Nina strength by month since 1950 |

Each resort is matched to one station by a written rule (in `extract/ghcn.py`): stations within 50 km with snow depth records from 2006 through 2026, scored by distance plus 1 point per 100 m of elevation gap. The best of the top 3 that reported on at least 70% of season days wins. 31 of 32 resorts have a match; Tremblant, in Quebec, has none. The matches are committed in `seeds/resort_stations.csv`, so they can be reviewed.

### Models

| Layer | Models | Notes |
|---|---|---|
| Staging (views) | `stg_openmeteo__daily_weather`, `stg_openmeteo__hourly_snow_depth`, `stg_ghcn__daily_snow`, `stg_noaa__oni` | Rename, cast, and convert to US units; nothing else |
| Intermediate (views) | `int_openmeteo__daily_snow_depth`, `int_resort_daily_modeled`, `int_resort_daily_observed`, `int_enso_by_season` | Hourly depth to daily, sources to one row per resort per day, El Nino phase per season |
| Marts (tables) | `dim_resort`, `dim_date` | Resorts with regions and stations; season days with week of season and holiday flags |
| | `fct_resort_daily_snow` | One row per resort, day, and source. Incremental: later runs rebuild only the last 14 days and newer, since stations report late |
| | `fct_resort_season`, `fct_resort_week_history` | Season totals; 20 season summaries for each week of the season |
| | `mart_best_weeks`, `mart_source_agreement`, `mart_enso_effect` | One per question |
| Snapshot | `resorts_snapshot` | Type 2 history of the resort list |

### Tests

51 data tests and 2 unit tests, all passing on the full data:
- Generic tests: unique keys, not null, accepted values, and relationships from facts to dimensions.
- 6 custom SQL tests in `tests/`: snowfall between 0 and 60 inches a day, no negative depth or rain, season days only, at least 15 complete seasons per resort, and 3 best weeks for every resort.
- Unit tests on the season logic: January days belong to the season that started the November before, and each season takes its El Nino phase from December to February.
- A freshness check on the weather source.

CI (`.github/workflows/ci.yml`) builds and tests the whole project on a small sample on every push, since raw data isn't committed. On `main`, it also publishes the dbt docs site with the lineage graph to GitHub Pages.

## Run it

Needs Python 3.13 (dbt doesn't support newer versions yet).

```bash
python3.13 -m venv .venv
```

```bash
.venv/bin/pip install -r requirements.txt
```

Pull the data. The weather pull is 640 requests and takes about an hour on the free tier. It caches each answer, so a stopped run picks up where it left off.

```bash
.venv/bin/python -m extract.openmeteo
```

```bash
.venv/bin/python -m extract.ghcn
```

```bash
.venv/bin/python -m extract.oni
```

Build and test everything:

```bash
.venv/bin/dbt deps
```

```bash
.venv/bin/dbt build
```

To add the season in progress (the daily load), pull it fresh and build. Only new days get processed:

```bash
.venv/bin/python -m extract.openmeteo --current
```

```bash
.venv/bin/dbt build
```

Dashboard:

```bash
.venv/bin/python app/export_marts.py
```

```bash
.venv/bin/pip install -r app/requirements.txt
```

```bash
.venv/bin/streamlit run app/streamlit_app.py
```

## Limits

- Modeled snowfall undercounts mountain snow (question 4), so the best weeks ranking shows timing well and amounts poorly.
- Stations sit near resorts, not on them. Stations more than 500 m above or below their resort are flagged (`has_large_elevation_gap`).
- Week labels use a season without Feb 29; in leap seasons, weeks after February start a day earlier.
- The current season's station data isn't loaded daily yet; only the modeled weather is.

## Data credits

Weather data by [Open-Meteo.com](https://open-meteo.com), CC BY 4.0. Station data from NOAA's Global Historical Climatology Network Daily. El Nino index from the NOAA Climate Prediction Center.
