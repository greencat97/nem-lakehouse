# Changelog

All notable changes to this project are documented here.
Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Versioning: [SemVer](https://semver.org/).

## [Unreleased]
### Added
- Initial project structure.
- AEMO dispatch price ingest: archive download, DISPATCHPRICE parsing and idempotent load into `raw.aemo__dispatch_price`; `make ingest`.
- Open-Meteo hourly weather ingest for Melbourne into `raw.openmeteo__weather_hourly`, loaded in month-sized UTC requests; provisional recent hours are updated in place on re-run.
- `--source aemo|weather|all` option for `make ingest` (default `all`).
- dbt Core 1.x project in `dbt/` (dbt-duckdb profile with warehouse path from `NEM_WAREHOUSE_PATH`, schemas staging/intermediate/marts/seeds) and `make dbt-debug` / `make dbt-build`.
- dbt sources with data-time freshness checks and staging models `stg_aemo__dispatch_price` (AEST interval-end → UTC start/end) and `stg_openmeteo__weather_hourly`.
- Seeds `market_price_settings` (cap/floor by financial year, $300/MWh spike threshold) and `nem_regions`; marts `dim_region` and `dim_date`.
- `CLAUDE.md` and `notes/` with project rules and a code map for AI-assisted development.
- Intermediate models `int_dispatch_price_flagged` and `int_price_weather_hourly`; marts `fct_dispatch_price`, `fct_price_weather_hourly` and `fct_price_weather_daily`; `weather_location` on `nem_regions` so weather joins only to matching regions.
