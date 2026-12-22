"""Review rebuild: the account, stepped a minute at a time. Own code, from packet sections 2 and 3.

- at most `slots` trades open; an alert with no free slot is skipped, never queued
- a trade bought in minute m is sold at the close of minute m+10; its slot is free from minute m+11
- coins alerting in the same minute are taken in the order of `rank` (random unless given)
- every open trade is marked at the worst price of the minute, all at once, for the drawdown
- loss switch: after a trade closes `loss` % or more down after costs, no new buy for `hours`
"""

from __future__ import annotations

import numpy as np

from analysis.momentum.review import rb_core as rc


def simulate(
    t: np.ndarray,
    symbol: np.ndarray,
    ret: np.ndarray,
    worst: np.ndarray,
    *,
    rank: np.ndarray | None = None,
    seed: int = 0,
    slots: int = 3,
    frac: float = 0.10,
    start: float = 10_000.0,
    compound: bool = False,
    loss: float | None = None,
    hours: float = 24.0,
    one_per_coin: bool = False,
    first_path_minute: int = 0,
    watch_all: bool = False,
) -> dict:
    """One pass over the alerts.

    t      alert minute (ms); symbol; ret = % result after costs
    worst  (n, 11) worst mark of the trade in % of its size for minutes m .. m+10, costs taken off
    watch_all  the loss switch reads the result of every alert, taken or skipped (a variant, not the
               packet's rule): which coins hold the slots then has no say in when it trips
    """
    n = len(t)
    if rank is None:
        rank = np.random.default_rng(seed).random(n)
    order = np.lexsort((rank, t))
    hold_ms = rc.HOLD * rc.MIN
    bal = start
    open_ = []  # (exit minute ms, alert index, size)
    pause_until = -1
    taken, sizes = [], []
    closed_at, closed_pnl = [], []
    skipped_pause = skipped_full = skipped_coin = 0
    seen_at = (
        np.sort(t[ret <= -loss] + hold_ms) if (watch_all and loss is not None) else np.array([])
    )
    seen = 0
    for i in order:
        ti = t[i]
        while seen < len(seen_at) and seen_at[seen] < ti:
            pause_until = max(pause_until, int(seen_at[seen]) + rc.MIN + int(hours * 3_600_000))
            seen += 1
        if open_:
            open_.sort()
            while open_ and open_[0][0] < ti:
                ex, j, size = open_.pop(0)
                pnl = size * ret[j] / 100
                bal += pnl
                closed_at.append(ex)
                closed_pnl.append(pnl)
                if loss is not None and ret[j] <= -loss:
                    pause_until = max(pause_until, ex + rc.MIN + int(hours * 3_600_000))
        if ti < pause_until:
            skipped_pause += 1
            continue
        if len(open_) >= slots:
            skipped_full += 1
            continue
        if one_per_coin and any(symbol[j] == symbol[i] for _, j, _ in open_):
            skipped_coin += 1
            continue
        size = frac * (bal if compound else start)
        open_.append((ti + hold_ms, i, size))
        taken.append(i)
        sizes.append(size)
    for ex, j, size in sorted(open_):
        pnl = size * ret[j] / 100
        bal += pnl
        closed_at.append(ex)
        closed_pnl.append(pnl)

    taken = np.array(taken, dtype=np.int64)
    sizes = np.array(sizes)
    out = {
        "ret_pct": (bal / start - 1) * 100,
        "n": len(taken),
        "avg": float(ret[taken].mean()) if len(taken) else float("nan"),
        "taken": taken,
        "sizes": sizes,
        "skipped_full": skipped_full,
        "skipped_pause": skipped_pause,
        "skipped_coin": skipped_coin,
    }
    if not len(taken):
        out.update(dd_peak=0.0, dd_start=0.0)
        return out

    # the worst simultaneous mark of every minute with a trade open
    steps = np.arange(first_path_minute, rc.HOLD + 1)
    minutes = (t[taken][:, None] + steps[None, :] * rc.MIN).ravel()
    marks = (sizes[:, None] * worst[taken][:, first_path_minute : rc.HOLD + 1] / 100).ravel()
    uniq, inv = np.unique(minutes, return_inverse=True)
    mark = np.bincount(inv, weights=marks, minlength=len(uniq))
    ca, cp = np.array(closed_at), np.array(closed_pnl)
    o = np.argsort(ca, kind="stable")
    ca, cum = ca[o], start + np.cumsum(cp[o])
    peaks = np.maximum.accumulate(np.concatenate([[start], cum]))
    bal_series = np.concatenate([[start], cum])
    k = np.searchsorted(ca, uniq, side="left")  # trades closed strictly before this minute
    equity = bal_series[k] + mark
    out["dd_peak"] = float(np.max((peaks[k] - equity) / peaks[k]) * 100)
    out["dd_start"] = float(np.max(peaks[k] - equity) / start * 100)
    out["dd_peak"] = max(out["dd_peak"], 0.0)
    out["dd_start"] = max(out["dd_start"], 0.0)
    return out


def worst_marks(side_down: bool, entry: np.ndarray, lo: np.ndarray, hi: np.ndarray) -> np.ndarray:
    """Worst mark of each minute m .. m+10 in % of size, round-trip cost taken off."""
    if side_down:
        return (lo[:, : rc.HOLD + 1] / entry[:, None] - 1) * 100 - rc.COST
    return -(hi[:, : rc.HOLD + 1] / entry[:, None] - 1) * 100 - rc.COST


def many(draws: int, **kw) -> dict:
    """The middle of `draws` random same-minute orders."""
    runs = [simulate(seed=s, **kw) for s in range(draws)]
    keys = ("ret_pct", "dd_peak", "dd_start", "n", "avg")
    med = {k: float(np.median([r[k] for r in runs])) for k in keys}
    med["ret_lo"], med["ret_hi"] = (
        float(np.percentile([r["ret_pct"] for r in runs], q)) for q in (5, 95)
    )
    med["dd_lo"], med["dd_hi"] = (
        float(np.percentile([r["dd_start"] for r in runs], q)) for q in (5, 95)
    )
    med["runs"] = runs
    return med
