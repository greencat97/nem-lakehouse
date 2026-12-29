# Code map

## Flow
AEMO zips and the Open-Meteo API → `src/nem_lakehouse/ingest/` → `raw` tables in `data/warehouse.duckdb` → dbt `staging` views → dbt `marts` tables.

## Python, in src/nem_lakehouse/ingest/
| To change | Look in |
| --- | --- |
| Command line options and default dates | `__main__.py` |
| Order of download, parse and load | `pipeline.py` (`run_ingest`, `run_weather_ingest`) |
| AEMO downloads and file parsing | `aemo.py` (`list_files`, `download`, `parse_dispatch_price`) |
| Weather requests, locations, variables | `openmeteo.py` (`fetch_hourly`, `parse_hourly`, `LOCATIONS`) |
| Raw table definitions and inserts | `load.py` |

## dbt, in dbt/
| Model | One row per |
| --- | --- |
| `stg_aemo__dispatch_price` | region and 5-minute interval, intervention = 0 only |
| `stg_openmeteo__weather_hourly` | location and hour |
| `dim_region` | price region |
| `dim_date` | market date (AEST date of the interval start) |

- Seeds: `nem_regions`; `market_price_settings` (cap, floor and spike threshold by financial year, needs a new row each July).
- Columns, tests and freshness are in the `_*.yml` file beside each folder's models.
- `intermediate/` is empty so far.

## Adding a weather variable
Change `HOURLY_VARS` and `WeatherHour` in openmeteo.py, the table, upsert and row tuple in load.py, then the staging model and its yml. An existing warehouse needs its table altered too, because `create table if not exists` will not add a column.

## Easy to miss
- dbt reads the warehouse path from `NEM_WAREHOUSE_PATH`. Ingest does not; it uses `--db`. If you move the file, set both.
- Hourly price and weather joins use `interval_start_utc`, not the end.
- DuckDB allows one writing process at a time, so close notebooks before ingest or a dbt build.

## Tests
`tests/unit/` covers parsing and downloads; `tests/integration/` covers loading into a temporary DuckDB and re-runs. dbt tests run with `make dbt-build`.
