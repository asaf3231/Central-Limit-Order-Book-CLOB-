"""Binance Central Limit Order Book (CLOB) — a local order book that mirrors a Binance spot pair in
real time: initialize from a REST depth snapshot, apply the diff-depth stream, and recover from gaps.

Import-safe by contract (CLAUDE.md §3.4): importing this package or any submodule constructs no client,
opens no connection, and reads no file or clock. Submodules are imported explicitly by callers
(e.g. ``from clob import config``); this ``__init__`` deliberately imports nothing eagerly.
"""
