"""Single source of truth for every named constant, the Binance wire-field literals, and the
Decimal context.

Responsibility (one, and only one): hold magic values so no other module hardcodes them. This module
is PURE — importing it constructs no client, opens no connection, reads no file or clock, and writes
nothing (import-safety contract, CLAUDE.md §3.4 / QA `ENV4`). The lazy live network client lives in
`clob.feed` (the sole network egress), never here.

Any change to a constant or a wire literal must be made here and in the QA check that asserts it,
together (CLAUDE.md §0 / §9).
"""

from __future__ import annotations

import decimal
import re

# --- market / feed identity ---
SYMBOL = "BTCUSDT"                     # the tracked spot pair (most-liquid default; a config value, not graded)
REST_BASE_URL = "https://api.binance.com"
WS_BASE_URL = "wss://stream.binance.com:9443/ws"
DEPTH_SNAPSHOT_PATH = "/api/v3/depth"
DEPTH_SNAPSHOT_LIMIT = 5000           # Binance max; keeps the snapshot fresh enough for the first-event rule
DIFF_DEPTH_STREAM = "@depth"          # 1000 ms cadence (use "@depth@100ms" for faster updates)
DIFF_DEPTH_INTERVAL_MS = 1000

# --- precision (exactness, never float) ---
DECIMAL_PRECISION = 28                # decimal context precision for price/qty arithmetic
# A reusable, explicit context for arithmetic over prices/quantities. Parsing a Decimal from a string is
# always exact and context-independent; this context governs sums/aggregations (e.g. depth totals).
DECIMAL_CONTEXT = decimal.Context(prec=DECIMAL_PRECISION)

# --- synchronization / gap recovery (the CLAUDE.md §3.1 contract) ---
RESYNC_MAX_RETRIES = 5                # bounded snapshot re-fetches before failing loudly
RESYNC_BACKOFF_S = 1.0               # backoff between snapshot re-fetches

# --- depth / rendering (the before/after print) ---
PRINT_DEPTH_LEVELS = 10               # levels per side shown in the print
PRICE_DISPLAY_DP = 8                  # decimal places shown (Binance uses up to 8)

# --- monitoring thresholds ---
MAX_FEED_LAG_MS = 5000                # event-time -> local-apply lag alarm threshold
MAX_RESYNC_PER_MIN = 3                # resync-storm alarm threshold
# A crossed book (best_bid >= best_ask) is ALWAYS an anomaly -> no tolerance constant.

# --- feed modes / determinism ---
DEFAULT_FEED_MODE = "replay"          # deterministic, network-free (the committed capture)
FEED_MODE_LIVE = "live"               # gated; real Binance WS+REST; opt-in only
RANDOM_SEED = 42                      # determinism seed for any stochastic offline component

# --- Binance wire-field literals (the external contract — the ONLY source of these keys) ---
# Diff-depth event (Diff. Depth Stream)
WIRE_EVENT_TYPE = "e"                 # "depthUpdate"
WIRE_EVENT_TIME = "E"                 # event time (ms)
WIRE_SYMBOL = "s"                     # symbol
WIRE_FIRST_UPDATE_ID = "U"            # first update id in the event
WIRE_FINAL_UPDATE_ID = "u"            # final update id in the event
WIRE_BIDS = "b"                       # bids to update
WIRE_ASKS = "a"                       # asks to update
# REST depth snapshot
WIRE_LAST_UPDATE_ID = "lastUpdateId"  # snapshot's last update id
WIRE_SNAPSHOT_BIDS = "bids"           # snapshot bids
WIRE_SNAPSHOT_ASKS = "asks"           # snapshot asks
# expected `e` value
EVENT_TYPE_DEPTH_UPDATE = "depthUpdate"


_SYMBOL_RE = re.compile(r"^[A-Za-z0-9]{1,20}$")


def validate_symbol(symbol: str) -> str:
    """Reject anything but 1-20 alphanumerics before it reaches a URL or a file path.

    A symbol flows into both the live request URL and the committed-capture filename, so an unvalidated
    value could alter a request or path-traverse when loading a fixture (e.g. ``../``). This is the single
    chokepoint that prevents both (security hardening, Stage 8).
    """
    if not _SYMBOL_RE.match(symbol):
        raise ValueError(f"invalid symbol {symbol!r}: expected 1-20 alphanumeric characters")
    return symbol


def diff_stream_url(symbol: str = SYMBOL, stream: str = DIFF_DEPTH_STREAM) -> str:
    """Build the diff-depth WS URL for a symbol. Pure string construction — opens no connection."""
    return f"{WS_BASE_URL}/{validate_symbol(symbol).lower()}{stream}"


def depth_snapshot_url(symbol: str = SYMBOL, limit: int = DEPTH_SNAPSHOT_LIMIT) -> str:
    """Build the REST depth-snapshot URL for a symbol. Pure string construction — makes no request."""
    return f"{REST_BASE_URL}{DEPTH_SNAPSHOT_PATH}?symbol={validate_symbol(symbol)}&limit={limit}"
