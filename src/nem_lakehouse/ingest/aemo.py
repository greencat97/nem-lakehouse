"""List and download AEMO NEMWeb dispatch (DISPATCHIS) archive files."""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

import httpx

ARCHIVE_URL = "https://nemweb.com.au/Reports/Archive/DispatchIS_Reports/"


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
