# PLAN.md — Binance CLOB Project Plan

Project: **Binance Central Limit Order Book (CLOB)**
Maintained by: Asaf

> This file is the live execution tracker. `CLAUDE.md` defines the rules. `QA_checklist.md` defines how
> each stage is verified. `NOTES.md` records decisions, verified facts, open questions, handbacks.

---

## How to use this file
- Work one stage at a time. Do not advance until the current stage's Definition of Done is satisfied.
- Read order for any session: `PM_LOG.md` (latest) → `CLAUDE.md` → `PLAN.md` → `QA_checklist.md` → `NOTES.md`.
- **Every DoD item references a check ID in `QA_checklist.md`.** A stage is done only when every
  referenced check **passes — verified by running it**, not by inspection.
- Non-trivial code is drafted as labelled copy-pasteable blocks for review, then landed. Always state
  *drafted only* vs *written and test-verified*.
- After each stage, append a handback to `NOTES.md`. The **PM** updates the stage status after its own
  verification — never the executer.

Status values: ⬜ Not started · 🔄 In progress · 🟡 Awaiting verification · ⚠️ Blocked · ✅ Complete

---

## Project shape (locked at genesis, 2026-06-23)
- **Deliverable:** a **Python package (`clob/`) + a deterministic CLI demo over a committed capture** —
  the four assignment artifacts: (a) design doc, (b) codebase, (c) testing & monitoring plan, (d) the
  before/after print. **No Jupyter notebook** (the notebook discipline is re-expressed as the package
  workflow, `CLAUDE.md` §8). *(Asaf decision — `NOTES.md` 2026-06-23.)*
- **Stack:** Python 3.11+; `sortedcontainers.SortedDict` per side (acknowledging the RB-tree hint, then
  improving on it — `NOTES.md`); `decimal.Decimal` for exact price/qty math; `websockets`+`httpx` on the
  **gated live path only**.
- **Reproducibility:** **replay-first** — the committed capture is the single source of truth for `make
  test` + `make print`; the live Binance feed is a **separate, explicitly-gated mode**. Binance public
  data needs **no API key / no secret**.
- **The build is staged so the engine + correct gap recovery (the graded core) exist by Stage 3, the
  deliverables (print, design doc) are assembled in Stages 6–7, and live validation is an optional
  gated Stage 9.**

---

## Stage tracker

| Stage | Name | DoD checks (`QA_checklist.md`) | Reviewer gate | Status |
|---:|---|---|:---:|---|
| 0 | Project setup & spine | meta (this file set) | — | ✅ Complete (green-lit 2026-06-23 20:05) |
| 1 | Environment, config & committed capture | `ENV1`–`ENV4`, `SEC1`, `EVT1`, `PKG1`, `PKG3` | — | ✅ Complete (PM-verified 2026-06-23 20:20) |
| 2 | Order book core + wire parsing | `BOOK1`–`BOOK5`, `EVT1`–`EVT3` | ✅ done | ✅ Complete (PM-verified 2026-06-23 20:35) |
| 3 | Synchronizer + gap recovery | `SYNC1`–`SYNC4`, `GAP1`–`GAP3` | ✅ done | ✅ Complete (PM-verified 2026-06-23 20:55) |
| 4 | Feeds (replay + gated live) | `FEED1`–`FEED4`, `SEC2`, `ENV4` (full) | ✅ done | ✅ Complete (PM-verified 2026-06-23 21:05) |
| 5 | Monitoring & observability | `MON1`–`MON4` | — | ✅ Complete (PM-verified 2026-06-23 21:15) |
| 6 | Before/after print + replay demo | `PRINT1`–`PRINT3`, `RUN1` | — | ✅ Complete (PM-verified 2026-06-23 21:25) |
| 7 | Design document | `DOC1`–`DOC4` | — | ✅ Complete (PM-verified 2026-06-23 21:35) |
| 8 | Anti-leakage & packaging | `LEAK1`–`LEAK4`, `PKG1`–`PKG3` | ✅ done | ✅ Complete (PM-verified 2026-06-23 21:45) |
| 9 | Live validation (gated) | `LIVE1`–`LIVE3` | — | ⬜ Not started |

**Reviewer-gate trigger (this project):** on any stage that touches a graded contract — a §9 named
constant, the `Feed`/`OrderBook`/`Synchronizer` **interface signatures**, the **Binance wire-field
literals**, the **§3.1 sync/gap rule**, or the **import-safety contract** — run the native
**`/code-review`** utility (`CLAUDE.md` §0.1). **Stage 8** additionally runs the native
**`/security-review`** utility as its anti-leakage gate. Pure-doc and monitoring stages skip the code
reviewer (PM's own QA suffices).

---

## Stage 0 — Project setup & spine
**Goal:** Create the spine and lock the architecture, stack, constants, the Binance sync/gap rule, the
wire literals, and the task-specific anti-leakage rule before any code — then walk Asaf through it and
**stop before implementation** (per the kickoff).
**Inputs:** `assignment.md` + `Home_Assignment_email.md`, `PM_Methodology_Prompt.md`, the `REFERENCE/`
quality bar.
**Outputs:** `CLAUDE.md`, `PLAN.md`, `QA_checklist.md`, `NOTES.md` (+ `PM_LOG.md` already present).
**Definition of Done:**
- [x] `CLAUDE.md` created (env + pinned deps, import-safety, the §3.1 procedure, the committed-capture
  compliance rule, the wire literals, the anti-leakage rule, the package workflow, named constants).
- [x] `QA_checklist.md` created (stable IDs for env/secrets/parsing/book/sync+gap/feeds/monitoring/
  print/design/anti-leakage/packaging/live, mapped to stages).
- [x] `PLAN.md` created (this file); every stage DoD references QA check IDs.
- [x] `NOTES.md` created with the genesis decisions, named constants, wire literals, open questions.
- [x] **Assignment reconciled** (2026-06-23): the three open forks — runtime/language, price-level data
  structure, live-vs-replay posture — put to Asaf and **resolved** (Python 3.11+, `SortedDict`,
  replay-first/gated-live); the Appendix-A-consistency observation folded into the anti-leakage rule;
  the no-notebook decision confirmed.
- [x] **Asaf walkthrough & green-light** — PM walked Asaf through the spine; **green-lit 2026-06-23 20:05**; implementation authorized.
**Status:** ✅ Complete — spine authored, reconciled, and green-lit.
**Next action:** Stage 1 (env, config & the committed capture).

---

## Stage 1 — Environment, config & committed capture
**Goal:** Stand up a clean, import-safe repo: pinned deps, `.env.example`/`.gitignore`/`Makefile`/
`README`, `clob/config.py` (all §9 constants + wire literals + the lazy live-client getter), and the
**committed capture** (`data/fixtures/*`) with its provenance meta and the crafted gap — before any
engine logic.
**Inputs:** `CLAUDE.md` §1/§2/§4/§9; the chosen pins; one real Binance public capture.
**Outputs:** `requirements.txt`, `.env.example`, `.gitignore`, `Makefile`, `README.md`; `clob/config.py`;
`data/fixtures/<symbol>.{snapshot.json,diffs.jsonl,capture.meta.json}`; `tests/` scaffold + fixtures.
**Definition of Done (QA: `ENV1`–`ENV4`, `SEC1`, `EVT1`, `PKG1`, `PKG3`):**
- [x] `ENV1`/`ENV2`/`PKG1` — venv installs/resolves (exit 0); every third-party import pinned with `==` (AST cross-check: `httpx`/`websockets` pinned; `sortedcontainers`/`pytest` pinned ahead of use); live deps pinned at install.
- [x] `ENV3`/`ENV4` — `make test` clean offline (9 passed, no `.env`, no network); `import clob.config, clob.events` side-effect-free from an empty cwd. *(Full seven-module `ENV4` re-proven as the package fills out — Stage 4.)*
- [x] `SEC1`/`PKG3` — zero real secret in the git-true tracked set (only the spine's own rule-prose matches the pattern); `.env`/`.venv`/`REFERENCE/` gitignored (proven by `git check-ignore`); `.env.example` placeholders only; the small committed capture **tracked**.
- [x] `EVT1` (snapshot load) — the committed `*.snapshot.json` validates on load (missing/renamed field → `ValueError`); prices/qtys → exact `Decimal`.
- [x] **Capture provenance** — `*.capture.meta.json` records capture UTC, symbol, captured stream + endpoint + limit, event count, the U/u range, S0/S1 `lastUpdateId`, and the **disclosed gap drop-range** `[57,120]`; the gap is a disclosed transformation of pristine real data (`CLAUDE.md` §4), never passed off as natural.
**Status:** ✅ **Complete — PM-verified 2026-06-23 20:20** (9 tests green; ENV1–ENV4/SEC1/EVT1/PKG1/PKG3 run, not inspected; `git init`-ed locally, no commit). · **Reviewer gate:** — (config constants reviewed at Stage 2 when first consumed).
**Next action:** Stage 2 (order book core + wire parsing) — on Asaf's go.

---

## Stage 2 — Order book core + wire parsing
**Goal:** Implement the pure `OrderBook` (SortedDict per side) and the wire parsers, test-first — the
data structure the whole system rests on, with **Decimal exactness** and **absolute-quantity semantics**.
**Inputs:** `CLAUDE.md` §3/§5/§9; the committed capture; `FakeFeed`.
**Outputs:** `clob/events.py`, `clob/book.py`; `tests/test_events.py`, `tests/test_book.py`.
**Definition of Done (QA: `BOOK1`–`BOOK5`, `EVT1`–`EVT3`):**
- [ ] `EVT1`–`EVT3` — snapshot + diff-event parsing by the §9 wire constants (the only key source); `Decimal` exactness (`"4.0000000"` exact, no `float` in the apply path); malformed → explicit error.
- [ ] `BOOK1`/`BOOK2` — apply replaces the **absolute** quantity; `qty == 0` removes; remove of an absent level is a no-op (Binance "normal").
- [x] `EVT1`–`EVT3` — snapshot + diff-event parsing by the §9 wire constants; `Decimal` exactness (no `float()` in `clob/` — only a comment mentions it; `0.1+0.2==0.3` exact test); malformed/missing field & wrong event type → `ValueError`.
- [x] `BOOK1`/`BOOK2` — `apply` replaces the absolute quantity; `qty==0` removes; absent-level remove is a no-op.
- [x] `BOOK3`/`BOOK4` — `best_bid`/`best_ask` correct & `None`-safe; `top_n(N)` in correct price order (bids desc, asks asc), aggregated by level, bounded.
- [x] `BOOK5` — `is_crossed()` flags a constructed `best_bid >= best_ask` (feeds `MON2`); real snapshot applies non-crossed with `best_bid < best_ask`.
**Status:** ✅ **Complete — PM-verified 2026-06-23 20:35** (21 tests green; `ENV4` book-scope import-safe; `EVT3` no-`float` grep clean). · **Reviewer gate:** ✅ `/code-review` (PM-inline, high effort): **0 correctness bugs**; 1 trivial cleanup fixed inline (`BookSide.top` len caching); 1 future-scale robustness note (symbol guard) **deferred to multi-pair** (NOTES 2026-06-23).
**Next action:** Stage 3 (synchronizer + gap recovery) — on Asaf's go.

---

## Stage 3 — Synchronizer + gap recovery (the heart of the assignment)
**Goal:** Implement `clob/sync.py` — the §3.1 procedure: buffer → snapshot → drop-stale → first-event
rule → apply-in-order → **gap-detect → resync** — pure over a `Feed`, and prove gap recovery on the
crafted-gap capture.
**Inputs:** Stage 2; `CLAUDE.md` §3.1; the committed capture (with the gap); `FakeFeed`.
**Outputs:** `clob/sync.py`; `tests/test_sync.py`, `tests/test_gap_recovery.py`.
**Definition of Done (QA: `SYNC1`–`SYNC4`, `GAP1`–`GAP3`):**
- [x] `SYNC1`–`SYNC3` — buffer-then-snapshot ordering; stale events (`u <= lastUpdateId`) dropped; first-event rule (`U <= lastUpdateId+1 <= u`); too-old snapshot → re-fetch.
- [x] `SYNC4` — in-order apply; `lastUpdateId` advances to each event's `u`; book matches an independent expected book over a clean `FakeFeed` sequence.
- [x] `GAP1`/`GAP2` — `U != prev_u+1` detected & flagged; resync re-initializes from a fresh snapshot, **bounded** by `RESYNC_MAX_RETRIES` (now **consecutive**, reset on progress — review fix), fails **loudly** (`ResyncLimitExceeded`) if exhausted.
- [x] `GAP3` — replaying the **committed capture** with the disclosed `[57,120]` gap triggers exactly **1 gap → 1 resync** to S1 and converges to the **correct post-gap book** (== independent `S1 + tail`; `applied=72, dropped_stale=26`), reproducible across runs.
**Status:** ✅ **Complete — PM-verified 2026-06-23 20:55** (30 tests green; ENV4 sync-scope import-safe; deterministic double-run identical; converged book is a sane market — best_bid 62505.99 < best_ask 62506.00). · **Reviewer gate:** ✅ `/code-review` (PM-inline, high): found & fixed a real bug (consecutive-vs-lifetime resync bound) + locked it with a regression test.
**Next action:** Stage 4 (feeds: replay + gated live) — on Asaf's go.

---

## Stage 4 — Feeds (replay + gated live)
**Goal:** The `Feed` interface and its impls — `ReplayFeed` (committed capture, deterministic, default)
and `BinanceFeed` (live WS+REST, lazy, gated) — so live and replay share one synchronizer code path.
**Inputs:** Stages 2–3; `CLAUDE.md` §1.2/§6/§9; `FakeFeed`.
**Outputs:** `clob/feed.py`; `tests/test_feed.py`.
**Definition of Done (QA: `FEED1`–`FEED4`, `SEC2`, `ENV4` full):**
- [x] `FEED1`/`FEED2` — `Feed` impls (`ReplayFeed`/`BinanceFeed`); `ReplayFeed` deterministic over the capture (serves S0→S1); `Synchronizer` swap-proven (ReplayFeed ≡ FakeFeed on the same data, identical book).
- [x] `FEED3`/`ENV4` — `BinanceFeed` clients lazy (`_get_http`/`_ensure_ws`); constructing it opens nothing; package `ENV4` (config+events+book+sync+feed) import-safe from an empty cwd. *(render/monitor join the import set at Stages 5–6.)*
- [x] `FEED4`/`SEC2` — AST test: `httpx`/`websockets` referenced **only** in `clob/feed.py`; the replay path is spy-proven to construct **no** live client (monkeypatch `_get_http`/`_ensure_ws` to raise → no call).
**Status:** ✅ **Complete — PM-verified 2026-06-23 21:05** (37 tests green). · **Reviewer gate:** ✅ `/code-review` (PM-inline): 0 correctness bugs on the deterministic path; live WS auto-reconnect noted as a documented future-hardening item (gap recovery — the assignment's resiliency ask — is covered by resync).
**Next action:** Stage 5 (monitoring & observability).

---

## Stage 5 — Monitoring & observability (deliverable c, the monitoring plan)
**Goal:** `clob/monitor.py` — the metrics, structured logging, and anomaly alarms that confirm the
system tracks Binance correctly and detects desync/lag/crossed-book.
**Inputs:** Stages 2–4; `frozen_clock`; the committed capture.
**Outputs:** `clob/monitor.py`; `tests/test_monitor.py`.
**Definition of Done (QA: `MON1`–`MON4`):**
- [x] `MON1` — feed-lag, gap/resync counts, throughput, book depth, best bid/ask, spread — each **computed** from the run/book (asserted `== sync.stats` / `== book.*`), none hardcoded.
- [x] `MON2` — feed-lag `> MAX_FEED_LAG_MS` (value 6000 verified), resync-storm `> MAX_RESYNC_PER_MIN`, gap, and crossed-book each raise a structured `Anomaly` carrying the offending value.
- [x] `MON3`/`MON4` — structured lifecycle logging (`snapshot_loaded`/`gap_detected`/`resync`/`anomaly` asserted via `caplog`); metrics + anomalies byte-identical across two runs under a fixed clock.
**Status:** ✅ **Complete — PM-verified 2026-06-23 21:15** (44 tests green; ENV4 holds with `monitor`). · **Reviewer gate:** — (monitoring). **Note:** added an *additive, no-op-default* `observer` hook to `Synchronizer` (all 37 prior tests pass unchanged) — backward-compatible observability seam, not a §3.1 change (logged in NOTES).
**Next action:** Stage 6 (before/after print + replay demo).

---

## Stage 6 — Before/after print + replay demo (deliverable d)
**Goal:** `clob/render.py` + `scripts/print_book.py` + `scripts/replay.py` — the before/after print and
the one-command replay demo, both **computed from the capture** and byte-identical across runs.
**Inputs:** Stages 2–5; the committed capture.
**Outputs:** `clob/render.py`, `scripts/print_book.py`, `scripts/replay.py`; `tests/test_render.py`.
**Definition of Done (QA: `PRINT1`–`PRINT3`, `RUN1`):**
- [x] `PRINT1`/`PRINT2` — rendered by `render.py` from `book.py` state (no Appendix-A literal in `print_book.py`/`render.py`, asserted); shows BEFORE + the update event (`U`/`u` + set levels) + AFTER, 10 levels/side, with `lastUpdateId` advancing.
- [x] `PRINT3`/`RUN1` — `build_before_after()` byte-identical across runs; `make print` + `make replay` exit 0 (CLI subprocess); `make replay` synthesizes the disclosed gap → **applied=72, gaps=1, resyncs=1, converged (not crossed)**.
**Status:** ✅ **Complete — PM-verified 2026-06-23 21:25** (52 tests green; full seven-module `ENV4` import-safe). · **Reviewer gate:** — (PM QA). Added a disclosed `synthesize_gap` option to `ReplayFeed` (drives the demo from the committed meta).
**Next action:** Stage 7 (design document).

---

## Stage 7 — Design document (deliverable a)
**Goal:** Assemble `docs/DESIGN.md` from the verified spine — architecture, the DS decision + trade-offs,
out-of-scope/future, scale, persistence/recovery, observability — with every number verified against the
built code.
**Inputs:** the working system; `NOTES.md`; the committed capture.
**Outputs:** `docs/DESIGN.md`.
**Definition of Done (QA: `DOC1`–`DOC4`):**
- [x] `DOC1` — `docs/DESIGN.md` covers architecture, the DS decision (RB-tree hint → `SortedDict`) w/ trade-offs, out-of-scope + future improvements, multi-pair/multi-feed scale, persistence & recovery, observability — maps to assignment 1a–1d + Additional Considerations 1–5.
- [x] `DOC2`/`DOC3` — every number cited is verified against the live run/capture (162 events, gap [57,120], clean 136-applied vs gapped 72-applied/1-gap/1-resync, both converge to 62505.99/62506.00 @ lastUpdateId 96235470181); the procedure is narrated step-by-step matching `sync.py`.
- [x] `DOC4` — complexities honest (best-of-book O(log n), not O(1)); `bintrees` (unmaintained) and hashmap+pointers rejected with *why-not*.
**Status:** ✅ **Complete — PM-verified 2026-06-23 21:35** (numbers cross-checked against a live replay run). · **Reviewer gate:** — (PM review).
**Next action:** Stage 8 (anti-leakage & packaging) — `/security-review` gate.

---

## Stage 8 — Anti-leakage & packaging hardening
**Goal:** Prove no sample-value / fabricated-output / secret / determinism leak, and that the repo runs
clean from a fresh checkout and packages cleanly.
**Inputs:** the working repo.
**Outputs:** hardened code; `tests/test_leakage.py`; finalized `.gitignore`.
**Definition of Done (QA: `LEAK1`–`LEAK4`, `PKG1`–`PKG3`):**
- [x] `LEAK1`–`LEAK4` — AST/grep: no Appendix-A price/qty literals or update-ids (157/158/160) in `clob/`+`scripts/`; no literal book in the print/render code; no clock/random/network on the pure path (`config`/`events`/`book`/`sync`/`render`); no secret in the tracked set (regex over non-`.md` tracked files); OS-agnostic paths.
- [x] `PKG1`–`PKG3` — every third-party import pinned (AST); `make test` green + `make print` produces deliverable (d) from the venv; `.gitignore` excludes `.env`/`.venv`/`REFERENCE`, keeps the capture + `.env.example` (proven by `git check-ignore`/`ls-files`).
**Status:** ✅ **Complete — PM-verified 2026-06-23 21:45** (61 tests green). · **Reviewer gate:** ✅ **`/security-review`** (PM-inline): surface is small (public data, no secrets/PII, network confined to `feed.py`); **found & fixed** an operator-only path-traversal/injection — `--symbol` now validated (`validate_symbol`, alnum-only) at the URL + fixture-path chokepoints, with a test.
**Next action:** Stage 9 (live validation, gated) — Binance is reachable, so attempt it.

---

## Stage 9 — Live validation (gated)
**Goal:** Optionally validate against real Binance — confirm the local book tracks live and that gap
recovery fires on a real reconnect — using the **same** sync/book code as replay.
**Inputs:** Stages 1–8; network access.
**Outputs:** a live note in `NOTES.md`; optional captured evidence.
**Definition of Done (QA: `LIVE1`–`LIVE3`) — gated; SKIPPED without network:**
- [ ] `LIVE1` — `make live` connects to real Binance public WS+REST, initializes via §3.1, tracks the book; best bid/ask sane.
- [ ] `LIVE2` — a forced reconnect/gap triggers a resync; the book re-converges and matches a fresh snapshot at a checkpoint (verified).
- [ ] `LIVE3` — the live run uses the **same** `sync.py`/`book.py` as replay (only `feed.py` differs) — proven by the `FEED1` swap.
**Status:** ⬜ Not started · **Reviewer gate:** — (PM verifies live results directly).

---

## Standard stage handback format
At the end of every stage, the agent reports (also appended to `NOTES.md`):
1. **What changed** — modules/sections drafted vs written; tests added; files touched.
2. **DoD checklist** — each referenced QA ID ✅ / ⚠️; *drafted only* vs *written and test-verified* separated.
3. **QA results** — which check IDs were run and their pass/fail.
4. **Decisions made** — anything not explicitly specified.
5. **Deviations** — anything different from this plan, with reason.
6. **Blockers / risks** — unpinned deps, capture gaps, sync-rule doubts, determinism exposure.
7. **Next recommended action** — one concrete next step.
Do not mark a stage complete if its QA checks were only drafted but not run.

---

## Current project state
- **Status:** **Stage 0–3 ✅ (Stage 3 PM-verified 2026-06-23 20:55).** Synchronizer + gap recovery
  (`clob/sync.py`, the §3.1 procedure + bounded resync) landed; **30 tests green**; `/code-review` caught
  & fixed a real resync-bound bug. Gap recovery proven on the real capture (1 gap → 1 resync → converges
  to S1+tail). Commits: `4eac3d1`, `aa0e9fa`, + Stage 3. Next is Stage 4 (feeds: replay + gated live).
- **Status (Stage 1 detail):** Repo skeleton, pinned deps
  (Python 3.13.2 venv), `clob/config.py` + minimal `clob/events.py`, the **committed real `BTCUSDT`
  capture** (S0+S1 snapshots, 162 contiguous diff events, provenance meta with the disclosed gap
  drop-range), `Makefile`/`README`/`.gitignore`/`.env.example`, and the test scaffold — **9 tests green**;
  ENV1–ENV4/SEC1/EVT1/PKG1/PKG3 run, not inspected. `git init`-ed locally (no commit).
- **Decisions locked:** Python 3.11+ (3.13.2 in use); `sortedcontainers.SortedDict` per side (RB-tree hint
  acknowledged, improved on); `decimal.Decimal` exactness; **replay-first** + **gated live**; Binance
  public data → **no secret**; no notebook; anti-leakage core = no Appendix-A/sample values, no fabricated
  outputs, no secrets, no determinism leak. Fixture schema extended with `resync_snapshot.json` (S1) for
  deterministic gap recovery (spine updated).
- **Open questions:** none blocking. The three genesis forks ✅ resolved (`NOTES.md`).
- **Next action:** Stage 4 (feeds) — `clob/feed.py`: the `Feed` interface impls — `ReplayFeed` (committed
  capture; serves S0 then S1; the deterministic default) and `BinanceFeed` (live WS+REST, lazy, gated, the
  sole network egress; applies `RESYNC_BACKOFF_S` in its `snapshot()`); DoD `FEED1`–`FEED4`, `SEC2`,
  full `ENV4`; **reviewer gate (`/code-review`)**. Stop at the Stage-3 boundary until Asaf's go.
