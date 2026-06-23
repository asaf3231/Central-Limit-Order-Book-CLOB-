"""The synchronizer — Binance's "manage a local order book correctly" procedure (CLAUDE.md §3.1).

PURE and feed-agnostic: it drives an `OrderBook` from a `Feed` (a snapshot source + a diff-event
stream). It drops stale events, enforces the first-event rule, applies updates in order, detects gaps
(``U != prev_u + 1``), and re-synchronizes from a fresh snapshot — **bounded** by ``RESYNC_MAX_RETRIES``
so a resync storm fails loudly instead of looping forever.

No network and no clock here — live vs replay differ *only* in the `Feed` (Stage 4). In particular there
is **no sleep/backoff in this module**: ``RESYNC_BACKOFF_S`` is applied by the live feed's ``snapshot()``
(a real REST re-fetch), keeping the synchronizer deterministic for the offline suite (CLAUDE.md §5/§8).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Optional, Protocol

from clob import config
from clob.book import OrderBook
from clob.events import DiffEvent, Snapshot


class Feed(Protocol):
    """The synchronizer's only data dependency (consumer-driven; impls in `clob.feed`, Stage 4).

    ``snapshot()`` returns a (fresh) REST depth snapshot — called once at init and again on each resync.
    ``events()`` yields the diff-depth events in arrival order (already buffered, per the procedure).
    """

    def snapshot(self) -> Snapshot: ...

    def events(self) -> Iterable[DiffEvent]: ...


class Observer(Protocol):
    """Optional lifecycle hooks for observability (impl: `clob.monitor.Monitor`, Stage 5).

    Additive and side-effect-free to the synchronizer — the default is a no-op, so the §3.1 logic and
    every existing test are unaffected. The synchronizer never depends on what an observer does.
    """

    def on_snapshot(self, snapshot: "Snapshot", book) -> None: ...
    def on_applied(self, event: "DiffEvent", book) -> None: ...
    def on_dropped(self, event: "DiffEvent") -> None: ...
    def on_gap(self, event: "DiffEvent", book) -> None: ...
    def on_resync(self) -> None: ...


class _NullObserver:
    """The default observer: every hook is a no-op."""

    def on_snapshot(self, snapshot, book): pass
    def on_applied(self, event, book): pass
    def on_dropped(self, event): pass
    def on_gap(self, event, book): pass
    def on_resync(self): pass


_NULL_OBSERVER = _NullObserver()


class ResyncLimitExceeded(RuntimeError):
    """Raised when resync attempts exceed ``RESYNC_MAX_RETRIES`` — the book cannot be kept consistent."""


@dataclass
class SyncStats:
    """Counters the monitor (Stage 5) reads; every field is computed, never asserted."""

    applied: int = 0          # events applied to the book
    dropped_stale: int = 0    # events dropped because u <= lastUpdateId (SYNC2)
    gaps: int = 0             # contiguity breaks detected (GAP1)
    resyncs: int = 0          # snapshot re-fetches performed (GAP2)


class Synchronizer:
    """Maintains a local `OrderBook` consistent with a `Feed`, recovering from gaps (CLAUDE.md §3.1)."""

    def __init__(
        self,
        feed: Feed,
        max_resyncs: int = config.RESYNC_MAX_RETRIES,
        observer: Observer = _NULL_OBSERVER,
    ) -> None:
        self._feed = feed
        self._max_resyncs = max_resyncs
        self._observer = observer
        self.book = OrderBook()
        self.stats = SyncStats()
        self._awaiting_first = True          # True until the first event after a snapshot is applied
        self._prev_u: Optional[int] = None   # last applied event's final update id (u)
        self._failed_resyncs = 0             # CONSECUTIVE resyncs without progress; reset on any apply

    def run(self) -> OrderBook:
        """Initialize from a snapshot, then apply the whole event stream, recovering from any gaps."""
        self._load_snapshot()
        for event in self._feed.events():
            self._process(event)
        return self.book

    def _load_snapshot(self) -> None:
        """Fetch a snapshot and (re)initialize the book to it (CLAUDE.md §3.1 steps 2 / 7-resync)."""
        snapshot = self._feed.snapshot()
        self.book.apply_snapshot(snapshot)
        self._awaiting_first = True
        self._prev_u = None
        self._observer.on_snapshot(snapshot, self.book)

    def _process(self, event: DiffEvent) -> None:
        last = self.book.last_update_id
        if self._awaiting_first:
            # Step 4 — drop events fully covered by the snapshot (u <= lastUpdateId).
            if event.final_update_id <= last:
                self.stats.dropped_stale += 1
                self._observer.on_dropped(event)
                return
            # Step 5 — the first applied event must satisfy U <= lastUpdateId+1 <= u. If U is already
            # past lastUpdateId+1, the snapshot is too old (we missed events) → re-fetch (SYNC3).
            if event.first_update_id > last + 1:
                self._resync(event)
                return
            self._apply(event)
            self._awaiting_first = False
            return
        # Synced — step 6/7: each event's U must equal prev_u + 1; a break is a gap (GAP1) → resync.
        if event.first_update_id != self._prev_u + 1:
            self.stats.gaps += 1
            self._observer.on_gap(event, self.book)
            self._resync(event)
            return
        self._apply(event)

    def _apply(self, event: DiffEvent) -> None:
        self.book.apply_event(event)
        self._prev_u = event.final_update_id
        self.stats.applied += 1
        self._failed_resyncs = 0   # progress = recovery succeeded → reset the consecutive-resync guard
        self._observer.on_applied(event, self.book)

    def _resync(self, trigger: DiffEvent) -> None:
        """Re-initialize from a fresh snapshot and re-evaluate the triggering event (GAP2; bounded).

        The bound is on *consecutive* resyncs (re-fetches that make no progress) — a successful apply
        resets it. This stops an unrecoverable resync storm (snapshot perpetually too old) while never
        penalizing a long-lived feed for recovering from many separate gaps over its lifetime.
        """
        self.stats.resyncs += 1
        self._failed_resyncs += 1
        self._observer.on_resync()
        if self._failed_resyncs > self._max_resyncs:
            raise ResyncLimitExceeded(
                f"exceeded {self._max_resyncs} consecutive resyncs — cannot keep the local book consistent"
            )
        self._load_snapshot()
        self._process(trigger)
