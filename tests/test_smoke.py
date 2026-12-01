"""Smoke test: the package imports."""

import nem_lakehouse


def test_package_imports() -> None:
    assert nem_lakehouse is not None
