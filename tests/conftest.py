"""Shared pytest fixtures. Offline and deterministic — every fixture reads the committed capture under
``data/fixtures/`` and touches no network (CLAUDE.md §8 / QA `ENV3`, `SEC2`)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
FIXTURES_DIR = REPO_ROOT / "data" / "fixtures"
SYMBOL = "btcusdt"


@pytest.fixture
def fixtures_dir() -> Path:
    return FIXTURES_DIR


@pytest.fixture
def snapshot_path() -> Path:
    return FIXTURES_DIR / f"{SYMBOL}.snapshot.json"


@pytest.fixture
def resync_snapshot_path() -> Path:
    return FIXTURES_DIR / f"{SYMBOL}.resync_snapshot.json"


@pytest.fixture
def diffs_path() -> Path:
    return FIXTURES_DIR / f"{SYMBOL}.diffs.jsonl"


@pytest.fixture
def capture_meta() -> dict:
    return json.loads((FIXTURES_DIR / f"{SYMBOL}.capture.meta.json").read_text())
