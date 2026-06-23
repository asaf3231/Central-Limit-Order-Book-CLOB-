"""Monitoring — MON1..MON4. Metrics computed, anomalies structured, logging structured, deterministic."""

from __future__ import annotations

import logging

import pytest

from clob.feed import ReplayFeed
from clob.monitor import Monitor
from clob.sync import ResyncLimitExceeded, Synchronizer
from fakes import FakeFeed, StepClock, make_event, make_snapshot


def test_metrics_are_computed_over_replay():  # MON1
    mon = Monitor(clock_ms=StepClock(start_ms=0, step_ms=5))
    sync = Synchronizer(ReplayFeed.from_fixtures(), observer=mon)
    book = sync.run()
    m = mon.metrics(book)
    # Every field reflects the actual run / book — nothing hardcoded.
    assert m.applied == sync.stats.applied and m.dropped_stale == sync.stats.dropped_stale
    assert m.gaps == 0 and m.resyncs == 0
    assert m.bid_levels == len(book.bids) and m.ask_levels == len(book.asks)
    assert m.best_bid == book.best_bid().price and m.best_ask == book.best_ask().price
    assert m.spread == book.spread() and not m.crossed
    assert m.throughput_eps > 0


def test_feed_lag_anomaly():  # MON2
    mon = Monitor(clock_ms=lambda: 7000, max_feed_lag_ms=5000)
    feed = FakeFeed([make_snapshot(100)], [make_event(101, 101, event_time=1000, bids=[("10", "1")])])
    Synchronizer(feed, observer=mon).run()
    lag = [a for a in mon.anomalies() if a.kind == "feed_lag"]
    assert lag and lag[0].value == 6000      # 7000 - 1000


def test_crossed_book_anomaly():  # MON2
    mon = Monitor(clock_ms=lambda: 0)
    feed = FakeFeed(
        [make_snapshot(100, bids=[("10", "1")], asks=[("11", "1")])],
        [make_event(101, 101, bids=[("11", "5")])],   # a bid at 11 == the ask 11 -> crossed
    )
    Synchronizer(feed, observer=mon).run()
    assert any(a.kind == "crossed_book" for a in mon.anomalies())


def test_gap_anomaly():  # MON2
    mon = Monitor(clock_ms=lambda: 0)
    feed = FakeFeed(
        [make_snapshot(100, bids=[("10", "1")]), make_snapshot(150, bids=[("10", "2")])],
        [make_event(101, 101, bids=[("10", "2")]), make_event(151, 151, bids=[("10", "3")])],
    )
    Synchronizer(feed, observer=mon).run()
    assert any(a.kind == "gap" for a in mon.anomalies())


def test_resync_storm_anomaly():  # MON2
    mon = Monitor(clock_ms=lambda: 0, max_resync_per_min=2)
    feed = FakeFeed([make_snapshot(100)], [make_event(200, 200, bids=[("10", "1")])])  # snapshot always too old
    with pytest.raises(ResyncLimitExceeded):
        Synchronizer(feed, max_resyncs=10, observer=mon).run()
    assert any(a.kind == "resync_storm" for a in mon.anomalies())


def test_structured_logging(caplog):  # MON3
    logger = logging.getLogger("test.clob.monitor")
    mon = Monitor(clock_ms=lambda: 0, logger=logger)
    feed = FakeFeed(
        [make_snapshot(100, bids=[("10", "1")]), make_snapshot(150, bids=[("10", "2")])],
        [make_event(101, 101, bids=[("10", "2")]), make_event(151, 151, bids=[("10", "3")])],
    )
    with caplog.at_level(logging.INFO, logger="test.clob.monitor"):
        Synchronizer(feed, observer=mon).run()
    text = caplog.text
    for token in ("snapshot_loaded", "gap_detected", "resync", "anomaly"):
        assert token in text


def test_metrics_deterministic_under_fixed_clock():  # MON4
    def run():
        mon = Monitor(clock_ms=StepClock(start_ms=0, step_ms=5))
        book = Synchronizer(ReplayFeed.from_fixtures(), observer=mon).run()
        return mon.metrics(book), mon.anomalies()

    m1, a1 = run()
    m2, a2 = run()
    assert m1 == m2 and a1 == a2
