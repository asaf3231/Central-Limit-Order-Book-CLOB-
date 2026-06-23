"""The local order book — a price-level-aggregated view of one Binance spot pair.

PURE data structure: no network, no clock, no I/O. Each side is a ``sortedcontainers.SortedDict``
keyed by exact ``Decimal`` price → absolute ``Decimal`` quantity (CLAUDE.md §9 decision; NOTES.md
2026-06-23). The synchronization / gap-recovery logic lives in `clob.sync` (Stage 3) and only drives
this structure; this module owns the *data structure*, not the *protocol*.

Complexity (stated honestly — QA `DOC4`):
  - apply a level (insert / update / remove):  **O(log n)**
  - best bid / best ask (positional index):    **O(log n)** via ``SortedDict.peekitem`` — NOT O(1)
  - top-N depth:                               **O(N log n)**
A red-black tree (e.g. ``bintrees``) gives the same asymptotics; ``SortedDict`` is maintained and, in
practice, cache-friendly. The O(1)-update alternative (a hashmap + maintained best-bid/ask pointers) is
recorded as the future-scale path in the design doc, not used here.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Optional

from sortedcontainers import SortedDict

from clob.events import DiffEvent, PriceLevel, Snapshot


class BookSide:
    """One side of the book (all bids, or all asks).

    Levels are stored ascending by price in a ``SortedDict``. ``descending=True`` (bids) means the best
    price is the **highest** (last index); ``descending=False`` (asks) means the best is the **lowest**
    (first index). Quantities are absolute: applying a level **replaces** its quantity; a quantity of 0
    **removes** the level, and removing an absent level is a no-op (Binance "normal" — CLAUDE.md §3.1).
    """

    def __init__(self, descending: bool) -> None:
        self._descending = descending
        self._levels: SortedDict = SortedDict()  # Decimal price -> Decimal quantity

    def apply(self, price: Decimal, quantity: Decimal) -> None:
        """Set the absolute quantity at ``price`` (QA `BOOK1`); ``quantity == 0`` removes it (`BOOK2`)."""
        if quantity == 0:
            self._levels.pop(price, None)  # absent-level remove is a deliberate no-op
        else:
            self._levels[price] = quantity

    def best(self) -> Optional[PriceLevel]:
        """The best price level on this side, or ``None`` if empty (QA `BOOK3`). O(log n)."""
        if not self._levels:
            return None
        index = -1 if self._descending else 0
        price, quantity = self._levels.peekitem(index)
        return PriceLevel(price, quantity)

    def top(self, n: int) -> list[PriceLevel]:
        """The best ``n`` levels in price order — bids descending, asks ascending (QA `BOOK4`)."""
        size = len(self._levels)
        count = min(n, size) if n > 0 else 0
        out: list[PriceLevel] = []
        for i in range(count):
            index = (size - 1 - i) if self._descending else i
            price, quantity = self._levels.peekitem(index)
            out.append(PriceLevel(price, quantity))
        return out

    def __len__(self) -> int:
        return len(self._levels)


class OrderBook:
    """A local order book: bids, asks, and the ``last_update_id`` of the last applied state."""

    def __init__(self) -> None:
        self.bids = BookSide(descending=True)
        self.asks = BookSide(descending=False)
        self.last_update_id: int = 0

    def apply_snapshot(self, snapshot: Snapshot) -> None:
        """Reset the book to a REST snapshot's state (CLAUDE.md §3.1 step 2)."""
        self.bids = BookSide(descending=True)
        self.asks = BookSide(descending=False)
        for level in snapshot.bids:
            self.bids.apply(level.price, level.quantity)
        for level in snapshot.asks:
            self.asks.apply(level.price, level.quantity)
        self.last_update_id = snapshot.last_update_id

    def apply_event(self, event: DiffEvent) -> None:
        """Apply one diff event's absolute level updates and advance ``last_update_id`` to its ``u``.

        This is the raw level-application step; *which* events to apply (drop-stale, first-event rule,
        gap detection) is decided by `clob.sync` (Stage 3), not here.
        """
        for level in event.bids:
            self.bids.apply(level.price, level.quantity)
        for level in event.asks:
            self.asks.apply(level.price, level.quantity)
        self.last_update_id = event.final_update_id

    def best_bid(self) -> Optional[PriceLevel]:
        return self.bids.best()

    def best_ask(self) -> Optional[PriceLevel]:
        return self.asks.best()

    def spread(self) -> Optional[Decimal]:
        """``best_ask - best_bid`` (exact Decimal), or ``None`` if either side is empty."""
        bid, ask = self.best_bid(), self.best_ask()
        if bid is None or ask is None:
            return None
        return ask.price - bid.price

    def is_crossed(self) -> bool:
        """True if ``best_bid >= best_ask`` — an anomaly under correct application (QA `BOOK5`)."""
        bid, ask = self.best_bid(), self.best_ask()
        return bid is not None and ask is not None and bid.price >= ask.price

    def top_n(self, n: int) -> tuple[list[PriceLevel], list[PriceLevel]]:
        """The best ``n`` levels per side: ``(bids_desc, asks_asc)`` (QA `BOOK4`)."""
        return self.bids.top(n), self.asks.top(n)
