"""Rendering — format an `OrderBook` into an aligned depth table and a before/after print.

PURE and deterministic: given the same book it produces byte-identical text (QA `PRINT3`). It reads only
the book's public surface (`top_n`, `best_*`, `last_update_id`) — it computes nothing about the market and
hardcodes no values (QA `PRINT1`/`LEAK2`). Decimals are formatted to a fixed number of places so output is
stable across runs and platforms.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Iterable

from clob import config
from clob.book import OrderBook
from clob.events import DiffEvent, PriceLevel


def _fmt(value: Decimal, dp: int) -> str:
    return f"{value:.{dp}f}"


def _cell(level: PriceLevel | None, dp: int, price_w: int, qty_w: int) -> str:
    if level is None:
        return " " * (price_w + 1 + qty_w)
    return f"{_fmt(level.price, dp):>{price_w}} {_fmt(level.quantity, dp):>{qty_w}}"


def render_book(
    book: OrderBook,
    levels: int = config.PRINT_DEPTH_LEVELS,
    title: str = "ORDER BOOK",
    dp: int = config.PRICE_DISPLAY_DP,
) -> str:
    """Render the top ``levels`` of each side as a two-column (BIDS | ASKS) table."""
    bids, asks = book.top_n(levels)
    rows = max(len(bids), len(asks))
    price_w = len(_fmt(Decimal("0"), dp)) + 8   # room for realistic prices
    qty_w = price_w
    half = price_w + 1 + qty_w

    out = [
        f"=== {title} (symbol={config.SYMBOL}, lastUpdateId={book.last_update_id}) ===",
        f"{'BIDS':^{half}} | {'ASKS':^{half}}",
        f"{'price':>{price_w}} {'quantity':>{qty_w}} | {'price':>{price_w}} {'quantity':>{qty_w}}",
        f"{'-' * half}-+-{'-' * half}",
    ]
    for i in range(rows):
        bid = bids[i] if i < len(bids) else None
        ask = asks[i] if i < len(asks) else None
        out.append(f"{_cell(bid, dp, price_w, qty_w)} | {_cell(ask, dp, price_w, qty_w)}")
    if rows == 0:
        out.append("(empty book)")
    return "\n".join(out)


def render_event(event: DiffEvent, dp: int = config.PRICE_DISPLAY_DP) -> str:
    """Render the update event itself — its id range and the exact levels it sets."""

    def _levels(levels: Iterable[PriceLevel]) -> str:
        items = [f"({_fmt(l.price, dp)}, {_fmt(l.quantity, dp)})" for l in levels]
        return "[" + ", ".join(items) + "]" if items else "[]"

    return (
        f"UPDATE depthUpdate U={event.first_update_id} u={event.final_update_id}\n"
        f"  bids set: {_levels(event.bids)}\n"
        f"  asks set: {_levels(event.asks)}\n"
        f"  (quantity 0 means remove that price level)"
    )


def render_before_after(
    before: OrderBook,
    event: DiffEvent,
    after: OrderBook,
    levels: int = config.PRINT_DEPTH_LEVELS,
    dp: int = config.PRICE_DISPLAY_DP,
) -> str:
    """The deliverable (d) artifact: the book before an update, the update, and the book after."""
    return "\n\n".join([
        render_book(before, levels, "BEFORE UPDATE", dp),
        render_event(event, dp),
        render_book(after, levels, "AFTER UPDATE", dp),
    ])
