"""TVB-55 the unseen-year reading: the labels, the difference of two rules, and separate data folders."""

import numpy as np
import pytest

from analysis.momentum import spike_fade_unseen as su


def test_the_three_readings():
    assert su.verdict({"avg": 0.05, "avg_lo": 0.01}) == "held up"
    assert su.verdict({"avg": 0.05, "avg_lo": 0.0}) == "leaning"
    assert su.verdict({"avg": 0.0, "avg_lo": -0.1}) == "did not hold"


def test_a_gap_is_the_difference_of_averages_with_days_redrawn():
    v = np.array([1.0, 3.0, 0.0, 1.0, 3.0, 0.0])
    a = np.array([True, True, False] * 2)
    day = np.array([5, 5, 5, 6, 6, 6])
    # both days are alike, so every redraw gives the same gap
    assert su.gap(v, a, ~a, day, np.array([5, 6])) == pytest.approx([2.0, 2.0, 2.0])


def test_every_year_has_its_own_folder_and_table():
    assert len(set(su.ROOTS.values())) == len(su.ROOTS) == 3
    assert len({*su.TABLES.values(), su.sm.TABLE}) == 4
