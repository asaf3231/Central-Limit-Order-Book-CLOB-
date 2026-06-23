# Binance CLOB — one-command entry points.
# Recipes use the venv interpreter by explicit path. NOTE: do not rely on a bare `python` — on this
# machine the interactive shell aliases `python` to a different interpreter; the venv binary is used
# directly here so `make` is unaffected (NOTES.md 2026-06-23, the python-alias gotcha).

VENV := .venv
PY   := $(VENV)/bin/python
PIP  := $(VENV)/bin/pip
export PYTHONPATH := .

.DEFAULT_GOAL := help

.PHONY: help install test env4 print replay capture clean

help:  ## list targets
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN{FS=":.*?## "}{printf "  %-10s %s\n", $$1, $$2}'

install:  ## create the venv (Python 3.11+) and install pinned deps
	python3 -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install -r requirements.txt

test:  ## the deterministic offline suite (network-free, no secret) — the "Restart & Run All" gate
	$(PY) -m pytest -q

print:  ## deliverable (d): the before/after order-book print over the committed capture (network-free)
	$(PY) scripts/print_book.py

replay:  ## one-command demo: replay the capture through the synchronizer (gap recovery + summary)
	$(PY) scripts/replay.py

env4:  ## import-safety check: import the package from an empty dir with zero side effects (QA ENV4)
	@cd /tmp && PYTHONPATH=$(CURDIR) $(CURDIR)/$(PY) -c "import clob.config, clob.events; print('ENV4 ok: import-safe, no side effects')"

capture:  ## GATED live capture — record a fresh Binance fixture (network; run by hand only)
	$(PY) scripts/capture_fixture.py

clean:  ## remove caches (keeps the committed capture and the venv)
	find . -type d -name __pycache__ -prune -exec rm -rf {} + ; rm -rf .pytest_cache
