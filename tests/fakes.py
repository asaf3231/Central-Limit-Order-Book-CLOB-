"""In-memory test doubles and builders — deterministic, never network. Imported by the sync tests
(`from fakes import ...`; pytest's prepend import mode puts tests/ on sys.path)."""

from __future__ import annotations

from decimal import Decimal
from typing import Iterable, Sequence

from clob.events import DiffEvent, PriceLevel, Snapshot


class FakeFeed:
    """A programmable `Feed`: a scripted list of snapshots + a fixed event list.

    ``snapshot()`` returns the next scripted snapshot, repeating the last one once exhausted (so a
    resync that keeps re-fetching a too-old snapshot is reproducible and stays bounded). Never networks.
    """

    def __init__(self, snapshots: Sequence[Snapshot], events: Sequence[DiffEvent]) -> None:
        self._snapshots = list(snapshots)
        self._events = list(events)
        self._index = 0

    def snapshot(self) -> Snapshot:
        snap = self._snapshots[min(self._index, len(self._snapshots) - 1)]
        self._index += 1
        return snap

    def events(self) -> Iterable[DiffEvent]:
        return iter(self._events)


def _levels(pairs):
    return tuple(PriceLevel(Decimal(str(p)), Decimal(str(q))) for p, q in pairs)


def make_snapshot(last_update_id: int, bids=(), asks=()) -> Snapshot:
    return Snapshot(last_update_id=last_update_id, bids=_levels(bids), asks=_levels(asks))


def make_event(first_u: int, final_u: int, bids=(), asks=(), event_time: int = 1) -> DiffEvent:
    return DiffEvent(
        event_type="depthUpdate",
        event_time=event_time,
        symbol="BTCUSDT",
        first_update_id=first_u,
        final_update_id=final_u,
        bids=_levels(bids),
        asks=_levels(asks),
    )


class StepClock:
    """A deterministic clock: each call returns the current ms then advances by ``step_ms``."""

    def __init__(self, start_ms: int = 0, step_ms: int = 0) -> None:
        self._t = start_ms
        self._step = step_ms

    def __call__(self) -> int:
        now = self._t
        self._t += self._step
        return now
