.PHONY: setup lint test check ingest dbt-debug dbt-build

setup:
	uv sync
	pre-commit install

lint:
	uv run ruff check .
	uv run ruff format --check .
	uv run mypy

test:
	uv run pytest

check: lint test

ingest:
	uv run python -m nem_lakehouse.ingest $(ARGS)

DBT_FLAGS = --project-dir dbt --profiles-dir dbt

dbt-debug:
	uv run dbt debug $(DBT_FLAGS)

dbt-build:
	uv run dbt build $(DBT_FLAGS)
