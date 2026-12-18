"""TVB-49 spike-fade event study: every hip3-scanner [SPIKE] alert, replayed, with what happened next.

Data product, not a strategy. Definitions below were fixed and committed BEFORE any outcome was read;
cuts added after the first read must be labeled post-hoc in the receipt.

THE EVENT (scanner rule, hip3-scanner src/rules.js:409-429 and src/metrics.js:122, config mult 3,
minPct 0.75; read 2026-12-18)
- normal range  ntr(k) = mean over the 20 closed 15m bars before bar k of the true range in % of that
  bar's prior close (needs 21 closed bars; a data gap inside the 20 makes ntr undefined).
- line          th(k) = max(0.75%, 3 x ntr(k)); up line = prevC x (1 + th), down line = prevC x (1 - th),
  prevC = close of bar k-1.
- trigger       the first sub-bar inside 15m bar k whose high reaches the up line (low reaches the down
  line). Sub-bar = the finest bars available (1m Binance; 1m / 5m / 15m Hyperliquid). At most one event
  per coin, per direction, per 15m bar. If one sub-bar crosses both lines, both events are kept and
  flagged `both_in_subbar` (their order cannot be known).
- The scanner compares the venue MID; bars carry trade prices. A trade high sits about half a spread
  above the mid, so the replay can fire marginally early on thin books. Accepted, stated.

THE TRADE BEING MEASURED (a fader: short an up-spike, long a down-spike; no costs here)
- entry A = the line price at the trigger (what a perfectly fast fill at the alert would get); if the
  sub-bar OPENED beyond the line (price jumped between bars), entry A = that open (`gapped_open`).
- entry B = the close of the trigger sub-bar (about one sub-bar later; on 15m data, the bar close).
- horizons 15m, 30m, 1h, 4h, counted from the END of the trigger sub-bar.
- fade return = the fader's return from entry to the close at the horizon (+ = the fade worked).
- worst adverse move (MAE) = the furthest price went against the fader from entry A, over the trigger
  sub-bar plus the horizon. Including the trigger sub-bar's own high (for an up event) is exact, not
  conservative: price had never been above the line before the cross, so that high came after it.
- best favourable move (MFE) = over the horizon only (the trigger sub-bar's low may predate the cross).

SPLITS (fixed now; none is searched over)
- size at the alert minute  = the trigger sub-bar's extreme vs prevC, in multiples of ntr (known about
  one sub-bar after the alert). The alert text's own number is ~3.0x by construction (it fires on the
  first tick over a 3x line), so it is recorded as `alert_mult` but not used as a split.
- size by bar end (HINDSIGHT) = the 15m bar's extreme vs prevC in multiples of ntr.  Bins 3-4, 4-6, 6+.
- repeat = the same coin fired the same direction on the previous 15m bar.
- two-sided spike bar (known at bar CLOSE) = the 15m bar gave back at least half of its move from prevC
  by its close: up: high - close >= 0.5 x (high - prevC). Outcomes for this split are also reported
  from the bar close, since that is when it becomes known.
- level at the alert (prior day / week / month high for up events, low for down; UTC periods, weeks
  from Monday 00:00 UTC; levels from daily bars of the SAME venue):
    'into' = the line price is within 1 x ntr% of the level (either side);
    'under' = the level is more than 1 ntr above the line (not reached yet; mirrored for down);
    'through' = the line is already more than 1 ntr beyond the level.
  plus `rejected_<tf>` (known at bar close) = the bar's high reached the band and it closed back under.
- breadth = how many coins fired the same direction in the same 15m bar: lone 1, cluster 2-4, broad 5+.
- calendar: weekday vs weekend (UTC Saturday/Sunday); US-open hour = trigger in 09:30-10:29 New York.
- venue (Hyperliquid vs Binance overlap only): did the other venue also fire that coin, that
  direction, within the same or the adjacent 15m bar.
- funding: last SETTLED rate before the trigger, per hour (Binance rate / its interval hours; HL hourly).
  Split (added by Claude, not in the handoff list): funding crowded WITH the spike (positive on an up
  spike: longs were paying) vs against it.
- Splits measured from the 15m bar close (two-sided, rejected) also take their worst adverse move from
  the bar close (`mae_close_*`).

    uv run python -m analysis.momentum.spike_fade_study detect --venue binance
"""

from __future__ import annotations

import argparse
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

from analysis.domino.census import week_start

HERE = Path(__file__).parent
OUT = HERE / "data" / "spike_fade" / "events"
MIN = 60_000
BAR = 15 * MIN
DAY = 1440 * MIN
HORIZONS = {"15m": 15, "30m": 30, "1h": 60, "4h": 240}
MULT, MIN_PCT, NTR_N = 3.0, 0.75, 20
NY = ZoneInfo("America/New_York")


# ---------------------------------------------------------------- bars


def to_15m(sub: pd.DataFrame, res_ms: int) -> pd.DataFrame:
    """15m bars from sub-bars; `full` = every sub-bar present."""
    key = sub["t"] - sub["t"] % BAR
    g = sub.assign(k=key).groupby("k", sort=True)
    b = pd.DataFrame(
        {
            "o": g["o"].first(),
            "h": g["h"].max(),
            "l": g["l"].min(),
            "c": g["c"].last(),
            "n": g["t"].size(),
        }
    )
    b["full"] = b["n"] == BAR // res_ms
    b.index.name = "k"
    return b.reset_index()


def scanner_lines(b15: pd.DataFrame) -> pd.DataFrame:
    """ntr and the up / down lines for each 15m bar (from the bars before it)."""
    b = b15.copy()
    contiguous = b["k"].diff() == BAR
    prev_c = b["c"].shift(1).where(contiguous)
    tr = (np.maximum(b["h"], prev_c) - np.minimum(b["l"], prev_c)) / prev_c * 100
    tr = tr.where(b["full"] & b["full"].shift(1, fill_value=False))
    b["ntr"] = tr.rolling(NTR_N, min_periods=NTR_N).mean().shift(1)
    b["prev_c"] = prev_c
    b["th"] = np.maximum(MIN_PCT, MULT * b["ntr"])
    b["up_line"] = b["prev_c"] * (1 + b["th"] / 100)
    b["dn_line"] = b["prev_c"] * (1 - b["th"] / 100)
    return b


def daily_levels(d1: pd.DataFrame) -> pd.DataFrame:
    """Per UTC day: prior day / week / month high and low (complete periods only)."""
    d = d1[["t", "h", "l"]].copy()
    d["wk"] = d["t"].map(week_start)
    dt = pd.to_datetime(d["t"], unit="ms", utc=True)
    d["mo"] = dt.dt.year * 100 + dt.dt.month
    out = pd.DataFrame({"day": d["t"]})
    out["pdh"] = d["h"].shift(1).where(d["t"].diff() == DAY)
    out["pdl"] = d["l"].shift(1).where(d["t"].diff() == DAY)
    d["days_in_mo"] = dt.dt.days_in_month
    for col, kh, kl in (("wk", "pwh", "pwl"), ("mo", "pmh", "pml")):
        agg = d.groupby(col).agg(
            h=("h", "max"), lo=("l", "min"), n=("t", "size"), need=("days_in_mo", "first")
        )
        need = 7 if col == "wk" else agg["need"]
        # a prior period counts only if every one of its days is in the data
        full = agg[["h", "lo"]].where(agg["n"] == need)
        if col == "wk":
            prev_key = d[col] - 7 * DAY
        else:
            prev_key = d[col].map(lambda m: m - 1 if m % 100 > 1 else (m // 100 - 1) * 100 + 12)
        out[kh] = prev_key.map(full["h"]).values
        out[kl] = prev_key.map(full["lo"]).values
    return out


# ---------------------------------------------------------------- events


def detect(sub: pd.DataFrame, res_ms: int, d1: pd.DataFrame, coin: str) -> pd.DataFrame:
    """Every scanner event for one coin, with outcomes and the per-coin splits."""
    sub = sub.sort_values("t").drop_duplicates("t").reset_index(drop=True)
    b = scanner_lines(to_15m(sub, res_ms)).set_index("k")
    key = sub["t"] - sub["t"] % BAR
    up_line = key.map(b["up_line"]).to_numpy()
    dn_line = key.map(b["dn_line"]).to_numpy()
    o, h, lo, c, t = (sub[x].to_numpy() for x in ("o", "h", "l", "c", "t"))
    cross_up = h >= up_line
    cross_dn = lo <= dn_line

    rows = []
    for side, cross in (("up", cross_up), ("down", cross_dn)):
        idx = np.flatnonzero(cross)
        if not len(idx):
            continue
        first = pd.Series(idx, index=key.to_numpy()[idx]).groupby(level=0).min()
        for k, j in first.items():
            rows.append((side, int(k), int(j)))
    if not rows:
        return pd.DataFrame()

    lv = daily_levels(d1).set_index("day")
    n_sub = len(sub)
    recs = []
    for side, k, j in rows:
        bar = b.loc[k]
        s = 1 if side == "up" else -1  # +1 = spike up, fader is short
        line = bar["up_line"] if s == 1 else bar["dn_line"]
        # a sub-bar that OPENS beyond the line crossed it between bars: the alert saw the open, not the line
        gapped = (o[j] - line) * s > 0
        line = o[j] if gapped else line
        prev_c, ntr = bar["prev_c"], bar["ntr"]
        ext_sub = h[j] if s == 1 else lo[j]
        ext_bar = bar["h"] if s == 1 else bar["l"]
        r = {
            "coin": coin,
            "side": side,
            "k": k,
            "t_trig": int(t[j]),
            "res_min": res_ms // MIN,
            "prev_c": prev_c,
            "ntr": ntr,
            "th": bar["th"],
            "line": line,
            "gapped_open": bool(gapped),
            "floor_binds": bar["th"] > MULT * ntr + 1e-12,
            "alert_mult": bar["th"] / ntr,
            "mult_alert_min": abs(ext_sub / prev_c - 1) * 100 / ntr,
            "mult_bar_end": abs(ext_bar / prev_c - 1) * 100 / ntr,
            "both_in_subbar": bool(cross_up[j] and cross_dn[j]),
            "bar_close": bar["c"],
            "bar_full": bool(bar["full"]),
            "entry_b": c[j],
        }
        r.update(
            {
                k_: v
                for k_, v in outcomes_b(h, lo, c, t, j, s, res_ms).items()
                if not k_.startswith("ret_b")
            }
        )
        move = (ext_bar - prev_c) * s
        r["two_sided"] = bool(move > 0 and (ext_bar - bar["c"]) * s >= 0.5 * move)

        for name, mins in HORIZONS.items():
            n = mins * MIN // res_ms
            end = j + n
            ok = end < n_sub and t[end] == t[j] + n * res_ms
            if not ok:
                for f in ("ret_a", "ret_b", "mae", "mfe"):
                    r[f"{f}_{name}"] = np.nan
                continue
            px = c[end]
            r[f"ret_a_{name}"] = (line - px) / line * s
            r[f"ret_b_{name}"] = (c[j] - px) / c[j] * s
            if s == 1:
                r[f"mae_{name}"] = h[j : end + 1].max() / line - 1
                r[f"mfe_{name}"] = 1 - lo[j + 1 : end + 1].min() / line
            else:
                r[f"mae_{name}"] = 1 - lo[j : end + 1].min() / line
                r[f"mfe_{name}"] = h[j + 1 : end + 1].max() / line - 1
        # outcomes from the 15m bar close (the two-sided split is only known then)
        jc = j + (k + BAR - t[j]) // res_ms - 1  # last sub-bar of the spike bar
        jc_ok = 0 <= jc < n_sub and t[jc] == k + BAR - res_ms
        for name, mins in HORIZONS.items():
            end = jc + mins * MIN // res_ms
            ok = jc_ok and end < n_sub and t[end] == t[jc] + (end - jc) * res_ms
            r[f"ret_close_{name}"] = (bar["c"] - c[end]) / bar["c"] * s if ok else np.nan
            if not ok:
                r[f"mae_close_{name}"] = np.nan
            elif s == 1:
                r[f"mae_close_{name}"] = max(0.0, h[jc + 1 : end + 1].max() / bar["c"] - 1)
            else:
                r[f"mae_close_{name}"] = max(0.0, 1 - lo[jc + 1 : end + 1].min() / bar["c"])

        day = t[j] - t[j] % DAY
        if day in lv.index:
            L = lv.loc[day]
            for tf, (hi, low) in {
                "d": ("pdh", "pdl"),
                "w": ("pwh", "pwl"),
                "m": ("pmh", "pml"),
            }.items():
                level = L[hi] if s == 1 else L[low]
                if not np.isfinite(level):
                    r[f"lvl_{tf}"] = "unknown"
                    r[f"rejected_{tf}"] = np.nan
                    continue
                gap = (line / level - 1) * 100 * s  # + = line already beyond the level
                r[f"lvl_{tf}"] = "into" if abs(gap) <= ntr else ("through" if gap > 0 else "under")
                band = level * (1 - s * ntr / 100)
                tagged = (ext_bar - band) * s >= 0
                r[f"rejected_{tf}"] = bool(tagged and (bar["c"] - level) * s < 0)
        else:
            for tf in ("d", "w", "m"):
                r[f"lvl_{tf}"] = "unknown"
                r[f"rejected_{tf}"] = np.nan
        recs.append(r)

    ev = pd.DataFrame(recs).sort_values(["k", "side"]).reset_index(drop=True)
    prev_keys = set(zip(ev["side"], ev["k"]))
    ev["repeat"] = [(sd, k - BAR) in prev_keys for sd, k in zip(ev["side"], ev["k"])]
    return ev


def add_calendar(ev: pd.DataFrame) -> pd.DataFrame:
    ts = pd.to_datetime(ev["t_trig"], unit="ms", utc=True)
    ev["weekend"] = ts.dt.dayofweek >= 5
    ny = ts.dt.tz_convert(NY)
    mins = ny.dt.hour * 60 + ny.dt.minute
    ev["us_open_hour"] = (mins >= 9 * 60 + 30) & (mins < 10 * 60 + 30)
    ev["hour_utc"] = ts.dt.hour
    return ev


def add_breadth(ev: pd.DataFrame) -> pd.DataFrame:
    n = ev.groupby(["side", "k"])["coin"].transform("nunique")
    ev["breadth_n"] = n
    ev["breadth"] = np.where(n == 1, "lone", np.where(n <= 4, "cluster 2-4", "broad 5+"))
    return ev


def add_funding(ev: pd.DataFrame, funding: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """funding[coin]: columns t (ms) and rate_h (per hour). Last settled value before the trigger."""
    vals = np.full(len(ev), np.nan)
    for coin, grp in ev.groupby("coin"):
        f = funding.get(coin)
        if f is None or not len(f):
            continue
        f = f.sort_values("t")
        pos = np.searchsorted(f["t"].to_numpy(), grp["t_trig"].to_numpy(), side="right") - 1
        ok = pos >= 0
        out = np.full(len(grp), np.nan)
        out[ok] = f["rate_h"].to_numpy()[pos[ok]]
        vals[grp.index.to_numpy()] = out
    ev["funding_h"] = vals
    return ev


# ---------------------------------------------------------------- venues


def run_binance() -> pd.DataFrame:
    import json

    from analysis.binance_archive import ROOT, load_funding, load_klines

    manifests = sorted(ROOT.glob("manifest_*.json"))
    hl_map: dict[str, str] = {}
    for m in manifests:
        hl_map.update(json.loads(m.read_text(encoding="utf-8")).get("hl_map", {}))
    frames, funding = [], {}
    for k, (coin, sym) in enumerate(sorted(hl_map.items()), 1):
        m1 = load_klines(sym, "1m")
        d1 = load_klines(sym, "1d")
        if len(m1) < 2000 or not len(d1):
            continue
        ev = detect(m1, MIN, d1, coin)
        if len(ev):
            ev["venue"] = "binance"
            ev["symbol"] = sym
            frames.append(ev)
        f = load_funding(sym)
        if len(f):
            funding[coin] = pd.DataFrame({"t": f["t"], "rate_h": f["rate"] / f["interval_h"]})
        if k % 25 == 0:
            print(f"  binance {k}/{len(hl_map)}", flush=True)
    ev = pd.concat(frames, ignore_index=True)
    return add_funding(add_breadth(add_calendar(ev)), funding)


def outcomes_b(h, lo, c, t, j: int, s: int, res_ms: int) -> dict:
    """Entry at the CLOSE of sub-bar j (one bar after the alert): return, worst adverse and best
    favourable move over the next 15m / 30m / 1h / 4h. Used identically for both event definitions."""
    r = {}
    for name, mins in HORIZONS.items():
        end = j + mins * MIN // res_ms
        if end >= len(c) or t[end] != t[j] + (end - j) * res_ms:
            r[f"ret_b_{name}"] = r[f"mae_b_{name}"] = r[f"mfe_b_{name}"] = np.nan
            continue
        e = c[j]
        r[f"ret_b_{name}"] = (e - c[end]) / e * s
        if s == 1:
            r[f"mae_b_{name}"] = max(0.0, h[j + 1 : end + 1].max() / e - 1)
            r[f"mfe_b_{name}"] = max(0.0, 1 - lo[j + 1 : end + 1].min() / e)
        else:
            r[f"mae_b_{name}"] = max(0.0, 1 - lo[j + 1 : end + 1].min() / e)
            r[f"mfe_b_{name}"] = max(0.0, h[j + 1 : end + 1].max() / e - 1)
    return r


def detect_smd(sub: pd.DataFrame, d1: pd.DataFrame, coin: str, min_tier: int = 2) -> pd.DataFrame:
    """SMD v5.1 events (the port, default inputs) at its default alert tier (strong and above), on 1m
    bars, with the same entry-at-close outcomes and the same level / calendar splits as the scanner."""
    from analysis.momentum.smd51 import smd51

    sub = sub.sort_values("t").drop_duplicates("t").reset_index(drop=True)
    out = smd51(sub[["t", "o", "h", "l", "c"]])
    b = scanner_lines(to_15m(sub, MIN)).set_index("k")
    lv = daily_levels(d1).set_index("day")
    h, lo, c, t = (sub[x].to_numpy() for x in ("h", "l", "c", "t"))
    recs = []
    for side, col in (("up", "fire_up"), ("down", "fire_dn")):
        s = 1 if side == "up" else -1
        for j in np.flatnonzero(out[col].to_numpy() >= min_tier):
            k = int(t[j] - t[j] % BAR)
            ntr = b["ntr"].get(k, np.nan)
            r = {
                "coin": coin,
                "side": side,
                "k": k,
                "t_trig": int(t[j]),
                "tier": int(out[col].iat[j]),
                "score": float(out["score_up" if s == 1 else "score_dn"].iat[j]),
                "win_bars": int(out["win_up" if s == 1 else "win_dn"].iat[j]),
                "pct": float(out["pct_up" if s == 1 else "pct_dn"].iat[j]),
                "ntr": ntr,
                "entry_b": c[j],
            }
            r.update(outcomes_b(h, lo, c, t, j, s, MIN))
            day = t[j] - t[j] % DAY
            for tf, (hi, low) in {
                "d": ("pdh", "pdl"),
                "w": ("pwh", "pwl"),
                "m": ("pmh", "pml"),
            }.items():
                level = lv[hi if s == 1 else low].get(day, np.nan)
                if not (np.isfinite(level) and np.isfinite(ntr)):
                    r[f"lvl_{tf}"] = "unknown"
                    continue
                gap = (c[j] / level - 1) * 100 * s
                r[f"lvl_{tf}"] = "into" if abs(gap) <= ntr else ("through" if gap > 0 else "under")
            recs.append(r)
    if not recs:
        return pd.DataFrame()
    ev = pd.DataFrame(recs).sort_values(["t_trig", "side"]).reset_index(drop=True)
    prev = set(zip(ev["side"], ev["k"]))
    ev["repeat"] = [(sd, k - BAR) in prev for sd, k in zip(ev["side"], ev["k"])]
    return ev


def run_binance_smd() -> pd.DataFrame:
    import json

    from analysis.binance_archive import ROOT, load_funding, load_klines

    hl_map: dict[str, str] = {}
    for m in sorted(ROOT.glob("manifest_*.json")):
        hl_map.update(json.loads(m.read_text(encoding="utf-8")).get("hl_map", {}))
    frames, funding = [], {}
    for k, (coin, sym) in enumerate(sorted(hl_map.items()), 1):
        m1, d1 = load_klines(sym, "1m"), load_klines(sym, "1d")
        if len(m1) < 2000 or not len(d1):
            continue
        ev = detect_smd(m1, d1, coin)
        if len(ev):
            ev["venue"], ev["symbol"] = "binance", sym
            frames.append(ev)
        f = load_funding(sym)
        if len(f):
            funding[coin] = pd.DataFrame({"t": f["t"], "rate_h": f["rate"] / f["interval_h"]})
        if k % 25 == 0:
            print(f"  smd {k}/{len(hl_map)}", flush=True)
    ev = pd.concat(frames, ignore_index=True)
    return add_funding(add_breadth(add_calendar(ev)), funding)


HL_SNAPSHOTS = HERE / "data" / "spike_fade"
HL_RES = {"1m": MIN, "5m": 5 * MIN, "15m": BAR}


def load_hl(coin: str, iv: str) -> pd.DataFrame:
    """Every snapshot's bars for one coin and interval, unioned (later snapshots extend 1m history)."""
    import json

    frames = []
    for snap in sorted(p for p in HL_SNAPSHOTS.iterdir() if p.is_dir() and p.name[:8].isdigit()):
        f = snap / f"{coin}_{iv}.json"
        if f.exists():
            rows = json.loads(f.read_text(encoding="utf-8"))
            frames.append(
                pd.DataFrame(
                    {
                        "t": [r["t"] for r in rows],
                        "o": [float(r["o"]) for r in rows],
                        "h": [float(r["h"]) for r in rows],
                        "l": [float(r["l"]) for r in rows],
                        "c": [float(r["c"]) for r in rows],
                    }
                )
            )
    if not frames:
        return pd.DataFrame(columns=["t", "o", "h", "l", "c"])
    return (
        pd.concat(frames).drop_duplicates("t", keep="last").sort_values("t").reset_index(drop=True)
    )


def load_hl_funding(coin: str) -> pd.DataFrame:
    import json

    frames = []
    for snap in sorted(p for p in HL_SNAPSHOTS.iterdir() if p.is_dir() and p.name[:8].isdigit()):
        f = snap / f"{coin}_funding.json"
        if f.exists():
            rows = json.loads(f.read_text(encoding="utf-8"))
            frames.append(
                pd.DataFrame(
                    {
                        "t": [r["time"] for r in rows],
                        "rate_h": [float(r["fundingRate"]) for r in rows],
                    }
                )
            )
    if not frames:
        return pd.DataFrame(columns=["t", "rate_h"])
    return pd.concat(frames).drop_duplicates("t").sort_values("t")


def run_hyperliquid() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Returns (best, every): `every` has one row per event per resolution that saw it (for the
    resolution-sensitivity check); `best` keeps, per coin / side / 15m bar, the finest resolution."""
    import json

    snaps = sorted(p for p in HL_SNAPSHOTS.iterdir() if p.is_dir() and p.name[:8].isdigit())
    manifest = json.loads((snaps[-1] / "manifest.json").read_text(encoding="utf-8"))
    uni = manifest["universe"]
    frames, funding = [], {}
    for k, u in enumerate(uni, 1):
        coin = u["coin"]
        d1 = load_hl(coin, "1d")
        if not len(d1):
            continue
        for iv, res in HL_RES.items():
            sub = load_hl(coin, iv)
            if len(sub) < 30 * BAR // res:
                continue
            ev = detect(sub, res, d1, coin)
            if len(ev):
                ev["venue"] = "hyperliquid"
                ev["delisted"] = u["delisted"]
                frames.append(ev)
        f = load_hl_funding(coin)
        if len(f):
            funding[coin] = f
        if k % 25 == 0:
            print(f"  hyperliquid {k}/{len(uni)}", flush=True)
    every = pd.concat(frames, ignore_index=True)
    every = add_calendar(every)
    best = (
        every.sort_values("res_min")
        .drop_duplicates(["coin", "side", "k"], keep="first")
        .reset_index(drop=True)
    )
    best = add_funding(add_breadth(best), funding)
    return best, every


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=["detect"])
    ap.add_argument("--venue", choices=["binance", "hyperliquid", "binance_smd"], default="binance")
    args = ap.parse_args(argv)
    OUT.mkdir(parents=True, exist_ok=True)
    if args.venue == "binance":
        ev = run_binance()
    elif args.venue == "binance_smd":
        ev = run_binance_smd()
    else:
        ev, every = run_hyperliquid()
        every.to_parquet(OUT / "events_hyperliquid_every_res.parquet", index=False)
    path = OUT / f"events_{args.venue}.parquet"
    ev.to_parquet(path, index=False)
    print(f"{len(ev)} events, {ev['coin'].nunique()} coins -> {path}")


if __name__ == "__main__":
    main()
