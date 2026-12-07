# Changelog

All notable changes to this project are documented here.
Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Versioning: [SemVer](https://semver.org/).

## [Unreleased]
### Added
- Open-Meteo hourly weather ingest for Melbourne into `raw.openmeteo__weather_hourly`, loaded in month-sized UTC requests; provisional recent hours are updated in place on re-run
- `--source aemo|weather|all` option for `make ingest` (default `all`)
- Initial project structure.

- dbt Core 1.x project in `dbt/` (dbt-duckdb profile with warehouse path from `NEM_WAREHOUSE_PATH`, schemas staging/intermediate/marts/seeds) and `make dbt-debug` / `make dbt-build`

- dbt Core 1.x project in `dbt/` (dbt-duckdb profile with warehouse path from `NEM_WAREHOUSE_PATH`, schemas staging/intermediate/marts/seeds) and `make dbt-debug` / `make dbt-build`

- dbt sources with data-time freshness checks and staging models `stg_aemo__dispatch_price` (AEST interval-end → UTC start/end) and `stg_openmeteo__weather_hourly`
