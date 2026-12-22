"""TVB-55 the spike fade on 2025-06-01 to 2026-05-31, a year it has never seen.

The rules and the reading are in SPIKE_FADE_UNSEEN_PREREG.md, committed before the download. This file only
carries them out with the code the known period was read with.

    uv run python -m analysis.momentum.spike_fade_unseen build --period known    # rehearsal: must match
    uv run python -m analysis.momentum.spike_fade_unseen run --period known
    uv run python -m analysis.momentum.spike_fade_unseen fetch --period unseen   # ~3 GB into its own folder
    uv run python -m analysis.momentum.spike_fade_unseen build --period unseen
    uv run python -m analysis.momentum.spike_fade_unseen run --period unseen --write
    uv run python -m analysis.momentum.spike_fade_unseen after --write           # ADDED AFTER the result

`after` was written once the result was read, to explain it: the unseen year with 2025-10-10 (the market-wide
liquidation) left out of the scoring, and a wide stop on both periods. It changes no reading.
"""

from __future__ import annotations

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from analysis import binance_archive as ba
from analysis.momentum import spike_fade_accounts as sa
from analysis.momentum import spike_fade_model as sm
from analysis.momentum import spike_fade_model_stress as st
from analysis.momentum import spike_fade_scalp as sc
from analysis.momentum import spike_fade_study as ss
from analysis.momentum import spike_fade_walkforward as wf

RESULTS = Path(__file__).parent / "results"
KNOWN_ROOT = ba.ROOT
ROOTS = {
    "known": KNOWN_ROOT,
    "unseen": KNOWN_ROOT.with_name("binance_um_2025_26"),
    "reserve": KNOWN_ROOT.with_name("binance_um_2024_25"),
}
TABLES = {
    "known": sm.TABLE.with_name("scalp_binance_rehearsal.parquet"),
    "unseen": sm.TABLE.with_name("scalp_binance_2025_26.parquet"),
    "reserve": sm.TABLE.with_name("scalp_binance_2024_25.parquet"),
}
SPANS = {  # first minute bars, last day, first daily bars
    "unseen": ("2025-06-01", "2026-05-31", "2025-04-01"),
    "reserve": (
        "2024-06-01",
        "2025-05-31",
        "2024-04-01",
    ),  # TVB-56, rules in SPIKE_FADE_SWITCH_PREREG.md
}
PLACEBOS, WORKERS = 60, 10


def coin_map() -> dict[str, str]:
    """HL coin -> Binance symbol, as the known period resolved it."""
    out: dict[str, str] = {}
    for m in sorted(KNOWN_ROOT.glob("manifest_*.json")):
        out.update(json.loads(m.read_text(encoding="utf-8")).get("hl_map", {}))
    return out


def fetch(period: str) -> None:
    ba.ROOT = ROOTS[period]
    first, last, daily = SPANS[period]
    symbols = ",".join(sorted(set(coin_map().values())))
    for interval, start in (("1d", daily), ("1m", first)):
        ba.main(["--symbols", symbols, "--interval", interval, "--start", start, "--end", last,
                 "--no-funding", "--workers", "16"])  # fmt: skip


# ---------------------------------------------------------------- the alert table


def coin_events(args: tuple[str, str, Path]) -> tuple[str, pd.DataFrame, pd.DataFrame] | None:
    """One coin: its alerts and timed exits (spike_fade_study.detect, spike_fade_scalp.scalp_outcomes)."""
    coin, symbol, root = args
    ba.ROOT = root
    m1, d1 = ba.load_klines(symbol, "1m"), ba.load_klines(symbol, "1d")
    if len(m1) < 2000 or not len(d1):
        return None
    ev = ss.detect(m1, ss.MIN, d1, coin)
    if not len(ev):
        return None
    ev["venue"], ev["symbol"] = "binance", symbol
    return coin, ev.join(sc.scalp_outcomes(m1, ev, 1)), pd.DataFrame({"t": d1["t"], "dv": d1["qv"]})


def build(period: str) -> pd.DataFrame:
    jobs = [(c, s, ROOTS[period]) for c, s in sorted(coin_map().items())]
    with ProcessPoolExecutor(WORKERS) as pool:
        got = [x for x in pool.map(coin_events, jobs) if x is not None]
    ev = pd.concat([x[1] for x in got], ignore_index=True)
    ev = ss.add_breadth(ss.add_calendar(ev))
    return sc.add_groups(ev, {coin: d for coin, _ev, d in got})


def differences(ev: pd.DataFrame) -> list[str]:
    """Columns of the rehearsal that are not the known table's, value for value (funding is not built)."""
    old = pd.read_parquet(sm.TABLE)
    key = ["symbol", "side", "k"]
    a, b = (x.sort_values(key).reset_index(drop=True) for x in (old, ev))
    if len(a) != len(b):
        return [f"{len(a)} alerts against {len(b)}"]
    return [c for c in a.columns if c != "funding_h" and not a[c].equals(b[c])]


# ---------------------------------------------------------------- the reading


def _load(path: Path) -> None:
    ev = wf.prepare(sm.load_table(path))
    scored = ev["day"].to_numpy() >= ev["day"].min() + wf.BURN_DAYS
    m = scored & ev["symbol"].isin(sm.MFP_SYMBOLS).to_numpy()
    st._EV.update(ev=ev, x=sm.history_inputs(ev), m=m)


def gap(v: np.ndarray, a: np.ndarray, b: np.ndarray, day: np.ndarray, days: np.ndarray) -> list[float]:  # fmt: skip
    """Average of v over a less over b, with its 90% range from redrawing whole days."""
    s = pd.DataFrame({"a": v * a, "na": a, "b": v * b, "nb": b}, dtype=float).groupby(day).sum()
    s = s.reindex(days, fill_value=0.0).to_numpy()
    d = s[np.random.default_rng(sa.SEED).integers(0, len(days), (4000, len(days)))].sum(1)
    diff = d[:, 0] / np.maximum(d[:, 1], 1) - d[:, 2] / np.maximum(d[:, 3], 1)
    return [float(v[a].mean() - v[b].mean()), *(float(np.quantile(diff, q)) for q in (0.05, 0.95))]


def verdict(stats: dict) -> str:
    if stats["avg"] <= 0:
        return "did not hold"
    return "held up" if stats["avg_lo"] > 0 else "leaning"


def run(period: str) -> dict:
    path = TABLES[period]
    _load(path)
    ev, x, m = st._EV["ev"], st._EV["x"], st._EV["m"]
    day, r10 = ev["day"].to_numpy(), ev["r10"].to_numpy()
    days = np.arange(day[m].min(), day.max() + 1)
    buy = (ev["side"] == "down").to_numpy()
    pred = st.walk(ev, x)
    fixed = sm.Forecaster().booster.predict(x)
    clock_free = st.walk(ev, np.delete(x, st.GROUPS["clock"], axis=1))
    rated = pred > wf.COST
    rules = {
        "every spike": m,
        "buys only": m & buy,
        "the model": m & rated,
        "the model, buys only": m & buy & rated,
    }
    more = {
        "shorts only": m & ~buy,
        "the model, shorts only": m & ~buy & rated,
        "skipped by the model": m & ~rated,
        "the model without its clock": m & (clock_free > wf.COST),
        "the model without its clock, buys only": m & buy & (clock_free > wf.COST),
        "the sandbox model file": m & (fixed > wf.COST),
        "the sandbox model file, buys only": m & buy & (fixed > wf.COST),
    }
    out = {"period": period, "days": [int(days[0]), int(days[-1])], "alerts": int(m.sum()),
           "coins": int(ev.loc[m, "symbol"].nunique()), "rules": {}, "late": {}, "months": {}}  # fmt: skip
    for name, pick in {**rules, **more}.items():
        s = sa.trade_stats(r10[pick] - st.COST, day[pick], days)
        out["rules"][name] = {**s, "reading": verdict(s)}
    other = (day >= days[0]) & ~ev["symbol"].isin(sm.MFP_SYMBOLS).to_numpy()
    out["other coins"] = {
        n: st.mean_range(r10[other & p], day[other & p], days)
        for n, p in (("buys", buy), ("shorts", ~buy), ("rated buys", buy & rated), ("rated shorts", ~buy & rated))
    }  # fmt: skip
    out["gaps"] = {
        "model less buys only": gap(r10, rules["the model"], rules["buys only"], day, days),
        "model on buys less buys only": gap(r10, rules["the model, buys only"], rules["buys only"], day, days),
        "buys: rated less skipped": gap(r10, m & buy & rated, m & buy & ~rated, day, days),
        "shorts: rated less skipped": gap(r10, m & ~buy & rated, m & ~buy & ~rated, day, days),
        "buys less shorts": gap(r10, m & buy, m & ~buy, day, days),
    }  # fmt: skip
    month = pd.to_datetime(ev["t_trig"], unit="ms").dt.strftime("%Y-%m").to_numpy()
    for mo in np.unique(month[m]):
        k = m & (month == mo)
        out["months"][mo] = {
            n: [int((k & p).sum()), float(r10[k & p].mean() - st.COST) if (k & p).any() else 0.0]
            for n, p in (("buys", buy), ("shorts", ~buy), ("the model", rated), ("the model, buys only", rated & buy))
        }  # fmt: skip
    acct, labels = [], []
    for name, pick in rules.items():
        part = ev[pick]
        for fill in ("market", "late"):
            book = sa.by_day(part, *sa.results(part, fill), days)
            if fill == "late":
                out["late"][name] = float((sa.results(part, fill)[0] * 100).mean())
            acct.append((f"{name} | {fill}", book, {"frac": 0.1}, "history", sa.SEED))
            if fill == "market":
                acct += [(f"{name} | {k:.0f} x room", book, {"mult": k}, "prop", sa.SEED) for k in (2.0, 4.0)]  # fmt: skip
    labels = [("deployed", {}), *((f"placebo/{i}", {"placebo": i}) for i in range(PLACEBOS))]
    with ProcessPoolExecutor(WORKERS, initializer=_load, initargs=(path,)) as pool:
        cells = pool.map(sa.job, acct)
        got = dict(pool.map(st.job, labels))
        cells = dict(cells)
    out["accounts"] = {
        k: {a: v[a] for a in ("ret", "dd", "ratio", "taken", "band")} if "ret" in v else v["random"]
        for k, v in cells.items()
    }
    out["placebo"] = {}
    for c in ("avg", "top_less_bottom", "rank_corr", "buys_rated_less_skipped", "shorts_rated_less_skipped"):  # fmt: skip
        v = np.array([s[c] for k, s in got.items() if k.startswith("placebo")])
        real = got["deployed"][c]
        out["placebo"][c] = {"real": real, "at_or_above": int((v >= real).sum()), "runs": len(v),
                             "range": [float(np.quantile(v, q)) for q in (0.05, 0.5, 0.95)]}  # fmt: skip
    return out


CRASH = int(pd.Timestamp("2025-10-10").value // 10**6 // wf.DAY)
STOPS, SLIP = (3.0, 5.0, 10.0), 1.0


def _placebo(i: int | None) -> dict:
    """The deployed walk (None) or a scrambled copy, taught on everything, scored without the crash day."""
    ev, m = st._EV["ev"], st._EV["m"]
    pred = st.walk(ev, st._EV["x"], placebo=i)
    return st.read(ev, pred, m & (ev["day"].to_numpy() != CRASH))


def after() -> dict:
    out: dict = {"without the crash day": {}, "stops": {}}
    for period in ("unseen", "known"):
        path = sm.TABLE if period == "known" else TABLES[period]
        _load(path)
        ev, m = st._EV["ev"], st._EV["m"]
        day, r10 = ev["day"].to_numpy(), ev["r10"].to_numpy()
        days = np.arange(day[m].min(), day.max() + 1)
        buy, rated = (ev["side"] == "down").to_numpy(), st.walk(ev, st._EV["x"]) > wf.COST
        rules = {"every spike": m, "buys only": m & buy, "the model": m & rated, "the model, buys only": m & buy & rated}  # fmt: skip
        if period == "unseen":
            calm, keep = days[days != CRASH], day != CRASH
            for name, pick in {**rules, "shorts only": m & ~buy}.items():
                out["without the crash day"][name] = sa.trade_stats(r10[pick & keep] - st.COST, day[pick & keep], calm)  # fmt: skip
            with ProcessPoolExecutor(WORKERS, initializer=_load, initargs=(path,)) as pool:
                real, *fake = pool.map(_placebo, [None, *range(PLACEBOS)])
            for c in ("avg", "buys_rated_less_skipped"):
                out["without the crash day"][f"placebo {c}"] = {
                    "real": real[c],
                    "at_or_above": sum(f[c] >= real[c] for f in fake),
                }
        against = ev["mae_a_10"].to_numpy() * 100
        for stop in (None, *STOPS):
            r = r10 if stop is None else np.where(against > stop, -(stop + SLIP), r10)
            for name, pick in rules.items():
                part = ev[pick].reset_index(drop=True)
                worst = np.maximum(against[pick], 0)
                if stop is not None:
                    worst = np.minimum(worst, stop + SLIP)
                book = sa.by_day(part, (r[pick] - st.COST) / 100, worst / 100, days)
                _, a = sa.job((name, book, {"frac": 0.1}, "history", sa.SEED))
                out["stops"][f"{period} | {name} | {'no stop' if stop is None else f'{stop:.0f}%'}"] = {
                    "avg": float(r[pick].mean() - st.COST),
                    "hit": int((against[pick] > stop).sum()) if stop is not None else 0,
                    "of": int(pick.sum()), "ret": a["ret"], "dd": a["dd"],
                }  # fmt: skip
    return out


def after_text(o: dict) -> list[str]:
    out = ["unseen year without 2025-10-10 (after the result)"]
    for k, s in o["without the crash day"].items():
        if "real" in s:
            out.append(f"  {k:36} real {s['real']:+.3f}, at or above {s['at_or_above']} of {PLACEBOS}")  # fmt: skip
        else:
            out.append(f"  {k:24}{s['trades']:6,d} {s['avg']:+.3f} ({s['avg_lo']:+.3f} to {s['avg_hi']:+.3f}) win {s['win']:.0%} PF {s['profit_factor']:.2f} worst {s['worst']:+.1f} no best 5 days {s['without_best5']:+.3f}")  # fmt: skip
    out += ["", f"a wide stop, filled {SLIP:.0f} point worse than the stop"]
    for k, s in o["stops"].items():
        out.append(f"  {k:44} avg {s['avg']:+.3f} hit {s['hit']:4d} of {s['of']:5,d} | 10% x 3: ret {s['ret'][1]:+.1f} dd {s['dd'][1]:.1f}")  # fmt: skip
    return out


def text(o: dict) -> list[str]:
    d = [pd.Timestamp(x * wf.DAY, unit="ms").strftime("%Y-%m-%d") for x in o["days"]]
    out = [f"{o['period']}: {d[0]} to {d[1]}, {o['alerts']:,} alerts, {o['coins']} coins", ""]
    for k, s in o["rules"].items():
        out.append(f"  {k:40}{s['trades']:6,d} {s['avg']:+.3f} ({s['avg_lo']:+.3f} to {s['avg_hi']:+.3f}) win {s['win']:.0%} PF {s['profit_factor']:.2f} worst {s['worst']:+.1f} no best 5 days {s['without_best5']:+.3f}  {s['reading']}")  # fmt: skip
    out += ["", "late fill, average: " + ", ".join(f"{k} {v:+.3f}" for k, v in o["late"].items())]
    out += ["", "gaps"] + [f"  {k:32}{v[0]:+.3f} ({v[1]:+.3f} to {v[2]:+.3f})" for k, v in o["gaps"].items()]  # fmt: skip
    out += ["", "placebo"] + [f"  {k:28} real {v['real']:+.3f}, at or above {v['at_or_above']} of {v['runs']}; {v['range'][0]:+.3f} / {v['range'][1]:+.3f} / {v['range'][2]:+.3f}" for k, v in o["placebo"].items()]  # fmt: skip
    out += ["", "other coins"] + [f"  {k:14}{v[0]:7,d} {v[1]:+.3f} ({v[2]:+.3f} to {v[3]:+.3f})" for k, v in o["other coins"].items()]  # fmt: skip
    out += ["", "months"] + [f"  {mo} " + " | ".join(f"{k} {v[0]:4d} {v[1]:+.3f}" for k, v in c.items()) for mo, c in o["months"].items()]  # fmt: skip
    out += ["", "accounts"]
    for k, c in o["accounts"].items():
        if "ret" in c:
            q = lambda v: " / ".join(f"{a:+.1f}" for a in v)  # noqa: E731
            out.append(f"  {k:34} ret {q(c['ret'])} | dd {q(c['dd'])} | ratio {c['ratio'][1]:+.2f} | {c['taken']:.0f} trades")  # fmt: skip
        else:
            out.append(f"  {k:34} " + "  ".join(f"{n} {v[0]:.0%} (day {v[1]})" for n, v in c.items()))  # fmt: skip
    return out


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split(chr(10))[0])
    ap.add_argument("cmd", choices=["fetch", "build", "run", "after"])
    ap.add_argument("--period", choices=["known", *SPANS], default="known")
    ap.add_argument("--write", action="store_true", help="also write results/*.json")
    args = ap.parse_args(argv)
    if args.cmd == "fetch":
        fetch(args.period)
    elif args.cmd == "build":
        ev = build(args.period)
        ev.to_parquet(TABLES[args.period], index=False)
        print(f"{len(ev):,} alerts, {ev['symbol'].nunique()} coins")
        if args.period == "known":
            print("columns that differ from the known table:", differences(ev) or "none")
    elif args.cmd == "after":
        rep = after()
        print(chr(10).join(after_text(rep)))
        if args.write:
            (RESULTS / "tvb55_after.json").write_text(
                json.dumps(rep, indent=1) + "\n", encoding="utf-8", newline=""
            )
    else:
        rep = run(args.period)
        print(chr(10).join(text(rep)))
        if args.write:
            path = RESULTS / f"tvb55_{args.period}.json"
            path.write_text(json.dumps(rep, indent=1) + "\n", encoding="utf-8", newline="")


if __name__ == "__main__":
    main()
