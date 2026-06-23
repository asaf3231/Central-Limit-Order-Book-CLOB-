"""Observability — metrics, structured logging, and anomaly alarms (deliverable c, the monitoring plan).

`Monitor` implements the synchronizer's `Observer` hooks. It **computes** every metric from real state —
never hardcoded (QA `MON1`): feed lag (apply-time − event-time), throughput, gap/resync counts, book
depth, best bid/ask, crossed-book. It raises **structured** anomaly alarms (QA `MON2`) for gaps, feed-lag
breaches, resync storms, and crossed books, and emits structured lifecycle log lines (QA `MON3`). Time is
**injected** (a ``clock_ms`` callable), so under a fixed clock every metric is reproducible (QA `MON4`).
PURE of network; no secret ever enters a log line (CLAUDE.md §7).
"""

from __future__ import annotations

import logging
import time
from collections import deque
from dataclasses import dataclass
from decimal import Decimal
from typing import Callable, Optional

from clob import config


def _wallclock_ms() -> int:
    return int(time.time() * 1000)


@dataclass(frozen=True)
class Anomaly:
    """A detected problem, carrying the offending value (QA `MON2`)."""

    kind: str        # "gap" | "feed_lag" | "resync_storm" | "crossed_book"
    detail: str
    value: object


@dataclass(frozen=True)
class Metrics:
    """A computed snapshot of the system's health (QA `MON1`)."""

    applied: int
    dropped_stale: int
    gaps: int
    resyncs: int
    throughput_eps: float
    last_feed_lag_ms: Optional[int]
    max_feed_lag_ms: int
    bid_levels: int
    ask_levels: int
    best_bid: Optional[Decimal]
    best_ask: Optional[Decimal]
    spread: Optional[Decimal]
    crossed: bool
    anomaly_count: int


class Monitor:
    """Observes a `Synchronizer` run and reports metrics + anomalies."""

    _RESYNC_WINDOW_MS = 60_000   # trailing window for the resyncs-per-minute storm check

    def __init__(
        self,
        clock_ms: Callable[[], int] = _wallclock_ms,
        logger: Optional[logging.Logger] = None,
        max_feed_lag_ms: int = config.MAX_FEED_LAG_MS,
        max_resync_per_min: int = config.MAX_RESYNC_PER_MIN,
    ) -> None:
        self._now = clock_ms
        self._log = logger or logging.getLogger("clob.monitor")
        self._max_lag = max_feed_lag_ms
        self._max_resync_per_min = max_resync_per_min
        self._applied = 0
        self._dropped = 0
        self._gaps = 0
        self._resyncs = 0
        self._start_ms: Optional[int] = None
        self._end_ms: Optional[int] = None
        self._last_lag: Optional[int] = None
        self._max_seen_lag = 0
        self._resync_times: deque[int] = deque()
        self._anomalies: list[Anomaly] = []

    # --- synchronizer Observer hooks ---

    def on_snapshot(self, snapshot, book) -> None:
        self._emit("snapshot_loaded", lastUpdateId=snapshot.last_update_id,
                   bids=len(book.bids), asks=len(book.asks))

    def on_applied(self, event, book) -> None:
        now = self._now()
        if self._start_ms is None:
            self._start_ms = now
        self._end_ms = now
        self._applied += 1
        lag = now - event.event_time
        self._last_lag = lag
        self._max_seen_lag = max(self._max_seen_lag, lag)
        if lag > self._max_lag:
            self._raise(Anomaly("feed_lag", f"apply lag {lag}ms exceeds {self._max_lag}ms", lag))
        if book.is_crossed():
            bid, ask = book.best_bid(), book.best_ask()
            self._raise(Anomaly("crossed_book",
                                f"best_bid {bid.price} >= best_ask {ask.price}", (bid.price, ask.price)))
        self._log.debug("applied u=%s lag_ms=%s", event.final_update_id, lag)

    def on_dropped(self, event) -> None:
        self._dropped += 1

    def on_gap(self, event, book) -> None:
        self._gaps += 1
        self._emit("gap_detected", U=event.first_update_id)
        self._raise(Anomaly("gap", f"non-contiguous stream at U={event.first_update_id}",
                            event.first_update_id))

    def on_resync(self) -> None:
        now = self._now()
        self._resyncs += 1
        self._resync_times.append(now)
        while self._resync_times and now - self._resync_times[0] > self._RESYNC_WINDOW_MS:
            self._resync_times.popleft()
        if len(self._resync_times) > self._max_resync_per_min:
            self._raise(Anomaly("resync_storm",
                                f"{len(self._resync_times)} resyncs within 60s exceeds "
                                f"{self._max_resync_per_min}/min", len(self._resync_times)))
        self._emit("resync", total=self._resyncs)

    # --- queries ---

    def metrics(self, book) -> Metrics:
        bid, ask = book.best_bid(), book.best_ask()
        return Metrics(
            applied=self._applied,
            dropped_stale=self._dropped,
            gaps=self._gaps,
            resyncs=self._resyncs,
            throughput_eps=self._throughput(),
            last_feed_lag_ms=self._last_lag,
            max_feed_lag_ms=self._max_seen_lag,
            bid_levels=len(book.bids),
            ask_levels=len(book.asks),
            best_bid=bid.price if bid else None,
            best_ask=ask.price if ask else None,
            spread=book.spread(),
            crossed=book.is_crossed(),
            anomaly_count=len(self._anomalies),
        )

    def anomalies(self) -> list[Anomaly]:
        return list(self._anomalies)

    def _throughput(self) -> float:
        if self._start_ms is None or self._end_ms is None or self._end_ms <= self._start_ms:
            return 0.0
        return self._applied / ((self._end_ms - self._start_ms) / 1000.0)

    def _raise(self, anomaly: Anomaly) -> None:
        self._anomalies.append(anomaly)
        self._log.warning("anomaly kind=%s detail=%s", anomaly.kind, anomaly.detail)

    def _emit(self, event: str, **fields) -> None:
        self._log.info("%s %s", event, " ".join(f"{k}={v}" for k, v in fields.items()))
