"""Spike-fade event study, step 2: pull Hyperliquid bars and funding for every main-dex perp.

Data only; no event is detected here. One run writes one snapshot directory:

    analysis/momentum/data/spike_fade/<YYYYMMDDTHHMMZ>/
        manifest.json                 universe (delisted coins included and flagged), per-file counts
        <COIN>_<interval>.json        closed candles, raw venue rows (prices kept as strings)
        <COIN>_funding.json           fundingHistory rows

Facts this relies on (official docs, checked 2026-12-18, see the receipt):
- candleSnapshot serves only "the most recent 5000 candles" per request window, so 1m reaches back
  about 3.5 days, 5m about 17 days, 15m about 52 days. Re-running this script every ~3 days and
  unioning the snapshots (the loader does that) is the only way to hold more 1m history.
- Time-range responses may be capped at 500 elements; candleSnapshot callers here have seen 5000,
  but we paginate on `t` anyway and de-duplicate.
- REST weight budget 1200/min per IP; candleSnapshot 20 + 1 per 60 items, fundingHistory 20 + 1
  per 20 items. We pace by weight (target 900/min), not by a fixed sleep.
- The forming bar is dropped: a bar is kept only if t + interval <= the run's as_of.

Order of work: 1m for every coin first (the most perishable), then 5m, 15m, 1d, funding.

    uv run python -m analysis.momentum.spike_fade_fetch            # full run
    uv run python -m analysis.momentum.spike_fade_fetch --coins BTC,VVV --out-tag smoke
"""

from __future__ import annotations

import argparse
import json
import math
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx

INFO = "https://api.hyperliquid.xyz/info"
HERE = Path(__file__).parent
DATA = HERE / "data" / "spike_fade"
MIN = 60_000
IV_MS = {"1m": MIN, "5m": 5 * MIN, "15m": 15 * MIN, "1d": 1440 * MIN}
# Span asked of the venue: a little past the 5000-candle floor so the floor, not us, sets the start.
SPAN_BARS = 5200
ORDER = ("1m", "5m", "15m", "1d")
FUNDING_DAYS = 60
WEIGHT_PER_MIN = 900.0


class Pacer:
    """Token bucket on documented request weight."""

    def __init__(self, per_min: float) -> None:
        self.rate = per_min / 60.0
        self.tokens = per_min / 4
        self.cap = per_min / 4
        self.last = time.monotonic()
        self.spent = 0.0

    def charge(self, weight: float) -> None:
        self.spent += weight
        while True:
            now = time.monotonic()
            self.tokens = min(self.cap, self.tokens + (now - self.last) * self.rate)
            self.last = now
            if self.tokens >= weight:
                self.tokens -= weight
                return
            time.sleep((weight - self.tokens) / self.rate)


def post(client: httpx.Client, body: dict, attempts: int = 6) -> object:
    last: Exception | None = None
    for attempt in range(attempts):
        try:
            r = client.post(INFO, json=body, timeout=30)
            if r.status_code == 429:
                time.sleep(15 * (attempt + 1))
                continue
            r.raise_for_status()
            return r.json()
        except Exception as exc:  # noqa: BLE001
            last = exc
            time.sleep(3 * (attempt + 1))
    raise RuntimeError(f"venue request failed {body.get('type')}: {last}")


def universe(client: httpx.Client, pacer: Pacer) -> list[dict]:
    """Main dex only (dex omitted = the first perp dex). Delisted rows are kept and flagged."""
    pacer.charge(20)
    meta = post(client, {"type": "meta"})
    return [
        {
            "coin": row["name"],
            "delisted": bool(row.get("isDelisted")),
            "maxLeverage": row.get("maxLeverage"),
        }
        for row in meta["universe"]
    ]


def fetch_candles(client: httpx.Client, pacer: Pacer, coin: str, iv: str, as_of: int) -> list[dict]:
    step = IV_MS[iv]
    start = as_of - SPAN_BARS * step
    rows: dict[int, dict] = {}
    for _ in range(40):
        pacer.charge(20)
        got = post(
            client,
            {
                "type": "candleSnapshot",
                "req": {"coin": coin, "interval": iv, "startTime": start, "endTime": as_of},
            },
        )
        got = got or []
        pacer.charge(math.ceil(len(got) / 60))
        new = 0
        for r in got:
            if r["t"] not in rows:
                rows[r["t"]] = r
                new += 1
        if not got or new == 0:
            break
        last_t = max(r["t"] for r in got)
        if last_t + step >= as_of:
            break
        start = last_t + step
    return [rows[t] for t in sorted(rows) if t + step <= as_of]


def fetch_funding(client: httpx.Client, pacer: Pacer, coin: str, as_of: int) -> list[dict]:
    start = as_of - FUNDING_DAYS * 1440 * MIN
    rows: dict[int, dict] = {}
    for _ in range(40):
        pacer.charge(20)
        got = (
            post(
                client,
                {"type": "fundingHistory", "coin": coin, "startTime": start, "endTime": as_of},
            )
            or []
        )
        pacer.charge(math.ceil(len(got) / 20))
        new = 0
        for r in got:
            if r["time"] not in rows:
                rows[r["time"]] = r
                new += 1
        if not got or new == 0:
            break
        last_t = max(r["time"] for r in got)
        if last_t >= as_of - 3_600_000:
            break
        start = last_t + 1
    return [rows[t] for t in sorted(rows)]


def write(path: Path, rows: list[dict]) -> None:
    path.write_text(json.dumps(rows, separators=(",", ":")), encoding="utf-8")


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--coins", help="comma list; default = every main-dex perp, delisted included")
    ap.add_argument("--out-tag", default="", help="suffix for the snapshot directory name")
    args = ap.parse_args(argv)

    as_of = (int(time.time() * 1000) // MIN) * MIN
    stamp = datetime.fromtimestamp(as_of / 1000, tz=timezone.utc).strftime("%Y%m%dT%H%MZ")
    out = DATA / (stamp + (f"_{args.out_tag}" if args.out_tag else ""))
    out.mkdir(parents=True, exist_ok=True)

    pacer = Pacer(WEIGHT_PER_MIN)
    t0 = time.monotonic()
    with httpx.Client() as client:
        uni = universe(client, pacer)
        if args.coins:
            wanted = set(args.coins.split(","))
            uni = [u for u in uni if u["coin"] in wanted]
        manifest = {"as_of_ms": as_of, "as_of": stamp, "dex": "main", "universe": uni, "files": {}}
        print(
            f"as_of {stamp}  coins {len(uni)} ({sum(u['delisted'] for u in uni)} delisted)",
            flush=True,
        )

        for iv in ORDER:
            for k, u in enumerate(uni, 1):
                coin = u["coin"]
                rows = fetch_candles(client, pacer, coin, iv, as_of)
                if rows:
                    write(out / f"{coin}_{iv}.json", rows)
                manifest["files"][f"{coin}_{iv}"] = {
                    "n": len(rows),
                    "first_t": rows[0]["t"] if rows else None,
                    "last_t": rows[-1]["t"] if rows else None,
                }
                if k % 25 == 0 or k == len(uni):
                    mins = (time.monotonic() - t0) / 60
                    print(
                        f"  {iv} {k}/{len(uni)}  weight {pacer.spent:.0f}  {mins:.1f} min",
                        flush=True,
                    )
            (out / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")

        for k, u in enumerate(uni, 1):
            rows = fetch_funding(client, pacer, u["coin"], as_of)
            if rows:
                write(out / f"{u['coin']}_funding.json", rows)
            manifest["files"][f"{u['coin']}_funding"] = {"n": len(rows)}
            if k % 25 == 0 or k == len(uni):
                print(f"  funding {k}/{len(uni)}  weight {pacer.spent:.0f}", flush=True)

    manifest["elapsed_min"] = round((time.monotonic() - t0) / 60, 1)
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    print(f"done -> {out}  ({manifest['elapsed_min']} min)", flush=True)


if __name__ == "__main__":
    main()
