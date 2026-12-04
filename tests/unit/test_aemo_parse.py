"""Unit tests for parsing AEMO DISPATCH PRICE rows. Zips are built in tmp_path."""

import io
import zipfile
from datetime import datetime
from pathlib import Path

import pytest

from nem_lakehouse.ingest import aemo

HEADER = (
    "I,DISPATCH,PRICE,5,SETTLEMENTDATE,RUNNO,REGIONID,"
    "DISPATCHINTERVAL,INTERVENTION,RRP,PRICE_STATUS"
)
CSV_TEXT = "\n".join(
    [
        "C,NEMP.WORLD,DISPATCHIS,AEMO,PUBLIC,2026/11/29,00:00:05",
        "I,DISPATCH,REGIONSUM,7,SETTLEMENTDATE,REGIONID",
        'D,DISPATCH,REGIONSUM,7,"2026/11/29 00:05:00",VIC1',
        HEADER,
        'D,DISPATCH,PRICE,5,"2026/11/29 00:05:00",1,VIC1,20261129001,0,-12.5,FIRM',
        'D,DISPATCH,PRICE,5,"2026/11/29 00:05:00",1,NSW1,20261129001,0,98.12345,FIRM',
        "C,END OF REPORT,7",
    ]
)


def _zip(path: Path, members: dict[str, bytes]) -> Path:
    with zipfile.ZipFile(path, "w") as zf:
        for name, data in members.items():
            zf.writestr(name, data)
    return path


def test_parses_price_rows_and_ignores_other_tables(tmp_path: Path) -> None:
    path = _zip(tmp_path / "current.zip", {"PUBLIC_DISPATCHIS_X.CSV": CSV_TEXT.encode()})
    records = aemo.parse_dispatch_price(path)
    assert len(records) == 2
    vic = records[0]
    assert vic.regionid == "VIC1"
    assert vic.rrp == -12.5
    assert vic.settlementdate == datetime(2026, 11, 29, 0, 5)
    assert vic.intervention == 0
    assert vic.price_status == "FIRM"


def test_parses_nested_archive_zip(tmp_path: Path) -> None:
    inner = io.BytesIO()
    with zipfile.ZipFile(inner, "w") as zf:
        zf.writestr("PUBLIC_DISPATCHIS_X.CSV", CSV_TEXT)
    path = _zip(tmp_path / "archive.zip", {"PUBLIC_DISPATCHIS_X.zip": inner.getvalue()})
    assert len(aemo.parse_dispatch_price(path)) == 2


def test_malformed_price_raises_with_file_and_line(tmp_path: Path) -> None:
    bad = CSV_TEXT.replace("-12.5", "not-a-number")
    path = _zip(tmp_path / "bad.zip", {"BAD.CSV": bad.encode()})
    with pytest.raises(ValueError, match=r"BAD\.CSV:5"):
        aemo.parse_dispatch_price(path)


def test_unknown_region_raises(tmp_path: Path) -> None:
    bad = CSV_TEXT.replace(",VIC1,2026", ",WA1,2026")
    path = _zip(tmp_path / "bad.zip", {"BAD.CSV": bad.encode()})
    with pytest.raises(ValueError):
        aemo.parse_dispatch_price(path)


def test_data_row_before_header_raises(tmp_path: Path) -> None:
    no_header = CSV_TEXT.replace(HEADER + "\n", "")
    path = _zip(tmp_path / "bad.zip", {"BAD.CSV": no_header.encode()})
    with pytest.raises(ValueError, match="before header"):
        aemo.parse_dispatch_price(path)
