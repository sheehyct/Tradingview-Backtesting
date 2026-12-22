"""TVB-56 kill switches, restarts after a crash, sides that adapt, and the prop accounts as a paid ticket.

Exploratory, on the 519 days already seen (2025-07-16 to 2026-12-17, both tables joined). The switches
were asked for by the owner after 2025-10-10 was known, so every row here is hindsight; the one rule that
goes forward is written down first and tested on a year still closed.

    uv run python -m analysis.momentum.spike_fade_switch            # print
    uv run python -m analysis.momentum.spike_fade_switch --write    # also results/*.json
    uv run python -m analysis.momentum.spike_fade_unseen fetch --period reserve    # 2024-06 to 2025-05
    uv run python -m analysis.momentum.spike_fade_unseen build --period reserve
    uv run python -m analysis.momentum.spike_fade_switch --period reserve --write  # SPIKE_FADE_SWITCH_PREREG.md
    uv run python -m analysis.momentum.spike_fade_switch --checks --write          # ADDED AFTER that result

THE ACCOUNT, minute by minute on one-minute bars. At most 3 trades, each in at the alert line and out at
the close 10 minutes later. Coins that alert in the same minute are taken in a random order, drawn anew.
Every open trade is counted at the worst price of each minute, all at once.
- stop      one trade is closed when it is S% against; filled at the worse of 1 point past the stop and
            that minute's close.
- loss      after a trade closes X% or more down, no new trade for H hours. Open trades run on.
- crowd     when N coins have alerted the same way within 15 minutes (traded or not), no new trade for H
            hours.
- account   when equity is L% of the starting balance below its high of the UTC day, everything is closed
            at that minute's worst price and nothing opens for H hours.
SIDES THAT ADAPT  a side (buy drops / short jumps) is traded on a day only if its own alerts averaged more
than the cost over the 45 days before. No model.
STARTS  one account opened on each day and run forward through the days as they came. Neighbouring starts
share most of their trades: hundreds of starts are not hundreds of tests.
LIQUIDATION DAYS  taken from a published ranking (CoinGlass and news reports), not from our results.
TICKETS  Elite $10K: +10% to pass, floor -5% that never moves, no time limit; once funded, every +5% is
withdrawn (80% kept) until the floor is hit or the data ends. Ascent: five levels, floor -5%, +5 / 8 / 10 /
15 / 19%, 30 days a level, a new balance each level, 90% of the prize, standard fees.
"""

from __future__ import annotations

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from analysis import binance_archive as ba
from analysis.momentum import spike_fade_model as sm
from analysis.momentum import spike_fade_model_stress as st
from analysis.momentum import spike_fade_unseen as su
from analysis.momentum import spike_fade_walkforward as wf

RESULTS = Path(__file__).parent / "results"
CACHES = {n: sm.TABLE.with_name(f"switch_paths_{n}.npz") for n in ("seen", "reserve")}
START, FLOOR, SLOTS, HOLD, POWER, SEED = 10_000.0, 9_500.0, 3, 10, 2.0, 56
REDUCED, STANDARD = 0.045, 0.085  # % a round trip: 0.01% or 0.03% a fill, plus the spread twice
LIQUIDATIONS = {
    "seen": ("2025-09-22", "2025-10-10", "2025-11-21", "2026-01-31", "2026-02-05", "2026-08-19", "2026-12-04"),
    "reserve": ("2024-08-05", "2024-12-09", "2025-02-03", "2025-04-07"),
}  # fmt: skip
ASCENT = (0.05, 0.08, 0.10, 0.15, 0.19)
AFTER = (0, 1, 2, 3, 5, 7, 10, 14)
PRIZES = (0.0, 112.5, 337.5, 1350.0, 6525.0)
WORKERS = 12


def day_of(s: str) -> int:
    return int(pd.Timestamp(s).value // 10**6 // wf.DAY)


# ---------------------------------------------------------------- the trades


def _paths(args: tuple[str, Path, np.ndarray, np.ndarray, np.ndarray]) -> tuple[np.ndarray, np.ndarray]:  # fmt: skip
    """Per alert and minute 0..10: how far against (worst) and the fade's result at the close, fractions."""
    symbol, root, t, line, sign = args
    ba.ROOT = root
    k = ba.load_klines(symbol, "1m")
    at = np.searchsorted(k["t"].to_numpy(), t)[:, None] + np.arange(HOLD + 1)
    assert (k["t"].to_numpy()[at] == t[:, None] + np.arange(HOLD + 1) * wf.MIN).all()
    h, lo, c = (k[x].to_numpy()[at] for x in ("h", "l", "c"))
    s, base = sign[:, None], line[:, None]
    return (np.where(s > 0, h, lo) / base - 1) * s, (1 - c / base) * s


def build(period: str = "seen") -> None:
    """The seen days (two tables joined) or the reserve year: forecasts, minute paths, saved as arrays."""
    if period == "seen":
        old, new = sm.load_table(su.TABLES["unseen"]), sm.load_table(sm.TABLE)
        both = pd.concat([old, new[old.columns.intersection(new.columns)]], ignore_index=True)
    else:
        both = sm.load_table(su.TABLES["reserve"])
    ev = wf.prepare(both)
    pred = st.walk(ev, sm.history_inputs(ev))
    day = ev["day"].to_numpy()
    mfp = ev["symbol"].isin(sm.MFP_SYMBOLS).to_numpy()
    side = np.where(ev["side"] == "up", 1.0, -1.0)
    keep = np.flatnonzero(mfp & (day >= day.min() + wf.BURN_DAYS))
    e = ev.iloc[keep].reset_index(drop=True)
    cut = pd.Timestamp("2026-06-01").value // 10**6
    against, mark = (np.empty((len(e), HOLD + 1)) for _ in range(2))
    groups = [
        (sym, late, g.index.to_numpy())
        for (sym, late), g in e.groupby(["symbol", e["t_trig"] >= cut])
    ]
    jobs = [
        (sym, su.ROOTS[("known" if late else "unseen") if period == "seen" else period], e["t_trig"].to_numpy()[i], e["line"].to_numpy()[i], side[keep][i])
        for sym, late, i in groups
    ]  # fmt: skip
    with ProcessPoolExecutor(WORKERS) as pool:
        for (_s, _l, i), (a, b) in zip(groups, pool.map(_paths, jobs), strict=True):
            against[i], mark[i] = a, b
    assert np.allclose(mark[:, -1] * 100, e["r10"], atol=1e-6)
    # sides that adapt: the 45 days before each day, only results known by then
    r, t = ev["r10"].to_numpy(), ev["t_trig"].to_numpy()
    on = np.zeros(len(e), bool)
    for d in np.unique(day[keep]):
        past = mfp & (t >= (d - 45) * wf.DAY) & (t + wf.KNOWN_AFTER <= d * wf.DAY)
        for s in (1.0, -1.0):
            p = past & (side == s)
            on[(day[keep] == d) & (side[keep] == s)] = p.any() and r[p].mean() > REDUCED
    np.savez(CACHES[period], minute=e["t_trig"].to_numpy() // wf.MIN, side=side[keep], pred=pred[keep],
             on=on, against=np.maximum(against, 0), mark=mark)  # fmt: skip


_D: dict = {}


def load(period: str = "seen") -> dict:
    if not _D:
        z = np.load(CACHES[period])
        _D.update({k: z[k] for k in z.files})
        side, pred = _D["side"], _D["pred"]
        _D["rules"] = {
            "buys only": side < 0,
            "the model": pred > wf.COST,
            "the model, buys only": (pred > wf.COST) & (side < 0),
            "sides that adapt": _D["on"],
            "every spike": np.ones(len(side), bool),
        }
    return _D


# ---------------------------------------------------------------- the account


def play(
    trades: tuple, order: np.ndarray, begin: int, *, levels: tuple | None = None, days: int | None = None,
    repeat: bool = False, frac: float | None = None, mult: float | None = None, cost: float = REDUCED,
    stop: float | None = None, loss: tuple | None = None, crowd: tuple | None = None, account: tuple | None = None,
    pick: np.ndarray | None = None, power: float = POWER,
) -> dict:  # fmt: skip
    """Run one account over the trades in `order`, from minute `begin`.

    levels: profit targets as fractions, played one after another from a fresh balance; `repeat` plays the
    last one again and again (withdrawals). days: time limit a level. No levels: one account, no end.
    pick: the alerts to trade when `order` also holds others (the crowd switch counts them all).
    """
    minute, side, against, mark = trades
    eq = high = peak = START
    dd, quiet, began, passed, at_day = 0.0, -1, begin, [], -1
    open_: list[list] = []  # [trade, entry minute, stake]
    log: list[tuple[int, int, float]] = []  # (trade, close minute, result as a fraction)
    seen: list[tuple[int, float]] = []
    curve: list[tuple[int, float]] = []
    c = cost / 100
    n, i, total = 0, 0, len(order)
    out = "open"
    while i < total or open_:
        if not open_:
            n = max(n + 1, int(minute[order[i]]))
        else:
            n += 1
        if days is not None and n >= began + days * 1440:
            out = "failed"  # the level's time ran out
            break
        if n // 1440 != at_day:
            at_day, high = n // 1440, eq
        while i < total and minute[order[i]] == n:
            j = int(order[i])
            i += 1
            if crowd is not None:
                seen = [x for x in seen if x[0] > n - 15]
                seen.append((n, side[j]))
                if sum(x[1] == side[j] for x in seen) >= crowd[0]:
                    quiet = max(quiet, n + int(crowd[1] * 60))
            if pick is not None and not pick[j]:
                continue
            stake = eq * frac if frac is not None else mult * (eq - FLOOR)
            held = sum(x[2] for x in open_)
            if len(open_) < SLOTS and n >= quiet and stake >= 25 and held + stake <= power * eq:
                open_.append([j, n, stake])
        if not open_:
            continue
        worst = eq - sum(s * (against[j][n - m] + c) for j, m, s in open_)
        peak = max(peak, eq)
        shut: list[tuple[list, float]] = []
        if account is not None and worst <= high - account[0] / 100 * START:
            shut = [(x, -float(against[x[0]][n - x[1]])) for x in open_]
            quiet = max(quiet, n + int(account[1] * 60))
        else:
            for x in open_:
                a = n - x[1]
                if stop is not None and against[x[0]][a] * 100 >= stop:
                    shut.append((x, min(-(stop + 1) / 100, float(mark[x[0]][a]))))
                elif a == HOLD:
                    shut.append((x, float(mark[x[0]][a])))
        # the floor is checked at the worst price, but a trade its stop closed counts at the stop's fill
        fills = {id(x): r for x, r in shut if stop is not None and -r * 100 >= stop}
        low = eq - sum(s * ((-fills[id(x)] if id(x) in fills else against[x[0]][n - x[1]]) + c)
                       for x in open_ for s in (x[2],))  # fmt: skip
        dd = max(dd, 1 - low / peak)
        if (levels is not None or mult is not None) and low <= FLOOR:
            out = "failed"
            break
        for x, r in shut:
            net = r - c
            eq += x[2] * net
            log.append((x[0], n, net))
            curve.append((n, eq))
            open_.remove(x)
            if loss is not None and net * 100 <= -loss[0]:
                quiet = max(quiet, n + int(loss[1] * 60))
        mark_now = eq + sum(s * (mark[j][n - m] - c) for j, m, s in open_)
        high = max(high, mark_now)
        if levels is not None and eq >= START * (1 + levels[min(len(passed), len(levels) - 1)]):
            passed.append(n)
            if len(passed) >= len(levels) and not repeat:
                out = "passed"
                break
            eq = high = peak = START
            open_, began, quiet = [], n, max(quiet, n + 1)
    return {"out": out, "eq": eq, "dd": dd, "passed": passed, "end": n, "log": log, "curve": curve}


def deal(d: dict, rule: str, kw: dict, rng: np.random.Generator, since: int = 0) -> tuple:
    """(order of alerts, pick): the crowd switch has to see the alerts a rule does not trade."""
    pick = d["rules"][rule]
    seen = np.ones(len(pick), bool) if "crowd" in kw else pick
    return shuffled(d["minute"], seen & (d["minute"] >= since), rng), pick


def shuffled(minute: np.ndarray, pick: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    k = np.flatnonzero(pick)
    return k[np.lexsort((rng.random(len(k)), minute[k]))]


# ---------------------------------------------------------------- the cells


def _history(rule: str, kw: dict, draws: int = 60, cost: float = REDUCED) -> dict:
    """10% a trade over all the days: return, drawdown, the average trade taken with its 90% range."""
    d = load()
    tr = (d["minute"], d["side"], d["against"], d["mark"])
    rng = np.random.default_rng(SEED)
    first, last = d["minute"].min() // 1440, d["minute"].max() // 1440
    span = int(last - first + 1)
    total, count, rows = np.zeros(span), np.zeros(span), []
    for _ in range(draws):
        o, pick = deal(d, rule, kw, rng)
        x = play(tr, o, 0, frac=0.1, pick=pick, cost=cost, **kw)
        net = np.array([v[2] for v in x["log"]]) * 100
        when = np.array([d["minute"][v[0]] // 1440 for v in x["log"]]) - first
        total += np.bincount(when, net, span)
        count += np.bincount(when, minlength=span)
        rows.append([(x["eq"] / START - 1) * 100, x["dd"] * 100, len(net)])
    i = rng.integers(0, span, (4000, span))
    avg = total[i].sum(1) / count[i].sum(1)
    crash = [day_of(s) - first for s in ("2025-10-10", "2026-12-04")]
    ret, dd, n = np.median(np.array(rows), axis=0)
    return {
        "ret": float(ret), "dd": float(dd), "trades": float(n), "avg": float(total.sum() / count.sum()),
        "range": [float(np.quantile(avg, q)) for q in (0.05, 0.95)],
        "crash_usd": [float(total[c] / draws * 10) if 0 <= c < span else None for c in crash],
        "worst_day_usd": float(total.min() / draws * 10),
    }  # fmt: skip


def _starts(rule: str, kw: dict, days: list[int], draws: int) -> list:
    """One account opened on each of `days`: (start day, outcome, levels passed, end day, first pass day)."""
    d = load()
    minute = d["minute"]
    tr = (minute, d["side"], d["against"], d["mark"])
    rng = np.random.default_rng([SEED, days[0]])
    out = []
    for day in days:
        for _ in range(draws):
            o, pick = deal(d, rule, kw, rng, day * 1440)
            x = play(tr, o, day * 1440, pick=pick, **kw)
            first = x["passed"][0] // 1440 if x["passed"] else None
            late = kw.get("days") and x["out"] == "failed" and x["end"] >= (x["passed"] or [day * 1440])[-1] + kw["days"] * 1440  # fmt: skip
            out.append(
                (day, "late" if late else x["out"], len(x["passed"]), x["end"] // 1440, first)
            )
    return out


def cell(job: tuple) -> tuple:
    kind, label, rule, kw, *rest = job
    return kind, label, (_history if kind == "history" else _starts)(rule, kw, *rest)


SWITCHES = {
    "nothing": {},
    "stop 10%": {"stop": 10.0},
    "loss 3%, 24h": {"loss": (3.0, 24)},
    "crowd of 10, 24h": {"crowd": (10, 24)},
    "account 2%, 24h": {"account": (2.0, 24)},
    "stop 10% + loss 3%, 24h": {"stop": 10.0, "loss": (3.0, 24)},
}
SPREAD = {f"loss {x:.0f}%, {h}h": {"loss": (x, h)} for x in (2.0, 3.0, 5.0) for h in (6, 24, 72)}
SPREAD |= {f"crowd of {n}, {h}h": {"crowd": (n, h)} for n in (5, 10, 15) for h in (6, 24, 72)}
SPREAD |= {f"account {x:.0f}%, 24h": {"account": (x, 24)} for x in (1.0, 3.0)}


def run() -> dict:
    d, spikes = load(), LIQUIDATIONS["seen"]
    days = d["minute"] // 1440
    lo, hi = int(days.min()), int(days.max())
    jobs = []
    for rule in d["rules"]:
        for name, kw in SWITCHES.items():
            jobs.append(("history", (rule, name), rule, kw))
    jobs += [("history", ("buys only", n), "buys only", kw) for n, kw in SPREAD.items() if n not in SWITCHES]  # fmt: skip

    def spread(label: tuple, rule: str, kw: dict, which: list[int], draws: int) -> None:
        for a in range(0, len(which), 25):
            jobs.append(("starts", label, rule, kw, which[a : a + 25], draws))

    near = sorted({day_of(s) + n for s in spikes for n in (*range(-7, 0), *AFTER)} & set(range(lo, hi - 5)))  # fmt: skip
    crowd = "crowd of 10, 24h"
    for rule in ("buys only", "the model", "sides that adapt"):
        for name in ("nothing", "loss 3%, 24h", crowd):
            for m in (2.0, 4.0):
                kw = {"mult": m, **SWITCHES[name]}
                spread(("elite", rule, name, m), rule, {"levels": (0.10,), **kw}, list(range(lo, hi - 14)), 1)  # fmt: skip
                spread(("funded", rule, name, m), rule, {"levels": (0.10, 0.05), "repeat": True, **kw}, list(range(lo, hi - 240, 7)), 2)  # fmt: skip
            spread(("restart", rule, name, 4.0), rule, {"levels": (0.10,), "mult": 4.0, **SWITCHES[name]}, near, 4)  # fmt: skip
        for m in (4.0, 8.0, 16.0):
            for name in ("nothing", crowd):
                spread(("ascent", rule, name, m), rule, {"levels": ASCENT, "days": 30, "mult": m, "cost": STANDARD, "power": 3.0, **SWITCHES[name]}, list(range(lo, hi - 150)), 2)  # fmt: skip
    hist, starts = {}, {}
    with ProcessPoolExecutor(WORKERS) as pool:
        for kind, label, got in pool.map(cell, jobs, chunksize=2):
            if kind == "history":
                hist[" | ".join(label)] = got
            else:
                starts.setdefault(" | ".join(map(str, label)), []).extend(got)
    return {
        "days": [lo, hi],
        "history": hist,
        "starts": starts,
        "after": after(d, LIQUIDATIONS["seen"]),
        "liquidations": LIQUIDATIONS["seen"],
    }


def after(d: dict, spikes: tuple) -> dict:
    """The average buy, model pick and short, 0 to 14 days after a liquidation day."""
    day = d["minute"] // 1440
    net = d["mark"][:, -1] * 100 - REDUCED
    out = {}
    for name, pick in (("buys only", d["side"] < 0), ("shorts", d["side"] > 0), ("the model", d["rules"]["the model"])):  # fmt: skip
        rows = []
        for a, b in ((0, 0), (1, 1), (2, 2), (3, 3), (4, 7), (8, 14)):
            per = []
            for s in spikes:
                k = pick & (day >= day_of(s) + a) & (day <= day_of(s) + b)
                per.append([int(k.sum()), float(net[k].mean()) if k.any() else None])
            k = pick & np.isin(day, [day_of(s) + i for s in spikes for i in range(a, b + 1)])
            rows.append(
                {"days": [a, b], "n": int(k.sum()), "avg": float(net[k].mean()), "each": per}
            )
        out[name] = rows
    return out


# ---------------------------------------------------------------- the readings


# ---------------------------------------------------------------- the reserve year, rules fixed first

FOUR = {
    "no switch": {}, "stop 10%": {"stop": 10.0}, "loss switch": {"loss": (3.0, 24)}, "crowd switch": {"crowd": (10, 24)}
}  # fmt: skip


def fixed(period: str) -> dict:
    """The reading of SPIKE_FADE_SWITCH_PREREG.md. On the seen days it is the rehearsal."""
    d, spikes = load(period), LIQUIDATIONS[period]
    lo, hi = int(d["minute"].min() // 1440), int(d["minute"].max() // 1440)
    jobs = [("history", ("buys only", n), "buys only", kw, 100) for n, kw in FOUR.items()]
    for rule in ("the model", "the model, buys only", "sides that adapt", "every spike"):
        jobs += [("history", (rule, n), rule, FOUR[n], 40) for n in ("no switch", "loss switch")]
    jobs += [("history", ("buys only, standard fees", n), "buys only", kw, 40, STANDARD) for n, kw in FOUR.items()]  # fmt: skip
    near = sorted({day_of(s) + n for s in spikes for n in (*range(-7, 0), *AFTER)} & set(range(lo, hi - 5)))  # fmt: skip
    cells = [("buys only", n) for n in FOUR] + [("the model", "no switch"), ("the model", "loss switch")]  # fmt: skip
    for rule, n in cells:
        for m in (2.0, 4.0):
            kw = {"levels": (0.10,), "mult": m, **FOUR[n]}
            every = list(range(lo, hi - 60))  # at least 60 days to run
            jobs += [("starts", ("elite", rule, n, m), rule, kw, every[a : a + 25], 2) for a in range(0, len(every), 25)]  # fmt: skip
        if rule == "buys only":
            jobs += [("starts", ("restart", rule, n, 4.0), rule, {"levels": (0.10,), "mult": 4.0, **FOUR[n]}, near[a : a + 12], 8) for a in range(0, len(near), 12)]  # fmt: skip
    hist, starts = {}, {}
    with ProcessPoolExecutor(WORKERS, initializer=load, initargs=(period,)) as pool:
        for kind, label, got in pool.map(cell, jobs, chunksize=1):
            if kind == "history":
                hist[" | ".join(label)] = got
            else:
                starts.setdefault(" | ".join(map(str, label)), []).extend(got)
    net, day = d["mark"][:, -1] * 100 - REDUCED, d["minute"] // 1440
    days = np.arange(lo, hi + 1)
    sides = {n: st.mean_range(net[k] + st.COST, day[k], days) for n, k in (("all buys", d["side"] < 0), ("all shorts", d["side"] > 0))}  # fmt: skip
    rep = {"days": [lo, hi], "history": hist, "starts": starts, "sides": sides, "liquidations": spikes, "after": after(d, spikes)}  # fmt: skip
    worst = pd.Series(net[d["side"] < 0]).groupby(day[d["side"] < 0]).agg(["size", "mean"])
    worst["sum"] = worst["size"] * worst["mean"]
    rep["worst_days"] = [[str(pd.Timestamp(int(i) * wf.DAY, unit="ms").date()), int(r["size"]), float(r["mean"])] for i, r in worst.nsmallest(5, "sum").iterrows()]  # fmt: skip
    return rep


def fixed_text(rep: dict) -> list[str]:
    s = rep["summary"]
    d = [pd.Timestamp(x * wf.DAY, unit="ms").date() for x in rep["days"]]
    out = [f"{d[0]} to {d[1]}", "", "10% a trade, 3 slots: return / drawdown / trades / average trade (90% range) / worst day at $1,000 a trade"]  # fmt: skip
    for k, v in rep["history"].items():
        read = "did not hold" if v["avg"] <= 0 else "held up" if v["range"][0] > 0 else "leaning"
        out.append(f"  {k:42}{v['ret']:+6.1f}% {v['dd']:5.1f}% {v['trades']:5.0f} {v['avg']:+.3f} ({v['range'][0]:+.3f} to {v['range'][1]:+.3f}) {v['worst_day_usd']:+6.0f} ratio {v['ret'] / v['dd']:.2f} {read}")  # fmt: skip
    out += [f"  {k:12} {v[0]:6d} {v[1]:+.3f} ({v[2]:+.3f} to {v[3]:+.3f})" for k, v in rep["sides"].items()]  # fmt: skip
    out += [f"  worst days for buys: {rep['worst_days']}", "", "Elite, started on every day: pass / fail / middle days"]  # fmt: skip
    out += [f"  {k:42}{v[0]:.0%} / {v[1]:.0%} / {v[2]}" for k, v in s["elite"].items()]
    out += ["", "started n days after a liquidation day, 4 x room: pass/fail, each event"]
    for k, tab in s["restart"].items():
        out.append(f"  {k:34} " + "  ".join(f"{n}:{v[0]:.0%}/{v[1]:.0%}" for n, v in tab.items()))
        out.append("      " + " | ".join(f"n={n} " + " ".join("-" if x is None else f"{x:.0%}" for x in tab[n][2]) for n in ("1", "2", "3", "7", "14")))  # fmt: skip
    for name, rows in rep["after"].items():
        out.append(f"  {name:10}" + "  ".join(f"+{r['days'][0]}..{r['days'][1]}: {r['n']} {r['avg']:+.2f}" for r in rows))  # fmt: skip
    return out


def checks() -> dict:
    """Added after the reserve year was read: what "buy every drop" leans on, all alerts, no slots."""
    out = {}
    cut = day_of("2026-06-01")
    for name, period, a, b in (
        ("Jul 2024 to May 2025", "reserve", 0, 1 << 30), ("Jul 2025 to May 2026", "seen", 0, cut - 1), ("Jun to Dec 2026", "seen", cut, 1 << 30)
    ):  # fmt: skip
        _D.clear()
        d = load(period)
        day = d["minute"] // 1440
        k = (d["side"] < 0) & (day >= a) & (day <= b)
        days = np.arange(day[k].min(), day[k].max() + 1)
        m, dk = d["mark"][k], day[k]
        gross = m[:, -1] * 100
        late = ((1 + m[:, -1]) / (1 + m[:, 0]) - 1) * 100  # in at the close of the alert minute
        half = (gross + late) / 2
        sums = pd.Series(gross - REDUCED).groupby(dk).sum()
        best, worst = np.isin(dk, sums.nlargest(5).index), np.isin(dk, sums.nsmallest(1).index)
        rows = {
            "at the line": (gross, dk), "half way to the minute's close": (half, dk), "at the minute's close": (late, dk),
            "at the line, without the best 5 days": (gross[~best], dk[~best]), "at the line, without the worst day": (gross[~worst], dk[~worst]),
            "at the minute's close, without the worst day": (late[~worst], dk[~worst]),
        }  # fmt: skip
        out[name] = {n: st.mean_range(v, w, days) for n, (v, w) in rows.items()}
        out[name]["win"] = float((gross > REDUCED).mean())
        # the same trade in an account, 10% x 3 slots; late = in at the close of the alert minute
        first = 1 + d["mark"][:, :1]
        mark_late = (1 + d["mark"]) / first - 1
        hurt_late = np.maximum(1 - (1 - d["against"]) / first, 0)
        hurt_late[:, 0] = 0
        rng = np.random.default_rng(SEED)
        for label, hurt, mark in (
            ("line", d["against"], d["mark"]),
            ("late", hurt_late, mark_late),
        ):
            for switch in ("no switch", "loss switch"):
                runs = []
                for _ in range(40):
                    o = shuffled(d["minute"], k, rng)
                    x = play((d["minute"], d["side"], hurt, mark), o, 0, frac=0.1, **FOUR[switch])
                    runs.append([(x["eq"] / START - 1) * 100, x["dd"] * 100])
                out[name].setdefault("account", {})[f"{label}, {switch}"] = np.median(runs, axis=0).tolist()  # fmt: skip
        mo = pd.to_datetime(dk * wf.DAY, unit="ms").strftime("%Y-%m")
        out[name]["months"] = {x: [int((mo == x).sum()), float(gross[mo == x].mean() - REDUCED)] for x in sorted(set(mo))}  # fmt: skip
    return out


def ascent(period: str) -> dict:
    """Buying every drop on the Ascent ladder, standard fees, a ladder opened on every day."""
    d = load(period)
    lo, hi = int(d["minute"].min() // 1440), int(d["minute"].max() // 1440)
    every = list(range(lo, hi - 150))
    jobs = [
        ("starts", (n, m), "buys only", {"levels": ASCENT, "days": 30, "mult": m, "cost": STANDARD, "power": 3.0, **FOUR[n]}, every[a : a + 20], 2)
        for n in ("no switch", "loss switch") for m in (4.0, 8.0, 16.0) for a in range(0, len(every), 20)
    ]  # fmt: skip
    got: dict = {}
    with ProcessPoolExecutor(WORKERS, initializer=load, initargs=(period,)) as pool:
        for _kind, label, rows in pool.map(cell, jobs):
            got.setdefault(f"{label[0]}, {label[1]:.0f} x room", []).extend(r[2] for r in rows)
    return {
        k: {"reach": [float(np.mean(np.array(v) >= i)) for i in range(1, 6)],
            "worth": [float(np.mean(np.array(v) >= i) * PRIZES[i - 1]) for i in range(2, 6)]}
        for k, v in got.items()
    }  # fmt: skip


def checks_text(rep: dict) -> list[str]:
    out = []
    for name, c in rep.items():
        out.append(f"{name}: win {c['win']:.0%}")
        out += [f"  {k:46}{v[0]:6d} {v[1]:+.3f} ({v[2]:+.3f} to {v[3]:+.3f})" for k, v in c.items() if k not in ("win", "months", "account")]  # fmt: skip
        out.append("  account: " + "; ".join(f"{k} {v[0]:+.1f}% / {v[1]:.1f}%" for k, v in c["account"].items()))  # fmt: skip
        out.append("  " + "  ".join(f"{k} {v[1]:+.2f} ({v[0]})" for k, v in c["months"].items()))
    return out


def summary(rep: dict) -> dict:
    out: dict = {"elite": {}, "funded": {}, "ascent": {}, "restart": {}}  # by kind of start
    spikes = rep["liquidations"]
    for label, rows in rep["starts"].items():
        kind, name = label.split(" | ", 1)
        f = pd.DataFrame(rows, columns=["start", "out", "n", "end", "first"])
        won, lost = f["n"] > 0, (f["n"] == 0) & (f["out"] == "failed")
        if kind == "elite":
            took = (f["first"] - f["start"])[won].median() if won.any() else None
            out[kind][name] = [float(won.mean()), float(lost.mean()), None if took is None else float(took)]  # fmt: skip
        elif kind == "funded":
            paid = 400.0 * np.maximum(f["n"] - 1, 0)
            out[kind][name] = [float(paid.mean()), float((paid == 0).mean()), int(f["start"].nunique())]  # fmt: skip
        elif kind == "restart":
            tab = {}
            for n in ("before", *AFTER):
                span = range(-7, 0) if n == "before" else (n,)
                k = f["start"].isin([day_of(s) + i for s in spikes for i in span])
                each = [float(won[f["start"] == day_of(s) + n].mean()) if n != "before" and (f["start"] == day_of(s) + n).any() else None for s in spikes]  # fmt: skip
                tab[str(n)] = [float(won[k].mean()), float(lost[k].mean()), each]
            out[kind][name] = tab
        else:
            reach = [float((f["n"] >= i).mean()) for i in range(1, 6)]
            out[kind][name] = {"reach": reach, "worth": [r * p for r, p in zip(reach, PRIZES, strict=True)], "ran_out_of_time": float((f["out"] == "late").mean())}  # fmt: skip
    return out


def text(rep: dict) -> list[str]:
    s = rep["summary"]
    out = ["HISTORY, 10% a trade, 3 slots, all days: return / drawdown / trades / average trade (90% range) | $ on Oct 10, Dec 4 | worst day, at $1,000 a trade"]  # fmt: skip
    for k, v in rep["history"].items():
        out.append(f"  {k:52}{v['ret']:+6.1f}% {v['dd']:5.1f}% {v['trades']:5.0f} {v['avg']:+.3f} ({v['range'][0]:+.3f} to {v['range'][1]:+.3f}) | {' '.join('-' if c is None else f'{c:+.0f}' for c in v['crash_usd'])} | worst day {v['worst_day_usd']:+.0f}")  # fmt: skip
    out += ["", "AFTER A LIQUIDATION DAY: days after, trades, average, each event"]
    for name, rows in rep["after"].items():
        for r in rows:
            each = " ".join("   -  " if v[1] is None else f"{v[1]:+.2f}" for v in r["each"])
            out.append(f"  {name:10} +{r['days'][0]}..{r['days'][1]:<3} {r['n']:5d} {r['avg']:+.3f} | {each}")  # fmt: skip
    out += ["", "ELITE $10K, started on every day: pass / fail / middle days to pass || once funded, paid per account, share paid nothing"]  # fmt: skip
    for k, v in s["elite"].items():
        f = s["funded"][k]
        out.append(f"  {k:48} {v[0]:.0%} / {v[1]:.0%} / {v[2]} || ${f[0]:.0f}, {f[1]:.0%} ({f[2]} starts)")  # fmt: skip
    out += [
        "",
        "RESTART n days after a liquidation day, 4 x room: pass/fail (the 7 days before, then n)",
    ]
    for k, tab in s["restart"].items():
        out.append(f"  {k:48} " + "  ".join(f"{n}:{v[0]:.0%}/{v[1]:.0%}" for n, v in tab.items()))
        out.append(" " * 12 + "each event, passed, n = 1 / 3 / 7: " + " | ".join(" ".join("-" if x is None else f"{x:.0%}" for x in tab[n][2]) for n in ("1", "3", "7")))  # fmt: skip
    out += ["", "ASCENT, standard fees: chance to pass level 1..5 | average worth of cashing out at 2, 3, 4, 5"]  # fmt: skip
    for k, v in s["ascent"].items():
        out.append(f"  {k:48} " + " ".join(f"{r:.0%}" for r in v["reach"]) + " | " + " ".join(f"${w:.0f}" for w in v["worth"][1:]) + f" | out of time {v['ran_out_of_time']:.0%}")  # fmt: skip
    return out


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split(chr(10))[0])
    ap.add_argument("--period", choices=["seen", "reserve"], help="the fixed reading only")
    ap.add_argument("--checks", action="store_true", help="what the trade leans on")
    ap.add_argument("--write", action="store_true", help="also write results/*.json")
    args = ap.parse_args(argv)
    period = args.period or "seen"
    if not CACHES[period].exists():
        build(period)
    if args.checks:
        rep = checks()
        print(chr(10).join(checks_text(rep)))
        for name in CACHES:
            _D.clear()
            rep[f"ascent, {name}"] = got = ascent(name)
            for k, v in got.items():
                print(f"  ascent {name:8}{k:24}" + " ".join(f"{r:.0%}" for r in v["reach"]) + " | cash out at 2..5 " + " ".join(f"${w:.0f}" for w in v["worth"]))  # fmt: skip
        if args.write:
            (RESULTS / "tvb56_checks.json").write_text(
                json.dumps(rep, indent=1) + "\n", encoding="utf-8", newline=""
            )
        return
    rep = fixed(period) if args.period else run()
    rep["summary"] = summary(rep)
    print(chr(10).join((fixed_text if args.period else text)(rep)))
    if args.write:
        rep.pop("starts")
        name = f"tvb56_{args.period}" if args.period else "tvb56_switch"
        (RESULTS / f"{name}.json").write_text(
            json.dumps(rep, indent=1) + "\n", encoding="utf-8", newline=""
        )


if __name__ == "__main__":
    main()
