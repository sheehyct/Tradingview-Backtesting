"""Review rebuild, claim 9: on liquidation days, who really touches first, from trade-by-trade data.

For every drop alert on a day with trade data:

- first print   the first trade at or below the line in the 15-minute bar (what the minute bar's low sees)
- mid touch     the first moment a stand-in for the middle of the book is at or below the line. The
                stand-in is the mean of the last trade that hit the bid and the last that lifted the ask.
                On December 19 to 21 the live program's touch came a median 0.12 s after this stand-in.
- live-like trade   market buy `delay` after the mid touch at the stand-in ask, market sell 10 minutes
                after the fill at the stand-in bid, 0.02% commission. No flat spread: the spread paid is
                whatever the tape shows.

    uv run python -m analysis.momentum.review.rb_first_touch build
    uv run python -m analysis.momentum.review.rb_first_touch build added   # TVB-60: 2026-08-22, its own file

The eleven days' table is never rewritten by `build added`: every published number that reads it stays
reproducible. A day added later goes to first_touch_added.parquet and is read only where asked for.
"""

from __future__ import annotations

import sys

import numpy as np
import pandas as pd

from analysis.momentum.review import rb_core as rc

TRADES = rc.DATA / "review_rebuild" / "aggTrades"
OUT = rc.DATA / "review_rebuild" / "events" / "first_touch.parquet"
CRASH = (
    "2024-08-05 2024-12-09 2025-02-03 2025-04-07 2025-09-22 2025-10-10 2025-11-21 2026-01-31"
    " 2026-02-05 2026-08-19 2026-12-04"
).split()
# TVB-60 (2026-12-23): the morning the Codex review's slot-order test failed on. Not one of the eleven
# days the earlier work was read on; kept in its own file.
ADDED = ("2026-08-22",)
OUT_ADDED = OUT.with_name("first_touch_added.parquet")
DELAYS = (1_000, 4_000)
HOLD_MS = rc.HOLD * rc.MIN
COMMISSION = 0.02


def _ffill(values: np.ndarray, mask: np.ndarray) -> np.ndarray:
    """values where mask, carried forward; NaN before the first."""
    idx = np.where(mask, np.arange(len(values)), -1)
    np.maximum.accumulate(idx, out=idx)
    out = values[np.maximum(idx, 0)].astype(float)
    out[idx < 0] = np.nan
    return out


def tape(symbol: str, day: str):
    f = TRADES / symbol / f"{day}.parquet"
    if not f.exists():
        return None
    tr = pd.read_parquet(f, columns=["t", "p", "m"])
    t, p, m = tr["t"].to_numpy(), tr["p"].to_numpy(dtype=float), tr["m"].to_numpy()
    bid, ask = _ffill(p, m), _ffill(p, ~m)
    return t, p, bid, ask


def crossing(t: np.ndarray, mid: np.ndarray, mid_ms: int, line: float) -> int:
    """The row of the mid touch itself. `mid_ms` is its millisecond and several trades can share one:
    the last of them can be far from the price that crossed (XMR, 2024-12-09 21:03:07.425: 171.68 at the
    crossing, 170.08 by the last trade of that millisecond). Found by the Codex review of TVB-59."""
    i0, i1 = np.searchsorted(t, [mid_ms, mid_ms + 1])
    with np.errstate(invalid="ignore"):
        hit = np.nonzero(mid[i0:i1] <= line)[0]
    return int(i0 + hit[0]) if len(hit) else int(i1 - 1)


def table(added: bool = False) -> pd.DataFrame:
    """The eleven days' table; with `added`, the days of ADDED as well (when that file was built)."""
    f = pd.read_parquet(OUT)
    if added and OUT_ADDED.exists():
        f = pd.concat([f, pd.read_parquet(OUT_ADDED)], ignore_index=True)
    return f


def touches(alerts: pd.DataFrame) -> pd.DataFrame:
    """One row an alert with what the tape shows. `alerts` = drops of one table."""
    rows = []
    for (symbol, day), g in alerts.groupby(["symbol", "day"]):
        tp = tape(symbol, day)
        if tp is None:
            continue
        t, p, bid, ask = tp
        mid = (bid + ask) / 2
        for r in g.itertuples():
            i0, i1 = np.searchsorted(t, r.k), np.searchsorted(t, r.k + rc.BAR * rc.MIN)
            row = {"symbol": symbol, "day": day, "k": r.k, "t": r.t, "line": r.line}
            hit = np.nonzero(p[i0:i1] <= r.line)[0]
            row["print_ms"] = int(t[i0 + hit[0]]) if len(hit) else -1
            row["prints"] = len(hit)
            row["print_secs"] = len(np.unique(t[i0 + hit] // 1000)) if len(hit) else 0
            with np.errstate(invalid="ignore"):
                mh = np.nonzero(mid[i0:i1] <= r.line)[0]
            row["mid_ms"] = int(t[i0 + mh[0]]) if len(mh) else -1
            for d in DELAYS:
                tag = f"_{d // 1000}s"
                if not len(mh):
                    row.update({"fill_ms" + tag: -1, "ret" + tag: np.nan, "worst" + tag: np.nan})
                    continue
                fill = row["mid_ms"] + d
                a = np.searchsorted(t, fill, side="right") - 1
                out_ms = fill + HOLD_MS
                if out_ms > t[-1]:  # the exit falls after the day's tape
                    row.update({"fill_ms" + tag: fill, "ret" + tag: np.nan, "worst" + tag: np.nan})
                    continue
                b = np.searchsorted(t, out_ms, side="right") - 1
                buy, sell = ask[a], bid[b]
                row["fill_ms" + tag] = fill
                row["buy" + tag], row["sell" + tag] = buy, sell
                row["spread_in" + tag] = (ask[a] - bid[a]) / mid[a] * 100
                row["spread_out" + tag] = (ask[b] - bid[b]) / mid[b] * 100
                row["ret" + tag] = (sell / buy - 1) * 100 - COMMISSION
                row["worst" + tag] = (p[a : b + 1].min() / buy - 1) * 100 - COMMISSION
                row["mid_ret" + tag] = (mid[b] / mid[a] - 1) * 100 - rc.COST
            rows.append(row)
    return pd.DataFrame(rows)


def build(days: tuple | list = CRASH, out=OUT) -> pd.DataFrame:
    frames = []
    for name in ("first", "second"):
        ev = rc.cached(name)[0]
        e = ev[(ev["side"] == "down") & ev["day"].isin(days)]
        if not len(e):
            continue
        f = touches(e)
        f = f.merge(e[["symbol", "k", "entry", "ret10", "late", "low0", "c0"]], on=["symbol", "k"])
        f["table"] = name
        frames.append(f)
        print(name, len(e), f"drops on the {len(days)} days,", len(f), "with a tape", flush=True)
    got = pd.concat(frames, ignore_index=True)
    got.to_parquet(out, index=False)
    return got


if __name__ == "__main__":
    if sys.argv[1:] in (["build"], ["build", "added"]):
        d = build(ADDED, OUT_ADDED) if sys.argv[2:] else build()
        print(
            d.groupby("day")
            .agg(
                n=("symbol", "size"),
                no_print=("print_ms", lambda x: int((x < 0).sum())),
                no_mid=("mid_ms", lambda x: int((x < 0).sum())),
            )
            .to_string()
        )
