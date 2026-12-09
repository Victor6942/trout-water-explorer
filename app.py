import marimo

app = marimo.App()


@app.cell
def _():
    import marimo as mo
    mo.md("# Trout Water Explorer\nComing soon: trout habitat from USGS water temperatures and GBIF sightings.")
    return


if __name__ == "__main__":
    app.run()
