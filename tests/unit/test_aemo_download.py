"""Unit tests for AEMO listing and download. No network: httpx.MockTransport fakes the server."""

from datetime import date
from pathlib import Path

import httpx
import pytest

from nem_lakehouse.ingest import aemo


def test_list_files_is_inclusive() -> None:
    urls = aemo.list_files(date(2026, 11, 28), date(2026, 11, 30))
    assert len(urls) == 3
    assert urls[0].endswith("PUBLIC_DISPATCHIS_20261128.zip")
    assert urls[-1].endswith("PUBLIC_DISPATCHIS_20261130.zip")


def test_list_files_rejects_reversed_range() -> None:
    with pytest.raises(ValueError):
        aemo.list_files(date(2026, 11, 30), date(2026, 11, 28))


def _client(calls: list[str], status: int = 200) -> httpx.Client:
    """Fake HTTP client that records each requested URL and returns a fixed response."""

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(str(request.url))
        return httpx.Response(status, content=b"zip-bytes")

    return httpx.Client(transport=httpx.MockTransport(handler))


def test_download_writes_file(tmp_path: Path) -> None:
    calls: list[str] = []
    path = aemo.download(aemo.archive_url(date(2026, 11, 29)), tmp_path, _client(calls))
    assert path.read_bytes() == b"zip-bytes"
    assert len(calls) == 1
    assert not list(tmp_path.glob("*.part"))


def test_download_skips_existing_file(tmp_path: Path) -> None:
    calls: list[str] = []
    url = aemo.archive_url(date(2026, 11, 29))
    aemo.download(url, tmp_path, _client(calls))
    aemo.download(url, tmp_path, _client(calls))
    assert len(calls) == 1


def test_download_raises_on_http_error(tmp_path: Path) -> None:
    with pytest.raises(httpx.HTTPStatusError):
        aemo.download(aemo.archive_url(date(2026, 11, 29)), tmp_path, _client([], status=404))
