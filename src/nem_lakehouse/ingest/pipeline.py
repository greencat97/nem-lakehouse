"""Download → parse → load runs for each source over a date range."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

import httpx

from nem_lakehouse.ingest import aemo, load, openmeteo

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class IngestSummary:
    """What one AEMO ingest run did."""

    files: int
    parsed: int
    inserted: int


@dataclass(frozen=True)
class WeatherSummary:
    """What one weather ingest run did."""

    requests: int
    parsed: int
    inserted: int


def run_ingest(
    start: date,
    end: date,
    raw_dir: Path,
    db_path: Path,
    client: httpx.Client | None = None,
) -> IngestSummary:
    """Download, parse and load every archive day from start to end, inclusive.

    Safe to re-run: existing files are not downloaded again and existing rows
    are not inserted again.
    """
    urls = aemo.list_files(start, end)
    con = load.connect(db_path)
    parsed = inserted = 0
    try:
        for url in urls:
            path = aemo.download(url, raw_dir, client)
            records = aemo.parse_dispatch_price(path)
            new_rows = load.load_dispatch_prices(con, records, path.name)
            log.info("%s: parsed=%d inserted=%d", path.name, len(records), new_rows)
            parsed += len(records)
            inserted += new_rows
    finally:
        con.close()
    return IngestSummary(files=len(urls), parsed=parsed, inserted=inserted)


def run_weather_ingest(
    start: date,
    end: date,
    db_path: Path,
    client: httpx.Client | None = None,
    location: str = "melbourne",
    now_utc: datetime | None = None,
) -> WeatherSummary:
    """Fetch, parse and upsert hourly weather from start to end, one month per request.

    Safe to re-run: existing hours are updated in place, never duplicated.
    """
    chunks = openmeteo.month_chunks(start, end)
    own_client = client is None
    http = client or httpx.Client(timeout=30)
    con = load.connect(db_path)
    parsed = inserted = 0
    try:
        for chunk_start, chunk_end in chunks:
            payload = openmeteo.fetch_hourly(http, location, chunk_start, chunk_end)
            records = openmeteo.parse_hourly(payload, location, now_utc)
            new_rows = load.load_weather_hours(con, records)
            log.info(
                "weather %s %s..%s: parsed=%d inserted=%d",
                location,
                chunk_start,
                chunk_end,
                len(records),
                new_rows,
            )
            parsed += len(records)
            inserted += new_rows
    finally:
        con.close()
        if own_client:
            http.close()
    return WeatherSummary(requests=len(chunks), parsed=parsed, inserted=inserted)
