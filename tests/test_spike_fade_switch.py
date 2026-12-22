"""TVB-56 the minute-by-minute account: exits, the stop, the switches, the floor, the ladder."""

import numpy as np
import pytest

from analysis.momentum import spike_fade_switch as sw


def _trades(*rows):
    """rows: (minute, side, result at the end, worst point); the path sits at the result all the way."""
    minute = np.array([r[0] for r in rows])
    mark = np.array([[r[2]] * 11 for r in rows], float)
    against = np.array([[r[3]] * 11 for r in rows], float)
    return (minute, np.array([r[1] for r in rows], float), against, mark), np.arange(len(rows))


def _run(rows, **kw):
    trades, order = _trades(*rows)
    return sw.play(trades, order, 0, **{"frac": 0.1, "cost": 0.0, **kw})


def test_a_trade_is_closed_ten_minutes_later_and_a_fourth_finds_no_slot():
    x = _run([(100, -1, 0.02, 0.0)] * 4)
    assert len(x["log"]) == 3 and x["log"][0][1] == 110
    assert x["eq"] == pytest.approx(10_000 * (1 + 3 * 0.1 * 0.02))


def test_the_stop_fills_at_the_worse_of_a_point_past_it_and_the_close():
    assert _run([(100, -1, -0.05, 0.10)], stop=10.0)["log"][0][2] == pytest.approx(-0.11)
    assert _run([(100, -1, -0.30, 0.35)], stop=10.0)["log"][0][2] == pytest.approx(-0.30)
    assert _run([(100, -1, -0.05, 0.09)], stop=10.0)["log"][0][2] == pytest.approx(-0.05)


def test_the_loss_switch_blocks_new_trades_for_its_hours_only():
    late = 110 + 24 * 60
    rows = [(100, -1, -0.03, 0.0), (111, -1, 0.01, 0.0), (late, -1, 0.01, 0.0)]
    assert [v[0] for v in _run(rows, loss=(3.0, 24))["log"]] == [0, 2]
    assert [v[0] for v in _run(rows, loss=(3.1, 24))["log"]] == [0, 1, 2]


def test_the_crowd_switch_counts_alerts_it_does_not_trade_and_only_the_same_way():
    rows = [(100, 1, 0, 0), (101, 1, 0, 0), (102, -1, 0.01, 0), (103, 1, 0, 0), (104, -1, 0.01, 0)]
    pick = np.array([False, False, True, False, True])
    assert [v[0] for v in _run(rows, crowd=(3, 24), pick=pick)["log"]] == [2]
    assert [v[0] for v in _run(rows, crowd=(4, 24), pick=pick)["log"]] == [2, 4]


def test_the_account_switch_closes_everything():
    x = _run([(100, -1, 0.0, 0.10), (100, -1, 0.0, 0.11), (105, -1, 0.0, 0.0)], account=(2.0, 24))
    assert [v[2] for v in sorted(x["log"])] == pytest.approx([-0.10, -0.11])


def test_the_floor_counts_open_trades_and_a_passed_level_starts_over():
    kw = {"frac": None, "mult": 4.0}
    assert _run([(100, -1, 0.10, 0.25)], levels=(0.05,), **kw)["out"] == "failed"
    x = _run([(100, -1, 0.30, 0.0), (200, -1, 0.30, 0.0)], levels=(0.05, 0.05), **kw)
    assert x["out"] == "passed" and len(x["passed"]) == 2
    x = _run([(100, -1, 0.0, 0.0), (5000, -1, 0.3, 0.0)], levels=(0.05,), days=1, **kw)
    assert x["out"] == "failed"
