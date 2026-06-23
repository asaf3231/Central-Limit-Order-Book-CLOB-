# CLAUDE.md — Project Standards & Conventions

Project: **Binance Central Limit Order Book (CLOB)** — a local order book that mirrors a Binance spot
trading pair in real time: initialize from a REST depth snapshot, apply the diff-depth WebSocket stream,
and **recover correctly from gaps** using Binance's documented synchronization procedure.
Deliverable: a **Python package + a deterministic CLI demo over a committed capture** (the four
assignment artifacts — see §0.2). *(No Jupyter notebook — decision 2026-06-23, `NOTES.md`; the notebook
discipline is preserved as the package run-workflow in §8.)*
Maintained by: Asaf

> Read this file at the start of every Claude Code session before writing or editing any code. It
> defines the **permanent rules**. Execution status belongs in `PLAN.md`; the verification blueprint
> belongs in `QA_checklist.md`; decisions and verified facts belong in `NOTES.md`; PM→PM session
> handoff belongs in `PM_LOG.md`.

---

## 0. Working methodology

This project uses the lightweight file-based PM workflow:

```text
CLAUDE.md                = permanent rules and conventions  (this file)
PLAN.md                  = current stage tracker and Definition of Done
QA_checklist.md          = the Test-Driven-Development blueprint (every DoD points here)
NOTES.md                 = decisions, verified facts, open questions, handbacks
PM_LOG.md                = PM→PM session handoff log (begin/end ritual)
PM_Methodology_Prompt.md = how the PM works (role, budget rules, memory architecture)
```

**PM session ritual (non-negotiable):** every PM session opens by reading `PM_Methodology_Prompt.md`
+ the latest `PM_LOG.md` entry, writes a `SESSION START` entry to `PM_LOG.md` before working, and
writes a `SESSION END / HANDOFF` entry before stopping. Only the PM writes `PM_LOG.md`.

At the start of every Claude Code session: read `CLAUDE.md` → `PLAN.md` → `QA_checklist.md` →
`NOTES.md`, identify the current stage, work **only** on that stage, stop at the stage boundary and
report back. Do not silently continue into the next stage.

Do **not** change any of the following without surfacing the decision to Asaf first: a named constant
in §9, the `Feed`/`OrderBook`/`Synchronizer` interface signatures, the **Binance wire-field literals**
(§7/§9), the **synchronization & gap-recovery rule** (§3.1), or the replay-vs-live posture. These are
graded contracts.

If `PLAN.md`, `QA_checklist.md`, or `NOTES.md` is missing, do **not** implement. Draft the missing file
and wait for Asaf to approve it.

**Git commit policy (Asaf, 2026-06-23):** after a stage is PM-verified (its QA checks pass, run not
inspected) and the spine is updated, the PM **commits that stage to git** — one commit per stage, on
`main` (fresh local deliverable repo, no remote), message ending with the `Co-Authored-By` trailer. This
is standing authorization to commit per stage; it is **not** authorization to push (no remote exists).

### 0.1 Reviewer gate
On any stage that touches a graded contract (a §9 constant, the `Feed`/`OrderBook`/`Synchronizer`
interface, the wire-field literals, the §3.1 sync/gap rule, or the import-safety contract), run the
native **`/code-review`** utility before the stage is marked done. The **anti-leakage stage** (Stage 8)
additionally runs the native **`/security-review`** utility. The PM is the QA gate and re-runs the
referenced `QA_checklist.md` checks **itself** — it never marks a stage ✅ on an executer's word, and is
never the reviewer (reviewer ≠ executer ≠ PM-as-QA stays distinct). Executers, when spawned, are
`general-purpose` subagents given a tight brief + only the relevant diff (no `swe-*` types are
registered in this environment) — but on a single-track project of this size the PM may also execute
inline; spawning a cold agent for work the PM can do directly only burns budget.

### 0.2 The four deliverables (assignment-mandated)
1. **Design document** (`docs/DESIGN.md`) — architecture; the data-structure decision with its
   challenges/trade-offs; out-of-scope features & future improvements; future scale; persistence &
   recovery; observability. Assembled from the verified spine (`NOTES.md` + the built code), so no
   number in it is stale. *(Stage 7.)*
2. **Codebase** (`clob/` package + `scripts/` + `tests/`) — runs clean and deterministically from a
   fresh checkout. *(Stages 1–6.)*
3. **Testing & monitoring plan** — `QA_checklist.md` is the testing plan (every check has a stable ID
   and a runnable method); `clob/monitor.py` + the "Monitoring" section of `docs/DESIGN.md` are the
   monitoring plan. *(Stages 5, 7, 8.)*
4. **Print of the order book before & after an update** (`scripts/print_book.py`, `make print`) —
   **computed by running the engine over the committed capture**, never transcribed by hand and never
   copied from the assignment's Appendix A (§5 anti-leakage). *(Stage 6.)*

No video (that deliverable was specific to a different project and is **not** carried over).

---

## 1. Environment

The package must run in a clean environment with no manual fixups.

- **Python:** 3.11 or higher. **OS-agnostic** (Windows / macOS / Linux): no hardcoded absolute paths;
  build every path with `pathlib` relative to the repo root.
- **Runtime shape:** a pure-Python library (`clob/`) plus thin CLI scripts (`scripts/`). The default
  data source is a **committed capture replayed deterministically**; a **live Binance feed is a
  separate, explicitly-gated mode** (§1.2). The library performs **no network I/O outside `clob/feed.py`**.
- **Reproduce a run from a clean checkout — one command path:**

  ```bash
  python3 -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\Activate.ps1
  pip install -r requirements.txt
  make test                     # the deterministic offline suite — the "Restart & Run All" equivalent
  make print                    # deliverable (d): the before/after order-book print over the capture
  ```

  Both commands are **network-free and require no secret**. The live mode is a separate, explicitly
  gated command (§1.2): `make live` / `make capture`. Verified by `ENV3`, `RUN1`.

- **Import-safe (non-negotiable):** `import clob.config`, `clob.events`, `clob.book`, `clob.sync`,
  `clob.feed`, `clob.monitor`, `clob.render` must succeed with **zero side effects** — no network, no
  WebSocket/HTTP client constructed, no capture file read, no clock read, nothing written. The live
  client is a lazy singleton (`_get_live_client()`). Enforced by `ENV4`.

### 1.1 Pinned dependencies (non-negotiable)
`requirements.txt` pins **every** non-stdlib import with `==`; a fresh venv must `pip install -r
requirements.txt` cleanly. At minimum:

```text
sortedcontainers     # ⚠ pin exact ==version at Stage 1 install — the price-level data structure (SortedDict per side)
websockets           # ⚠ pin exact — live diff-depth WS stream (clob/feed.py live branch only)
httpx                # ⚠ pin exact — live REST depth-snapshot fetch (clob/feed.py live branch only)
pytest               # ⚠ pin exact — the deterministic offline suite (dev)
```

- `decimal`, `json`, `asyncio`, `dataclasses`, `enum`, `pathlib`, `logging`, `argparse`, `collections`,
  `itertools`, `typing`, `time` are **standard library** — do not list them.
- Prices and quantities are **always `decimal.Decimal`**, never `float` (§3, `EVT3`). No third-party
  decimal library is needed.
- A missing/unpinned transitive that breaks the fresh-venv install is a **Stage 1 blocker**, not a
  late-stage surprise. `ENV2` fails if any imported third-party module is unpinned.

### 1.2 Data feed, modes & secrets
| Concern | Choice | Notes |
|---|---|---|
| Default feed (deterministic) | **`ReplayFeed`** over the committed capture in `data/fixtures/` | network-free; the single source of truth for `make test` + `make print` |
| Live feed (gated) | **`BinanceFeed`** — REST depth snapshot (`httpx`) + diff-depth WS (`websockets`) | opt-in via `make live` / `make capture`; lazy client; never used in the default suite |
| Authentication | **none** | Binance **public** market data (depth snapshot + diff-depth stream) needs **no API key and no secret** |

- Both feeds implement the same `Feed` interface (`snapshot()` + `events()`), so the synchronizer is
  identical on replay and live — the live path is never a divergent code path (`FEED1`, `LIVE3`).
- **No secret is required on any path.** The standing guard still holds: **no key/token in any tracked
  file**, `.env` is gitignored, `.env.example` carries placeholders only. If an authenticated endpoint
  is ever added (e.g. for higher REST limits), its key comes from `os.environ`, never hardcoded.
  Enforced by `SEC1`/`LEAK4`.

### 1.3 Execution & review tooling (this environment's constraints)
| Role (methodology) | Mechanism in this environment | Notes |
|---|---|---|
| Executer (writes stage code) | the **PM inline** (single-track project) or a **`general-purpose` subagent** with a tight brief + the relevant diff | cold spawns are the expensive path — spawn only for genuinely isolated work (budget rule) |
| Reviewer gate (contract-touching stages) | the native **`/code-review`** utility | independent of the executer; purpose-built for diffs |
| Anti-leakage gate (Stage 8) | the native **`/security-review`** utility | the highest-leverage gate for the sample-value / determinism leakage classes (§5) |
| QA verification | **the PM, itself** (re-runs the referenced `QA_checklist.md` checks) | PM never marks ✅ on the executer's word (§11, §12) |

---

## 2. Source-of-truth files & repo layout

```text
binance-clob/                          # repo root
├── clob/
│   ├── __init__.py
│   ├── config.py                      # §9 constants + Binance wire-field literals + the Decimal context — the ONLY place magic values live (pure; no client)
│   ├── events.py                      # wire contract: parse + validate the REST snapshot and the diff-depth event; Decimal conversion; NO network
│   ├── book.py                        # OrderBook: SortedDict bids/asks; apply level update; best bid/ask; top-N depth; crossed-book check — PURE, no I/O
│   ├── sync.py                        # Synchronizer: buffer→snapshot→drop-stale→first-event rule→apply-in-order→gap-detect→resync (§3.1) — PURE over an event iterator
│   ├── feed.py                        # the ONLY network egress: Feed interface; ReplayFeed (capture); BinanceFeed (live WS+REST, lazy, gated)
│   ├── monitor.py                     # observability: feed-lag / resync / gap / crossed-book / throughput metrics; structured logging; anomaly alarms
│   └── render.py                      # the before/after print: format a book into an aligned depth table — PURE, deterministic
├── data/
│   └── fixtures/
│       ├── <symbol>.snapshot.json         # S0 — initial REST depth snapshot (committed source of truth; book init)
│       ├── <symbol>.resync_snapshot.json  # S1 — a later REST snapshot; the deterministic resync target for gap recovery
│       ├── <symbol>.diffs.jsonl           # contiguous diff-depth events in order, spanning S0..S1..tail (committed)
│       └── <symbol>.capture.meta.json     # provenance + the disclosed gap construction (drop range + the bracketing U/u ids) — auditable & reproducible
├── scripts/
│   ├── print_book.py                  # deliverable (d): before/after print over the capture — `make print`
│   ├── replay.py                      # run the synchronizer over the capture end-to-end (deterministic demo) — `make replay`
│   ├── capture_fixture.py             # GATED live capture: record a fresh snapshot + diffs from Binance — `make capture`
│   └── live.py                        # GATED live mode: track the real Binance book in real time — `make live`
├── tests/                             # deterministic offline suite (dev-only)
├── docs/
│   └── DESIGN.md                      # deliverable (a): the design document
├── requirements.txt                   # pinned deps
├── .env.example                       # placeholders only (no secret is required on any path)
├── .gitignore                         # covers .env, .venv, raw live captures, large recordings
├── Makefile                           # make install / test / print / replay / capture (gated) / live (gated)
├── README.md                          # run-from-clean-checkout
└── (spine: CLAUDE.md, PLAN.md, QA_checklist.md, NOTES.md, PM_LOG.md, PM_Methodology_Prompt.md)
```

Source-of-truth rules:
- The committed capture (`data/fixtures/*`) is the **single bounded input** and the source of truth for
  the deterministic suite and the before/after print. **Its values are never hardcoded into engine code
  or a script** (anti-leakage §5). Loaded by name, validated on load (`EVT1`).
- Raw, oversized, or freshly-captured live data is **machine-local and excluded** from commits; only the
  small committed capture is tracked.
- Do not duplicate decisions across files: rules here, status in `PLAN.md`, why in `NOTES.md`.

---

## 3. System objective & runtime contract

The CLOB maintains, in memory, a **price-level-aggregated** view of one Binance spot pair's order book
(bids and asks), kept consistent with Binance in real time. It initializes from a REST depth snapshot,
applies the diff-depth stream, and **re-synchronizes on any detected gap** — Binance's documented
procedure, encoded once in `clob/sync.py`.

### 3.1 The Binance local-order-book procedure (the graded correctness contract)
Encoded in `clob/sync.py`; **do not deviate without surfacing it.** Source: Binance "How to manage a
local order book correctly" (link in `assignment.md`).

1. Open the diff-depth WS stream for the symbol and **buffer** every event received.
2. Fetch a REST depth snapshot (`/api/v3/depth?symbol=<SYMBOL>&limit=DEPTH_SNAPSHOT_LIMIT`); note its
   `lastUpdateId`.
3. **Snapshot freshness:** if `snapshot.lastUpdateId < first_buffered_event.U`, the snapshot is too old
   → discard it and re-fetch (bounded by `RESYNC_MAX_RETRIES`).
4. **Drop stale events:** discard any buffered event whose `u <= snapshot.lastUpdateId` (already in the
   snapshot).
5. **First-event rule:** the first event applied must satisfy `U <= lastUpdateId+1` **and**
   `u >= lastUpdateId+1`.
6. **Apply in order:** for each event, for each `(price, qty)` in `b` (bids) and `a` (asks), **set the
   absolute quantity** at that price level; **if `qty == 0`, remove the level**. An event removing a
   level that is absent locally is **normal** and is a no-op. Advance local `lastUpdateId` to the
   event's `u`.
7. **Gap detection:** each new event's `U` must equal `previous_event.u + 1`. If not, the local book is
   out of sync → **re-synchronize** (return to step 2). This is the gap-recovery path (`GAP1`–`GAP3`).

Invariants: quantity is **absolute replacement, never a delta**; `qty == 0` removes a level; under
correct application the book is **never crossed** (`best_bid < best_ask`) — a crossed book is an anomaly
to flag, not to accept (`BOOK5`, `MON2`).

### 3.2 Pipeline shape (happy path)
```text
Feed (Replay | Binance)
  → snapshot()                         [clob/feed.py — FEED1]
  → buffer diff events                 [clob/sync.py — SYNC1]
  → drop stale (u ≤ lastUpdateId)      [SYNC2]
  → first-event rule check             [SYNC3]
  → apply in order, advance lastUpdateId  [SYNC4 / BOOK1–BOOK2]
  → on (U ≠ prev_u+1): GAP → resync    [GAP1–GAP2]
  → OrderBook state                    [clob/book.py]
  → metrics + anomaly alarms           [clob/monitor.py — MON1–MON2]
  → before/after print                 [clob/render.py — PRINT1–PRINT3]
```

### 3.3 Runtime I/O
1. Input is the committed capture (replay) or the live Binance feed (gated) — both behind `Feed`.
2. Validate every message **on parse**; a malformed snapshot/event is a clean explicit error, not a
   later `KeyError` mid-stream (`EVT1`/`EVT2`).
3. A detected gap is **recovered**, not crashed on; a bounded resync storm fails **loudly** after
   `RESYNC_MAX_RETRIES` rather than spinning silently (`GAP2`).
4. Every reported number (best bid/ask, depth, lag, resync count) is **computed from current state**,
   never hardcoded (`MON1`, anti-leakage §5).
5. On any component failure (parse error, feed drop, reconnect), surface a **structured result/alarm** —
   never an uncaught exception in the run loop (§6).

### 3.4 Import-safety contract (restated — it is graded)
No module-level work beyond defining constants, functions, classes, and dataclasses. Forbidden at
import: constructing the WS/HTTP client, opening a connection, reading a capture file, reading the
clock, or writing anything. The live client is a lazy singleton. Verified by `ENV4`.

---

## 4. The committed capture — operational compliance (non-negotiable)

`data/fixtures/<symbol>.*` is the **single bounded input** — all four files are **real Binance public
data**, captured once and committed:
- `*.snapshot.json` — **S0**, the initial REST depth snapshot (`lastUpdateId`, `bids`, `asks`); the book
  initializes from it.
- `*.resync_snapshot.json` — **S1**, a later real REST snapshot; the **deterministic resync target** the
  synchronizer converges to after a gap (so gap recovery is testable end-to-end on the committed data).
- `*.diffs.jsonl` — the real, **contiguous** diff-depth events in order, spanning S0 → S1 → a short tail.
  The events are stored **pristine** (unedited); the gap is **synthesized at replay** by dropping a
  disclosed index range (below), so the raw capture is never tampered with.
- `*.capture.meta.json` — provenance (capture UTC, symbol, captured stream + REST endpoint + limit, event
  count, the U/u id range, S0/S1 `lastUpdateId`s) **and the disclosed gap construction**: the index range
  dropped to synthesize the gap and the bracketing `u`/`U` ids. The gap is a **disclosed transformation of
  real data**, never passed off as a naturally-occurring gap (honesty; §5).

The capture is produced **once** by the gated `scripts/capture_fixture.py` against real Binance public
data, then committed. **None of its values may be hardcoded into engine code or a script** — they are
read at runtime and validated (`EVT1`, `LEAK1`).

---

## 5. Quality rules & the task-specific anti-leakage rule — exact rules

### Anti-leakage — what "leakage" means *here* (QA: `LEAK1`–`LEAK4`, `SEC1`, `PRINT1`, `EVT3`)
This task has **no model and no PII**; its leakage classes are **sample-answer values, fabricated
outputs, secrets, and determinism leaks**. **None** of the following may occur — each is grep- or
test-enforced:

1. **No Appendix-A / sample-answer values baked into the engine.** Appendix A of `assignment.md` is an
   *illustrative, internally-inconsistent* example (it mixes the `BNBBTC` symbol with unrelated price
   levels; its "after" book does not strictly follow from its update message). It is a teaching
   illustration, **not a conformance oracle**. The literals `157`, `158`, `160`, `"4.0000000"`,
   `"431.0000000"`, `"4.0000020"`, `"0.0024000"`, `"0.0026000"`, `"100.0000000"`, `"12.0000000"`,
   `"10.0000000"` must **never** appear in `clob/` or `scripts/` as engine logic or as a hardcoded
   expected output. The book state is **computed** from real input. (`LEAK1`)
2. **No fabricated / hand-written order-book outputs.** The before/after print and every monitoring
   number are **produced by running the engine over the committed capture** — never typed by hand,
   never copied from a draft, never a string-literal book embedded in a script. (`PRINT1`, `LEAK2`)
3. **No secret in a tracked file.** Binance public data needs no secret, so the core path has none; the
   guard still holds — no key/token/PEM/`*_API_KEY=` in any tracked file; `.env` gitignored;
   `.env.example` placeholders only. (`SEC1`, `LEAK4`)
4. **No determinism leak.** No `time.time()` / `datetime.now()` / unseeded `random` / live network on
   the deterministic path (`clob/` outside `feed.py`'s live branch); replay is the default; time is
   **injected** (a clock parameter) so metrics are reproducible. (`LEAK3`, `MON4`, `ENV4`)

### Other non-negotiables (each maps to a QA section)
- **Decimal exactness** — prices/quantities are `Decimal`, never `float`, end to end (`EVT3`).
- **Absolute-quantity semantics** — an update **replaces** a level's quantity; `qty == 0` **removes**
  it; a remove of an absent level is a no-op (`BOOK1`, `BOOK2`).
- **Gap recovery is correct, bounded, and tested** — `U != prev_u + 1` triggers a resync; the resync is
  bounded and converges to the correct post-gap book (`GAP1`–`GAP3`).
- **One network egress** — all WS/HTTP lives in `clob/feed.py`; the synchronizer/book/render are pure
  (`FEED4`, `LEAK3`).

---

## 6. Resiliency boundaries (QA: `SYNC*`, `GAP2`, `FEED3`)
- Every external failure (WS disconnect, REST 5xx, malformed frame) becomes a **structured result or a
  resync**, surfaced and recovered — it never crashes the run loop.
- A resync storm is **bounded** by `RESYNC_MAX_RETRIES` with `RESYNC_BACKOFF_S` backoff; exhausting it
  fails **loudly** with a clear reason, never an infinite silent loop.
- An **uncaught exception in the run loop is a defect.** Component failures are data (an alarm), not
  crashes.

---

## 7. Logging & wire literals
- **The external wire contract is a set of byte-exact literals** — the Binance message keys
  (`e`/`E`/`s`/`U`/`u`/`b`/`a` for the diff event; `lastUpdateId`/`bids`/`asks` for the snapshot) and the
  event type `"depthUpdate"`. They are **named constants in `clob/config.py` (§9)** and are the **only**
  source of those keys, so parsing cannot drift; `events.py` references the constants, never bare
  strings (`EVT2`).
- Run logging is the observability convention: a single structured logger writes lifecycle events
  (snapshot-loaded / event-applied / gap-detected / resync / anomaly) to stdout. A log line never
  contains a secret (n/a here, standing rule) and every metric in it is computed, not asserted (`MON3`).

---

## 8. Package authoring & deterministic run workflow *(the "notebook discipline", re-expressed for a package)*

> Asaf chose a package + CLI demo over a notebook (`NOTES.md` 2026-06-23). The *discipline* a clean
> notebook would have enforced is preserved here and is **non-negotiable**.

- **Strict module ordering, one responsibility per module.** `config.py` is the *only* home for
  constants/wire-literals/the lazy live-client getter. `events.py` parses; `book.py` is the pure data
  structure; `sync.py` is the pure state machine; `feed.py` is the **only** network egress; `monitor.py`
  observes; `render.py` formats. No network outside `feed.py`; no business logic in `render.py`/`monitor.py`.
  The §2 layout is the order.
- **The offline `pytest` suite is the "Restart & Run All" equivalent:** `make test` runs **clean, top to
  bottom, from a fresh checkout, with no network and no secret**, and is **fully deterministic** —
  `RANDOM_SEED` seeds any stochastic component and the clock is **injected**, so the same capture ⇒ the
  same book ⇒ the same print, every run (`ENV3`, `PRINT3`). No hidden state between tests.
- **No dead/scratch code in the shipped tree** — no commented-out experiments, no unused branches, no
  `TODO`-only modules. What ships is what runs.
- **Every step is documented** — `README.md` narrates the run-from-clean-checkout; each module carries a
  top docstring stating its single responsibility; `docs/DESIGN.md` narrates the architecture and the
  §3.1 procedure step-by-step. (This replaces the notebook's markdown narrative cells.)
- **TDD first.** For each module the matching `QA_checklist.md` check is written before the code and must
  pass before the module is "done."
- **No magic values inline** — every number/threshold/wire-key is a named constant in §9 / `config.py`.
- **Default authoring mode:** draft a non-trivial change as a labelled, copy-pasteable block for review
  before it lands; state clearly whether it is *drafted only* or *written and test-verified*.

---

## 9. Stable names & conventions

```python
# --- market / feed identity ---
SYMBOL                  = "BTCUSDT"     # the tracked spot pair (most-liquid default; a config value, not graded)
REST_BASE_URL           = "https://api.binance.com"
WS_BASE_URL             = "wss://stream.binance.com:9443/ws"
DEPTH_SNAPSHOT_PATH      = "/api/v3/depth"
DEPTH_SNAPSHOT_LIMIT    = 5000          # Binance max; keeps the snapshot fresh enough for the first-event rule
DIFF_DEPTH_STREAM       = "@depth"      # 1000 ms cadence (use "@depth@100ms" for faster updates)
DIFF_DEPTH_INTERVAL_MS  = 1000

# --- precision (exactness, never float) ---
DECIMAL_PRECISION       = 28            # decimal context precision for price/qty math

# --- synchronization / gap recovery (the §3.1 contract) ---
RESYNC_MAX_RETRIES      = 5             # bounded snapshot re-fetches before failing loudly
RESYNC_BACKOFF_S        = 1.0           # backoff between snapshot re-fetches

# --- depth / rendering (the before/after print) ---
PRINT_DEPTH_LEVELS      = 10            # levels per side shown in the print
PRICE_DISPLAY_DP        = 8            # decimal places shown (Binance uses up to 8)

# --- monitoring thresholds ---
MAX_FEED_LAG_MS         = 5000          # event-time → local-apply lag alarm
MAX_RESYNC_PER_MIN      = 3             # resync-storm alarm
# a crossed book (best_bid >= best_ask) is ALWAYS an anomaly — no tolerance constant

# --- feed modes / determinism ---
DEFAULT_FEED_MODE       = "replay"      # deterministic, network-free (the committed capture)
FEED_MODE_LIVE          = "live"        # gated; real Binance WS+REST; opt-in only
RANDOM_SEED             = 42            # determinism seed for any stochastic offline component

# --- Binance wire-field literals (the external contract — the ONLY source of these keys) ---
WIRE_EVENT_TYPE         = "e"           # "depthUpdate"
WIRE_EVENT_TIME         = "E"
WIRE_SYMBOL             = "s"
WIRE_FIRST_UPDATE_ID    = "U"           # first update id in the event
WIRE_FINAL_UPDATE_ID    = "u"           # final update id in the event
WIRE_BIDS               = "b"
WIRE_ASKS               = "a"
WIRE_LAST_UPDATE_ID     = "lastUpdateId"
WIRE_SNAPSHOT_BIDS      = "bids"
WIRE_SNAPSHOT_ASKS      = "asks"
EVENT_TYPE_DEPTH_UPDATE = "depthUpdate"
```

- The `Feed` interface (`snapshot() -> Snapshot`, `events() -> Iterable[DiffEvent]`) is the **only** way
  data enters the engine — `ReplayFeed` and `BinanceFeed` are the two impls; the synchronizer depends
  only on the interface so live and replay share one code path (`FEED1`, `LIVE3`).
- `OrderBook` and `Synchronizer` signatures are graded contracts (§0). Side names: `bids` (descending
  best), `asks` (ascending best).
- Avoid vague names (`tmp`, `do_thing`). Helpers say what they do (`apply_level`, `best_bid`,
  `detect_gap`, `resync`, `top_n`, `is_crossed`).

---

## 10. Non-negotiable quality rules (the short list)
1. **Import-safe.** No side effects, no client, no capture read, no clock read at import (§3.4, `ENV4`).
2. **No secrets in tracked files.** Standing guard; public data needs none (§5, `SEC1`/`LEAK4`).
3. **No Appendix-A / sample values in the engine.** Computed state only (§5, `LEAK1`).
4. **No fabricated outputs.** The before/after print + metrics are computed over the capture (`PRINT1`/`LEAK2`).
5. **Decimal exactness.** Prices/quantities are `Decimal`, never `float` (`EVT3`).
6. **Absolute-quantity semantics.** Update replaces; `qty == 0` removes; absent-level remove is a no-op (`BOOK1`/`BOOK2`).
7. **Correct, bounded gap recovery.** `U != prev_u+1` → resync; bounded; converges (`GAP1`–`GAP3`).
8. **One network egress.** All WS/HTTP in `clob/feed.py`; everything else pure (`FEED4`/`LEAK3`).
9. **Deterministic offline suite.** `make test` + `make print` reproducible, seeded, network-free (`ENV3`, `PRINT3`).
10. **TDD.** A stage is done only when its referenced `QA_checklist.md` checks **pass — run, not inspected.**

---

## 11. Completion checklist (per stage — ticked before every handback)
- [ ] The module(s) for this stage run without errors.
- [ ] Every `QA_checklist.md` check referenced by this stage's DoD **passes** (run, not inspected).
- [ ] Import-safety holds (`ENV4` re-proven from an empty dir; live client `None`).
- [ ] No secret in any tracked file; no Appendix-A / sample literal in `clob/`+`scripts/` (`SEC1`/`LEAK1`).
- [ ] No fabricated output; every number is computed over the capture and verified against its source.
- [ ] Prices/quantities are `Decimal`; the deterministic path has no `now()`/`time()`/live network (`EVT3`/`LEAK3`).
- [ ] The §3.1 sync/gap rule and the §9 wire literals are unchanged (or the change was surfaced to Asaf).
- [ ] Offline suite still deterministic and green; `make print` still byte-identical.
- [ ] `NOTES.md` updated with decisions, verified facts, and a handback.
- [ ] `PLAN.md` status ready for PM review (PM marks ✅, not the executer).
- [ ] **Stage committed to git** (one commit per verified stage, on `main`; `Co-Authored-By` trailer) — Asaf policy 2026-06-23.

---

## 12. Claude Code handback format
When a stage is complete, report back with (and append to `NOTES.md`):
1. **What changed** — modules/sections drafted vs written; new tests; files touched.
2. **DoD checklist** — each referenced QA ID ✅ / ⚠️; *drafted only* vs *written and test-verified* separated.
3. **QA results** — which check IDs were run and their pass/fail (paste the salient output).
4. **Decisions made** — anything not explicitly specified (record in `NOTES.md`).
5. **Deviations** — anything different from `PLAN.md`, with reason.
6. **Blockers / risks** — unpinned deps, capture gaps, sync-rule doubts, determinism exposure.
7. **Next recommended action** — one concrete next step only.

Do not silently advance to the next stage. Do not mark a stage ✅ on the executer's word — the PM
re-runs the checks itself.
