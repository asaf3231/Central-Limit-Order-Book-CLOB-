"""Deliverable (d): print the order book BEFORE and AFTER a single update — `make print`.

Deterministic and network-free: the books are **computed** by applying real captured events to the real
S0 snapshot, so the same capture yields byte-identical output (QA `PRINT3`). Nothing is transcribed and
no Appendix-A / sample value is hardcoded (QA `PRINT1`/`LEAK2`). The update shown is chosen
deterministically as the first applicable event (after a little history) that touches the visible top-N
window, so the before→after change is actually visible.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from clob import config, render
from clob.book import OrderBook
from clob.events import DiffEvent, load_diffs, load_snapshot

_REPO_ROOT = Path(__file__).resolve().parents[1]
_FIXTURES_DIR = _REPO_ROOT / "data" / "fixtures"
MIN_HISTORY = 10   # apply at least this many events before choosing the demo update


def _affects_window(event: DiffEvent, book: OrderBook, levels: int) -> bool:
    """True if the event sets a price that would appear in the visible top-``levels`` of either side."""
    bids, asks = book.top_n(levels)
    if event.bids and (len(bids) < levels or any(l.price >= bids[-1].price for l in event.bids)):
        return True
    if event.asks and (len(asks) < levels or any(l.price <= asks[-1].price for l in event.asks)):
        return True
    return False


def build_before_after(
    symbol: str = config.SYMBOL,
    fixtures_dir: Path = _FIXTURES_DIR,
    levels: int = config.PRINT_DEPTH_LEVELS,
) -> str:
    sym = config.validate_symbol(symbol).lower()
    meta = json.loads((fixtures_dir / f"{sym}.capture.meta.json").read_text())
    s0 = load_snapshot(fixtures_dir / f"{sym}.snapshot.json")
    diffs = load_diffs(fixtures_dir / f"{sym}.diffs.jsonl")
    applicable = diffs[meta["first_applicable_index"]:]

    book = OrderBook()
    book.apply_snapshot(s0)
    chosen_index = None
    for i, event in enumerate(applicable):
        if i >= MIN_HISTORY and _affects_window(event, book, levels):
            chosen_index = i
            break
        book.apply_event(event)
    if chosen_index is None:                       # fallback: use the final event
        chosen_index = len(applicable) - 1
        for event in applicable[:chosen_index]:
            book.apply_event(event)

    update = applicable[chosen_index]
    before_text = render.render_book(book, levels, "BEFORE UPDATE")
    book.apply_event(update)
    after_text = render.render_book(book, levels, "AFTER UPDATE")
    return "\n\n".join([before_text, render.render_event(update), after_text])


def main() -> None:
    parser = argparse.ArgumentParser(description="Print the order book before and after an update.")
    parser.add_argument("--symbol", default=config.SYMBOL)
    parser.add_argument("--levels", type=int, default=config.PRINT_DEPTH_LEVELS)
    args = parser.parse_args()
    print(build_before_after(args.symbol, levels=args.levels))


if __name__ == "__main__":
    main()
