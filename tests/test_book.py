"""Order book core — BOOK1..BOOK5, plus application of the real committed snapshot."""

from __future__ import annotations

from decimal import Decimal

from clob import events
from clob.book import OrderBook
from clob.events import DiffEvent, PriceLevel


def D(x) -> Decimal:
    return Decimal(str(x))


def event(first_u: int, final_u: int, bids=(), asks=()) -> DiffEvent:
    return DiffEvent(
        event_type="depthUpdate",
        event_time=1,
        symbol="BTCUSDT",
        first_update_id=first_u,
        final_update_id=final_u,
        bids=tuple(PriceLevel(D(p), D(q)) for p, q in bids),
        asks=tuple(PriceLevel(D(p), D(q)) for p, q in asks),
    )


def test_apply_is_absolute_not_additive():  # BOOK1
    book = OrderBook()
    book.apply_event(event(1, 1, bids=[("100", "2")]))
    book.apply_event(event(2, 2, bids=[("100", "5")]))  # replaces, does not add to, 2
    assert book.best_bid() == PriceLevel(D("100"), D("5"))
    assert len(book.bids) == 1


def test_zero_quantity_removes_and_absent_remove_is_noop():  # BOOK2
    book = OrderBook()
    book.apply_event(event(1, 1, bids=[("100", "5"), ("99", "1")]))
    book.apply_event(event(2, 2, bids=[("100", "0")]))  # remove the 100 level
    assert len(book.bids) == 1
    assert book.best_bid() == PriceLevel(D("99"), D("1"))
    book.apply_event(event(3, 3, bids=[("12345", "0")]))  # remove an absent level -> no-op, no error
    assert len(book.bids) == 1


def test_best_bid_and_ask():  # BOOK3
    book = OrderBook()
    assert book.best_bid() is None and book.best_ask() is None  # empty -> None, no crash
    book.apply_event(event(1, 1, bids=[("100", "1"), ("101", "2"), ("99", "1")],
                           asks=[("201", "2"), ("200", "1")]))
    assert book.best_bid() == PriceLevel(D("101"), D("2"))  # highest bid
    assert book.best_ask() == PriceLevel(D("200"), D("1"))  # lowest ask


def test_top_n_ordering_and_bound():  # BOOK4
    book = OrderBook()
    book.apply_event(event(1, 1,
                           bids=[("100", "1"), ("101", "1"), ("102", "1"), ("103", "1")],
                           asks=[("200", "1"), ("201", "1"), ("202", "1")]))
    bids, asks = book.top_n(2)
    assert [lvl.price for lvl in bids] == [D("103"), D("102")]   # descending
    assert [lvl.price for lvl in asks] == [D("200"), D("201")]   # ascending
    # asking for more levels than exist returns only what exists
    bids_all, _ = book.top_n(99)
    assert len(bids_all) == 4


def test_is_crossed():  # BOOK5
    book = OrderBook()
    book.apply_event(event(1, 1, bids=[("100", "1")], asks=[("101", "1")]))
    assert not book.is_crossed()                 # bid 100 < ask 101
    book.apply_event(event(2, 2, bids=[("101", "1")]))
    assert book.is_crossed()                     # bid 101 >= ask 101 -> anomaly
    empty = OrderBook()
    assert not empty.is_crossed()                # one/both sides empty -> not crossed


def test_apply_real_snapshot_is_consistent(snapshot_path):
    book = OrderBook()
    snap = events.load_snapshot(snapshot_path)
    book.apply_snapshot(snap)
    assert book.last_update_id == snap.last_update_id
    assert len(book.bids) > 0 and len(book.asks) > 0
    assert not book.is_crossed()                 # a real resting book is never crossed
    assert book.best_bid().price < book.best_ask().price
    assert book.spread() > 0


def test_apply_event_advances_last_update_id():
    book = OrderBook()
    book.apply_event(event(158, 160, bids=[("100", "1")]))
    assert book.last_update_id == 160
