"""Review rebuild, claim 5: does anything use later information?

The test the packet asks for, run on the PROJECT'S code (spike_fade_study.detect, spike_fade_scalp.
scalp_outcomes, spike_fade_switch.play) and on mine: pick a moment, change every price from that moment
on, run again, and compare everything that happened before it.

    uv run python -m analysis.momentum.review.rb_lookahead
"""

from __future__ import annotations

import json

import numpy as np
import pandas as pd

from analysis.momentum import spike_fade_scalp as sc
from analysis.momentum import spike_fade_study as ss
from analysis.momentum import spike_fade_switch as sw
from analysis.momentum.review import rb_account as ra
from analysis.momentum.review import rb_core as rc

OUT = rc.REPO / "analysis" / "momentum" / "results" / "review_claim5_lookahead.json"
COINS = ("ETH", "WLD", "DOGE", "SOL", "1000PEPE", "TRX")
IDENTITY = ["side", "k", "t_trig", "prev_c", "ntr", "th", "line", "gapped_open", "entry_b"]


def daily(m1: pd.DataFrame) -> pd.DataFrame:
    d = m1.assign(day=m1["t"] - m1["t"] % rc.DAY).groupby("day")
    return pd.DataFrame(
        {"t": d["t"].first() - d["t"].first() % rc.DAY, "h": d["h"].max(), "l": d["l"].min()}
    ).reset_index(drop=True)


def scramble(m1: pd.DataFrame, cut: int, rng: np.random.Generator) -> pd.DataFrame:
    """Every bar from `cut` on gets its own random level: nothing after the moment is left as it was."""
    out = m1.copy()
    late = (out["t"] >= cut).to_numpy()
    f = rng.uniform(0.5, 1.5, late.sum())
    for col in "ohlc":
        v = out[col].to_numpy(dtype=float).copy()
        v[late] = v[late] * f
        out[col] = v
    return out


def theirs(m1: pd.DataFrame, coin: str) -> pd.DataFrame:
    ev = ss.detect(m1, ss.MIN, daily(m1), coin)
    return (
        ev.join(sc.scalp_outcomes(m1, ev, 1)).sort_values(["t_trig", "side"]).reset_index(drop=True)
    )


def mine(m1: pd.DataFrame, coin: str, t0: int, t1: int) -> pd.DataFrame:
    f, _ = rc.coin_alerts(coin + "USDT", rc.to_grid(m1, t0, t1), t0)
    return f.sort_values(["t", "side"]).reset_index(drop=True)


def same(a: pd.DataFrame, b: pd.DataFrame, cols: list[str]) -> bool:
    if len(a) != len(b):
        return False
    x, y = a[cols].reset_index(drop=True), b[cols].reset_index(drop=True)
    return bool(((x == y) | (x.isna() & y.isna())).all().all())


def detection() -> dict:
    folders, d0, d1, _ = rc.TABLES["first"]
    t0, t1 = rc.ms(d0), rc.ms(d1) + rc.DAY
    rng = np.random.default_rng(57)
    rep = {
        "cases": 0,
        "theirs_alerts_before": 0,
        "theirs_identity_same": 0,
        "theirs_result_same": 0,
        "theirs_all_columns_same": 0,
        "theirs_after_changed": 0,
        "mine_same": 0,
        "changed_columns": {},
    }
    for coin in COINS:
        m1 = rc.load_symbol(coin + "USDT", folders)
        base_t, base_m = theirs(m1, coin), mine(m1, coin, t0, t1)
        for _ in range(3):
            # a moment inside a 15-minute bar, so a bar is cut in half
            cut = int(rng.integers(t0 + 60 * rc.DAY, t1 - 30 * rc.DAY) // rc.MIN * rc.MIN)
            m1p = scramble(m1, cut, rng)
            pert_t, pert_m = theirs(m1p, coin), mine(m1p, coin, t0, t1)
            rep["cases"] += 1
            a, b = base_t[base_t["t_trig"] < cut], pert_t[pert_t["t_trig"] < cut]
            rep["theirs_alerts_before"] += len(a)
            rep["theirs_identity_same"] += int(same(a, b, IDENTITY))
            done = cut - 11 * rc.MIN  # the 10-minute result is complete before the moment
            a10, b10 = a[a["t_trig"] < done], b[b["t_trig"] < done]
            rep["theirs_result_same"] += int(
                same(a10, b10, IDENTITY + ["ret_a_10", "ret_b_10", "mae_a_10"])
            )
            # every column, for alerts whose longest look-ahead window (4 hours, and the 15-minute bar) is over
            old = cut - 4 * 3_600_000 - 30 * rc.MIN
            ao, bo = a[a["t_trig"] < old], b[b["t_trig"] < old]
            num = [c for c in ao.columns if c != "coin"]
            ok = same(ao, bo, num)
            rep["theirs_all_columns_same"] += int(ok)
            if not ok and len(ao) == len(bo):
                for c in num:
                    if not same(ao, bo, [c]):
                        rep["changed_columns"][c] = rep["changed_columns"].get(c, 0) + 1
            # the test has teeth: alerts after the moment are different
            rep["theirs_after_changed"] += int(
                not same(base_t[base_t["t_trig"] >= cut], pert_t[pert_t["t_trig"] >= cut], IDENTITY)
            )
            am, bm = base_m[base_m["t"] < cut], pert_m[pert_m["t"] < cut]
            rep["mine_same"] += int(same(am, bm, ["side", "k", "t", "line", "entry", "ntr"]))
    return rep


def account() -> dict:
    """The project's account (play) and mine: change every mark from a minute on, compare what came before."""
    rep = {"cases": 0, "theirs_same": 0, "theirs_trades_before": 0, "mine_same": 0}
    rng = np.random.default_rng(58)
    for period in ("reserve", "seen"):
        sw._D.clear()
        d = sw.load(period)
        buys = d["rules"]["buys only"]
        minute, side, against, mark = d["minute"], d["side"], d["against"], d["mark"]
        for case in range(4):
            order = sw.shuffled(minute, buys, np.random.default_rng(case))
            kw = dict(frac=0.10, loss=(3.0, 24.0)) if case % 2 else dict(frac=0.10)
            cut = int(rng.integers(np.percentile(minute, 20), np.percentile(minute, 80)))
            when = minute[:, None] + np.arange(sw.HOLD + 1)[None, :]
            a2, m2 = against.copy(), mark.copy()
            late = when >= cut
            a2[late] = rng.uniform(0, 0.3, late.sum())
            m2[late] = rng.uniform(-0.3, 0.3, late.sum())
            base = sw.play((minute, side, against, mark), order, int(minute[order[0]]), **kw)["log"]
            pert = sw.play((minute, side, a2, m2), order, int(minute[order[0]]), **kw)["log"]
            # a trade's entry minute is its close minute less the hold; compare every entry before the moment,
            # and every result that closed before it
            eb = sorted((j, n) for j, n, _ in base if n - sw.HOLD < cut)
            ep = sorted((j, n) for j, n, _ in pert if n - sw.HOLD < cut)
            rb = sorted((j, n, r) for j, n, r in base if n < cut)
            rp = sorted((j, n, r) for j, n, r in pert if n < cut)
            rep["cases"] += 1
            rep["theirs_trades_before"] += len(eb)
            rep["theirs_same"] += int(eb == ep and rb == rp)
            # mine, on the same alerts
            t = minute[buys] * rc.MIN
            sym = np.arange(buys.sum())
            rank = np.random.default_rng(case).random(buys.sum())
            loss = 3.0 if case % 2 else None
            w = -against[buys] * 100
            x = ra.simulate(
                t=t,
                symbol=sym,
                ret=mark[buys][:, -1] * 100 - rc.COST,
                worst=w,
                rank=rank,
                compound=True,
                loss=loss,
            )
            y = ra.simulate(
                t=t,
                symbol=sym,
                ret=m2[buys][:, -1] * 100 - rc.COST,
                worst=-a2[buys] * 100,
                rank=rank,
                compound=True,
                loss=loss,
            )
            tx, ty = x["taken"], y["taken"]
            rep["mine_same"] += int(
                np.array_equal(tx[t[tx] < cut * rc.MIN], ty[t[ty] < cut * rc.MIN])
            )
    return rep


def main() -> None:
    det = detection()
    print("lines and alerts:", json.dumps(det))
    acc = account()
    print("account:", json.dumps(acc))
    OUT.write_text(json.dumps({"detection": det, "account": acc}, indent=1))


if __name__ == "__main__":
    main()
