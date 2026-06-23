"""EVT1 (Stage 1 scope): the committed REST snapshot loads, validates, and is Decimal-exact.
Comprehensive diff-event parsing (EVT2) and the full EVT3 exactness matrix arrive with Stage 2."""

from __future__ import annotations

from decimal import Decimal

import pytest

from clob import events


def test_load_committed_snapshot(snapshot_path):
    snap = events.load_snapshot(snapshot_path)
    assert isinstance(snap.last_update_id, int)
    assert snap.last_update_id > 0
    assert snap.bids and snap.asks
    # Every level is an exact Decimal, never a float (QA `EVT3`).
    for level in (*snap.bids, *snap.asks):
        assert isinstance(level.price, Decimal)
        assert isinstance(level.quantity, Decimal)
        assert not isinstance(level.price, float)


def test_resync_snapshot_is_newer_than_initial(snapshot_path, resync_snapshot_path):
    s0 = events.load_snapshot(snapshot_path)
    s1 = events.load_snapshot(resync_snapshot_path)
    # S1 is the resync target — it must be at least as new as S0 (CLAUDE.md §4).
    assert s1.last_update_id >= s0.last_update_id


def test_snapshot_decimal_is_exact():
    snap = events.parse_snapshot(
        {"lastUpdateId": 1, "bids": [["0.10000000", "0.20000000"]], "asks": [["0.30000000", "0.00000001"]]}
    )
    # The classic float trap: 0.1 + 0.2 != 0.3 in binary float, but is exact in Decimal.
    assert snap.bids[0].price + snap.bids[0].quantity == Decimal("0.30000000")
    assert snap.bids[0].price + snap.bids[0].quantity == snap.asks[0].price
    assert snap.asks[0].quantity == Decimal("0.00000001")


def test_missing_field_is_value_error_not_keyerror():
    with pytest.raises(ValueError):
        events.parse_snapshot({"bids": [], "asks": []})  # missing lastUpdateId
    with pytest.raises(ValueError):
        events.parse_snapshot({"lastUpdateId": 1, "asks": []})  # missing bids


def test_malformed_level_is_value_error():
    with pytest.raises(ValueError):
        events.parse_snapshot({"lastUpdateId": 1, "bids": [["4.0"]], "asks": []})  # short pair


# --- diff-depth event parsing (EVT2 / EVT3) ---

def _raw_event(**overrides):
    obj = {"e": "depthUpdate", "E": 1672515782136, "s": "BTCUSDT", "U": 158, "u": 160,
           "b": [["0.10000000", "10.0"]], "a": [["0.30000000", "100.0"]]}
    obj.update(overrides)
    return obj


def test_parse_event_fields_and_types():  # EVT2
    ev = events.parse_event(_raw_event())
    assert ev.event_type == "depthUpdate"
    assert (ev.first_update_id, ev.final_update_id) == (158, 160)
    assert ev.symbol == "BTCUSDT"
    assert isinstance(ev.event_time, int)
    assert ev.bids[0].price == Decimal("0.10000000")


def test_parse_event_decimal_exact():  # EVT3
    ev = events.parse_event(_raw_event(b=[["0.10000000", "0.20000000"]], a=[["0.30000000", "1"]]))
    assert ev.bids[0].price + ev.bids[0].quantity == ev.asks[0].price  # 0.1 + 0.2 == 0.3 exactly
    assert not isinstance(ev.bids[0].price, float)


def test_parse_event_missing_field_is_value_error():  # EVT2
    raw = _raw_event()
    del raw["u"]
    with pytest.raises(ValueError):
        events.parse_event(raw)


def test_parse_event_rejects_wrong_type():  # EVT2
    with pytest.raises(ValueError):
        events.parse_event(_raw_event(e="trade"))


def test_load_committed_diffs_and_contiguity(diffs_path, capture_meta):  # EVT1/EVT2 + fixture cross-check
    diffs = events.load_diffs(diffs_path)
    assert len(diffs) == capture_meta["event_count"]
    # The committed capture is pristine and contiguous: each U == previous u + 1 (CLAUDE.md §4).
    for prev, cur in zip(diffs, diffs[1:]):
        assert cur.first_update_id == prev.final_update_id + 1
    assert diffs[0].first_update_id == capture_meta["first_update_id_U"]
    assert diffs[-1].final_update_id == capture_meta["final_update_id_u"]
