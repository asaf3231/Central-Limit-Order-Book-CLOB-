"""Feeds — the **only** place network I/O is allowed (CLAUDE.md §2/§5; QA `FEED4`).

Two implementations of the synchronizer's `Feed` contract (`snapshot()` + `events()`):

  - `ReplayFeed`  — reads the committed capture; serves S0 then S1 (the resync target) on successive
    `snapshot()` calls and yields the recorded diff events. Deterministic, network-free, the default.
  - `BinanceFeed` — the live path: a REST depth snapshot (`httpx`) + the diff-depth WS stream
    (`websockets`). The network clients are **lazy** (`_get_http()` / `_ensure_ws()`), built on first
    use only — so `import clob.feed` and constructing a `BinanceFeed()` do nothing (import-safety,
    QA `ENV4`/`FEED3`). `httpx`/`websockets` are imported *inside* those methods, so the deterministic
    path never even loads them.

Both share the same `clob.sync.Synchronizer`, so live and replay are one code path (QA `LIVE3`).
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Iterable, Iterator, Optional

from clob import config
from clob.events import DiffEvent, Snapshot, load_diffs, load_snapshot, parse_event, parse_snapshot

_REPO_ROOT = Path(__file__).resolve().parents[1]
_FIXTURES_DIR = _REPO_ROOT / "data" / "fixtures"


class ReplayFeed:
    """Deterministic `Feed` over the committed capture (the default; CLAUDE.md §1.2 / QA `FEED2`).

    ``snapshot()`` returns S0 first, then S1 (the resync target) on every later call — matching how a
    live feed would hand back a *fresh* snapshot when the synchronizer resyncs. Never networks.
    """

    def __init__(
        self,
        snapshot_path: Path,
        resync_snapshot_path: Path,
        diffs_path: Path,
        drop_index_range: Optional[tuple[int, int]] = None,
    ) -> None:
        self._snapshots: list[Snapshot] = [load_snapshot(snapshot_path), load_snapshot(resync_snapshot_path)]
        diffs = load_diffs(diffs_path)
        if drop_index_range is not None:
            # Synthesize the disclosed gap by dropping [g..m] from the pristine stream (CLAUDE.md §4).
            g, m = drop_index_range
            diffs = diffs[:g] + diffs[m + 1:]
        self._diffs: list[DiffEvent] = diffs
        self._index = 0

    @classmethod
    def from_fixtures(
        cls,
        symbol: str = config.SYMBOL,
        fixtures_dir: Path = _FIXTURES_DIR,
        synthesize_gap: bool = False,
    ) -> "ReplayFeed":
        sym = config.validate_symbol(symbol).lower()
        drop_range = None
        if synthesize_gap:
            meta = json.loads((fixtures_dir / f"{sym}.capture.meta.json").read_text())
            g, m = meta["injected_gap"]["drop_index_range"]
            drop_range = (g, m)
        return cls(
            fixtures_dir / f"{sym}.snapshot.json",
            fixtures_dir / f"{sym}.resync_snapshot.json",
            fixtures_dir / f"{sym}.diffs.jsonl",
            drop_index_range=drop_range,
        )

    def snapshot(self) -> Snapshot:
        snap = self._snapshots[min(self._index, len(self._snapshots) - 1)]
        self._index += 1
        return snap

    def events(self) -> Iterable[DiffEvent]:
        return iter(self._diffs)


class BinanceFeed:
    """Live `Feed`: REST depth snapshot + diff-depth WS stream. GATED, lazy, the sole network egress.

    The WS connection is opened on the first `snapshot()` (or `events()`) call and begins buffering
    immediately — so events that arrive while the REST snapshot is fetched are not lost (the procedure's
    "buffer first" requirement; the synchronizer then drops the stale ones). ``RESYNC_BACKOFF_S`` is
    applied here, on a *re-fetch* (resync), keeping the pure synchronizer sleepless/deterministic.
    """

    def __init__(
        self,
        symbol: str = config.SYMBOL,
        stream: str = config.DIFF_DEPTH_STREAM,
        backoff_s: float = config.RESYNC_BACKOFF_S,
    ) -> None:
        self._symbol = symbol
        self._stream = stream
        self._backoff_s = backoff_s
        self._ws = None        # lazy: opened on first use (QA FEED3)
        self._http = None      # lazy
        self._snapshot_calls = 0

    def _get_http(self):
        if self._http is None:
            import httpx  # local import: the deterministic path never loads httpx
            self._http = httpx.Client(timeout=15.0)
        return self._http

    def _ensure_ws(self):
        if self._ws is None:
            from websockets.sync.client import connect  # local import; opens no socket until called
            self._ws = connect(config.diff_stream_url(self._symbol, self._stream))
        return self._ws

    def snapshot(self) -> Snapshot:
        # Start buffering the WS BEFORE the first snapshot so no event in the snapshot's wake is lost.
        self._ensure_ws()
        if self._snapshot_calls > 0:
            time.sleep(self._backoff_s)  # backoff on a re-fetch (resync), not the first snapshot
        self._snapshot_calls += 1
        resp = self._get_http().get(config.depth_snapshot_url(self._symbol))
        resp.raise_for_status()
        return parse_snapshot(resp.json())

    def events(self) -> Iterator[DiffEvent]:
        ws = self._ensure_ws()
        for message in ws:
            obj = json.loads(message)
            if obj.get(config.WIRE_EVENT_TYPE) == config.EVENT_TYPE_DEPTH_UPDATE:
                yield parse_event(obj)

    def close(self) -> None:
        if self._ws is not None:
            self._ws.close()
            self._ws = None
        if self._http is not None:
            self._http.close()
            self._http = None
