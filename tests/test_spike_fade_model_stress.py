"""TVB-54 the stress tests' own machinery, on made-up alerts (no market result is tested)."""

import numpy as np
import pytest

from analysis.momentum import spike_fade_model_stress as st
from analysis.momentum import spike_fade_walkforward as wf
from tests.test_spike_fade_walkforward import _table


@pytest.fixture
def ev(monkeypatch):
    monkeypatch.setattr(st.sm, "TREES", {**st.sm.TREES, "n_estimators": 10})
    return wf.prepare(_table())


def test_a_slide_keeps_every_result_and_its_neighbours():
    y = np.arange(100.0)
    got = st.slide(y, np.random.default_rng(0))
    assert sorted(got) == y.tolist() and got[0] != 0
    assert (np.diff(got) == 1).sum() == 98  # one seam


def test_later_results_move_no_earlier_forecast(ev):
    x = wf.inputs(ev).to_numpy()
    day = ev["day"].to_numpy()
    cut = day.min() + wf.BURN_DAYS + 2 * wf.REFIT_DAYS
    other = ev.copy()
    other.loc[day >= cut, "r10"] = -other.loc[day >= cut, "r10"] + 1
    for kw in ({}, {"placebo": 3}, {"window": 30}):
        a, b = st.walk(ev, x, **kw), st.walk(other, x, **kw)
        seen = (day >= day.min() + wf.BURN_DAYS) & (day < cut + wf.REFIT_DAYS)
        assert np.array_equal(a[seen], b[seen]) and np.isfinite(a[seen]).all()
        assert not np.array_equal(a[~seen], b[~seen], equal_nan=True)


def test_the_plain_walk_is_the_walk_forward(ev, monkeypatch):
    monkeypatch.undo()
    x = wf.inputs(ev)
    assert np.array_equal(st.walk(ev, x.to_numpy()), wf.trees(ev, x, 45)[2]["pred"], equal_nan=True)


def test_a_range_resamples_days_and_takes_off_the_cost():
    v, day = np.array([1.0, 1.0, 3.0]), np.array([0, 0, 1])
    n, avg, lo, hi = st.mean_range(v, day, np.array([0, 1]))
    assert (n, avg) == (3, pytest.approx(5 / 3 - st.COST))
    assert (lo, hi) == (pytest.approx(1 - st.COST), pytest.approx(3 - st.COST))
