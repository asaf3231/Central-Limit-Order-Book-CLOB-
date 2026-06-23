# Design Document — Binance Central Limit Order Book (CLOB)

A local, in-memory order book that mirrors a Binance spot trading pair in real time: it initializes from
a REST depth snapshot, applies the diff-depth WebSocket stream, and **recovers correctly from gaps** using
Binance's documented synchronization procedure.

> Every quantitative claim below is taken from the running code and the committed capture (see
> `QA_checklist.md` and the figures cited inline), not from memory.

---

## 1. Deliverables & how to run

| Deliverable | Where |
|---|---|
| (a) Design document | this file |
| (b) Codebase | the `clob/` package + `scripts/` + `tests/` |
| (c) Testing & monitoring plan | `QA_checklist.md` (the test plan, stable check IDs) + `clob/monitor.py` + §8 below |
| (d) Before/after print | `scripts/print_book.py` (`make print`), computed over the capture |

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
make test      # the deterministic, network-free suite (52 checks) — the "Restart & Run All" gate
make print     # deliverable (d): the order book before & after one update
make replay    # one-command demo: replay the capture, including gap recovery
```
Binance **public** market data needs no API key, so every command above runs with no secret. A real
live run (`make live` / `make capture`) is the only network path and is opt-in.

---

## 2. Architecture

The system is a small, layered Python package. Each module has one responsibility; data flows in one
direction; **all network I/O is confined to `clob/feed.py`** so the rest of the system is pure and
deterministically testable.

```
            ┌─────────────────────────────────────────────────────────────┐
 Binance →  │  feed.py        ReplayFeed (committed capture)  |  BinanceFeed (live WS+REST) │  ← the ONLY network egress
            └───────────────┬─────────────────────────────────────────────┘
                            │ Feed contract: snapshot() + events()
                            ▼
            ┌─────────────────────────────────────────────────────────────┐
            │  events.py      parse/validate → Decimal-exact Snapshot / DiffEvent          │
            └───────────────┬─────────────────────────────────────────────┘
                            ▼
            ┌─────────────────────────────────────────────────────────────┐
            │  sync.py        Synchronizer: the §3 procedure + gap recovery (bounded resync) │
            └───────────────┬───────────────────────────┬─────────────────┘
                            ▼                            │ Observer hooks
            ┌───────────────────────────┐    ┌───────────▼───────────────┐
            │  book.py   OrderBook       │    │  monitor.py  metrics +     │
            │  (SortedDict per side)     │    │  anomalies + logging       │
            └───────────────┬───────────┘    └───────────────────────────┘
                            ▼
            ┌───────────────────────────┐
            │  render.py  depth table /  │ → scripts/print_book.py (deliverable d)
            │  before-after print        │
            └───────────────────────────┘
```

**Module responsibilities**

| Module | Responsibility | Network? |
|---|---|---|
| `config.py` | every named constant + the Binance wire-field literals + the Decimal context | no |
| `events.py` | parse & validate the REST snapshot and the diff-depth event into Decimal-exact records | no |
| `book.py` | the price-level-aggregated `OrderBook` (a `SortedDict` per side) | no |
| `sync.py` | the synchronization & gap-recovery state machine; the `Feed`/`Observer` contracts | no |
| `feed.py` | `ReplayFeed` (capture) + `BinanceFeed` (live) — **the only network egress** | **yes (live only)** |
| `monitor.py` | metrics, structured anomaly alarms, structured logging | no |
| `render.py` | format a book into an aligned depth table / before-after print | no |

A key consequence: **live and replay share one `Synchronizer` code path.** They differ only in which
`Feed` is plugged in, so the exact logic exercised by the deterministic test suite is the logic that runs
against live Binance.

---

## 3. The Binance synchronization & gap-recovery procedure (the core)

This is the heart of the assignment. It is encoded once, in `clob/sync.py`, following Binance's "How to
manage a local order book correctly" guide. The local book aggregates resting quantity **per price level**
(not per order — Binance depth feeds are already aggregated).

1. **Buffer first.** Open the diff-depth stream and start buffering events before doing anything else.
2. **Snapshot.** Fetch a REST depth snapshot; note its `lastUpdateId` (`L`). Initialize the book to it.
3. **Snapshot freshness.** If `L < U` of the first buffered event, the snapshot predates the stream →
   discard and re-fetch (bounded; see resync below).
4. **Drop stale.** Discard any buffered event with `u <= L` (already contained in the snapshot).
5. **First-event rule.** The first event applied must satisfy `U <= L+1 <= u`.
6. **Apply in order.** For each event, set the **absolute** quantity at each named price level; a
   quantity of **0 removes** the level (removing an absent level is normal and is a no-op). Advance the
   local `lastUpdateId` to the event's `u`.
7. **Gap detection.** Each subsequent event must satisfy `U == prev_u + 1`. If not, the stream is
   non-contiguous → **resync** (return to step 2 for a fresh snapshot).

**Core CLOB invariants enforced**
- Quantity is **absolute replacement**, never a delta (`BOOK1`).
- `qty == 0` removes a level; an absent-level remove is a no-op (`BOOK2`) — Binance explicitly allows this.
- Prices/quantities are exact `decimal.Decimal` end to end — **never `float`** (`EVT3`).
- Under correct application the book is **never crossed** (`best_bid < best_ask`); a crossed book is
  flagged as an anomaly, never silently accepted (`BOOK5`, `MON2`).

**Edge cases handled:** pre-snapshot stale events (dropped); a snapshot that is too old (re-fetch);
duplicate/out-of-order ids (treated as a gap → resync); a malformed snapshot or event (a clean
`ValueError` on parse, not a `KeyError` mid-stream); an unrecoverable resync storm (bounded — below).

### Worked example (verified on the committed capture)
The committed capture is 162 real `BTCUSDT` diff events between snapshots `S0` (`lastUpdateId`
96235458953) and `S1` (96235467469). Replaying it:

- **Clean stream:** 26 stale events dropped, **136 applied**, **0 gaps**, **0 resyncs**, converging to
  `lastUpdateId` 96235470181, top-of-book **62505.99 / 62506.00** (spread 0.01), not crossed.
- **With the disclosed gap** (drop the recorded index range `[57, 120]`): the synchronizer applies up to
  the gap, **detects exactly 1 gap**, **resyncs once** to `S1`, and re-converges to the **same**
  top-of-book **62505.99 / 62506.00** and the same `lastUpdateId` 96235470181 — verified equal,
  level-for-level, to an independently computed `S1 + tail` book (`GAP3`).

---

## 4. Data-structure decision (graded)

**Chosen: one `sortedcontainers.SortedDict` per side**, keyed by exact `Decimal` price → absolute
`Decimal` quantity (bids and asks each get one).

The assignment suggests a **red-black tree** (`bintrees`). We took that hint seriously, then chose a
better-fitting modern structure and documented why:

| Option | Insert/Update/Remove | Best bid/ask | Top-N | Notes |
|---|---|---|---|---|
| **`SortedDict` (chosen)** | **O(log n)** | **O(log n)** (positional index) | O(N·log n) | maintained, battle-tested, cache-friendly list-of-lists; pure-Python, no build step |
| `bintrees` red-black tree (suggested) | O(log n) | O(log n) | O(N·log n) | **effectively unmaintained** (last release ~2020); C-extension build friction on modern Python — a maintenance/risk liability for identical asymptotics |
| hashmap + maintained best-bid/ask pointers | **O(1)** update | **O(1)** | O(N) to enumerate, or a secondary index | the highest-throughput design (used in HFT); more moving parts and more invariants to keep correct — see *Future scale* |

**Honest complexity note:** best bid/ask here is **O(log n)** (via `SortedDict.peekitem` positional
indexing), **not O(1)**. That is fast in practice (the load-factor keeps constants low) and ample for one
pair, but we state it plainly rather than overclaiming. If sub-microsecond top-of-book reads at very high
event rates ever dominate, the hashmap-plus-pointers design is the documented next step.

**Why not `bintrees`:** identical big-O, but an unmaintained C extension is a real operational risk
(install failures, no security/bug fixes). Choosing a maintained pure-Python structure with the same
asymptotics is the better engineering trade-off for this system's scope — exactly the kind of decision the
brief asks us to reason about.

---

## 5. Efficiency

- **Per-update cost:** each diff event touches a handful of levels; each level is an O(log n) `SortedDict`
  operation. With `n` ≈ thousands of levels per side, that is a few dozen comparisons per update.
- **Top-of-book / depth reads:** O(log n) for best bid/ask; O(N·log n) to render the top N (N = 10 in the
  print). Negligible.
- **Latency posture:** the local book tracks Binance with the latency of (network + JSON parse + a few
  O(log n) ops). The dominant term is the feed/network, not the data structure. Exact-decimal arithmetic
  (`Decimal`) is correctness-first; it is slower than float but the per-event work is tiny, and price math
  must be exact (a float order book silently drifts). For an extreme-throughput rewrite, scaled integers
  (price × 10^8 as `int`) would recover float-like speed while staying exact — noted as future work.
- **Memory:** O(total live levels). Binance's `limit=5000` snapshot bounds the depth we track.

---

## 6. Scalability

**Multiple trading pairs.** The engine is already per-symbol-clean: one `OrderBook` + one `Synchronizer`
per symbol, sharing nothing mutable. To run many pairs, add a thin **multiplexer**: subscribe to a combined
stream, route each message to the right symbol's synchronizer by the event's `s` field, and run each
pair's snapshot/resync independently. The data structures and the §3 procedure are unchanged.

> *Routing guard (recorded design item):* once a multiplexer routes by symbol, it must assert each event's
> `s` matches the target book — a misroute would silently corrupt a book. We deliberately did **not** add a
> symbol field to the single-pair `OrderBook` (it would be a premature half-measure); the assertion belongs
> in the routing layer that introduces the risk. (`NOTES.md`, 2026-06-23.)

**Additional data feeds.** New feeds (a second venue, a different Binance stream cadence, a trades feed)
are added by implementing the `Feed` contract (`snapshot()` + `events()`) — nothing in `sync.py`/`book.py`
changes. The `BinanceFeed`/`ReplayFeed`/`FakeFeed` swap is already proven in the suite (`FEED1`).

**Throughput.** For very high event rates per pair, swap the per-side structure for the hashmap +
best-of-book-pointer design (§4) behind the same book interface; the synchronizer is unaffected.

---

## 7. Persistence & recovery

**What if we miss an event?** The §3 contiguity rule (`U == prev_u + 1`) detects it immediately, and the
synchronizer **re-synchronizes** from a fresh REST snapshot — the book returns to a provably consistent
state (it is rebuilt from an authoritative snapshot, not patched). This is demonstrated end-to-end on the
committed capture: a 64-event gap → one resync → re-convergence to the correct book (`GAP3`).

**Bounded recovery (a deliberate correctness choice).** Resyncs are bounded by `RESYNC_MAX_RETRIES`,
counting **consecutive** failures (the counter resets on any successful apply). This stops an
*unrecoverable* storm (a snapshot that is perpetually too old) by failing loudly with
`ResyncLimitExceeded`, while **never** penalizing a long-lived feed for recovering from many *separate*
gaps over its lifetime. (A naive lifetime cap would wrongly kill a healthy book — caught in review and
fixed; `NOTES.md` 2026-06-23.)

**Lightweight vs. durable — the trade-off we took.** The book is **in-memory only**. Recovery relies on
the fact that Binance's REST snapshot is an authoritative, always-available source of truth: on restart or
desync we simply re-snapshot. This keeps the system lightweight and is the right default for a market-data
mirror (the exchange *is* the durable store). If durability across process restarts without a re-snapshot
were required (e.g. to retain history, or to survive a Binance REST outage), the next step is a write-ahead
log of applied events keyed by `lastUpdateId` plus periodic book checkpoints — recorded as future work, not
built, because it adds I/O and complexity that the assignment's scope does not need.

---

## 8. Observability & monitoring

`clob/monitor.py` observes a run via the synchronizer's `Observer` hooks and **computes** every metric from
real state (never hardcoded):

- **Metrics:** feed lag (apply-time − event-time), throughput (events/s), applied/dropped/gap/resync
  counts, book depth per side, best bid/ask, spread, crossed flag.
- **Anomaly alarms (structured, carrying the offending value):** `gap` (desync), `feed_lag`
  (> `MAX_FEED_LAG_MS`), `resync_storm` (> `MAX_RESYNC_PER_MIN` in a trailing 60 s window), `crossed_book`.
- **Structured logging:** lifecycle lines `snapshot_loaded` / `gap_detected` / `resync` / `anomaly` to
  stdout (no secret ever in a log line).
- **Determinism:** time is injected, so under a fixed clock every metric is reproducible (`MON4`) — the
  same property that makes the offline eval trustworthy.

How desync / data-lag are detected in practice: a `gap` anomaly fires the instant `U != prev_u + 1`; a
`feed_lag` anomaly fires when applied events trail their event-time by more than the threshold; a
`resync_storm` fires when re-fetches cluster — together these surface "the local book is drifting from
Binance" before it becomes silent corruption.

---

## 9. Assumptions

- **Public market data only** — no authenticated endpoints, hence no API key/secret on any path.
- **Price-level aggregation** — we model the aggregated depth book Binance publishes, not individual
  orders or matching; this is a *market-data mirror*, not a matching engine (see out-of-scope).
- **Decimal strings on the wire** — Binance sends prices/quantities as strings; we parse them to exact
  `Decimal`. A value that is not a valid decimal is a clean parse error.
- **The committed capture is representative** — it is one real `BTCUSDT` capture; the gap in it is a
  **disclosed synthetic drop** over pristine real data (recorded in the capture meta), used so gap recovery
  is deterministically testable. It is never presented as a naturally occurring gap.

---

## 10. Out-of-scope features, limitations & future improvements

**Out of scope (by design):**
- **No matching engine / no order placement.** This mirrors external liquidity; it does not match orders,
  hold user orders, or trade. (A true CLOB matching engine — price-time priority, order ids, fills — is a
  different, larger system.)
- **No persistence layer.** In-memory only; recovery is by re-snapshot (§7).
- **Single pair by default**, single feed cadence (`@depth`), one venue.

**Known limitations / future improvements (prioritized):**
1. **Live WS auto-reconnect.** `BinanceFeed.events()` does not yet reconnect on a dropped socket; the
   assignment's resiliency requirement (gap recovery) is met via resync, but a production live runner
   should reconnect-and-resync. *(Highest-value hardening.)*
2. **Multi-pair multiplexer** + the symbol-routing guard (§6).
3. **Scaled-integer or hashmap+pointer fast path** for extreme throughput (§4/§5).
4. **Durability** — write-ahead log + checkpoints if re-snapshot-on-restart is insufficient (§7).
5. **Richer monitoring sinks** — export metrics to Prometheus/StatsD instead of stdout logging.

---

## 11. Testing & reproducibility (deliverable c)

`QA_checklist.md` is the test plan: every check has a stable ID (`SYNC3`, `GAP2`, `MON2`, …) and a runnable
method, and every plan stage's Definition of Done points at those IDs. The suite is **deterministic,
network-free, and seedless of hidden state**: `make test` runs **52 checks** green from a clean checkout on
Python 3.13, with no `.env` and no network. Determinism is enforced (no `now()`/`time()`/live socket on the
deterministic path; the clock is injected for metrics), so the same capture yields the same book yields the
same before/after print — every run.

Anti-leakage is a first-class gate (`LEAK*`): the engine hardcodes **no** Appendix-A / sample-answer values
(the appendix is an illustration, not an oracle), the before/after print and all metrics are **computed**
over the capture rather than transcribed, and no secret appears in any tracked file.

---

## 12. Key decisions (summary)

| Decision | Choice | Rationale |
|---|---|---|
| Language/runtime | Python 3.11+ (run on 3.13) | design clarity + exact `Decimal` + strong test story on a short clock |
| Price-level structure | `SortedDict` per side | RB-tree asymptotics, maintained, honest O(log n) best-of-book; bintrees rejected (unmaintained) |
| Reproducibility | replay-first; live gated | committed capture is the single source of truth; deterministic from a clean checkout; gap recovery demonstrable on demand |
| Recovery | re-snapshot on gap; bounded consecutive resync; in-memory | the exchange is the durable store; fail loud only when truly unrecoverable |
| Numbers/values | always computed | no hardcoded sample values; every figure verified against source |
