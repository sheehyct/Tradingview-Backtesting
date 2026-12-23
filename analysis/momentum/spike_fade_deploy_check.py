"""TVB-57 the two proposed sandbox arms replayed exactly as they would run, before they are started.

Exploratory, on the three periods already read (2024-07-16 to 2025-05-31 and 2025-07-16 to 2026-12-17). It
selects nothing. Written for the review packet to answer what the TVB-56 tables leave open:

1. pooled    every drop, and the drops three slots would take, over all periods in one number.
2. same coin the TVB-56 replay lets one coin hold two slots (an alert at the end of a bar and another early
             in the next); the live program refuses the second. What does that change?
3. 28 days   the live rules (2 x room, floor $9,500, target $11,000, start again after either, the pause
             carried over) started on every day and stopped after 28 days: what range is normal, and how
             often do the two arms differ at all?
4. holds     the average drop at 1 to 15 minutes in each period: is 10 minutes special?
5. coins     how many of the coins average above zero, by period.

The account below is written apart from spike_fade_switch.play and must give its balance when the same-coin
rule is off (`agrees`).

    uv run python -m analysis.momentum.spike_fade_deploy_check --write
"""

from __future__ import annotations

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from analysis.momentum import spike_fade_model as sm
from analysis.momentum import spike_fade_model_stress as st
from analysis.momentum import spike_fade_switch as sw
from analysis.momentum import spike_fade_unseen as su
from analysis.momentum import spike_fade_walkforward as wf

RESULTS = Path(__file__).parent / "results"
BASE, FLOOR, TARGET, SLOTS, HOLD = 10_000.0, 9_500.0, 11_000.0, 3, 10
COST, DAY_MIN, RUN_DAYS, SEED = 0.00045, 1440, 28, 57
CUT = sw.day_of("2026-06-01")
PERIODS = ("Jul 2024 to May 2025", "Jul 2025 to May 2026", "Jun to Dec 2026")
HOLDS = (1, 2, 3, 5, 10, 15)


def drops(period: str) -> tuple[dict, pd.DataFrame]:
    """The cached minute paths of the drops, with each alert's coin and its table row beside them."""
    sw._D.clear()
    d = sw.load(period)
    if period == "seen":
        old, new = sm.load_table(su.TABLES["unseen"]), sm.load_table(sm.TABLE)
        both = pd.concat([old, new[old.columns.intersection(new.columns)]], ignore_index=True)
    else:
        both = sm.load_table(su.TABLES["reserve"])
    ev = wf.prepare(both)
    keep = ev["symbol"].isin(sm.MFP_SYMBOLS) & (ev["day"] >= ev["day"].min() + wf.BURN_DAYS)
    e = ev[keep].reset_index(drop=True)
    assert (e["t_trig"].to_numpy() // wf.MIN == d["minute"]).all()
    k = d["side"] < 0
    out = {x: d[x][k] for x in ("minute", "against", "mark")}
    return out | {"coin": pd.factorize(e["symbol"][k])[0]}, e[k].reset_index(drop=True)


def run(
    d: dict, order: np.ndarray, *, frac: float | None = None, mult: float = 2.0, loss: float | None = None,
    one_a_coin: bool = True, until: int | None = None, watch: np.ndarray | None = None, first: bool = False,
) -> dict:  # fmt: skip
    """One account over `order`. With `frac` it has no floor and no target; else the live prop rules, with
    a new $10,000 after a pass or a fail and the 24 hour pause carried into it.

    loss   the first switch: 24 hours off after a HELD trade closes that far down.
    watch  the switch as amended 2026-12-23: the sorted minutes at which any drop, bought or skipped, was read
           3% or more down. Each one starts the 24 hours again, also while the switch is already on.
    first  stop at the first pass or fail."""
    minute, coin, against, mark = d["minute"], d["coin"], d["against"], d["mark"]
    bal, total, quiet = BASE, 0.0, -1
    held: list[tuple[int, int, float]] = []  # (alert, minute it closes, dollars)
    took, ends, refused = [], [], []
    peak, dd, begin = BASE, 0.0, int(minute[order[0]]) if len(order) else 0

    def close_due(now: int) -> None:
        """Walk the open trades minute by minute up to `now`, closing and checking the floor."""
        nonlocal bal, total, quiet, held, peak, dd
        t = min((minute[j] for j, _, _ in held), default=now)
        t = max(t, close_due.at)
        while held and t < now:
            worst = bal - sum(s * (against[j][t - minute[j]] + COST) for j, _, s in held)
            peak = max(peak, bal)
            dd = max(dd, 1 - worst / peak)
            if frac is None:
                if worst <= FLOOR:
                    total += worst - BASE
                    for j, _, _ in held:
                        took.append((j, float(-against[j][t - minute[j]] - COST)))
                        if loss is not None and took[-1][1] <= -loss:
                            quiet = t + DAY_MIN
                    ends.append("failed")
                    ended.append(t)
                    held, bal = [], BASE
                    break
            for j, due, s in [x for x in held if x[1] == t]:
                r = float(mark[j][HOLD]) - COST
                bal += s * r
                took.append((j, r))
                if loss is not None and r <= -loss:
                    quiet = max(quiet, t + DAY_MIN)
                held = [x for x in held if x[0] != j]
            if frac is None and bal >= TARGET:
                total += bal - BASE
                ends.append("passed")
                ended.append(t)
                held, bal = [], BASE
                break
            t += 1
        close_due.at = now

    close_due.at, ended = -1, []
    for j in order:
        now = int(minute[j])
        if until is not None and now >= until:
            break
        close_due(now)
        if first and ends:
            break
        if watch is not None:
            i = (
                np.searchsorted(watch, now) - 1
            )  # read before this minute, of an alert this run has seen
            if i >= 0 and watch[i] >= begin + HOLD:
                quiet = max(quiet, int(watch[i]) + DAY_MIN)
        size = bal * frac if frac is not None else mult * (bal - FLOOR)
        if (
            now < quiet
            or len(held) >= SLOTS
            or size < 25
            or sum(x[2] for x in held) + size > 2 * bal
        ):
            continue
        if one_a_coin and any(coin[x[0]] == coin[j] for x in held):
            refused.append(int(j))
            continue
        held.append((int(j), now + HOLD, size))
    close_due(1 << 40)
    return {"pnl": total + bal - BASE, "took": took, "ends": ends, "ended": ended, "refused": len(refused), "dd": dd}  # fmt: skip


def bad(d: dict, level: float) -> np.ndarray:
    """The minutes at which a drop, bought or skipped, is read `level` or more down after costs."""
    k = d["mark"][:, HOLD] - COST <= -level
    return np.sort(d["minute"][k] + HOLD)


def shuffled(minute: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    return np.lexsort((rng.random(len(minute)), minute))


def agrees(d: dict) -> bool:
    """The same account as spike_fade_switch.play when one coin may hold two slots."""
    o = shuffled(d["minute"], np.random.default_rng(1))
    tr = (d["minute"], None, d["against"], d["mark"])
    for loss, kw in ((None, {}), (0.03, {"loss": (3.0, 24)})):
        x, y = sw.play(tr, o, 0, frac=0.1, **kw), run(d, o, frac=0.1, loss=loss, one_a_coin=False)
        if abs(x["eq"] - sw.START - y["pnl"]) > 1e-6 or abs(x["dd"] - y["dd"]) > 1e-9:
            return False
    return True


def month(args: tuple[str, int]) -> list[tuple]:
    """28 days from each start: (dollars, trades, average %, first end, fails, passes) for both arms."""
    period, seed = args
    d = _cache(period)
    rng = np.random.default_rng(seed)
    first, last = d["minute"].min() // DAY_MIN, d["minute"].max() // DAY_MIN
    o = shuffled(d["minute"], rng)
    m = d["minute"][o]
    rows = []
    for day in range(int(first), int(last) - RUN_DAYS + 2):
        part = o[(m >= day * DAY_MIN) & (m < (day + RUN_DAYS) * DAY_MIN)]
        both = [run(d, part, loss=x) for x in (None, 0.03)]
        rows.append(tuple(
            (x["pnl"], len(x["took"]), float(np.mean([r for _, r in x["took"]]) * 100) if x["took"] else 0.0,
             x["ends"][0] if x["ends"] else "open", x["ends"].count("failed"), x["ends"].count("passed"),
             sum(r <= -0.03 for _, r in x["took"]), tuple(j for j, _ in x["took"]))
            for x in both))  # fmt: skip
    return [(tuple(a[:7]), tuple(b[:7]), a[7] == b[7]) for a, b in rows]


_C: dict = {}


def _cache(period: str) -> dict:
    if period not in _C:
        _C[period] = drops(period)[0]
    return _C[period]


def q(v: list, p: tuple = (0.05, 0.5, 0.95)) -> list[float]:
    return [float(x) for x in np.quantile(v, p)]


def build() -> dict:
    rep: dict = {"agrees": {}, "holds": {}, "coins": {}, "same_coin": {}, "slots": {}}
    every, taken = [], []
    for period in ("reserve", "seen"):
        d, e = drops(period)
        rep["agrees"][period] = agrees(d)
        day = d["minute"] // DAY_MIN
        part = np.where(day >= CUT, 2, 1) if period == "seen" else np.zeros(len(day), int)
        net = (d["mark"][:, HOLD] - COST) * 100
        every.append((net, day))
        for n in np.unique(part):
            k = part == n
            rep["holds"][PERIODS[n]] = {
                h: float(e[f"ret_a_{h}"][k].mean() * 100 - COST * 100) for h in HOLDS
            }
            by = pd.Series(net[k]).groupby(e["symbol"].to_numpy()[k]).agg(["mean", "size"])
            by = by[by["size"] >= 20]
            rep["coins"][PERIODS[n]] = [int((by["mean"] > 0).sum()), int(len(by))]
            if n == 1:
                k = k & (day != sw.day_of("2025-10-10"))
                by = pd.Series(net[k]).groupby(e["symbol"].to_numpy()[k]).mean()
                rep["coins"][PERIODS[n] + " without 2025-10-10"] = [
                    int((by > 0).sum()),
                    int(len(by)),
                ]
        rng = np.random.default_rng(SEED)
        for loss, name in ((None, "no switch"), (0.03, "loss switch")):
            for one in (False, True):
                xs = [
                    run(d, shuffled(d["minute"], rng), frac=0.1, loss=loss, one_a_coin=one)
                    for _ in range(40)
                ]
                rep["same_coin"][f"{period}, {name}, {'one' if one else 'two'} a coin"] = [
                    float(np.median([x["pnl"] for x in xs]) / 100), float(np.median([len(x["took"]) for x in xs])),
                    float(np.median([x["refused"] for x in xs])),
                ]  # fmt: skip
                if one:
                    w = np.zeros(len(net))
                    for x in xs:
                        w[[j for j, _ in x["took"]]] += 1 / len(xs)
                    taken.append((name, w, net, day, part))
    v, g = (np.concatenate([x[i] for x in every]) for i in (0, 1))
    crash = sw.day_of("2025-10-10")
    days = np.concatenate([np.arange(x[1].min(), x[1].max() + 1) for x in every])
    rep["pooled"] = {
        "every drop": st.mean_range(v + sw.REDUCED, g, days),
        "every drop without 2025-10-10": st.mean_range(
            v[g != crash] + sw.REDUCED, g[g != crash], days[days != crash]
        ),
    }
    for name in ("no switch", "loss switch"):
        rows = [x for x in taken if x[0] == name]
        rep["pooled"][f"three slots, {name}"] = weighted(rows, None)
        for n, p in enumerate(PERIODS):
            rep["slots"][f"{p}, {name}"] = weighted(rows, n)
    jobs = [(p, SEED + i) for i in range(4) for p in ("reserve", "seen")]
    with ProcessPoolExecutor(8) as pool:
        got = list(pool.map(month, jobs))
    rep["month"] = {}
    for label, pick in (
        ("all", ("reserve", "seen")),
        ("reserve", ("reserve",)),
        ("seen", ("seen",)),
    ):
        rows = [r for (p, _), g_ in zip(jobs, got, strict=True) if p in pick for r in g_]
        rep["month"][label] = {
            "starts": len(rows) // 4,
            "same trades": float(np.mean([r[2] for r in rows])),
            "switch less none, dollars": q([r[1][0] - r[0][0] for r in rows]),
            "switch ahead": float(np.mean([r[1][0] > r[0][0] + 0.01 for r in rows])),
        }
        for i, name in enumerate(("no switch", "loss switch")):
            a = [r[i] for r in rows]
            rep["month"][label][name] = {
                "dollars": q([x[0] for x in a]), "trades": q([x[1] for x in a]), "average": q([x[2] for x in a]),
                "losing": float(np.mean([x[0] < 0 for x in a])),
                "first end": {k: float(np.mean([x[3] == k for x in a])) for k in ("passed", "failed", "open")},
                "3% losses": q([x[6] for x in a]),
            }  # fmt: skip
    return rep


def weighted(rows: list, only: int | None) -> list[float]:
    """Average result of the trades the slots took, %, with a 90% range from redrawing whole days."""
    s, n = [], []
    for _, w, net, day, part in rows:
        k = np.ones(len(w), bool) if only is None else part == only
        if not k.any():
            continue
        i = day[k] - day[k].min()
        s.append(np.bincount(i, w[k] * net[k]))
        n.append(np.bincount(i, w[k]))
    s, n = np.concatenate(s), np.concatenate(n)
    draw = np.random.default_rng(SEED).integers(0, len(s), (4000, len(s)))
    avg = s[draw].sum(1) / n[draw].sum(1)
    return [float(n.sum()), float(s.sum() / n.sum()), *q(avg, (0.05, 0.95))]


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split(chr(10))[0])
    ap.add_argument(
        "--write", action="store_true", help="also write results/tvb57_deploy_check.json"
    )
    args = ap.parse_args(argv)
    rep = build()
    print(json.dumps(rep, indent=1, default=float))
    if args.write:
        (RESULTS / "tvb57_deploy_check.json").write_text(
            json.dumps(rep, indent=1, default=float) + "\n", encoding="utf-8", newline=""
        )


if __name__ == "__main__":
    main()
