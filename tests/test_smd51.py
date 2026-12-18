"""SMD v5.1 port (analysis/momentum/smd51.py) checked on REAL Binance VVVUSDT 1m bars.

Three kinds of check:
  1. A literal per-bar reference engine written in this file straight from the Pine (var state,
     ring buffers with a pointer, statistics.median, plain loops for ta.highest / math.sum /
     ta.median), compared with the vectorized module on every bar and every output column.
  2. Invariants that follow from the Pine logic (warm-up, new-high rule, cooldown, tier order,
     auto-tier warm-up, fixed mode).
  3. One bar's score worked longhand from the bars.

Data: tests/golden/tvb49_vvv_binance_1m.txt (590 bars, committed) always; the local Binance archive
cache (analysis.binance_archive.load_klines("VVVUSDT", "1m")) when present, else those tests skip.
Where a session break is needed, bars are REMOVED from the real series (a hole, as in an exchange
outage); no price is ever invented.
"""

from __future__ import annotations

import math
import statistics
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
import pytest

from analysis.momentum.smd51 import DEFAULTS, OUT_COLS, infer_mintick, smd51

REPO = Path(__file__).resolve().parents[1]
NAN = float("nan")


@pytest.fixture(scope="module")
def fx():
    return pd.read_csv(REPO / "tests" / "golden" / "tvb49_vvv_binance_1m.txt")


@pytest.fixture(scope="module")
def cache():
    from analysis.binance_archive import load_klines

    d = load_klines("VVVUSDT", "1m")
    if d.empty:
        pytest.skip("VVVUSDT 1m archive cache is empty (run analysis.binance_archive first)")
    return d[["t", "o", "h", "l", "c"]].reset_index(drop=True)


@pytest.fixture(scope="module")
def cache_out(cache):
    return smd51(cache)


# =============================================================================================
# Literal reference engine (Pine L209-429, one bar at a time)
# =============================================================================================


def _isna(x):
    return x is None or (isinstance(x, float) and math.isnan(x))


def pine_reference(df: pd.DataFrame, mintick: float, tz: str = "UTC", **kw) -> pd.DataFrame:
    p = {**DEFAULTS, **kw}
    chart_sec = 60

    def f_bars(m):
        return min(1440, max(1, int(math.floor(m * 60.0 / chart_sec + 0.5))))

    wb1 = f_bars(p["win1"]) if p["win1"] > 0 else 0
    wb2r = f_bars(p["win2"]) if p["win2"] > 0 else 0
    wb3r = f_bars(p["win3"]) if p["win3"] > 0 else 0
    wb4r = f_bars(p["win4"]) if p["win4"] > 0 else 0
    wb2 = 0 if wb2r == wb1 else wb2r
    wb3 = 0 if (wb3r == wb1 or wb3r == wb2) else wb3r
    wb4 = 0 if (wb4r == wb1 or wb4r == wb2 or wb4r == wb3) else wb4r
    slot_sec = 1800
    nslots = 48
    mem_slots = max(12, int(math.floor(p["benchMin"] * 60.0 / slot_sec + 0.5)))
    fast_len = min(1440, max(10, int(math.floor(p["fastMin"] * 60.0 / chart_sec + 0.5))))
    use_fast = p["fastMin"] > 0 and p["fastW"] > 0
    cd_bars = (
        max(1, int(math.floor(p["cooldownMin"] * 60.0 / chart_sec + 0.5)))
        if p["cooldownMin"] > 0
        else 0
    )
    tod_ok = p["useTod"]
    tod_days = p["todDays"]
    zone = ZoneInfo(tz)

    T = df["t"].tolist()
    O = df["o"].tolist()
    H = df["h"].tolist()
    L = df["l"].tolist()
    C = df["c"].tolist()

    # var state (L275-303)
    slot_buf = [NAN] * (nslots * tod_days)
    slot_ptr = [0] * nslots
    slot_cnt = [0] * nslots
    slot_lvl = [NAN] * nslots
    norm_all = NAN
    recent_meds: list = []
    loc_day = NAN
    cur_slot, cur_day = -1, -1
    cur_vals: list = []
    cur_max, cur_has = 0.0, False
    day_blocks: list = []
    ring_m: list = []
    ring_s: list = []
    ring_e: list = []
    th_m = p["flMild"]
    th_s = max(p["flStrong"], p["flMild"])
    th_e = max(p["flExt"], p["flStrong"], p["flMild"])
    auto_ready = False
    last_up_bar, last_up_tier, last_up_score = None, 0, 0.0
    last_dn_bar, last_dn_tier, last_dn_score = None, 0, 0.0

    tr_hist, med_hist, b2_hist = [], [], []
    last_break = None
    last_na_bench = None
    rows = []
    for i in range(len(T)):
        tm = T[i]
        dt = datetime.fromtimestamp(tm / 1000.0, tz=timezone.utc).astimezone(zone)
        sec = dt.hour * 3600 + dt.minute * 60 + dt.second
        slot = min(sec // slot_sec, nslots - 1)
        day_key = dt.year * 10000 + dt.month * 100 + dt.day

        is_break = i > 0 and (tm - T[i - 1]) > max(1.5 * 60000, 1800000.0)
        if is_break:
            last_break = i
        since_break = i if last_break is None else i - last_break
        if is_break or i == 0:
            tr_c = H[i] - L[i]
        else:
            tr_c = max(H[i] - L[i], abs(H[i] - C[i - 1]), abs(L[i] - C[i - 1]))
        tr_hist.append(tr_c)

        lv = slot_lvl[slot] if tod_ok else NAN
        is_warm = tod_ok and not _isna(norm_all) and norm_all > 0 and not _isna(lv) and lv > 0
        tod_f = lv / norm_all if is_warm else 1.0
        med_hist.append(
            statistics.median(tr_hist[i - fast_len + 1 : i + 1]) if i >= fast_len - 1 else NAN
        )
        loc_fast = med_hist[i - 1] if (use_fast and i >= fast_len) else NAN
        if _isna(loc_day):
            base = NAN
        elif _isna(loc_fast):
            base = loc_day
        else:
            base = max(loc_day, p["fastW"] * loc_fast)
        if _isna(base):
            bench = NAN
        else:
            raw = max(lv, base * min(1.0, tod_f)) if is_warm else base
            bench = max(raw, mintick)
        b2_hist.append(bench * bench)
        if _isna(bench):
            last_na_bench = i
        bench_run = i + 1 if last_na_bench is None else i - last_na_bench

        def f_window(wb):
            n = max(0, min(wb - 1, since_break))
            nn = max(n, 1)
            p_hh = max(H[i - nn : i]) if i - nn >= 0 else NAN  # ta.highest(high[1], nn)
            p_ll = min(L[i - nn : i]) if i - nn >= 0 else NAN
            s2 = 0.0
            for j in range(i - n, i + 1):  # math.sum(bench2, n + 1)
                s2 += b2_hist[j]
            live = wb > 0 and not _isna(bench) and bench_run > n
            solo = n == 0
            if solo:
                ref_hi = O[i] if since_break == 0 else max(O[i], C[i - 1])
                ref_lo = O[i] if since_break == 0 else min(O[i], C[i - 1])
            else:
                ref_hi = max(O[i], p_hh)
                ref_lo = min(O[i], p_ll)
            up_ok = solo or H[i] > p_hh
            dn_ok = solo or L[i] < p_ll
            scale = (
                math.sqrt(s2 / (n + 1)) * math.pow(n + 1, p["alpha"]) if live and s2 > 0 else NAN
            )
            up = (H[i] - ref_lo) / scale if (not _isna(scale) and up_ok) else 0.0
            dn = (ref_hi - L[i]) / scale if (not _isna(scale) and dn_ok) else 0.0
            return up, dn, H[i] - ref_lo, ref_hi - L[i]

        u1, d1, mu1, md1 = f_window(wb1)
        u2, d2, mu2, md2 = f_window(wb2)
        u3, d3, mu3, md3 = f_window(wb3)
        u4, d4, mu4, md4 = f_window(wb4)
        s_up = max(u1, u2, u3, u4)
        s_dn = max(d1, d2, d3, d4)
        if s_up <= 0:
            w_up, m_up = 0, 0.0
        elif s_up == u1:
            w_up, m_up = wb1, mu1
        elif s_up == u2:
            w_up, m_up = wb2, mu2
        elif s_up == u3:
            w_up, m_up = wb3, mu3
        else:
            w_up, m_up = wb4, mu4
        if s_dn <= 0:
            w_dn, m_dn = 0, 0.0
        elif s_dn == d1:
            w_dn, m_dn = wb1, md1
        elif s_dn == d2:
            w_dn, m_dn = wb2, md2
        elif s_dn == d3:
            w_dn, m_dn = wb3, md3
        else:
            w_dn, m_dn = wb4, md4
        pct_up = 100.0 * m_up / (H[i] - m_up) if H[i] - m_up > 0 else 0.0
        pct_dn = 100.0 * m_dn / (L[i] + m_dn) if L[i] + m_dn > 0 else 0.0

        t_up = 3 if s_up >= th_e else 2 if s_up >= th_s else 1 if s_up >= th_m else 0
        t_dn = 3 if s_dn >= th_e else 2 if s_dn >= th_s else 1 if s_dn >= th_m else 0
        up_cool = cd_bars > 0 and last_up_bar is not None and i - last_up_bar <= cd_bars
        dn_cool = cd_bars > 0 and last_dn_bar is not None and i - last_dn_bar <= cd_bars
        fire_up = t_up > 0 and (
            not up_cool or t_up > last_up_tier or s_up >= p["escalate"] * last_up_score
        )
        fire_dn = t_dn > 0 and (
            not dn_cool or t_dn > last_dn_tier or s_dn >= p["escalate"] * last_dn_score
        )
        rows.append(
            (tm, s_up, s_dn, t_up, t_dn, t_up if fire_up else 0, t_dn if fire_dn else 0,
             w_up, w_dn, pct_up, pct_dn, th_m, th_s, th_e, bench, tod_f, auto_ready, is_warm)
        )  # fmt: skip

        # commit (L362-428)
        if slot != cur_slot or day_key != cur_day:
            if cur_slot >= 0:
                if len(cur_vals) > 0:
                    m = statistics.median(cur_vals)
                    ptr = slot_ptr[cur_slot]
                    slot_buf[cur_slot * tod_days + ptr] = m
                    slot_ptr[cur_slot] = (ptr + 1) % tod_days
                    cnt = min(slot_cnt[cur_slot] + 1, tod_days)
                    slot_cnt[cur_slot] = cnt
                    if cnt >= 3:
                        tmp = [
                            v
                            for v in slot_buf[cur_slot * tod_days : (cur_slot + 1) * tod_days]
                            if not _isna(v)
                        ]
                        slot_lvl[cur_slot] = statistics.median(tmp)
                    recent_meds.append(m)
                    if len(recent_meds) > mem_slots:
                        recent_meds.pop(0)
                    loc_day = statistics.median(recent_meds) if len(recent_meds) >= 12 else NAN
                if cur_has:
                    day_blocks.append(cur_max)
            if day_key != cur_day:
                okv = [v for v in slot_lvl if not _isna(v)]
                norm_all = statistics.median(okv) if len(okv) >= max(3, nslots // 4) else NAN
                nb = len(day_blocks)
                if nb >= 6:
                    sb = sorted(day_blocks, reverse=True)
                    ring_m.append(sb[min(p["rkMild"], nb) - 1])
                    ring_s.append(sb[min(p["rkStrong"], nb) - 1])
                    ring_e.append(sb[min(p["rkExt"], nb) - 1])
                    if len(ring_m) > p["calibDays"]:
                        ring_m.pop(0)
                        ring_s.pop(0)
                        ring_e.pop(0)
                day_blocks = []
                if p["thMode"] == "auto" and len(ring_m) >= 3:
                    th_m = max(statistics.median(ring_m), p["flMild"])
                    th_s = max(statistics.median(ring_s), p["flStrong"], th_m)
                    th_e = max(statistics.median(ring_e), p["flExt"], th_s)
                    auto_ready = True
            cur_slot, cur_day = slot, day_key
            cur_vals = []
            cur_max, cur_has = 0.0, False
        cur_vals.append(tr_c)
        if not _isna(bench):
            cur_max = max(cur_max, s_up, s_dn)
            cur_has = True
        if fire_up:
            last_up_bar, last_up_tier, last_up_score = i, t_up, s_up
        if fire_dn:
            last_dn_bar, last_dn_tier, last_dn_score = i, t_dn, s_dn
    return pd.DataFrame(rows, columns=OUT_COLS)


INT_COLS = ["t", "tier_up", "tier_dn", "fire_up", "fire_dn", "win_up", "win_dn"]
BOOL_COLS = ["auto_ready", "is_warm"]
FLOAT_COLS = [c for c in OUT_COLS if c not in INT_COLS + BOOL_COLS]


def assert_same(got: pd.DataFrame, ref: pd.DataFrame):
    assert list(got.columns) == OUT_COLS
    assert len(got) == len(ref)
    for col in INT_COLS:
        bad = np.flatnonzero(got[col].to_numpy() != ref[col].to_numpy())
        assert bad.size == 0, f"{col} differs at rows {bad[:10]}"
    for col in BOOL_COLS:
        assert (got[col].to_numpy(bool) == ref[col].to_numpy(bool)).all(), col
    for col in FLOAT_COLS:
        np.testing.assert_allclose(
            got[col].to_numpy(float), ref[col].to_numpy(float), rtol=1e-12, atol=0, err_msg=col
        )


def with_holes(d: pd.DataFrame, holes: list[tuple[int, int]]) -> pd.DataFrame:
    """Remove bar ranges [a, b) from real bars (a gap in the feed); prices untouched."""
    keep = np.ones(len(d), dtype=bool)
    for a, b in holes:
        keep[a:b] = False
    return d[keep].reset_index(drop=True)


# =============================================================================================
# 1. Port == literal reference, every bar, every column
# =============================================================================================


def test_matches_reference_on_fixture(fx):
    mt = infer_mintick(fx)
    assert mt == pytest.approx(0.001)
    assert_same(smd51(fx), pine_reference(fx, mt))


def test_matches_reference_on_fixture_with_breaks(fx):
    # a 45-minute hole (session break) and a 20-minute hole (not a break: <= 30 min)
    d = with_holes(fx, [(400, 445), (500, 520)])
    got = smd51(d, mintick=0.001)
    assert_same(got, pine_reference(d, 0.001))


def test_matches_reference_on_five_days(cache):
    d = cache.iloc[: 5 * 1440]
    d = with_holes(d, [(4500, 4545), (5200, 5215), (6000, 6100)])
    got = smd51(d, mintick=0.001)
    assert got["auto_ready"].any() and got["is_warm"].any()
    assert (got["fire_up"] > 0).sum() + (got["fire_dn"] > 0).sum() > 10
    assert_same(got, pine_reference(d, 0.001))


def test_matches_reference_non_default_settings(cache):
    d = cache.iloc[2 * 1440 : 7 * 1440].reset_index(drop=True)
    d = with_holes(d, [(3000, 3040)])
    kw = dict(
        win1=0, win2=3, win3=3, win4=30, alpha=0.4, benchMin=600, fastMin=0, todDays=3,
        rkMild=4, rkStrong=2, rkExt=1, calibDays=3, flMild=2.0, flStrong=3.5, flExt=4.0,
        cooldownMin=5, escalate=1.2,
    )  # fmt: skip
    got = smd51(d, tz="America/New_York", mintick=0.001, **kw)
    assert set(np.unique(got["win_up"])) <= {0, 3, 30}  # win1 off, win3 merged into win2
    assert_same(got, pine_reference(d, 0.001, tz="America/New_York", **kw))


# =============================================================================================
# 2. Invariants
# =============================================================================================


def _blocks(t: np.ndarray):
    ts = pd.to_datetime(t, unit="ms", utc=True)
    key = (ts.floor("D").asi8, (ts.hour * 2 + ts.minute // 30).to_numpy())
    new = np.ones(len(t), dtype=bool)
    new[1:] = (key[0][1:] != key[0][:-1]) | (key[1][1:] != key[1][:-1])
    return np.flatnonzero(new)


def test_no_score_before_twelve_half_hours(fx, cache_out, cache):
    for bars, out in ((fx, smd51(fx)), (cache, cache_out)):
        starts = _blocks(bars["t"].to_numpy())
        first = int(np.flatnonzero(out["bench"].notna())[0])
        # 12 finished half-hours; the 12th is closed by the 13th block's first bar
        assert first == starts[12] + 1
        pre = out.iloc[:first]
        assert (pre["score_up"] == 0).all() and (pre["score_dn"] == 0).all()
        assert (pre["fire_up"] == 0).all() and (pre["fire_dn"] == 0).all()
    assert first >= 6 * 60  # the cache starts on a half-hour: exactly 6 h + 1 bar


def _assert_new_extreme(bars, out):
    h = bars["h"].to_numpy()
    lo = bars["l"].to_numpy()
    for side, ext in (("up", h), ("dn", lo)):
        for i in np.flatnonzero(out[f"fire_{side}"].to_numpy() > 0):
            wb = int(out[f"win_{side}"].iat[i])
            assert wb >= 1
            n = min(wb - 1, i)  # no breaks in these bars
            if n == 0:
                continue
            prev = ext[i - n : i]
            assert (ext[i] > prev.max()) if side == "up" else (ext[i] < prev.min())


def test_fire_sets_new_window_extreme(fx, cache, cache_out):
    assert np.all(np.diff(cache["t"].to_numpy()) == 60000)
    _assert_new_extreme(fx, smd51(fx))
    _assert_new_extreme(cache, cache_out)


def test_cooldown(cache_out):
    for side in ("up", "dn"):
        tier = cache_out[f"tier_{side}"].to_numpy()
        fire = cache_out[f"fire_{side}"].to_numpy()
        score = cache_out[f"score_{side}"].to_numpy()
        assert np.all((fire == 0) | (fire == tier))
        last = None
        for i in np.flatnonzero(tier > 0):
            if fire[i] > 0:
                if last is not None and i - last <= 30:
                    assert fire[i] > fire[last] or score[i] >= 1.5 * score[last]
                last = i
            else:  # suppressed: inside cooldown, tier did not rise, score did not grow 1.5x
                assert last is not None and i - last <= 30
                assert tier[i] <= fire[last] and score[i] < 1.5 * score[last]


def test_tier_order_and_auto_warmup(cache, cache_out):
    out = cache_out
    assert (out["th_ext"] >= out["th_strong"]).all()
    assert (out["th_strong"] >= out["th_mild"]).all()
    assert (out["th_mild"] >= 3.0).all() and (out["th_strong"] >= 4.0).all()
    assert (out["th_ext"] >= 5.0).all()
    ready = out["auto_ready"].to_numpy()
    k = int(np.argmax(ready))
    assert ready[k:].all() and not ready[:k].any()
    pre = out.iloc[:k]
    assert (pre["th_mild"] == 3.0).all() and (pre["th_strong"] == 4.0).all()
    assert (pre["th_ext"] == 5.0).all()
    # auto tiers start on the 2nd bar of the day after the 3rd day with >= 6 scored half-hours
    ts = pd.to_datetime(cache["t"], unit="ms", utc=True)
    assert ts.iat[k].hour == 0 and ts.iat[k].minute == 1
    blocks = pd.DataFrame(
        {"day": ts.dt.floor("D"), "blk": ts.dt.floor("30min"), "b": out["bench"].notna()}
    )
    per_day = blocks[blocks.b].groupby("day")["blk"].nunique()
    full_days = per_day[(per_day.index < ts.iat[k].floor("D")) & (per_day >= 6)]
    assert len(full_days) == 3
    assert out["th_ext"].iloc[k:].nunique() > 1  # the tiers float once auto


def test_fixed_mode_constant(cache):
    out = smd51(cache.iloc[: 6 * 1440], thMode="fixed", flMild=4.5, flStrong=6.5, flExt=9.5)
    assert (out["th_mild"] == 4.5).all() and (out["th_strong"] == 6.5).all()
    assert (out["th_ext"] == 9.5).all() and not out["auto_ready"].any()


def test_unknown_input_rejected(fx):
    with pytest.raises(TypeError):
        smd51(fx, cooldown=5)


# =============================================================================================
# 3. One bar longhand: fixture bar 451 (2026-10-04 22:16 UTC), extreme-sized UP move on the
#    5-minute window, scored but held back by the cooldown after the 22:14 extreme up signal.
# =============================================================================================


def test_one_bar_longhand(fx):
    out = smd51(fx)
    i = 451
    assert fx.t.iat[i] == 1791152160000
    o, h, lo, c = (fx[k].to_numpy() for k in "ohlc")
    tr = [h[0] - lo[0]] + [
        max(h[j] - lo[j], abs(h[j] - c[j - 1]), abs(lo[j] - c[j - 1])) for j in range(1, len(fx))
    ]

    def bench_at(j):
        # half-hours finished before bar j's open; on the first bar of a half-hour the one that
        # just ended is not in yet (it is closed by that bar's own commit)
        start = fx.t.iat[j] - fx.t.iat[j] % 1_800_000
        if start == fx.t.iat[j]:
            start -= 1_800_000
        before = fx[fx.t < start]
        meds = [
            statistics.median(tr[k] for k in g.index)
            for _, g in before.groupby(before.t // 1_800_000)
        ]
        loc_day = statistics.median(meds[-48:])
        loc_fast = statistics.median(tr[j - 120 : j])  # ta.median(trC, 120)[1]
        return max(loc_day, 0.8 * loc_fast, 0.001)  # one day of data: no time-of-day factor

    b = [bench_at(j) for j in range(i - 59, i + 1)]
    assert out["bench"].iat[i] == pytest.approx(b[-1], rel=1e-14)

    scores = {}
    for wb in (1, 5, 15, 60):
        n = wb - 1
        if n == 0:
            ref_lo = min(o[i], c[i - 1])
            ok = True
        else:
            ref_lo = min(o[i], lo[i - n : i].min())
            ok = h[i] > h[i - n : i].max()
        s2 = sum(x * x for x in b[60 - wb :])
        scale = math.sqrt(s2 / wb) * wb**0.33
        scores[wb] = (h[i] - ref_lo) / scale if ok else 0.0
    assert max(scores.values()) == scores[5]
    assert out["score_up"].iat[i] == pytest.approx(scores[5], rel=1e-12)
    assert out["win_up"].iat[i] == 5
    assert out["tier_up"].iat[i] == 3 and out["fire_up"].iat[i] == 0  # cooldown
    assert out["fire_up"].iat[449] == 3 and out["score_up"].iat[i] < 1.5 * out["score_up"].iat[449]
