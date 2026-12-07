"""Unit tests for the Open-Meteo client and parser (no network)."""

from __future__ import annotations

import json
from datetime import date, datetime
from pathlib import Path
from typing import Any

import httpx
import pytest

from nem_lakehouse.ingest import openmeteo

FIXTURE = Path(__file__).parents[1] / "fixtures" / "openmeteo_hourly_2days.json"
FAR_FUTURE = datetime(2030, 1, 1)


@pytest.fixture
def payload() -> dict[str, Any]:
    data: dict[str, Any] = json.loads(FIXTURE.read_text())
    return data


def test_month_chunks_splits_on_calendar_months() -> None:
    assert openmeteo.month_chunks(date(2026, 11, 15), date(2027, 1, 10)) == [
        (date(2026, 11, 15), date(2026, 11, 30)),
        (date(2026, 12, 1), date(2026, 12, 31)),
        (date(2027, 1, 1), date(2027, 1, 10)),
    ]


def test_month_chunks_single_day() -> None:
    day = date(2026, 2, 28)
    assert openmeteo.month_chunks(day, day) == [(day, day)]


def test_month_chunks_rejects_reversed_range() -> None:
    with pytest.raises(ValueError, match="after end"):
        openmeteo.month_chunks(date(2026, 12, 2), date(2026, 12, 1))


def test_parse_returns_one_row_per_hour(payload: dict[str, Any]) -> None:
    rows = openmeteo.parse_hourly(payload, "melbourne", now_utc=FAR_FUTURE)
    assert len(rows) == 48
    assert rows[0].time_utc == datetime(2026, 11, 29, 0, 0)
    assert rows[-1].time_utc == datetime(2026, 11, 30, 23, 0)
    assert {r.location for r in rows} == {"melbourne"}


def test_parse_drops_hours_after_now(payload: dict[str, Any]) -> None:
    rows = openmeteo.parse_hourly(payload, "melbourne", now_utc=datetime(2026, 11, 29, 5, 30))
    assert [r.time_utc.hour for r in rows] == [0, 1, 2, 3, 4, 5]


def test_parse_rejects_non_utc_response(payload: dict[str, Any]) -> None:
    payload["utc_offset_seconds"] = 39600
    with pytest.raises(ValueError, match="UTC"):
        openmeteo.parse_hourly(payload, "melbourne", now_utc=FAR_FUTURE)


def test_parse_rejects_missing_variable(payload: dict[str, Any]) -> None:
    del payload["hourly"]["cloud_cover"]
    with pytest.raises(ValueError, match="cloud_cover"):
        openmeteo.parse_hourly(payload, "melbourne", now_utc=FAR_FUTURE)


def test_parse_rejects_ragged_arrays(payload: dict[str, Any]) -> None:
    payload["hourly"]["temperature_2m"].pop()
    with pytest.raises(ValueError):
        openmeteo.parse_hourly(payload, "melbourne", now_utc=FAR_FUTURE)


def test_fetch_sends_a_utc_request(payload: dict[str, Any]) -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json=payload)

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        result = openmeteo.fetch_hourly(client, "melbourne", date(2026, 11, 29), date(2026, 11, 30))

    assert result == payload
    params = seen[0].url.params
    assert params["timezone"] == "UTC"
    assert params["start_date"] == "2026-11-29"
    assert params["end_date"] == "2026-11-30"
    assert params["hourly"] == ",".join(openmeteo.HOURLY_VARS)


def test_fetch_raises_with_reason_on_rejected_request() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(400, json={"error": True, "reason": "bad end_date"})

    with (
        httpx.Client(transport=httpx.MockTransport(handler)) as client,
        pytest.raises(ValueError, match="bad end_date"),
    ):
        openmeteo.fetch_hourly(client, "melbourne", date(2026, 11, 29), date(2026, 11, 30))
