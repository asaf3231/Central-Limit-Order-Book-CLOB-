# NOTES.md — Decisions, Verified Facts, Open Questions & Handbacks

Project: **Binance Central Limit Order Book (CLOB)**
Maintained by: Asaf (PM)

> `CLAUDE.md` defines **how** work is done; `PLAN.md` defines **what** the current stage is;
> `QA_checklist.md` defines **how** each stage is verified; this file records **why** — every
> non-obvious decision, every verified fact, every open question, and every stage handback.
> Do not duplicate long plans here; record decisions and the reasoning behind them.

---

## Decisions log

### 2026-06-23 — Deliverable shape: a Python package + CLI demo, NOT a notebook  *(surfaced, not buried)*
**Decision:** The graded artifact is a **Python package (`clob/`) + thin CLI scripts + a deterministic
test suite + a design doc**, not a Jupyter notebook.
**Reason:** The assignment's four deliverables are a *design document*, a *codebase*, a *testing &
monitoring plan*, and a *before/after print* — none is a notebook. A real-time, gap-recovering order
book is a stateful service, structurally incompatible with a "Restart & Run All" notebook. The
`REFERENCE/` project reached the same conclusion for its own (different) domain.
**Impact:** The kickoff's "notebook-authoring workflow" language is **superseded**. The *discipline* it
demanded (one-command clean run, deterministic reproducible outputs, no hidden state, strict
top-to-bottom module ordering, no dead/scratch code, deterministic seeds, narrative documentation of
each step) is **preserved and re-expressed for a package** in `CLAUDE.md` §8 — the offline `pytest`
suite is the "Restart & Run All" equivalent, and `make print` is the deterministic before/after artifact.

### 2026-06-23 — Runtime/language: Python 3.11+  *(Asaf — reconciliation fork 1)*
**Decision:** Build in **Python 3.11+**.
**Reason:** This assignment grades *design clarity, exact-decimal correctness, and a strong test/monitoring
plan* on a short clock — not raw throughput (the HR email called the implementation "relatively
straightforward"; the design/architecture is what's scored). Python gives `decimal.Decimal` exact math
for free, mature `sortedcontainers`/`asyncio`/`websockets`/`httpx`, and the most readable submission. The
`bintrees` hint exists for both Python and JS, so it does not force the choice. *(Not chosen because the
reference used Python — chosen on this assignment's own needs; the reference is a discipline bar only.)*
**Impact:** Pins, `ENV*` checks, and `CLAUDE.md` §1 are Python-specific. Prices/quantities are `Decimal`
end to end (`EVT3`).

### 2026-06-23 — Price-level data structure: `sortedcontainers.SortedDict` per side  *(Asaf — reconciliation fork 2; graders score this explicitly)*
**Decision:** Each side (bids, asks) is a **`sortedcontainers.SortedDict`** keyed by `Decimal` price →
`Decimal` quantity. Acknowledge the assignment's red-black-tree / `bintrees` hint in the design doc, then
justify this **better modern pick**.
**Reason:** `bintrees` is effectively **unmaintained** (last release ~2020; C-extension build friction on
modern Python). `SortedDict` gives the same asymptotics — **O(log n)** insert/update/remove — with O(log n)
best-bid/ask via positional index (`peekitem`), is battle-tested and maintained, and is often *faster* in
practice than a C red-black tree (cache-friendly list-of-lists). The "followed the hint, then improved on
it with a documented trade-off" reasoning is exactly what the assignment's "reason about trade-offs" asks
for. The **hashmap + top-of-book pointers** alternative (O(1) update, higher scale) was considered and is
recorded as the future-scale path in the design doc, but is over-engineered for this scope.
**Impact:** `clob/book.py` is built on `SortedDict`; `DOC4` requires the rejected alternatives
(`bintrees`, hashmap+pointers) and *why-not* in the design doc; the DS complexities are stated **honestly**
(best-of-book is O(log n) via index, not O(1)).

### 2026-06-23 — Reproducibility posture: replay-first, live as a gated mode  *(Asaf — reconciliation fork 3)*
**Decision:** A **committed capture** (one REST snapshot + a recorded ordered sequence of diff-depth
events) is the **single source of truth** for `make test` and `make print` — so every run is byte-identical
and network-free. The **live Binance feed** (`BinanceFeed`: WS + REST) is a **separate, explicitly-gated
mode** (`make live` / `make capture`), never on the default path.
**Reason:** The deliverable must run deterministically from a clean checkout, but the live WS is inherently
non-deterministic and network-dependent. Replay-first makes the system testable offline and, crucially,
makes **gap recovery demonstrable on demand** — the committed capture contains a **deliberately-injected,
disclosed gap** so the resync path runs deterministically (`GAP3`). Both feeds implement one `Feed`
interface, so live and replay share a single synchronizer code path (`LIVE3`).
**Impact:** `DEFAULT_FEED_MODE = "replay"`; `clob/feed.py` is the only network egress and is lazy + gated;
`data/fixtures/*` is the bounded committed input with provenance meta; the injected gap is a **labeled test
fixture**, never passed off as natural (`CLAUDE.md` §4).

### 2026-06-23 — Appendix A is an illustration, not a conformance oracle  *(anti-leakage core)*
**Decision:** Treat `assignment.md` Appendix A as an **illustrative, internally-inconsistent** example,
**not** a source of expected outputs. Its numbers (`157`/`158`/`160`, `"4.0000000"`, `"431.0000000"`,
`"4.0000020"`, `"0.0024000"`, `"0.0026000"`, `"100.0000000"`, `"12.0000000"`, `"10.0000000"`) must **never**
be baked into engine code or used as a hardcoded expected print.
**Reason:** Appendix A mixes the `BNBBTC` symbol with unrelated price levels, and its "after" book does not
strictly follow from its "update" message (e.g. it retains an ask level the update never sets). It is a
teaching aid. Baking its values in would be **leakage** — a hardcoded sample answer masquerading as a
computed result, exactly the failure mode the kickoff names.
**Impact:** This is the **task-specific anti-leakage rule** (`CLAUDE.md` §5): (1) no Appendix-A/sample
values in the engine (`LEAK1`); (2) no fabricated/hand-written outputs — the before/after print + all
metrics are **computed** over the committed capture (`PRINT1`/`LEAK2`); (3) no secret in a tracked file
(`SEC1`/`LEAK4`); (4) no determinism leak — no `now()`/`time()`/unseeded `random`/live network on the
deterministic path (`LEAK3`). The before/after print is produced by running the engine, never transcribed.

### 2026-06-23 — Binance public market data needs no API key  *(security posture)*
**Decision:** The core path (REST depth snapshot + diff-depth WS stream) uses **Binance public market
data**, which requires **no API key and no secret**. No authenticated endpoint is on any path.
**Reason:** Public depth/snapshot endpoints are unauthenticated. Introducing a key would add a secret to
guard for no benefit at this scope.
**Impact:** `.env.example` is placeholders-only and no secret is required to run anything; the no-secrets
rule (`SEC1`/`LEAK4`) is a **standing guard** (catches an accidental key), not a load-bearing requirement.
If an authenticated endpoint is ever added (e.g. higher REST limits), its key comes from `os.environ`.

### 2026-06-23 — Symbol validation guard  *(Stage 8 /security-review fix)*
**Decision:** `config.validate_symbol` (alphanumeric, 1–20 chars) is enforced at every place a symbol
becomes a URL or a file path: `diff_stream_url`, `depth_snapshot_url`, `ReplayFeed.from_fixtures`,
`print_book.build_before_after`.
**Reason:** The Stage-8 `/security-review` (PM-inline) found that `--symbol` flowed unvalidated into both
the live request URL and the committed-capture filename — a crafted value could path-traverse (`../`) when
loading a fixture or alter a request. Operator-only input (low severity), but a cheap one-chokepoint fix.
**Impact:** A bad symbol raises `ValueError` (tested with `../../etc/passwd`, `BTC&limit=1`, etc.). No
behavior change for valid symbols.

### 2026-06-23 — Additive observer hook on the Synchronizer  *(Stage 5 — surfaced, not buried)*
**Decision:** Added an optional `observer: Observer = _NULL_OBSERVER` parameter + five no-op lifecycle
hooks (`on_snapshot`/`on_applied`/`on_dropped`/`on_gap`/`on_resync`) to `clob/sync.py`, so `clob/monitor.py`
can observe a run without the synchronizer depending on monitoring.
**Reason:** The monitor needs per-event timing (lag) and apply/drop/gap/resync signals that aren't
derivable from `SyncStats` alone. An observer seam is the clean, non-invasive way to wire it — far better
than duplicating the §3.1 loop in the monitor (altitude).
**Impact:** This *is* a change to the graded `Synchronizer` signature (CLAUDE.md §0), so it is surfaced
here — but it is **additive and backward-compatible** (default no-op; all 37 pre-Stage-5 tests pass
unchanged) and does **not** touch the §3.1 procedure, the resync rule, or any constant. Not a halt-worthy
contract change.

### 2026-06-23 — Resync bound is CONSECUTIVE, not lifetime  *(Stage 3 /code-review fix)*
**Decision:** `RESYNC_MAX_RETRIES` bounds **consecutive** resyncs (re-fetches that make no progress); a
successful event apply **resets** the counter. `stats.resyncs` still counts the lifetime total (a
monitoring metric), but the *fail-loud* guard (`ResyncLimitExceeded`) trips only on consecutive failures.
**Reason:** The Stage-3 `/code-review` caught that a lifetime cap would, on a long-running live feed,
wrongly kill a perfectly healthy book after it had recovered from `RESYNC_MAX_RETRIES` separate gaps over
its lifetime. The bound's actual purpose is to stop an **unrecoverable** storm (snapshot perpetually too
old → resync → too old → …), which is a *consecutive*-failure condition. Resetting on progress is the
correct semantics. Locked by a regression test (`test_separate_gaps_each_recover_without_exhausting_budget`,
`max_resyncs=1`, two gaps, no raise).
**Impact:** `clob/sync.py` tracks `_failed_resyncs` (reset in `_apply`); the bound compares against it.
No constant changed. The pure synchronizer still has **no sleep** — `RESYNC_BACKOFF_S` is the live feed's
job (Stage 4), preserving determinism.

### 2026-06-23 — Per-book symbol guard deferred to the multi-pair stage  *(Stage 2 /code-review finding)*
**Decision:** `OrderBook` carries **no** symbol field, and `apply_event` does **not** assert
`event.symbol`. The cross-symbol-corruption guard is **deferred** until multi-pair routing is actually
built (a stated future-scale goal; see the design doc, Stage 7).
**Reason:** The Stage-2 `/code-review` flagged that, in a future multi-feed world, routing one symbol's
event into another symbol's book would corrupt it silently. Today this is **unreachable** (single
symbol; the capture is symbol-filtered; replay is single-pair). The correct fix is the **multi-pair
routing layer** (a feed multiplexer that dispatches each symbol's events to its own book), not a
single-book special-case `assert` — adding a symbol to a single-pair book now is a premature half-measure
(altitude). The guard belongs with the routing layer that creates the risk.
**Impact:** Recorded as a future-scale item for `docs/DESIGN.md` (multi-pair section). When multi-pair
lands, the multiplexer owns symbol→book dispatch and the assertion lives there.

### 2026-06-23 — Symbol default: `BTCUSDT`  *(config value, not graded)*
**Decision:** Default the tracked pair to **`BTCUSDT`** (`SYMBOL` in `config.py`).
**Reason:** Most-liquid, deepest book — the best demonstration of depth, throughput, and resync behavior.
It is a config value, not a graded contract; multi-pair support is a documented future-scale item (`DOC1`).
**Impact:** The committed capture is `BTCUSDT`; the design doc's multi-pair section explains the
generalization (one `OrderBook`+`Synchronizer` per symbol, a shared feed multiplexer).

---

## Named constants (single source of truth — mirrored in `clob/config.py`)

| Constant | Value | Meaning |
|---|---|---|
| `SYMBOL` | `"BTCUSDT"` | Tracked spot pair (most-liquid default; config value) |
| `REST_BASE_URL` | `"https://api.binance.com"` | REST host for the depth snapshot |
| `WS_BASE_URL` | `"wss://stream.binance.com:9443/ws"` | WS host for the diff-depth stream |
| `DEPTH_SNAPSHOT_PATH` | `"/api/v3/depth"` | Depth-snapshot endpoint path |
| `DEPTH_SNAPSHOT_LIMIT` | `5000` | Binance max; keeps the snapshot fresh for the first-event rule |
| `DIFF_DEPTH_STREAM` | `"@depth"` | Diff-depth stream (1000 ms; `"@depth@100ms"` for faster) |
| `DIFF_DEPTH_INTERVAL_MS` | `1000` | Diff-depth cadence (ms) |
| `DECIMAL_PRECISION` | `28` | Decimal context precision for price/qty math |
| `RESYNC_MAX_RETRIES` | `5` | Bounded snapshot re-fetches before failing loudly |
| `RESYNC_BACKOFF_S` | `1.0` | Backoff between snapshot re-fetches |
| `PRINT_DEPTH_LEVELS` | `10` | Levels per side shown in the before/after print |
| `PRICE_DISPLAY_DP` | `8` | Decimal places shown in the print |
| `MAX_FEED_LAG_MS` | `5000` | Event-time → local-apply lag alarm threshold |
| `MAX_RESYNC_PER_MIN` | `3` | Resync-storm alarm threshold |
| `DEFAULT_FEED_MODE` | `"replay"` | Deterministic, network-free default (committed capture) |
| `FEED_MODE_LIVE` | `"live"` | Gated; real Binance WS+REST; opt-in only |
| `RANDOM_SEED` | `42` | Determinism seed for any stochastic offline component |

### Binance wire-field literals (the external contract — the only source of these keys)
| Constant | Value | Meaning |
|---|---|---|
| `WIRE_EVENT_TYPE` | `"e"` | event type (`"depthUpdate"`) |
| `WIRE_EVENT_TIME` | `"E"` | event time (ms) |
| `WIRE_SYMBOL` | `"s"` | symbol |
| `WIRE_FIRST_UPDATE_ID` | `"U"` | first update id in the event |
| `WIRE_FINAL_UPDATE_ID` | `"u"` | final update id in the event |
| `WIRE_BIDS` | `"b"` | bids to update |
| `WIRE_ASKS` | `"a"` | asks to update |
| `WIRE_LAST_UPDATE_ID` | `"lastUpdateId"` | snapshot's last update id |
| `WIRE_SNAPSHOT_BIDS` | `"bids"` | snapshot bids |
| `WIRE_SNAPSHOT_ASKS` | `"asks"` | snapshot asks |
| `EVENT_TYPE_DEPTH_UPDATE` | `"depthUpdate"` | expected `e` value |

*(If Asaf revises a constant or a wire literal, update `config.py` + the QA check that asserts it together.)*

### The synchronization & gap-recovery rule (the graded correctness contract — `CLAUDE.md` §3.1)
Buffer diff events → fetch snapshot → if `snapshot.lastUpdateId < first_buffered.U` re-fetch → drop events
with `u <= lastUpdateId` → first applied event satisfies `U <= lastUpdateId+1 <= u` → apply in order
(absolute qty; `qty==0` removes; absent-level remove is a no-op), advancing `lastUpdateId` to each `u` →
on `U != prev_u+1` a **gap** is detected → **resync** from a fresh snapshot (bounded by `RESYNC_MAX_RETRIES`).

---

## Open questions

| ID | Question | Owner | Status |
|---|---|---|---|
| `OQ-CLOB-1` | Runtime/language | Asaf | ✅ Resolved 2026-06-23 — **Python 3.11+** |
| `OQ-CLOB-2` | Price-level data structure (RB-tree/`bintrees` hint) | Asaf | ✅ Resolved 2026-06-23 — **`sortedcontainers.SortedDict`** per side (hint acknowledged, improved on) |
| `OQ-CLOB-3` | Live-vs-replay reproducibility posture | Asaf | ✅ Resolved 2026-06-23 — **replay-first** (committed capture) + **gated live** feed |
| `OQ-CLOB-4` | Tracked symbol | PM | ✅ Resolved 2026-06-23 — **`BTCUSDT`** default (config value; multi-pair is a future-scale item) |

No open question blocks Stage 1.

---

## Verified facts
*(populated as stages are PM-verified against running code, never from a handback's word)*

- **2026-06-23 21:45 — Stage 8 verified (PM-run against live code):**
  - **Suite: 61 passed, 0 failed** (`pytest -q`, offline); LEAK/PKG sub-suite 9 green; ENV4 holds after
    the config change. `make test` + `make print` work from the venv (`PKG2`).
  - **`LEAK1`** AST/grep: no Appendix-A price/qty literal or update-id (157/158/160) in `clob/`+`scripts/`.
  - **`LEAK3`** no clock/random/network token on the pure path (config/events/book/sync/render).
  - **`LEAK4`** regex secret-scan over the non-`.md` tracked set → zero hits; **`PKG3`** `.gitignore`
    excludes `.env`/`.venv`/`REFERENCE`, keeps the capture + `.env.example`.
  - **Security:** `validate_symbol` blocks `../../etc/passwd`, `BTC&limit=1`, spaces, slashes, empty, >20.

- **2026-06-23 21:25 — Stage 6 verified (PM-run against live code):**
  - **Suite: 52 passed, 0 failed** (`pytest -q`, offline). 8 new render/print/replay tests (PRINT1–3, RUN1).
  - **`make print`** (run): a computed BEFORE/AFTER — the chosen update lifts top ask 62508.01 from
    1.01978000 → 1.67853000; `lastUpdateId` 96235459163 → 96235459176; no Appendix-A literal in the print
    code (asserted). **`build_before_after()` byte-identical across calls** (`PRINT3`).
  - **`make replay`** (run): synthesizes the disclosed gap → `applied=72, dropped_stale=26, gaps=1,
    resyncs=1`; converged book best_bid 62505.99 < best_ask 62506.00, not crossed; "recovered from 1 gap".
  - **Full `ENV4`** (config+events+book+sync+feed+monitor+render — all 7) import-safe from an empty cwd.

- **2026-06-23 21:15 — Stage 5 verified (PM-run against live code):**
  - **Suite: 44 passed, 0 failed** (`pytest -q`, offline). 7 new monitor tests (MON1–4). The additive
    `observer` hook left all 37 prior tests green (no behavior change).
  - **`MON1`** metrics asserted equal to `sync.stats` / `book.*` (computed, not hardcoded); throughput > 0.
  - **`MON2`** anomalies fire with the offending value (feed_lag value == 6000; crossed_book; gap;
    resync_storm). **`MON3`** `caplog` shows `snapshot_loaded`/`gap_detected`/`resync`/`anomaly`.
    **`MON4`** metrics + anomalies byte-identical across two fixed-clock runs.
  - **`ENV4`** (config+events+book+sync+feed+monitor) import-safe from an empty cwd.

- **2026-06-23 21:05 — Stage 4 verified (PM-run against live code):**
  - **Suite: 37 passed, 0 failed** (`pytest -q`, offline). 7 new feed tests (FEED1–4, SEC2, ENV4).
  - **`FEED4`/`SEC2`** enforced at the AST level: `httpx`/`websockets` appear **only** in `clob/feed.py`;
    the replay path constructs no live client even when `_get_http`/`_ensure_ws` are monkeypatched to raise.
  - **`FEED1` swap:** `ReplayFeed.from_fixtures()` and a `FakeFeed` over the same S0/S1+diffs produce an
    identical converged book through the same `Synchronizer`. `ReplayFeed` is deterministic across runs.
  - **`ENV4`** (config+events+book+sync+feed) import-safe from an empty cwd; `BinanceFeed()` builds no
    client/socket on construction.

- **2026-06-23 20:55 — Stage 3 verified (PM-run against live code):**
  - **Suite: 30 passed, 0 failed** (`pytest -q`, offline, CPython 3.13.2). 9 new tests (SYNC1–4,
    GAP1–2 over `FakeFeed`; GAP3 on the committed capture; the consecutive-resync regression).
  - **`ENV4`** (config+events+book+sync) import-safe from an empty cwd. **Determinism:** the
    gap-recovery test is byte-identical across two runs.
  - **Gap recovery on the REAL capture (manual run, verified against source):** dropping the disclosed
    `[57,120]` range yields `SyncStats(applied=72, dropped_stale=26, gaps=1, resyncs=1)`; the converged
    book has `last_update_id = 96235470181` (== final `u`), **best_bid 62505.99 × 0.18371 < best_ask
    62506.00 × 3.70296**, spread 0.01, not crossed, 5026 bid / 5016 ask levels — and equals an
    independently computed `S1 + tail` book level-for-level.
  - **`/code-review` (high):** found & fixed a real bug (resync bound was lifetime, should be consecutive)
    + regression test; otherwise 0 correctness bugs.

- **2026-06-23 20:35 — Stage 2 verified (PM-run against live code):**
  - **Suite: 21 passed, 0 failed** (`pytest -q`, offline, venv CPython 3.13.2). 12 new tests
    (BOOK1–BOOK5, snapshot application, EVT2/EVT3, committed-capture contiguity).
  - **`ENV4`** (config+events+book) import-safe from an empty cwd. **`EVT3`** no-`float()` in `clob/`
    (sole `float(` token is in an events.py comment).
  - **Real-data sanity:** applying the committed S0 snapshot yields a non-crossed book with
    `best_bid < best_ask` and `spread > 0`; `load_diffs` parses all 162 events and they are contiguous
    (`U == prev u + 1`) with endpoints matching the capture meta.
  - **`/code-review` (high):** 0 correctness bugs; 1 trivial cleanup fixed; 1 future-scale note deferred.

- **2026-06-23 20:20 — Stage 1 verified (PM-run against live code):**
  - **Suite: 9 passed, 0 failed** (`.venv/bin/python -m pytest -q`, offline, venv **CPython 3.13.2** /
    pytest 9.1.1).
  - **Pinned versions (verified in the venv):** `sortedcontainers==2.4.0`, `websockets==16.0`,
    `httpx==0.28.1`, `pytest==9.1.1`. `ENV1` reinstall from `requirements.txt` exit 0.
  - **`ENV2`** (AST): the only third-party imports in `clob/`+`scripts/` are `httpx`, `websockets` — both
    pinned. (`sortedcontainers`/`pytest` pinned ahead of their Stage-2 use.)
  - **`ENV4`** import-safe from an empty cwd (`/tmp`): `import clob.config, clob.events` exit 0, no stderr.
  - **`SEC1`** clean: grep for key/token/PEM/assigned-secret patterns over the git-true tracked set →
    **zero real hits** (the only matches are the SEC1/anti-leakage *descriptions* in `CLAUDE.md`/
    `QA_checklist.md` prose). `git check-ignore` confirms `.venv`, `.env`, `REFERENCE/` are IGNORED.
  - **Committed capture (real BTCUSDT, verified from the files):** 162 contiguous diff events;
    `S0.lastUpdateId = 96235458953`; `S1.lastUpdateId = 96235467469`; `first_applicable_index = 26`;
    disclosed gap `drop_index_range = [57, 120]` (drops 64 events); `tail = 41` events. The construction
    is exact: `last_dropped_u (96235467469) == S1.lastUpdateId`, and `first_U_after_gap (96235467470) ==
    S1.lastUpdateId + 1` — so a resync to S1 satisfies the first-event rule precisely.

---

## Stage handbacks
*(appended by the executer per stage; the PM verifies independently before honoring)*

### 2026-06-23 21:45 — Stage 8 handback (PM-executed inline)
**What changed (written & test-verified):** `tests/test_leakage.py` (LEAK1–4, PKG1, PKG3 + the symbol
guard); `config.validate_symbol` + its enforcement in the URL builders, `ReplayFeed.from_fixtures`, and
`print_book`.
**DoD:** `LEAK1`–`LEAK4` ✅, `PKG1`–`PKG3` ✅ — *written and test-verified* (Verified facts 21:45).
**QA (run, not inspected):** **61 passed / 0 failed**; ENV4 holds; `make test`+`make print` from the venv.
**Reviewer gate — `/security-review` (PM-inline):** small surface (public data, no secrets/PII, network in
`feed.py` only, no eval/shell/SQL); **found & fixed** an operator-only path-traversal/injection via
`--symbol` → added `validate_symbol` (decision logged) + a test.
**Decisions:** symbol validation (above). **Deviations:** none. **Blockers:** none.
**Next recommended action:** Stage 9 (live validation, gated) — Binance reachable, so run a short live
track to confirm real tracking + that live uses the same sync/book path; capture evidence in NOTES.

### 2026-06-23 21:35 — Stage 7 handback (PM-executed inline)
**What changed:** `docs/DESIGN.md` — the design document (deliverable a): architecture + module map; the
graded DS decision (RB-tree hint → `SortedDict`, honest complexities, `bintrees`/hashmap rejected with
why-not); the §3 sync/gap procedure step-by-step; efficiency; scalability (multi-pair multiplexer +
symbol-routing guard); persistence & recovery (re-snapshot, bounded consecutive resync, lightweight vs
durable trade-off); observability; assumptions; out-of-scope + prioritized future improvements; testing &
reproducibility; a decisions summary. Maps to assignment 1a–1d + Additional Considerations 1–5.
**DoD:** `DOC1`–`DOC4` ✅. **QA:** numbers cross-checked against a live replay run (clean 136-applied /
gapped 72-applied,1-gap,1-resync; both converge to 62505.99/62506.00 @ lastUpdateId 96235470181); no
unverified figure. No code changed → suite stays 52 green.
**Decisions:** none new (the doc records prior decisions). **Deviations:** none. **Blockers:** none.
**Next recommended action:** Stage 8 — anti-leakage & packaging; `/security-review` gate.

### 2026-06-23 21:25 — Stage 6 handback (PM-executed inline)
**What changed (written & test-verified):** `clob/render.py` (pure aligned depth-table + before/after +
event rendering); `scripts/print_book.py` (deliverable d — computes BEFORE/AFTER, picks a top-of-book-moving
update); `scripts/replay.py` (gap-recovery demo + run summary); `ReplayFeed.synthesize_gap` (disclosed,
meta-driven); Makefile `print`/`replay` targets; `tests/test_render.py`.
**DoD:** `PRINT1`–`PRINT3` ✅, `RUN1` ✅ — *written and test-verified* (Verified facts 21:25).
**QA (run, not inspected):** **52 passed / 0 failed**; full seven-module `ENV4`; both CLIs exit 0.
**Decisions:** the before/after update is chosen deterministically as the first applicable event (after
≥10 history) that touches the visible top-N, so the change is visible. `make replay` synthesizes the
disclosed gap by default (clean replay via `--clean`). Feed-lag alarm suppressed in the replay demo
(historical data → lag is a live-only signal).
**Deviations:** none.
**Blockers / risks:** none.
**Next recommended action:** Stage 7 — assemble `docs/DESIGN.md` from the verified spine.

### 2026-06-23 21:15 — Stage 5 handback (PM-executed inline)
**What changed (written & test-verified):** `clob/monitor.py` — `Monitor` (Observer impl) computing
`Metrics` + structured `Anomaly`s + structured logging, clock-injected; additive `Observer` hook on
`clob/sync.py` (no-op default); `tests/test_monitor.py`; `StepClock` + `event_time` knob in `tests/fakes.py`.
**DoD:** `MON1`–`MON4` ✅ — *written and test-verified* (Verified facts 21:15).
**QA (run, not inspected):** **44 passed / 0 failed**; ENV4 holds with `monitor`.
**Decisions:** additive Synchronizer `observer` hook (surfaced in the decisions log — backward-compatible,
not a §3.1 change). Feed-lag is primarily a *live* signal; in replay it reflects the injected clock.
**Deviations:** none.
**Blockers / risks:** none.
**Next recommended action:** Stage 6 — `clob/render.py` + `scripts/print_book.py` + `scripts/replay.py`
(the before/after print + one-command demo, computed over the capture).

### 2026-06-23 21:05 — Stage 4 handback (PM-executed inline)
**What changed (written & test-verified):** `clob/feed.py` — `ReplayFeed` (committed capture; serves
S0→S1; `from_fixtures()`) + `BinanceFeed` (live REST snapshot via `httpx` + diff WS via `websockets.sync`,
lazy `_get_http`/`_ensure_ws`, gated, sole egress, backoff on re-fetch only); `tests/test_feed.py`.
**DoD:** `FEED1`–`FEED4` ✅, `SEC2` ✅, `ENV4` (5-module scope) ✅ — *written and test-verified*.
**QA (run, not inspected):** **37 passed / 0 failed**; AST test pins network libs to `feed.py` only;
replay path spy-proven network-free; `BinanceFeed()` lazy.
**Reviewer gate — `/code-review` (PM-inline):** 0 correctness bugs on the deterministic path.
**Decisions / notes:** `httpx`/`websockets` lazy-imported *inside* `BinanceFeed` methods so the
deterministic path never loads them. **Documented limitation (for `docs/DESIGN.md` future-improvements):**
`BinanceFeed.events()` does not auto-reconnect on a WS drop — the assignment's resiliency requirement is
*gap recovery* (covered by resync); WS reconnection is a production-hardening item, out of scope here.
**Deviations:** none.
**Blockers / risks:** none. (Live path exercised for real in Stage 9, gated.)
**Next recommended action:** Stage 5 — `clob/monitor.py` (metrics + structured logging + anomaly alarms).

### 2026-06-23 20:55 — Stage 3 handback (PM-executed inline)
**What changed (written & test-verified):** `clob/sync.py` — the `Synchronizer` (the §3.1 procedure:
drop-stale → first-event rule → in-order apply → gap-detect → **bounded consecutive resync**), the
consumer-driven `Feed` Protocol, `ResyncLimitExceeded`, and `SyncStats` (applied/dropped/gaps/resyncs);
`tests/fakes.py` (`FakeFeed` + builders); `tests/test_sync.py` (SYNC1–4, GAP1–2 + the consecutive-resync
regression); `tests/test_gap_recovery.py` (GAP3 on the committed capture + a clean-replay sanity test).
**DoD:** `SYNC1`–`SYNC4` ✅, `GAP1`–`GAP3` ✅ — *written and test-verified* (Verified facts 20:55).
**QA (run, not inspected):** **30 passed / 0 failed**; `ENV4` (config+events+book+sync) import-safe;
deterministic double-run identical; GAP3 converges to an independently-computed `S1 + tail` book.
**Reviewer gate — `/code-review` (PM-inline, high):** **1 real bug found & fixed** — the resync bound was
a *lifetime* total; corrected to *consecutive* (reset on progress) so a long-lived feed isn't killed for
recovering from many separate gaps over time (decision logged above); regression test added. No other
correctness issues across the 8 angles.
**Decisions made:** consecutive-resync semantics (above); `RESYNC_BACKOFF_S` deferred to the live feed
(Stage 4) to keep the synchronizer sleepless/deterministic.
**Deviations:** none.
**Blockers / risks:** none.
**Next recommended action:** Stage 4 — `clob/feed.py`: `ReplayFeed` (committed capture; S0 then S1) +
`BinanceFeed` (live WS+REST, lazy, gated, sole egress, applies the backoff); DoD `FEED1`–`FEED4`/`SEC2`/
full `ENV4`; `/code-review` gate.

### 2026-06-23 20:35 — Stage 2 handback (PM-executed inline)
**What changed (written & test-verified):** `clob/events.py` +`DiffEvent`/`parse_event`/`load_diffs`
(diff-depth parsing by wire constants; rejects missing fields + non-`depthUpdate`); `clob/book.py` —
`BookSide` (`SortedDict` per side; absolute-qty apply; `qty==0` removes; absent-remove no-op; best via
positional index; bounded top-N) + `OrderBook` (`apply_snapshot`/`apply_event`, `best_bid`/`best_ask`,
`spread`, `is_crossed`, `top_n`); `tests/test_book.py` (BOOK1–BOOK5 + real-snapshot application);
expanded `tests/test_events.py` (EVT2/EVT3 + committed-capture contiguity cross-check).
**DoD:** `BOOK1`–`BOOK5` ✅, `EVT1`–`EVT3` ✅ — all *written and test-verified* (Verified facts 20:35).
**QA (run, not inspected):** **21 passed / 0 failed**; `ENV4` (config+events+book) import-safe from an
empty cwd; `EVT3` no-`float()` grep clean (the only `float(` token is in a comment).
**Reviewer gate — `/code-review` (PM-inline, high effort):** **0 correctness bugs** across all 8 angles.
Two low-severity items: (1) trivial — `BookSide.top` recomputed `len()` per iteration → **fixed inline**
(cache `size`); (2) future-scale — no per-book symbol guard → **deferred to multi-pair** with a recorded
decision (above). Re-ran suite after the fix: 21 green.
**Decisions made:** the symbol-guard deferral (above). Complexity stated honestly in `book.py` docstring
(best-of-book O(log n) via `peekitem`, **not** O(1)) for the Stage-7 `DOC4`.
**Deviations:** none.
**Blockers / risks:** none. (Standing: commit decision + fixture size are Asaf calls, unchanged.)
**Next recommended action:** Stage 3 — `clob/sync.py` (the §3.1 procedure) + gap recovery on the committed
capture; test-first `SYNC1`–`SYNC4`/`GAP1`–`GAP3`; `/code-review` gate (graded correctness contract).

### 2026-06-23 20:20 — Stage 1 handback (PM-executed inline; single-track, no cold spawn)
**What changed (written & test-verified):** repo skeleton (`clob/`, `scripts/`, `tests/`, `data/fixtures/`,
`docs/`); `clob/config.py` (all §9 constants + wire literals + Decimal context + pure URL builders);
`clob/__init__.py`; minimal `clob/events.py` (snapshot loader — `Snapshot`/`PriceLevel`, `parse_snapshot`,
`load_snapshot`, exact `Decimal`); `scripts/capture_fixture.py` (the gated live capture tool); the
**committed real BTCUSDT capture** (`snapshot.json`, `resync_snapshot.json`, `diffs.jsonl`,
`capture.meta.json`); `requirements.txt`, `.gitignore`, `.env.example`, `Makefile`, `README.md`;
`tests/conftest.py` + `tests/test_config.py` + `tests/test_events.py`.
**DoD:** `ENV1`✅ `ENV2`✅ `ENV3`(make test)✅ `ENV4`(config+events scope)✅ `SEC1`✅ `EVT1`✅ `PKG1`✅
`PKG3`✅ — all *written and test-verified* (see Verified facts 20:20).
**Decisions made (Stage 1):**
- **Python 3.13.2** used (satisfies the 3.11+ spec). **Shell-alias gotcha:** this machine aliases `python`
  → a 3.10 interpreter, which shadows the venv; all tooling uses `python3` / `.venv/bin/python` and the
  Makefile uses explicit venv paths. Recorded in `README.md` + `Makefile`.
- **Capture stream `@depth@100ms`** (a valid Binance diff-depth stream, identical message shape to the
  configured default `@depth`) — chosen so a rich 162-event fixture captures in ~28s. The captured stream
  is recorded in the meta; the configured runtime default stays `@depth` (1000 ms).
- **Fixture schema extended** with `resync_snapshot.json` (S1) — a deterministic gap-recovery replay needs
  a fresh snapshot to converge to. Spine updated (`CLAUDE.md` §2/§4). The gap is a **disclosed drop-range
  over pristine events** (events are never edited), recorded in the meta — honesty (`CLAUDE.md` §5).
- **`clob/events.py` snapshot loader landed at Stage 1** (the wire layer is needed to prove `EVT1`); the
  diff-event parser + comprehensive `EVT2`/`EVT3` matrix + the order book are Stage 2 (forward-minimal,
  not a boundary breach).
- **`git init` run locally** to enable the git-true `SEC1` scan — **no commit** (methodology: commit only
  when Asaf asks).
**Deviations:** none material. "Python 3.11+" is met by 3.13.2; the only adjustments were the documented
fixture-schema extension and the capture-stream choice (both folded into the spine).
**Blockers / risks:** none. Capture snapshots are ~560 KB each (`limit=5000`) → ~1.3 MB committed fixture;
acceptable, but easy to re-capture leaner if Asaf prefers.
**Next recommended action:** Stage 2 — `clob/book.py` (SortedDict per side) + the diff-event parser,
test-first against `BOOK1`–`BOOK5` / `EVT1`–`EVT3`, then the `/code-review` reviewer gate.
