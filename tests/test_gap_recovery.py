"""GAP3 — deterministic end-to-end gap recovery on the REAL committed capture.

The capture's diffs are pristine and contiguous; the gap is synthesized here by dropping the disclosed
index range from the capture meta. Replaying the gapped stream must: apply onto S0 up to the gap, detect
the gap, resync to S1, and converge to exactly ``S1 + tail`` — computed, reproducible, never hardcoded.
"""

from __future__ import annotations

from clob import events
from clob.book import OrderBook
from clob.sync import Synchronizer
from fakes import FakeFeed

_ALL = 10_000_000  # larger than any side -> top_n returns every level, for full-book equality


def _full_state(book: OrderBook):
    bids, asks = book.top_n(_ALL)
    return book.last_update_id, bids, asks


def test_gap_recovery_on_committed_capture(snapshot_path, resync_snapshot_path, diffs_path, capture_meta):
    s0 = events.load_snapshot(snapshot_path)
    s1 = events.load_snapshot(resync_snapshot_path)
    diffs = events.load_diffs(diffs_path)

    g, m = capture_meta["injected_gap"]["drop_index_range"]
    first_applicable = capture_meta["first_applicable_index"]
    gapped = diffs[:g] + diffs[m + 1:]          # drop [g..m] -> a gap appears at the next event

    sync = Synchronizer(FakeFeed([s0, s1], gapped))
    book = sync.run()

    # Independently computed expected book: a fresh resync to S1 then the post-gap tail applied.
    expected = OrderBook()
    expected.apply_snapshot(s1)
    for event in diffs[m + 1:]:
        expected.apply_event(event)

    # Exactly one gap, exactly one resync, converging to S1 + tail.
    assert sync.stats.gaps == 1
    assert sync.stats.resyncs == 1
    assert sync.stats.dropped_stale == first_applicable          # events 0..first_applicable-1 are stale
    assert sync.stats.applied == (g - first_applicable) + (len(diffs) - (m + 1))

    # The converged book matches the independent computation, byte-for-byte across levels.
    assert _full_state(book) == _full_state(expected)
    assert book.last_update_id == expected.last_update_id == diffs[-1].final_update_id

    # And the recovered book is a sane market.
    assert not book.is_crossed()
    assert book.best_bid().price < book.best_ask().price


def test_clean_replay_without_gap_is_consistent(snapshot_path, diffs_path):
    """Sanity: replaying the FULL (un-gapped) capture from S0 applies cleanly with no gap, no resync."""
    s0 = events.load_snapshot(snapshot_path)
    diffs = events.load_diffs(diffs_path)
    sync = Synchronizer(FakeFeed([s0], diffs))
    book = sync.run()
    assert sync.stats.gaps == 0 and sync.stats.resyncs == 0
    assert book.last_update_id == diffs[-1].final_update_id
    assert not book.is_crossed()
