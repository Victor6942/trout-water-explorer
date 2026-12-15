"""Fetch real historical trout occurrence records from GBIF.

Source: https://api.gbif.org/v1/occurrence/search (Global Biodiversity
Information Facility). No API key is needed.

Writes:
  db/data/sightings.csv  one row per occurrence record, with species, date, and
                         coordinates
"""

import csv
import time
from pathlib import Path

import requests

DATA_DIR = Path(__file__).parent / "data"

SPECIES = {
    1: "Salvelinus fontinalis",  # Brook Trout
    2: "Salmo trutta",  # Brown Trout
    3: "Oncorhynchus mykiss",  # Rainbow Trout
    4: "Oncorhynchus clarkii",  # Cutthroat Trout
    5: "Salvelinus confluentus",  # Bull Trout
}

# Full state names, since GBIF's stateProvince field uses them, not abbreviations.
STATE_NAMES = {
    "WA": "Washington",
    "OR": "Oregon",
    "CA": "California",
    "ID": "Idaho",
    "MT": "Montana",
    "WY": "Wyoming",
    "UT": "Utah",
    "CO": "Colorado",
    "NY": "New York",
    "PA": "Pennsylvania",
    "ME": "Maine",
    "MA": "Massachusetts",
    "NH": "New Hampshire",
    "VT": "Vermont",
}

OCCURRENCE_SERVICE = "https://api.gbif.org/v1/occurrence/search"
PAGE_SIZE = 300
MAX_RECORDS_PER_QUERY = 300  # keep the table small enough for a free Render instance


def fetch_with_retries(params, tries=3, timeout=30):
    last_error = None
    for attempt in range(tries):
        try:
            response = requests.get(OCCURRENCE_SERVICE, params=params, timeout=timeout)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as error:
            last_error = error
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"GBIF request failed after {tries} tries: {last_error}")


def fetch_sightings_for(species_id, scientific_name, state_abbr, state_name):
    data = fetch_with_retries(
        {
            "scientificName": scientific_name,
            "country": "US",
            "stateProvince": state_name,
            "hasCoordinate": "true",
            "limit": min(PAGE_SIZE, MAX_RECORDS_PER_QUERY),
        }
    )
    rows = []
    for record in data.get("results", []):
        lat = record.get("decimalLatitude")
        lon = record.get("decimalLongitude")
        event_date = record.get("eventDate")
        if lat is None or lon is None:
            continue
        rows.append(
            {
                "species_id": species_id,
                "state": state_abbr,
                "lat": lat,
                "lon": lon,
                "event_date": event_date or "",
            }
        )
    return rows


def main():
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    all_rows = []
    for species_id, scientific_name in SPECIES.items():
        for state_abbr, state_name in STATE_NAMES.items():
            rows = fetch_sightings_for(species_id, scientific_name, state_abbr, state_name)
            all_rows.extend(rows)
            print(f"{scientific_name} in {state_name}: {len(rows)} sightings")

    with open(DATA_DIR / "sightings.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["species_id", "state", "lat", "lon", "event_date"])
        writer.writeheader()
        writer.writerows(all_rows)
    print(f"Wrote {len(all_rows)} sightings to db/data/sightings.csv")


if __name__ == "__main__":
    main()
