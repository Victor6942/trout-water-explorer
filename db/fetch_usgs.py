"""Fetch real stream gauge stations and daily max water temperatures from USGS NWIS.

Source: https://waterservices.usgs.gov/ (U.S. Geological Survey, National Water
Information System). No API key is needed.

Writes:
  db/data/stations.csv     one row per stream gauge with a water-temperature record
  db/data/daily_temps.csv  one row per station per day, with the day's max water temp (C)
"""

import csv
import re
import time
from pathlib import Path

import requests

DATA_DIR = Path(__file__).parent / "data"

STATES = ["WA", "OR", "CA", "ID", "MT", "WY", "UT", "CO", "NY", "PA", "ME", "MA", "NH", "VT"]

# The most recently completed summer at the time this script was written.
START_DATE = "2026-06-01"
END_DATE = "2026-09-30"

SITE_SERVICE = "https://waterservices.usgs.gov/nwis/site/"
DV_SERVICE = "https://waterservices.usgs.gov/nwis/dv/"


def fetch_with_retries(url, params, tries=4, timeout=60):
    """USGS's service is real but sometimes slow or resets the connection, so retry."""
    last_error = None
    for attempt in range(tries):
        try:
            response = requests.get(url, params=params, timeout=timeout)
            response.raise_for_status()
            return response.text
        except requests.RequestException as error:
            last_error = error
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"USGS request failed after {tries} tries: {last_error}")


FORMAT_CODE_RE = re.compile(r"^\d+[A-Za-z]+$")


def _is_format_line(fields):
    """True if every field looks like an RDB format code, e.g. '5s', '20d', '14n'."""
    return len(fields) > 0 and all(FORMAT_CODE_RE.match(f) for f in fields)


def parse_rdb(text):
    """Parse USGS's tab-separated RDB format into a list of dict rows.

    A multi-site request can come back as more than one RDB block, each with
    its own header line followed by a format-code line (e.g. when sites report
    different parameter columns). We detect a header by checking whether the
    *next* line is a format-code line, so a later block's header is treated
    as a new header instead of being read in as a bogus data row.
    """
    lines = [line for line in text.splitlines() if line and not line.startswith("#")]
    rows = []
    header = None
    i = 0
    while i < len(lines):
        fields = lines[i].split("\t")
        next_fields = lines[i + 1].split("\t") if i + 1 < len(lines) else None
        if next_fields is not None and len(next_fields) == len(fields) and _is_format_line(next_fields):
            header = fields
            i += 2  # skip this header line and the format-code line after it
            continue
        if header is None:
            i += 1
            continue
        rows.append(dict(zip(header, fields)))
        i += 1
    return rows


def fetch_stations_for_state(state):
    text = fetch_with_retries(
        SITE_SERVICE,
        {
            "format": "rdb",
            "stateCd": state,
            "siteType": "ST",
            "hasDataTypeCd": "dv",
            "parameterCd": "00010",
        },
    )
    rows = parse_rdb(text)
    stations = []
    for row in rows:
        site_no = row.get("site_no")
        lat = row.get("dec_lat_va")
        lon = row.get("dec_long_va")
        if not site_no or not lat or not lon:
            continue
        stations.append(
            {
                "station_id": site_no,
                "station_name": row.get("station_nm", ""),
                "state": state,
                "lat": lat,
                "lon": lon,
            }
        )
    return stations


def chunked(items, size):
    for i in range(0, len(items), size):
        yield items[i : i + size]


def fetch_daily_temps_for_sites(site_nos):
    """Fetch summer daily max water temperature for a batch of site numbers."""
    text = fetch_with_retries(
        DV_SERVICE,
        {
            "format": "rdb",
            "sites": ",".join(site_nos),
            "startDT": START_DATE,
            "endDT": END_DATE,
            "parameterCd": "00010",
            "statCd": "00001",  # daily maximum
        },
    )
    rows = parse_rdb(text)
    readings = []
    for row in rows:
        site_no = row.get("site_no")
        date = row.get("datetime")
        if not site_no or not date:
            continue
        # the value column name is dynamic, like "164959_00010_00001"
        value_col = next(
            (c for c in row if c.endswith("_00010_00001")),
            None,
        )
        if value_col is None:
            continue
        value = row.get(value_col)
        if not value:
            continue
        readings.append({"station_id": site_no, "date": date, "max_temp_c": value})
    return readings


def main():
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    all_stations = []
    for state in STATES:
        stations = fetch_stations_for_state(state)
        print(f"{state}: {len(stations)} stations with water-temperature records")
        all_stations.extend(stations)

    with open(DATA_DIR / "stations.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["station_id", "station_name", "state", "lat", "lon"])
        writer.writeheader()
        writer.writerows(all_stations)
    print(f"Wrote {len(all_stations)} stations to db/data/stations.csv")

    all_readings = []
    site_nos = [s["station_id"] for s in all_stations]
    for batch in chunked(site_nos, 80):
        readings = fetch_daily_temps_for_sites(batch)
        all_readings.extend(readings)
        print(f"  fetched {len(readings)} daily readings for a batch of {len(batch)} stations")

    with open(DATA_DIR / "daily_temps.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["station_id", "date", "max_temp_c"])
        writer.writeheader()
        writer.writerows(all_readings)
    print(f"Wrote {len(all_readings)} daily readings to db/data/daily_temps.csv")


if __name__ == "__main__":
    main()
