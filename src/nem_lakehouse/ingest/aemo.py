"""List, download and parse AEMO NEMWeb dispatch (DISPATCHIS) archive files."""

from __future__ import annotations

import csv
import io
import zipfile
from collections.abc import Iterator
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Literal

import httpx
from pydantic import BaseModel, ConfigDict, field_validator

ARCHIVE_URL = "https://nemweb.com.au/Reports/Archive/DispatchIS_Reports/"
MARKET_TIME_FORMAT = "%Y/%m/%d %H:%M:%S"
Region = Literal["NSW1", "QLD1", "SA1", "TAS1", "VIC1"]


# --------------------------------------------------------------------------- listing & download


def archive_url(day: date) -> str:
    """Return the URL of the daily archive zip for one calendar day.

    The daily file holds the 288 intervals ending 00:05 that day to 00:00 the next day.
    """
    return f"{ARCHIVE_URL}PUBLIC_DISPATCHIS_{day:%Y%m%d}.zip"


def list_files(start: date, end: date) -> list[str]:
    """Return archive URLs for every day from start to end, inclusive."""
    if end < start:
        raise ValueError(f"end ({end}) is before start ({start})")
    return [archive_url(start + timedelta(days=i)) for i in range((end - start).days + 1)]


def download(url: str, dest_dir: Path, client: httpx.Client | None = None) -> Path:
    """Download url into dest_dir and return the local path.

    Skips the request if a non-empty file with the same name already exists, so re-runs are cheap.
    Writes to a .part file first and renames it, so an interrupted download never leaves a
    half-written zip that looks complete.
    """
    dest = dest_dir / url.rsplit("/", 1)[-1]
    if dest.exists() and dest.stat().st_size > 0:
        return dest

    dest_dir.mkdir(parents=True, exist_ok=True)
    owns_client = client is None
    http = client or httpx.Client(timeout=60, follow_redirects=True)
    try:
        response = http.get(url)
        response.raise_for_status()
        tmp = dest.with_suffix(".part")
        tmp.write_bytes(response.content)
        tmp.replace(dest)
    finally:
        if owns_client:
            http.close()
    return dest


# --------------------------------------------------------------------------- parsing


class DispatchPrice(BaseModel):
    """One row of the AEMO DISPATCH PRICE table.

    settlementdate is the END of the 5-minute interval, in market time (AEST, UTC+10),
    stored naive exactly as published. Conversion to UTC happens in dbt staging.
    """

    model_config = ConfigDict(frozen=True)

    settlementdate: datetime
    regionid: Region
    intervention: int
    rrp: float
    price_status: str | None = None

    @field_validator("settlementdate", mode="before")
    @classmethod
    def _parse_market_time(cls, value: object) -> object:
        if isinstance(value, str):
            return datetime.strptime(value, MARKET_TIME_FORMAT)
        return value


def iter_csv_texts(path: Path) -> Iterator[tuple[str, str]]:
    """Yield (name, text) for every CSV in a zip, opening zips nested inside zips."""

    def _walk(zf: zipfile.ZipFile) -> Iterator[tuple[str, str]]:
        for name in zf.namelist():
            data = zf.read(name)
            if name.lower().endswith(".zip"):
                with zipfile.ZipFile(io.BytesIO(data)) as inner:
                    yield from _walk(inner)
            elif name.lower().endswith(".csv"):
                yield name, data.decode("utf-8")

    with zipfile.ZipFile(path) as zf:
        yield from _walk(zf)


def parse_dispatch_price(path: Path) -> list[DispatchPrice]:
    """Parse every DISPATCH PRICE row in an AEMO zip into validated records.

    Column names come from the file's own I (header) row, so new AEMO columns don't break
    parsing. Raises ValueError naming the file and line if a row is malformed, including a
    row whose field count doesn't match its header.
    """
    records: list[DispatchPrice] = []
    for csv_name, text in iter_csv_texts(path):
        header: list[str] | None = None
        for line_no, row in enumerate(csv.reader(io.StringIO(text)), start=1):
            if len(row) < 4 or row[1] != "DISPATCH" or row[2] != "PRICE":
                continue
            if row[0] == "I":
                header = [column.lower() for column in row[4:]]
            elif row[0] == "D":
                if header is None:
                    raise ValueError(f"{csv_name}:{line_no}: data row before header row")
                try:
                    fields = dict(zip(header, row[4:], strict=True))
                    records.append(DispatchPrice.model_validate(fields))
                except ValueError as exc:
                    raise ValueError(f"{csv_name}:{line_no}: invalid DISPATCH PRICE row") from exc
    return records
