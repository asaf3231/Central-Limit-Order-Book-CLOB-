"""Before/after print + replay demo — PRINT1..PRINT3, RUN1, and the full seven-module ENV4."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from clob import render
from clob.book import OrderBook
from fakes import make_event, make_snapshot

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))
import print_book  # noqa: E402
import replay  # noqa: E402

# Appendix-A example values that must never be transcribed into the engine/print code (QA PRINT1/LEAK1).
APPENDIX_A_LITERALS = [
    "4.0000000", "431.0000000", "4.0000020", "0.0024000", "0.0026000",
    "100.0000000", "12.0000000", "10.0000000",
]


def test_render_book_is_deterministic():
    book = OrderBook()
    book.apply_snapshot(make_snapshot(5, bids=[("10", "1"), ("9", "2")], asks=[("11", "3")]))
    assert render.render_book(book) == render.render_book(book)
    text = render.render_book(book)
    assert "lastUpdateId=5" in text and "BIDS" in text and "ASKS" in text


def test_before_after_is_computed_and_changes():  # PRINT2
    text = print_book.build_before_after()
    assert "BEFORE UPDATE" in text and "AFTER UPDATE" in text and "UPDATE depthUpdate U=" in text
    # the two snapshots carry different lastUpdateIds -> the update really advanced the book
    before_id = text.split("BEFORE UPDATE (symbol=BTCUSDT, lastUpdateId=")[1].split(")")[0]
    after_id = text.split("AFTER UPDATE (symbol=BTCUSDT, lastUpdateId=")[1].split(")")[0]
    assert int(after_id) > int(before_id)


def test_before_after_is_byte_identical():  # PRINT3
    assert print_book.build_before_after() == print_book.build_before_after()


def test_print_code_has_no_appendix_values():  # PRINT1 / LEAK2
    for name in ("scripts/print_book.py", "clob/render.py"):
        src = (REPO_ROOT / name).read_text()
        for literal in APPENDIX_A_LITERALS:
            assert literal not in src, f"{literal!r} hardcoded in {name}"


def test_replay_demo_recovers_from_gap():  # RUN1
    summary = replay.run_replay(synthesize_gap=True)
    assert "RUN SUMMARY" in summary
    assert "gaps=1" in summary and "resyncs=1" in summary
    assert "crossed=False" in summary


def _run_cli(script: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, f"scripts/{script}"],
        cwd=REPO_ROOT,
        env={"PYTHONPATH": str(REPO_ROOT), "PATH": ""},
        capture_output=True,
        text=True,
    )


def test_print_cli_runs():  # RUN1 (one-command)
    proc = _run_cli("print_book.py")
    assert proc.returncode == 0, proc.stderr
    assert "BEFORE UPDATE" in proc.stdout and "AFTER UPDATE" in proc.stdout


def test_replay_cli_runs():  # RUN1 (one-command)
    proc = _run_cli("replay.py")
    assert proc.returncode == 0, proc.stderr
    assert "RUN SUMMARY" in proc.stdout


def test_full_package_import_safety_env4():  # ENV4 — all seven modules
    proc = subprocess.run(
        [sys.executable, "-c",
         "import clob.config, clob.events, clob.book, clob.sync, clob.feed, clob.monitor, clob.render"],
        cwd="/tmp",
        env={"PYTHONPATH": str(REPO_ROOT), "PATH": ""},
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stderr == ""
