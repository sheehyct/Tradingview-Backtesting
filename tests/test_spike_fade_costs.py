"""TVB-49 cost check: the spread estimator and the net arithmetic, longhand on real data.

Fixtures: one real minute of Binance ADAUSDT aggregated trades around the close of the 2026-10-13
alert minute (tvb49_tape_slice.txt), and the real VVV 1m bars used by the scalp tests.
"""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from analysis.momentum.spike_fade_costs import COMMISSION, HOLDS, net_rows, net_series, spread_at
from analysis.momentum.spike_fade_scalp import scalp_outcomes
from analysis.momentum.spike_fade_study import DAY, MIN, detect

REPO = Path(__file__).resolve().parents[1]
AT, TICK = 1791890640000, 0.0001


@pytest.fixture(scope="module")
def tape():
    return pd.read_csv(REPO / "tests" / "golden" / "tvb49_tape_slice.txt")


def test_spread_matches_a_plain_loop(tape):
    start = AT - 30_000
    gaps = []
    for second in range(60):
        buys, sells = [], []
        for t, price, buy in zip(tape.t, tape.p, tape.buy):
            if start + second * 1000 <= t < start + (second + 1) * 1000:
                (buys if buy else sells).append(price)
        if buys and sells:
            gaps.append(np.median(buys) - np.median(sells))
    longhand = max(1.0, float(np.median(gaps)) / TICK)
    got = spread_at(
        tape.t.to_numpy(), tape.p.to_numpy(), tape.buy.to_numpy().astype(bool), AT, TICK
    )
    assert got == pytest.approx(longhand)
    assert got >= 1.0


def test_spread_is_empty_where_the_tape_is(tape):
    t, px, buy = tape.t.to_numpy(), tape.p.to_numpy(), tape.buy.to_numpy().astype(bool)
    assert np.isnan(spread_at(t, px, buy, AT + 10 * MIN, TICK))


@pytest.fixture(scope="module")
def events():
    bars = pd.read_csv(REPO / "tests" / "golden" / "tvb49_vvv_binance_1m.txt")
    d1 = (
        bars.assign(k=bars.t - bars.t % DAY)
        .groupby("k")
        .agg(t=("t", "first"), h=("h", "max"), l=("l", "min"))
    )
    ev = detect(bars, MIN, d1.reset_index(drop=True), "VVV")
    ev = ev.join(scalp_outcomes(bars, ev, 1))
    ev["tick_pct"] = 0.001 / ev["entry_b"]  # VVVUSDT price step, as a share of the entry price
    return ev


MULT = {s: {"entry": 1.8, **{f"exit_{n}": 1.0 + n / 100 for n in HOLDS}} for s in ("up", "down")}


def test_net_is_gross_less_spread_less_commission(events):
    fee = COMMISSION["MFP Reduced Fees"]
    up = events[events.side == "up"]
    assert len(up)
    for n in HOLDS:
        for entry, col in (("market", f"ret_b_{n}"), ("limit", f"ret_a_{n}")):
            _, _, net = net_series(up, MULT, "up", entry, n, fee, False)
            for i, row in up.iterrows():
                if pd.isna(row[col]):
                    continue
                ticks = (1.8 + 1.0 + n / 100) / 2 if entry == "market" else (1.0 + n / 100) / 2
                assert net[i] == pytest.approx(row[col] - row["tick_pct"] * ticks - fee)


def test_floor_uses_one_tick_and_the_limit_pays_only_the_exit(events):
    fee = COMMISSION["MFP Reduced Fees"]
    up = events[events.side == "up"]
    cells = net_rows(events, MULT, fee, True)["up"]
    for n in HOLDS:
        ok = up[f"ret_b_{n}"].notna()
        assert cells["market"][n]["spread"] == pytest.approx(up.loc[ok, "tick_pct"].mean())
        assert cells["limit"][n]["spread"] == pytest.approx(up.loc[ok, "tick_pct"].mean() / 2)
        assert cells["market"][n]["net"] == pytest.approx(
            (up.loc[ok, f"ret_b_{n}"] - up.loc[ok, "tick_pct"]).mean() - fee
        )
