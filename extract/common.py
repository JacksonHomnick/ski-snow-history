"""Shared paths and helpers for the extract scripts."""

import csv
import json
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import certifi

PROJECT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_DIR / "data" / "raw"
SEEDS_DIR = PROJECT_DIR / "seeds"

FIRST_SEASON = 2006  # the 2006 to 07 season
LAST_SEASON = 2025   # the 2025 to 26 season

# The python.org build of Python ships without root certificates, so use certifi's.
SSL_CONTEXT = ssl.create_default_context(cafile=certifi.where())


def season_range(season):
    """A season starts Nov 1 of its first year and ends Apr 30 of the next."""
    return f"{season}-11-01", f"{season + 1}-04-30"


def load_resorts():
    with open(SEEDS_DIR / "resorts.csv", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def get(url, params=None, timeout=120, tries=6):
    """GET a URL and return the body as bytes, waiting and retrying on rate limits."""
    if params:
        url = url + "?" + urllib.parse.urlencode(params)
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=timeout, context=SSL_CONTEXT) as response:
                return response.read()
        except urllib.error.HTTPError as error:
            if error.code not in (429, 500, 502, 503, 504) or attempt == tries - 1:
                raise
            # 429 means the free tier's hourly allowance is used up; it refills within the hour.
            wait = 300 if error.code == 429 else 10 * (attempt + 1)
            print(f"  HTTP {error.code}, waiting {wait} s")
            time.sleep(wait)
        except OSError as error:
            if attempt == tries - 1:
                raise
            print(f"  {error}, retrying")
            time.sleep(10 * (attempt + 1))


def get_json(url, params=None, **kwargs):
    return json.loads(get(url, params, **kwargs))


def write_csv(path, rows, fieldnames=None):
    """Replace the file with these rows. A missing value is written as an empty cell."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames or list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
