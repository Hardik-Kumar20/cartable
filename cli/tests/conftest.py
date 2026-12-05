"""Shared helpers for the cartable CLI tests."""

from __future__ import annotations

import io
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import pytest

from cartable_cli.cli import main

REPO = Path(__file__).resolve().parents[2]


def invoke(argv: list[str]) -> tuple[int, str, str]:
    stdout = io.StringIO()
    stderr = io.StringIO()
    with redirect_stdout(stdout), redirect_stderr(stderr):
        code = main(argv)
    return code, stdout.getvalue(), stderr.getvalue()


@pytest.fixture
def project(tmp_path: Path) -> Path:
    code, _out, err = invoke(["--root", str(tmp_path), "init"])
    assert code == 0, err
    return tmp_path


def open_card(root: Path, title: str = "Rate limit login", outcome: str | None = None) -> Path:
    argv = ["--root", str(root), "open", "--title", title]
    if outcome is not None:
        argv.extend(["--outcome", outcome])
    code, out, err = invoke(argv)
    assert code == 0, err
    path = Path(out.strip())
    assert path.is_file(), out
    return path
