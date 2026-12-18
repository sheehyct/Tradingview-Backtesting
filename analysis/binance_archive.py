"""Binance USD-M futures public archive (data.binance.vision) -> local parquet cache. Reusable.

Why the archive and not the API: fapi.binance.com answers HTTP 451 from this machine (region
restriction, checked 2026-12-18); the public archive bucket is reachable. Research data only; no
account and no key are involved.

What it fetches, per USDT-margined symbol:
- klines at any archive interval (1m, 5m, 15m, 1h, ...): monthly zips for whole months, daily zips
  for the current, unfinished month (monthly files appear a few days after a month ends);
- fundingRate: monthly zips only (the archive has no daily funding files).

Every zip is checked against its published .CHECKSUM (sha256) before it is read. A missing file
(HTTP 404: the symbol was not listed yet, or the day is not published yet) is recorded, not fatal.
Each period becomes one parquet file; the zip is never written to disk.

    data/binance_um/klines/<interval>/<SYMBOL>/<SYMBOL>-<interval>-<YYYY-MM or YYYY-MM-DD>.parquet
    data/binance_um/fundingRate/<SYMBOL>/<SYMBOL>-fundingRate-<YYYY-MM>.parquet
    data/binance_um/manifest_<run stamp>.json

Columns (klines): t (bar open, ms UTC), o, h, l, c, v (base volume), qv (quote volume), n (trades),
tbv, tbqv (taker-buy base / quote volume). Prices are float64: these are research statistics, not
balances. Columns (funding): t (ms UTC), rate, interval_h.

Hyperliquid -> Binance names: COIN -> COINUSDT; HL "k" contracts (kPEPE, 1000x) -> 1000PEPEUSDT.
`hl_symbol_map` resolves against the archive's own symbol list, so nothing is guessed.

    uv run python -m analysis.binance_archive --hl-main-dex --interval 1m --start 2026-06-01 --end 2026-12-17
    uv run python -m analysis.binance_archive --symbols BTCUSDT,VVVUSDT --interval 1m --start 2026-11-01 --end 2026-11-30
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import httpx
import pandas as pd

BASE = "https://data.binance.vision/data/futures/um"
LIST = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
REPO = Path(__file__).resolve().parents[1]
ROOT = REPO / "data" / "binance_um"
KCOLS = ["t", "o", "h", "l", "c", "v", "qv", "n", "tbv", "tbqv"]


# ---------------------------------------------------------------- symbol list and HL mapping


def archive_symbols(client: httpx.Client) -> set[str]:
    """Every symbol with a monthly klines folder in the archive (S3 listing, paginated)."""
    out: set[str] = set()
    prefix = "data/futures/um/monthly/klines/"
    marker = ""
    while True:
        r = client.get(
            LIST, params={"delimiter": "/", "prefix": prefix, "marker": marker}, timeout=60
        )
        r.raise_for_status()
        got = re.findall(rf"<Prefix>{re.escape(prefix)}([^/<]+)/</Prefix>", r.text)
        out.update(got)
        if "<IsTruncated>true</IsTruncated>" not in r.text or not got:
            return out
        marker = prefix + got[-1] + "/"


def hl_symbol_map(hl_coins: list[str], available: set[str]) -> dict[str, str]:
    """HL coin -> Binance USDT perp symbol, only where the archive has it."""
    out = {}
    for coin in hl_coins:
        bare = coin[1:] if coin.startswith("k") and coin[1:2].isupper() else coin
        for cand in (f"{coin}USDT", f"{bare}USDT", f"1000{bare}USDT", f"1000000{bare}USDT"):
            if cand in available:
                out[coin] = cand
                break
    return out


def hl_main_dex_live(client: httpx.Client) -> list[str]:
    meta = client.post("https://api.hyperliquid.xyz/info", json={"type": "meta"}, timeout=30).json()
    return [r["name"] for r in meta["universe"] if not r.get("isDelisted")]


# ---------------------------------------------------------------- periods


def periods(start: date, end: date, today: date) -> list[tuple[str, str]]:
    """(granularity, label) covering [start, end]: whole past months as 'monthly', the rest as days.
    A month counts as whole only if it ended before today's month (its monthly file exists)."""
    out: list[tuple[str, str]] = []
    d = date(start.year, start.month, 1)
    while d <= end:
        nxt = date(d.year + (d.month == 12), d.month % 12 + 1, 1)
        month_end = nxt - timedelta(days=1)
        whole = start <= d and month_end <= end and nxt <= date(today.year, today.month, 1)
        if whole:
            out.append(("monthly", d.strftime("%Y-%m")))
        else:
            day = max(d, start)
            while day <= min(month_end, end):
                out.append(("daily", day.isoformat()))
                day += timedelta(days=1)
        d = nxt
    return out


# ---------------------------------------------------------------- download + parse


def _get(client: httpx.Client, url: str, attempts: int = 5) -> bytes | None:
    for attempt in range(attempts):
        try:
            r = client.get(url, timeout=60)
            if r.status_code == 404:
                return None
            r.raise_for_status()
            return r.content
        except httpx.HTTPError:
            if attempt == attempts - 1:
                raise
            time.sleep(2 * (attempt + 1))
    return None


def _rows(blob: bytes) -> list[list[str]]:
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        name = z.namelist()[0]
        text = z.read(name).decode("utf-8")
    rows = list(csv.reader(io.StringIO(text)))
    if rows and not rows[0][0].lstrip("-").isdigit():  # header row (files since ~2022 carry one)
        rows = rows[1:]
    return rows


def parse_klines(blob: bytes) -> pd.DataFrame:
    rows = _rows(blob)
    df = pd.DataFrame(
        [[r[0], r[1], r[2], r[3], r[4], r[5], r[7], r[8], r[9], r[10]] for r in rows], columns=KCOLS
    )
    df["t"] = df["t"].astype("int64")
    if len(df) and df["t"].iloc[0] > 10**14:  # microsecond timestamps (the archive's newer format)
        df["t"] //= 1000
    for c in ("o", "h", "l", "c", "v", "qv", "tbv", "tbqv"):
        df[c] = df[c].astype("float64")
    df["n"] = df["n"].astype("int64")
    return df.drop_duplicates("t").sort_values("t").reset_index(drop=True)


def parse_funding(blob: bytes) -> pd.DataFrame:
    rows = _rows(blob)
    df = pd.DataFrame([[r[0], r[1], r[2]] for r in rows], columns=["t", "interval_h", "rate"])
    df["t"] = df["t"].astype("int64")
    if len(df) and df["t"].iloc[0] > 10**14:
        df["t"] //= 1000
    df["interval_h"] = df["interval_h"].astype("int64")
    df["rate"] = df["rate"].astype("float64")
    return df.sort_values("t").reset_index(drop=True)


def target(kind: str, symbol: str, interval: str, label: str) -> Path:
    if kind == "klines":
        return ROOT / "klines" / interval / symbol / f"{symbol}-{interval}-{label}.parquet"
    return ROOT / "fundingRate" / symbol / f"{symbol}-fundingRate-{label}.parquet"


def fetch_one(
    client: httpx.Client, kind: str, symbol: str, interval: str, gran: str, label: str
) -> dict:
    out = target(kind, symbol, interval, label)
    rec = {"kind": kind, "symbol": symbol, "interval": interval, "period": label}
    if out.exists():
        return {**rec, "status": "cached"}
    if kind == "klines":
        stem = f"{symbol}-{interval}-{label}"
        url = f"{BASE}/{gran}/klines/{symbol}/{interval}/{stem}.zip"
    else:
        stem = f"{symbol}-fundingRate-{label}"
        url = f"{BASE}/monthly/fundingRate/{symbol}/{stem}.zip"
    blob = _get(client, url)
    if blob is None:
        return {**rec, "status": "missing"}
    chk = _get(client, url + ".CHECKSUM")
    digest = hashlib.sha256(blob).hexdigest()
    if chk is None or chk.decode().split()[0].lower() != digest:
        return {**rec, "status": "checksum_mismatch" if chk else "no_checksum"}
    df = parse_klines(blob) if kind == "klines" else parse_funding(blob)
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(out, index=False)
    return {**rec, "status": "ok", "rows": len(df), "bytes": len(blob)}


# ---------------------------------------------------------------- loader


def load_klines(
    symbol: str, interval: str, start_ms: int | None = None, end_ms: int | None = None
) -> pd.DataFrame:
    """Every cached period for a symbol, stitched, de-duplicated, optionally clipped to [start, end)."""
    files = sorted((ROOT / "klines" / interval / symbol).glob("*.parquet"))
    if not files:
        return pd.DataFrame(columns=KCOLS)
    df = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
    df = df.drop_duplicates("t").sort_values("t").reset_index(drop=True)
    if start_ms is not None:
        df = df[df["t"] >= start_ms]
    if end_ms is not None:
        df = df[df["t"] < end_ms]
    return df.reset_index(drop=True)


def load_funding(symbol: str) -> pd.DataFrame:
    files = sorted((ROOT / "fundingRate" / symbol).glob("*.parquet"))
    if not files:
        return pd.DataFrame(columns=["t", "interval_h", "rate"])
    return (
        pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
        .drop_duplicates("t")
        .sort_values("t")
    )


# ---------------------------------------------------------------- main


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--symbols", help="comma list of Binance symbols, e.g. BTCUSDT,VVVUSDT")
    src.add_argument(
        "--hl-main-dex", action="store_true", help="every live HL main-dex perp the archive has"
    )
    ap.add_argument("--interval", default="1m")
    ap.add_argument("--start", required=True, help="YYYY-MM-DD (UTC, inclusive)")
    ap.add_argument("--end", required=True, help="YYYY-MM-DD (UTC, inclusive)")
    ap.add_argument("--no-funding", action="store_true")
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args(argv)

    start = date.fromisoformat(args.start)
    end = date.fromisoformat(args.end)
    today = datetime.now(timezone.utc).date()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%MZ")
    ROOT.mkdir(parents=True, exist_ok=True)

    limits = httpx.Limits(max_connections=args.workers * 2)
    with httpx.Client(limits=limits, follow_redirects=True) as client:
        mapping: dict[str, str] = {}
        if args.hl_main_dex:
            avail = archive_symbols(client)
            hl = hl_main_dex_live(client)
            mapping = hl_symbol_map(hl, avail)
            symbols = sorted(set(mapping.values()))
            unmapped = [c for c in hl if c not in mapping]
            print(
                f"HL live main-dex {len(hl)}, in archive {len(mapping)}, not in archive: {unmapped}",
                flush=True,
            )
        else:
            symbols = args.symbols.split(",")

        per = periods(start, end, today)
        jobs = [("klines", s, args.interval, g, lab) for s in symbols for g, lab in per]
        if not args.no_funding:
            months = sorted({lab[:7] for _, lab in per})
            last_whole = date(today.year, today.month, 1)
            months = [m for m in months if date.fromisoformat(m + "-01") < last_whole]
            jobs += [("fundingRate", s, "", "monthly", m) for s in symbols for m in months]
        print(
            f"{len(symbols)} symbols, {len(per)} kline periods each, {len(jobs)} files", flush=True
        )

        results: list[dict] = []
        t0 = time.monotonic()
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            futs = [pool.submit(fetch_one, client, *j) for j in jobs]
            for k, f in enumerate(as_completed(futs), 1):
                try:
                    results.append(f.result())
                except Exception as exc:  # noqa: BLE001
                    results.append({"status": "error", "error": repr(exc)})
                if k % 250 == 0 or k == len(futs):
                    mb = sum(r.get("bytes", 0) for r in results) / 1e6
                    print(
                        f"  {k}/{len(futs)}  {mb:.0f} MB  {(time.monotonic() - t0) / 60:.1f} min",
                        flush=True,
                    )

    counts: dict[str, int] = {}
    for r in results:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    manifest = {
        "run": stamp,
        "interval": args.interval,
        "start": args.start,
        "end": args.end,
        "hl_map": mapping,
        "counts": counts,
        "problems": [r for r in results if r["status"] not in ("ok", "cached", "missing")],
        "missing": [r for r in results if r["status"] == "missing"],
    }
    (ROOT / f"manifest_{stamp}.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    print(f"done: {counts}", flush=True)


if __name__ == "__main__":
    main()
