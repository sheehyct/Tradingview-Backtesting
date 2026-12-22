"""TVB-53 the model arms' trades as an account: return against drawdown, and the prop-account test.

Exploratory, on the same 155 days and the same walk-forward forecasts as the TVB-51 receipt section.
Nothing here is searched: the sizes are the two arms' first trade sizes (10% and 20% of the account)
plus a ladder of round numbers to show what size does. Not a recommendation.

    uv run python -m analysis.momentum.spike_fade_accounts            # print
    uv run python -m analysis.momentum.spike_fade_accounts --write    # also results/*.json

WHY  TVB-51 read the arms only as a prop-firm evaluation (pass / fail), from scratch scripts that were
not in the repo. This file holds that replay and adds the ordinary trader's reading of the same trades.

SAME-MINUTE ALERTS  Coins spike together and the history has one-minute bars, so it cannot say which
coin touched its line first inside a minute. With three slots that choice matters. TVB-51 showed two
orders: "in the order they came", which in the table is ALPHABETICAL BY COIN inside a minute, and the
worst coins first (hindsight, an adverse bound). This file adds the neutral case: a random order inside
each minute, drawn many times, reported as the middle and the 5% to 95% range.

THE ACCOUNT  starts at $10,000; at most 3 trades open; a trade holds its slot for 11 minutes from the
open of its alert minute; a trade that would take open trades past 2x the account is not sent.
- fraction sizing: every trade is a fixed share of the closed balance (the ordinary account).
- room sizing: a multiple of the balance above $9,500 (the deployed arms' rule).
DRAWDOWN  from the highest closed balance so far to the lowest equity after it, with every open trade
counted at its worst point inside the hold, all at once (harsher than what happened).

FILLS  three assumptions on the same picks:
- line     filled at the alert line, 0.032% a round trip (TVB-51's assumption: a resting limit in).
- market   filled at the alert line, 0.045% (commission 0.020% plus the spread twice; TVB-49 measured
           0.04% to 0.05% for a market order both ways, which is what the arms send).
- late     filled at the CLOSE of the alert minute, out 10 minutes later, 0.045%. The arms fill about a
           second after the touch, so this is a late bound, not an estimate.
"""

from __future__ import annotations

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from analysis.momentum import spike_fade_model as sm
from analysis.momentum import spike_fade_walkforward as wf

RESULTS = Path(__file__).parent / "results"
START, FLOOR, TARGET = 10_000.0, 9_500.0, 11_000.0
POWER, MIN_STAKE, HOLD_MS, MAX_OPEN = 2.0, 25.0, 11 * wf.MIN, 3
COSTS = {"line": 0.032, "market": 0.045, "late": 0.045}
FRACTIONS = (0.05, 0.10, 0.20, 0.30, 0.40, 0.60)
DRAWS, PROP_DRAWS, PROP_DAYS, SEED = 300, 300, 1095, 53


def account(
    trades: list[tuple[int, float, float]],
    *,
    frac: float | None = None,
    mult: float | None = None,
    floor: float | None = None,
    target: float | None = None,
    slots: int = MAX_OPEN,
) -> dict:
    """Run (minute ms, result after cost, worst point against, all as fractions) in the order given.

    Returns the closing balance, the deepest drawdown (closed trades / open trades at their worst),
    trades taken, the outcome (passed / failed / open), when it ended, and (time, balance) at each close.
    """
    eq = peak = START
    dd_closed = dd_marked = notional = heat = 0.0
    open_: list[tuple[int, float, float, float]] = []
    path: list[tuple[int, float]] = []
    taken: list[int] = []  # positions in `trades`

    def done(outcome: str, at: int) -> dict:
        return {
            "final": eq, "dd_closed": dd_closed, "dd_marked": dd_marked, "taken": len(taken), "took": taken,
            "outcome": outcome, "at": at, "path": path,
        }  # fmt: skip

    for n, (now, r, worst) in enumerate([*trades, (1 << 62, 0.0, 0.0)]):
        while open_ and open_[0][0] <= now:
            at, pnl, stake, h = open_.pop(0)
            eq += pnl
            notional -= stake
            heat -= h
            path.append((at, eq))
            peak = max(peak, eq)
            dd_closed = max(dd_closed, 1 - eq / peak)
            if target is not None and eq >= target:
                return done("passed", at)
        if now == 1 << 62 or len(open_) >= slots:
            continue
        stake = eq * frac if frac is not None else mult * (eq - FLOOR)
        if stake < MIN_STAKE or notional + stake > POWER * eq + 1e-6:
            continue
        h = stake * worst
        open_.append((now + HOLD_MS, stake * r, stake, h))
        notional += stake
        heat += h
        taken.append(n)
        dd_marked = max(dd_marked, 1 - (eq - heat) / peak)
        if floor is not None and eq - heat <= floor:
            return done("failed", now)
    return done("open", path[-1][0] if path else 0)


# ---------------------------------------------------------------- the picks


def picks() -> dict:
    """The walk-forward on live inputs, MFP coins, scored days only, one row an alert."""
    ev = wf.prepare(sm.load_table())
    x = pd.DataFrame(sm.history_inputs(ev), columns=[f"x{i}" for i in range(len(sm.NAMES))])
    take, _res, notes = wf.trees(ev, x, wf.RECENT_DAYS)
    ev["take"], ev["pred"] = take, notes["pred"]
    keep = (ev["day"] >= ev["day"].min() + wf.BURN_DAYS) & ev["symbol"].isin(sm.MFP_SYMBOLS)
    return ev[keep].reset_index(drop=True)


def results(ev: pd.DataFrame, fill: str) -> tuple[np.ndarray, np.ndarray]:
    """(result after cost, worst point against) as fractions."""
    leg = "b" if fill == "late" else "a"
    r = ev[f"ret_{leg}_10"].to_numpy() - COSTS[fill] / 100
    return r, np.maximum(ev[f"mae_{leg}_10"].to_numpy(), 0)


def by_day(ev: pd.DataFrame, r: np.ndarray, worst: np.ndarray, days: np.ndarray) -> list[tuple]:
    d = ev["day"].to_numpy()
    t = ev["t_trig"].to_numpy() - d * wf.DAY
    return [(t[i], r[i], worst[i]) for i in (np.where(d == day)[0] for day in days)]


def sequence(
    book: list[tuple], order: np.ndarray, rng: np.random.Generator | None, worst_first: bool = False
) -> list[tuple[int, float, float]]:
    """The trades of the days in `order`, same-minute alerts shuffled (or worst first, or as stored)."""
    out: list[tuple[int, float, float]] = []
    for n, d in enumerate(order):
        t, r, w = book[d]
        key = rng.random(len(t)) if rng is not None else (-w if worst_first else np.arange(len(t)))
        i = np.lexsort((key, t))
        out.extend(zip((t[i] + n * wf.DAY).tolist(), r[i].tolist(), w[i].tolist(), strict=True))
    return out


# ---------------------------------------------------------------- the readings


def trade_stats(r: np.ndarray, day: np.ndarray, all_days: np.ndarray, seed: int = SEED) -> dict:
    """r: result after cost, %. Ranges resample whole days."""
    sums = pd.Series(r).groupby(day).agg(["sum", "size"]).reindex(all_days, fill_value=0)
    rng = np.random.default_rng(seed)
    i = rng.integers(0, len(all_days), (4000, len(all_days)))
    avg = sums["sum"].to_numpy()[i].sum(1) / sums["size"].to_numpy()[i].sum(1)
    best5 = sums["sum"].nlargest(5).index
    rest = ~np.isin(day, best5)
    cut = np.sort(r)
    return {
        "trades": int(len(r)),
        "avg": float(r.mean()),
        "avg_lo": float(np.quantile(avg, 0.05)),
        "avg_hi": float(np.quantile(avg, 0.95)),
        "median": float(np.median(r)),
        "win": float((r > 0).mean()),
        "avg_win": float(r[r > 0].mean()),
        "avg_loss": float(r[r <= 0].mean()),
        "profit_factor": float(r[r > 0].sum() / -r[r <= 0].sum()),
        "worst": float(cut[0]),
        "worst5": float(cut[: max(1, len(cut) // 20)].mean()),
        "days_up": int((sums["sum"] > 0).sum()),
        "days_down": int((sums["sum"] < 0).sum()),
        "without_best5": float(r[rest].mean()),
        "total_500": float(r.sum() / 100 * 500),
    }


def slot_split(ev: pd.DataFrame, fill: str, without: int | None = None, draws: int = 200) -> list:
    """Average result, %, of [all trades, those that found a free slot, those that did not].

    10% a trade, order inside a minute drawn; `without` leaves one day out of the averages only.
    """
    r, w = results(ev, fill)
    t = ev["t_trig"].to_numpy()
    rng = np.random.default_rng(SEED)
    got = np.zeros(len(ev))
    for _ in range(draws):
        i = np.lexsort((rng.random(len(t)), t))
        x = account(list(zip(t[i].tolist(), r[i].tolist(), w[i].tolist(), strict=True)), frac=0.1)
        got[i[x["took"]]] += 1 / draws
    keep = np.ones(len(ev)) if without is None else (ev["day"].to_numpy() != without).astype(float)
    return [float(np.average(r, weights=k * keep) * 100) for k in (np.ones(len(ev)), got, 1 - got)]


def _spread(rows: list[dict]) -> dict:
    ret = np.array([x["final"] / START - 1 for x in rows]) * 100
    dd = np.array([x["dd_marked"] for x in rows]) * 100
    ddc = np.array([x["dd_closed"] for x in rows]) * 100
    q = lambda a: [float(np.quantile(a, p)) for p in (0.05, 0.5, 0.95)]  # noqa: E731
    return {
        "ret": q(ret), "dd": q(dd), "dd_closed": q(ddc), "ratio": q(ret / np.maximum(dd, 1e-9)),
        "losing": float((ret < 0).mean()),
        "failed": float(np.mean([x["outcome"] == "failed" for x in rows])), "taken": float(np.median([x["taken"] for x in rows])),
    }  # fmt: skip


def job(args: tuple) -> tuple[tuple, dict]:
    """One cell: (label, book, sizing, days mode). Runs in its own process."""
    label, book, sizing, mode, seed = args
    rng = np.random.default_rng(seed)
    n = len(book)
    straight = np.arange(n)
    if mode == "history":  # the 155 days as they came; only the order inside a minute is drawn
        rows = [account(sequence(book, straight, rng), **sizing) for _ in range(DRAWS)]
        out = _spread(rows)
        grid = np.arange(1, n + 1) * wf.DAY
        curves = np.array([_daily(x["path"], grid) for x in rows])
        out["band"] = np.quantile(curves, (0.05, 0.5, 0.95), axis=0).round(1).tolist()
        for name, kw in (("alphabetical", {}), ("worst_first", {"worst_first": True})):
            x = account(sequence(book, straight, None, **kw), **sizing)
            out[name] = [(x["final"] / START - 1) * 100, x["dd_marked"] * 100]
        return label, out
    if mode == "resample":  # 155 days drawn at random from the 155, order inside a minute drawn too
        return label, _spread(
            [account(sequence(book, rng.integers(0, n, n), rng), **sizing) for _ in range(DRAWS)]
        )
    out = {}  # the prop test on days drawn at random, up to PROP_DAYS of them
    for tie in ("random", "alphabetical", "worst_first"):
        rows = []
        for _ in range(PROP_DRAWS):
            order = rng.integers(0, n, PROP_DAYS)
            for part in (120, 400, PROP_DAYS):  # most end early: do not build three years each time
                seq = sequence(book, order[:part], rng if tie == "random" else None, tie == "worst_first")  # fmt: skip
                x = account(seq, floor=FLOOR, target=TARGET, **sizing)
                if x["outcome"] != "open":
                    break
            rows.append((x["outcome"], x["at"] // wf.DAY + 1))
        out[tie] = {
            o: [sum(r[0] == o for r in rows) / len(rows), _mid([r[1] for r in rows if r[0] == o])]
            for o in ("passed", "failed", "open")
        }
    return label, out


def _mid(v: list) -> float | None:
    return float(np.median(v)) if v else None


def _daily(path: list[tuple[int, float]], grid: np.ndarray) -> np.ndarray:
    t = np.array([p[0] for p in path])
    eq = np.array([START, *(p[1] for p in path)])
    return eq[np.searchsorted(t, grid, "right")]


def build(ev: pd.DataFrame) -> dict:
    all_days = np.arange(ev["day"].min(), ev["day"].max() + 1)
    day, take = ev["day"].to_numpy(), ev["take"].to_numpy()
    rep = {"days": [int(all_days[0]), int(all_days[-1])], "alerts": int(len(ev)), "trades": {}}
    books = {}
    for who, m in (("model", take), ("every", np.ones(len(ev), bool)), ("skipped", ~take)):
        for fill in COSTS:
            r, w = results(ev, fill)
            rep["trades"][f"{who}/{fill}"] = trade_stats(r[m] * 100, day[m], all_days)
            books[who, fill] = by_day(ev[m], r[m], w[m], all_days)
    r, _ = results(ev, "line")
    month = pd.to_datetime(ev["t_trig"], unit="ms").dt.strftime("%Y-%m")
    up = (ev["side"] == "up").to_numpy()
    rep["months"] = {
        mo: [float(r[(month == mo) & s].sum() * 500) for s in (take, np.ones(len(ev), bool))]
        for mo in sorted(month.unique())
    }
    rep["sides"] = {
        n: [int((take & s).sum()), float(r[take & s].mean() * 100), float(r[s].mean() * 100)]
        for n, s in (("short", up), ("buy", ~up))
    }
    usd = pd.Series(r[take] * 500, index=day[take]).groupby(level=0).sum()
    rep["by_day"] = [round(float(usd.get(d, 0.0)), 2) for d in all_days]  # the picks, $500 a trade
    rep["fifths"] = wf.fifths(
        ev["pred"].to_numpy(), ev["ret_a_10"].to_numpy() * 100, np.ones(len(ev), bool)
    )
    dec4 = int(pd.Timestamp("2026-12-04").value // 10**6 // wf.DAY)
    picked = ev[take].reset_index(drop=True)
    rep["slots"] = {
        f"{fill}/{name}": slot_split(picked, fill, out)
        for fill in ("market", "late")
        for name, out in (("all days", None), ("without Dec 4", dec4))
    }
    edges = np.arange(-3, 3.01, 0.25)
    rep["hist"] = [edges.tolist(), np.histogram(np.clip(r[take] * 100, -2.99, 2.99), edges)[0].tolist()]  # fmt: skip
    jobs = []
    for who in ("model", "every"):
        for f in FRACTIONS:
            for fill in COSTS if f in (0.1, 0.2) else ("market",):
                jobs.append((("history", who, fill, f), books[who, fill], {"frac": f}, "history"))
        for m in (2.0, 4.0):  # the arms' own sizing left to run: no target, ends at the floor
            size = {"mult": m, "floor": FLOOR}
            jobs.append(
                (("history", who, "market", f"room{m:.0f}"), books[who, "market"], size, "history")
            )
        for f in (0.1, 0.2):
            jobs.append(
                (("resample", who, "market", f), books[who, "market"], {"frac": f}, "resample")
            )
        for m in (2.0, 4.0):
            for fill in COSTS if who == "model" else ("line", "market"):
                jobs.append((("prop", who, fill, m), books[who, fill], {"mult": m}, "prop"))
    with ProcessPoolExecutor(max_workers=6) as pool:
        done = pool.map(job, [(*j, SEED + i) for i, j in enumerate(jobs)])
        rep["cells"] = {"/".join(map(str, label)): out for label, out in done}
    return rep


def text(rep: dict) -> list[str]:
    lines = [f"{rep['alerts']:,} alerts, {rep['days'][1] - rep['days'][0] + 1} days", "", "TRADES, % after cost"]  # fmt: skip
    for k, s in rep["trades"].items():
        lines.append(
            f"  {k:16}{s['trades']:6,d} avg {s['avg']:+.3f} ({s['avg_lo']:+.3f} to {s['avg_hi']:+.3f})"
            f" win {s['win']:.0%} avg win {s['avg_win']:+.2f} loss {s['avg_loss']:+.2f} PF"
            f" {s['profit_factor']:.2f} worst {s['worst']:+.1f} worst 5% {s['worst5']:+.2f} days"
            f" {s['days_up']}/{s['days_down']} without best 5 days {s['without_best5']:+.3f}"
            f" total on $500 {s['total_500']:+,.0f}"
        )
    lines += ["", "ACCOUNTS: 5% / middle / 95%"]
    for k, c in rep["cells"].items():
        if k.startswith("prop"):
            for tie, o in c.items():
                lines.append(f"  {k:28}{tie:13}" + "  ".join(f"{n} {v[0]:.0%} (day {v[1]})" for n, v in o.items()))  # fmt: skip
            continue
        f3 = lambda v, d=1: " / ".join(f"{x:+.{d}f}" for x in v)  # noqa: E731
        ends = "".join(f" {n} {c[n][0]:+.1f}%, dd {c[n][1]:.1f}%" for n in ("alphabetical", "worst_first") if n in c)  # fmt: skip
        lines.append(f"  {k:28}ret% {f3(c['ret'])} | dd% {f3(c['dd'])} | closed dd% {f3(c['dd_closed'])} | ratio {f3(c['ratio'], 2)} | losing {c['losing']:.0%} | hit the floor {c['failed']:.0%} | {c['taken']:.0f} trades |{ends}")  # fmt: skip
    lines += ["", f"months (model, every; $500 a trade) {rep['months']}", f"sides {rep['sides']}", f"fifths {rep['fifths']}", f"slots, avg % [all, free slot, slots full] {rep['slots']}"]  # fmt: skip
    return lines


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split(chr(10))[0])
    ap.add_argument("--write", action="store_true", help="also write results/*.json")
    args = ap.parse_args(argv)
    rep = build(picks())
    print(chr(10).join(text(rep)))
    if args.write:
        (RESULTS / "tvb53_spike_fade_accounts.json").write_text(
            json.dumps(rep, indent=1) + "\n", encoding="utf-8", newline=""
        )


if __name__ == "__main__":
    main()
