"""GATED live capture tool — records ONE real Binance public capture into data/fixtures/.

This is the ONLY way the committed fixture is produced. It is **not** on any deterministic path: it
touches the network (Binance public WS + REST), so it lives in scripts/ and is run by hand
(`make capture`). The committed result is what the deterministic suite and `make print` consume.

It follows the real Binance "manage a local order book correctly" procedure (CLAUDE.md §3.1):
  1. open the diff-depth WS stream and BUFFER events first;
  2. fetch the initial REST depth snapshot S0 (book init);
  3. keep buffering a contiguous run of events;
  4. fetch a later snapshot S1 (the deterministic resync target for gap recovery);
  5. buffer a short tail (continuation events after S1).

It writes four files, all REAL Binance data:
  <symbol>.snapshot.json          S0 — initial snapshot
  <symbol>.resync_snapshot.json   S1 — resync target
  <symbol>.diffs.jsonl            the pristine, contiguous diff-depth events (one JSON object per line)
  <symbol>.capture.meta.json      provenance + the DISCLOSED gap construction (a drop-range over the real
                                  events; the events themselves are never edited)

Usage:
  python scripts/capture_fixture.py [--symbol BTCUSDT] [--out data/fixtures]
"""

from __future__ import annotations

import argparse
import asyncio
import datetime as dt
import json
import time
from pathlib import Path

import httpx
import websockets

from clob import config

# Capture shape (denser @100ms stream → a rich fixture in ~15s of wall-clock).
CAPTURE_STREAM = "@depth@100ms"   # a valid Binance diff-depth stream; identical message shape to @depth
PREBUFFER_S = 2.0                 # buffer events BEFORE fetching S0 (so the first-event rule is demonstrable)
EVENTS_AFTER_S0 = 90              # contiguous events to collect before fetching S1
TAIL_EVENTS = 40                 # continuation events to collect after S1 (so S1 has events to resync onto)


async def _reader(ws, buf: list[dict]) -> None:
    """Continuously drain the WS into `buf` so no event is missed while snapshots are fetched."""
    async for message in ws:
        buf.append(json.loads(message))


async def _fetch_snapshot(client: httpx.AsyncClient, symbol: str) -> dict:
    resp = await client.get(config.depth_snapshot_url(symbol), timeout=15.0)
    resp.raise_for_status()
    return resp.json()


async def _wait_until(predicate, poll_s: float = 0.1, timeout_s: float = 120.0) -> None:
    start = time.monotonic()
    while not predicate():
        if time.monotonic() - start > timeout_s:
            raise TimeoutError("capture timed out waiting for enough events")
        await asyncio.sleep(poll_s)


async def capture(symbol: str, out_dir: Path) -> None:
    url = config.diff_stream_url(symbol, CAPTURE_STREAM)
    buf: list[dict] = []
    started_utc = dt.datetime.now(dt.timezone.utc).isoformat()

    async with websockets.connect(url, ping_interval=20) as ws:
        reader = asyncio.create_task(_reader(ws, buf))
        async with httpx.AsyncClient() as client:
            await asyncio.sleep(PREBUFFER_S)                       # (1) buffer first
            s0 = await _fetch_snapshot(client, symbol)             # (2) initial snapshot
            n_at_s0 = len(buf)
            await _wait_until(lambda: len(buf) >= n_at_s0 + EVENTS_AFTER_S0)  # (3) contiguous run
            s1 = await _fetch_snapshot(client, symbol)             # (4) resync target
            n_at_s1 = len(buf)
            await _wait_until(lambda: len(buf) >= n_at_s1 + TAIL_EVENTS)      # (5) tail
        reader.cancel()
    ended_utc = dt.datetime.now(dt.timezone.utc).isoformat()

    # Keep only depthUpdate events for our symbol, in arrival order (already ordered by the WS).
    events = [
        e for e in buf
        if e.get(config.WIRE_EVENT_TYPE) == config.EVENT_TYPE_DEPTH_UPDATE
        and e.get(config.WIRE_SYMBOL) == symbol
    ]
    if len(events) < 20:
        raise RuntimeError(f"too few events captured ({len(events)}) — re-run the capture")

    # Verify contiguity: each event's U must equal the previous event's u + 1. A natural gap here means
    # the capture itself is non-contiguous; re-run rather than commit a noisy fixture.
    for i in range(1, len(events)):
        u_prev = events[i - 1][config.WIRE_FINAL_UPDATE_ID]
        u_cur = events[i][config.WIRE_FIRST_UPDATE_ID]
        if u_cur != u_prev + 1:
            raise RuntimeError(
                f"non-contiguous capture at index {i}: U={u_cur} != prev u+1={u_prev + 1} — re-run"
            )

    l0 = s0[config.WIRE_LAST_UPDATE_ID]
    l1 = s1[config.WIRE_LAST_UPDATE_ID]

    # The first event applicable to S0 per the first-event rule: U <= l0+1 <= u.
    first_applicable = next(
        (i for i, e in enumerate(events)
         if e[config.WIRE_FIRST_UPDATE_ID] <= l0 + 1 <= e[config.WIRE_FINAL_UPDATE_ID]),
        None,
    )
    if first_applicable is None:
        raise RuntimeError("no event satisfies the first-event rule against S0 — re-run the capture")

    # The last event covered by S1 (last index with u <= l1): resync-to-S1 picks up at the next index.
    m = max((i for i, e in enumerate(events) if e[config.WIRE_FINAL_UPDATE_ID] <= l1), default=None)
    if m is None or m + 1 >= len(events):
        raise RuntimeError("S1 does not sit inside the event range with a tail — re-run the capture")

    # Disclosed gap construction: drop the contiguous block [g .. m] from the real stream at replay.
    # g is chosen in the early-middle of the applicable region so there is a clear pre-gap run, and the
    # block ends exactly at m so a resync to S1 converges cleanly (drop u<=l1, then first-event rule holds).
    g = first_applicable + max(1, (m - first_applicable) // 3)

    out_dir.mkdir(parents=True, exist_ok=True)
    sym = symbol.lower()
    (out_dir / f"{sym}.snapshot.json").write_text(json.dumps(s0, indent=2))
    (out_dir / f"{sym}.resync_snapshot.json").write_text(json.dumps(s1, indent=2))
    with (out_dir / f"{sym}.diffs.jsonl").open("w") as fh:
        for e in events:
            fh.write(json.dumps(e) + "\n")

    meta = {
        "_comment": "Real Binance public capture. The events in diffs.jsonl are PRISTINE (unedited). "
                    "The gap is SYNTHESIZED at replay by dropping the disclosed index range below — "
                    "it is never passed off as a naturally-occurring gap (CLAUDE.md §4/§5).",
        "symbol": symbol,
        "captured_stream": CAPTURE_STREAM,
        "rest_endpoint": config.depth_snapshot_url(symbol),
        "depth_limit": config.DEPTH_SNAPSHOT_LIMIT,
        "captured_at_utc": {"start": started_utc, "end": ended_utc},
        "event_count": len(events),
        "first_update_id_U": events[0][config.WIRE_FIRST_UPDATE_ID],
        "final_update_id_u": events[-1][config.WIRE_FINAL_UPDATE_ID],
        "snapshot_S0_lastUpdateId": l0,
        "resync_snapshot_S1_lastUpdateId": l1,
        "first_applicable_index": first_applicable,
        "injected_gap": {
            "drop_index_range": [g, m],
            "drop_count": m - g + 1,
            "last_applied_u_before_gap": events[g - 1][config.WIRE_FINAL_UPDATE_ID],
            "last_dropped_u": events[m][config.WIRE_FINAL_UPDATE_ID],
            "first_U_after_gap": events[m + 1][config.WIRE_FIRST_UPDATE_ID],
            "resync_target": "resync_snapshot (S1)",
        },
    }
    (out_dir / f"{sym}.capture.meta.json").write_text(json.dumps(meta, indent=2))

    print(f"captured {len(events)} events for {symbol}")
    print(f"  S0.lastUpdateId={l0}  S1.lastUpdateId={l1}")
    print(f"  first_applicable_index={first_applicable}  gap drop_range=[{g},{m}] "
          f"(drops {m - g + 1} events)  tail={len(events) - 1 - m} events")
    print(f"  wrote 4 files to {out_dir}/")


def main() -> None:
    parser = argparse.ArgumentParser(description="Capture a real Binance order-book fixture (gated).")
    parser.add_argument("--symbol", default=config.SYMBOL)
    parser.add_argument("--out", default="data/fixtures", type=Path)
    args = parser.parse_args()
    asyncio.run(capture(args.symbol, args.out))


if __name__ == "__main__":
    main()
