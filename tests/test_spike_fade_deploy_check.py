"""The live-rules replay on hand-made paths (not market data): slots, same coin, pause, floor, target."""

import numpy as np

from analysis.momentum import spike_fade_amended_switch as am
from analysis.momentum import spike_fade_deploy_check as dc


def book(rows):
    """rows: (minute, coin, result at the close, worst point against)."""
    m, c, r, a = (np.array(x) for x in zip(*rows, strict=True))
    n = len(rows)
    mark = np.zeros((n, 11))
    mark[:, 10] = r
    return {"minute": m, "coin": c, "mark": mark, "against": np.repeat(a[:, None], 11, axis=1)}


def go(rows, **kw):
    d = book(rows)
    return dc.run(d, np.arange(len(rows)), **kw)


def test_size_is_twice_the_room_and_costs_come_off():
    x = go([(0, 0, 0.01, 0.0)])
    assert np.isclose(x["pnl"], 1000 * (0.01 - dc.COST))


def test_three_slots_and_one_trade_a_coin():
    rows = [(0, 0, 0.01, 0.0), (1, 0, 0.01, 0.0), (2, 1, 0.01, 0.0), (3, 2, 0.01, 0.0), (4, 3, 0.01, 0.0)]  # fmt: skip
    x = go(rows)
    assert [j for j, _ in x["took"]] == [0, 2, 3] and x["refused"] == 1
    assert [j for j, _ in go(rows, one_a_coin=False)["took"]] == [0, 1, 2]


def test_a_three_percent_loss_stops_new_trades_for_a_day():
    rows = [(0, 0, -0.03, 0.03), (5, 1, 0.01, 0.0), (600, 2, 0.01, 0.0), (10 + 1440, 3, 0.01, 0.0)]
    assert [j for j, _ in go(rows, loss=0.03)["took"]] == [0, 1, 3]
    assert len(go(rows)["took"]) == 4


def test_the_floor_counts_open_trades_and_starts_a_new_account():
    rows = [(0, 0, 0.0, 0.2), (1, 1, 0.0, 0.2), (2, 2, 0.0, 0.2), (100, 3, 0.01, 0.0)]
    x = go(rows, loss=0.03)
    assert x["ends"] == ["failed"] and [j for j, _ in x["took"]] == [0, 1, 2]
    assert go(rows)["ends"] == ["failed"] and len(go(rows)["took"]) == 4


def test_target_ends_the_account_as_passed():
    x = go([(0, 0, 1.1, 0.0), (100, 1, 0.01, 0.0)])
    assert x["ends"] == ["passed"] and np.isclose(x["took"][1][1], 0.01 - dc.COST)


def test_a_skipped_drop_that_went_bad_stops_new_trades_and_restarts_the_day():
    full = [(0, 0, 0.01, 0.0), (0, 1, 0.01, 0.0), (0, 2, 0.01, 0.0)]
    rows = [*full, (1, 3, -0.05, 0.05), (600, 4, -0.05, 0.05), (1500, 5, 0.01, 0.0), (610 + 1440, 6, 0.01, 0.0)]  # fmt: skip
    d = book(rows)
    x = dc.run(d, np.arange(len(rows)), watch=dc.bad(d, 0.03))
    assert list(dc.bad(d, 0.03)) == [11, 610]
    assert [j for j, _ in x["took"]] == [0, 1, 2, 6]
    assert [j for j, _ in go(rows, loss=0.03)["took"]] == [0, 1, 2, 4, 6]


def test_a_run_does_not_know_readings_from_before_it_started():
    rows = [(0, 0, -0.05, 0.05), (100, 1, 0.01, 0.0)]
    d = book(rows)
    x = dc.run(d, np.array([1]), watch=dc.bad(d, 0.03))
    assert [j for j, _ in x["took"]] == [1]


def test_the_reading_is_middle_to_middle_less_the_round_trip():
    assert np.isclose(am.reading(100.0, 97.0), -3.045)
