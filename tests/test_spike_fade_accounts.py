"""TVB-53 the account replay: sizes, slots, drawdown and the prop test, on trades worked by hand."""

import numpy as np
import pandas as pd
import pytest

from analysis.momentum import spike_fade_accounts as sa

MIN = 60_000


def test_fraction_size_compounds_and_drawdown_is_from_the_peak():
    # +10% then -10% on half the account: 10,000 -> 10,500 -> 9,975
    out = sa.account([(0, 0.10, 0.0), (20 * MIN, -0.10, 0.12)], frac=0.5)
    assert out["final"] == pytest.approx(9_975)
    assert out["dd_closed"] == pytest.approx(1 - 9_975 / 10_500)
    # the open trade at its worst: 5,250 x 12% = 630 under a 10,500 peak
    assert out["dd_marked"] == pytest.approx(630 / 10_500)


def test_a_fourth_trade_waits_for_a_slot_and_a_slot_frees_after_eleven_minutes():
    same = [(0, 0.01, 0.0)] * 4
    assert sa.account(same, frac=0.1)["taken"] == 3
    assert sa.account([*same, (10 * MIN, 0.01, 0.0)], frac=0.1)["taken"] == 3
    assert sa.account([*same, (11 * MIN, 0.01, 0.0)], frac=0.1)["taken"] == 4


def test_buying_power_stops_a_trade_past_twice_the_account():
    assert sa.account([(0, 0.0, 0.0)] * 3, frac=0.8)["taken"] == 2


def test_room_size_floor_counts_open_trades_and_target_counts_closed_ones():
    # 4 x $500 = $2,000 a trade; 25% against it is exactly the $500 of room
    failed = sa.account([(0, 0.5, 0.25)], mult=4.0, floor=sa.FLOOR, target=sa.TARGET)
    assert failed["outcome"] == "failed"
    passed = sa.account([(0, 0.5, 0.24)], mult=4.0, floor=sa.FLOOR, target=sa.TARGET)
    assert (passed["outcome"], passed["final"]) == ("passed", 11_000)


def test_order_inside_a_minute_changes_and_order_between_minutes_does_not():
    t = np.array([0, 0, 0, MIN, MIN])
    book = [(t, np.arange(5) / 100, np.array([0.1, 0.3, 0.2, 0.0, 0.5]))]
    stored = sa.sequence(book, np.array([0]), None)
    worst = sa.sequence(book, np.array([0]), None, worst_first=True)
    drawn = [sa.sequence(book, np.array([0]), np.random.default_rng(s)) for s in range(10)]
    assert [x[1] for x in stored] == [0.0, 0.01, 0.02, 0.03, 0.04]
    assert [x[2] for x in worst] == [0.3, 0.2, 0.1, 0.5, 0.0]
    assert all([x[0] for x in d] == t.tolist() for d in drawn)
    assert len({tuple(x[1] for x in d) for d in drawn}) > 1


def test_slot_split_separates_trades_that_found_a_slot():
    # three at once fill the slots, two a minute later do not; the last comes alone on another day
    t = np.array([0, 0, 0, MIN, MIN, sa.wf.DAY])
    ev = pd.DataFrame({
        "t_trig": t, "day": t // sa.wf.DAY,
        "ret_a_10": np.array([1, 1, 1, 3, 3, 5]) / 100 + sa.COSTS["market"] / 100, "mae_a_10": 0.0,
    })  # fmt: skip
    assert sa.slot_split(ev, "market", draws=3) == pytest.approx([14 / 6, 2.0, 3.0])
    assert sa.slot_split(ev, "market", without=1, draws=3) == pytest.approx([1.8, 1.0, 3.0])
