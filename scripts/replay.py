"""One-command demo (`make replay`): replay the committed capture through the synchronizer + monitor.

By default it **synthesizes the disclosed gap** (from the capture meta) to demonstrate gap recovery —
the local book detects the gap, resyncs to the second snapshot, and converges. ``--clean`` replays the
contiguous stream (no gap). Network-free and deterministic in its structural summary.

Feed-lag is a *live* signal (it compares apply-time to the event's own timestamp); over historical
replay data it is not meaningful, so its alarm is suppressed here — gap / resync / crossed-book anomalies
remain active.
"""

from __future__ import annotations

import argparse
import logging

from clob import config, render
from clob.feed import ReplayFeed
from clob.monitor import Monitor
from clob.sync import Synchronizer

_LAG_ALARM_DISABLED = 10 ** 15   # feed-lag is live-only; don't alarm on historical replay


def run_replay(synthesize_gap: bool = True, levels: int = config.PRINT_DEPTH_LEVELS) -> str:
    feed = ReplayFeed.from_fixtures(synthesize_gap=synthesize_gap)
    monitor = Monitor(max_feed_lag_ms=_LAG_ALARM_DISABLED)
    book = Synchronizer(feed, observer=monitor).run()
    m = monitor.metrics(book)
    lines = [
        render.render_book(book, levels, "FINAL BOOK"),
        "",
        "RUN SUMMARY",
        f"  applied={m.applied} dropped_stale={m.dropped_stale} gaps={m.gaps} resyncs={m.resyncs}",
        f"  best_bid={m.best_bid} best_ask={m.best_ask} spread={m.spread} crossed={m.crossed}",
        f"  bid_levels={m.bid_levels} ask_levels={m.ask_levels} anomalies={m.anomaly_count}",
    ]
    if m.gaps:
        lines.append(f"  -> recovered from {m.gaps} gap(s) via {m.resyncs} resync(s)")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Replay the committed capture through the synchronizer.")
    parser.add_argument("--clean", action="store_true", help="replay without synthesizing the gap")
    parser.add_argument("--levels", type=int, default=config.PRINT_DEPTH_LEVELS)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    print(run_replay(synthesize_gap=not args.clean, levels=args.levels))


if __name__ == "__main__":
    main()
