"""Synchronizer — SYNC1..SYNC4 and GAP1..GAP2, driven by a deterministic FakeFeed (no network)."""

from __future__ import annotations

from decimal import Decimal

import pytest

from clob.book import OrderBook
from clob.sync import ResyncLimitExceeded, Synchronizer
from fakes import FakeFeed, make_event, make_snapshot


def test_snapshot_initializes_then_applies_in_order():  # SYNC1 + SYNC4
    snap = make_snapshot(100, bids=[("10", "1")], asks=[("11", "1")])
    events = [
        make_event(101, 101, bids=[("10", "2")]),   # update bid 10 -> 2
        make_event(102, 103, asks=[("12", "5")]),   # add ask 12
        make_event(104, 104, bids=[("9", "7")]),    # add bid 9
    ]
    sync = Synchronizer(FakeFeed([snap], events))
    book = sync.run()
    assert book.last_update_id == 104                # advanced to the last event's u (SYNC4)
    assert book.best_bid().price == Decimal("10") and book.best_bid().quantity == Decimal("2")
    assert book.best_ask().price == Decimal("11")
    assert sync.stats.applied == 3 and sync.stats.dropped_stale == 0 and sync.stats.gaps == 0


def test_drops_stale_events():  # SYNC2
    snap = make_snapshot(100, bids=[("10", "1")])
    events = [
        make_event(95, 98, bids=[("10", "999")]),   # u=98 <= 100 -> stale, dropped
        make_event(99, 100, bids=[("10", "888")]),  # u=100 <= 100 -> stale, dropped
        make_event(101, 101, bids=[("10", "2")]),   # first applicable (U=101 <= 101 <= u)
    ]
    sync = Synchronizer(FakeFeed([snap], events))
    book = sync.run()
    assert sync.stats.dropped_stale == 2
    assert book.best_bid().quantity == Decimal("2")  # the stale 999/888 never applied
    assert book.last_update_id == 101


def test_first_event_rule_satisfied_at_boundary():  # SYNC3 (happy)
    snap = make_snapshot(100)
    # U == lastUpdateId+1 exactly, the tightest valid first event.
    sync = Synchronizer(FakeFeed([snap], [make_event(101, 105, bids=[("10", "1")])]))
    book = sync.run()
    assert book.last_update_id == 105 and sync.stats.applied == 1


def test_snapshot_too_old_triggers_resync():  # SYNC3 (too-old branch)
    s0 = make_snapshot(100)                          # too old: first event starts at 110
    s1 = make_snapshot(109, bids=[("10", "1")])      # fresh enough: 110 == 109+1
    events = [make_event(110, 110, bids=[("10", "2")])]
    sync = Synchronizer(FakeFeed([s0, s1], events))
    book = sync.run()
    assert sync.stats.resyncs == 1                   # re-fetched because U(110) > L0+1(101)
    assert book.last_update_id == 110
    assert book.best_bid().quantity == Decimal("2")


def test_gap_detected_and_resynced():  # GAP1 + GAP2
    s0 = make_snapshot(100, bids=[("10", "1")])
    s1 = make_snapshot(150, bids=[("10", "9")])      # resync target
    events = [
        make_event(101, 101, bids=[("10", "2")]),    # applied onto s0
        make_event(151, 151, bids=[("10", "3")]),    # U=151 != prev_u+1(102) -> GAP -> resync to s1
    ]
    sync = Synchronizer(FakeFeed([s0, s1], events))
    book = sync.run()
    assert sync.stats.gaps == 1 and sync.stats.resyncs == 1
    assert book.last_update_id == 151
    assert book.best_bid().quantity == Decimal("3")  # s1 (9) then event 151 set it to 3


def test_separate_gaps_each_recover_without_exhausting_budget():  # GAP2 (consecutive, not lifetime)
    # Two distinct gaps, each a single resync with a successful apply between. With max_resyncs=1 this
    # must NOT raise: the bound is on *consecutive* resyncs, reset by progress. (Lifetime semantics
    # would wrongly kill the book on the 2nd gap.)
    s0 = make_snapshot(100, bids=[("10", "1")])
    s1 = make_snapshot(150, bids=[("10", "2")])
    s2 = make_snapshot(200, bids=[("10", "3")])
    events = [
        make_event(101, 101, bids=[("10", "5")]),   # apply onto s0
        make_event(151, 151, bids=[("10", "6")]),   # gap -> resync to s1, apply
        make_event(201, 201, bids=[("10", "7")]),   # gap -> resync to s2, apply
    ]
    sync = Synchronizer(FakeFeed([s0, s1, s2], events), max_resyncs=1)
    book = sync.run()
    assert sync.stats.gaps == 2 and sync.stats.resyncs == 2
    assert book.last_update_id == 201 and book.best_bid().quantity == Decimal("7")


def test_resync_is_bounded_and_fails_loudly():  # GAP2 (bound)
    # The snapshot is always too old (L=100) while events keep starting far ahead -> endless resync,
    # bounded by max_resyncs, then ResyncLimitExceeded (no infinite silent loop).
    snap = make_snapshot(100)
    events = [make_event(200 + i, 200 + i, bids=[("10", "1")]) for i in range(10)]
    sync = Synchronizer(FakeFeed([snap], events), max_resyncs=3)
    with pytest.raises(ResyncLimitExceeded):
        sync.run()
    assert sync.stats.resyncs == 4                    # 3 allowed, the 4th raises
