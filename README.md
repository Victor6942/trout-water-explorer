# # Trout Water Explorer

## The Plan

Write your plan here and commit it before any code.

1. Who will use it?

This website is designed for fly-fishing anglers, trout anglers, outdoor enthusiasts, and people interested in exploring native and wild trout habitats. Since trout populations are heavily influenced by water temperature and environmental conditions, this website will help users explore rivers and streams where different trout species could potentially survive.

I plan to have a fellow fly-fishing angler outside this course test the website and provide feedback.

2. What do they choose or type, and what do they see?

Users select a state and choose a river or stream gauge from an interactive map. When they select a location, the website displays:

Summer maximum water temperature.

Potentially suitable trout species, including rainbow, cutthroat, bull, brown, and brook trout.

Whether each species is native or introduced in the region.

The number of days water temperatures exceed each species' temperature threshold.

Historical trout occurrence records near the selected location.

The primary purpose is to explore the possibilities of native and wild trout habitats rather than identify locations solely for catching fish.

3. Which table holds real data, and where does it come from?

The daily_temps and stations tables will contain actual water temperature measurements and geographical information collected from the United States Geological Survey (USGS).

My Python script will collect daily maximum water temperatures from June through September across 14 states:

WA, OR, CA, ID, MT, WY, UT, CO, NY, PA, ME, MA, NH, and VT.

The sightings table will contain historical trout occurrence records from the Global Biodiversity Information Facility (GBIF), including species names, geographical coordinates, and observation dates.

The species and state_species tables will contain researched information about trout temperature thresholds, geographical distribution, and native or introduced status.

Data sources:

USGS: https://waterdata.usgs.gov/

GBIF: https://www.gbif.org/developer/occurrence

Massachusetts Coldwater Fish Resources: https://www.mass.gov/info-details/coldwater-fish-resources

4. Which tables does the answer come from, and how do they connect?

The database will consist of five tables:

stations: River names, gauge IDs, states, and geographical coordinates.

daily_temps: Daily maximum water temperatures and observation dates.

sightings: Historical trout occurrence records and geographical coordinates.

species: Trout species, scientific names, and temperature thresholds.

state_species: Native and introduced trout classifications by state.

The daily_temps table connects to the stations table through the station ID. The sightings table connects geographically to stations using latitude and longitude.

The species table connects to state_species through the species ID, while state_species connects to stations through the state.

These relationships allow the website to evaluate potential habitat suitability by combining actual water temperatures, species characteristics, geographical distribution, and historical observations.

5. What does the AI step do for the user?

The AI feature allows users to explore trout habitats through natural-language questions rather than manually searching through the database.

For example:

Where could bull trout survive in Montana?

Could rainbow trout live in the McKenzie River in Oregon?

Which rivers in Maine have suitable temperatures for brook trout?

Which rivers in Idaho have the coldest summer water temperatures?

What native trout species could potentially live in the Clackamas River?

The AI model interprets the user's question and extracts relevant information, such as the state, river, trout species, and requested environmental conditions. These values are passed as parameters into a SQL query.

This feature makes the database more accessible to users who are unfamiliar with SQL, scientific species names, state codes, or stream gauge IDs.

The results will distinguish between potential thermal habitat suitability and historical species observations rather than guaranteeing that a particular species currently inhabits a river.

6. Live conditions and a catch-focused AI mode (added after first build)

Each gauge marker on the map also shows, on click: the summer average and max water temperature (from our `daily_temps` table), and a live "right now" reading fetched on the spot from USGS's real-time water services. Not every gauge reports live temperature, and when one does not, the app says so rather than guessing a number.

The AI step now also accepts catch-oriented questions like "I'm in Portland, Oregon, where should I go catch fish?". For these, the AI extracts a place name and (optionally) a species, a free public geocoding service (OpenStreetMap/Nominatim) turns the place name into coordinates, and the app finds the nearest real gauges to that point using our own `stations` table, then reuses the same thermal-suitability logic as the habitat mode to say which species have a chance there. The AI also suggests common bait/lures for the recommended species; this part is general fishing knowledge from the AI model, not sourced from our database, and is always labeled as such.

## How to use it

1. Open this folder in a terminal.
2. `uv sync`
3. `uv run marimo run <your-notebook>.py`, with the path to your notebook in place of `<your-notebook>.py`, angle brackets included.
