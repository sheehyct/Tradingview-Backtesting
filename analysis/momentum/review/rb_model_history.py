"""Review add-on: the tree model (Sandbox 6 and 7) rebuilt on history with separate code.

    uv run python -m analysis.momentum.review.rb_model_history 34     # taught on the 34 coins
    uv run python -m analysis.momentum.review.rb_model_history wide   # taught on every coin on disk

Own alert tables (rb_core), own inputs, own walk-forward. From the project only the WRITTEN rules are
taken (the docstring of spike_fade_model.py and the saved model's settings): 23 inputs, LightGBM with
200 trees of 15 leaves, at least 100 alerts a leaf, step 0.05, seed 51; taught on the 10-minute fade
from the line before costs, cut at -5% and +5%, on the alerts of the 45 days before the cut whose
holds had closed; rebuilt every 7 days; an alert is traded when the forecast is above 0.032%.

Two passes. Both are scored on the 34 MyFundedPerps coins only.
- "34": taught on the 34 coins, the liquidity rank is the coin's place among them by traded value
  over the 30 days before the alert's day. Run first.
- "wide": as the deployed file is built: taught on the alerts of every coin in the archive folder
  (148 to 173 coins), counts over the 34 coins only, the rank among all coins. Added after the
  first pass was read, because the first pass did not reproduce the project's sorting on the 155
  days and the number of coins taught on was the one known difference. Same reading, not changed.

THE READING, WRITTEN BEFORE THE FIRST RUN. Results after 0.045% a round trip, line fill.
- "The model sorts the drops" on a span if picked buys less skipped buys is above zero AND beats at
  least 57 of 60 scrambled copies (the same model taught on results slid along its teaching alerts).
- "The model beats buying every drop" on a span if picked buys less every buy has a 90% range
  (whole days redrawn) that stays above zero.
Three spans, read separately, never pooled: Jul 2024 to May 2025, Jul 2025 to May 2026, and
2026-07-16 to 2026-12-17 (the 155 days the model arms were designed on).
"""

from __future__ import annotations

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

from analysis.momentum.review import rb_account as ra
from analysis.momentum.review import rb_core as rc

OUT = rc.REPO / "analysis" / "momentum" / "results" / "review_model_history_{}.json"
CACHE = rc.CACHE / "model_inputs_{}_{}.parquet"
MFP = {c + "USDT" for c in rc.COINS}
MIN, DAY, BAR = rc.MIN, rc.DAY, 15 * rc.MIN
WINDOW, STEP, KNOWN_AFTER, CLIP, TRADE_ABOVE = 45, 7, 16 * rc.MIN, 5.0, 0.032
PLACEBOS = 60
NY = ZoneInfo("America/New_York")
TREES = {
    "n_estimators": 200,
    "learning_rate": 0.05,
    "num_leaves": 15,
    "min_child_samples": 100,
    "subsample": 0.8,
    "subsample_freq": 1,
    "colsample_bytree": 0.8,
    "random_state": 51,
    "n_jobs": 1,
    "deterministic": True,
    "force_row_wise": True,
    "verbose": -1,
}
SPANS = {
    "Jul 2024 to May 2025": ("first", "2024-07-16", "2025-05-31"),
    "Jul 2025 to May 2026": ("second", "2025-07-16", "2026-05-31"),
    "Jul 16 to Dec 17 2026": ("second", "2026-07-16", "2026-12-17"),
}
NAMES = (
    "side is up",
    "line distance %",
    "normal 15m range %",
    "minutes into the bar",
    "other coins already alerting this bar",
    "alerts last hour, same way",
    "alerts last hour, other way",
    "same coin alerted last bar",
    "weekend",
    "US-open hour",
    "hour (sin)",
    "hour (cos)",
    "floor set the line",
    "liquidity rank",
    *(f"{s} the prior {w}" for w in ("day", "week", "month") for s in ("into", "under", "through")),
)


# ------------------------------------------------------------------ alerts


def alerts(table: str, wide: bool):
    """(alert frame, low paths, high paths). wide = every coin in the table's archive folders."""
    if not wide:
        ev, lo, hi, _c = rc.cached(table)
        return ev.reset_index(drop=True), lo, hi
    fp, fn = rc.CACHE / f"wide_{table}.parquet", rc.CACHE / f"wide_{table}.npz"
    if fp.exists() and fn.exists():
        z = np.load(fn)
        return pd.read_parquet(fp), z["lo"], z["hi"]
    names = sorted(
        {p.name for f in rc.TABLES[table][0] for p in rc.YEAR[f].iterdir() if p.is_dir()}
    )
    coins = [n[: -len("USDT")] for n in names if n.endswith("USDT")]
    ev, lo, hi, _c = rc.build(table, coins=coins)
    ev = ev.reset_index(drop=True)
    ev.to_parquet(fp, index=False)
    np.savez_compressed(fn, lo=lo, hi=hi)
    return ev, lo, hi


# ------------------------------------------------------------------ inputs


def daily(symbol: str, folders: tuple[str, ...]) -> pd.DataFrame:
    """One row a UTC day: low, high, traded value."""
    frames = [
        pd.read_parquet(p, columns=["t", "h", "l", "qv"])
        for f in folders
        for p in sorted((rc.YEAR[f] / symbol).glob("*.parquet"))
    ]
    if not frames:
        return pd.DataFrame(columns=["lo", "hi", "qv"])
    df = pd.concat(frames, ignore_index=True).drop_duplicates("t")
    df["day"] = df["t"] // DAY
    return df.groupby("day").agg(lo=("l", "min"), hi=("h", "max"), qv=("qv", "sum"))


def level_inputs(ev: pd.DataFrame, days: dict[str, pd.DataFrame]) -> np.ndarray:
    """(n, 9): the line against the prior UTC day / week / month extreme, three flags each."""
    out = np.zeros((len(ev), 9))
    for sym, rows in ev.groupby("symbol").groups.items():
        d = days[sym]
        if d.empty:
            continue
        idx = pd.to_datetime(d.index.to_numpy() * DAY, unit="ms")
        frames = {
            0: d.set_axis(idx),
            1: d.set_axis(idx).groupby(idx.to_period("W-SUN")).agg(lo=("lo", "min"), hi=("hi", "max")),
            2: d.set_axis(idx).groupby(idx.to_period("M")).agg(lo=("lo", "min"), hi=("hi", "max")),
        }  # fmt: skip
        e = ev.loc[rows]
        ts = pd.to_datetime(e["t"].to_numpy(), unit="ms")
        keys = {
            0: ts.normalize() - pd.Timedelta(days=1),
            1: ts.to_period("W-SUN") - 1,
            2: ts.to_period("M") - 1,
        }
        down = (e["side"] == "down").to_numpy()
        line, ntr = e["line"].to_numpy(), e["ntr"].to_numpy()
        for j in range(3):
            f = frames[j].reindex(keys[j])
            level = np.where(down, f["lo"].to_numpy(), f["hi"].to_numpy())
            with np.errstate(invalid="ignore", divide="ignore"):
                gap = (line / level - 1) * 100 * np.where(down, -1, 1)
            known = np.isfinite(gap)
            into = known & (np.abs(gap) <= ntr)
            pos = ev.index.get_indexer(rows)
            out[pos, 3 * j] = into
            out[pos, 3 * j + 1] = known & ~into & (gap <= 0)
            out[pos, 3 * j + 2] = known & ~into & (gap > 0)
    return out


def liquidity_rank(ev: pd.DataFrame, days: dict[str, pd.DataFrame]) -> np.ndarray:
    """Place among the coins by traded value over the 30 days before the alert's day (1 = most)."""
    qv = pd.DataFrame({s: d["qv"] for s, d in days.items() if not d.empty}).sort_index()
    trail = qv.rolling(30, min_periods=10).sum().shift(1)
    rank = trail.rank(axis=1, ascending=False)
    worst = float(qv.shape[1])
    day = (ev["t"] // DAY).to_numpy()
    got = [
        rank.at[d, s] if (d in rank.index and s in rank.columns) else np.nan
        for d, s in zip(day, ev["symbol"], strict=True)
    ]
    return np.nan_to_num(np.array(got, dtype=float), nan=worst)


def inputs(table: str, wide: bool = False) -> pd.DataFrame:
    """The alert table with the 23 inputs as columns x0 .. x22 (kept on disk).

    The three counts are over the 34 MyFundedPerps coins only, whatever coin the alert is on."""
    path = Path(str(CACHE).format(table, "wide" if wide else "34"))
    if path.exists():
        return pd.read_parquet(path)
    ev = alerts(table, wide)[0]
    folders = rc.TABLES[table][0]
    days = {s: daily(s, folders) for s in sorted(ev["symbol"].unique())}
    t, k, side = ev["t"].to_numpy(), ev["k"].to_numpy(), ev["side"].to_numpy()
    mfp = ev["symbol"].isin(MFP).to_numpy()
    n = len(ev)
    earlier, same, opp = np.zeros(n), np.zeros(n), np.zeros(n)
    for _key, rows in pd.Series(np.arange(n)).groupby([side, k]):
        rows = rows.to_numpy()
        earlier[rows] = np.searchsorted(np.sort(t[rows][mfp[rows]]), t[rows], "left")
    for way in ("up", "down"):
        pool = np.sort(t[mfp & (side == way)])
        for out, mask in ((same, side == way), (opp, side != way)):
            out[mask] = np.searchsorted(pool, t[mask], "left") - np.searchsorted(
                pool, t[mask] - 60 * MIN, "left"
            )
    fired = set(zip(ev["symbol"], side, k, strict=True))
    repeat = np.array([(s, w, b - BAR) in fired for s, w, b in zip(ev["symbol"], side, k, strict=True)])  # fmt: skip
    ts = pd.to_datetime(t, unit="ms", utc=True)
    ny = ts.tz_convert(NY)
    nym = np.asarray(ny.hour * 60 + ny.minute)
    ang = np.asarray(ts.hour) * 2 * np.pi / 24
    th, ntr = ev["th"].to_numpy(), ev["ntr"].to_numpy()
    x = np.column_stack(
        [
            side == "up",
            th,
            ntr,
            (t - k) // MIN,
            np.log1p(earlier),
            np.log1p(same),
            np.log1p(opp),
            repeat,
            np.asarray(ts.dayofweek >= 5),
            (nym >= 570) & (nym < 630),
            np.sin(ang),
            np.cos(ang),
            th > rc.MULT * ntr + 1e-12,
            liquidity_rank(ev, days),
            level_inputs(ev, days),
        ]
    ).astype(float)
    for i in range(x.shape[1]):
        ev[f"x{i}"] = x[:, i]
    ev.to_parquet(path, index=False)
    return ev


# ------------------------------------------------------------------ walk-forward


def walk(table: str, shift_seed: int | None = None, wide: bool = False) -> np.ndarray:
    """Forecast for every alert from the first scored day on; NaN before it.

    shift_seed set = a scrambled copy: each teaching window's results are slid along its alerts by a
    random number of places, so the model is taught on results that belong to other alerts.
    """
    from lightgbm import LGBMRegressor

    ev = inputs(table, wide)
    x = ev[[f"x{i}" for i in range(len(NAMES))]].to_numpy()
    t = ev["t"].to_numpy()
    y = np.clip(ev["ret10"].to_numpy() + rc.COST, -CLIP, CLIP)
    pred = np.full(len(ev), np.nan)
    rng = np.random.default_rng(shift_seed) if shift_seed is not None else None
    cut, end = rc.ms(rc.TABLES[table][3]), int(t.max()) + 1
    while cut < end:
        teach = (t >= cut - WINDOW * DAY) & (t + KNOWN_AFTER < cut)
        test = (t >= cut) & (t < cut + STEP * DAY)
        if test.any() and teach.sum() >= 300:
            yy = y[teach]
            if rng is not None:
                yy = np.roll(yy, int(rng.integers(1, len(yy))))
            pred[test] = LGBMRegressor(**TREES).fit(x[teach], yy).predict(x[test])
        cut += STEP * DAY
    return pred


def _placebo(args: tuple[str, int, bool]) -> np.ndarray:
    return walk(*args)


# ------------------------------------------------------------------ readings


def paired(a_mask: np.ndarray, b_mask: np.ndarray, val: np.ndarray, day: np.ndarray, draws=2000):
    """mean(val[a]) - mean(val[b]) with its 90% range, whole days redrawn."""
    codes, inv = np.unique(day, return_inverse=True)
    nd = len(codes)
    sa = np.bincount(inv[a_mask], weights=val[a_mask], minlength=nd)
    na = np.bincount(inv[a_mask], minlength=nd)
    sb = np.bincount(inv[b_mask], weights=val[b_mask], minlength=nd)
    nb = np.bincount(inv[b_mask], minlength=nd)
    pick = np.random.default_rng(7).integers(0, nd, size=(draws, nd))
    with np.errstate(invalid="ignore", divide="ignore"):
        d = sa[pick].sum(1) / na[pick].sum(1) - sb[pick].sum(1) / nb[pick].sum(1)
    d = d[np.isfinite(d)]
    point = float(val[a_mask].mean() - val[b_mask].mean())
    return [round(point, 3), round(float(np.percentile(d, 5)), 3), round(float(np.percentile(d, 95)), 3)]  # fmt: skip


def row(mask: np.ndarray, val: np.ndarray, day: np.ndarray) -> dict:
    if mask.sum() < 5:
        return {"n": int(mask.sum())}
    lo, hi = rc.day_bootstrap(val[mask], day[mask])
    return {
        "n": int(mask.sum()),
        "avg": round(float(val[mask].mean()), 3),
        "range": [round(lo, 3), round(hi, 3)],
    }


def account(ev: pd.DataFrame, lo: np.ndarray, hi: np.ndarray, mask: np.ndarray) -> dict:
    """Three slots, 10% of the balance a trade, the middle of 60 same-minute orders."""
    e = ev[mask]
    down = (e["side"] == "down").to_numpy()
    entry = e["entry"].to_numpy()
    worst = np.where(
        down[:, None],
        ra.worst_marks(True, entry, lo[mask], hi[mask]),
        ra.worst_marks(False, entry, lo[mask], hi[mask]),
    )
    m = ra.many(
        60,
        t=e["t"].to_numpy(),
        symbol=e["symbol"].to_numpy(),
        ret=e["ret10"].to_numpy(),
        worst=worst,
        compound=True,
    )
    return {
        "return_pct": round(m["ret_pct"], 1),
        "drawdown_pct": round(m["dd_peak"], 1),
        "trades": int(m["n"]),
    }


def read_span(name: str, ev, lo, hi, pred, placebo) -> dict:
    table, a, b = SPANS[name]
    span = ((ev["day"] >= a) & (ev["day"] <= b)).to_numpy() & np.isfinite(pred)
    span &= ev["symbol"].isin(MFP).to_numpy()
    val, day = ev["ret10"].to_numpy(), ev["day"].to_numpy()
    buy = (ev["side"] == "down").to_numpy()
    pick = pred > TRADE_ABOVE

    def gap(p: np.ndarray) -> float:
        take = p > TRADE_ABOVE
        return float(val[span & buy & take].mean() - val[span & buy & ~take].mean())

    def avg(p: np.ndarray) -> float:
        return float(val[span & (p > TRADE_ABOVE)].mean())

    real_gap, real_avg = gap(pred), avg(pred)
    p_gap = np.array([gap(p) for p in placebo])
    p_avg = np.array([avg(p) for p in placebo])
    sb = span & buy
    order = np.argsort(pred[sb])
    fifths = [round(float(val[sb][part].mean()), 3) for part in np.array_split(order, 5)]
    out = {
        "scored_days": int(len(np.unique(day[span]))),
        "every alert": row(span, val, day),
        "buy every drop": row(sb, val, day),
        "every short": row(span & ~buy, val, day),
        "the model's picks": row(span & pick, val, day),
        "drops the model picked": row(sb & pick, val, day),
        "drops the model skipped": row(sb & ~pick, val, day),
        "shorts the model picked": row(span & ~buy & pick, val, day),
        "shorts the model skipped": row(span & ~buy & ~pick, val, day),
        "picked drops less skipped drops": round(real_gap, 3),
        "scrambled copies at or above that gap": int((p_gap >= real_gap).sum()),
        "scrambled copies at or above the picks' average": int((p_avg >= real_avg).sum()),
        "scrambled gap 5 / 50 / 95": [round(float(np.percentile(p_gap, q)), 3) for q in (5, 50, 95)],
        "picked drops less every drop": paired(sb & pick, sb, val, day),
        "the model's picks less every drop": paired(span & pick, sb, val, day),
        "drops by fifth of forecast, lowest to highest": fifths,
        "forecast and result, rank correlation on drops": round(
            float(pd.Series(pred[sb]).corr(pd.Series(val[sb]), method="spearman")), 3
        ),
        "account, 10% a trade, three slots: every drop": account(ev, lo, hi, sb),
        "account, 10% a trade, three slots: picked drops": account(ev, lo, hi, sb & pick),
        "account, 10% a trade, three slots: the model's picks, shorts included (what the arms trade)": account(ev, lo, hi, span & pick),
    }  # fmt: skip
    sorts = real_gap > 0 and out["scrambled copies at or above that gap"] <= 3
    beats = out["picked drops less every drop"][1] > 0
    out["reading"] = {"the model sorts the drops": bool(sorts), "beats buying every drop": bool(beats)}  # fmt: skip
    if name == "Jul 2025 to May 2026":
        crash = sb & (day == "2025-10-10")
        rest = sb & (day != "2025-10-10")
        out["2025-10-10"] = {
            "drops": int(crash.sum()),
            "picked": int((crash & pick).sum()),
            "avg of the picked": round(float(val[crash & pick].mean()), 2),
            "avg of the skipped": round(float(val[crash & ~pick].mean()), 2) if (crash & ~pick).any() else None,
            "without that day: picked drops": row(rest & pick, val, day),
            "without that day: every drop": row(rest, val, day),
            "without that day: picked less every drop": paired(rest & pick, rest, val, day),
        }  # fmt: skip
    return out


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) > 1 else "34"
    wide = mode == "wide"
    workers = int(sys.argv[2]) if len(sys.argv) > 2 else 6
    result = {"taught_on": mode, "inputs": list(NAMES), "trees": TREES, "placebos": PLACEBOS}
    for table in ("first", "second"):
        ev, lo, hi = alerts(table, wide)
        inputs(table, wide)
        pred = walk(table, None, wide)
        result[f"{table}: coins, alerts"] = [int(ev["symbol"].nunique()), int(len(ev))]
        np.save(rc.CACHE / f"model_pred_{table}_{mode}.npy", pred)
        with ProcessPoolExecutor(workers) as pool:
            jobs = [(table, s, wide) for s in range(1, PLACEBOS + 1)]
            placebo = list(pool.map(_placebo, jobs))
        for name, (tb, _a, _b) in SPANS.items():
            if tb == table:
                result[name] = read_span(name, ev, lo, hi, pred, placebo)
                print(name, json.dumps(result[name], indent=1), flush=True)
    Path(str(OUT).format(mode)).write_text(
        json.dumps(result, indent=1) + "\n", encoding="utf-8", newline=""
    )


if __name__ == "__main__":
    main()
