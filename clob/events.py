"""Wire contract: parse and validate Binance REST snapshots (and, from Stage 2, diff-depth events)
into typed, Decimal-exact records.

PURE — no network, no clock, no file beyond a path handed in explicitly. Prices and quantities are
``decimal.Decimal``, never ``float`` (CLAUDE.md §5 / QA `EVT3`): Binance sends them as JSON strings,
which ``Decimal`` consumes exactly. The Binance field keys come only from `clob.config` wire literals,
so parsing cannot drift (QA `EVT2`).

Covers both wire messages: the REST depth snapshot (`Snapshot`, QA `EVT1`) and the diff-depth stream
event (`DiffEvent`, QA `EVT2`/`EVT3`).
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Sequence

from clob import config


@dataclass(frozen=True)
class PriceLevel:
    """One aggregated price level: an exact price and the absolute quantity resting there."""

    price: Decimal
    quantity: Decimal


@dataclass(frozen=True)
class Snapshot:
    """A REST depth snapshot: the book's initial state at ``last_update_id``."""

    last_update_id: int
    bids: tuple[PriceLevel, ...]
    asks: tuple[PriceLevel, ...]


def _parse_levels(raw: object, field_name: str) -> tuple[PriceLevel, ...]:
    """Convert a Binance ``[[price, qty], ...]`` array into exact ``PriceLevel``s.

    Raises ``ValueError`` (not ``KeyError``/``TypeError``) on a malformed level so a bad input is a
    clean explicit error, not a later surprise mid-stream (QA `EVT1`).
    """
    if not isinstance(raw, Sequence) or isinstance(raw, (str, bytes)):
        raise ValueError(f"{field_name} must be an array of [price, qty] pairs, got {type(raw).__name__}")
    levels: list[PriceLevel] = []
    for pair in raw:
        if not isinstance(pair, Sequence) or isinstance(pair, (str, bytes)) or len(pair) < 2:
            raise ValueError(f"malformed {field_name} level: {pair!r}")
        # Binance sends price/qty as strings; Decimal(str) is exact. No float() ever (QA `EVT3`).
        levels.append(PriceLevel(Decimal(str(pair[0])), Decimal(str(pair[1]))))
    return tuple(levels)


def parse_snapshot(obj: dict) -> Snapshot:
    """Validate and convert a decoded REST depth-snapshot object into a ``Snapshot``."""
    for key in (config.WIRE_LAST_UPDATE_ID, config.WIRE_SNAPSHOT_BIDS, config.WIRE_SNAPSHOT_ASKS):
        if key not in obj:
            raise ValueError(f"snapshot missing required field {key!r}")
    try:
        last_update_id = int(obj[config.WIRE_LAST_UPDATE_ID])
    except (TypeError, ValueError) as exc:
        raise ValueError(f"snapshot {config.WIRE_LAST_UPDATE_ID!r} is not an integer") from exc
    return Snapshot(
        last_update_id=last_update_id,
        bids=_parse_levels(obj[config.WIRE_SNAPSHOT_BIDS], "bids"),
        asks=_parse_levels(obj[config.WIRE_SNAPSHOT_ASKS], "asks"),
    )


def load_snapshot(path: str | Path) -> Snapshot:
    """Load and validate a committed REST snapshot file (QA `EVT1`)."""
    return parse_snapshot(json.loads(Path(path).read_text()))


@dataclass(frozen=True)
class DiffEvent:
    """One diff-depth stream event: absolute price-level updates between two update ids.

    ``first_update_id`` (Binance ``U``) and ``final_update_id`` (``u``) drive the synchronization and
    gap-detection rule (CLAUDE.md §3.1). The ``bids``/``asks`` carry **absolute** quantities for the
    named price levels; a quantity of 0 means "remove this level" (handled in `clob.book`).
    """

    event_type: str
    event_time: int
    symbol: str
    first_update_id: int
    final_update_id: int
    bids: tuple[PriceLevel, ...]
    asks: tuple[PriceLevel, ...]


def _require_int(obj: dict, key: str) -> int:
    if key not in obj:
        raise ValueError(f"diff event missing required field {key!r}")
    try:
        return int(obj[key])
    except (TypeError, ValueError) as exc:
        raise ValueError(f"diff event field {key!r} is not an integer: {obj[key]!r}") from exc


def parse_event(obj: dict) -> DiffEvent:
    """Validate and convert a decoded diff-depth event into a ``DiffEvent`` (QA `EVT2`).

    Field keys come only from `clob.config` wire literals (no bare strings), so the wire contract has a
    single source of truth. A non-``depthUpdate`` event type is rejected — this stream carries only
    depth updates.
    """
    for key in (config.WIRE_EVENT_TYPE, config.WIRE_SYMBOL, config.WIRE_BIDS, config.WIRE_ASKS):
        if key not in obj:
            raise ValueError(f"diff event missing required field {key!r}")
    event_type = obj[config.WIRE_EVENT_TYPE]
    if event_type != config.EVENT_TYPE_DEPTH_UPDATE:
        raise ValueError(f"unexpected event type {event_type!r} (want {config.EVENT_TYPE_DEPTH_UPDATE!r})")
    return DiffEvent(
        event_type=event_type,
        event_time=_require_int(obj, config.WIRE_EVENT_TIME),
        symbol=obj[config.WIRE_SYMBOL],
        first_update_id=_require_int(obj, config.WIRE_FIRST_UPDATE_ID),
        final_update_id=_require_int(obj, config.WIRE_FINAL_UPDATE_ID),
        bids=_parse_levels(obj[config.WIRE_BIDS], "b"),
        asks=_parse_levels(obj[config.WIRE_ASKS], "a"),
    )


def load_diffs(path: str | Path) -> list[DiffEvent]:
    """Load and validate a committed diff-depth capture (one JSON object per line)."""
    events: list[DiffEvent] = []
    for line in Path(path).read_text().splitlines():
        line = line.strip()
        if line:
            events.append(parse_event(json.loads(line)))
    return events
