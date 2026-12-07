"""Integration tests: weather loads are idempotent and replace provisional values."""

from __future__ import annotations

import json
from datetime import date, datetime
from pathlib import Path

import httpx

from nem_lakehouse.ingest import load, openmeteo, pipeline

FIXTURE = Path(__file__).parents[1] / "fixtures" / "openmeteo_hourly_2days.json"
FAR_FUTURE = datetime(2030, 1, 1)


def _records() -> list[openmeteo.WeatherHour]:
    payload = json.loads(FIXTURE.read_text())
    return openmeteo.parse_hourly(payload, "melbourne", now_utc=FAR_FUTURE)


def test_loading_twice_adds_no_rows(tmp_path: Path) -> None:
    con = load.connect(tmp_path / "warehouse.duckdb")
    records = _records()
    assert load.load_weather_hours(con, records) == 48
    assert load.load_weather_hours(con, records) == 0
    assert load.row_count(con, load.WEATHER_TABLE) == 48
    con.close()


def test_reload_replaces_provisional_values(tmp_path: Path) -> None:
    con = load.connect(tmp_path / "warehouse.duckdb")
    records = _records()
    provisional = [r.model_copy(update={"temperature_2m": -99.0}) for r in records]
    load.load_weather_hours(con, provisional)
    load.load_weather_hours(con, records)
    result = con.execute(f"select min(temperature_2m) from {load.WEATHER_TABLE}").fetchone()
    con.close()
    assert result is not None
    assert result[0] > -99.0


def test_pipeline_run_twice_has_no_duplicates(tmp_path: Path) -> None:
    payload = json.loads(FIXTURE.read_text())
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(200, json=payload)

    db = tmp_path / "warehouse.duckdb"
    start, end = date(2026, 11, 29), date(2026, 11, 30)
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        first = pipeline.run_weather_ingest(start, end, db, client=client, now_utc=FAR_FUTURE)
        second = pipeline.run_weather_ingest(start, end, db, client=client, now_utc=FAR_FUTURE)

    assert (first.requests, first.parsed, first.inserted) == (1, 48, 48)
    assert (second.parsed, second.inserted) == (48, 0)
    assert len(calls) == 2
