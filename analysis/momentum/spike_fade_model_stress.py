"""TVB-54 stress tests of the 45-day tree model: is there something learned, and what does it rest on?

Exploratory, on the same 155 days as TVB-51 and TVB-53, so nothing here is new evidence for the
strategy. The list below was written before the first run and every row is reported. No row is a
candidate because it scored best; the use is to see what the result depends on.

    uv run python -m analysis.momentum.spike_fade_model_stress --write

Every row walks forward as the deployed method does: rebuilt every 7 days on alerts whose result was
already known, then used on the next 7. Read on the 34 MFP coins. An alert is rated when its forecast
beats 0.032% (the arms' rule); results are after 0.045% (market order both ways).

- placebo   the results are slid along the time-ordered teaching alerts by a random distance, so the
            clusters stay but no input says anything about its own result. What the method makes when
            there is nothing to learn.
- seeds     the deployed settings with other random seeds (each tree sees a random 80% of rows, inputs).
- inputs    one group of inputs left out, or the clock alone.
- window    30, 45, 60 days or everything before.
- Dec 4     that UTC day left out of the scoring, and also out of the teaching.
- rules     no model: buys only; another MFP coin already alerting; both.
- sides     ADDED AFTER THE FIRST RUN, because "buys only" matched the model: what the model adds inside
            the buys and inside the shorts (rated less skipped, against the same placebos), each side by
            month including the 45 days before scoring began, and the 139 coins the arms do not trade.
- account   10% x 3 slots against the same total size in more slots; a higher forecast cut.
"""

from __future__ import annotations

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from analysis.momentum import spike_fade_accounts as sa
from analysis.momentum import spike_fade_model as sm
from analysis.momentum import spike_fade_walkforward as wf

RESULTS = Path(__file__).parent / "results"
COST = sa.COSTS["market"]
DEC4 = int(pd.Timestamp("2026-12-04").value // 10**6 // wf.DAY)
PLACEBOS, SEEDS, DRAWS = 60, 20, 100
GROUPS = {
    "clock": (8, 9, 10, 11),
    "crowd": (4, 5, 6),
    "prior levels": tuple(range(14, 23)),
    "coin and line size": (1, 2, 12, 13),
}
_EV: dict = {}


def slide(y: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """The same results in the same order, started somewhere else: clusters kept, link broken."""
    return np.roll(y, int(rng.integers(len(y) // 10, len(y) - len(y) // 10)))


def walk(
    ev: pd.DataFrame, x: np.ndarray, *, seed: int = sm.SEED, window: int | None = sm.WINDOW_DAYS,
    placebo: int | None = None, skip_day: int | None = None,
) -> np.ndarray:  # fmt: skip
    """Forecast for every alert, by the walk-forward of spike_fade_walkforward.trees."""
    from lightgbm import LGBMRegressor

    days, first, known = wf.clock(ev)
    t, day = ev["t_trig"].to_numpy(), ev["day"].to_numpy()
    y = np.clip(ev["r10"].to_numpy(), -wf.CUT, wf.CUT)
    rng = np.random.default_rng(placebo)
    pred = np.full(len(ev), np.nan)
    start = days[0] + wf.BURN_DAYS
    for i in range(int(start - days[0]), len(days), wf.REFIT_DAYS):
        lo = 0 if window is None else np.searchsorted(t, (days[i] - window) * wf.DAY)
        rows = np.arange(lo, known[i])
        if skip_day is not None:
            rows = rows[day[rows] != skip_day]
        target = y[rows] if placebo is None else slide(y[rows], rng)
        model = LGBMRegressor(**{**sm.TREES, "random_state": seed}).fit(x[rows], target)
        end = first[i + wf.REFIT_DAYS] if i + wf.REFIT_DAYS < len(days) else len(ev)
        pred[first[i] : end] = model.predict(x[first[i] : end])
    return pred


def read(ev: pd.DataFrame, pred: np.ndarray, m: np.ndarray, cut: float = wf.COST) -> dict:
    """m: the alerts read (MFP coins on scored days)."""
    r = ev["r10"].to_numpy()
    take = m & (pred > cut)
    five = wf.fifths(pred, r, m)
    up = (ev["side"] == "up").to_numpy()
    adds = {
        n: float(r[take & s].mean() - r[m & ~take & s].mean())
        for n, s in (("shorts_rated_less_skipped", up), ("buys_rated_less_skipped", ~up))
        if (take & s).any() and (m & ~take & s).any()
    }
    return {
        "rated": int(take.sum()),
        "of": int(m.sum()),
        "avg": float(r[take].mean() - COST) if take.any() else 0.0,
        "skipped_avg": float(r[m & ~take].mean() - COST) if (m & ~take).any() else None,
        "total_500": float((r[take] - COST).sum() * 5),
        "top_less_bottom": five[4][1] - five[0][1],
        "rank_corr": float(pd.Series(pred[m]).corr(pd.Series(r[m]), method="spearman")),
        **adds,
        "avg_without_dec4": float(r[take & (ev["day"].to_numpy() != DEC4)].mean() - COST),
    }


def _load() -> None:
    ev = wf.prepare(sm.load_table())
    scored = ev["day"].to_numpy() >= ev["day"].min() + wf.BURN_DAYS
    _EV.update(ev=ev, x=sm.history_inputs(ev), m=scored & ev["symbol"].isin(sm.MFP_SYMBOLS))
    _EV["m"] = np.asarray(_EV["m"])


def job(args: tuple[str, dict]) -> tuple[str, dict]:
    name, kw = args
    kw = dict(kw)
    drop, keep = kw.pop("drop", None), kw.pop("keep", None)
    ev, x, m = _EV["ev"], _EV["x"], _EV["m"]
    if drop is not None:
        x = np.delete(x, drop, axis=1)
    if keep is not None:
        x = x[:, keep]
    if kw.get("skip_day") is not None:
        m = m & (ev["day"].to_numpy() != kw["skip_day"])
    return name, read(ev, walk(ev, x, **kw), m)


def plans() -> list[tuple[str, dict]]:
    out = [("deployed", {})]
    out += [(f"placebo/{i}", {"placebo": i}) for i in range(PLACEBOS)]
    out += [(f"seed/{i}", {"seed": 1000 + i}) for i in range(SEEDS)]
    out += [(f"without {g}", {"drop": c}) for g, c in GROUPS.items()]
    out += [("clock only", {"keep": GROUPS["clock"]})]
    out += [(f"window {w or 'all'}", {"window": w}) for w in (30, 60, None)]
    return [*out, ("Dec 4 not taught, not scored", {"skip_day": DEC4})]


def mean_range(v: np.ndarray, day: np.ndarray, all_days: np.ndarray) -> list[float]:
    """[trades, average after cost, 5%, 95%] resampling whole days."""
    if not len(v):
        return [0, 0.0, 0.0, 0.0]
    g = pd.DataFrame({"v": v - COST, "n": 1}).groupby(day).sum().reindex(all_days, fill_value=0)
    i = np.random.default_rng(sa.SEED).integers(0, len(all_days), (4000, len(all_days)))
    avg = g["v"].to_numpy()[i].sum(1) / np.maximum(g["n"].to_numpy()[i].sum(1), 1)
    return [len(v), float(v.mean() - COST), *(float(np.quantile(avg, q)) for q in (0.05, 0.95))]


def sides(ev: pd.DataFrame, pred: np.ndarray, m: np.ndarray) -> dict:
    r, day = ev["r10"].to_numpy(), ev["day"].to_numpy()
    up, mfp = (ev["side"] == "up").to_numpy(), ev["symbol"].isin(sm.MFP_SYMBOLS).to_numpy()
    scored = day >= day.min() + wf.BURN_DAYS
    month = pd.to_datetime(ev["t_trig"], unit="ms").dt.strftime("%Y-%m").to_numpy()
    out = {}
    for who, coins in (("34 coins", mfp), ("the other coins", ~mfp)):
        for side, sel in (("buys", ~up), ("shorts", up)):
            for name, pick, when in (
                ("all, before scoring", np.ones(len(ev), bool), ~scored),
                ("all", np.ones(len(ev), bool), scored),
                ("rated", pred > wf.COST, scored),
                ("skipped", ~(pred > wf.COST), scored),
                ("rated above 0.2%", pred > 0.2, scored),
            ):
                k = coins & sel & pick & when
                out[f"{who} | {side} | {name}"] = mean_range(r[k], day[k], np.unique(day[when]))
    for mo in np.unique(month):
        for side, sel in (("buys", ~up), ("shorts", up)):
            k = mfp & sel & (month == mo)
            out[f"month {mo} | {side}"] = [int(k.sum()), float(r[k].mean() - COST)]
    return out


def accounts(ev: pd.DataFrame, pred: np.ndarray, m: np.ndarray) -> dict:
    """Return and drawdown, middle and 5% to 95% of random orders inside a minute."""
    out = {}
    shapes = ((0.10, 3), (0.05, 6), (0.03, 10))
    buys = (ev["side"] == "down").to_numpy()
    cells = [(f"cut {wf.COST}% | {f:.0%} x {n}", pred > wf.COST, f, n) for f, n in shapes]
    cells += [(f"cut {c}% | 10% x 3", pred > c, 0.10, 3) for c in (0.10, 0.20)]
    cells += [
        ("buys only, no model | 10% x 3", buys, 0.10, 3),
        (f"buys, cut {wf.COST}% | 10% x 3", buys & (pred > wf.COST), 0.10, 3),
        ("buys, cut 0.2% | 10% x 3", buys & (pred > 0.2), 0.10, 3),
    ]
    for name, pick, frac, slots in cells:
        part = ev[m & pick]
        for fill in ("market", "late"):
            r, w = sa.results(part, fill)
            t = part["t_trig"].to_numpy()
            rng = np.random.default_rng(sa.SEED)
            runs = []
            for _ in range(DRAWS):
                i = np.lexsort((rng.random(len(t)), t))
                seq = list(zip(t[i].tolist(), r[i].tolist(), w[i].tolist(), strict=True))
                runs.append(sa.account(seq, frac=frac, slots=slots))
            out[f"{name} | {fill}"] = {
                k: v for k, v in sa._spread(runs).items() if k in ("ret", "dd", "ratio", "taken")
            }
    return out


def prop_jobs(ev: pd.DataFrame, pred: np.ndarray, m: np.ndarray) -> list[tuple]:
    """The prop test of spike_fade_accounts (market cost) for the buys, with and without the model."""
    buys = (ev["side"] == "down").to_numpy()
    all_days = np.unique(ev["day"].to_numpy()[m])
    all_days = np.arange(all_days[0], all_days[-1] + 1)
    out = []
    for name, pick in (("buys only, no model", buys), ("buys, rated", buys & (pred > wf.COST))):
        part = ev[m & pick]
        book = sa.by_day(part, *sa.results(part, "market"), all_days)
        out += [
            (f"{name} | {x:.0f} x room", book, {"mult": x}, "prop", sa.SEED) for x in (2.0, 4.0)
        ]
    return out


def build() -> dict:
    _load()
    ev, m = _EV["ev"], _EV["m"]
    todo = plans()
    with ProcessPoolExecutor(max_workers=8, initializer=_load) as pool:
        rows = dict(pool.map(job, todo))
        pred = walk(ev, _EV["x"])
        prop = {k: v["random"] for k, v in pool.map(sa.job, prop_jobs(ev, pred, m))}
    up = (ev["side"] == "up").to_numpy()
    crowd = sm.history_counts(ev)["earlier_in_bar"].to_numpy() > 0
    rules = {"every alert": m, "buys only": ~up, "another coin already alerting": crowd}
    rules["buys, another coin already alerting"] = ~up & crowd
    for name, sel in rules.items():
        got = read(ev, np.where(sel, 1.0, 0.0) + 1e-9 * np.arange(len(ev)), m)
        rows[f"rule: {name}"] = {k: v for k, v in got.items() if k not in ("top_less_bottom", "rank_corr")}  # fmt: skip
    return {
        "rows": rows,
        "sides": sides(ev, pred, m),
        "accounts": accounts(ev, pred, m),
        "prop": prop,
    }


def text(rep: dict) -> list[str]:
    rows = rep["rows"]
    line = lambda k, s: (  # noqa: E731
        f"  {k:40}{s['rated']:6,d} avg {s['avg']:+.3f} total {s['total_500']:+7,.0f} without Dec 4"
        f" {s['avg_without_dec4']:+.3f}"
        + (f" | top-bottom {s['top_less_bottom']:+.3f} rank corr {s['rank_corr']:+.3f}" if "rank_corr" in s else "")
    )  # fmt: skip
    out = [line(k, s) for k, s in rows.items() if "/" not in k]
    base = rows["deployed"]
    for kind in ("placebo", "seed"):
        got = pd.DataFrame([s for k, s in rows.items() if k.startswith(kind + "/")])
        out += [
            "",
            f"{kind}: {len(got)} runs; 5% / middle / 95%, and runs at or above the deployed",
        ]
        for c in (
            "avg",
            "avg_without_dec4",
            "total_500",
            "top_less_bottom",
            "rank_corr",
            "buys_rated_less_skipped",
            "shorts_rated_less_skipped",
        ):
            q = got[c].quantile([0.05, 0.5, 0.95]).to_numpy()
            out.append(f"  {c:26}{q[0]:+9.3f}{q[1]:+9.3f}{q[2]:+9.3f}   deployed {base[c]:+.3f}, at or above {(got[c] >= base[c]).sum()}")  # fmt: skip
    out += ["", "sides: trades, avg after cost (90% range)"]
    out += [f"  {k:46}{v[0]:6,.0f} {v[1]:+.3f}" + (f" ({v[2]:+.3f} to {v[3]:+.3f})" if len(v) > 2 else "") for k, v in rep["sides"].items()]  # fmt: skip
    out.append("")
    for k, c in rep["accounts"].items():
        q = lambda v: " / ".join(f"{a:+.1f}" for a in v)  # noqa: E731
        out.append(
            f"  {k:36} ret {q(c['ret'])} | dd {q(c['dd'])} | ratio {c['ratio'][1]:+.2f} | {c['taken']:.0f} trades"
        )
    out += [""] + [f"  {k:36}" + "  ".join(f"{n} {v[0]:.0%} (day {v[1]})" for n, v in o.items()) for k, o in rep["prop"].items()]  # fmt: skip
    return out


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split(chr(10))[0])
    ap.add_argument("--write", action="store_true", help="also write results/*.json")
    args = ap.parse_args(argv)
    rep = build()
    print(chr(10).join(text(rep)))
    if args.write:
        (RESULTS / "tvb54_model_stress.json").write_text(
            json.dumps(rep, indent=1) + "\n", encoding="utf-8", newline=""
        )


if __name__ == "__main__":
    main()
