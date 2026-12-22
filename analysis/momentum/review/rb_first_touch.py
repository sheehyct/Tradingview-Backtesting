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


def build() -> pd.DataFrame:
    frames = []
    for table in ("first", "second"):
        ev = rc.cached(table)[0]
        e = ev[(ev["side"] == "down") & ev["day"].isin(CRASH)]
        f = touches(e)
        f = f.merge(e[["symbol", "k", "entry", "ret10", "late", "low0", "c0"]], on=["symbol", "k"])
        f["table"] = table
        frames.append(f)
        print(table, len(e), "drops on the eleven days,", len(f), "with a tape", flush=True)
    out = pd.concat(frames, ignore_index=True)
    out.to_parquet(OUT, index=False)
    return out


if __name__ == "__main__":
    if sys.argv[1:] == ["build"]:
        d = build()
        print(
            d.groupby("day")
            .agg(
                n=("symbol", "size"),
                no_print=("print_ms", lambda x: int((x < 0).sum())),
                no_mid=("mid_ms", lambda x: int((x < 0).sum())),
            )
            .to_string()
        )
