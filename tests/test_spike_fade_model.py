"""TVB-51 the alert model: the live row builder against the history's, and the fit's cut-off.

Synthetic alerts only (times, coins and sides drawn from a fixed seed): what is tested is that two
code paths count the same things and that a fit cannot see past its cut, not any market result.
"""

import numpy as np
import pandas as pd

from analysis.momentum import spike_fade_model as sm
from analysis.momentum.spike_fade_study import BAR, DAY, MIN

T0 = 1_790_000_000_000 - 1_790_000_000_000 % DAY
MFP = list(sm.MFP_SYMBOLS[:6])
OTHERS = ["AAAUSDT", "BBBUSDT", "CCCUSDT"]


def alerts(n: int = 900, days: int = 3, seed: int = 7) -> pd.DataFrame:
    """One alert a (coin, side, bar) at most, at a whole minute inside its bar."""
    rng = np.random.default_rng(seed)
    rows, seen = [], set()
    while len(rows) < n:
        symbol = str(rng.choice(MFP + OTHERS))
        side = str(rng.choice(["up", "down"]))
        k = T0 + int(rng.integers(0, days * 96 // 3)) * BAR  # crowded bars: counts above zero
        if (symbol, side, k) in seen:
            continue
        seen.add((symbol, side, k))
        ntr = float(rng.uniform(0.1, 0.6))
        rows.append(
            {
                "symbol": symbol,
                "side": side,
                "k": k,
                "t_trig": k + int(rng.integers(0, 15)) * MIN,
                "ntr": ntr,
                "th": max(0.75, 3 * ntr),
                "liq_rank": float(rng.integers(1, 170)),
                "lvl_d": str(rng.choice(["into", "under", "through", "unknown"])),
                "lvl_w": str(rng.choice(["into", "under", "through", "unknown"])),
                "lvl_m": str(rng.choice(["into", "under", "through", "unknown"])),
                "ret_a_10": float(rng.normal(0, 0.004)),
            }
        )
    ev = pd.DataFrame(rows)
    return ev.sort_values("t_trig", kind="stable").reset_index(drop=True)


def test_the_live_tape_counts_what_the_history_counts():
    ev = alerts()
    want = sm.history_counts(ev)
    tape, nonzero = sm.Tape(), 0
    for i, r in ev.iterrows():
        if r["symbol"] not in MFP:
            continue  # the runner only ever sees MFP coins
        got = tape.counts(int(r["k"]), r["symbol"], r["side"], int(r["t_trig"]) + 37_000)
        tape.add(int(r["k"]), r["symbol"], r["side"], int(r["t_trig"]) + 37_000)
        for name in ("earlier_in_bar", "hour_same", "hour_opp", "repeat"):
            assert got[name] == want.loc[i, name], (i, name)
        nonzero += got["earlier_in_bar"] > 0 and got["hour_opp"] > 0
    assert nonzero > 50  # the comparison was not all zeros


def test_alerts_in_the_same_minute_do_not_count_each_other():
    tape = sm.Tape()
    assert tape.add(T0, MFP[0], "up", T0 + 3 * MIN + 1_000)
    got = tape.counts(T0, MFP[1], "up", T0 + 3 * MIN + 59_000)
    assert got["earlier_in_bar"] == 0 and got["hour_same"] == 0
    later = tape.counts(T0, MFP[1], "up", T0 + 4 * MIN)
    assert later["earlier_in_bar"] == 1 and later["hour_same"] == 1
    assert not tape.add(T0, MFP[0], "up", T0 + 5 * MIN)  # once a coin, side and bar


def test_forgetting_old_alerts_changes_no_count_that_can_still_be_asked():
    ev = alerts()
    ev = ev[ev["symbol"].isin(MFP)]
    full, trimmed = sm.Tape(), sm.Tape()
    for r in ev.itertuples():
        trimmed.forget(int(r.k) - 2 * 3_600_000)
        a = full.counts(int(r.k), r.symbol, r.side, int(r.t_trig))
        b = trimmed.counts(int(r.k), r.symbol, r.side, int(r.t_trig))
        assert a == b
        full.add(int(r.k), r.symbol, r.side, int(r.t_trig))
        trimmed.add(int(r.k), r.symbol, r.side, int(r.t_trig))


def test_one_live_row_is_the_history_row():
    ev = alerts()
    x = sm.history_inputs(ev)
    assert x.shape == (len(ev), len(sm.NAMES))
    counts = sm.history_counts(ev)

    class Stub(sm.Forecaster):
        def __init__(self):
            self.liq_rank = {}

    f = Stub()
    for i in (0, 17, 401, len(ev) - 1):
        r = ev.loc[i]
        f.liq_rank[r["symbol"]] = r["liq_rank"]
        row = f.row(
            r["symbol"],
            r["side"],
            {"th": r["th"], "ntr": r["ntr"]},
            int(r["k"]),
            int(r["t_trig"]) + 12_345,  # the live alert's instant, inside the history's minute
            counts.loc[i].to_dict(),
            {"d": r["lvl_d"], "w": r["lvl_w"], "m": r["lvl_m"]},
        )
        assert np.allclose(row[0], x[i])


def test_the_line_against_a_prior_extreme_is_read_as_the_study_reads_it():
    # an up alert's line against a prior high of 100, normal range 0.5%
    assert sm.level_state(100.3, 100.0, 0.5, "up") == "into"
    assert sm.level_state(99.0, 100.0, 0.5, "up") == "under"
    assert sm.level_state(101.0, 100.0, 0.5, "up") == "through"
    # a down alert's line against a prior low of 100
    assert sm.level_state(99.0, 100.0, 0.5, "down") == "through"
    assert sm.level_state(101.0, 100.0, 0.5, "down") == "under"
    assert sm.level_state(100.0, None, 0.5, "up") == "unknown"
    assert sm.level_state(100.0, float("nan"), 0.5, "up") == "unknown"


def test_a_fit_does_not_change_when_every_outcome_after_its_cut_changes(monkeypatch):
    monkeypatch.setattr(sm, "TREES", {**sm.TREES, "n_estimators": 20, "min_child_samples": 5})
    ev = alerts(n=1500, days=6)
    cut = T0 + 2 * DAY
    x = sm.history_inputs(ev)
    model, part = sm.fit(ev, cut)
    assert 0 < len(part) < len(ev)
    assert int(part["t_trig"].max()) + sm.KNOWN_AFTER < cut
    changed = ev.copy()
    late = changed["t_trig"] + sm.KNOWN_AFTER >= cut
    changed.loc[late, "ret_a_10"] = 0.05
    again, _ = sm.fit(changed, cut)
    assert np.array_equal(model.predict(x), again.predict(x))
    earlier = ev.copy()
    earlier.loc[~late, "ret_a_10"] += 0.02  # and it does move when what it may see moves
    moved, _ = sm.fit(earlier, cut)
    assert not np.array_equal(model.predict(x), moved.predict(x))
