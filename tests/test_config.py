"""Guards on `clob.config`: the Binance wire-field literals must stay byte-exact (the external
contract — CLAUDE.md §7), and import-safety must hold (QA `ENV4`, config scope for Stage 1)."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from clob import config

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_wire_literals_are_byte_exact():
    # These are Binance's documented field names. Drift here silently breaks parsing of real data.
    assert config.WIRE_EVENT_TYPE == "e"
    assert config.WIRE_EVENT_TIME == "E"
    assert config.WIRE_SYMBOL == "s"
    assert config.WIRE_FIRST_UPDATE_ID == "U"
    assert config.WIRE_FINAL_UPDATE_ID == "u"
    assert config.WIRE_BIDS == "b"
    assert config.WIRE_ASKS == "a"
    assert config.WIRE_LAST_UPDATE_ID == "lastUpdateId"
    assert config.WIRE_SNAPSHOT_BIDS == "bids"
    assert config.WIRE_SNAPSHOT_ASKS == "asks"
    assert config.EVENT_TYPE_DEPTH_UPDATE == "depthUpdate"


def test_url_builders_are_pure_strings():
    assert config.depth_snapshot_url("BTCUSDT") == (
        "https://api.binance.com/api/v3/depth?symbol=BTCUSDT&limit=5000"
    )
    assert config.diff_stream_url("BTCUSDT") == "wss://stream.binance.com:9443/ws/btcusdt@depth"


def test_default_feed_mode_is_replay():
    # The deterministic, network-free path is the default; live is opt-in only (CLAUDE.md §1.2).
    assert config.DEFAULT_FEED_MODE == "replay"


def test_config_import_is_side_effect_free(tmp_path):
    """ENV4 (config scope): importing clob.config from an empty cwd has zero side effects."""
    proc = subprocess.run(
        [sys.executable, "-c", "import clob.config"],
        cwd=tmp_path,
        env={"PYTHONPATH": str(REPO_ROOT), "PATH": ""},
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stderr == ""
