# nem-lakehouse

Portfolio data project: loads Australian electricity prices (AEMO) and Melbourne weather (Open-Meteo) into DuckDB, then models them with dbt. Python 3.12, managed with uv.

## Read only what the task needs
Open one of these only when it applies:
- `notes/code-map.md`: before finding or changing code or models
- `notes/status.md`: when asked what is next, or when picking up earlier work
- `docs/adr/`: before changing timestamps, dbt version, or another recorded decision
- `docs/devlog.md`: history and AEMO findings, newest week first

Do not open `uv.lock`, `dbt/logs/`, or files in `data/`. Query the warehouse with SQL and a `limit` instead.

## Commands
- `make check`: ruff, mypy (strict) and pytest; must pass before a pull request
- `uv run pytest tests/unit/test_aemo_parse.py --no-cov -q`: one test file, short output
- `make ingest ARGS="--source aemo --start 2026-11-01 --end 2026-11-30"`: source is aemo, weather or all
- `make dbt-build`, or `uv run dbt build --project-dir dbt --profiles-dir dbt --select dim_date` for one model

## Rules
- AEMO `settlementdate` is the END of a 5-minute interval in AEST (UTC+10, no daylight saving). Convert to UTC only in dbt staging.
- Prices can be negative, down to -1,000 AUD/MWh. Never test for `>= 0`.
- Ingestion must be safe to re-run. Raw prices are never updated; weather rows are, because recent hours get revised.
- Keep dbt Core on 1.x (ADR 0003).
- `main` is protected: work on a branch, open a pull request, and update `CHANGELOG.md` when behaviour changes.

## Keeping notes useful
When a change makes a note wrong, edit it in place. Do not append a log; history belongs in the devlog. Keep each note under 60 lines and this file under 40.
