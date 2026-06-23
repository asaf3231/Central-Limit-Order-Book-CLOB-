# QA_checklist.md — Test-Driven-Development Blueprint

Project: **Binance Central Limit Order Book (CLOB)**
Maintained by: Asaf

> This file is the verification contract **and** deliverable (c)'s testing plan. `CLAUDE.md` defines the
> rules, `PLAN.md` tracks the stages, `NOTES.md` records decisions. **Every stage in `PLAN.md` lists the
> check IDs below as its Definition of Done.** A stage is not "done" until its referenced checks pass —
> *run, not inspected*. Checks are written **before** the matching code (test-first). Each has a stable
> ID (e.g. `SYNC3`, `GAP2`, `LEAK1`) so `PLAN.md` can reference it without ambiguity.
>
> **Live vs offline:** the default suite (`make test`) is **offline, deterministic, network-free, and
> needs no secret**. Checks marked **(live, gated)** require network; they are `@pytest.mark.skipif`-gated
> and **SKIPPED (not failed)** when network is absent.

---

## §0. Harness, environment & fixtures (`ENV*`)

| ID | Check | Method | Pass condition |
|---|---|---|---|
| `ENV1` | Fresh-venv install | `python -m venv .venv && pip install -r requirements.txt` | Exit 0; all pins resolve |
| `ENV2` | Every import is pinned | AST-walk `clob/`+`scripts/` for third-party imports; cross-check each against `requirements.txt` | No imported third-party module is unpinned (no `==` missing) |
| `ENV3` | One-command clean run | `make test` then `make print` from a fresh checkout (no `.env`, no network) | Suite green; the before/after print is produced; **no network call, no secret read** |
| `ENV4` | **Import-safety** | `python -c "import clob.config, clob.events, clob.book, clob.sync, clob.feed, clob.monitor, clob.render"` from an empty dir, no network | Exit 0; **zero** side effects (no client built, no connection, no capture read, no clock read); the live client singleton is `None`. The single most important environment check |

**Shared fixtures**
- `committed_snapshot` — the captured REST depth snapshot (`data/fixtures/<symbol>.snapshot.json`).
- `committed_diffs` — the recorded diff-depth events (`<symbol>.diffs.jsonl`), **including the crafted gap**.
- `capture_meta` — the provenance file (`<symbol>.capture.meta.json`), incl. the injected-gap index.
- `ReplayFeed` — the deterministic `Feed` over the committed capture; network-free; the default feed.
- `FakeFeed` — a programmable in-memory `Feed` (scripted snapshot + event list) for unit tests; can
  inject a gap / a stale event / a malformed frame on demand; **never networks**.
- `frozen_clock` — an injected deterministic clock so feed-lag/throughput metrics are reproducible.

---

## §1. Secrets & determinism (`SEC*`)

| ID | Check | Pass condition |
|---|---|---|
| `SEC1` | No secret in any tracked file | grep key/token/PEM/`*_API_KEY=`/`*_SECRET=` patterns over the git-true tracked set (`git ls-files`) → zero hits; `.env` gitignored; `.env.example` placeholders only. (Binance public data needs no secret — this is a standing guard) |
| `SEC2` | No live network on the deterministic path | the default `pytest` run + `make print` construct **no** WS/HTTP client and open **no** connection (monkeypatch/spy on the live client → asserted never called); only `ReplayFeed`/`FakeFeed` are used |

---

## §2. Wire parsing (`EVT*`)

| ID | Check | Pass condition |
|---|---|---|
| `EVT1` | Snapshot parse & validate | `data/fixtures/<symbol>.snapshot.json` parsed **by name** (`lastUpdateId`/`bids`/`asks` via the §9 wire constants); prices/qtys → `Decimal`; a missing/renamed field → a clean explicit error (e.g. `ValueError`), **not** a later `KeyError` |
| `EVT2` | Diff-depth event parse & validate | an event parsed by name (`e`/`E`/`s`/`U`/`u`/`b`/`a` via the §9 constants — the **only** key source); a malformed event → explicit error; the event type equals `EVENT_TYPE_DEPTH_UPDATE` |
| `EVT3` | Decimal exactness, never float | prices/quantities are `Decimal` end to end; `"4.0000000"` parses exactly; grep confirms no `float(...)` on a price/qty in the apply path; no float rounding error in a round-trip test |

---

## §3. Order book core (`BOOK*`)

Driven by `FakeFeed` / direct construction, fully offline.

| ID | Check | Pass condition |
|---|---|---|
| `BOOK1` | Insert / update a level | applying `(price, qty>0)` sets the **absolute** quantity at that price; a second update **replaces** (does not add to) the quantity |
| `BOOK2` | Remove on zero | applying `(price, 0)` removes the price level; removing a **non-existent** level is a no-op and does not error (Binance "normal") |
| `BOOK3` | Best bid / best ask | `best_bid` = highest bid price, `best_ask` = lowest ask price (O(log n) via positional index); both `None` on an empty side, no crash |
| `BOOK4` | Ordering & top-N depth | `top_n(N)` returns levels in correct price order (bids descending, asks ascending), ≤ N per side; aggregated by price level |
| `BOOK5` | Crossed-book detection | a constructed `best_bid >= best_ask` state is reported by `is_crossed()` as an anomaly — flagged, never silently accepted (feeds `MON2`) |

---

## §4. Synchronization (`SYNC*`) & gap recovery (`GAP*`) — the heart of the assignment

| ID | Check | Pass condition |
|---|---|---|
| `SYNC1` | Buffer-then-snapshot ordering | events are buffered before the snapshot is applied; the snapshot initializes the book to `lastUpdateId` (§3.1 steps 1–2) |
| `SYNC2` | Drop stale events | every buffered event with `u <= snapshot.lastUpdateId` is discarded; none is applied (§3.1 step 4) |
| `SYNC3` | First-event rule | the first applied event satisfies `U <= lastUpdateId+1` **and** `u >= lastUpdateId+1`; a snapshot too old (`lastUpdateId < first_buffered.U`) triggers a re-fetch (§3.1 steps 3, 5) |
| `SYNC4` | In-order apply & id tracking | events apply in order; local `lastUpdateId` advances to each event's `u`; the resulting book matches an independently-computed expected book over a clean (gapless) `FakeFeed` sequence |
| `GAP1` | Gap detection | when an event's `U != prev_event.u + 1`, a gap is **detected and flagged** (structured), never silently applied (§3.1 step 7) |
| `GAP2` | Resync on gap, bounded | on a detected gap the synchronizer re-initializes from a fresh snapshot and converges; the resync is bounded by `RESYNC_MAX_RETRIES` (with `RESYNC_BACKOFF_S`) and fails **loudly** if exhausted — never an infinite silent loop |
| `GAP3` | Deterministic gap fixture | replaying the **committed capture** (which contains the crafted gap at the meta-recorded index) triggers exactly the expected resync and converges to the **correct post-gap book** — computed, reproducible, identical across runs |

---

## §5. Feeds (`FEED*`)

| ID | Check | Pass condition |
|---|---|---|
| `FEED1` | `Feed` interface & swap | `ReplayFeed`, `BinanceFeed`, and `FakeFeed` all implement `Feed` (`snapshot()` + `events()`); `Synchronizer` depends **only** on the interface — swapping the impl needs no change in `sync.py`/`book.py` |
| `FEED2` | `ReplayFeed` deterministic | replays the committed capture identically every run; network-free; the default feed under `DEFAULT_FEED_MODE = "replay"` |
| `FEED3` | `BinanceFeed` lazy & gated | the WS/REST client is built on first use only (`_get_live_client()`); `ENV4` holds with `clob.feed` imported (singleton `None` at import); never used in the default suite |
| `FEED4` | One network egress | grep/AST: no WS/HTTP client is constructed or connection opened outside `clob/feed.py`; the live path is reachable only via `FEED_MODE_LIVE` / `make live` / `make capture` |

---

## §6. Monitoring & observability (`MON*`) — deliverable (c), the monitoring plan

| ID | Check | Pass condition |
|---|---|---|
| `MON1` | Metrics computed, not hardcoded | feed-lag (event-time → apply), resync count & rate, gap count, crossed-book count, throughput (events/s), book depth per side — each **computed** from real state; no metric is a literal in the code |
| `MON2` | Anomaly detection | desync (gap/resync), lag `> MAX_FEED_LAG_MS`, resync-storm `> MAX_RESYNC_PER_MIN`, and a crossed book each raise a **structured alarm** with the offending value |
| `MON3` | Structured logging | lifecycle events (snapshot-loaded / event-applied / gap-detected / resync / anomaly) are logged structured to stdout; no secret in a log line (standing rule) |
| `MON4` | Deterministic under the clock | with `frozen_clock` + the committed capture, every metric is reproducible across runs (lag/throughput do not depend on wall-clock; `EVT3`/`PRINT3` determinism family) |

---

## §7. Before/after print (`PRINT*`) & run (`RUN*`) — deliverable (d)

| ID | Check | Pass condition |
|---|---|---|
| `PRINT1` | Computed, not transcribed | the before/after print is rendered by `render.py` from `book.py` state; grep confirms **no** hardcoded order-book / Appendix-A literal in `scripts/print_book.py` (`LEAK1`/`LEAK2` cross-check) |
| `PRINT2` | Before & after, both sides | the print shows the book **before** a chosen update and **after** applying it, over the committed capture, `PRINT_DEPTH_LEVELS` per side, aligned, with `lastUpdateId` before/after and the applied event's `U`/`u` |
| `PRINT3` | Byte-identical repro | re-running `make print` yields **byte-identical** output (determinism; `ENV3` cross-check) |
| `RUN1` | One-command demo | `make replay` runs the synchronizer over the full capture (including the gap → resync) end-to-end with **no network**, converging to the correct book and printing a run summary; `make print` produces deliverable (d) |

---

## §8. Design document (`DOC*`) — deliverable (a)

| ID | Check | Pass condition |
|---|---|---|
| `DOC1` | Coverage | `docs/DESIGN.md` covers: architecture; the **data-structure decision** (RB-tree hint → `SortedDict`) with challenges & trade-offs; out-of-scope features & future improvements; **future scale** (multi-pair, multi-feed); **persistence & recovery**; **observability** — the assignment's stated design points (1a–1d, plus Additional Considerations 1–5) |
| `DOC2` | Numbers verified | every quantitative claim (complexities, capture size, level counts, metric values) is verified against the built code / committed capture — **not** asserted from a draft |
| `DOC3` | Binance procedure documented | the snapshot → diff → gap-recovery algorithm is narrated step-by-step and **matches `clob/sync.py`** (§3.1) |
| `DOC4` | Honest trade-offs | DS complexities are stated accurately (insert/update/remove O(log n); best-of-book O(log n) via positional index); the rejected alternatives (`bintrees` RB-tree; hashmap + top-of-book pointers) and *why-not* are recorded |

---

## §9. Anti-leakage (`LEAK*`) & packaging (`PKG*`) — highest-leverage correctness gate

| ID | Check | Method | Pass condition |
|---|---|---|---|
| `LEAK1` | No Appendix-A / sample values in the engine | grep the Appendix-A literals (`157`, `158`, `160`, `4.0000000`, `431.0000000`, `4.0000020`, `0.0024000`, `0.0026000`, `100.0000000`, `12.0000000`, `10.0000000`) across `clob/` + `scripts/` | Zero hits as engine logic or hardcoded expected output (the capture/tests/docs may reference for illustration, but engine/print code never hardcodes them) |
| `LEAK2` | No fabricated outputs | inspect `scripts/print_book.py` + tests for a string-literal book or a hand-written metric scored as a computed result | None; the print + metrics are produced by the engine over the capture (`PRINT1`/`MON1`) |
| `LEAK3` | No determinism leak | grep `clob/` (excluding `feed.py`'s live branch) for `time.time(`/`datetime.now(`/`random.` without `RANDOM_SEED`/a live socket; confirm the clock is injected | None on the deterministic path; replay is the default; time is injected |
| `LEAK4` | No secrets / OS-agnostic paths | grep keys/tokens (`SEC1`) + absolute paths (`/Users`, `C:\\`); confirm `pathlib` use | Zero secret hits; no hardcoded absolute path; `.env` gitignored |
| `PKG1` | Requirements pinned | every non-stdlib import in `requirements.txt` with `==` (`ENV2`) | All pinned |
| `PKG2` | Clean-checkout run | fresh venv → `pip install` → `make test` green → `make print` produces deliverable (d), no traceback (`ENV1`/`ENV3`) | Green from clean checkout |
| `PKG3` | `.gitignore` correctness | `.env`, `.venv`, raw/oversized live captures, recordings ignored; `.env.example` + the committed capture tracked | Correct |

---

## §10. Live validation (`LIVE*`) — **(live, gated; SKIPPED without network)**

| ID | Check | Pass condition |
|---|---|---|
| `LIVE1` | Live tracking | `make live` connects to real Binance public WS + REST, initializes the local book via the §3.1 procedure, and tracks it; best bid/ask are sane (`best_bid < best_ask`), book non-empty |
| `LIVE2` | Live gap recovery | a forced reconnect / induced gap triggers a resync; the local book re-converges and matches a fresh REST snapshot at a checkpoint (verified, not assumed) |
| `LIVE3` | Live ≡ replay code path | the live run uses the **same** `sync.py`/`book.py` as replay (no divergent logic); proven by the `FEED1` swap — only `clob/feed.py` differs |

---

## Check-to-stage map (sanity)

| Stage | Checks |
|---|---|
| 0 setup & spine | meta (this file set) |
| 1 env, config & committed capture | `ENV1`–`ENV4`, `SEC1`, `EVT1` (snapshot load), `PKG1`, `PKG3` |
| 2 order book core + wire parsing | `BOOK1`–`BOOK5`, `EVT1`–`EVT3` |
| 3 synchronizer + gap recovery | `SYNC1`–`SYNC4`, `GAP1`–`GAP3` |
| 4 feeds (replay + gated live) | `FEED1`–`FEED4`, `SEC2`, `ENV4` (full) |
| 5 monitoring & observability | `MON1`–`MON4` |
| 6 before/after print + replay demo | `PRINT1`–`PRINT3`, `RUN1` |
| 7 design document | `DOC1`–`DOC4` |
| 8 anti-leakage & packaging | `LEAK1`–`LEAK4`, `PKG1`–`PKG3` |
| 9 live validation (gated) | `LIVE1`–`LIVE3` |
