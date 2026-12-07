"""Download → parse → load AEMO dispatch prices for a date range."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import httpx

from nem_lakehouse.ingest import aemo, load

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class IngestSummary:
    """What one ingest run did."""

    files: int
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
