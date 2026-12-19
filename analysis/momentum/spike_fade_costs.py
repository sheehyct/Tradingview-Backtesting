"""TVB-49 deployment check: what the spike fade costs to trade on MyFundedPerps, and what is left.

Not a strategy and not a recommendation: the scalp view's gross numbers, restricted to what
MyFundedPerps (MFP) lists, with the venue's looked-up costs taken off. Everything below was fixed and
committed BEFORE the spread sample was measured or any net number was read. Already seen when this was
written: the gross scalp tables, the gross result on the MFP-listed coins, and the tick table.

LOOKED UP (not from memory)
- MFP commissions (docs.myfundedperpetuals.com guides/commissions-and-fees, pulled 2026-12-14; the
  owner's account screen, 2026-12-18): crypto 0.03% per fill standard, 0.01% per fill with the Reduced
  Fees add-on; "Limit orders pay the same commission rate". Swap fee 0.03% a day (0.015% reduced),
  charged hourly; a hold of 15 minutes meets at most one hourly boundary (0.0006% reduced), ignored.
- MFP fills (guides/trading-guide, "How market orders fill", "How limit orders fill"): crypto trades
  on ONE venue, Binance. A market order walks the Binance book from the best opposing price, capped
  from the midpoint, never better than the midpoint, never left partly filled. A RESTING limit "fills
  at exactly its limit price once the market reaches that price on two consecutive order book checks",
  whole size, no queue; "a brief touch does not guarantee a fill".
- MFP catalog (GET /v1/markets, 2026-12-18): 34 crypto perps, all provider binance (MFP_LISTED below).
  Max leverage 2x on most alts, 1x TRUMP, 3x BNB / HYPE, 5x SOL, 8x ETH, 10x BTC.
- MFP live quotes (GET /v1/markets/{id}/quote, 2026-12-18 ~22:00 UTC, six coins): every one showed a
  spread of exactly one price tick (SOL, DOGE, TRUMP, ASTER, ADA, WLD).
- Hyperliquid perps fees (hyperliquid docs trading/fees, pulled 2026-12-18): base tier taker 0.045%,
  maker 0.015% per fill. Round trip 0.09% taker both ways, 0.06% maker in / taker out.

THE UNIVERSE  the scalp events (events of spike_fade_scalp, Binance 1m) on MFP_LISTED coins only.

THE TWO ENTRIES AS MFP WOULD FILL THEM
- market entry = the scalp view's hand entry (the close of the alert minute), sold at the bid / bought
  at the ask: pays half the spread going in.
- resting limit at the alert line = the scalp view's fast entry. On MFP a resting limit fills at
  exactly its price, so it pays no spread going in. It needs the order resting BEFORE the alert (the
  line is known at each 15m bar's open) and the two-check rule means a brief touch may not fill; this
  study cannot see which touches would have filled. Stated, not modeled.
- both exit with a market order after N minutes: pays half the spread going out.

THE SPREAD  Binance publishes no historical quotes (its bookTicker archive stops), so the spread at a
spike is ESTIMATED from the aggregated trade tape (data.binance.vision aggTrades), which marks each
trade as buyer- or seller-initiated:
- at a moment T, over the 60 seconds centred on T, each second that holds both a buyer-initiated and a
  seller-initiated trade gives (median buy price - median sell price); the estimate is the median of
  those seconds, floored at one tick (a spread cannot be smaller).
- tick = the smallest gap between distinct prices in that coin's 1m bars that calendar month.
- measured at: a calm reference (30 minutes before the alert's 15m bar opens), the market entry (the
  close of the alert minute), and each exit (1, 2, 3, 5, 10, 15 minutes later).
- reported as a multiple of the tick. Check built in: the calm reference should read close to 1, as
  MFP's live quotes do. If it does not, the estimator is wrong and the net table is not to be read.
- SAMPLE (fixed, seed 49): 80 coin-days drawn evenly at random from the listed coins' coin-days that
  hold at least one alert, BTC and ETH left out (their files are 70-140 MB a day and their tick is
  under 0.001% of price; they take the one-tick floor). Every alert in a drawn coin-day is measured.

THE COST OF A ROUND TRIP, per alert, in % of the trade
- commission: 0.02% (MFP Reduced Fees); shown beside 0.06% (MFP standard).
- spread: tick% at that alert x (entry multiple + exit multiple) / 2 for a market entry, x exit
  multiple / 2 for a resting limit; multiples = the sample's MEAN for that side and moment. A floor
  version uses a multiple of 1 everywhere (the calm one-tick spread).
- the study's prices are trade prints, read as mid prices. Not modeled: latency, the two-check rule,
  size beyond the best level (a $1,000 to $10,000 order is taken as fitting the top of the book).

    uv run python -m analysis.momentum.spike_fade_costs sample     # downloads ~0.4 GB of aggTrades
    uv run python -m analysis.momentum.spike_fade_costs report
"""

from __future__ import annotations

import argparse
import io
import json
import zipfile
from datetime import UTC, datetime
from pathlib import Path

import httpx
import numpy as np
import pandas as pd

from analysis.binance_archive import ROOT, load_klines

HERE = Path(__file__).parent
EV = HERE / "data" / "spike_fade" / "events"
RESULTS = HERE / "results"
MIN = 60_000
DAY = 1440 * MIN
HOLDS = (1, 2, 3, 5, 10, 15)
SIDES = {"up": "fade UP-spikes (short)", "down": "fade DOWN-spikes (buy)"}
MFP_LISTED = (
    "BTC ETH SOL AVAX DOGE SUI LINK XRP AAVE WLD UNI ADA NEAR ONDO TAO ENA HYPE PUMP ZEC LIT XMR"
    " 1000PEPE ARB ASTER BCH BNB FIL LTC PENGU TRUMP TRX XLM ETC 1000SHIB"
).split()
MAJORS = ("BTCUSDT", "ETHUSDT", "SOLUSDT")
NO_TAPE = ("BTCUSDT", "ETHUSDT")
COMMISSION = {"MFP Reduced Fees": 0.0002, "MFP standard": 0.0006}
SAMPLE_COIN_DAYS, SEED = 80, 49
STAKE = 1000.0
MOMENTS = ("calm", "entry") + tuple(f"exit_{n}" for n in HOLDS)
AGG_URL = "https://data.binance.vision/data/futures/um/daily/aggTrades/{s}/{s}-aggTrades-{d}.zip"


def listed_events() -> pd.DataFrame:
    df = pd.read_parquet(EV / "scalp_binance.parquet")
    df = df[df["symbol"].isin({m + "USDT" for m in MFP_LISTED})].reset_index(drop=True)
    return add_ticks(df)


# ---------------------------------------------------------------- tick


def tick_table(symbols: list[str]) -> dict[tuple[str, str], float]:
    """(symbol, 'YYYY-MM') -> the smallest gap between distinct prices in that month's 1m bars."""
    out = {}
    for sym in symbols:
        k = load_klines(sym, "1m")
        month = pd.to_datetime(k["t"], unit="ms", utc=True).dt.strftime("%Y-%m")
        for mo, g in k.groupby(month):
            px = np.unique(np.round(np.concatenate([g[c].to_numpy() for c in "ohlc"]), 10))
            gaps = np.diff(px)
            out[(sym, mo)] = float(np.round(gaps[gaps > 1e-12].min(), 10))
    return out


def add_ticks(df: pd.DataFrame) -> pd.DataFrame:
    ticks = tick_table(sorted(df["symbol"].unique()))
    month = pd.to_datetime(df["t_trig"], unit="ms", utc=True).dt.strftime("%Y-%m")
    df["tick"] = [ticks[(s, m)] for s, m in zip(df["symbol"], month)]
    df["tick_pct"] = df["tick"] / df["entry_b"]
    return df


# ---------------------------------------------------------------- the trade tape


def load_agg(symbol: str, day: str, client: httpx.Client) -> pd.DataFrame:
    """One day's aggregated trades: t (ms), p (price), buy (True = buyer-initiated). Cached."""
    path = ROOT / "aggTrades" / symbol / f"{day}.parquet"
    if path.exists():
        return pd.read_parquet(path)
    r = client.get(AGG_URL.format(s=symbol, d=day), timeout=180)
    r.raise_for_status()
    with zipfile.ZipFile(io.BytesIO(r.content)) as z:
        raw = z.read(z.namelist()[0])
    head = raw[:200].split(b"\n", 1)[0]
    df = pd.read_csv(
        io.BytesIO(raw),
        header=0 if not head[:1].isdigit() else None,
        names=["a", "p", "q", "f", "l", "t", "m"],
        usecols=["p", "t", "m"],
    )
    df["buy"] = ~df["m"].astype(str).str.lower().isin(["true", "1"])
    df = df[["t", "p", "buy"]].astype({"t": "int64", "p": "float64"})
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(path, index=False)
    return df


def spread_at(t: np.ndarray, p: np.ndarray, buy: np.ndarray, at: int, tick: float) -> float:
    """Spread in ticks at moment `at` (ms), from the 60 seconds of signed trades centred on it."""
    lo, hi = np.searchsorted(t, at - 30_000), np.searchsorted(t, at + 30_000)
    if hi - lo < 2:
        return np.nan
    sec = (t[lo:hi] - (at - 30_000)) // 1000
    px, side = p[lo:hi], buy[lo:hi]
    gaps = []
    for s in np.unique(sec):
        m = sec == s
        b, a = px[m & ~side], px[m & side]  # sells print at the bid, buys at the ask
        if len(b) and len(a):
            gaps.append(np.median(a) - np.median(b))
    if not gaps:
        return np.nan
    return max(1.0, float(np.median(gaps)) / tick)


def run_sample() -> pd.DataFrame:
    df = listed_events()
    df["day"] = pd.to_datetime(df["t_trig"], unit="ms", utc=True).dt.strftime("%Y-%m-%d")
    pool = (
        df[~df["symbol"].isin(NO_TAPE)][["symbol", "day"]]
        .drop_duplicates()
        .sort_values(["symbol", "day"])
    )
    pick = pool.sample(SAMPLE_COIN_DAYS, random_state=SEED)
    rows = []
    with httpx.Client(follow_redirects=True) as client:
        for k, (sym, day) in enumerate(zip(pick["symbol"], pick["day"]), 1):
            tape = load_agg(sym, day, client)
            t, p, buy = tape["t"].to_numpy(), tape["p"].to_numpy(), tape["buy"].to_numpy()
            for _, ev in df[(df["symbol"] == sym) & (df["day"] == day)].iterrows():
                entry = int(ev["t_trig"]) + MIN
                at = {"calm": int(ev["k"]) - 30 * MIN, "entry": entry}
                at.update({f"exit_{n}": entry + n * MIN for n in HOLDS})
                row = {
                    "symbol": sym,
                    "day": day,
                    "side": ev["side"],
                    "t_trig": int(ev["t_trig"]),
                    "tick": ev["tick"],
                }
                row.update(
                    {name: spread_at(t, p, buy, when, ev["tick"]) for name, when in at.items()}
                )
                rows.append(row)
            if k % 10 == 0:
                print(f"  tape {k}/{len(pick)}", flush=True)
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- report


def p(x: float, nd: int = 3, sign: bool = True) -> str:
    if x is None or not np.isfinite(x):
        return "-"
    return f"{x * 100:+.{nd}f}%" if sign else f"{x * 100:.{nd}f}%"


def multiples(sample: pd.DataFrame) -> dict:
    out = {}
    for side in SIDES:
        s = sample[sample["side"] == side]
        out[side] = {m: float(s[m].mean()) for m in MOMENTS}
    return out


def net_rows(df: pd.DataFrame, mult: dict, commission: float, floor: bool) -> dict:
    """side -> entry -> hold -> gross, cost and net cells."""
    out = {}
    for side in SIDES:
        d = df[df["side"] == side]
        out[side] = {}
        for entry, basis in (("market", "b"), ("limit", "a")):
            cells = {}
            for n in HOLDS:
                r = d[f"ret_{basis}_{n}"]
                ok = r.notna()
                k_in = 1.0 if floor else mult[side]["entry"]
                k_out = 1.0 if floor else mult[side][f"exit_{n}"]
                k = (k_in + k_out) / 2 if entry == "market" else k_out / 2
                spread = d.loc[ok, "tick_pct"] * k
                net = r[ok] - spread - commission
                cells[n] = {
                    "n": int(ok.sum()),
                    "gross": float(r[ok].mean()),
                    "gross_win": float((r[ok] > 0).mean()),
                    "spread": float(spread.mean()),
                    "commission": commission,
                    "net": float(net.mean()),
                    "net_win": float((net > 0).mean()),
                    "net_total": float(net.sum() * STAKE),
                }
            out[side][entry] = cells
    return out


def report() -> None:
    df = listed_events()
    sample = pd.read_parquet(EV / "costs_spread_sample.parquet")
    mult = multiples(sample)
    alts = df[~df["symbol"].isin(MAJORS)]
    md = [
        "# TVB-49 deployment check: the spike fade on MyFundedPerps, after costs",
        "",
        f"{len(df)} alerts on the {df['symbol'].nunique()} crypto perps MFP lists (all filled off Binance),"
        " Binance 1m bars, June to December 2026. Definitions and sources: the docstring of"
        " spike_fade_costs.py. Not modeled: latency, the two-check limit rule, size past the top of book.",
        "",
        "## The spread at a spike, in price ticks (estimated from the trade tape)",
        "",
        f"{len(sample)} alerts in {sample.groupby(['symbol', 'day']).ngroups} sampled coin-days,"
        f" {sample['symbol'].nunique()} coins. 1.0 = the calm one-tick spread MFP quotes.",
        "",
        "| moment | side | measured | middle | average | 3 in 4 at or under | 9 in 10 at or under |",
        "|---|---|---|---|---|---|---|",
    ]
    js: dict = {
        "alerts": int(len(df)),
        "sample_alerts": int(len(sample)),
        "multiples": mult,
        "spread": {},
    }
    labels = {"calm": "calm, 30 min before", "entry": "the close of the alert minute"}
    labels.update({f"exit_{n}": f"{n} min after entry" for n in HOLDS})
    for m in MOMENTS:
        for side in SIDES:
            s = sample.loc[sample["side"] == side, m].dropna()
            q = s.quantile([0.5, 0.75, 0.9]).tolist() if len(s) else [np.nan] * 3
            js["spread"][f"{m}_{side}"] = {"n": int(len(s)), "mean": float(s.mean()), "q": q}
            md.append(
                f"| {labels[m]} | {side} | {len(s)} | {q[0]:.2f} | {s.mean():.2f} | {q[1]:.2f} | {q[2]:.2f} |"
            )
    tick = df["tick_pct"]
    md += [
        "",
        f"One tick is {p(tick.median(), 3, False)} of price at the middle alert"
        f" ({p(tick.quantile(0.25), 3, False)} to {p(tick.quantile(0.75), 3, False)} for the middle half).",
        "",
    ]
    for title, frame, key in (
        ("All 34 listed coins", df, "all"),
        ("Listed alts (without BTC, ETH, SOL)", alts, "alts"),
    ):
        js[key] = {}
        for label, commission in COMMISSION.items():
            for floor in (False, True):
                if floor and label != "MFP Reduced Fees":
                    continue
                name = f"{label}, " + ("one-tick spread floor" if floor else "measured spread")
                rows = net_rows(frame, mult, commission, floor)
                js[key][name] = rows
                md += [f"## {title}: {name}", ""]
                for side, side_name in SIDES.items():
                    md += [
                        f"### {side_name}",
                        "",
                        "| hold | alerts | market entry: gross | spread | commission | NET avg / trade | in profit"
                        " after costs | net $1,000/trade total | limit at the line: gross | spread | NET avg |"
                        " in profit after costs |",
                        "|---|---|---|---|---|---|---|---|---|---|---|---|",
                    ]
                    for n in HOLDS:
                        a, b = rows[side]["market"][n], rows[side]["limit"][n]
                        md.append(
                            f"| {n} min | {a['n']} | {p(a['gross'])} | {p(-a['spread'])} | {p(-commission)} |"
                            f" {p(a['net'])} | {p(a['net_win'], 0, False)} | ${a['net_total']:+,.0f} |"
                            f" {p(b['gross'])} | {p(-b['spread'])} | {p(b['net'])} | {p(b['net_win'], 0, False)} |"
                        )
                    md.append("")
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "tvb49_spike_fade_costs.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    (RESULTS / "tvb49_spike_fade_costs.json").write_text(json.dumps(js, indent=1), encoding="utf-8")
    print("\n".join(md))


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=["sample", "report"])
    args = ap.parse_args(argv)
    if args.cmd == "sample":
        s = run_sample()
        s.to_parquet(EV / "costs_spread_sample.parquet", index=False)
        stamp = datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC")
        print(
            f"{len(s)} alerts measured in {s.groupby(['symbol', 'day']).ngroups} coin-days ({stamp})"
        )
    else:
        report()


if __name__ == "__main__":
    main()
