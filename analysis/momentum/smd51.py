"""Sharp Move Detector v5.1 (TradingView Pine v6) -- Python port of the detection engine, run on 1m bars.

Source: the owner's SMD_v5.1.pine (625 lines). Ported: `f_bars` (Pine L209-210), `f_window`
(L212-229) and `f_engine` (L236-429), on a chart timeframe of 60 s. Not ported: the v5.1 wrapper that
pulls 1m bars into a slower chart (L438-482; we feed 1m bars directly), visuals, the table, alerts,
and the "price where an extreme would fire" readouts (upAt / dnAt, L227-228 and L359-360), which feed
nothing else.

    from analysis.momentum.smd51 import smd51
    out = smd51(bars)            # bars: t (open, int ms UTC), o, h, l, c; 1m, oldest first

PINE SEMANTICS THIS PORT REPRODUCES (Pine line numbers in brackets)

Execution model
  - Every historical bar is confirmed, so `commit` [L362, L443-444] is true on every bar. The engine
    first computes the bar's readings (benchmark, scores, tiers, fire) from the `var` state as it
    stood at the bar's open, i.e. built through bar i-1, and only then advances the state [L362-428].
  - The state only moves on the first bar of a new half-hour block [L363-415] (plus the per-bar
    curVals / curMax / cooldown updates [L417-428]). Consequence, reproduced exactly: on the FIRST bar
    of a block the benchmark still excludes the half-hour that just ended (that block is closed by this
    bar's own commit), and on the FIRST bar of a day the tiers are still the previous day's.
  - Pine returns thMild / thStrong / thExt / autoReady AFTER the commit [L429]; this port reports the
    values USED for the bar's tiers (before the commit). The two differ only on the first bar of a day.
  - bar_index is 0 on the first bar fed [L266, L314, L323, L353].

Time, slots, breaks
  - Chart timeframe 60 s: windows wb = min(1440, max(1, round(minutes))) [L209-210]; windows that
    collapse onto an earlier one's bar count are switched off (wb = 0) [L242-248].
  - Half-hour slots: slotSec = 1800, nslots = 48 [L251-252]; slot and dayKey from the bar OPEN time
    in `tz` [L259-261] (TradingView's BINANCE perps use UTC, the default here).
  - Session break: time - time[1] > max(1.5 bars, 30 min) = 1,800,000 ms, strictly greater [L264].
    sinceBreak = ta.barssince(isBreak), or bar_index before the first break [L265-266].
  - True range: h - l on the first bar and on a break bar, else the classic true range [L269].

Benchmark [L309-323]
  - lv = slotLvl[slot]; isWarm needs normAll and lv both non-na and > 0 (a comparison with na is
    false); todF = lv / normAll when warm, else 1.0.
  - locFast = medFast[1], with medFast = ta.median(trC, fastLen), only once bar_index >= fastLen.
  - base = locDay, or max(locDay, fastW * locFast); benchRaw = max(lv, base * min(1, todF)) when
    warm; bench = max(benchRaw, mintick); na stays na throughout.
  - benchRun = ta.barssince(na(bench)), or bar_index + 1 if bench was never na: the number of bars in
    a row, ending with this one, that have a benchmark (0 when this bar has none).

Window score, f_window [L212-229] -- evaluated on EVERY bar for all four windows, switched off or not
  - n = max(0, min(wb - 1, sinceBreak)); nn = max(n, 1); pHH = ta.highest(high[1], nn) (= max of the
    n previous highs, never across a break since n <= sinceBreak); s2 = math.sum(bench2, n + 1).
  - live = wb > 0 and bench non-na and benchRun > n; solo = n == 0.
  - refHi / refLo: open on a solo bar right after a break (or bar 0), max/min(open, close[1]) on other
    solo bars, max(open, pHH) / min(open, pLL) otherwise.
  - upOk = solo or high > pHH (a new window high); scale = sqrt(s2 / (n+1)) * (n+1)^alpha when live
    and s2 > 0; up = (high - refLo) / scale, else 0.0. Down mirrors it.
  - When live, every bench2 inside math.sum's window is non-na (benchRun > n), so na handling inside
    math.sum never matters here; likewise pHH/pLL are only read when n >= 1, when every high[1..n]
    exists. The one-bar window (wb = 1) is ALWAYS solo: it has no new-high condition.
  - Winning window: the first of u1, u2, u3, u4 that equals the max, in that order [L339-342];
    pct = 100 * move / (high - move) [L343-344].

Tiers and cooldown [L350-356, L421-428]
  - tier = 3 / 2 / 1 / 0 on score >= thExt / thStrong / thMild.
  - cdBars = max(1, round(cooldownMin)) bars (counted in BARS, not minutes; 0 = off). A fire needs
    tier > 0 and (outside cooldown, or tier > last tier, or score >= escalate * last score); every fire,
    escalations included, resets the direction's last bar / tier / score.

Bookkeeping on a new block [L363-415]
  - The ended block's median true range (array.median, mean of the two middle values when even) goes
    into that slot's ring of todDays values; once the ring holds >= 3 (MIN_DAYS) values the slot's norm
    is the median of the ring's non-na entries (= the last min(count, todDays) medians).
  - recentMeds keeps the last memSlots (= max(12, round(benchMin / 30)) = 48) block medians; locDay is
    their median once there are >= 12 (NEED_SLOTS), else na.
  - curMax (best max(scoreUp, scoreDn) over the block's bars that HAD a benchmark, starting at 0.0) is
    pushed to dayBlocks when the block had any such bar (curHas).
  - On a new dayKey: normAll = median of the non-na slot norms if there are >= max(3, floor(48/4)) = 12
    of them, else na; a day with >= 6 (MIN_BLOCKS) blocks pushes its rk-th largest block score (sorted
    descending, index min(rk, nb) - 1) to each ring (capped at calibDays, oldest shifted out);
    dayBlocks clears; in auto mode with >= 3 (CAL_MIN) ring days the tiers become the ring medians,
    floored by the minimums and by the tier below.
  - The first bar fed is a new block AND a new day (curSlot = curDay = -1), so its commit runs the
    new-day refresh on empty state.

Pine library behaviour checked on TradingView (BINANCE:BTCUSDT.P 1m, probe script, 2026-12-18)
  - ta.median with an even length returns the mean of the two middle values (same as array.median);
    na values inside ta.median and math.sum are skipped (the window takes the last `length` non-na
    values). trC is never na and bench2 is never na inside a live window, so neither case arises.
  - ta.highest and math.sum with a length that changes bar to bar equal a plain loop over the last
    `length` values (math.sum differed from the loop by one ulp: its summation order is not a plain
    loop; this port's sums can differ from TradingView's at the 1e-16 relative level for the same
    reason, which can only matter on an exact threshold tie).

syminfo.mintick: pass `mintick=`; if omitted it is inferred from the prices as the largest tick that
divides every price step: the fewest decimals d (0..10) at which every price is an integer, then the
gcd of the gaps between the distinct integer prices, times 10^-d. On 1m crypto bars the result is the
exchange tick (VVVUSDT: 0.001). It only enters as the benchmark's floor (bench >= mintick, L318).

Speed: vectorized per window (rolling max / sum over the fixed window length, per-segment prefixes
near breaks), with Python loops only over half-hour blocks and over bars that reach a tier.
Measured 2026-12-18: VVVUSDT 1m, 288,000 bars (2026-06-01 to 2026-12-17) in 0.76 s.

Checked by tests/test_smd51.py against a literal per-bar reference engine written from the Pine
(every column, every bar, default and non-default settings, with session breaks cut into real bars).
Not yet checked against TradingView's own output for this port.
"""

from __future__ import annotations

import math
from collections import deque

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

DEFAULTS: dict = {
    "win1": 1,
    "win2": 5,
    "win3": 15,
    "win4": 60,
    "alpha": 0.33,
    "benchMin": 1440,
    "fastMin": 120,
    "fastW": 0.8,
    "useTod": True,
    "todDays": 10,
    "thMode": "auto",
    "rkMild": 8,
    "rkStrong": 3,
    "rkExt": 1,
    "calibDays": 10,
    "flMild": 3.0,
    "flStrong": 4.0,
    "flExt": 5.0,
    "cooldownMin": 30,
    "escalate": 1.5,
}

MIN_DAYS = 3  # L203
CAL_MIN = 3  # L204
MIN_BLOCKS = 6  # L205
NEED_SLOTS = 12  # L206
CHART_SEC = 60  # the engine runs on 1m bars

OUT_COLS = [
    "t",
    "score_up",
    "score_dn",
    "tier_up",
    "tier_dn",
    "fire_up",
    "fire_dn",
    "win_up",
    "win_dn",
    "pct_up",
    "pct_dn",
    "th_mild",
    "th_strong",
    "th_ext",
    "bench",
    "tod_f",
    "auto_ready",
    "is_warm",
]


def _pround(x: float) -> int:
    """Pine math.round: nearest integer, ties up (all arguments here are >= 0)."""
    return int(math.floor(x + 0.5))


def f_bars(minutes: int, chart_sec: int = CHART_SEC) -> int:
    """L209-210."""
    return min(1440, max(1, _pround(minutes * 60.0 / chart_sec)))


def infer_mintick(df: pd.DataFrame) -> float:
    """Largest tick dividing every price step (see module docstring)."""
    px = np.unique(df[["o", "h", "l", "c"]].to_numpy(np.float64).ravel())
    px = px[np.isfinite(px)]
    if px.size == 0:
        raise ValueError("no finite prices to infer mintick from")
    for d in range(0, 11):
        sc = px * 10.0**d
        rs = np.round(sc)
        if np.all(np.abs(sc - rs) < 1e-6):
            ints = np.unique(rs.astype(np.int64))
            if ints.size < 2:
                return 10.0**-d
            return float(np.gcd.reduce(np.diff(ints))) / 10.0**d
    raise ValueError("could not infer mintick (prices have more than 10 decimals); pass mintick=")


def _median(vals) -> float:
    """Pine array.median: mean of the two middle values for an even count."""
    return float(np.median(np.asarray(vals, dtype=np.float64)))


def smd51(
    df: pd.DataFrame, *, tz: str = "UTC", mintick: float | None = None, **inputs
) -> pd.DataFrame:
    """Run the SMD v5.1 engine on 1-minute bars. Returns one row per input bar (columns: OUT_COLS)."""
    bad = set(inputs) - set(DEFAULTS)
    if bad:
        raise TypeError(f"unknown SMD inputs: {sorted(bad)}")
    p = {**DEFAULTS, **inputs}
    if p["thMode"] not in ("auto", "fixed"):
        raise ValueError("thMode must be 'auto' or 'fixed'")
    if mintick is None:
        mintick = infer_mintick(df)
    mintick = float(mintick)

    t = df["t"].to_numpy(np.int64)
    o = df["o"].to_numpy(np.float64)
    h = df["h"].to_numpy(np.float64)
    lo = df["l"].to_numpy(np.float64)
    c = df["c"].to_numpy(np.float64)
    N = len(t)
    if N == 0:
        return pd.DataFrame(columns=OUT_COLS)
    if np.any(np.diff(t) <= 0):
        raise ValueError("bars must be strictly increasing in t")
    idx = np.arange(N)

    # ---------------------------------------------------------------- constants (L237-257)
    chart_sec = CHART_SEC
    bar_ms = chart_sec * 1000
    wb1 = f_bars(p["win1"]) if p["win1"] > 0 else 0
    wb2r = f_bars(p["win2"]) if p["win2"] > 0 else 0
    wb3r = f_bars(p["win3"]) if p["win3"] > 0 else 0
    wb4r = f_bars(p["win4"]) if p["win4"] > 0 else 0
    wb2 = 0 if wb2r == wb1 else wb2r
    wb3 = 0 if (wb3r == wb1 or wb3r == wb2) else wb3r
    wb4 = 0 if (wb4r == wb1 or wb4r == wb2 or wb4r == wb3) else wb4r
    wbs = (wb1, wb2, wb3, wb4)

    slot_sec = max(1800, chart_sec)
    nslots = max(1, math.ceil(86400.0 / slot_sec))
    mem_slots = max(NEED_SLOTS, _pround(p["benchMin"] * 60.0 / slot_sec))
    fast_len = min(1440, max(10, _pround(p["fastMin"] * 60.0 / chart_sec)))
    use_fast = p["fastMin"] > 0 and p["fastW"] > 0
    cd_bars = max(1, _pround(p["cooldownMin"] * 60.0 / chart_sec)) if p["cooldownMin"] > 0 else 0
    tod_ok = bool(p["useTod"]) and chart_sec < 86400
    tod_days = int(p["todDays"])
    alpha = float(p["alpha"])
    fast_w = float(p["fastW"])

    # ---------------------------------------------------------------- time, slots, breaks (L259-269)
    ts = pd.DatetimeIndex(pd.to_datetime(t, unit="ms", utc=True))
    if tz != "UTC":
        ts = ts.tz_convert(tz)
    sec_of_day = ts.hour.to_numpy() * 3600 + ts.minute.to_numpy() * 60 + ts.second.to_numpy()
    slot = np.minimum(sec_of_day // slot_sec, nslots - 1).astype(np.int64)
    day_key = (ts.year.to_numpy() * 10000 + ts.month.to_numpy() * 100 + ts.day.to_numpy()).astype(
        np.int64
    )

    is_break = np.zeros(N, dtype=bool)
    is_break[1:] = (t[1:] - t[:-1]) > max(1.5 * bar_ms, 1800000.0)
    last_brk = np.maximum.accumulate(np.where(is_break, idx, 0))
    since_break = idx - last_brk  # barssince(isBreak), or bar_index before the first break

    pc = np.empty(N)
    pc[0] = np.nan
    pc[1:] = c[:-1]
    first = is_break.copy()
    first[0] = True
    with np.errstate(invalid="ignore"):
        tr_full = np.maximum(np.maximum(h - lo, np.abs(h - pc)), np.abs(lo - pc))
    tr = np.where(first, h - lo, tr_full)

    # ---------------------------------------------------------------- fast memory (L313-314)
    med_fast = pd.Series(tr).rolling(fast_len, min_periods=fast_len).median().to_numpy()
    loc_fast = np.full(N, np.nan)
    if use_fast and N > fast_len:
        loc_fast[fast_len:] = med_fast[fast_len - 1 : N - 1]

    # ---------------------------------------------------------------- half-hour blocks
    new_blk = np.ones(N, dtype=bool)
    new_blk[1:] = (slot[1:] != slot[:-1]) | (day_key[1:] != day_key[:-1])
    starts = np.flatnonzero(new_blk)
    ends = np.r_[starts[1:], N]
    B = len(starts)
    blk_id = np.cumsum(new_blk) - 1
    blk_slot = slot[starts]
    blk_day = day_key[starts]
    blk_med = np.array([_median(tr[s:e]) for s, e in zip(starts, ends)])

    # Pass 1: benchmark state (independent of scores). pre_* = state at the block's first bar
    # (before its commit), post_* = state for the block's other bars.
    rings = [deque(maxlen=tod_days) for _ in range(nslots)]
    slot_lvl = np.full(nslots, np.nan)
    recent: deque = deque(maxlen=mem_slots)
    loc_day = np.nan
    norm_all = np.nan
    cur_day = -1
    pre = np.empty((3, B))
    post = np.empty((3, B))
    need_lv = max(3, math.floor(nslots / 4.0))
    for b in range(B):
        sl = blk_slot[b]
        pre[0, b], pre[1, b], pre[2, b] = loc_day, norm_all, slot_lvl[sl]
        if b > 0:  # close the block that just ended (L365-383)
            ps = blk_slot[b - 1]
            m = blk_med[b - 1]
            ring = rings[ps]
            ring.append(m)
            if len(ring) >= MIN_DAYS:
                slot_lvl[ps] = _median(ring)
            recent.append(m)
            loc_day = _median(recent) if len(recent) >= NEED_SLOTS else np.nan
        if blk_day[b] != cur_day:  # L387-393
            okv = slot_lvl[~np.isnan(slot_lvl)]
            norm_all = _median(okv) if okv.size >= need_lv else np.nan
        cur_day = blk_day[b]
        post[0, b], post[1, b], post[2, b] = loc_day, norm_all, slot_lvl[sl]

    st = post[:, blk_id]
    st[:, starts] = pre
    loc_day_b, norm_all_b, lv_b = st[0], st[1], st[2]

    # ---------------------------------------------------------------- benchmark per bar (L309-323)
    lv = lv_b if tod_ok else np.full(N, np.nan)
    with np.errstate(invalid="ignore", divide="ignore"):
        is_warm = tod_ok & (~np.isnan(norm_all_b)) & (norm_all_b > 0) & (~np.isnan(lv)) & (lv > 0)
        tod_f = np.where(is_warm, lv / norm_all_b, 1.0)
        base = np.where(
            np.isnan(loc_day_b),
            np.nan,
            np.where(np.isnan(loc_fast), loc_day_b, np.maximum(loc_day_b, fast_w * loc_fast)),
        )
        bench_raw = np.where(
            np.isnan(base),
            np.nan,
            np.where(is_warm, np.maximum(lv, base * np.minimum(1.0, tod_f)), base),
        )
    bench = np.where(np.isnan(bench_raw), np.nan, np.maximum(bench_raw, mintick))
    bench2 = bench * bench
    valid = ~np.isnan(bench)
    last_na = np.maximum.accumulate(np.where(~valid, idx, -1))
    bench_run = np.where(valid, idx - last_na, 0)

    # segment starts (bar 0 and every break bar): windows never reach across them
    seg_starts = np.flatnonzero(first)

    # ---------------------------------------------------------------- f_window (L212-229)
    def window(wb: int):
        n = np.maximum(0, np.minimum(wb - 1, since_break))
        solo = n == 0
        p_hh = np.full(N, np.nan)
        p_ll = np.full(N, np.nan)
        L = wb - 1
        if L >= 1:
            full = since_break >= L  # n == L
            if N > L:
                vmax = sliding_window_view(h, L).max(axis=1)  # row j = max(h[j .. j+L-1])
                vmin = sliding_window_view(lo, L).min(axis=1)
                fi = np.flatnonzero(full)
                p_hh[fi] = vmax[fi - L]
                p_ll[fi] = vmin[fi - L]
            for s in seg_starts:  # 1 <= n < L: the window starts at the segment's first bar
                k = min(L, N - s)
                if k < 2:
                    continue
                cmx = np.maximum.accumulate(h[s : s + k - 1])
                cmn = np.minimum.accumulate(lo[s : s + k - 1])
                p_hh[s + 1 : s + k] = cmx
                p_ll[s + 1 : s + k] = cmn
        with np.errstate(invalid="ignore"):
            solo_hi = np.where(since_break == 0, o, np.maximum(o, pc))
            solo_lo = np.where(since_break == 0, o, np.minimum(o, pc))
            ref_hi = np.where(solo, solo_hi, np.maximum(o, p_hh))
            ref_lo = np.where(solo, solo_lo, np.minimum(o, p_ll))
            up_ok = solo | (h > p_hh)
            dn_ok = solo | (lo < p_ll)
        live = (wb > 0) & valid & (bench_run > n)
        s2 = np.full(N, np.nan)
        if wb > 0:
            full_n = n == wb - 1
            if N >= wb:
                sums = sliding_window_view(bench2, wb).sum(axis=1)  # row j = sum(b2[j .. j+wb-1])
                fi = np.flatnonzero(full_n & (idx >= wb - 1))
                s2[fi] = sums[fi - (wb - 1)]
            for i in np.flatnonzero(~full_n & live):
                s2[i] = bench2[i - n[i] : i + 1].sum()
        with np.errstate(invalid="ignore"):
            ok = live & (s2 > 0)
            scale = np.where(ok, np.sqrt(s2 / (n + 1)) * np.power(n + 1.0, alpha), np.nan)
            has = ~np.isnan(scale)
            up = np.where(has & up_ok, (h - ref_lo) / scale, 0.0)
            dn = np.where(has & dn_ok, (ref_hi - lo) / scale, 0.0)
        return up, dn, h - ref_lo, ref_hi - lo

    res = [window(wb) for wb in wbs]
    U = np.vstack([r[0] for r in res])
    D = np.vstack([r[1] for r in res])
    MU = np.vstack([r[2] for r in res])
    MD = np.vstack([r[3] for r in res])
    score_up = U.max(axis=0)
    score_dn = D.max(axis=0)

    def winner(S, score, M):
        win = np.zeros(N, dtype=np.int64)
        move = np.zeros(N)
        pending = score > 0
        for k in range(4):  # first window, in order, whose score equals the max (L339-342)
            hit = pending & (S[k] == score) if k < 3 else pending
            win[hit] = wbs[k]
            move[hit] = M[k][hit]
            pending &= ~hit
        return win, move

    win_up, move_up = winner(U, score_up, MU)
    win_dn, move_dn = winner(D, score_dn, MD)
    with np.errstate(invalid="ignore", divide="ignore"):
        pct_up = np.where(h - move_up > 0, 100.0 * move_up / (h - move_up), 0.0)
        pct_dn = np.where(lo + move_dn > 0, 100.0 * move_dn / (lo + move_dn), 0.0)

    # ---------------------------------------------------------------- Pass 2: tiers state (L384-410)
    key = np.where(valid, np.maximum(score_up, score_dn), 0.0)
    cur_max = np.maximum(np.maximum.reduceat(key, starts), 0.0)
    cur_has = np.logical_or.reduceat(valid, starts)
    fl_m, fl_s, fl_e = float(p["flMild"]), float(p["flStrong"]), float(p["flExt"])
    th = [fl_m, max(fl_s, fl_m), max(fl_e, fl_s, fl_m)]
    auto_ready = False
    day_blocks: list[float] = []
    r_m: list[float] = []
    r_s: list[float] = []
    r_e: list[float] = []
    th_pre = np.empty((4, B))
    th_post = np.empty((4, B))
    cur_day = -1
    rk = (int(p["rkMild"]), int(p["rkStrong"]), int(p["rkExt"]))
    calib = int(p["calibDays"])
    auto = p["thMode"] == "auto"
    for b in range(B):
        th_pre[:, b] = (th[0], th[1], th[2], auto_ready)
        if b > 0 and cur_has[b - 1]:
            day_blocks.append(float(cur_max[b - 1]))
        if blk_day[b] != cur_day:
            nb = len(day_blocks)
            if nb >= MIN_BLOCKS:
                sb = sorted(day_blocks, reverse=True)
                r_m.append(sb[min(rk[0], nb) - 1])
                r_s.append(sb[min(rk[1], nb) - 1])
                r_e.append(sb[min(rk[2], nb) - 1])
                if len(r_m) > calib:
                    r_m.pop(0)
                    r_s.pop(0)
                    r_e.pop(0)
            day_blocks.clear()
            if auto and len(r_m) >= CAL_MIN:
                th[0] = max(_median(r_m), fl_m)
                th[1] = max(_median(r_s), fl_s, th[0])
                th[2] = max(_median(r_e), fl_e, th[1])
                auto_ready = True
        cur_day = blk_day[b]
        th_post[:, b] = (th[0], th[1], th[2], auto_ready)
    thb = th_post[:, blk_id]
    thb[:, starts] = th_pre
    th_mild, th_strong, th_ext, auto_b = thb[0], thb[1], thb[2], thb[3].astype(bool)

    # ---------------------------------------------------------------- tiers and cooldown (L350-356)
    def tiers(score):
        return np.where(
            score >= th_ext, 3, np.where(score >= th_strong, 2, np.where(score >= th_mild, 1, 0))
        ).astype(np.int64)

    tier_up = tiers(score_up)
    tier_dn = tiers(score_dn)
    esc = float(p["escalate"])

    def cooldown(tier, score):
        fire = np.zeros(N, dtype=np.int64)
        last_bar = None
        last_tier = 0
        last_score = 0.0
        for i in np.flatnonzero(tier > 0):
            tr_i = int(tier[i])
            sc = float(score[i])
            cool = cd_bars > 0 and last_bar is not None and i - last_bar <= cd_bars
            if (not cool) or tr_i > last_tier or sc >= esc * last_score:
                fire[i] = tr_i
                last_bar, last_tier, last_score = int(i), tr_i, sc
        return fire

    fire_up = cooldown(tier_up, score_up)
    fire_dn = cooldown(tier_dn, score_dn)

    return pd.DataFrame(
        {
            "t": t,
            "score_up": score_up,
            "score_dn": score_dn,
            "tier_up": tier_up,
            "tier_dn": tier_dn,
            "fire_up": fire_up,
            "fire_dn": fire_dn,
            "win_up": win_up,
            "win_dn": win_dn,
            "pct_up": pct_up,
            "pct_dn": pct_dn,
            "th_mild": th_mild,
            "th_strong": th_strong,
            "th_ext": th_ext,
            "bench": bench,
            "tod_f": tod_f,
            "auto_ready": auto_b,
            "is_warm": is_warm,
        }
    )
