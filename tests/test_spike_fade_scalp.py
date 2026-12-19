"""TVB-49 scalp view: timed exits recomputed longhand on the real VVV fixture, and the group rule.

Same fixture as test_spike_fade_study (real Binance VVVUSDT 1m bars around the 2026-10-04 20:15 UTC
up-spike). Longhand numbers come from plain loops over the bars, not from the module's arrays.
"""

from pathlib import Path

import pandas as pd
import pytest

from analysis.momentum.spike_fade_scalp import HOLDS, group_label, scalp_outcomes
from analysis.momentum.spike_fade_study import DAY, MIN, detect

REPO = Path(__file__).resolve().parents[1]
K = 1791144900000


@pytest.fixture(scope="module")
def bars():
    return pd.read_csv(REPO / "tests" / "golden" / "tvb49_vvv_binance_1m.txt")


@pytest.fixture(scope="module")
def events(bars):
    d1 = (
        bars.assign(k=bars.t - bars.t % DAY)
        .groupby("k")
        .agg(t=("t", "first"), h=("h", "max"), l=("l", "min"))
    )
    return detect(bars, MIN, d1.reset_index(drop=True), "VVV")


@pytest.fixture(scope="module")
def scalp(bars, events):
    return events.join(scalp_outcomes(bars, events, 1))


def test_every_hold_matches_a_plain_loop(bars, scalp):
    row = scalp[(scalp.k == K) & (scalp.side == "up")].iloc[0]
    by_t = bars.set_index("t")
    entry = by_t.c[row.t_trig]  # hand entry: the close of the alert minute
    assert row.ret_a_0 == pytest.approx((row.line - entry) / row.line)
    for n in HOLDS:
        exit_px = by_t.c[row.t_trig + n * MIN]
        highs = [by_t.h[row.t_trig + m * MIN] for m in range(1, n + 1)]
        lows = [by_t.l[row.t_trig + m * MIN] for m in range(1, n + 1)]
        # short the up-spike: profit when the exit is below the entry
        assert row[f"ret_b_{n}"] == pytest.approx((entry - exit_px) / entry)
        assert row[f"ret_a_{n}"] == pytest.approx((row.line - exit_px) / row.line)
        assert row[f"mae_b_{n}"] == pytest.approx(max(0.0, max(highs) / entry - 1))
        assert row[f"mfe_b_{n}"] == pytest.approx(max(0.0, 1 - min(lows) / entry))
        with_alert_minute = [by_t.h[row.t_trig]] + highs
        assert row[f"mae_a_{n}"] == pytest.approx(max(with_alert_minute) / row.line - 1)


def test_the_15_minute_hold_agrees_with_the_main_study(scalp):
    # two separate code paths: the study's 15m horizon and the scalp view's 15 minute hold
    both = scalp.dropna(subset=["ret_b_15", "ret_b_15m"])
    assert len(both) >= 1
    for _, r in both.iterrows():
        assert r.ret_b_15 == pytest.approx(r.ret_b_15m)
        assert r.ret_a_15 == pytest.approx(r.ret_a_15m)
        assert r.mae_b_15 == pytest.approx(r.mae_b_15m)
        assert r.mae_a_15 == pytest.approx(r.mae_15m)


def test_a_down_spike_fade_is_a_long(bars, scalp):
    down = scalp[(scalp.side == "down") & scalp.ret_b_5.notna()]
    if not len(down):
        pytest.skip("no down-spike with a 5 minute hold in the fixture")
    r = down.iloc[0]
    by_t = bars.set_index("t")
    entry, exit_px = by_t.c[r.t_trig], by_t.c[r.t_trig + 5 * MIN]
    assert r.ret_b_5 == pytest.approx((exit_px - entry) / entry)
    lows = [by_t.l[r.t_trig + m * MIN] for m in range(1, 6)]
    assert r.mae_b_5 == pytest.approx(max(0.0, 1 - min(lows) / entry))


def test_group_rule():
    assert group_label("BTC", 1, 30) == "majors"
    assert group_label("SOL", float("nan"), 0) == "majors"
    assert group_label("XRP", 4, 30) == "liquid alts"
    assert group_label("XRP", 25, 30) == "liquid alts"
    assert group_label("VVV", 26, 30) == "mid alts"
    assert group_label("VVV", 75, 12) == "mid alts"
    assert group_label("VVV", 76, 30) == "thin alts"
    assert group_label("NEW", float("nan"), 3) == "new listing"
    assert group_label("NEW", 40, 9) == "new listing"
