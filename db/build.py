"""Build db/database.duckdb from the CSV files in db/data/.

Run this after fetch_usgs.py and fetch_gbif.py have written their CSV files,
or any time the CSV files change. This script never calls the internet; it
only reads db/data/ and writes db/database.duckdb.
"""

from pathlib import Path

import duckdb

DB_DIR = Path(__file__).parent
DATA_DIR = DB_DIR / "data"
DB_PATH = DB_DIR / "database.duckdb"


def main():
    if DB_PATH.exists():
        DB_PATH.unlink()

    con = duckdb.connect(str(DB_PATH))

    con.execute(
        """
        CREATE TABLE stations AS
        SELECT
            station_id,
            station_name,
            state,
            CAST(lat AS DOUBLE) AS lat,
            CAST(lon AS DOUBLE) AS lon
        FROM read_csv_auto(?, header=true)
        """,
        [str(DATA_DIR / "stations.csv")],
    )

    # A few USGS readings carry a text quality code (e.g. "Eqp" for equipment
    # malfunction) instead of a number. TRY_CAST turns those into NULL instead
    # of erroring, and we drop them because they are not a real temperature.
    raw_count = con.execute(
        "SELECT COUNT(*) FROM read_csv_auto(?, header=true)",
        [str(DATA_DIR / "daily_temps.csv")],
    ).fetchone()[0]
    con.execute(
        """
        CREATE TABLE daily_temps AS
        SELECT
            station_id,
            CAST(date AS DATE) AS date,
            TRY_CAST(max_temp_c AS DOUBLE) AS max_temp_c
        FROM read_csv_auto(?, header=true)
        WHERE TRY_CAST(max_temp_c AS DOUBLE) IS NOT NULL
        """,
        [str(DATA_DIR / "daily_temps.csv")],
    )
    kept_count = con.execute("SELECT COUNT(*) FROM daily_temps").fetchone()[0]
    print(f"daily_temps.csv: {raw_count} rows read, {raw_count - kept_count} dropped (non-numeric reading), {kept_count} kept")

    con.execute(
        """
        CREATE TABLE sightings AS
        SELECT
            CAST(species_id AS INTEGER) AS species_id,
            state,
            CAST(lat AS DOUBLE) AS lat,
            CAST(lon AS DOUBLE) AS lon,
            event_date
        FROM read_csv_auto(?, header=true)
        """,
        [str(DATA_DIR / "sightings.csv")],
    )

    con.execute(
        """
        CREATE TABLE species AS
        SELECT
            CAST(species_id AS INTEGER) AS species_id,
            common_name,
            scientific_name,
            CAST(max_temp_c AS DOUBLE) AS max_temp_c,
            threshold_note
        FROM read_csv_auto(?, header=true)
        """,
        [str(DATA_DIR / "species.csv")],
    )

    con.execute(
        """
        CREATE TABLE state_species AS
        SELECT
            state,
            CAST(species_id AS INTEGER) AS species_id,
            status
        FROM read_csv_auto(?, header=true)
        """,
        [str(DATA_DIR / "state_species.csv")],
    )

    counts = {
        table: con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        for table in ["stations", "daily_temps", "sightings", "species", "state_species"]
    }
    for table, count in counts.items():
        print(f"{table}: {count} rows")

    con.close()
    print(f"Built {DB_PATH}")


if __name__ == "__main__":
    main()
