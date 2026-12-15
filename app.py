import marimo

__generated_with = "0.25.1"
app = marimo.App()


@app.cell
def _():
    import json
    import math
    import os

    import altair as alt
    import anywidget
    import duckdb
    import marimo as mo
    import pandas as pd
    import plotly.graph_objects as go
    import requests
    import traitlets
    from dotenv import load_dotenv

    _ = load_dotenv()  # reads OPENROUTER_API_KEY from a local .env file, if there is one
    return alt, anywidget, duckdb, go, json, math, mo, os, pd, requests, traitlets


@app.cell
def _(duckdb, mo, os):
    db_path = "db/database.duckdb"
    if not os.path.exists(db_path):
        mo.stop(True, mo.md(f"**No database found at `{db_path}`.** Run `uv run python db/build.py` first.").callout(kind="danger"))
    con = duckdb.connect(db_path, read_only=True)
    return (con,)


@app.cell
def _(mo):
    # Inline SVG (sky, mountains, river, fly-fishing flies) used as a decorative banner behind the title; no image files needed.
    _banner_svg = """
    <svg viewBox="0 0 1200 260" preserveAspectRatio="none" style="width:100%; height:260px; display:block;">
      <defs>
        <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#bfe3f0"/>
          <stop offset="100%" stop-color="#e8f6fa"/>
        </linearGradient>
        <linearGradient id="river" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#4a90a4"/>
          <stop offset="100%" stop-color="#2f6e82"/>
        </linearGradient>
      </defs>
      <rect x="0" y="0" width="1200" height="260" fill="url(#sky)"/>
      <polygon points="0,170 180,40 360,170" fill="#7c8a9e"/>
      <polygon points="260,170 460,20 660,170" fill="#8e9bae"/>
      <polygon points="560,170 760,50 980,170" fill="#7c8a9e"/>
      <polygon points="850,170 1050,60 1200,170" fill="#8e9bae"/>
      <polygon points="150,170 180,120 210,170" fill="#ffffff" opacity="0.7"/>
      <polygon points="430,170 460,80 490,170" fill="#ffffff" opacity="0.7"/>
      <polygon points="730,170 760,90 790,170" fill="#ffffff" opacity="0.7"/>
      <polygon points="1020,170 1050,100 1080,170" fill="#ffffff" opacity="0.7"/>
      <path d="M0,170 C250,210 300,190 500,215 C750,240 850,210 1200,230 L1200,260 L0,260 Z" fill="url(#river)"/>
      <path d="M50,195 C300,215 400,205 650,220" stroke="#cfeef7" stroke-width="3" fill="none" opacity="0.5"/>
      <path d="M150,215 C400,230 550,222 850,238" stroke="#cfeef7" stroke-width="3" fill="none" opacity="0.5"/>
      <g stroke="#3a2e26" stroke-width="2.5" fill="none" opacity="0.9" transform="translate(760,35) scale(1.6) rotate(10)">
        <path d="M0,0 q25,-18 45,2" />
        <circle cx="0" cy="0" r="3" fill="#3a2e26"/>
        <path d="M5,2 l18,10 M5,2 l20,2 M5,2 l15,-8" stroke="#c45a2e"/>
      </g>
      <g stroke="#3a2e26" stroke-width="2.5" fill="none" opacity="0.9" transform="translate(960,70) scale(1.6) rotate(-15)">
        <path d="M0,0 q25,-18 45,2" />
        <circle cx="0" cy="0" r="3" fill="#3a2e26"/>
        <path d="M5,2 l18,10 M5,2 l20,2 M5,2 l15,-8" stroke="#d8c04a"/>
      </g>
      <g stroke="#3a2e26" stroke-width="2.5" fill="none" opacity="0.9" transform="translate(1110,35) scale(1.6) rotate(20)">
        <path d="M0,0 q25,-18 45,2" />
        <circle cx="0" cy="0" r="3" fill="#3a2e26"/>
        <path d="M5,2 l18,10 M5,2 l20,2 M5,2 l15,-8" stroke="#5a8a3c"/>
      </g>
    </svg>
    """
    _title_html = f"""
    <div style="position: relative; margin-bottom: 1rem;">
      {_banner_svg}
      <div style="position: absolute; inset: 0; display: flex; flex-direction: column; justify-content: center; padding: 0 2rem; background: rgba(0,0,0,0.15);">
        <h1 style="color: white; text-shadow: 0 2px 6px rgba(0,0,0,0.6); margin: 0; font-size: 2.25rem;">Trout Water Explorer</h1>
        <p style="color: white; text-shadow: 0 1px 4px rgba(0,0,0,0.6); margin: 0.4rem 0 0 0; max-width: 32rem;">
          Pick a state and a stream gauge. You will see this summer's water
          temperatures, which trout species could survive there, and real
          historical trout sightings nearby.
        </p>
      </div>
    </div>
    """
    mo.Html(_title_html)
    return


@app.function
def c_to_f(celsius):
    """USGS and our species thresholds are stored in Celsius; this converts for display only."""
    return celsius * 9 / 5 + 32


@app.class_definition
class GaugeMapWidget(anywidget.AnyWidget):
    """A Plotly map that reports which marker was clicked, since marimo's
    built-in map plot never sends click events back to the app."""

    _esm = """
    export async function render({ model, el }) {
      const Plotly = (await import("https://esm.sh/plotly.js-dist-min@2.35.2")).default;

      const div = document.createElement("div");
      div.style.width = "100%";
      div.style.height = "500px";
      el.appendChild(div);

      const trace = {
        type: "scattermap",
        lat: model.get("lats"),
        lon: model.get("lons"),
        mode: "markers",
        marker: { size: model.get("sizes"), color: model.get("colors") },
        hovertext: model.get("hover_text"),
        hovertemplate: "%{hovertext}<extra></extra>",
      };
      const layout = {
        map: {
          style: "white-bg",
          center: { lat: model.get("center_lat"), lon: model.get("center_lon") },
          zoom: 6,
          layers: [
            {
              below: "traces",
              sourcetype: "raster",
              sourceattribution: "Esri, Maxar, Earthstar Geographics",
              source: ["https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"],
            },
          ],
        },
        margin: { l: 0, r: 0, t: 0, b: 0 },
      };
      await Plotly.newPlot(div, [trace], layout, { displaylogo: false });

      // this is the part marimo's own map component can't do: tell Python which dot was clicked
      div.on("plotly_click", (data) => {
        if (!data || !data.points || !data.points.length) return;
        model.set("clicked_index", data.points[0].pointIndex);
        model.save_changes();
      });
    }
    """

    lats = traitlets.List([]).tag(sync=True)
    lons = traitlets.List([]).tag(sync=True)
    hover_text = traitlets.List([]).tag(sync=True)
    colors = traitlets.List([]).tag(sync=True)
    sizes = traitlets.List([]).tag(sync=True)
    center_lat = traitlets.Float(0.0).tag(sync=True)
    center_lon = traitlets.Float(0.0).tag(sync=True)
    clicked_index = traitlets.Int(-1).tag(sync=True)


@app.cell
def _(con, mo):
    state_rows = con.execute("SELECT DISTINCT state FROM stations ORDER BY state").fetchall()
    state_list = []
    for row in state_rows:
        state_list.append(row[0])

    state_dropdown = mo.ui.dropdown(options=state_list, value=state_list[0], label="State")
    state_dropdown
    return (state_dropdown,)


@app.cell
def _(mo):
    mo.md("""
    Click a dot on the map, or a row in the table, to pick a stream gauge. It will turn red and stay selected. Scroll on the map to zoom, drag to pan.
    """)
    return


@app.cell
def _(mo):
    # shared across the map widget and the table, so clicking either one picks the gauge
    get_selected_id, set_selected_id = mo.state(None)
    return get_selected_id, set_selected_id


@app.cell
def _(con, state_dropdown):
    _rows = con.execute(
        """
        SELECT s.station_id, s.station_name, s.lat, s.lon, AVG(dt.max_temp_c) AS avg_temp_c
        FROM stations s
        LEFT JOIN daily_temps dt ON dt.station_id = s.station_id
        WHERE s.state = ?
        GROUP BY s.station_id, s.station_name, s.lat, s.lon
        ORDER BY s.station_name
        """,
        [state_dropdown.value],
    ).fetchall()

    map_station_ids = []
    map_station_names = []
    map_lats = []
    map_lons = []
    map_hover_text = []
    table_rows = []
    for _row in _rows:
        station_id, station_name, lat, lon, avg_temp_c = _row
        map_station_ids.append(station_id)
        map_station_names.append(station_name)
        map_lats.append(lat)
        map_lons.append(lon)
        if avg_temp_c is None:
            map_hover_text.append(station_name + "<br>No summer temperature data")
            avg_temp_display = "No data"
        else:
            map_hover_text.append(station_name + f"<br>Avg summer max: {c_to_f(avg_temp_c):.1f} F")
            avg_temp_display = f"{c_to_f(avg_temp_c):.1f} F"
        table_rows.append({"station_id": station_id, "Station": station_name, "Avg summer max": avg_temp_display})
    return (
        map_hover_text,
        map_lats,
        map_lons,
        map_station_ids,
        map_station_names,
        table_rows,
    )


@app.cell
def _(mo, set_selected_id, table_rows):
    def _on_table_change(value):
        if value:
            set_selected_id(value[0]["station_id"])

    station_table = mo.ui.table(
        table_rows,
        selection="single",
        initial_selection=[0],
        hidden_columns=["station_id"],
        show_download=False,
        page_size=5,
        label="Stream gauges",
        on_change=_on_table_change,
    )
    station_table
    return (station_table,)


@app.cell
def _(get_selected_id, map_station_ids, map_station_names):
    # the map widget's clicks and the table's clicks both flow through this
    # shared state, so the detail card below always agrees on which gauge is picked
    _candidate = get_selected_id()
    if _candidate in map_station_ids:
        selected_station_id = _candidate
    else:
        selected_station_id = map_station_ids[0]
    selected_station_name = map_station_names[map_station_ids.index(selected_station_id)]
    return selected_station_id, selected_station_name


@app.cell
def _(
    GaugeMapWidget,
    map_hover_text,
    map_lats,
    map_lons,
    map_station_ids,
    mo,
    selected_station_id,
):
    center_lat = sum(map_lats) / len(map_lats)
    center_lon = sum(map_lons) / len(map_lons)

    # the selected gauge is drawn bigger and red so it is clearly marked
    marker_colors = []
    marker_sizes = []
    for map_id in map_station_ids:
        if map_id == selected_station_id:
            marker_colors.append("#FF3131")
            marker_sizes.append(20)
        else:
            marker_colors.append("#39FF14")
            marker_sizes.append(13)

    map_widget = GaugeMapWidget(
        lats=map_lats,
        lons=map_lons,
        hover_text=map_hover_text,
        colors=marker_colors,
        sizes=marker_sizes,
        center_lat=center_lat,
        center_lon=center_lon,
    )
    wrapped_map = mo.ui.anywidget(map_widget)
    wrapped_map
    return (wrapped_map,)


@app.cell
def _(map_station_ids, set_selected_id, wrapped_map):
    # this is the new part: a real click on a map dot reaches Python here
    _clicked_index = wrapped_map.clicked_index
    if 0 <= _clicked_index < len(map_station_ids):
        set_selected_id(map_station_ids[_clicked_index])
    return


@app.cell
def _(state_dropdown):
    selected_state = state_dropdown.value
    return (selected_state,)


@app.cell
def _(requests):
    def fetch_live_temp_c(station_id):
        """Ask USGS for the most recent real-time water temperature, if this gauge reports one."""
        url = "https://waterservices.usgs.gov/nwis/iv/"
        params = {"format": "json", "sites": station_id, "parameterCd": "00010", "siteStatus": "all"}
        try:
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            time_series = response.json()["value"]["timeSeries"]
        except Exception:
            return None, None
        if not time_series:
            return None, None
        values = time_series[0]["values"][0]["value"]
        if not values:
            return None, None
        latest = values[-1]
        return float(latest["value"]), latest["dateTime"]

    return (fetch_live_temp_c,)


@app.cell
def _(
    con,
    fetch_live_temp_c,
    mo,
    selected_state,
    selected_station_id,
    selected_station_name,
):
    avg_row = con.execute(
        "SELECT AVG(max_temp_c), MAX(max_temp_c) FROM daily_temps WHERE station_id = ?",
        [selected_station_id],
    ).fetchone()
    summer_avg_c, summer_max_c = avg_row

    live_temp_c, live_time = fetch_live_temp_c(selected_station_id)

    card_lines = [f"### {selected_station_name}"]
    if summer_avg_c is None:
        card_lines.append("No summer temperature readings for this gauge.")
    else:
        card_lines.append(f"- Summer (Jun-Sep) average max temperature: **{c_to_f(summer_avg_c):.1f} F**")
        card_lines.append(f"- Summer (Jun-Sep) highest temperature: **{c_to_f(summer_max_c):.1f} F**")

    if live_temp_c is None:
        card_lines.append("- Live reading right now: **unavailable for this gauge** (USGS does not report one)")
    else:
        card_lines.append(f"- Live reading right now: **{c_to_f(live_temp_c):.1f} F** (USGS, {live_time})")

    species_rows = con.execute(
        """
        SELECT sp.common_name, sp.max_temp_c
        FROM species sp
        JOIN state_species ss ON ss.species_id = sp.species_id
        WHERE ss.state = ?
        ORDER BY sp.common_name
        """,
        [selected_state],
    ).fetchall()

    ok_species = []
    warm_species = []
    for species_common_name, species_threshold_c in species_rows:
        if summer_avg_c is not None and summer_avg_c <= species_threshold_c:
            ok_species.append(species_common_name)
        elif summer_avg_c is not None:
            warm_species.append(species_common_name)

    if summer_avg_c is None:
        card_lines.append("- Not enough temperature data here to judge species.")
    else:
        card_lines.append("- Likely OK on average: " + (", ".join(ok_species) if ok_species else "none"))
        card_lines.append("- Likely too warm on average: " + (", ".join(warm_species) if warm_species else "none"))
    card_lines.append("\n*(See the detailed table below for day-by-day counts.)*")

    selected_gauge_card = mo.md("\n".join(card_lines)).callout(kind="info")
    selected_gauge_card
    return


@app.cell
def _(mo):
    mo.md("""
    ## Which trout could survive here?

    This table joins the `species` table (temperature thresholds), the
    `state_species` table (native vs. introduced), the `daily_temps`
    table (how many days this summer passed each species' threshold at
    this gauge), and the `sightings` table (real historical trout
    records in this state). The `?` placeholders below are filled in
    with the gauge and state you picked above, never by pasting your
    selection into the SQL text.
    """)
    return


@app.cell
def _(con, mo, selected_state, selected_station_id):
    species_before_count = con.execute("SELECT COUNT(*) FROM species").fetchone()[0]

    join_rows = con.execute(
        """
        SELECT
            sp.common_name,
            sp.scientific_name,
            sp.max_temp_c,
            ss.status,
            COUNT(dt.max_temp_c) AS days_with_data,
            SUM(CASE WHEN dt.max_temp_c > sp.max_temp_c THEN 1 ELSE 0 END) AS days_exceeding,
            COALESCE(sc.sighting_count, 0) AS sighting_count
        FROM species sp
        JOIN state_species ss ON ss.species_id = sp.species_id
        LEFT JOIN daily_temps dt ON dt.station_id = ?
        LEFT JOIN (
            SELECT species_id, state, COUNT(*) AS sighting_count
            FROM sightings
            GROUP BY species_id, state
        ) sc ON sc.species_id = sp.species_id AND sc.state = ss.state
        WHERE ss.state = ?
        GROUP BY sp.common_name, sp.scientific_name, sp.max_temp_c, ss.status, sc.sighting_count
        ORDER BY days_exceeding ASC
        """,
        [selected_station_id, selected_state],
    ).fetchall()

    join_columns = ["common_name", "scientific_name", "threshold_f", "status", "days_with_data", "days_exceeding", "sighting_count"]
    join_table = []
    for join_row in join_rows:
        join_record = {}
        i = 0
        while i < len(join_columns):
            column_name = join_columns[i]
            column_value = join_row[i]
            if column_name == "threshold_f":
                column_value = round(c_to_f(column_value), 1)
            join_record[column_name] = column_value
            i += 1
        join_table.append(join_record)

    join_counts_md = mo.md(f"Row counts for this join: {species_before_count} species before the join, {len(join_table)} rows after filtering to {selected_state}.")
    join_counts_md
    return (join_table,)


@app.cell
def _(join_table, mo):
    mo.ui.table(join_table)
    return


@app.cell
def _(mo):
    mo.md("""
    ## Daily water temperature this summer
    """)
    return


@app.cell
def _(con, selected_station_id):
    temp_rows = con.execute(
        "SELECT date, max_temp_c FROM daily_temps WHERE station_id = ? ORDER BY date",
        [selected_station_id],
    ).fetchall()

    temp_table = []
    for temp_row in temp_rows:
        temp_table.append({"date": temp_row[0], "max_temp_f": c_to_f(temp_row[1])})
    return (temp_table,)


@app.cell
def _(alt, mo, pd, temp_table):
    if not temp_table:
        temp_chart = mo.md("No daily temperature data for this gauge.").callout(kind="warn")
    else:
        temp_df = pd.DataFrame(temp_table)
        temp_chart = (
            alt.Chart(temp_df)
            .mark_line()
            .encode(x="date:T", y="max_temp_f:Q")
            .properties(title="Daily max water temperature (F)")
        )
    temp_chart
    return


@app.cell
def _(mo):
    mo.md("""
    ## Ask a question in plain English

    Two kinds of questions work here:

    - **Habitat**: "Where could bull trout survive in Montana?" The AI
      pulls out a state and a species, then those two values become `?`
      parameters in a SQL query that finds gauges with the fewest days
      over that species' temperature threshold.
    - **Catch mode**: "I'm in Portland, Oregon, where should I go catch
      fish?" The AI pulls out the place name (and a species, if you
      named one). A free geocoding service turns the place name into
      coordinates, and the app finds the nearest *real* gauges from our
      own `stations` table, then reuses the same thermal-suitability
      logic to recommend a species. The AI never writes SQL itself, and
      it only ever picks from our own list of 14 states and 5 species.
      Any bait/lure tip it gives is general AI knowledge, not something
      pulled from our verified data, and is always labeled as such.
    """)
    return


@app.cell
def _(mo):
    question_input = mo.ui.text(
        placeholder="I'm in Portland, Oregon, where should I go catch fish?",
        full_width=True,
        label="Your question",
    )
    ask_button = mo.ui.run_button(label="Ask the AI")
    mo.hstack([question_input, ask_button])
    return ask_button, question_input


@app.cell
def _(requests):
    def geocode_place(place_text):
        """Turn a typed place name into real coordinates using OpenStreetMap's free Nominatim service."""
        url = "https://nominatim.openstreetmap.org/search"
        params = {"q": place_text, "format": "json", "limit": 1, "addressdetails": 1, "countrycodes": "us"}
        headers = {"User-Agent": "trout-water-explorer-student-project"}
        try:
            response = requests.get(url, params=params, headers=headers, timeout=10)
            response.raise_for_status()
            results = response.json()
        except Exception:
            return None, None, None
        if not results:
            return None, None, None
        result = results[0]
        place_lat = float(result["lat"])
        place_lon = float(result["lon"])
        place_state_full = result.get("address", {}).get("state")
        return place_lat, place_lon, place_state_full

    return (geocode_place,)


@app.cell
def _(math):
    def haversine_miles(lat1, lon1, lat2, lon2):
        """Real-world distance in miles between two lat/lon points."""
        radius_miles = 3958.8
        lat1_rad = math.radians(lat1)
        lat2_rad = math.radians(lat2)
        dlat = math.radians(lat2 - lat1)
        dlon = math.radians(lon2 - lon1)
        a = math.sin(dlat / 2) ** 2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon / 2) ** 2
        c = 2 * math.asin(math.sqrt(a))
        return radius_miles * c

    return (haversine_miles,)


@app.cell
def _():
    # Full state names, since the geocoding service returns these, not our postal codes.
    STATE_FULL_NAMES = {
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
    return (STATE_FULL_NAMES,)


@app.cell
def _(
    STATE_FULL_NAMES,
    ask_button,
    con,
    geocode_place,
    haversine_miles,
    json,
    mo,
    os,
    question_input,
    requests,
):
    if ask_button.value:
        species_name_rows = con.execute("SELECT common_name FROM species ORDER BY common_name").fetchall()
        species_names = []
        for species_name_row in species_name_rows:
            species_names.append(species_name_row[0])

        state_code_rows = con.execute("SELECT DISTINCT state FROM stations ORDER BY state").fetchall()
        state_codes = []
        for state_code_row in state_code_rows:
            state_codes.append(state_code_row[0])

        system_prompt = (
            "You read a question about trout fishing or trout habitat and reply with ONLY compact JSON, no prose. "
            "Fields: "
            '"mode": either "habitat" (the user asks where a species COULD survive) or "catch" '
            "(the user asks where THEY should go fishing, or wants bait/lure advice); "
            '"state": a US state postal code from this list if clearly named, else null: ' + ", ".join(state_codes) + "; "
            '"species": a trout common name from this list if clearly named, else null: ' + ", ".join(species_names) + "; "
            '"location_text": the raw place name the user mentioned (a city, river, or region), else null. '
            'Example: {"mode": "catch", "state": null, "species": null, "location_text": "Portland, Oregon"}'
        )

        api_key = os.environ.get("OPENROUTER_API_KEY")
        if not api_key:
            ai_output = mo.md("**No `OPENROUTER_API_KEY` set.** Add it to your `.env` file to use this feature.").callout(kind="danger")
        else:
            response = requests.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers={"Authorization": "Bearer " + api_key},
                json={
                    "model": os.environ.get("OPENROUTER_MODEL", "openai/gpt-4o-mini"),
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": question_input.value},
                    ],
                },
                timeout=30,
            )
            response.raise_for_status()
            reply_text = response.json()["choices"][0]["message"]["content"]
            parsed = json.loads(reply_text)
            ai_mode = parsed.get("mode", "habitat")
            ai_state = parsed.get("state")
            ai_species = parsed.get("species")
            location_text = parsed.get("location_text")

            if ai_mode == "catch":
                if not location_text:
                    ai_output = mo.md("Tell me a place name (like a city or river) so I can find nearby gauges.").callout(kind="warn")
                else:
                    place_lat, place_lon, place_state_full = geocode_place(location_text)
                    if place_lat is None:
                        ai_output = mo.md(f'Could not find a location for "{location_text}". Try a more specific place name.').callout(kind="warn")
                    else:
                        catch_state = None
                        for state_code, state_full_name in STATE_FULL_NAMES.items():
                            if state_full_name == place_state_full:
                                catch_state = state_code
                        if catch_state is None and ai_state in state_codes:
                            catch_state = ai_state

                        if catch_state is None:
                            ai_output = mo.md(f'"{location_text}" does not look like it is in one of our 14 states, so I do not have real data for it.').callout(kind="warn")
                        else:
                            nearby_rows = con.execute(
                                "SELECT station_id, station_name, lat, lon FROM stations WHERE state = ?",
                                [catch_state],
                            ).fetchall()

                            nearby_with_distance = []
                            for nearby_id, nearby_name, nearby_lat, nearby_lon in nearby_rows:
                                distance_miles = haversine_miles(place_lat, place_lon, nearby_lat, nearby_lon)
                                nearby_with_distance.append((distance_miles, nearby_id, nearby_name))
                            nearby_with_distance.sort()
                            nearest_five = nearby_with_distance[:5]

                            species_totals = {}
                            nearby_table = []
                            for distance_miles, nearby_id, nearby_name in nearest_five:
                                suitability_rows = con.execute(
                                    """
                                    SELECT sp.common_name,
                                           SUM(CASE WHEN dt.max_temp_c > sp.max_temp_c THEN 1 ELSE 0 END) AS days_exceeding
                                    FROM species sp
                                    JOIN state_species ss ON ss.species_id = sp.species_id
                                    LEFT JOIN daily_temps dt ON dt.station_id = ?
                                    WHERE ss.state = ?
                                    GROUP BY sp.common_name
                                    """,
                                    [nearby_id, catch_state],
                                ).fetchall()

                                best_species_here = None
                                best_days_exceeding = None
                                for common_name, days_exceeding in suitability_rows:
                                    days_exceeding = days_exceeding or 0
                                    species_totals[common_name] = species_totals.get(common_name, 0) + days_exceeding
                                    if best_days_exceeding is None or days_exceeding < best_days_exceeding:
                                        best_days_exceeding = days_exceeding
                                        best_species_here = common_name

                                nearby_table.append(
                                    {
                                        "station_name": nearby_name,
                                        "distance_miles": round(distance_miles, 1),
                                        "best_species_here": best_species_here if best_species_here else "no data",
                                    }
                                )

                            if ai_species in species_names:
                                recommended_species = ai_species
                            else:
                                recommended_species = None
                                lowest_total = None
                                for common_name, total_days_exceeding in species_totals.items():
                                    if lowest_total is None or total_days_exceeding < lowest_total:
                                        lowest_total = total_days_exceeding
                                        recommended_species = common_name

                            output_parts = [
                                mo.md(f'**Near "{location_text}" ({catch_state})** \u2014 nearest real gauges from our data:'),
                                mo.ui.table(nearby_table),
                            ]

                            if recommended_species is None:
                                output_parts.append(mo.md("Not enough temperature data near here to recommend a species yet.").callout(kind="warn"))
                            else:
                                output_parts.append(mo.md(f"**Best bet: {recommended_species}**, based on how many days this summer were over its temperature threshold at nearby gauges."))

                                bait_prompt = (
                                    "Give 2-3 short, generally known sentences of bait or lure advice for catching "
                                    + recommended_species
                                    + ". This is general fishing knowledge for an educational app, not from a verified dataset."
                                )
                                try:
                                    bait_response = requests.post(
                                        "https://openrouter.ai/api/v1/chat/completions",
                                        headers={"Authorization": "Bearer " + api_key},
                                        json={
                                            "model": os.environ.get("OPENROUTER_MODEL", "openai/gpt-4o-mini"),
                                            "messages": [{"role": "user", "content": bait_prompt}],
                                        },
                                        timeout=30,
                                    )
                                    bait_response.raise_for_status()
                                    bait_text = bait_response.json()["choices"][0]["message"]["content"]
                                except Exception:
                                    bait_text = None

                                if bait_text:
                                    output_parts.append(
                                        mo.md(f"**General bait/lure tip (AI knowledge, not from our verified data):** {bait_text}").callout(kind="neutral")
                                    )

                            ai_output = mo.vstack(output_parts)
            elif ai_state not in state_codes or ai_species not in species_names:
                ai_output = mo.md(f'Could not match a state and species in: "{question_input.value}". Try naming one of our 14 states and 5 species, or a place name for catch mode.').callout(kind="warn")
            else:
                threshold_row = con.execute("SELECT max_temp_c FROM species WHERE common_name = ?", [ai_species]).fetchone()
                threshold_c = threshold_row[0]

                best_rows = con.execute(
                    """
                    SELECT
                        s.station_name,
                        MAX(dt.max_temp_c) AS summer_max_c,
                        SUM(CASE WHEN dt.max_temp_c > ? THEN 1 ELSE 0 END) AS days_exceeding
                    FROM stations s
                    JOIN daily_temps dt ON dt.station_id = s.station_id
                    WHERE s.state = ?
                    GROUP BY s.station_name
                    ORDER BY days_exceeding ASC, summer_max_c ASC
                    LIMIT 10
                    """,
                    [threshold_c, ai_state],
                ).fetchall()

                best_table = []
                for best_row in best_rows:
                    best_table.append({"station_name": best_row[0], "summer_max_f": round(c_to_f(best_row[1]), 1), "days_exceeding": best_row[2]})

                ai_output = mo.vstack(
                    [
                        mo.md(f"**{ai_species} in {ai_state}** (threshold {c_to_f(threshold_c):.1f} F) \u2014 gauges with the fewest days over threshold this summer. This shows thermal suitability, not a guarantee the species currently lives there."),
                        mo.ui.table(best_table),
                    ]
                )
    else:
        ai_output = mo.md("Type a question above and click **Ask the AI**.")

    ai_output
    return


if __name__ == "__main__":
    app.run()
