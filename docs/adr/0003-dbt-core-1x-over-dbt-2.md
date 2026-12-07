# 0003. Use dbt Core 1.x (Python) rather than dbt 2.0

Status: Accepted, 7 Dec 2026

## Context
dbt 2.0, built on the Rust Fusion engine, includes a DuckDB adapter. In December 2026
the dbt docs still mark that adapter as beta with some dbt-duckdb features missing,
and Dagster's dbt integration documents the Python `dagster-dbt` + `dbt-duckdb` line.
On PyPI the `dbt-core` name carries both the stable 1.12.x line and 2.0 release
candidates, while dbt v2 is published mainly as the `dbt` package.

## Decision
Pin `dbt-core>=1.12,<2` and `dbt-duckdb>=1.11,<2` in pyproject.toml, locked in uv.lock.
The explicit upper bound stops a resolver from ever picking up a 2.0 release candidate.

## Consequences
- Stable, well-documented tooling for v1.0.0 and a clean path into Dagster (Week 3).
- Slower parsing than Fusion; irrelevant at this project's size.
- Migrating to dbt 2.0 is a stretch goal and will get its own ADR.
