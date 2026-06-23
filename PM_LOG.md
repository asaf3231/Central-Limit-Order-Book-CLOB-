# PM_LOG.md — PM→PM Session Handoff Log

> PM-owned. Executer/reviewer subagents never write here. Each session opens with a `SESSION START`
> entry and closes with a `SESSION END / HANDOFF` entry (non-negotiable ritual, per
> `PM_Methodology_Prompt.md`). Resume order at any session start:
> `PM_Methodology_Prompt.md` → latest `PM_LOG.md` entry → `CLAUDE.md` → `PLAN.md` →
> `QA_checklist.md` → `NOTES.md`.

Workstream tag for this project: **[CLOB]** (single-track at genesis).

---

## 2026-06-23 — [CLOB] CLEAN START FOR A FRESH PM (pre-genesis)

No spine exists yet (`CLAUDE.md`, `PLAN.md`, `QA_checklist.md`, `NOTES.md` not written). The fresh PM
drafts them as **Stage 0 (genesis)**, then walks Asaf through the spine and **STOPS before any
implementation** (per Asaf's kickoff). Write your own `SESSION START` entry below before working.

**The job (`assignment.md`):** design & build a **Central Limit Order Book** governed by **Binance**
order-book data — REST depth-snapshot init → diff-depth WS updates → correct gap recovery.
Deliverables: (a) design document, (b) codebase, (c) testing & monitoring plan, (d) a print of the
order book **before and after an update**. No video (that was reference-specific — not carried over).
Binance public market data needs **no API key / no secret** on the core path.

**Settled before genesis — do NOT re-open (this already cost a detour):**
- **No Jupyter notebook.** Nothing in the assignment requires one; the four deliverables are a doc, a
  codebase, a test/monitoring plan, and a before/after print — none of which is a notebook. The
  REFERENCE project itself dropped its notebook. The before/after print is produced by a small
  **CLI/script over a captured fixture**; a notebook (if ever wanted) is *optional presentation only*
  for that one print, never the structure of the system. The CLOB engine is a real package, not cells.

**Genuinely open — reconcile WITH Asaf at genesis (do not pre-decide, do not bury):**
1. **Runtime/language** — assignment leaves it open (bintrees exists on PyPI & NPM).
2. **Price-level data structure** — assignment names a red-black tree (bintrees). bintrees is
   unmaintained; evaluate it vs `sortedcontainers.SortedDict` vs hashmap + top-of-book and **justify
   the pick in the design doc** (graders score this decision explicitly).
3. **Reproducibility posture** — live Binance WS vs a committed replay fixture; the deterministic
   tests/demo replay a frozen fixture, with any live path gated separately.

**Housekeeping:** `PM_Methodology_Prompt.md` was hardened (2026-06-23) — added "Reconcile First —
Reference Material Is a Bar, Not a Source", made deliverable shape assignment-derived, and unified the
spine to the uppercase 5-file set. **Treat `REFERENCE/` as a quality/discipline bar only — never a
source of domain, stack, libraries, or deliverable shape.**

---

## 2026-06-23 19:29 — [CLOB] SESSION START (genesis)

Picking up: **pre-genesis, Stage 0**. No spine exists yet (`CLAUDE.md`, `PLAN.md`, `QA_checklist.md`,
`NOTES.md` not written). The job this session is to author the spine and walk Asaf through it — **stop
before any implementation** (per the kickoff).

State as read (to re-verify):
- **Assignment** (`assignment.md` + `Home_Assignment_email.md`): design, build, maintain & monitor a
  **Central Limit Order Book** governed by **Binance** order-book data — REST depth-snapshot init →
  diff-depth WS updates → **correct gap recovery** (Binance's documented `U`/`u`/`lastUpdateId` rule).
  Deliverables: **(a) design document, (b) codebase, (c) testing & monitoring plan, (d) a print of the
  order book before & after an update.** No video. Binance **public** market data needs no API key.
- **`REFERENCE/`** = the *Alta Voice Agent ("Aria")* project = **discipline/quality bar ONLY**. Carry
  over none of its domain (Vapi/Realtime/telephony/calendar/$50-card/consent). Mirror only the rigor:
  named constants, every quality rule an explicit non-negotiable, every DoD → a runnable `QA_checklist.md`
  check ID, decisions surfaced not buried.

Plan for this session: **reconcile first**, then draft. Open items to surface to Asaf before finalizing:
1. **Contradiction** — the kickoff asks for a "notebook-authoring workflow", but the assignment's four
   deliverables include no notebook (prior PM_LOG settled "no notebook"). Must be confirmed, not silently
   adopted or silently dropped.
2. Runtime/language (assignment leaves open).
3. Price-level data structure (assignment names a red-black tree / `bintrees`, which is unmaintained —
   genuine fork; graders score this decision).
4. Reproducibility / data-feed posture (committed Binance replay fixture vs live WS).
Then author `CLAUDE.md` + `PLAN.md` + `QA_checklist.md` to the REFERENCE bar and walk Asaf through.

---

## 2026-06-23 19:35 — [CLOB] SESSION START (genesis, resuming)

Picking up: **pre-genesis, Stage 0** — no spine exists yet (`CLAUDE.md`, `PLAN.md`, `QA_checklist.md`,
`NOTES.md` not written). Resumes the 19:29 genesis session (which logged a START but no END). This
session authors the spine to the REFERENCE bar and walks Asaf through it — **stop before any
implementation** (per the kickoff).

State as read (re-verified this session):
- **Assignment** (`assignment.md` + `Home_Assignment_email.md`): design, build, maintain & monitor a
  **Central Limit Order Book** governed by **Binance** spot order-book data — REST depth-snapshot init
  → diff-depth WS updates → **correct gap recovery** (Binance's documented `U`/`u`/`lastUpdateId`
  procedure). Four deliverables: **(a) design document, (b) codebase, (c) testing & monitoring plan,
  (d) a print of the order book before & after an update.** No video (reference-specific). Binance
  **public** market data needs **no API key / no secret** on the core path.
- **Settled, not re-opened:** no Jupyter notebook (PM_LOG pre-genesis note). The before/after print is a
  small **CLI/script over a captured fixture**; the engine is a real package, not cells.
- **REFERENCE/** = the *Alta "Aria" voice agent* = **discipline/quality bar ONLY**. Carried over: none of
  its domain (Vapi/Realtime/telephony/calendar/budget/consent). Mirrored: named constants, every quality
  rule an explicit non-negotiable, every DoD → a runnable `QA_checklist.md` check ID, decisions surfaced.
- **Appendix-A observation (to fold into anti-leakage):** Appendix A is an *illustrative, internally
  inconsistent* example (mixes the `BNBBTC` symbol with unrelated price levels; its "updated" book does
  not strictly follow from its update message). It is a teaching illustration, **not** a conformance
  oracle — so its numbers (157/158/160, `4.0000000`, `431.0000000`, …) must **never** be baked into the
  engine or transcribed into the before/after print. That print must be **computed** from a captured
  fixture. This is the anti-leakage core for this task.

Plan for this session: **reconcile first** — put the three open architecture forks to Asaf (runtime/
language; price-level data structure; live-vs-replay reproducibility posture) with recommendations
before finalizing — then author `CLAUDE.md` + `PLAN.md` + `QA_checklist.md` + seed `NOTES.md` to the
REFERENCE bar and walk Asaf through. No implementation.

---

## 2026-06-23 19:55 — [CLOB] SESSION END / HANDOFF (genesis spine authored)

Did:
- **Reconciled the three open forks with Asaf** (via the structured question): **(1) runtime = Python
  3.11+; (2) price-level DS = `sortedcontainers.SortedDict` per side** (acknowledge the RB-tree/`bintrees`
  hint, then justify the better modern pick); **(3) posture = replay-first** (committed capture is the
  single source of truth for `make test`/`make print`) **+ a gated live `BinanceFeed`**. Symbol default
  `BTCUSDT` (config value, not a fork). All four logged as decisions in `NOTES.md` (`OQ-CLOB-1..4` ✅).
- **Authored the full spine to the REFERENCE bar** (discipline only — none of Aria's domain/stack):
  - `CLAUDE.md` — env + pinned deps; import-safety; **the §3.1 Binance sync/gap-recovery procedure** as
    the graded contract; the committed-capture compliance rule; the **wire-field literals**; the
    **task-specific anti-leakage rule** (no Appendix-A/sample values, no fabricated outputs, no secrets,
    no determinism leak); the package run-workflow (notebook discipline re-expressed); §9 named constants.
  - `QA_checklist.md` — stable IDs `ENV/SEC/EVT/BOOK/SYNC/GAP/FEED/MON/PRINT/RUN/DOC/LEAK/PKG/LIVE`,
    each with a runnable method; offline-default + gated-live; check-to-stage map.
  - `PLAN.md` — Stages 0–9; **every DoD references QA IDs**; reviewer gate (`/code-review`) on Stages
    2/3/4, `/security-review` on Stage 8.
  - `NOTES.md` — genesis decisions, named constants, wire literals, the sync rule, `OQ-CLOB-1..4` ✅.
- **Anti-leakage core nailed for this task:** Appendix A is treated as an illustration, **not** a
  conformance oracle (it is internally inconsistent); its numbers must never be baked in; the before/after
  print is **computed** over the capture. Enforced by `LEAK1`/`LEAK2`/`PRINT1`.

Status now: **Stage 0 🟡 — spine authored & reconciled; STOPPED before implementation** (per the kickoff).
No code written. `git` not yet initialized (no implementation to protect yet).

Next PM should: **walk Asaf through the spine and get the green-light**, then start **Stage 1** (env,
config & the committed capture) — capture one real `BTCUSDT` Binance public snapshot + diff sequence,
inject + disclose a gap in the capture meta, land `clob/config.py`, and prove `ENV1`–`ENV4`/`SEC1`/`EVT1`.

Watch out for / open:
- **The capture is a Stage-1 dependency** — it needs one real (network) pull via the gated
  `capture_fixture.py`; the deterministic suite then runs purely on the committed result. Plan that pull.
- **The crafted gap must stay disclosed** in `*.capture.meta.json` (honesty — never pass it off as natural).
- **Best-of-book honesty:** `SortedDict` best-bid/ask is **O(log n)** via positional index, not O(1) —
  the design doc (`DOC4`) must state this accurately, not overclaim.
- Pin `sortedcontainers`/`websockets`/`httpx`/`pytest` to exact `==` at Stage 1 install (don't fabricate
  versions now).

---

## 2026-06-23 20:05 — [CLOB] SESSION START (implementation)

Picking up: **Asaf GREEN-LIT the spine** → Stage 0 ✅ Complete; begin **Stage 1** (Environment, config &
committed capture). Single-track [CLOB]; PM executes inline (small project — no cold spawn, budget rule).

State as read (to re-verify this session):
- Decisions locked (`NOTES.md`): Python 3.11+; `sortedcontainers.SortedDict` per side; `decimal.Decimal`
  exactness; replay-first + gated live; `BTCUSDT`; Binance public data → no secret. `OQ-CLOB-1..4` ✅.
- Stage-1 DoD (`PLAN.md`): `ENV1`–`ENV4`, `SEC1`, `EVT1`, `PKG1`, `PKG3`.

Plan for this session: probe the environment (Python, PyPI, Binance reachability) → stand up the repo
skeleton + `clob/config.py` (the §9 constants + wire literals + lazy live-client getter) → pin deps
exactly → capture ONE real `BTCUSDT` public snapshot+diff sequence (if network reachable; else flag as a
blocker, do **not** fabricate) → inject + disclose a gap in the capture meta → prove `ENV1`–`ENV4`/`SEC1`/
`EVT1`. Stop at the Stage-1 boundary and report.

---

## 2026-06-23 20:20 — [CLOB] SESSION END / HANDOFF (Stage 1 complete)

Did:
- **Stage 1 ✅ PM-verified (run, not inspected).** Environment probed (Python 3.13.2 available; Binance
  REST + WS reachable). Stood up: repo skeleton; `clob/config.py` (all §9 constants + wire literals +
  Decimal context + pure URL builders); minimal `clob/events.py` (snapshot loader, exact `Decimal`);
  `scripts/capture_fixture.py`; `requirements.txt`/`.gitignore`/`.env.example`/`Makefile`/`README.md`;
  tests. **Captured ONE real BTCUSDT fixture** (S0+S1 snapshots, 162 contiguous diff events, provenance
  meta with the disclosed gap drop-range).
- **Verified numbers (against source):** 9 tests pass (CPython 3.13.2 / pytest 9.1.1); pins
  `sortedcontainers==2.4.0`/`websockets==16.0`/`httpx==0.28.1`/`pytest==9.1.1`; ENV1–ENV4/SEC1/EVT1/PKG1/
  PKG3 all pass. Capture: `S0=96235458953`, `S1=96235467469`, gap drop `[57,120]` (64 events), tail 41;
  `last_dropped_u == S1.lastUpdateId` and `first_U_after_gap == S1+1` (resync first-event rule exact).
- `git init` local only (no commit). Spine refinements folded in: fixture schema +`resync_snapshot.json`;
  capture stream `@depth@100ms`; the lazy live-client getter belongs in `feed.py` not `config.py`.

Status now: **Stage 0 ✅ · Stage 1 ✅.** Stopped at the Stage-1 boundary, reporting to Asaf for the go on
Stage 2 (and the cadence preference: stage-by-stage vs. run-ahead).

Next PM should: on Asaf's go, run **Stage 2** — `clob/book.py` (SortedDict per side; absolute qty; `qty==0`
removes; absent-level remove no-op; best bid/ask O(log n) via positional index; top-N; crossed-book) + the
diff-event parser in `clob/events.py`; test-first against `BOOK1`–`BOOK5` / `EVT1`–`EVT3`; then the native
`/code-review` gate (the `OrderBook` signature + wire literals + Decimal contract are graded).

Watch out for / open:
- **Stage 2 reviewer gate is required** (`/code-review`) — the order-book interface + wire literals are
  graded contracts.
- **Best-of-book honesty:** `SortedDict.peekitem` is **O(log n)**, not O(1) — `book.py` docstrings and the
  Stage-7 design doc must say so (`DOC4`).
- **Commit decision pending:** Stage-1 work is staged-on-disk only (no commit). Ask Asaf whether/when to
  commit a baseline and what to include in the submitted set (the PM spine + `Home_Assignment_email.md` are
  currently tracked candidates — a Stage-8 packaging decision).
- Fixture is ~1.3 MB (`limit=5000`); fine, re-capturable leaner on request.

---

## 2026-06-23 20:25 — [CLOB] SESSION START (Stage 2)

Picking up: **Stage 1 ✅; Asaf chose stage-by-stage cadence** (report at each boundary). Begin **Stage 2 —
order book core + wire parsing**. DoD `BOOK1`–`BOOK5`, `EVT1`–`EVT3`; reviewer gate `/code-review` (graded:
the `OrderBook` signature + wire literals + Decimal contract).

Plan: add the diff-event parser to `clob/events.py` (`DiffEvent`, `parse_event`, `load_diffs`); write
`clob/book.py` (`BookSide` on `SortedDict` + `OrderBook`: absolute-qty apply, `qty==0` removes,
absent-level remove no-op, best bid/ask O(log n) via positional index, top-N, crossed-book); test-first
(`tests/test_book.py`, expand `tests/test_events.py`); run QA myself; run `/code-review`; stop & report.

---

## 2026-06-23 20:35 — [CLOB] SESSION END / HANDOFF (Stage 2 complete)

Did:
- **Stage 2 ✅ PM-verified (run, not inspected).** Landed `clob/book.py` (`BookSide`/`OrderBook` on
  `SortedDict`) + the diff-event parser in `clob/events.py`. **21 tests green** (CPython 3.13.2). `ENV4`
  (config+events+book) import-safe; `EVT3` no-`float()` clean. DoD `BOOK1`–`BOOK5`/`EVT1`–`EVT3` all met.
- **Reviewer gate `/code-review` (high, PM-inline):** 0 correctness bugs. Fixed 1 trivial cleanup inline
  (`BookSide.top` len caching); **deferred** the per-book symbol guard to the multi-pair stage (recorded
  decision in NOTES — the right fix is the routing layer, not a single-book assert).
- Verified real-data sanity: committed S0 applies non-crossed (`best_bid < best_ask`, spread > 0); 162
  diffs parse and are contiguous, endpoints match the meta.

Status now: **Stage 0–2 ✅.** Stopped at the Stage-2 boundary per Asaf's stage-by-stage cadence; reporting
before Stage 3.

Next PM should: on Asaf's go, run **Stage 3 — the synchronizer + gap recovery** (`clob/sync.py`): the
§3.1 procedure (buffer → snapshot → drop-stale `u<=lastUpdateId` → first-event rule `U<=L+1<=u` →
apply-in-order advancing `lastUpdateId` → gap-detect `U!=prev_u+1` → bounded resync). Prove `GAP3` on the
committed capture: applying S0 + diffs through the disclosed drop-range `[57,120]` must detect the gap,
resync to S1, and converge to the correct post-gap book — deterministic, reproducible. DoD `SYNC1`–`SYNC4`,
`GAP1`–`GAP3`; then `/code-review` (the graded correctness contract).

Watch out for / open:
- **Stage 3 is the graded heart** — the §3.1 rule is a contract (CLAUDE.md §0). Reviewer gate required.
- Resync needs a `Feed` that serves S0 then S1; for Stage 3, a `FakeFeed`/replay shim can serve the two
  committed snapshots + the gapped event stream (the real `ReplayFeed`/`BinanceFeed` land in Stage 4).
- The committed gap math is exact (`last_dropped_u == S1.lastUpdateId`, `first_U_after_gap == S1+1`), so
  the resync first-event rule should hold cleanly — verify it does, don't assume.

---

## 2026-06-23 20:42 — [CLOB] NOTE: git commit policy set (Asaf)

Asaf set a standing policy: **commit to git after every completed stage from now on.** Resolved the prior
"commit pending" open item. Encoded in `CLAUDE.md` §0 + the §11 completion checklist.
- **Baseline committed:** `4eac3d1` "Stages 0-2: project spine, environment + capture, order book core"
  on `main` (fresh local repo, no remote — committing to `main` directly; branch/PR flow only if a remote
  is added). From Stage 3 onward: **one commit per PM-verified stage**, message ending with the
  `Co-Authored-By: Claude Opus 4.8` trailer. Commit only (no push — no remote exists).

---

## 2026-06-23 20:45 — [CLOB] SESSION START (Stage 3)

Picking up: **Stage 0–2 ✅ (committed `4eac3d1`, `aa0e9fa`); Asaf gave the go for Stage 3.** Begin
**Stage 3 — synchronizer + gap recovery** (the graded heart). DoD `SYNC1`–`SYNC4`, `GAP1`–`GAP3`;
reviewer gate `/code-review`; then commit per the new policy.

Plan: write `clob/sync.py` — a PURE, feed-agnostic `Synchronizer` implementing the §3.1 procedure
(buffer→snapshot→drop-stale `u<=L`→first-event rule `U<=L+1<=u`→apply-in-order advancing `lastUpdateId`→
gap-detect `U!=prev_u+1`→**bounded resync** via `RESYNC_MAX_RETRIES`, fail loudly past it). Define the
consumer-driven `Feed` Protocol here (impls in Stage 4). Test-first: `tests/test_sync.py` (SYNC1–4,
GAP1–2 over a `FakeFeed`) + `tests/test_gap_recovery.py` (GAP3 — drop the disclosed `[57,120]` range from
the committed capture, prove gap→resync-to-S1→converge to S1+tail, deterministic). Determinism note:
**no `sleep`/backoff in the pure synchronizer** — `RESYNC_BACKOFF_S` belongs in the live feed (Stage 4).
Run QA myself → `/code-review` → commit → report.

---

## 2026-06-23 20:55 — [CLOB] SESSION END / HANDOFF (Stage 3 complete)

Did:
- **Stage 3 ✅ PM-verified (run, not inspected).** `clob/sync.py` — the §3.1 procedure + bounded resync;
  `Feed` Protocol; `FakeFeed`; SYNC1–4 / GAP1–3 tests. **30 tests green** (CPython 3.13.2). `ENV4`
  (config+events+book+sync) import-safe; deterministic.
- **Gap recovery proven on the REAL capture** (manual run, verified vs source): dropping the disclosed
  `[57,120]` range → `applied=72, dropped_stale=26, gaps=1, resyncs=1`; converged book == independent
  `S1 + tail`; best_bid 62505.99 < best_ask 62506.00, spread 0.01, not crossed, last_update_id == final u.
- **`/code-review` (PM-inline, high) caught a real bug:** the resync bound was *lifetime* → fixed to
  *consecutive* (reset on progress), so a long-lived feed isn't killed for recovering from many separate
  gaps. Regression test added; decision logged in NOTES.
- **Committed Stage 3** per the new policy (see hash below).

Status now: **Stage 0–3 ✅.** Stopped at the Stage-3 boundary per Asaf's stage-by-stage cadence; reporting
before Stage 4.

Next PM should: on Asaf's go, run **Stage 4 — feeds** (`clob/feed.py`): `ReplayFeed` (reads the committed
capture; serves S0 then S1 on successive `snapshot()` calls; deterministic default) + `BinanceFeed` (live
WS via `websockets` + REST snapshot via `httpx`, **lazy** `_get_live_client()`, gated, the **sole network
egress**, applies `RESYNC_BACKOFF_S` in `snapshot()`). DoD `FEED1`–`FEED4`, `SEC2`, full seven-module
`ENV4`; `/code-review` gate (the `Feed` interface + one-egress + import-safety contracts).

Watch out for / open:
- **`SEC2`/`FEED4`**: prove (spy/monkeypatch) the default suite + any replay path construct **no** live
  client and open **no** connection; grep that no WS/HTTP client is built outside `clob/feed.py`.
- **Import-safety**: importing `clob.feed` must NOT construct the WS/HTTP client (`websockets`/`httpx`
  imported at module top is fine; the *client/connection* is lazy). Re-prove full `ENV4` (7 modules).
- `ReplayFeed` must serve S0 then S1 (the resync target) so live≡replay share one sync path (`LIVE3`).

---

## 2026-06-23 21:00 — [CLOB] SESSION START (Stages 4→8 autonomous run-ahead)

Cadence change: **Asaf authorized autonomous run-ahead** ("go, you don't need to ask me") — proceed
through the remaining stages **without** stopping for go-ahead at each boundary, **keeping full
methodology discipline**: QA run-not-inspected, `/code-review` on contract stages (4, 8) +
`/security-review` (8), per-stage commit, PLAN/NOTES/PM_LOG updates each stage, numbers verified vs
source. Halt only for a genuine decision/blocker/graded-contract change.

Picking up: **Stage 0–3 ✅ (committed through `98c9607`).** Plan this session: Stage 4 (feeds) → 5
(monitoring) → 6 (before/after print + replay demo) → 7 (design doc) → 8 (anti-leakage + packaging),
each PM-verified + committed. Stage 9 (live) is gated; attempt it since Binance is reachable, else mark
SKIPPED. Append a SESSION END/HANDOFF at the stop point.

---
