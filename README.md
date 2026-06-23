# Binance Central Limit Order Book (CLOB)

A local **Central Limit Order Book** that mirrors a Binance spot trading pair in real time: it
initializes from a REST depth snapshot, applies the diff-depth WebSocket stream, and **recovers
correctly from gaps** using Binance's documented synchronization procedure.

The default run is **deterministic and network-free** — it replays a small, committed capture of real
Binance data, so every run produces byte-identical results. A **live mode** against real Binance is a
separate, explicitly-gated command.

> **Status:** under construction — Stage 1 (environment, config & the committed capture) complete. The
> order book, synchronizer, monitoring, before/after print, and design document land in Stages 2–7
> (see `PLAN.md`).

## Requirements
- **Python 3.11 or higher** (developed and verified on 3.13.2).
- No API key, no secret — Binance **public** market data needs neither.

> ⚠️ On some machines the interactive shell aliases `python` to a different interpreter. Use `python3`
> for the manual steps below, or just use `make` (its recipes call the venv binary directly).

## Run from a clean checkout
```bash
python3 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements.txt

make test          # the deterministic offline suite — the "Restart & Run All" gate (network-free)
# make print       # the before/after order-book print over the committed capture (lands in Stage 6)
```
Both `make test` and `make print` are network-free and require no secret.

## Gated live mode (opt-in, touches the network)
```bash
make capture       # re-record a fresh Binance fixture into data/fixtures/ (real WS + REST)
# make live        # track the real Binance book in real time (lands in Stage 9)
```

## Layout
```
clob/        the package — config, wire parsing, the order book, the synchronizer, feeds, monitoring, render
data/fixtures/  the committed capture (real Binance data): S0 + S1 snapshots, the diff stream, provenance meta
scripts/     thin CLIs — print_book, replay (Stage 6), capture_fixture (here), live (Stage 9)
tests/       the deterministic offline suite
docs/        DESIGN.md — the design document (Stage 7)
```
The project spine — `CLAUDE.md` (rules), `PLAN.md` (stages), `QA_checklist.md` (the testing & monitoring
plan), `NOTES.md` (decisions) — governs how the work is built and verified.
