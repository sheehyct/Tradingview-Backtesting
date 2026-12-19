"""TVB-49 scalp view: the same spike alerts, faded with a timed exit minutes later, by coin group.

Owner request 2026-12-18 (after the first read of the 15m-4h study): "see the results more how I would
trade it myself ... a scalpel timed exit ... 1, 2, 3, 5, 10, 15 minutes", and "split the results by
coin ... majors vs alts, if the consistently higher liquidity alts perform better or worse".

This view is POST-HOC relative to the main study (it was asked for after the 1h tables were read). Its
own definitions below were fixed and committed BEFORE any of its numbers were read. No costs.

THE EVENTS  exactly the scanner alerts spike_fade_study already replayed (events_<venue>.parquet).
Nothing about the alert changes here; only the exit and the grouping do.

THE TRADE  a fader: short an up-spike, buy a down-spike, one exit rule: time.
- hand entry (LEAD view) = the CLOSE of the alert minute: a trader who sees the alert and is filled
  within the minute. Hold N minutes = exit at the close exactly N minutes later.
- fast entry = the alert line itself (the open, if that minute opened beyond the line): a fill at the
  instant of the alert. The alert lands somewhere inside its minute, so "hold N" here ends between N
  and N+1 minutes after the alert; a hold of 0 = out at the close of the alert minute.
- holds: 1, 2, 3, 5, 10, 15 minutes. A hold is measured only where the bars are fine enough: all six
  on 1m bars; 5 / 10 / 15 on Hyperliquid 5m bars (there the hand entry is the 5m bar's close, up to
  five minutes late, and is labeled so).
- fade return = the fader's return from entry to the exit close (+ = the fade worked).
- worst point (MAE) = the furthest price went against the fader between entry and exit. Hand entry:
  the minutes after the entry minute. Fast entry: from the alert minute on (its extreme came after the
  cross).
- best point (MFE, hand entry) = the furthest price went in the fader's favour before the exit.

THE BOOK VIEW  every alert traded at the same dollar size, no leverage, no fees, no funding: average
% per trade, the total on a fixed $1,000 per trade, and the deepest peak-to-trough of that running
total in time order. A sum of equal-size trades, not an account balance.

COIN GROUPS  (liquidity as a trader would have known it the day before; rank cutoffs are round
numbers set here, not tuned)
- liquidity(coin, day) = the MEDIAN daily dollar volume on the SAME venue over the 30 UTC days before
  that day (at least 10 of them present). Binance: quote volume. Hyperliquid: base volume x close.
- rank(coin, day) = its place that day among every coin of the study with a liquidity value.
- majors      = BTC, ETH, SOL (named).
- liquid alts = rank 25 or better, not a major.
- mid alts    = rank 26 to 75.
- thin alts   = rank 76 or worse.
- new listing = fewer than 10 prior days of volume.

SPLITS SHOWN  (nothing else is searched)
- side x hold, both entries.
- coin group x hold, per side, hand entry.
- size x hold, per side, hand entry: the spike's size at the alert minute (3-4x, 4-6x, 6x+ of the
  normal range). At the hand entry this is already known, so it is a usable split, not hindsight.
- month x hold (stability), hand entry.
- per coin: only the SPREAD across coins is reported (how many coins sit above / below zero); no coin
  is ranked or picked. Per-coin rows are in the JSON for inspection.

ADDED AFTER THE FIRST READ of this view (2026-12-18), to explain what it showed, labeled so in the
tables: the average of the 1 and 2 minute buys turned out to rest on ONE minute (2026-08-22 05:09 UTC,
124 coins alerting down together). So two views were added, no new exit and no new entry:
- coins spiking together: (a) the main study's breadth split (coins that fired the same way in the
  same 15m bar: lone, 2-4, 5+; counts the whole bar, so partly hindsight at the alert) and (b) the
  count a trader could see at the alert: coins that had fired the same way in the same 15m bar UP TO
  AND INCLUDING this alert's minute (first, 2-4, 5+).
- the book by UTC day: share of days the equal-size book finished up, the middle day, the worst and
  best day, and the worst single minute (every alert of that minute taken at once).

Ranges are 90% day-block bootstrap ranges (whole UTC days resampled; spikes cluster in time).

    uv run python -m analysis.momentum.spike_fade_scalp build --venue binance
    uv run python -m analysis.momentum.spike_fade_scalp report --venue binance
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).parent
EV = HERE / "data" / "spike_fade" / "events"
RESULTS = HERE / "results"
MIN = 60_000
DAY = 1440 * MIN
HOLDS = (1, 2, 3, 5, 10, 15)
MAJORS = ("BTC", "ETH", "SOL")
RANK_LIQUID, RANK_MID = 25, 75
LIQ_DAYS, LIQ_MIN_DAYS = 30, 10
GROUPS = ("majors", "liquid alts", "mid alts", "thin alts", "new listing")
SIZES = ("3-4x", "4-6x", "6x+")
SIDES = {"up": "fade UP-spikes (short)", "down": "fade DOWN-spikes (buy)"}
STAKE = 1000.0
rng = np.random.default_rng(49)


# ---------------------------------------------------------------- outcomes


def scalp_outcomes(sub: pd.DataFrame, ev: pd.DataFrame, res_min: int) -> pd.DataFrame:
    """Timed-exit outcomes for one coin's events on its sub-bars (columns t, o, h, l, c).

    Returns one row per event (same index as `ev`) with ret_b_N / mae_b_N / mfe_b_N (hand entry),
    ret_a_N / mae_a_N (fast entry) for each hold N the resolution allows, and ret_a_0.
    """
    sub = sub.sort_values("t").drop_duplicates("t").reset_index(drop=True)
    t, h, lo, c = (sub[x].to_numpy() for x in ("t", "h", "l", "c"))
    res = res_min * MIN
    trig = ev["t_trig"].to_numpy()
    j = np.searchsorted(t, trig)
    found = (j < len(t)) & (t[np.minimum(j, len(t) - 1)] == trig)
    j = np.where(found, j, 0)
    s = np.where(ev["side"].to_numpy() == "up", 1.0, -1.0)
    line = ev["line"].to_numpy()
    eb = np.where(found, c[j], np.nan)

    out = {"ret_a_0": np.where(found, (line - eb) / line * s, np.nan)}
    steps = max(HOLDS) // res_min
    # running worst / best points; a gap in the bars ends the event's usable holds
    ok = found.copy()
    adv = np.where(s > 0, h[j], lo[j])
    worst_a = (adv / line - 1) * s  # fast entry: the alert minute counts
    worst_b = np.zeros(len(ev))
    best_b = np.zeros(len(ev))
    by_step = {}
    for m in range(1, steps + 1):
        idx = j + m
        ok &= idx < len(t)
        idx = np.minimum(idx, len(t) - 1)
        ok &= t[idx] == trig + m * res
        adv = np.where(s > 0, h[idx], lo[idx])
        fav = np.where(s > 0, lo[idx], h[idx])
        worst_a = np.maximum(worst_a, (adv / line - 1) * s)
        worst_b = np.maximum(worst_b, (adv / eb - 1) * s)
        best_b = np.maximum(best_b, (1 - fav / eb) * s)
        by_step[m] = (ok.copy(), c[idx].copy(), worst_a.copy(), worst_b.copy(), best_b.copy())
    for n in HOLDS:
        if n % res_min:
            continue
        good, px, wa, wb, bb = by_step[n // res_min]
        out[f"ret_b_{n}"] = np.where(good, (eb - px) / eb * s, np.nan)
        out[f"ret_a_{n}"] = np.where(good, (line - px) / line * s, np.nan)
        out[f"mae_b_{n}"] = np.where(good, wb, np.nan)
        out[f"mae_a_{n}"] = np.where(good, wa, np.nan)
        out[f"mfe_b_{n}"] = np.where(good, bb, np.nan)
    return pd.DataFrame(out, index=ev.index)


# ---------------------------------------------------------------- coin groups


def liquidity_ranks(
    daily: dict[str, pd.DataFrame],
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """daily[coin]: columns t (UTC day open, ms) and dv (dollar volume). Returns (liq, rank, n_prior),
    each indexed by day with one column per coin, all as known BEFORE that day."""
    wide = pd.DataFrame(
        {coin: d.drop_duplicates("t").set_index("t")["dv"] for coin, d in daily.items()}
    )
    wide = wide.reindex(range(int(wide.index.min()), int(wide.index.max()) + 2 * DAY, DAY))
    n_prior = wide.notna().rolling(LIQ_DAYS, min_periods=1).sum().shift(1)
    liq = wide.rolling(LIQ_DAYS, min_periods=LIQ_MIN_DAYS).median().shift(1)
    rank = liq.rank(axis=1, ascending=False, method="first")
    return liq, rank, n_prior


def group_label(coin: str, rank: float, n_prior: float) -> str:
    if coin in MAJORS:
        return "majors"
    if not np.isfinite(rank) or not n_prior >= LIQ_MIN_DAYS:
        return "new listing"
    if rank <= RANK_LIQUID:
        return "liquid alts"
    if rank <= RANK_MID:
        return "mid alts"
    return "thin alts"


def add_groups(ev: pd.DataFrame, daily: dict[str, pd.DataFrame]) -> pd.DataFrame:
    liq, rank, n_prior = liquidity_ranks(daily)
    day = (ev["t_trig"] // DAY * DAY).to_numpy()
    coins = ev["coin"].to_numpy()

    def look(frame: pd.DataFrame) -> np.ndarray:
        rows = frame.index.get_indexer(day)
        cols = frame.columns.get_indexer(coins)
        vals = frame.to_numpy()[np.maximum(rows, 0), np.maximum(cols, 0)]
        return np.where((rows >= 0) & (cols >= 0), vals, np.nan)

    ev = ev.copy()
    ev["liq_usd"], ev["liq_rank"], ev["liq_days"] = look(liq), look(rank), look(n_prior)
    ev["group"] = [group_label(c_, r, n) for c_, r, n in zip(coins, ev["liq_rank"], ev["liq_days"])]
    return ev


# ---------------------------------------------------------------- build


def build_binance() -> pd.DataFrame:
    from analysis.binance_archive import load_klines

    ev = pd.read_parquet(EV / "events_binance.parquet")
    parts, daily = [], {}
    syms = ev.groupby("coin")["symbol"].first()
    for k, (coin, sym) in enumerate(syms.items(), 1):
        grp = ev[ev["coin"] == coin]
        parts.append(scalp_outcomes(load_klines(sym, "1m"), grp, 1))
        d1 = load_klines(sym, "1d")
        daily[coin] = pd.DataFrame({"t": d1["t"], "dv": d1["qv"]})
        if k % 25 == 0:
            print(f"  binance {k}/{len(syms)}", flush=True)
    ev = ev.join(pd.concat(parts))
    return add_groups(ev, daily)


def build_hyperliquid() -> pd.DataFrame:
    """1m-resolution events get every hold; 5m-resolution events get 5 / 10 / 15 (hand entry = the 5m
    bar's close). 15m-resolution events have no scalp exit and are dropped here."""
    from analysis.momentum.spike_fade_study import HL_SNAPSHOTS, load_hl

    ev = pd.read_parquet(EV / "events_hyperliquid.parquet")
    ev = ev[ev["res_min"] <= 5].copy()
    parts = []
    for (coin, res_min), grp in ev.groupby(["coin", "res_min"]):
        parts.append(scalp_outcomes(load_hl(coin, f"{res_min}m"), grp, int(res_min)))
    ev = ev.join(pd.concat(parts))
    snaps = sorted(p for p in HL_SNAPSHOTS.iterdir() if p.is_dir() and p.name[:8].isdigit())
    uni = json.loads((snaps[-1] / "manifest.json").read_text(encoding="utf-8"))["universe"]
    daily = {}
    for u in uni:
        f = snaps[-1] / f"{u['coin']}_1d.json"
        if not f.exists():
            continue
        rows = json.loads(f.read_text(encoding="utf-8"))
        if rows:
            daily[u["coin"]] = pd.DataFrame(
                {"t": [r["t"] for r in rows], "dv": [float(r["v"]) * float(r["c"]) for r in rows]}
            )
    return add_groups(ev, daily)


# ---------------------------------------------------------------- tables


def cell(df: pd.DataFrame, n: int, basis: str = "b", boot: int = 0) -> dict:
    col = f"ret_{basis}_{n}"
    if col not in df:
        return {"n": 0}
    d = df[df[col].notna()].sort_values("t_trig")
    r = d[col].to_numpy()
    if not len(r):
        return {"n": 0}
    out = {
        "n": int(len(r)),
        "coins": int(d["coin"].nunique()),
        "days": int((d["t_trig"] // DAY).nunique()),
        "win": float((r > 0).mean()),
        "flat": float((r == 0).mean()),
        "med": float(np.median(r)),
        "mean": float(r.mean()),
        "book_total": float(r.sum() * STAKE),
    }
    run = np.cumsum(r) * STAKE
    out["book_drawdown"] = float((np.maximum.accumulate(np.maximum(run, 0)) - run).max())
    mae = d[f"mae_{basis}_{n}"].to_numpy() if n and f"mae_{basis}_{n}" in d else np.array([])
    if len(mae):
        out["worst10"], out["worst1"] = (float(x) for x in np.quantile(mae, [0.9, 0.99]))
    if basis == "b" and f"mfe_b_{n}" in d:
        out["best_med"] = float(d[f"mfe_b_{n}"].median())
    if boot and len(r) >= 30:
        day = (d["t_trig"] // DAY).to_numpy()
        uniq, inv = np.unique(day, return_inverse=True)
        cnt = np.bincount(inv, minlength=len(uniq)).astype(float)
        tot = np.bincount(inv, weights=r, minlength=len(uniq))
        won = np.bincount(inv, weights=(r > 0).astype(float), minlength=len(uniq))
        pick = rng.integers(0, len(uniq), (boot, len(uniq)))
        size = cnt[pick].sum(1)
        out["mean_lo"], out["mean_hi"] = np.percentile(tot[pick].sum(1) / size, [5, 95]).tolist()
        out["win_lo"], out["win_hi"] = np.percentile(won[pick].sum(1) / size, [5, 95]).tolist()
    return out


def p(x: float | None, nd: int = 2, sign: bool = True) -> str:
    if x is None or not np.isfinite(x):
        return "-"
    return f"{x * 100:+.{nd}f}%" if sign else f"{x * 100:.{nd}f}%"


def size_bin(m: pd.Series) -> pd.Series:
    return pd.cut(m, [0, 4, 6, np.inf], labels=list(SIZES), right=False).astype(str)


def holds_for(df: pd.DataFrame) -> list[int]:
    return [n for n in HOLDS if f"ret_b_{n}" in df and df[f"ret_b_{n}"].notna().any()]


def by_hold_table(df: pd.DataFrame, holds: list[int], boot: int) -> tuple[list[str], dict]:
    """One row per hold for one side: the hand entry in full, the fast entry beside it."""
    lines = [
        "| hold | alerts | in profit | unchanged | average / trade | median | worst 10% went against by |"
        " worst 1% | best point (median) | $1,000/trade total | deepest dip | fast entry: in profit |"
        " fast avg |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    js = {}
    a0 = cell(df, 0, "a", boot)
    if a0["n"]:
        js["fast_0"] = a0
        lines.append(
            f"| out at the alert bar's close | {a0['n']} | | | | | | | | | |"
            f" {p(a0['win'], 0, False)} | {p(a0['mean'], 3)} |"
        )
    for n in holds:
        b, a = cell(df, n, "b", boot), cell(df, n, "a", boot)
        js[str(n)] = {"hand": b, "fast": a}
        if not b["n"]:
            continue
        rng_ = f" ({p(b['mean_lo'], 3)} to {p(b['mean_hi'], 3)})" if "mean_lo" in b else ""
        wr = f" ({p(b['win_lo'], 0, False)}-{p(b['win_hi'], 0, False)})" if "win_lo" in b else ""
        lines.append(
            f"| {n} min | {b['n']} | {p(b['win'], 0, False)}{wr} | {p(b['flat'], 0, False)} | {p(b['mean'], 3)}{rng_} |"
            f" {p(b['med'], 3)} | {p(b.get('worst10'), 2, False)} | {p(b.get('worst1'), 2, False)} |"
            f" {p(b.get('best_med'), 2, False)} | ${b['book_total']:+,.0f} |"
            f" ${b['book_drawdown']:,.0f} | {p(a['win'], 0, False)} | {p(a['mean'], 3)} |"
        )
    return lines, js


def grid_table(
    df: pd.DataFrame, by: str, order: list[str], holds: list[int], boot: int
) -> tuple[list[str], dict]:
    """Rows = the split's values, columns = holds; each cell 'in profit / average per trade'."""
    head = "| " + by + " | alerts | coins | " + " | ".join(f"{n} min" for n in holds)
    head += f" | worst 10% against ({holds[-1]} min) | avg range ({holds[-1]} min) |"
    lines = [head, "|" + "---|" * (len(holds) + 5)]
    js = {}
    for val in order:
        d = df[df[by] == val]
        cells = {n: cell(d, n, "b", boot if n == holds[-1] else 0) for n in holds}
        js[val] = {str(n): v for n, v in cells.items()}
        last = cells[holds[-1]]
        if not max(v["n"] for v in cells.values()):
            continue
        row = " | ".join(
            f"{p(v['win'], 0, False)} / {p(v['mean'], 3)}" if v["n"] else "-"
            for v in cells.values()
        )
        n_max = max(v["n"] for v in cells.values())
        coins = max(v.get("coins", 0) for v in cells.values())
        rng_ = f"{p(last['mean_lo'], 3)} to {p(last['mean_hi'], 3)}" if "mean_lo" in last else "-"
        lines.append(
            f"| {val} | {n_max} | {coins} | {row} | {p(last.get('worst10'), 2, False)} | {rng_} |"
        )
    return lines, js


def coin_spread(df: pd.DataFrame, holds: list[int], min_alerts: int = 50) -> tuple[list[str], dict]:
    """How the per-coin averages are spread; no coin is named in the table."""
    lines = [
        f"| hold | coins with {min_alerts}+ alerts | coins averaging above zero | lowest coin |"
        " quarter of coins below | middle coin | quarter of coins above | highest coin |",
        "|---|---|---|---|---|---|---|---|",
    ]
    js = {}
    for n in holds:
        col = f"ret_b_{n}"
        g = df[df[col].notna()].groupby("coin")[col].agg(["size", "mean", lambda x: (x > 0).mean()])
        g.columns = ["n", "mean", "win"]
        js[str(n)] = {
            k: {"n": int(v["n"]), "mean": float(v["mean"]), "win": float(v["win"])}
            for k, v in g.iterrows()
        }
        g = g[g["n"] >= min_alerts]
        if not len(g):
            continue
        q = g["mean"].quantile([0, 0.25, 0.5, 0.75, 1]).tolist()
        lines.append(
            f"| {n} min | {len(g)} | {int((g['mean'] > 0).sum())} ({p((g['mean'] > 0).mean(), 0, False)}) |"
            f" {p(q[0], 3)} | {p(q[1], 3)} | {p(q[2], 3)} | {p(q[3], 3)} | {p(q[4], 3)} |"
        )
    return lines, js


def day_table(df: pd.DataFrame, holds: list[int]) -> tuple[list[str], dict]:
    """The equal-size book by UTC day, and its worst single minute, per hold."""
    lines = [
        "| hold | days | days the book finished up | middle day | worst day | best day |"
        " worst single minute (alerts) |",
        "|---|---|---|---|---|---|---|",
    ]
    js = {}
    stamp = pd.to_datetime(df["t_trig"], unit="ms", utc=True)
    for n in holds:
        r = df[f"ret_b_{n}"] * STAKE
        ok = r.notna()
        if not ok.any():
            continue
        day = r[ok].groupby(stamp[ok].dt.strftime("%Y-%m-%d")).sum()
        minute = r[ok].groupby(stamp[ok].dt.strftime("%Y-%m-%d %H:%M")).agg(["sum", "size"])
        wm = minute["sum"].idxmin()
        js[str(n)] = {
            "days": int(len(day)),
            "days_up": float((day > 0).mean()),
            "median_day": float(day.median()),
            "worst_day": [day.idxmin(), float(day.min())],
            "best_day": [day.idxmax(), float(day.max())],
            "worst_minute": [wm, float(minute.loc[wm, "sum"]), int(minute.loc[wm, "size"])],
            "series": [[d, round(float(v), 2)] for d, v in day.items()],
        }
        lines.append(
            f"| {n} min | {len(day)} | {p((day > 0).mean(), 0, False)} | ${day.median():+,.0f} |"
            f" ${day.min():+,.0f} ({day.idxmin()}) | ${day.max():+,.0f} ({day.idxmax()}) |"
            f" ${minute.loc[wm, 'sum']:+,.0f} ({wm} UTC, {int(minute.loc[wm, 'size'])}) |"
        )
    return lines, js


def group_profile(df: pd.DataFrame) -> list[str]:
    lines = [
        "| coin group | alerts | coins | typical daily volume of an alerting coin | alerts per coin per day |",
        "|---|---|---|---|---|",
    ]
    days = max(1, (df["t_trig"].max() - df["t_trig"].min()) / DAY)
    for g in GROUPS:
        d = df[df["group"] == g]
        if not len(d):
            continue
        liq = d["liq_usd"].median()
        vol = f"${liq / 1e6:,.{0 if liq >= 1e7 else 1}f}M" if np.isfinite(liq) else "-"
        lines.append(
            f"| {g} | {len(d)} | {d['coin'].nunique()} | {vol} |"
            f" {len(d) / d['coin'].nunique() / days:.2f} |"
        )
    return lines


def report(venue: str, boot: int) -> None:
    df = pd.read_parquet(EV / f"scalp_{venue}.parquet")
    df["size"] = size_bin(df["mult_alert_min"])
    ts = pd.to_datetime(df["t_trig"], unit="ms", utc=True)
    df["month"] = ts.dt.strftime("%Y-%m")
    so_far = df.groupby(["side", "k"])["t_trig"].rank(method="max")
    df["spiking now"] = np.where(
        so_far == 1, "first coin", np.where(so_far <= 4, "2-4 coins", "5+ coins")
    )
    subsets = {"": df}
    if venue == "hyperliquid":
        subsets = {
            " (1m bars: the last ~3.5 days)": df[df["res_min"] == 1],
            " (5m bars: the ~2 weeks before; hand entry up to 5 minutes late)": df[
                df["res_min"] == 5
            ],
        }
    first = pd.to_datetime(df["t_trig"].min(), unit="ms", utc=True).date()
    last = pd.to_datetime(df["t_trig"].max(), unit="ms", utc=True).date()
    md = [
        f"# TVB-49 spike fade, scalp view: timed exits and coin groups ({venue})",
        "",
        f"{len(df)} alerts, {df['coin'].nunique()} coins, {first} to {last}. No costs. Hand entry = the"
        " close of the alert minute; fast entry = the alert line. 'in profit / average per trade' in the"
        " grids. Ranges are 90% day-block ranges. Definitions: the docstring of spike_fade_scalp.py.",
        "",
    ]
    js: dict = {"venue": venue, "alerts": int(len(df)), "stake": STAKE}
    for label, sub in subsets.items():
        holds = holds_for(sub)
        if not holds:
            continue
        key = label.strip(" ()")[:8] or "all"
        js[key] = {}
        md += [f"## Coin groups{label}", ""] + group_profile(sub) + [""]
        for side, name in SIDES.items():
            d = sub[sub["side"] == side]
            md += [f"## {name}{label}", "", "### by hold", ""]
            lines, j1 = by_hold_table(d, holds, boot)
            md += lines + ["", "### by coin group (hand entry)", ""]
            lines, j2 = grid_table(d, "group", list(GROUPS), holds, boot)
            md += lines + ["", "### by spike size at the alert minute (hand entry)", ""]
            lines, j3 = grid_table(d, "size", list(SIZES), holds, boot)
            md += lines + ["", "### by month (hand entry)", ""]
            lines, j4 = grid_table(d, "month", sorted(d["month"].unique()), holds, 0)
            md += lines + ["", "### the spread across coins (hand entry; no coin is picked)", ""]
            lines, j5 = coin_spread(d, holds)
            md += lines + [
                "",
                "### coins spiking together, whole 15m bar (added after the first read)",
                "",
            ]
            lines, j6 = grid_table(d, "breadth", ["lone", "cluster 2-4", "broad 5+"], holds, boot)
            md += lines + [
                "",
                "### coins already spiking at the alert (added after the first read)",
                "",
            ]
            lines, j7 = grid_table(
                d, "spiking now", ["first coin", "2-4 coins", "5+ coins"], holds, boot
            )
            md += lines + [
                "",
                f"### the ${STAKE:,.0f}-per-trade book by day (added after the first read)",
                "",
            ]
            lines, j8 = day_table(d, holds)
            md += lines + [""]
            js[key][side] = {
                "by_hold": j1,
                "group": j2,
                "size": j3,
                "month": j4,
                "coin": j5,
                "breadth": j6,
                "spiking_now": j7,
                "by_day": j8,
            }
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / f"tvb49_spike_fade_scalp_{venue}.md").write_text(
        "\n".join(md) + "\n", encoding="utf-8"
    )
    # the daily book series (for the chart page) go to their own compact file
    daily = {
        key: {
            side: {n: v.pop("series") for n, v in js[key][side]["by_day"].items()}
            for side in js[key]
        }
        for key in js
        if isinstance(js[key], dict)
    }
    (RESULTS / f"tvb49_spike_fade_scalp_{venue}_daily.json").write_text(
        json.dumps(daily, separators=(",", ":")), encoding="utf-8"
    )
    (RESULTS / f"tvb49_spike_fade_scalp_{venue}.json").write_text(
        json.dumps(js, indent=1), encoding="utf-8"
    )
    print("\n".join(md))


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=["build", "report"])
    ap.add_argument("--venue", choices=["binance", "hyperliquid"], default="binance")
    ap.add_argument("--boot", type=int, default=1000)
    args = ap.parse_args(argv)
    if args.cmd == "build":
        ev = build_binance() if args.venue == "binance" else build_hyperliquid()
        path = EV / f"scalp_{args.venue}.parquet"
        ev.to_parquet(path, index=False)
        print(f"{len(ev)} events -> {path}")
        print(ev.groupby("group")["coin"].agg(["size", "nunique"]).to_string())
    else:
        report(args.venue, args.boot)


if __name__ == "__main__":
    main()
