"""TVB-49 spike-fade study: the scanner-rule replay and the fader outcomes, checked longhand.

Fixture: 590 real Binance VVVUSDT 1m bars (2026-10-04 14:45 to 2026-10-05 00:35 UTC) around one
up-spike at the 20:15 UTC bar. Every number below is recomputed here from the bars with plain loops,
written from the scanner source (hip3-scanner src/rules.js:409-429, src/metrics.js:122), not from
the module's vectorized code.
"""

from pathlib import Path

import pandas as pd
import pytest

from analysis.momentum.spike_fade_study import BAR, DAY, MIN, daily_levels, detect

REPO = Path(__file__).resolve().parents[1]
K = 1791144900000  # the spike bar, 2026-10-04 20:15 UTC


@pytest.fixture(scope="module")
def bars():
    return pd.read_csv(REPO / "tests" / "golden" / "tvb49_vvv_binance_1m.txt")


@pytest.fixture(scope="module")
def event(bars):
    d1 = (
        bars.assign(k=bars.t - bars.t % DAY)
        .groupby("k")
        .agg(t=("t", "first"), h=("h", "max"), l=("l", "min"))
    )
    ev = detect(bars, MIN, d1.reset_index(drop=True), "VVV")
    hit = ev[(ev.k == K) & (ev.side == "up")]
    assert len(hit) == 1
    return hit.iloc[0]


def _bar15(bars, k):
    m = bars[(bars.t >= k) & (bars.t < k + BAR)]
    return m.h.max(), m.l.min(), m.c.iloc[-1]


def test_line_and_trigger_match_the_scanner_formula(bars, event):
    # mean 15m true range in % of the prior close, over the 20 closed bars before K
    total = 0.0
    for i in range(20, 0, -1):
        k = K - i * BAR
        h, lo, _ = _bar15(bars, k)
        pc = _bar15(bars, k - BAR)[2]
        total += (max(h, pc) - min(lo, pc)) / pc * 100
    ntr = total / 20
    prev_c = _bar15(bars, K - BAR)[2]
    line = prev_c * (1 + max(0.75, 3 * ntr) / 100)
    assert event.ntr == pytest.approx(ntr, rel=1e-12)
    assert event.line == pytest.approx(line, rel=1e-12)
    minutes = bars[(bars.t >= K) & (bars.t < K + BAR)]
    first = minutes[minutes.h >= line].t.min()
    assert event.t_trig == first
    assert event.alert_mult == pytest.approx(3.0)  # the alert text's number is ~3x by construction


def test_fader_outcomes_longhand(bars, event):
    line, t0 = event.line, event.t_trig
    trig = bars[bars.t == t0].iloc[0]
    for name, mins in {"15m": 15, "1h": 60, "4h": 240}.items():
        after = bars[(bars.t > t0) & (bars.t <= t0 + mins * MIN)]
        px = after.c.iloc[-1]
        assert event[f"ret_a_{name}"] == pytest.approx((line - px) / line, rel=1e-12)
        assert event[f"ret_b_{name}"] == pytest.approx((trig.c - px) / trig.c, rel=1e-12)
        worst = max(
            trig.h, after.h.max()
        )  # the trigger minute's high counts: it came after the cross
        assert event[f"mae_{name}"] == pytest.approx(worst / line - 1, rel=1e-12)
        assert event[f"mfe_{name}"] == pytest.approx(1 - after.l.min() / line, rel=1e-12)


def test_two_sided_and_close_outcomes(bars, event):
    h, _, c = _bar15(bars, K)
    prev_c = _bar15(bars, K - BAR)[2]
    assert event.two_sided == ((h - c) >= 0.5 * (h - prev_c))
    end = bars[bars.t == K + BAR - MIN + 60 * MIN].c.iloc[0]
    assert event.ret_close_1h == pytest.approx((c - end) / c, rel=1e-12)


def test_prior_week_and_month_need_complete_periods():
    # 2026-09-28 (Mon) .. 2026-10-12: Sept has 3 days only -> October's prior month is unknown;
    # the week of 09-28 is complete -> the week of 10-05 gets its high.
    days = pd.date_range("2026-09-28", "2026-10-12", freq="D", tz="UTC")
    d1 = pd.DataFrame(
        {"t": days.as_unit("ms").asi8, "h": range(10, 10 + len(days)), "l": range(len(days))}
    )
    lv = daily_levels(d1).set_index("day")
    oct6 = int(pd.Timestamp("2026-10-06", tz="UTC").value // 10**6)
    assert lv.loc[oct6, "pwh"] == 16  # 09-28 .. 10-04 highs 10..16
    assert pd.isna(lv.loc[oct6, "pmh"])
    assert lv.loc[oct6, "pdh"] == 17
