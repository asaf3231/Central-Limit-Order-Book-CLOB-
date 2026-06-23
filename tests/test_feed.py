"""Feeds — FEED1..FEED4, SEC2, and full-package ENV4. The default suite is network-free."""

from __future__ import annotations

import ast
import subprocess
import sys
from pathlib import Path

from clob.feed import BinanceFeed, ReplayFeed
from clob.sync import Synchronizer
from fakes import FakeFeed

REPO_ROOT = Path(__file__).resolve().parents[1]


def _state(book):
    return book.last_update_id, book.top_n(10_000_000)


def test_replayfeed_full_replay_is_consistent():  # FEED2
    sync = Synchronizer(ReplayFeed.from_fixtures())
    book = sync.run()
    assert sync.stats.gaps == 0 and sync.stats.resyncs == 0   # committed diffs are contiguous from S0
    assert not book.is_crossed()
    assert book.best_bid().price < book.best_ask().price


def test_replayfeed_is_deterministic():  # FEED2
    a = Synchronizer(ReplayFeed.from_fixtures()).run()
    b = Synchronizer(ReplayFeed.from_fixtures()).run()
    assert _state(a) == _state(b)


def test_replayfeed_matches_fakefeed_swap(snapshot_path, resync_snapshot_path, diffs_path):  # FEED1
    from clob import events
    replay_book = Synchronizer(ReplayFeed.from_fixtures()).run()
    fake = FakeFeed(
        [events.load_snapshot(snapshot_path), events.load_snapshot(resync_snapshot_path)],
        events.load_diffs(diffs_path),
    )
    fake_book = Synchronizer(fake).run()
    # Same data through two different Feed impls -> identical book (the interface is the only seam).
    assert _state(replay_book) == _state(fake_book)


def test_binancefeed_is_lazy_no_connection_on_construction():  # FEED3
    feed = BinanceFeed()
    assert feed._ws is None and feed._http is None   # constructing builds no client, opens no socket


def test_no_network_clients_outside_feed_module():  # FEED4 / SEC2
    # httpx / websockets may be referenced only in clob/feed.py; every other clob/ module is network-free.
    offenders = []
    for path in (REPO_ROOT / "clob").glob("*.py"):
        if path.name == "feed.py":
            continue
        tree = ast.parse(path.read_text())
        for node in ast.walk(tree):
            names = []
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                names = [node.module]
            if any(n.split(".")[0] in {"httpx", "websockets"} for n in names):
                offenders.append(path.name)
    assert offenders == [], f"network libs imported outside feed.py: {offenders}"


def test_replay_path_uses_no_network(monkeypatch):  # SEC2
    # If the deterministic path tried to build a live client, this would explode. It must not.
    import clob.feed as feed_mod

    def _boom(*a, **k):
        raise AssertionError("the deterministic path must not construct a live client")

    monkeypatch.setattr(feed_mod.BinanceFeed, "_get_http", _boom)
    monkeypatch.setattr(feed_mod.BinanceFeed, "_ensure_ws", _boom)
    sync = Synchronizer(ReplayFeed.from_fixtures())
    sync.run()  # ReplayFeed touches neither client -> no AssertionError


def test_package_import_safety_env4():  # ENV4 (modules through Stage 4; render/monitor join at 5-6)
    proc = subprocess.run(
        [sys.executable, "-c", "import clob.config, clob.events, clob.book, clob.sync, clob.feed"],
        cwd="/tmp",
        env={"PYTHONPATH": str(REPO_ROOT), "PATH": ""},
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stderr == ""
