"""TVB-51 walk-forward: the clock that keeps the future out, on a small made-up alert table.

The table has no market in it: random inputs and random results, 80 days, two coins a side.
"""

import numpy as np
import pandas as pd

from analysis.momentum import spike_fade_walkforward as wf

DAY0 = 20_600  # a UTC day number
N_DAYS = 80


def _table(seed: int = 1) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows = []
    for d in range(N_DAYS):
        for j in range(12):
            k = (DAY0 + d) * wf.DAY + j * 2 * 3_600_000  # a 15m bar open every two hours
            for coin, side in (("AAA", "up"), ("BBB", "up"), ("AAA", "down"), ("CCC", "down")):
                minute = int(rng.integers(0, 14))
                row = {
                    "coin": coin, "side": side, "k": k, "t_trig": k + minute * wf.MIN,
                    "th": 1 + rng.random(), "ntr": 0.4 + rng.random() / 3,
                    "repeat": bool(rng.integers(0, 2)), "funding_h": rng.normal(0, 1e-5),
                    "liq_rank": float(rng.integers(1, 170)), "weekend": (DAY0 + d) % 7 >= 5,
                    "us_open_hour": j == 7, "hour_utc": (j * 2) % 24,
                    "gapped_open": False, "floor_binds": False,
                    "lvl_d": "into", "lvl_w": "under", "lvl_m": "through",
                }  # fmt: skip
                for n in wf.HOLDS:
                    row[f"ret_a_{n}"] = rng.normal(0.0005, 0.01)
                rows.append(row)
    return pd.DataFrame(rows)


def test_counts_across_alerts_use_only_earlier_alerts():
    k = DAY0 * wf.DAY
    base = {
        "th": 1.0, "ntr": 0.4, "repeat": False, "funding_h": 0.0, "liq_rank": 1.0,
        "weekend": False, "us_open_hour": False, "hour_utc": 0, "gapped_open": False,
        "floor_binds": False, "lvl_d": "into", "lvl_w": "into", "lvl_m": "into",
    } | {f"ret_a_{n}": 0.001 for n in wf.HOLDS}  # fmt: skip
    ev = pd.DataFrame(
        [
            base | {"coin": "A", "side": "up", "k": k, "t_trig": k + 1 * wf.MIN},
            base | {"coin": "B", "side": "up", "k": k, "t_trig": k + 3 * wf.MIN},
            base | {"coin": "C", "side": "up", "k": k, "t_trig": k + 3 * wf.MIN},
            base | {"coin": "D", "side": "down", "k": k, "t_trig": k + 2 * wf.MIN},
            base | {"coin": "A", "side": "up", "k": k + 4 * 900_000, "t_trig": k + 62 * wf.MIN},
        ]
    )
    ev = wf.prepare(ev).set_index("coin", append=True)
    got = ev.droplevel(0)
    # B and C fire in the same minute: neither counts the other, both count A
    assert got["earlier_in_bar"].tolist() == [0, 0, 1, 1, 0]  # time order: A, D, B, C, A
    # the last alert is 61 minutes after A, 59 after B and C, 60 after D (the hour is closed at its start)
    assert got["hour_same"].tolist() == [0, 0, 1, 1, 2]
    assert got["hour_opp"].tolist() == [0, 1, 1, 1, 1]
    assert round(float(got["r10"].iloc[0]), 6) == 0.1  # results are in percent


def test_an_alert_is_known_only_16_minutes_after_its_minute_and_before_the_day_opens():
    ev = wf.prepare(_table())
    days, first, known = wf.clock(ev)
    t = ev["t_trig"].to_numpy()
    for i in (1, 40, N_DAYS - 1):
        assert (t[: known[i]] + wf.KNOWN_AFTER < days[i] * wf.DAY).all()
        assert (t[known[i] :] + wf.KNOWN_AFTER >= days[i] * wf.DAY).all()
        assert (ev["day"].to_numpy()[first[i] :] >= days[i]).all()
        assert known[i] <= first[i]


def test_changing_every_later_outcome_moves_no_earlier_decision():
    ev = wf.prepare(_table())
    cut = DAY0 + 60
    late = wf.prepare(_table())
    after = (late["day"] >= cut).to_numpy()
    for n in wf.HOLDS:
        late.loc[after, f"r{n}"] = late.loc[after, f"r{n}"] * -3 + 2  # a different future
    # an alert in the last 16 minutes of the day before is not known history at the cut either
    before = (ev["day"] < cut).to_numpy()
    a, b = wf.run_all(ev), wf.run_all(late)
    for name in wf.METHODS:
        assert (a[name][0][before] == b[name][0][before]).all(), name
        assert np.allclose(a[name][1][before], b[name][1][before]), name
        for key in ("pred", "hold"):
            if key in a[name][2]:
                x, y = a[name][2][key][before], b[name][2][key][before]
                assert np.allclose(x, y, equal_nan=True), (name, key)
    # and the day of the cut itself is decided from the same history
    on = (ev["day"] == cut).to_numpy()
    for name in wf.METHODS:
        assert (a[name][0][on] == b[name][0][on]).all(), name
    # the check has teeth: the changed future does move later decisions
    later = (ev["day"] > cut + 7).to_numpy()
    assert any((a[n][0][later] != b[n][0][later]).any() for n in wf.METHODS[1:])


def test_a_method_that_trades_nothing_scores_zero_and_always_scores_every_alert():
    ev = wf.prepare(_table())
    scored = (ev["day"] >= ev["day"].min() + wf.BURN_DAYS).to_numpy()
    take, res, _ = wf.always(ev)
    s = wf.score(ev, take, res, scored)
    assert s["traded"] == s["alerts"] == int(scored.sum()) and s["days"] == N_DAYS - wf.BURN_DAYS
    want = (ev.loc[scored, "r10"] - wf.COST).sum() / 100 * wf.STAKE
    assert round(s["total_after_usd"], 6) == round(float(want), 6)
    none = wf.score(ev, np.zeros(len(ev), bool), res, scored)
    assert none["traded"] == 0 and none["total_after_usd"] == 0 and none["days_up"] == 0
    assert wf.against_always(s | {"by_day_usd": s["by_day_usd"]}, s)[0] == 0
