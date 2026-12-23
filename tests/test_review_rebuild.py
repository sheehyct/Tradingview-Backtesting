"""The review rebuild (analysis/momentum/review): the line, the alert and the three-slot account."""

import numpy as np
import pytest

from analysis.momentum.review import rb_account as ra
from analysis.momentum.review import rb_core as rc

M = rc.MIN


def _grid(bars: int = 23):
    """Quiet minutes at 100 with a 0.2 range: the floor (0.75%) sets the line at 99.25."""
    n = bars * rc.BAR
    return {
        "o": np.full(n, 100.0),
        "h": np.full(n, 100.1),
        "l": np.full(n, 99.9),
        "c": np.full(n, 100.0),
    }


def test_the_line_of_a_bar_reads_closed_bars_only():
    g = _grid()
    before = rc.lines(rc.bars15(g))
    for k in "ohlc":
        g[k][21 * rc.BAR :] *= 1.5  # every price from bar 21 on
    after = rc.lines(rc.bars15(g))
    assert before["dn"][21] == pytest.approx(99.25)
    for key in before:
        np.testing.assert_array_equal(before[key][:22], after[key][:22])
    assert before["dn"][22] != after["dn"][22]


def test_the_alert_is_the_first_minute_through_the_line_and_is_filled_at_the_line():
    g = _grid()
    m = 21 * rc.BAR + 4
    g["l"][m] = 99.0
    g["l"][m + 2] = 98.0  # a later, deeper minute of the same bar is not a second alert
    f, _ = rc.coin_alerts("XUSDT", g, 0)
    d = f[f["side"] == "down"]
    assert len(d) == 1 and d["t"].iloc[0] == m * M and d["k"].iloc[0] == 21 * rc.BAR * M
    assert d["entry"].iloc[0] == pytest.approx(99.25)
    assert d["ret10"].iloc[0] == pytest.approx((100 / 99.25 - 1) * 100 - rc.COST)
    assert d["late"].iloc[0] == pytest.approx(-rc.COST)  # bought at that minute's close of 100


def test_a_bar_that_opens_beyond_the_line_is_filled_at_its_open():
    g = _grid()
    m = 21 * rc.BAR
    g["o"][m], g["l"][m] = 99.0, 98.9
    f, _ = rc.coin_alerts("XUSDT", g, 0)
    d = f[f["side"] == "down"]
    assert bool(d["beyond"].iloc[0]) and d["entry"].iloc[0] == pytest.approx(99.0)


def _run(rows, **kw):
    """rows: (alert minute, coin, result %, worst mark %)."""
    t = np.array([r[0] * M for r in rows])
    sym = np.array([r[1] for r in rows])
    ret = np.array([r[2] for r in rows], float)
    worst = np.array([[r[3]] * (rc.HOLD + 1) for r in rows], float)
    kw.setdefault("rank", np.arange(len(rows), dtype=float))
    return ra.simulate(t=t, symbol=sym, ret=ret, worst=worst, **kw)


def test_three_slots_and_a_slot_is_free_from_the_eleventh_minute():
    rows = [(100, c, 1.0, 0.0) for c in "ABCD"] + [(110, "E", 1.0, 0.0), (111, "F", 1.0, 0.0)]
    x = _run(rows)
    assert list(x["taken"]) == [0, 1, 2, 5] and x["skipped_full"] == 2
    assert x["ret_pct"] == pytest.approx(4 * 0.10 * 1.0)


def test_coins_of_one_minute_are_taken_in_the_order_given():
    rows = [(100, c, r, 0.0) for c, r in zip("ABCD", (1.0, 2.0, 3.0, -9.0))]
    assert list(_run(rows, rank=np.array([3.0, 2.0, 1.0, 0.0]))["taken"]) == [3, 2, 1]


def test_ten_percent_of_the_current_balance_when_compounding():
    rows = [(100, "A", 10.0, 0.0), (200, "B", 10.0, 0.0)]
    assert _run(rows)["ret_pct"] == pytest.approx(2.0)
    assert _run(rows, compound=True)["ret_pct"] == pytest.approx(1.0 + 1.01)


def test_the_loss_switch_stops_new_buys_for_its_hours_after_a_losing_close():
    day = 24 * 60
    rows = [(100, "A", -3.0, -3.0), (111, "B", 1.0, 0.0), (111 + day, "C", 1.0, 0.0)]
    assert list(_run(rows, loss=3.0)["taken"]) == [0, 2]
    assert list(_run(rows, loss=3.1)["taken"]) == [0, 1, 2]
    assert _run(rows, loss=3.0)["skipped_pause"] == 1


def test_the_switch_does_not_see_a_loss_it_did_not_take_unless_told_to_watch_every_alert():
    wave = [(100, c, r, 0.0) for c, r in zip("ABCD", (-0.5, -2.8, -2.6, -4.9))]
    rows = wave + [(120, "E", 1.0, 0.0)]
    assert list(_run(rows, loss=3.0)["taken"]) == [0, 1, 2, 4]
    assert list(_run(rows, loss=3.0, watch_all=True)["taken"]) == [0, 1, 2]


def test_the_drawdown_counts_open_trades_at_their_worst_mark_together():
    rows = [(100, c, 0.0, -5.0) for c in "ABC"]
    assert _run(rows)["dd_peak"] == pytest.approx(3 * 0.10 * 5.0)


def test_one_trade_a_coin_when_asked():
    rows = [(100, "A", 1.0, 0.0), (105, "A", 1.0, 0.0), (105, "B", 1.0, 0.0)]
    assert list(_run(rows, one_per_coin=True)["taken"]) == [0, 2]
    assert list(_run(rows)["taken"]) == [0, 1, 2]


# ---- the model add-on (rb_model_live, rb_model_history)


def test_the_line_against_a_prior_low_is_into_under_or_through():
    from analysis.momentum.review import rb_model_live as ml

    # a down alert, normal range 0.5%: within 0.5% of the low is "into"
    assert ml.state(100.3, 100.0, 0.5, down=True) == "into"
    assert ml.state(99.8, 100.0, 0.5, down=True) == "into"
    assert ml.state(101.0, 100.0, 0.5, down=True) == "under"  # the low is still ahead
    assert ml.state(99.0, 100.0, 0.5, down=True) == "through"  # already below it
    assert ml.state(101.0, 100.0, 0.5, down=False) == "through"  # an up alert above the high
    assert ml.state(99.0, float("nan"), 0.5, down=True) == "unknown"


def test_a_rule_is_summed_by_alert_and_by_moment():
    from analysis.momentum.review import rb_model_live as ml

    val = np.array([1.0, 1.0, 1.0, -3.0, np.nan])
    moment = np.array(["a", "a", "a", "b", "b"])
    got = ml.summary("x", np.ones(5, bool), val, moment)
    assert got["alerts"] == 4 and got["moments"] == 2
    assert got["avg_pct"] == 0.0 and got["avg_of_moments_pct"] == -1.0
    assert got["moments_up"] == 1 and got["in_profit"] == 3


def test_the_gap_between_two_rules_is_redrawn_by_whole_days():
    from analysis.momentum.review import rb_model_history as mh

    rng = np.random.default_rng(1)
    day = np.repeat(np.arange(200), 10).astype(str)
    val = rng.normal(0, 1, 2000)
    a = np.arange(2000) % 2 == 0
    val[a] += 0.5
    point, lo, hi = mh.paired(a, np.ones(2000, bool), val, day)
    assert lo < point < hi and lo > 0  # half the rows are 0.5 better: the gap to all rows is +0.25
    assert point == pytest.approx(0.25, abs=0.1)
