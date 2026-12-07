"""Fetch and parse hourly weather from the Open-Meteo historical archive API.

Requests always use timezone=UTC so timestamps never need converting. Recent hours
in the archive are forecast-filled and revised later, so callers should drop hours
after "now" and re-request a trailing window (REVISION_DAYS) on every run.
"""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from typing import Any

import httpx
from pydantic import BaseModel, ConfigDict

ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
HOURLY_VARS: tuple[str, ...] = (
    "temperature_2m",
    "apparent_temperature",
    "wind_speed_10m",
    "cloud_cover",
)
LOCATIONS: dict[str, tuple[float, float]] = {"melbourne": (-37.81, 144.96)}
REVISION_DAYS = 7


class WeatherHour(BaseModel):
    """One hour of weather for one location, with source column names kept as-is."""

    model_config = ConfigDict(frozen=True)

    location: str
    time_utc: datetime
    temperature_2m: float | None
    apparent_temperature: float | None
    wind_speed_10m: float | None
    cloud_cover: float | None


def month_chunks(start: date, end: date) -> list[tuple[date, date]]:
    """Split an inclusive date range into calendar-month pieces.

    Month-sized requests keep each response small and make a failed request cheap
    to retry.
    """
    if start > end:
        raise ValueError(f"start {start} is after end {end}")
    chunks: list[tuple[date, date]] = []
    cursor = start
    while cursor <= end:
        next_month = (cursor.replace(day=1) + timedelta(days=32)).replace(day=1)
        chunk_end = min(end, next_month - timedelta(days=1))
        chunks.append((cursor, chunk_end))
        cursor = next_month
    return chunks


def fetch_hourly(client: httpx.Client, location: str, start: date, end: date) -> dict[str, Any]:
    """Request hourly weather for one location and date range, in UTC."""
    lat, lon = LOCATIONS[location]
    params: dict[str, str | float] = {
        "latitude": lat,
        "longitude": lon,
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "hourly": ",".join(HOURLY_VARS),
        "timezone": "UTC",
    }
    resp = client.get(ARCHIVE_URL, params=params)
    if resp.status_code == 400:
        raise ValueError(f"Open-Meteo rejected the request: {resp.text[:200]}")
    resp.raise_for_status()
    payload = resp.json()
    if not isinstance(payload, dict):
        raise ValueError("Open-Meteo returned an unexpected payload (not a JSON object)")
    return payload


def parse_hourly(
    payload: dict[str, Any], location: str, now_utc: datetime | None = None
) -> list[WeatherHour]:
    """Turn an Open-Meteo response into validated rows, dropping hours after now.

    The archive returns forecast values for hours that have not happened yet;
    loading them would store guesses as if they were history.
    """
    if payload.get("utc_offset_seconds") != 0:
        raise ValueError(
            f"expected a UTC response, got utc_offset_seconds={payload.get('utc_offset_seconds')}"
        )
    hourly = payload.get("hourly", {})
    missing = [name for name in ("time", *HOURLY_VARS) if name not in hourly]
    if missing:
        raise ValueError(f"Open-Meteo response is missing hourly fields: {missing}")

    now = now_utc or datetime.now(UTC).replace(tzinfo=None)
    columns = [hourly[name] for name in HOURLY_VARS]
    rows: list[WeatherHour] = []
    for time_text, *values in zip(hourly["time"], *columns, strict=True):
        time_utc = datetime.fromisoformat(time_text)
        if time_utc > now:
            continue
        rows.append(
            WeatherHour(
                location=location,
                time_utc=time_utc,
                **dict(zip(HOURLY_VARS, values, strict=True)),
            )
        )
    return rows
