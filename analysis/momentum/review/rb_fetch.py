"""Review rebuild: own fetcher for the Binance USD-M public archive (data.binance.vision).

Daily files only. Every zip is checked against its published .CHECKSUM (sha256) before it is read.
Output goes to data/review_rebuild/ (a new folder: the three year folders are not touched).

    uv run python -m analysis.momentum.review.rb_fetch klines 2026-12-18 2026-12-21 ETHUSDT BCHUSDT
    uv run python -m analysis.momentum.review.rb_fetch trades 2025-10-10 2025-10-10 WLDUSDT
    uv run python -m analysis.momentum.review.rb_fetch live 2026-12-18 2026-12-22   # claim 8: ten coins
    uv run python -m analysis.momentum.review.rb_fetch crash                        # claim 9: about 1.2 GB
"""

from __future__ import annotations

import hashlib
import io
import sys
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path

import httpx
import pandas as pd

BASE = "https://data.binance.vision/data/futures/um/daily"
REPO = Path(__file__).resolve().parents[3]
OUT = REPO / "data" / "review_rebuild"


def _zip(client: httpx.Client, url: str) -> bytes | None:
    """The verified zip bytes, or None when the archive has no such file."""
    for attempt in range(4):
        try:
            r = client.get(url)
            if r.status_code == 404:
                return None
            r.raise_for_status()
            want = client.get(url + ".CHECKSUM")
            want.raise_for_status()
            if hashlib.sha256(r.content).hexdigest() != want.text.split()[0]:
                raise ValueError("checksum mismatch " + url)
            return r.content
        except (httpx.HTTPError, ValueError):
            if attempt == 3:
                raise
    return None


def _csv(raw: bytes, names: list[str]) -> pd.DataFrame:
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        with z.open(z.namelist()[0]) as f:
            head = f.read(64)
        has_header = not head[:1].isdigit()
        with z.open(z.namelist()[0]) as f:
            return pd.read_csv(f, header=0 if has_header else None, names=names)


def klines_day(client: httpx.Client, symbol: str, day: str) -> str:
    dest = OUT / "klines_1m" / symbol / f"{symbol}-1m-{day}.parquet"
    if dest.exists():
        return "have"
    raw = _zip(client, f"{BASE}/klines/{symbol}/1m/{symbol}-1m-{day}.zip")
    if raw is None:
        return "missing"
    names = ["t", "o", "h", "l", "c", "v", "close_time", "qv", "n", "tbv", "tbqv", "ignore"]
    df = _csv(raw, names)[["t", "o", "h", "l", "c", "v", "n"]]
    dest.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(dest, index=False)
    return f"ok {len(df)}"


def trades_day(client: httpx.Client, symbol: str, day: str) -> str:
    """Aggregate trades: t (ms), p (price), q (size), m (True = the seller was the taker)."""
    dest = OUT / "aggTrades" / symbol / f"{day}.parquet"
    if dest.exists():
        return "have"
    raw = _zip(client, f"{BASE}/aggTrades/{symbol}/{symbol}-aggTrades-{day}.zip")
    if raw is None:
        return "missing"
    names = ["id", "p", "q", "first", "last", "t", "m"]
    df = _csv(raw, names)[["t", "p", "q", "m"]]
    df["m"] = df["m"].astype(str).str.lower().eq("true")
    df["q"] = df["q"].astype("float32")
    dest.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(dest, index=False, compression="zstd")
    return f"ok {len(df)} ({len(raw) / 1e6:.1f} MB zip)"


def days(a: str, b: str) -> list[str]:
    d0, d1 = date.fromisoformat(a), date.fromisoformat(b)
    return [(d0 + timedelta(days=i)).isoformat() for i in range((d1 - d0).days + 1)]


def fetch(kind: str, jobs: list[tuple[str, str]], workers: int = 4) -> None:
    fn = klines_day if kind == "klines" else trades_day
    with httpx.Client(timeout=300, follow_redirects=True) as client:
        with ThreadPoolExecutor(workers) as pool:
            for (sym, day), res in zip(jobs, pool.map(lambda j: fn(client, *j), jobs)):
                print(f"{kind} {sym} {day}: {res}", flush=True)


def live_jobs(a: str, b: str) -> None:
    """Bars and trades of the ten sandbox coins, for the match against the Sandbox 5 log."""
    from analysis.momentum.review import rb_core as rc

    jobs = [(c + "USDT", d) for d in days(a, b) for c in rc.TEN]
    fetch("klines", jobs)
    fetch("trades", jobs)


def crash_jobs() -> None:
    """Trades of every coin with a drop on one of the eleven liquidation days."""
    from analysis.momentum.review import rb_core as rc
    from analysis.momentum.review import rb_first_touch as ft

    jobs = []
    for table in ("first", "second"):
        ev = rc.cached(table)[0]
        e = ev[(ev["side"] == "down") & ev["day"].isin(ft.CRASH)]
        jobs += [(s, d) for (d, s), _ in e.groupby(["day", "symbol"])]
    print(len(jobs), "coin-days", flush=True)
    fetch("trades", jobs, workers=5)


if __name__ == "__main__":
    kind, *rest = sys.argv[1:]
    if kind == "crash":
        crash_jobs()
    elif kind == "live":
        live_jobs(*rest)
    else:
        a, b, *symbols = rest
        fetch(kind, [(s, d) for d in days(a, b) for s in symbols])
