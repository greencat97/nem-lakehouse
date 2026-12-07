"""Integration tests for the download → parse → load pipeline and its CLI."""

import io
import zipfile
from datetime import date
from pathlib import Path

import httpx
import pytest

from nem_lakehouse.ingest import __main__ as cli
from nem_lakehouse.ingest import load
from nem_lakehouse.ingest.pipeline import IngestSummary, run_ingest

HEADER = (
    "I,DISPATCH,PRICE,5,SETTLEMENTDATE,RUNNO,REGIONID,"
    "DISPATCHINTERVAL,INTERVENTION,RRP,PRICE_STATUS"
)


def _fake_nemweb(calls: list[str]) -> httpx.Client:
    """Fake server: returns a zip with one VIC1 and one NSW1 price for the requested day."""

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(str(request.url))
        day = str(request.url).rsplit("_", 1)[-1].removesuffix(".zip")  # YYYYMMDD
        ts = f"{day[:4]}/{day[4:6]}/{day[6:]} 00:05:00"
        csv_text = "\n".join(
            [
                HEADER,
                f'D,DISPATCH,PRICE,5,"{ts}",1,VIC1,1,0,10.0,FIRM',
                f'D,DISPATCH,PRICE,5,"{ts}",1,NSW1,1,0,20.0,FIRM',
            ]
        )
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w") as zf:
            zf.writestr("PUBLIC_DISPATCHIS_X.CSV", csv_text)
        return httpx.Response(200, content=buffer.getvalue())

    return httpx.Client(transport=httpx.MockTransport(handler))


def test_run_ingest_loads_every_day(tmp_path: Path) -> None:
    calls: list[str] = []
    summary = run_ingest(
        date(2026, 11, 28),
        date(2026, 11, 29),
        tmp_path / "raw",
        tmp_path / "w.duckdb",
        _fake_nemweb(calls),
    )
    assert summary == IngestSummary(files=2, parsed=4, inserted=4)
    assert len(calls) == 2


def test_rerun_downloads_and_inserts_nothing(tmp_path: Path) -> None:
    calls: list[str] = []
    raw_dir = tmp_path / "raw"
    db_path = tmp_path / "w.duckdb"
    start, end = date(2026, 11, 28), date(2026, 11, 29)

    run_ingest(start, end, raw_dir, db_path, _fake_nemweb(calls))
    second = run_ingest(start, end, raw_dir, db_path, _fake_nemweb(calls))

    assert second == IngestSummary(files=2, parsed=4, inserted=0)
    assert len(calls) == 2  # no new HTTP requests on the second run

    con = load.connect(db_path)
    assert load.row_count(con) == 4
    con.close()


def test_cli_passes_arguments_to_run_ingest(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: dict[str, object] = {}

    def fake_run_ingest(start: date, end: date, raw_dir: Path, db_path: Path) -> IngestSummary:
        seen.update(start=start, end=end, raw_dir=raw_dir, db_path=db_path)
        return IngestSummary(files=0, parsed=0, inserted=0)

    monkeypatch.setattr(cli, "run_ingest", fake_run_ingest)
    exit_code = cli.main(
        [
            "--start",
            "2026-11-01",
            "--end",
            "2026-11-02",
            "--raw-dir",
            str(tmp_path),
            "--db",
            str(tmp_path / "w.duckdb"),
        ]
    )
    assert exit_code == 0
    assert seen["start"] == date(2026, 11, 1)
    assert seen["end"] == date(2026, 11, 2)
    assert seen["raw_dir"] == tmp_path
