"""Smoke test: the package imports."""

import project_name


def test_package_imports() -> None:
    assert project_name is not None
