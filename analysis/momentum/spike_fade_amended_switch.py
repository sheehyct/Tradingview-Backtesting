"""TVB-58 the amended loss switch and the model rebuild, checked with the project's own code.

Follows SPIKE_FADE_REVIEW_ANSWER.md. Exploratory, on periods already read; it selects nothing.

switch  The switch confirmed by the owner on 2026-12-23: any drop alert, bought or skipped, that would have
        closed 3% or more down stops new buys for 24 hours, and each such reading starts the 24 hours again.
        Beside no switch and the first version (held trades only): the 10% account, the prop account opened on
        every day, and 28 days from every day. Live rules, one trade a coin. "True order" is the order of
        the first trade through the line on the eleven liquidation days, random elsewhere.
tape    The reading as the program will take it (middle of the book at the touch to the middle ten minutes
        later, less 0.045%) on the trades of the eleven days, against the bar reading the replay uses.
model   The review's model rebuild (answer section 4.2) alert by alert against the forecasts this project
        saved in TVB-56, before the review existed; then scrambled copies under this project's code.
orders  TVB-60, after the Codex review of TVB-59 (C1): the prop account opened on every day at 2 x room
        under EIGHT orderings of the alerts that share a minute, where `switch` used two. Pass, fail and
        still open by ordering, and the moment of every failure. Then the same with 2026-08-22 in its
        measured order (review/rb_first_touch build added). A sensitivity table: no failure odds follow
        from it. Written to results/tvb60_slot_order.json.

    uv run python -m analysis.momentum.spike_fade_amended_switch switch      # about 45 s each
    uv run python -m analysis.momentum.spike_fade_amended_switch tape
    uv run python -m analysis.momentum.spike_fade_amended_switch model
    uv run python -m analysis.momentum.spike_fade_amended_switch orders
    uv run python -m analysis.momentum.spike_fade_amended_switch triples

triples TVB-60: the morning `orders` fails on, 2026-08-22, on its real trades. 22 coins alerted inside one
        minute (05:09 UTC) and three get the slots. For every set of three of them: a fresh $10,000 account
        buys $1,000 of each at its own touch (the stand-in ask), holds ten minutes, and is marked at the
        stand-in bid along the way, less 0.01% a fill. Does equity touch $9,500 on the prices as they
        came? Marked twice: at the last trade of each 150 ms (what the program is sent) and at the lowest
        trade of each 150 ms (the worst it could have been shown). Written to results/tvb60_triples.json.

TVB-60 also changed `tape`: the middle of the book at the touch is the crossing trade's own, not the last
trade of that millisecond (Codex C2). Both counts are in the result.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from analysis.momentum import spike_fade_deploy_check as dc
from analysis.momentum import spike_fade_model as sm
from analysis.momentum import spike_fade_model_stress as st
from analysis.momentum import spike_fade_switch as sw
from analysis.momentum import spike_fade_unseen as su
from analysis.momentum import spike_fade_walkforward as wf
from analysis.momentum.review import rb_core as rc
from analysis.momentum.review import rb_first_touch as ft

OUT = str(Path(__file__).parent / "results" / "tvb58_{}.json")
OUT_ORDERS = Path(__file__).parent / "results" / "tvb60_slot_order.json"
OUT_TRIPLES = Path(__file__).parent / "results" / "tvb60_triples.json"
ORDERINGS = range(8)
ARMS = ("no switch", "first switch", "amended switch")
LEVELS = (0.02, 0.025, 0.03, 0.035, 0.04, 0.05, 0.06)
WORKERS = 8
_C: dict = {}


def get(period: str, added: bool = False) -> tuple[dict, np.ndarray]:
    """The drops, and each one's true place inside its minute (NaN off the eleven days; with `added`,
    off the eleven days and 2026-08-22)."""
    if (period, added) not in _C:
        d, e = dc.drops(period)
        f = ft.table(added)[["symbol", "t", "print_ms"]]
        key = pd.DataFrame({"symbol": e["symbol"].astype(str), "t": e["t_trig"]})
        j = key.merge(f, on=["symbol", "t"], how="left")
        assert len(j) == len(e)
        _C[period, added] = d, ((j["print_ms"] - j["t"]) / rc.MIN).to_numpy()
    return _C[period, added]


def order(d: dict, place: np.ndarray, seed: int, true: bool) -> np.ndarray:
    r = np.random.default_rng(seed).random(len(place))
    return np.lexsort((np.where(np.isnan(place) | (not true), r, place), d["minute"]))


def rule(d: dict, arm: str, level: float = 0.03) -> dict:
    if arm == "amended switch":
        return {"watch": dc.bad(d, level)}
    return {"loss": level} if arm == "first switch" else {}


def history(job: tuple) -> tuple:
    period, arm, level, true, seeds = job
    d, place = get(period)
    out = []
    for s in seeds:
        x = dc.run(d, order(d, place, s, true), frac=0.1, **rule(d, arm, level))
        avg = float(np.mean([r for _, r in x["took"]]) * 100)
        out.append((x["pnl"] / 100, x["dd"] * 100, len(x["took"]), avg))
    return job[:4], out


def prop(job: tuple) -> tuple:
    period, arm, mult, days, seed = job
    d, place = get(period)
    o = order(d, place, seed, True)
    m, kw, out = d["minute"][o], rule(d, arm), []
    for day in days:
        x = dc.run(d, o[np.searchsorted(m, day * 1440) :], mult=mult, first=True, **kw)
        out.append((x["ends"][0], x["ended"][0] // 1440 - day) if x["ends"] else ("open", -1))
    return job[:3], out


def month(job: tuple) -> list:
    period, seed = job
    d, place = get(period)
    o = order(d, place, seed, True)
    m, rows = d["minute"][o], []
    for day in range(int(m[0] // 1440), int(m[-1] // 1440) - dc.RUN_DAYS + 2):
        a, b = np.searchsorted(m, day * 1440), np.searchsorted(m, (day + dc.RUN_DAYS) * 1440)
        row = []
        for arm in ARMS:
            x = dc.run(d, o[a:b], **rule(d, arm))
            r = [v for _, v in x["took"]]
            row.append((x["pnl"], len(r), float(np.mean(r) * 100) if r else 0.0, x["ends"][0] if x["ends"] else "open"))  # fmt: skip
        rows.append(row)
    return rows


def switch() -> dict:
    hist, props = [], []
    for p in ("reserve", "seen"):
        for true in (True, False):
            for arm in ARMS:
                for lv in LEVELS if true and arm == ARMS[2] else (0.03,):
                    hist += [(p, arm, lv, true, range(i, i + 10)) for i in range(0, 40, 10)]
        day = get(p)[0]["minute"] // 1440
        days = list(range(int(day.min()), int(day.max()) - 60))  # at least 60 days to run
        props += [(p, a, m, days[i::6], s) for a in ARMS for m in (2.0, 4.0) for s in (0, 1) for i in range(6)]  # fmt: skip
    months = [(p, s) for p in ("reserve", "seen") for s in range(4)]
    h, e = {}, {}
    with ProcessPoolExecutor(WORKERS) as pool:
        got = pool.map(history, hist), pool.map(prop, props), pool.map(month, months)
        for (p, arm, lv, true), v in got[0]:
            h.setdefault(f"{p} | {arm} | {lv:.1%} | {'true' if true else 'random'}", []).extend(v)
        for k, v in got[1]:
            e.setdefault(" | ".join(map(str, k)), []).extend(v)
        rows = [r for g in got[2] for r in g]
    rep: dict = {"history": {}, "prop": {}, "month": {}}
    for k, v in h.items():
        a = np.array(v)
        mid = np.median(a, 0)
        rep["history"][k] = dict(zip(("return", "drawdown", "trades", "average"), map(float, mid), strict=True))  # fmt: skip
        rep["history"][k]["drawdown 5 to 95"] = dc.q(a[:, 1], (0.05, 0.95))
    for k, v in e.items():
        ends, won = [x[0] for x in v], [x[1] for x in v if x[0] == "passed"]
        rep["prop"][k] = {"passed": ends.count("passed") / len(v), "failed": ends.count("failed") / len(v), "days to pass": float(np.median(won))}  # fmt: skip
    for i, arm in enumerate(ARMS):
        a = [r[i] for r in rows]
        rep["month"][arm] = {
            "dollars": dc.q([x[0] for x in a]), "trades": dc.q([x[1] for x in a]), "average": dc.q([x[2] for x in a]),
            "losing": float(np.mean([x[0] < 0 for x in a])), "worst": float(min(x[0] for x in a)),
            "first end": {n: float(np.mean([x[3] == n for x in a])) for n in ("passed", "failed", "open")},
        }  # fmt: skip
    gap = [r[2][0] - r[0][0] for r in rows]
    rep["month"]["amended less none"] = dc.q(gap)
    rep["month"]["amended ahead / behind"] = [float(np.mean([x > 0.01 for x in gap])), float(np.mean([x < -0.01 for x in gap]))]  # fmt: skip
    rep["month"]["starts"] = len(rows) // 4
    return rep


# ---------------------------------------------------------------- which three coins get the slots


def starts(job: tuple) -> tuple:
    """One ordering: the account opened on every day of the period; how each ended, and at what minute."""
    period, arm, seed, added = job
    d, place = get(period, added)
    o = order(d, place, seed, True)
    m, kw, out = d["minute"][o], rule(d, arm), []
    day = d["minute"] // 1440
    for start in range(
        int(day.min()), int(day.max()) - 60
    ):  # at least 60 days to run, as in `switch`
        x = dc.run(d, o[np.searchsorted(m, start * 1440) :], mult=2.0, first=True, **kw)
        out.append((x["ends"][0], int(x["ended"][0])) if x["ends"] else ("open", -1))
    return job, out


def orders() -> dict:
    jobs = [
        (p, arm, s, added)
        for added in (False, True)
        for p in (("seen",) if added else ("reserve", "seen"))  # 2026-08-22 is in the later period
        for arm in (ARMS[0], ARMS[2])
        for s in ORDERINGS
    ]
    rep: dict = {
        "what": "prop account at 2 x room opened on every day with at least 60 days to run; orderings 0"
        " and 1 are the two the TVB-58 table used; a sensitivity table, not failure odds",
        "periods": {"reserve": "Jul 2024 to May 2025", "seen": "Jul 2025 to Dec 2026"},
    }
    with ProcessPoolExecutor(WORKERS) as pool:
        for (p, arm, s, added), v in pool.map(starts, jobs):
            ends = [e for e, _ in v]
            at = Counter(str(pd.Timestamp(m * 60, unit="s"))[:16] for e, m in v if e == "failed")
            days = "eleven days and 2026-08-22" if added else "eleven days"
            rep.setdefault(f"{p} | {arm} | true order on the {days}", {})[f"ordering {s}"] = {
                "starts": len(v),
                "passed": ends.count("passed"),
                "failed": ends.count("failed"),
                "open": ends.count("open"),
                "failed at, UTC": dict(sorted(at.items())),
            }
    return rep


def triples(day: str = "2026-08-22", minute: str = "05:09", stake: float = 1_000.0) -> dict:
    from itertools import combinations

    grid, fee = 150, 0.0001
    m0 = rc.ms(day) + (int(minute[:2]) * 60 + int(minute[3:])) * rc.MIN
    f = ft.table(added=True)
    f = f[(f["day"] == day) & (f["mid_ms"] >= m0) & (f["mid_ms"] < m0 + rc.MIN)]
    f = f.sort_values("mid_ms").drop_duplicates("symbol")
    end = int(f["mid_ms"].max()) + ft.HOLD_MS + rc.MIN
    edges = np.arange(m0, end + grid, grid)
    coins, last, worst = [], [], []
    for r in f.itertuples():
        t, _p, bid, ask = ft.tape(r.symbol, day)
        i = ft.crossing(t, (bid + ask) / 2, int(r.mid_ms), float(r.line))
        qty, out = stake / ask[i], int(r.mid_ms) + ft.HOLD_MS
        j = np.searchsorted(t, out, side="right") - 1
        sold = qty * (bid[j] - ask[i]) - stake * fee - qty * bid[j] * fee
        k = (
            np.searchsorted(t, edges, side="right") - 1
        )  # the last trade at or before each grid time
        seen = np.where(k >= 0, bid[np.maximum(k, 0)], np.nan)
        low = seen.copy()  # the lowest bid-side trade inside each 150 ms
        lo = pd.Series(bid).groupby(np.searchsorted(edges, t, side="left")).min()
        idx = lo.index.to_numpy()
        ok = idx < len(edges)
        low[idx[ok]] = np.fmin(low[idx[ok]], lo.to_numpy()[ok])
        paths = []
        for mark in (seen, low):
            eq = qty * (mark - ask[i]) - stake * fee
            eq = np.where(edges < r.mid_ms, 0.0, np.where(edges >= out, sold, eq))
            paths.append(np.nan_to_num(eq))
        coins.append(r.symbol)
        last.append(paths[0])
        worst.append(paths[1])
    last, worst = np.array(last), np.array(worst)
    rows = []
    for c in combinations(range(len(coins)), 3):
        a, b = last[list(c)].sum(0), worst[list(c)].sum(0)
        rows.append((c, float(a.min()), float(b.min()), float(a[-1])))
    low_a, low_b = np.array([r[1] for r in rows]), np.array([r[2] for r in rows])
    room = dc.BASE - dc.FLOOR if hasattr(dc, "BASE") else 500.0
    order = list(f["symbol"])
    name = lambda c: [coins[i].replace("USDT", "") for i in c]  # noqa: E731
    pick = {tuple(sorted(name(r[0]))): r for r in rows}
    one = lambda r: {"lowest equity, as sent": round(10_000 + r[1], 2), "lowest equity, worst trade": round(10_000 + r[2], 2), "after the three sales": round(10_000 + r[3], 2)}  # fmt: skip  # noqa: E731
    by_coin = {
        coins[i].replace("USDT", ""): int(sum(1 for r in rows if i in r[0] and r[1] <= -room))
        for i in range(len(coins))
    }
    return {
        "what": f"{day} {minute} UTC: every set of three of the coins that alerted in that minute, on a"
        " fresh $10,000 account at 2 x room ($1,000 a trade), on the day's real trades",
        "coins, in the order their lines were touched": [s.replace("USDT", "") for s in order],
        "sets of three": len(rows),
        "equity touches $9,500, marked at the last trade of each 150 ms": int(
            (low_a <= -room).sum()
        ),
        "equity touches $9,500, marked at the lowest trade of each 150 ms": int(
            (low_b <= -room).sum()
        ),
        "lowest equity over the sets, 5 / 50 / 95, as sent": [
            round(10_000 + x, 2) for x in np.quantile(low_a, [0.05, 0.5, 0.95])
        ],  # fmt: skip
        "the first three touched": {"coins": order[:3]}
        | one(pick[tuple(sorted(s.replace("USDT", "") for s in order[:3]))]),  # fmt: skip
        "DOGE, WLD, XLM (the failing draw of the bar replay)": one(pick[("DOGE", "WLD", "XLM")])
        if ("DOGE", "WLD", "XLM") in pick
        else None,  # fmt: skip
        "failing sets a coin is in, as sent": dict(sorted(by_coin.items(), key=lambda kv: -kv[1])),
    }


# ---------------------------------------------------------------- the reading on real trades


def reading(mid_in: float, mid_out: float) -> float:
    """The switch's reading of one drop, in %: middle of the book to middle of the book, less 0.045%."""
    return (mid_out / mid_in - 1) * 100 - rc.COST


def coin_day(key: tuple[str, str]) -> list[tuple]:
    f, out = pd.read_parquet(ft.OUT), []
    tape_ = ft.tape(*key)
    if tape_ is None:
        return out
    t, _p, bid, ask = tape_
    mid = (bid + ask) / 2
    for r in f[(f["symbol"] == key[0]) & (f["day"] == key[1])].itertuples():
        due = r.mid_ms + ft.HOLD_MS
        if r.mid_ms < 0 or due > t[-1]:
            continue
        last, b = np.searchsorted(t, [r.mid_ms, due], side="right") - 1
        a = ft.crossing(t, mid, int(r.mid_ms), float(r.line))  # the touch itself (TVB-60, Codex C2)
        out.append(
            (
                key[1],
                key[0],
                int(r.mid_ms),
                reading(mid[a], mid[b]),
                float(r.ret10),
                reading(mid[last], mid[b]),
                int(last - a),
                bool(mid[last] > r.line),
            )
        )
    return out


def tape() -> dict:
    keys = list(pd.read_parquet(ft.OUT).groupby(["symbol", "day"]).size().index)
    with ProcessPoolExecutor(6) as pool:
        rows = [x for g in pool.map(coin_day, keys, chunksize=4) for x in g]
    cols = ["day", "symbol", "touch", "book", "bar", "book_last", "rows_later", "back_above"]
    t = pd.DataFrame(rows, columns=cols)
    c, rep = t[t["day"] == "2025-10-10"], {"drops": len(t), "levels": {}}
    rep["touch price"] = {
        "what": "the middle of the book at the touch: the crossing trade's own (used below), against the"
        " last trade of the same millisecond (as first published, TVB-58)",
        "touches where a later trade shared the millisecond": int((t["rows_later"] > 0).sum()),
        "of them, already back above the line by the last trade": int(t["back_above"].sum()),
        "largest change in a reading, points": float((t["book"] - t["book_last"]).abs().max()),
    }
    fall = rc.ms("2025-10-10") + ((21 * 60 + 12) * 60 + 38) * 1000  # first touch of the collapse
    for lv in LEVELS:
        a, b, x = t["bar"] <= -lv * 100, t["book"] <= -lv * 100, c[c["book"] <= -lv * 100]
        old = t["book_last"] <= -lv * 100
        known = x["touch"] + ft.HOLD_MS
        rep["levels"][f"{lv:.1%}"] = {
            "bad by bar": int(a.sum()), "bad by book": int(b.sum()), "bad by both": int((a & b).sum()),
            "as first published: bad by book / by both": [int(old.sum()), int((a & old).sum())],
            "2025-10-10, bad readings known before the collapse": int((known < fall).sum()),
            "2025-10-10, first known at": str(pd.Timestamp(int(known.min()), unit="ms"))[:19],
        }  # fmt: skip
    return rep


# ---------------------------------------------------------------- the model rebuild

SPANS = {
    "Jul 2024 to May 2025": ("reserve", "first", "2024-07-16", "2025-05-31"),
    "Jul 2025 to May 2026": ("seen", "second", "2025-07-16", "2026-05-31"),
    "Jul 16 to Dec 17 2026": ("seen", "second", "2026-07-16", "2026-12-17"),
}


def alerts(period: str) -> pd.DataFrame:
    """Every alert of the 34 coins with this project's forecast from TVB-56."""
    sw._D.clear()
    d = sw.load(period)
    names = ("unseen", None) if period == "seen" else ("reserve",)
    both = [sm.load_table(su.TABLES[n] if n else sm.TABLE) for n in names]
    if len(both) == 2:
        both[1] = both[1][both[0].columns.intersection(both[1].columns)]
    ev = wf.prepare(pd.concat(both, ignore_index=True))
    keep = ev["symbol"].isin(sm.MFP_SYMBOLS) & (ev["day"] >= ev["day"].min() + wf.BURN_DAYS)
    e = ev[keep].reset_index(drop=True)
    assert (e["t_trig"].to_numpy() // wf.MIN == d["minute"]).all()
    return pd.DataFrame(
        {"symbol": e["symbol"].astype(str), "t": e["t_trig"], "side": e["side"].astype(str), "day": e["day"],
         "ours": d["pred"], "net": d["mark"][:, -1] * 100 - dc.COST * 100}
    )  # fmt: skip


def rebuilt(table: str) -> pd.DataFrame:
    ev = pd.read_parquet(rc.CACHE / f"model_inputs_{table}_wide.parquet", columns=["symbol", "t", "side"])  # fmt: skip
    return ev.assign(theirs=np.load(rc.CACHE / f"model_pred_{table}_wide.npy"))


def sorting(m: pd.DataFrame, pick: np.ndarray, off: list[int] = ()) -> dict:
    """Picked and skipped drops, and picked less every drop with its 90% range (whole days redrawn)."""
    k = (m["side"] == "down").to_numpy() & ~m["day"].isin(off).to_numpy()
    net, day, p = m["net"].to_numpy()[k], m["day"].to_numpy()[k], pick[k]
    i = np.unique(day, return_inverse=True)[1]
    s = np.column_stack([np.bincount(i, w) for w in (net * p, p, net, np.ones(len(p)))])
    draw = s[np.random.default_rng(58).integers(0, len(s), (4000, len(s)))].sum(1)
    gap = draw[:, 0] / draw[:, 1] - draw[:, 2] / draw[:, 3]
    return {
        "picked": [int(p.sum()), float(net[p].mean())],
        "skipped": [int((~p).sum()), float(net[~p].mean())],
        "picked less every drop, 5 to 95": dc.q(gap, (0.05, 0.95)),
    }


def scrambled(seed: int | None) -> float:
    """Picked less skipped drops on Jul 2024 to May 2025 for one model, taught by this project's code."""
    if "x" not in _C:
        ev = wf.prepare(sm.load_table(su.TABLES["reserve"]))
        _C["x"] = ev, sm.history_inputs(ev)
    ev, x = _C["x"]
    pred = st.walk(ev, x, placebo=seed)
    m = ev["symbol"].isin(sm.MFP_SYMBOLS) & (ev["day"] >= ev["day"].min() + wf.BURN_DAYS)
    m = (m & (ev["side"].astype(str) == "down")).to_numpy()
    r, p = ev["r10"].to_numpy(), pred > wf.COST
    return float(r[m & p].mean() - r[m & ~p].mean())


def model() -> dict:
    rep: dict = {}
    for name, (period, table, a, b) in SPANS.items():
        m = alerts(period).merge(rebuilt(table), on=["symbol", "t", "side"])
        m = m[m["day"].between(sw.day_of(a), sw.day_of(b)) & m["ours"].notna() & m["theirs"].notna()]  # fmt: skip
        ours, theirs = (m[c].to_numpy() > wf.COST for c in ("ours", "theirs"))
        drop = m["side"] == "down"
        best = m["net"][drop].groupby(m["day"][drop]).sum().nlargest(5).index.tolist()
        crash = (drop & (m["day"] == sw.day_of("2025-10-10"))).to_numpy()
        rep[name] = {
            "alerts": len(m), "same pick": float((ours == theirs).mean()),
            "forecast correlation": float(m["ours"].corr(m["theirs"])),
            "ours": sorting(m, ours), "theirs": sorting(m, theirs),
            "ours, without the best five days": sorting(m, ours, best),
        }  # fmt: skip
        if crash.any():
            rep[name]["2025-10-10 drops, picked by ours, by theirs"] = [int(crash.sum()), int((crash & ours).sum()), int((crash & theirs).sum())]  # fmt: skip
    with ProcessPoolExecutor(WORKERS) as pool:
        real, *copies = pool.map(scrambled, [None, *range(1, 61)])
    rep["scrambled, Jul 2024 to May 2025, our code"] = {"real gap": real, "of 60 as good": sum(c >= real for c in copies), "copies 5 / 50 / 95": dc.q(copies)}  # fmt: skip
    return rep


def main() -> None:
    name = sys.argv[1] if len(sys.argv) > 1 else "switch"
    rep = {"switch": switch, "tape": tape, "model": model, "orders": orders, "triples": triples}[name]()  # fmt: skip
    text = json.dumps(rep, indent=1, default=float) + "\n"
    print(text)
    out = {"orders": OUT_ORDERS, "triples": OUT_TRIPLES}.get(name) or Path(OUT.format(name))
    out.write_text(text, encoding="utf-8", newline="")


if __name__ == "__main__":
    main()
