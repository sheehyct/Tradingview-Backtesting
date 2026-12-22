"""Review rebuild, core: one-minute bars -> 15-minute lines -> alerts -> the result of each alert.

Own code, written from sections 2 and 3 of SPIKE_FADE_REVIEW_PACKET.md:

- normal range = mean true range, in %, of the last 20 closed 15-minute bars
- line         = last closed 15-minute close, less (drops) or plus (spikes up) the larger of 0.75% and
                 3 x the normal range
- alert        = the first one-minute bar of the 15-minute bar whose low (high) is at or beyond the line;
                 at most one a coin a side a 15-minute bar
- entry        = the line; the bar's open when the bar opens beyond the line
- exit         = the close of the tenth minute after the alert minute
- cost         = 0.045% a round trip, flat

The year folders are read separately and joined in memory only.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[3]
DATA = REPO / "data"
YEAR = {
    "2024": DATA / "binance_um_2024_25" / "klines" / "1m",
    "2025": DATA / "binance_um_2025_26" / "klines" / "1m",
    "2026": DATA / "binance_um" / "klines" / "1m",
}
EXTRA = DATA / "review_rebuild" / "klines_1m"
CACHE = DATA / "review_rebuild" / "events"

COINS = (
    "BTC ETH SOL AVAX DOGE SUI LINK XRP AAVE WLD UNI ADA NEAR ONDO TAO ENA HYPE PUMP ZEC LIT XMR"
    " 1000PEPE ARB ASTER BCH BNB FIL LTC PENGU TRUMP TRX XLM ETC 1000SHIB"
).split()
TEN = "ETH BCH DOGE ETC AVAX FIL 1000PEPE SOL 1000SHIB LINK".split()

MIN = 60_000
DAY = 86_400_000
BAR = 15
NBARS = 20
FLOOR = 0.75
MULT = 3.0
HOLD = 10
PATH = 16  # minutes of path kept after the alert minute (covers a 15-minute hold)
COST = 0.045
HOLDS = (1, 2, 3, 5, 10, 15)

# table name -> folders, first and last day of bars, first scored day (45 days in)
TABLES = {
    "first": (("2024",), "2024-06-01", "2025-05-31", "2024-07-16"),
    "second": (("2025", "2026"), "2025-06-01", "2026-12-17", "2025-07-16"),
}
# the spans the packet quotes, by alert day (inclusive)
SPANS = {
    "Jul 2024 to May 2025": ("first", "2024-07-16", "2025-05-31"),
    "Jul 2025 to May 2026": ("second", "2025-07-16", "2026-05-31"),
    "Jun to Dec 2026": ("second", "2026-06-01", "2026-12-17"),
    "Jul 2025 to Dec 2026": ("second", "2025-07-16", "2026-12-17"),
}


def ms(day: str) -> int:
    return int(pd.Timestamp(day, tz="UTC").value // 1_000_000)


def load_symbol(symbol: str, folders: tuple[str, ...], extra: bool = False) -> pd.DataFrame:
    """Every one-minute bar on disk for one symbol, oldest first, no repeats."""
    dirs = [YEAR[f] / symbol for f in folders] + ([EXTRA / symbol] if extra else [])
    frames = [
        pd.read_parquet(p, columns=["t", "o", "h", "l", "c"])
        for d in dirs
        if d.exists()
        for p in sorted(d.glob("*.parquet"))
    ]
    if not frames:
        return pd.DataFrame(columns=["t", "o", "h", "l", "c"])
    df = pd.concat(frames, ignore_index=True)
    return df.drop_duplicates("t").sort_values("t").reset_index(drop=True)


def to_grid(df: pd.DataFrame, t0: int, t1: int) -> dict[str, np.ndarray]:
    """Bars on a full minute grid [t0, t1); a minute with no bar is NaN."""
    n = (t1 - t0) // MIN
    idx = ((df["t"].to_numpy() - t0) // MIN).astype(np.int64)
    ok = (idx >= 0) & (idx < n)
    g = {}
    for k in "ohlc":
        a = np.full(n, np.nan)
        a[idx[ok]] = df[k].to_numpy(dtype=float)[ok]
        g[k] = a
    return g


def bars15(g: dict[str, np.ndarray]) -> dict[str, np.ndarray]:
    """15-minute bars from the minute grid. A bar missing any minute is NaN."""
    nb = len(g["c"]) // BAR
    cut = nb * BAR
    o, h = g["o"][:cut].reshape(nb, BAR), g["h"][:cut].reshape(nb, BAR)
    lo, c = g["l"][:cut].reshape(nb, BAR), g["c"][:cut].reshape(nb, BAR)
    full = ~np.isnan(c).any(axis=1)
    nan = np.full(nb, np.nan)
    return {
        "o": np.where(full, o[:, 0], nan),
        "h": np.where(full, h.max(axis=1), nan),
        "l": np.where(full, lo.min(axis=1), nan),
        "c": np.where(full, c[:, -1], nan),
    }


def lines(b: dict[str, np.ndarray], variant: str = "prev") -> dict[str, np.ndarray]:
    """For 15-minute bar k: prior close, normal range %, threshold %, down line, up line.

    Only bars k-20 .. k-1 (and the close of k-21) are read: nothing from bar k or later.
    variant = what each true range is divided by: "prev" (the close before that bar), "close" (that
    bar's own close) or "last" (mean true range over the last closed close).
    """
    c = b["c"]
    pc = np.concatenate([[np.nan], c[:-1]])  # close of the bar before
    tr = np.maximum(b["h"] - b["l"], np.maximum(np.abs(b["h"] - pc), np.abs(b["l"] - pc)))
    if variant == "prev":
        trp = tr / pc * 100
    elif variant == "close":
        trp = tr / c * 100
    elif variant == "last":
        trp = tr
    else:
        raise ValueError(variant)
    mean = pd.Series(trp).rolling(NBARS).mean().to_numpy()  # ends at the bar itself
    ntr = np.concatenate([[np.nan], mean[:-1]])  # as known at the open of bar k
    if variant == "last":
        ntr = ntr / pc * 100
    th = np.maximum(FLOOR, MULT * ntr)
    return {
        "prev_c": pc,
        "ntr": ntr,
        "th": th,
        "dn": pc * (1 - th / 100),
        "up": pc * (1 + th / 100),
    }


def coin_alerts(symbol: str, g: dict[str, np.ndarray], t0: int, variant: str = "prev"):
    """Every alert of one coin: a frame, and the minute paths (low, high, close) after each alert."""
    ln = lines(bars15(g), variant)
    nb = len(ln["dn"])
    cut = nb * BAR
    n = len(g["c"])
    lo, hi = g["l"][:cut].reshape(nb, BAR), g["h"][:cut].reshape(nb, BAR)
    rows, paths = [], []
    with np.errstate(invalid="ignore"):
        hits = {"down": lo <= ln["dn"][:, None], "up": hi >= ln["up"][:, None]}
    for side, hit in hits.items():
        ks = np.nonzero(hit.any(axis=1))[0]
        if not len(ks):
            continue
        m = ks * BAR + hit[ks].argmax(axis=1)  # the alert minute, as an index on the grid
        keep = m + PATH < n
        ks, m = ks[keep], m[keep]
        line = ln["dn" if side == "down" else "up"][ks]
        opn = g["o"][m]
        beyond = (opn <= line) if side == "down" else (opn >= line)
        entry = np.where(beyond, opn, line)
        span = m[:, None] + np.arange(PATH + 1)[None, :]
        p_lo, p_hi, p_c = g["l"][span], g["h"][span], g["c"][span]
        ok = ~np.isnan(p_c).any(axis=1)
        sign = 1.0 if side == "down" else -1.0
        d = {
            "symbol": symbol,
            "side": side,
            "k": t0 + ks * BAR * MIN,
            "t": t0 + m * MIN,
            "line": line,
            "prev_c": ln["prev_c"][ks],
            "ntr": ln["ntr"][ks],
            "th": ln["th"][ks],
            "entry": entry,
            "beyond": beyond,
            "c0": p_c[:, 0],
            "low0": p_lo[:, 0],
            "high0": p_hi[:, 0],
        }
        for h in HOLDS:
            d[f"ret{h}"] = sign * (p_c[:, h] / entry - 1) * 100 - COST
        # filled at the end of the alert minute instead, same exit
        d["late"] = sign * (p_c[:, HOLD] / p_c[:, 0] - 1) * 100 - COST
        f = pd.DataFrame(d)[ok]
        rows.append(f)
        paths.append((p_lo[ok], p_hi[ok], p_c[ok]))
    if not rows:
        return None, None
    f = pd.concat(rows, ignore_index=True)
    p = tuple(np.concatenate([x[i] for x in paths]) for i in range(3))
    return f, p


def build(
    table: str, coins=COINS, variant: str = "prev", extra: bool = False, t1_day: str | None = None
):
    """Alerts of every coin on one table, oldest first. Returns (frame, low, high, close paths)."""
    folders, d0, d1, _ = TABLES[table]
    t0, t1 = ms(d0), ms(t1_day or d1) + DAY
    frames, lows, highs, closes = [], [], [], []
    for coin in coins:
        df = load_symbol(coin + "USDT", folders, extra)
        if df.empty:
            continue
        f, p = coin_alerts(coin + "USDT", to_grid(df, t0, t1), t0, variant)
        if f is None:
            continue
        frames.append(f)
        lows.append(p[0])
        highs.append(p[1])
        closes.append(p[2])
    ev = pd.concat(frames, ignore_index=True)
    order = np.lexsort((ev["symbol"].to_numpy(), ev["t"].to_numpy()))
    ev = ev.iloc[order].reset_index(drop=True)
    ev["day"] = pd.to_datetime(ev["t"], unit="ms").dt.strftime("%Y-%m-%d")
    return (
        ev,
        np.concatenate(lows)[order],
        np.concatenate(highs)[order],
        np.concatenate(closes)[order],
    )


def cached(table: str, variant: str = "prev"):
    """build() for the 34 coins, kept on disk after the first call."""
    CACHE.mkdir(parents=True, exist_ok=True)
    fp, fn = CACHE / f"{table}_{variant}.parquet", CACHE / f"{table}_{variant}.npz"
    if fp.exists() and fn.exists():
        z = np.load(fn)
        return pd.read_parquet(fp), z["lo"], z["hi"], z["c"]
    ev, lo, hi, c = build(table, variant=variant)
    ev.to_parquet(fp, index=False)
    np.savez_compressed(fn, lo=lo, hi=hi, c=c)
    return ev, lo, hi, c


def span_mask(ev: pd.DataFrame, span: str) -> np.ndarray:
    _, a, b = SPANS[span]
    return ((ev["day"] >= a) & (ev["day"] <= b)).to_numpy()


def day_bootstrap(values: np.ndarray, days: np.ndarray, draws: int = 2000, seed: int = 7):
    """5% and 95% points of the mean, redrawing whole days (coins alert together)."""
    codes, inv = np.unique(days, return_inverse=True)
    sums = np.bincount(inv, weights=values, minlength=len(codes))
    counts = np.bincount(inv, minlength=len(codes))
    rng = np.random.default_rng(seed)
    pick = rng.integers(0, len(codes), size=(draws, len(codes)))
    means = sums[pick].sum(axis=1) / counts[pick].sum(axis=1)
    return float(np.percentile(means, 5)), float(np.percentile(means, 95))
