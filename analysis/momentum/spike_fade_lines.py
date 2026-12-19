"""TVB-50 desk check (2026-12-19): three ways to set the spike line, the same fade trade.

Exploratory: no prereg, one period, survivor coins, alerts that overlap in broad moves. Written as a
scratch script and run before the far-line sandbox arms were designed; kept here unchanged in its
rules so the receipt's numbers can be re-run.

    uv run python -m analysis.momentum.spike_fade_lines

DEFINITIONS, FIXED BEFORE ANY OUTCOME IS READ
- Bars: Binance USDT perps, 1m, the 34 coins MyFundedPerps lists (the ten sandbox coins also shown alone).
- The three lines, each measured from the close of the previous 15m bar, up and down:
    ROLLING   the scanner's rule as it runs today: max(0.75%, 3 x the mean true range % of the last 20
              closed 15m bars).
    FIXED-15  one "stress 15m bar": the mean of the top 10% of the coin's 15m true ranges (%) over the
              completed UTC days before the day of the bar, at most 365 days back, at least 30.
    FIXED-D   a quarter of one "stress day" (the owner's note, PMG-1 default run size 0.25): 0.25 x the
              mean of the top 10% of the coin's daily true ranges (%) over the completed UTC days before
              the day of the bar, at most 365 back, at least 30. The first run had daily bars from
              2026-01-01; the receipt's numbers are from the re-run with bars from 2025-12-01.
  Neither multiple (1 stress bar, 0.25 stress day) is searched over.
- Window: bars from 2026-07-01 00:00 UTC to the end of the 1m data (2026-12-17) on which all three
  lines exist, so the three are read on the same bars. (1m data starts 2026-06-01, so FIXED-15 here
  grows from 30 days of history to 200; a deployed version would use a full year.)
- Trigger and trade: exactly the TVB-49 study and scalp view. The first 1m bar inside the 15m bar that
  reaches the line; at most one per coin, side, 15m bar and line. Fade it: short an up touch, buy a down
  touch. Line entry = the line (the minute's open if it opened beyond the line). Late entry = the close
  of that minute. Out at the close N minutes later, N = 5, 10, 15. Outcomes from scalp_outcomes().
- Wick = the touch minute closed back inside the line.
- Costs are NOT in the main numbers. A rough after-cost column uses the TVB-49 cost check: 0.045% for a
  market entry and exit, 0.032% for a resting limit entry (no spread going in). Bigger moves have wider
  spreads; that is not modelled.
- Ranges: 90% from resampling whole UTC days (2,000 draws, seed 50).
- One extra cut, named now: ROLLING against FIXED-15 on the same 15m bar and side: touched by both, by
  ROLLING only, by FIXED-15 only. Outcomes of each group at its own line.
  FOUND AFTER THE RUN: this cut is a hindsight sort and must not be read as a result. Whether a touch
  is "ROLLING only" depends on whether price LATER reached the other line in the same bar, so the
  group that looks best is simply the touches where the move stopped. POST-HOC 1 replaces it with
  a split known at the bar open (which line is closer); it is labelled post-hoc.
- Parity check first: ROLLING over the whole 1m window must reproduce the receipt's event count on these
  coins (6,275: 2,846 up, 3,429 down).
"""

from pathlib import Path

import numpy as np
import pandas as pd

from analysis.binance_archive import load_klines
from analysis.momentum.spike_fade_costs import MFP_LISTED
from analysis.momentum.spike_fade_scalp import scalp_outcomes
from analysis.momentum.spike_fade_study import BAR, DAY, MIN, scanner_lines, to_15m

SANDBOX = ("ETH", "BCH", "DOGE", "ETC", "AVAX", "FIL", "1000PEPE", "SOL", "1000SHIB", "LINK")
START = int(pd.Timestamp("2026-07-01", tz="UTC").value // 10**6)
TOP, MIN_DAYS, MAX_DAYS, QUARTER = 0.10, 30, 365, 0.25
HOLDS = (5, 10, 15)
COST = {"a": 0.00032, "b": 0.00045}
rng = np.random.default_rng(50)
EVENTS = Path(__file__).parent / "data" / "spike_fade" / "lines_events.parquet"


def top_mean(x: np.ndarray) -> float:
    n = max(1, int(round(len(x) * TOP)))
    return float(np.sort(x)[-n:].mean())


def yard_by_day(t: np.ndarray, tr: np.ndarray, days: np.ndarray) -> dict[int, float]:
    """For each UTC day D: top-decile mean of tr over rows whose day is before D (<= 365 days back)."""
    ok = np.isfinite(tr)
    t, tr = t[ok], tr[ok]
    row_day = t - t % DAY
    out = {}
    for d in days:
        m = (row_day < d) & (row_day >= d - MAX_DAYS * DAY)
        if len(np.unique(row_day[m])) >= MIN_DAYS:
            out[int(d)] = top_mean(tr[m])
    return out


def touches(
    sub: pd.DataFrame, th_by_k: pd.Series, pc_by_k: pd.Series, coin: str, name: str
) -> pd.DataFrame:
    key = sub["t"] - sub["t"] % BAR
    th = key.map(th_by_k).to_numpy(dtype=float)
    pc = key.map(pc_by_k).to_numpy(dtype=float)
    o, h, lo, c, t = (sub[x].to_numpy() for x in ("o", "h", "l", "c", "t"))
    kk = key.to_numpy()
    parts = []
    for side, s, ln, cross in (
        ("up", 1, pc * (1 + th / 100), None),
        ("down", -1, pc * (1 - th / 100), None),
    ):
        cross = (h >= ln) if s == 1 else (lo <= ln)
        idx = np.flatnonzero(cross)
        if not len(idx):
            continue
        first = pd.Series(idx, index=kk[idx]).groupby(level=0).min()
        j = first.to_numpy()
        raw = ln[j]
        gapped = (o[j] - raw) * s > 0
        parts.append(
            pd.DataFrame(
                {
                    "coin": coin,
                    "rule": name,
                    "side": side,
                    "k": first.index.to_numpy(),
                    "t_trig": t[j],
                    "line": np.where(gapped, o[j], raw),
                    "th": th[j],
                    "wick": (c[j] - raw) * s < 0,
                }
            )
        )
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()


def boot_mean(d: pd.DataFrame, col: str) -> tuple[float, float]:
    d = d[d[col].notna()]
    if len(d) < 30:
        return (np.nan, np.nan)
    day = (d["t_trig"] // DAY).to_numpy()
    uniq, inv = np.unique(day, return_inverse=True)
    cnt = np.bincount(inv, minlength=len(uniq)).astype(float)
    tot = np.bincount(inv, weights=d[col].to_numpy(), minlength=len(uniq))
    pick = rng.integers(0, len(uniq), (2000, len(uniq)))
    lo, hi = np.percentile(tot[pick].sum(1) / cnt[pick].sum(1), [5, 95])
    return float(lo), float(hi)


def pc(x: float, nd: int = 3) -> str:
    return "-" if not np.isfinite(x) else f"{x * 100:+.{nd}f}%"


def summary(d: pd.DataFrame, label: str, coin_days: float) -> None:
    for side, word in (("up", "short the up touch"), ("down", "buy the down touch")):
        g = d[d["side"] == side]
        if not len(g):
            print(f"{label:<10} {word:<20} n=0")
            continue
        print(
            f"{label:<10} {word:<20} n={len(g):>5}  per coin-day {len(g) / coin_days:.2f}  "
            f"line {g['th'].median():.2f}% away (middle)  wick {g['wick'].mean() * 100:.0f}%"
        )
        for basis, bw in (("a", "at the line "), ("b", "minute late ")):
            bits = []
            for n in HOLDS:
                r = g[f"ret_{basis}_{n}"].dropna()
                bits.append(f"{n:>2}m {(r > 0).mean() * 100:3.0f}% {pc(r.mean())}")
            r10 = g[f"ret_{basis}_10"].dropna()
            lo_, hi_ = boot_mean(g, f"ret_{basis}_10")
            worst = np.sort(r10.to_numpy())[: max(1, len(r10) // 20)].mean()
            print(
                f"    {bw} " + " | ".join(bits) + f" | 10m range {pc(lo_)} to {pc(hi_)}"
                f" | worst 5% avg {pc(worst, 2)} | 10m after rough cost {pc(r10.mean() - COST[basis])}"
                f" | $ on $1,000 x n: {r10.sum() * 1000:+,.0f}"
            )


def main() -> None:
    all_ev, parity = [], []
    days_seen = set()
    for i, coin in enumerate(MFP_LISTED, 1):
        sym = coin + "USDT"
        sub = load_klines(sym, "1m").sort_values("t").drop_duplicates("t").reset_index(drop=True)
        if sub.empty:
            print("no 1m bars:", coin)
            continue
        b = scanner_lines(to_15m(sub, MIN))
        tr15 = (
            (np.maximum(b["h"], b["prev_c"]) - np.minimum(b["l"], b["prev_c"])) / b["prev_c"] * 100
        )
        tr15 = tr15.where(b["full"] & b["full"].shift(1, fill_value=False))
        bday = (b["k"] - b["k"] % DAY).to_numpy()
        days = np.unique(bday)
        y15 = yard_by_day(b["k"].to_numpy(), tr15.to_numpy(), days)
        d1 = load_klines(sym, "1d").sort_values("t").reset_index(drop=True)
        pcd = d1["c"].shift(1).where(d1["t"].diff() == DAY)
        trd = (np.maximum(d1["h"], pcd) - np.minimum(d1["l"], pcd)) / pcd * 100
        yd = yard_by_day(d1["t"].to_numpy(), trd.to_numpy(), days)
        b["th15"] = pd.Series(bday).map(y15).to_numpy()
        b["thd"] = pd.Series(bday).map(yd).to_numpy() * QUARTER
        bk = b.set_index("k")
        # parity: the rolling rule over the whole window
        full_r = touches(sub, bk["th"], bk["prev_c"], coin, "ROLLING")
        parity.append(full_r.groupby("side").size())
        common = bk[(bk.index >= START) & bk[["th", "th15", "thd", "prev_c"]].notna().all(axis=1)]
        days_seen.update((common.index - common.index % DAY).tolist())
        for name, col in (("ROLLING", "th"), ("FIXED-15", "th15"), ("FIXED-D", "thd")):
            ev = touches(sub, common[col], common["prev_c"], coin, name)
            if ev.empty:
                continue
            ev = ev.join(scalp_outcomes(sub, ev, 1))
            ev["y15"] = ev["k"].map(common["th15"])
            ev["yd"] = ev["k"].map(common["thd"])
            ev["roll"] = ev["k"].map(common["th"])
            all_ev.append(ev)
        if i % 10 == 0:
            print(f"  {i}/{len(MFP_LISTED)}", flush=True)
    par = pd.concat(parity, axis=1).fillna(0).sum(axis=1)
    print(
        f"PARITY  rolling rule, whole window: {int(par.sum())} touches (up {int(par['up'])}, down {int(par['down'])});"
        " receipt: 6,275 (2,846 / 3,429)"
    )
    ev = pd.concat(all_ev, ignore_index=True)
    n_days = len(days_seen)
    print(f"WINDOW  {n_days} UTC days from 2026-07-01, {ev['coin'].nunique()} coins")

    for uni, coins in (("ALL 34 MFP COINS", MFP_LISTED), ("THE TEN SANDBOX COINS", SANDBOX)):
        d = ev[ev["coin"].isin(coins)]
        print(f"\n=== {uni} ===  (in profit % / average per trade, before costs)")
        for name in ("ROLLING", "FIXED-15", "FIXED-D"):
            summary(d[d["rule"] == name], name, n_days * len(coins))

    print("\n=== LINE DISTANCE BY RULE (middle coin, % from the last close) ===")
    print(ev.groupby("rule")[["roll", "y15", "yd"]].median().round(2).to_string())

    print("\n=== ROLLING against FIXED-15 on the same 15m bar and side, all 34 coins ===")
    r = ev[ev["rule"] == "ROLLING"].set_index(["coin", "side", "k"])
    f = ev[ev["rule"] == "FIXED-15"].set_index(["coin", "side", "k"])
    both = r.index.intersection(f.index)
    groups = (
        ("both touched, at the ROLLING line", r.loc[both]),
        ("both touched, at the FIXED-15 line", f.loc[both]),
        ("ROLLING only (its line was closer)", r.drop(both)),
        ("FIXED-15 only (rolling line was farther)", f.drop(both)),
    )
    for label, g in groups:
        g = g.reset_index()
        print(
            f"-- {label}: n={len(g)}, rolling line {g['roll'].median():.2f}% away, fixed {g['y15'].median():.2f}%"
        )
        summary(g, "", n_days * len(MFP_LISTED))
    EVENTS.parent.mkdir(parents=True, exist_ok=True)
    ev.to_parquet(EVENTS)
    posthoc(ev, n_days)


def posthoc(ev: pd.DataFrame, n_days: int) -> None:
    """ADDED AFTER THE FIRST READ (2026-12-19). The both / only cut above sorts a touch by whether price
    went on to reach the OTHER line later in the bar, which is hindsight. Replacement, knowable at the
    15m bar's open: which line is closer then. QUIET = the rolling line is closer than the fixed-15 line
    (the last five hours were calmer than the coin's stress bar implies); BUSY = it is farther.
    Second addition: how concentrated each rule's result is in a few days (10 minute hold, line entry).
    """
    print("\n=== POST-HOC 1: by what is known at the bar open (all 34 coins) ===")
    quiet = ev["roll"] < ev["y15"]
    for name in ("ROLLING", "FIXED-15", "FIXED-D"):
        for label, m in (("QUIET hours", quiet), ("BUSY hours", ~quiet)):
            g = ev[(ev["rule"] == name) & m]
            print(
                f"-- {name}, {label}: rolling line {g['roll'].median():.2f}% away, fixed-15 {g['y15'].median():.2f}%"
            )
            summary(g, "", n_days * len(MFP_LISTED))
    print("\n=== POST-HOC 2: concentration by day, 10 minute hold, entry at the line ===")
    for name in ("ROLLING", "FIXED-15", "FIXED-D"):
        for side in ("up", "down"):
            g = ev[(ev["rule"] == name) & (ev["side"] == side) & ev["ret_a_10"].notna()]
            day = g["t_trig"] // DAY
            by = g.groupby(day)["ret_a_10"].agg(["sum", "size"])
            top5n = by["size"].sort_values().tail(5).sum() / by["size"].sum()
            best5 = by["sum"].sort_values().tail(5).index
            worst5 = by["sum"].sort_values().head(5).index
            wo_best = g[~day.isin(best5)]["ret_a_10"].mean()
            wo_worst = g[~day.isin(worst5)]["ret_a_10"].mean()
            month = pd.to_datetime(g["t_trig"], unit="ms", utc=True).dt.strftime("%m")
            bym = g.groupby(month)["ret_a_10"].mean()
            print(
                f"{name:<9} {side:<5} trades {len(g):>5} on {len(by):>3} days; 5 busiest days hold {top5n * 100:.0f}% of"
                f" trades; days up {(by['sum'] > 0).mean() * 100:.0f}%; avg {pc(g['ret_a_10'].mean())}, without 5 best"
                f" days {pc(wo_best)}, without 5 worst {pc(wo_worst)}; months up {(bym > 0).sum()} of {len(bym)}"
                f" ({' '.join(f'{m}:{v * 100:+.2f}' for m, v in bym.items())})"
            )


if __name__ == "__main__":
    main()
