"""Review rebuild, claim 9: does the three-slot benefit survive the true order on liquidation days?

Uses the first-touch table of rb_first_touch (trade-by-trade data, eleven liquidation days).

A. Same replay as the packet (minute steps, in at the line), only the same-minute order changed:
   random (the packet's model) against the true order of the first print and of the mid touch.
B. Is touching first within a minute tied to the result?
C. A live-like replay on the tape: continuous time, buy 1 s (or 4 s) after the mid touch at the ask,
   sell 10 minutes after the fill at the bid, one trade a coin, three slots.
D. The whole-span account with the true order put in on those eleven days.

    uv run python -m analysis.momentum.review.rb_claim9
"""

from __future__ import annotations

import json

import numpy as np
import pandas as pd

from analysis.momentum.review import rb_account as ra
from analysis.momentum.review import rb_core as rc
from analysis.momentum.review import rb_first_touch as ft

OUT = rc.REPO / "analysis" / "momentum" / "results" / "review_claim9_first_touch.json"
SIZE = 1_000.0


def minute_day(e: pd.DataFrame, worst: np.ndarray, rank=None, draws: int = 200, loss=None) -> dict:
    """One day alone, $1,000 a trade, three slots, in at the line. P/L in $."""
    kw = dict(
        t=e["t"].to_numpy(),
        symbol=e["symbol"].to_numpy(),
        ret=e["ret10"].to_numpy(),
        worst=worst,
        loss=loss,
    )
    if rank is not None:
        x = ra.simulate(rank=rank, **kw)
        return {"pnl": x["ret_pct"] * 100, "n": x["n"], "avg": x["avg"]}
    runs = [ra.simulate(seed=s, **kw) for s in range(draws)]
    pnl = np.array([r["ret_pct"] * 100 for r in runs])
    return {
        "pnl": float(np.median(pnl)),
        "lo": float(np.percentile(pnl, 5)),
        "hi": float(np.percentile(pnl, 95)),
        "n": float(np.median([r["n"] for r in runs])),
        "avg": float(np.median([r["avg"] for r in runs])),
    }


def tape_day(e: pd.DataFrame, tag: str = "_1s", slots: int = 3, loss: float | None = None) -> dict:
    """Live-like on the tape: continuous time, one trade a coin, `slots` open at once."""
    e = e[e["mid_ms"] >= 0].sort_values("mid_ms")
    open_, pnl, taken, pause = [], 0.0, [], -1
    for r in e.itertuples():
        ret = getattr(r, "ret" + tag)
        if np.isnan(ret):
            ret = r.ret10  # the exit falls after the day's tape: the bar result
        still = []
        for ex, sym, rr in sorted(open_):
            if ex <= r.mid_ms:
                if loss is not None and rr <= -loss:
                    pause = max(pause, ex + 24 * 3_600_000)
            else:
                still.append((ex, sym, rr))
        open_ = still
        if r.mid_ms < pause or len(open_) >= slots or any(s == r.symbol for _, s, _ in open_):
            continue
        fill = r.mid_ms + int(tag[1:-1]) * 1000
        open_.append((fill + ft.HOLD_MS, r.symbol, ret))
        pnl += SIZE * ret / 100
        taken.append(ret)
    return {"pnl": pnl, "n": len(taken), "avg": float(np.mean(taken)) if taken else float("nan")}


def main() -> None:
    f = pd.read_parquet(ft.OUT)
    report = {"days": {}}
    pd.set_option("display.width", 250)

    # the minute paths for the worst marks
    paths = {}
    for table in ("first", "second"):
        ev, lo, hi, _ = rc.cached(table)
        m = ((ev["side"] == "down") & ev["day"].isin(ft.CRASH)).to_numpy()
        e = ev[m].reset_index(drop=True)
        w = ra.worst_marks(True, e["entry"].to_numpy(), lo[m], hi[m])
        paths[table] = (e[["symbol", "k"]], w)

    print(
        "A. Minute replay, in at the line, $1,000 a trade, three slots: only the same-minute order differs"
    )
    print(
        f"{'day':10s} {'drops':>5s} {'every drop %':>12s} | {'random order $ (5% to 95%)':>30s} {'avg %':>7s} | "
        f"{'first print $':>13s} {'avg %':>7s} | {'mid touch $':>11s} {'avg %':>7s}"
    )
    tot = {"random": 0.0, "print": 0.0, "mid": 0.0}
    for day, g in f.groupby("day"):
        table = g["table"].iloc[0]
        keys, w = paths[table]
        idx = keys.reset_index().merge(g[["symbol", "k"]], on=["symbol", "k"])["index"].to_numpy()
        g = (
            g.set_index(["symbol", "k"])
            .loc[list(zip(keys.loc[idx, "symbol"], keys.loc[idx, "k"]))]
            .reset_index()
        )
        wd = w[idx]
        rnd = minute_day(g, wd)
        pr = minute_day(g, wd, rank=g["print_ms"].to_numpy().astype(float))
        seen = (g["mid_ms"] >= 0).to_numpy()
        md = minute_day(g[seen], wd[seen], rank=g.loc[seen, "mid_ms"].to_numpy().astype(float))
        tot["random"] += rnd["pnl"]
        tot["print"] += pr["pnl"]
        tot["mid"] += md["pnl"]
        print(
            f"{day:10s} {len(g):5d} {g['ret10'].mean():+12.2f} | {rnd['pnl']:+9.0f} ({rnd['lo']:+6.0f} to {rnd['hi']:+6.0f}) "
            f"{rnd['avg']:+7.2f} | {pr['pnl']:+13.0f} {pr['avg']:+7.2f} | {md['pnl']:+11.0f} {md['avg']:+7.2f}"
        )
        report["days"][day] = {
            "drops": len(g),
            "every_drop": float(g["ret10"].mean()),
            "random": rnd,
            "print": pr,
            "mid": md,
        }
    print(
        f"{'all eleven':10s} {len(f):5d} {f['ret10'].mean():+12.2f} | {tot['random']:+9.0f} {'':20s} | {tot['print']:+13.0f} {'':7s} | {tot['mid']:+11.0f}"
    )
    report["total_minute"] = tot

    print(
        "\nB. Within a minute that has two or more drops: is touching earlier tied to the result?"
    )
    g = f.copy()
    g["crowd"] = g.groupby(["day", "t"])["symbol"].transform("size")
    c = g[g["crowd"] >= 2].copy()
    c["order"] = c.groupby(["day", "t"])["print_ms"].rank(method="first")
    c["pct"] = (c["order"] - 1) / (c["crowd"] - 1)
    rho = c[["pct", "ret10"]].corr(method="spearman").iloc[0, 1]
    first3 = c[c["order"] <= 3]["ret10"].mean()
    rest = c[c["order"] > 3]["ret10"].mean()
    ex = c[c["day"] != "2025-10-10"]
    rho_ex = ex[["pct", "ret10"]].corr(method="spearman").iloc[0, 1]
    print(
        f"  {len(c)} drops in {c.groupby(['day', 't']).ngroups} crowded minutes; rank correlation of touch order with the result "
        f"{rho:+.3f} (without 2025-10-10 {rho_ex:+.3f})"
    )
    print(
        f"  first three to touch {first3:+.2f}% a trade, the later ones {rest:+.2f}%; without 2025-10-10: "
        f"{ex[ex['order'] <= 3]['ret10'].mean():+.2f}% and {ex[ex['order'] > 3]['ret10'].mean():+.2f}%"
    )
    big = c[c["crowd"] >= 6]
    print(
        f"  minutes with six or more drops ({big.groupby(['day', 't']).ngroups}): first three {big[big['order'] <= 3]['ret10'].mean():+.2f}%, "
        f"later {big[big['order'] > 3]['ret10'].mean():+.2f}%"
    )
    report["order_vs_result"] = {
        "rho": float(rho),
        "rho_ex_crash": float(rho_ex),
        "first3": float(first3),
        "rest": float(rest),
    }

    print(
        "\nC. Live-like on the tape: buy after the mid touch at the ask, sell 10 minutes later at the bid, 0.02% commission"
    )
    print(
        f"{'day':10s} {'seen':>5s} | {'1 s: $':>8s} {'trades':>6s} {'avg %':>7s} | {'4 s: $':>8s} {'avg %':>7s} | {'1 s + loss switch $':>19s} | "
        f"{'spread in %':>11s} {'out %':>6s}"
    )
    tt = {"1s": 0.0, "4s": 0.0, "1s_switch": 0.0}
    for day, g in f.groupby("day"):
        a, b, s = tape_day(g, "_1s"), tape_day(g, "_4s"), tape_day(g, "_1s", loss=3.0)
        tt["1s"] += a["pnl"]
        tt["4s"] += b["pnl"]
        tt["1s_switch"] += s["pnl"]
        print(
            f"{day:10s} {int((g['mid_ms'] >= 0).sum()):5d} | {a['pnl']:+8.0f} {a['n']:6d} {a['avg']:+7.2f} | {b['pnl']:+8.0f} {b['avg']:+7.2f} | "
            f"{s['pnl']:+19.0f} | {g['spread_in_1s'].median():11.3f} {g['spread_out_1s'].median():6.3f}"
        )
        (
            report["days"][day]["tape_1s"],
            report["days"][day]["tape_4s"],
            report["days"][day]["tape_1s_switch"],
        ) = a, b, s
    print(
        f"{'all eleven':10s} {'':5s} | {tt['1s']:+8.0f} {'':14s} | {tt['4s']:+8.0f} {'':7s} | {tt['1s_switch']:+19.0f}"
    )
    report["total_tape"] = tt
    both = f.dropna(subset=["ret_1s"])
    print(
        f"  the same {len(both)} drops: in at the line, out at the minute close {both['ret10'].mean():+.3f}% | tape, 1 s, bid and ask "
        f"{both['ret_1s'].mean():+.3f}% | tape, 4 s {both['ret_4s'].mean():+.3f}%"
    )
    ex = both[both["day"] != "2025-10-10"]
    print(
        f"  without 2025-10-10 ({len(ex)}): line {ex['ret10'].mean():+.3f}% | tape 1 s {ex['ret_1s'].mean():+.3f}% | tape 4 s {ex['ret_4s'].mean():+.3f}%"
    )
    print(
        f"  spread at the buy, % of price: median {f['spread_in_1s'].median():.3f}, 90th {f['spread_in_1s'].quantile(0.9):.3f}, "
        f"worst {f['spread_in_1s'].max():.2f}; on 2025-10-10 median {f[f['day'] == '2025-10-10']['spread_in_1s'].median():.3f}, "
        f"90th {f[f['day'] == '2025-10-10']['spread_in_1s'].quantile(0.9):.3f}"
    )
    report["tape_vs_line"] = {
        "n": len(both),
        "line": float(both["ret10"].mean()),
        "tape_1s": float(both["ret_1s"].mean()),
        "tape_4s": float(both["ret_4s"].mean()),
    }

    print(
        "\nD. The whole-span account (10% of balance, three slots), true first-print order on the eleven days, random elsewhere"
    )
    for table, spans in (
        ("first", ["Jul 2024 to May 2025"]),
        ("second", ["Jul 2025 to May 2026", "Jul 2025 to Dec 2026"]),
    ):
        ev, lo, hi, _ = rc.cached(table)
        down = (ev["side"] == "down").to_numpy()
        for span in spans:
            m = rc.span_mask(ev, span) & down
            e = ev[m].reset_index(drop=True)
            w = ra.worst_marks(True, e["entry"].to_numpy(), lo[m], hi[m])
            j = e.merge(f[["symbol", "k", "print_ms"]], on=["symbol", "k"], how="left")
            true_rank = ((j["print_ms"] - j["t"]) / rc.MIN).to_numpy()
            for label, loss in (("no switch", None), ("loss switch", 3.0)):
                res = {"random": [], "true": []}
                for s in range(60):
                    rnd = np.random.default_rng(s).random(len(e))
                    kw = dict(
                        t=e["t"].to_numpy(),
                        symbol=e["symbol"].to_numpy(),
                        ret=e["ret10"].to_numpy(),
                        worst=w,
                        compound=True,
                        loss=loss,
                    )
                    a = ra.simulate(rank=rnd, **kw)
                    b = ra.simulate(rank=np.where(np.isnan(true_rank), rnd, true_rank), **kw)
                    res["random"].append((a["ret_pct"], a["dd_peak"]))
                    res["true"].append((b["ret_pct"], b["dd_peak"]))
                r, t_ = np.array(res["random"]), np.array(res["true"])
                print(
                    f"  {span:22s} {label:11s} random {np.median(r[:, 0]):+6.1f}% / {np.median(r[:, 1]):4.1f}%   "
                    f"true order on the eleven days {np.median(t_[:, 0]):+6.1f}% / {np.median(t_[:, 1]):4.1f}% "
                    f"(drawdown 5% to 95%: {np.percentile(t_[:, 1], 5):.1f} to {np.percentile(t_[:, 1], 95):.1f}; random "
                    f"{np.percentile(r[:, 1], 5):.1f} to {np.percentile(r[:, 1], 95):.1f})"
                )
                report[f"span|{span}|{label}"] = {
                    "random": [float(np.median(r[:, 0])), float(np.median(r[:, 1]))],
                    "true": [float(np.median(t_[:, 0])), float(np.median(t_[:, 1]))],
                }
    OUT.write_text(json.dumps(report, indent=1, default=float))


if __name__ == "__main__":
    main()
