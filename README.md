# NEM Lakehouse

A data pipeline that combines five-minute wholesale electricity prices from Australia's National Electricity Market (NEM) with hourly weather, to show how weather and price spikes move together.

[![CI](https://github.com/greencat97/nem-lakehouse/actions/workflows/ci.yml/badge.svg)](https://github.com/greencat97/nem-lakehouse/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.12-blue)
![License](https://img.shields.io/badge/license-MIT-green)

**Status: in development.** Ingestion and the dbt models are built. Orchestration, a dashboard and price-spike forecasting are not built yet.

## What works today

- **Ingestion:** Python downloads AEMO price files and Open-Meteo weather, validates every record and loads it into DuckDB.
- **Safe re-runs:** loading all of November 2026 (30 files) gave 43,200 price rows across five regions. A second run added none.
- **Modelling:** 9 dbt models turn the raw data into tested fact and dimension tables.
- **Quality checks:** 41 dbt data tests, plus Python unit and integration tests. Linting, strict type checks and the Python tests run on every pull request.

## Architecture

```mermaid
flowchart LR
    A[AEMO price archive] --> P[Python ingestion<br/>download, validate, load]
    W[Open-Meteo weather API] --> P
    P --> R[(DuckDB<br/>raw)]
    R --> S[dbt staging<br/>clean, convert to UTC]
    S --> I[dbt intermediate<br/>flag spikes, join weather]
    I --> M[dbt marts<br/>facts and dimensions]
```

| Mart | One row per |
| --- | --- |
| `fct_dispatch_price` | region and 5-minute interval, with a price spike flag (above $300/MWh) |
| `fct_price_weather_hourly` | region and hour |
| `fct_price_weather_daily` | region and market day |
| `dim_region` | NEM region |
| `dim_date` | market date |

## Quickstart

You need [uv](https://docs.astral.sh/uv/) and `make`.

```bash
git clone https://github.com/greencat97/nem-lakehouse
cd nem-lakehouse
uv sync
make ingest ARGS="--start 2026-11-01 --end 2026-11-30"
make dbt-build
```

This creates `data/warehouse.duckdb`. AEMO keeps about 13 months of daily files, so choose dates within that window. To query the result:

```bash
uv run python -c "import duckdb; duckdb.connect('data/warehouse.duckdb').sql('select * from marts.fct_price_weather_daily limit 10').show()"
```

To contribute, install [pre-commit](https://pre-commit.com/) and run `make setup`, which also sets up the Git hooks.

## Design decisions

- **UTC everywhere after staging.** AEMO stamps the *end* of each interval in AEST with no daylight saving. Converting once, in staging, stops price and weather joins slipping by an hour or two ([ADR 0002](docs/adr/0002-normalise-timestamps-to-utc.md)).
- **Raw prices are never updated.** Existing rows are left alone, so re-runs are safe. Weather rows are updated, because recent hours get revised.
- **Negative prices are valid.** The market floor is -$1,000/MWh, so checks do not assume prices are above zero.
- **dbt Core 1.x, not 2.0.** The DuckDB adapter for 2.0 was still in beta when this was decided ([ADR 0003](docs/adr/0003-dbt-core-1x-over-dbt-2.md)).

The [devlog](docs/devlog.md) records what was planned, shipped and learned.

## Testing

```bash
make check      # ruff, mypy (strict) and pytest
make dbt-build  # builds the models and runs the 41 data tests (needs loaded data)
```

## Limitations and next steps

- Weather is loaded for Melbourne only, so weather columns are empty outside Victoria.
- The pipeline runs on one machine and is started by hand. Orchestration with Dagster is planned.
- Planned: weather for more regions, a dashboard, next-day price-spike forecasts, and an estimate of what a data centre would cost to run in each state.

## Data sources

- Electricity prices: [AEMO NEMWeb](https://nemweb.com.au/Reports/Archive/DispatchIS_Reports/), under AEMO's [copyright permissions](https://aemo.com.au/privacy-and-legal-notices/copyright-permissions).
- Weather: [Open-Meteo](https://open-meteo.com/), under its [licence](https://open-meteo.com/en/licence).

The code is under the [MIT License](LICENSE). The data keeps its owners' terms and is not included in this repository.

## Author

Chris Vorley · [LinkedIn](https://www.linkedin.com/in/chris-vorley-1768871b3/) · [GitHub](https://github.com/greencat97)

Built with AI coding tools; project rules for them are in [CLAUDE.md](CLAUDE.md).
