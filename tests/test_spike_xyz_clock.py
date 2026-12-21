"""TVB-52 xyz alert-clock replay: the lines and the counting rules, checked longhand.

Fixture: 1,152 real Hyperliquid xyz:NVDA 15m bars (2026-12-01 00:00 to 2026-12-12 23:45 UTC, pulled
2026-12-21). The lines below are recomputed here with plain loops, written from the scanner source
(hip3-scanner src/rules.js:400-429, src/metrics.js:122-134) and from the module's docstring, not from
its vectorized code. The stress bar needs 30 days and is not covered by this slice; its rule is the
TVB-50 one (`yard_by_day`), tested there.
"""

from pathlib import Path
from statistics import median
from zoneinfo import ZoneInfo

import pandas as pd
import pytest

from analysis.momentum.spike_xyz_clock import BAR, alerts, clock, cooldown, lines, pushes

REPO = Path(__file__).resolve().parents[1]
NY = ZoneInfo("America/New_York")
K = int(pd.Timestamp("2026-12-11 09:30", tz=NY).value // 10**6)  # a Friday open bar


@pytest.fixture(scope="module")
def bars():
    return pd.read_csv(REPO / "tests" / "golden" / "tvb52_xyz_nvda_15m.txt")


@pytest.fixture(scope="module")
def table(bars):
    return lines(bars).assign(sym="NVDA")


def _tr(bars, i):
    pc = bars.c[i - 1]
    return (max(bars.h[i], pc) - min(bars.l[i], pc)) / pc * 100


def _ntr(bars, i):
    return sum(_tr(bars, j) for j in range(i - 20, i)) / 20


def _slot_norm(bars, i):
    """Median, over the earlier weekdays, of the mean true range of the bars in bar i's half hour."""
    at = pd.to_datetime(bars.t, unit="ms", utc=True).dt.tz_convert(NY)
    me = at[i]
    per_day = {}
    for j in range(1, i):
        same_slot = (at[j].hour, at[j].minute // 30) == (me.hour, me.minute // 30)
        if same_slot and at[j].date() < me.date() and at[j].dayofweek < 5:
            per_day.setdefault(at[j].date(), []).append(_tr(bars, j))
    days = sorted(per_day)[-10:]
    return median(sum(per_day[d]) / len(per_day[d]) for d in days), len(days)


def test_current_line_is_the_scanner_formula(bars, table):
    i = int(bars.index[bars.t == K][0])
    row = table[table.k == K].iloc[0]
    assert row.prev_c == bars.c[i - 1]
    assert row.ntr == pytest.approx(_ntr(bars, i), rel=1e-12)
    assert row.th_now == pytest.approx(max(0.75, 3 * _ntr(bars, i)), rel=1e-12)
    assert row.up_pct == pytest.approx((bars.h[i] / bars.c[i - 1] - 1) * 100, rel=1e-12)


def test_time_of_day_floor_uses_earlier_days_of_the_same_group(bars, table):
    i = int(bars.index[bars.t == K][0])
    row = table[table.k == K].iloc[0]
    norm, n_days = _slot_norm(bars, i)
    assert n_days == 8  # Dec 1-4 and Dec 7-10
    assert (row.group, row.slot) == ("weekday", 19)
    assert row.norm == pytest.approx(norm, rel=1e-12)
    assert row.th_tod == pytest.approx(max(0.75, 3 * max(_ntr(bars, i), norm)), rel=1e-12)
    # the open's own norm is far above the recent range: that is the whole effect
    assert norm > 2 * _ntr(bars, i)


def test_no_line_before_its_inputs_exist(table):
    assert (
        table.th_now.iloc[:21].isna().all() and table.th_now.iloc[21:].notna().all()
    )  # 21 closed bars
    first_weekdays = table[(table.group == "weekday") & (table.ny_date <= "2026-12-02")]
    assert first_weekdays.norm.isna().all() and first_weekdays.th_tod.isna().all()
    assert (
        table.stress.isna().all() and table.th_stack.isna().all()
    )  # 12 days is under the 30 needed


def test_later_bars_do_not_move_earlier_lines(bars, table):
    changed = bars.copy()
    later = changed.t >= K
    changed.loc[later, "h"] *= 1.5
    changed.loc[later, "c"] *= 1.2
    again = lines(changed)
    before = table.k < K
    for col in ("ntr", "norm", "th_now", "th_tod"):
        pd.testing.assert_series_equal(again.loc[before, col], table.loc[before, col])
    assert again.loc[again.k == K, "th_tod"].iloc[0] == table.loc[table.k == K, "th_tod"].iloc[0]


def test_alert_count_matches_a_plain_loop(bars, table):
    mask = table.th_now.notna()
    ev = alerts(table, "th_now", mask)
    up = down = 0
    for i in range(21, len(bars)):
        th = max(0.75, 3 * _ntr(bars, i))
        pc = bars.c[i - 1]
        up += bars.h[i] >= pc * (1 + th / 100) - 1e-12
        down += bars.l[i] <= pc * (1 - th / 100) + 1e-12
    assert ((ev.side == "up").sum(), (ev.side == "down").sum()) == (up, down)
    assert up + down > 0


def test_clock_is_new_york_with_daylight_saving():
    t = pd.Series(
        [
            int(pd.Timestamp("2026-10-30 13:30", tz="UTC").value // 10**6),  # summer time: 09:30 NY
            int(pd.Timestamp("2026-12-11 14:30", tz="UTC").value // 10**6),  # winter time: 09:30 NY
            int(pd.Timestamp("2026-12-13 01:00", tz="UTC").value // 10**6),  # Saturday 20:00 NY
            int(pd.Timestamp("2026-12-14 00:00", tz="UTC").value // 10**6),  # Sunday 19:00 NY
        ]
    )
    c = clock(t)
    assert list(c.slot) == [19, 19, 40, 38]
    assert list(c.group) == ["weekday", "weekday", "Saturday", "Sunday"]
    assert list(c.ny_date) == ["2026-10-30", "2026-12-11", "2026-12-12", "2026-12-13"]
    assert list(c.utc_min) == [810, 870, 60, 0]


def _events(rows):
    return pd.DataFrame(rows, columns=["sym", "side", "k"]).assign(
        ny_date="2026-12-11", slot=19, group="weekday", utc_min=870
    )


def test_cooldown_counts_from_the_last_alert_that_went_out():
    ev = _events(
        [("NVDA", "up", n * BAR) for n in (0, 1, 2, 3, 4, 9)]
        + [("NVDA", "down", 1 * BAR), ("TSLA", "up", 1 * BAR)]
    )
    kept = cooldown(ev)
    nvda_up = kept[(kept.sym == "NVDA") & (kept.side == "up")]
    # bars 1 and 2 are inside the 30 minutes after bar 0; bar 3 is the next to go out; bar 4 follows it
    assert list(nvda_up.k // BAR) == [0, 3, 9]
    assert len(kept) == 5  # the other direction and the other symbol are never blocked


def test_grouping_sends_four_singly_then_one_push():
    ev = _events(
        [(f"S{n}", "up", 0) for n in range(7)]
        + [(f"S{n}", "down", 0) for n in range(3)]
        + [(f"S{n}", "up", BAR) for n in range(5)]
    )
    p = pushes(ev).set_index(["k", "side"])
    assert p.loc[(0, "up"), ["n", "push"]].tolist() == [7, 5]
    assert p.loc[(0, "down"), ["n", "push"]].tolist() == [3, 3]
    assert p.loc[(BAR, "up"), ["n", "push"]].tolist() == [5, 5]
