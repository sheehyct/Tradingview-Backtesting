"""Review rebuild: every other number quoted in SPIKE_FADE_REVIEW_ANSWER.md, one section each.

    uv run python -m analysis.momentum.review.rb_extra            # all sections
    uv run python -m analysis.momentum.review.rb_extra late sizes # some

tables    my alerts against the project's event tables, one by one (read after my own numbers existed)
live      claim 8: each live touch timed against the trade tape, and live results against the replay
late      claim 6: why a late fill hurts only the trades the slots take
trace     claim 9: 2025-10-10 trade by trade under the true first-touch order
sizes     claim 9: the loss switch at other sizes, liquidation days at higher costs, the pooled average
watch     claim 9: a loss switch that reads every alert, taken or skipped (a variant)
baseline  drops against buying the same coins at any minute, and drops split by prior lows
"""

from __future__ import annotations

import json
import sys

import numpy as np
import pandas as pd

from analysis.momentum.review import rb_account as ra
from analysis.momentum.review import rb_core as rc
from analysis.momentum.review import rb_first_touch as ft
from analysis.momentum.review import rb_live_match as lm

RESULTS = rc.REPO / "analysis" / "momentum" / "results"
OUT = RESULTS / "review_extra_checks.json"
DETAIL = RESULTS / "review_claim8_touch_detail.json"
EVENTS = rc.REPO / "analysis" / "momentum" / "data" / "spike_fade" / "events"
DRAWS = 60
THREE = [s for s in rc.SPANS if s != "Jul 2025 to Dec 2026"]


def clock(t: int, fmt: str = "%H:%M:%S") -> str:
    return pd.to_datetime(t, unit="ms").strftime(fmt)


def drops(table: str, span: str):
    """Drops of one span: frame, worst marks at the line, worst marks filled at the minute close."""
    ev, lo, hi, _ = rc.cached(table)
    m = rc.span_mask(ev, span) & (ev["side"] == "down").to_numpy()
    e = ev[m].reset_index(drop=True)
    w = ra.worst_marks(True, e["entry"].to_numpy(), lo[m], hi[m])
    wl = ra.worst_marks(True, e["c0"].to_numpy(), lo[m], hi[m])
    return e, w, wl


def true_rank(e: pd.DataFrame, f: pd.DataFrame) -> np.ndarray:
    """Minutes from the alert minute's open to the first print; NaN where there is no tape."""
    j = e.merge(f[["symbol", "k", "print_ms"]], on=["symbol", "k"], how="left")
    return ((j["print_ms"] - j["t"]) / rc.MIN).to_numpy()


# ---------------------------------------------------------------------------------------------------


def tables(out: dict) -> None:
    print(
        "\n== tables: alert by alert against the project's own event tables (34 coins, scored days)"
    )
    syms = [c + "USDT" for c in rc.COINS]
    files = {
        "Jul 2024 to May 2025": "scalp_binance_2024_25.parquet",
        "Jul 2025 to May 2026": "scalp_binance_2025_26.parquet",
        "Jun to Dec 2026": "scalp_binance.parquet",
    }
    for span, file in files.items():
        table, a, b = rc.SPANS[span]
        th = pd.read_parquet(
            EVENTS / file, columns=["symbol", "side", "k", "t_trig", "line", "ret_a_10", "ret_b_10"]
        )
        th = th[th["symbol"].isin(syms)]
        th["day"] = pd.to_datetime(th["t_trig"], unit="ms").dt.strftime("%Y-%m-%d")
        th = th[(th["day"] >= a) & (th["day"] <= b)]
        ev = rc.cached(table)[0]
        my = ev[(ev["day"] >= a) & (ev["day"] <= b)]
        j = th.merge(my, on=["symbol", "side", "k"], how="outer", indicator=True)
        both = j[j["_merge"] == "both"]
        only_mine = j[j["_merge"] == "right_only"]
        row = {
            "theirs": len(th),
            "mine": len(my),
            "both": len(both),
            "only_theirs": int((j["_merge"] == "left_only").sum()),
            "only_mine": [(r.symbol, clock(r.k, "%Y-%m-%d %H:%M")) for r in only_mine.itertuples()],
            "same_minute_pct": float((both["t_trig"] == both["t"]).mean() * 100),
            "result_max_diff": float(
                (both["ret_a_10"] * 100 - rc.COST - both["ret10"]).abs().max()
            ),
            "late_max_diff": float((both["ret_b_10"] * 100 - rc.COST - both["late"]).abs().max()),
        }
        out["tables|" + span] = row
        print(
            f"  {span}: theirs {row['theirs']}, mine {row['mine']}, in both {row['both']}, only theirs "
            f"{row['only_theirs']}, only mine {len(row['only_mine'])} {row['only_mine']} | same alert minute "
            f"{row['same_minute_pct']:.2f}% | result max diff {row['result_max_diff']:.1e} points"
        )


# ---------------------------------------------------------------------------------------------------


def live(out: dict) -> None:
    print("\n== live: Sandbox 5 touches and trades against the tape and the replay")
    log = lm.read_log()
    touch, lines, fill = log["touch"], log["lines"], log["fill"]
    touch = touch.assign(side=touch["side"].map({"buy": "down", "sell": "up"}), symbol=touch["s"])
    first_bar, have_to = int(lines["k"].min()), lm.archive_end()
    rep = lm.replay(lm.day_of(first_bar), lm.day_of(have_to - 1))
    rep = rep[(rep["k"] >= first_bar) & (rep["k"] < have_to)]
    seen = touch[touch["k"] < have_to]
    key = ["k", "symbol", "side"]
    m = seen.merge(rep, on=key, how="outer", suffixes=("_live", "_rep"), indicator="status")

    # 1. each touch against the tape
    tapes = {}
    rows = []
    for r in m.itertuples():
        day = lm.day_of(r.k)
        if (r.symbol, day) not in tapes:
            tapes[(r.symbol, day)] = pd.read_parquet(ft.TRADES / r.symbol / f"{day}.parquet")
        tr = tapes[(r.symbol, day)]
        w = tr[(tr["t"] >= r.k) & (tr["t"] < r.k + rc.BAR * rc.MIN)]
        line = r.line_live if np.isnan(r.line_rep) else r.line_rep
        down = r.side == "down"
        hit = w[w["p"] <= line] if down else w[w["p"] >= line]
        row = {
            "bar": clock(r.k, "%Y-%m-%d %H:%M"),
            "symbol": r.symbol,
            "side": r.side,
            "status": r.status,
        }
        if len(hit):
            first = int(hit["t"].iloc[0])
            # stand-in for the middle of the book: last trade that hit the bid, last that lifted the ask
            mid = (w["p"].where(w["m"]).ffill() + w["p"].where(~w["m"]).ffill()) / 2
            mh = w[mid <= line] if down else w[mid >= line]
            mid_first = int(mh["t"].iloc[0]) if len(mh) else None
            extreme = hit["p"].min() if down else hit["p"].max()
            row.update(
                first_print=clock(first),
                prints_beyond=len(hit),
                secs_with_print_beyond=int(hit["t"].floordiv(1000).nunique()),
                depth_pct=abs(extreme / line - 1) * 100,
                mid_after_print_s=(mid_first - first) / 1000 if mid_first else None,
            )
            if not np.isnan(r.t_live):
                row["live_after_print_s"] = (r.t_live - first) / 1000
                if mid_first:
                    row["live_after_mid_s"] = (r.t_live - mid_first) / 1000
        if r.status == "right_only":
            row["replay_result"] = r.ret10
        rows.append(row)
    d = pd.DataFrame(rows)
    DETAIL.write_text(d.to_json(orient="records", indent=1))
    b = d[d["status"] == "both"]
    ro = d[d["status"] == "right_only"]
    ro_down = ro[ro["side"] == "down"]
    timing = {
        "window_end": clock(have_to - rc.MIN, "%Y-%m-%d %H:%M"),
        "live_touches_logged": len(touch),
        "live_touches_in_window": len(seen),
        "live_buys_in_window": int((seen["side"] == "down").sum()),
        "replay_alerts": len(rep),
        "replay_drops": int((rep["side"] == "down").sum()),
        "matched": len(b),
        "live_only": int((d["status"] == "left_only").sum()),
        "replay_only": len(ro),
        "replay_only_drops": len(ro_down),
        "after_print_s": [float(b["live_after_print_s"].quantile(q)) for q in (0.5, 0.9, 1.0)],
        "after_mid_s": [float(b["live_after_mid_s"].quantile(q)) for q in (0.5, 0.9)],
        "replay_only_result_mean": float(ro_down["replay_result"].mean()),
    }
    out["live|timing"] = timing
    print(
        f"  window to {timing['window_end']}: {timing['live_touches_in_window']} of {timing['live_touches_logged']} "
        f"logged touches, {timing['replay_alerts']} replay alerts ({timing['replay_drops']} drops), matched "
        f"{timing['matched']}, live only {timing['live_only']}, replay only {timing['replay_only']}"
    )
    print(
        "  live touch after the first print through the line, s: median {:.2f}, 90th {:.2f}, max {:.1f}".format(
            *timing["after_print_s"]
        )
        + " | after the mid stand-in crossed: median {:.2f}, 90th {:.2f}".format(
            *timing["after_mid_s"]
        )
    )
    print("  replay alerts with no live touch:")
    for r in ro.itertuples():
        print(
            f"    {r.bar} {r.symbol:13s} {r.side:4s} first print {r.first_print}, {r.prints_beyond} prints in "
            f"{r.secs_with_print_beyond} s, {r.depth_pct:.3f}% deep, replay result {r.replay_result:+.2f}%"
        )

    # 2. live round trips against the replay's result for the same alert
    trips = []
    for sym, g in fill.sort_values("time").groupby("coin"):
        ent = None
        for f in g.itertuples():
            if not f.reduce_only:
                ent = f
            elif ent is not None:
                sign = 1 if ent.side == "buy" else -1
                trips.append(
                    {
                        "symbol": sym,
                        "k": int(ent.client_order_id.split("-")[1]),
                        "side": {"b": "down", "s": "up"}[ent.client_order_id[-1]],
                        "entry_time": ent.time,
                        "entry_px": ent.price,
                        "live_gross": sign * (f.price / ent.price - 1) * 100,
                        "fee_pct": (ent.fee + f.fee) / ent.notional * 100,
                    }
                )
                ent = None
    trips = pd.DataFrame(trips)
    tt = touch[key + ["t"]].rename(columns={"t": "t_touch"})
    j = trips.merge(rep, on=key).merge(tt, on=key)
    j["rep_gross"] = j["ret10"] + rc.COST
    better = np.where(
        j["side"] == "down", -(j["entry_px"] / j["line"] - 1), j["entry_px"] / j["line"] - 1
    )
    j["fill_vs_line"] = better * 100  # + = better than the line
    j["delay_s"] = (j["entry_time"] - j["t_touch"]) / 1000
    for side, name in (("down", "buys"), ("up", "shorts")):
        s = j[j["side"] == side]
        diff = s["live_gross"] - s["rep_gross"]
        row = {
            "n": len(s),
            "quarter_hours": int(s["k"].nunique()),
            "live_before_fees": float(s["live_gross"].mean()),
            "replay_before_costs": float(s["rep_gross"].mean()),
            "diff_mean": float(diff.mean()),
            "diff_median": float(diff.median()),
            "corr": float(np.corrcoef(s["live_gross"], s["rep_gross"])[0, 1])
            if len(s) > 2
            else None,
            "fill_vs_line_mean": float(s["fill_vs_line"].mean()),
            "fill_vs_line_median": float(s["fill_vs_line"].median()),
            "delay_median_s": float(s["delay_s"].median()),
            "replay_after_costs": float(s["ret10"].mean()),
        }
        out["live|" + name] = row
        print(
            f"  {name}: {row['n']} matched in {row['quarter_hours']} quarter-hours | live before fees "
            f"{row['live_before_fees']:+.3f}% | replay before costs {row['replay_before_costs']:+.3f}% | live less "
            f"replay {row['diff_mean']:+.3f} (median {row['diff_median']:+.3f}) | fill against the line "
            f"{row['fill_vs_line_mean']:+.3f}% (median {row['fill_vs_line_median']:+.3f}%) | order delay median "
            f"{row['delay_median_s']:.2f} s"
        )
    out["live|fee_pct_round_trip"] = float(trips["fee_pct"].median())
    close = log["close"]
    out["live|closes"] = {
        c: close[c].value_counts().to_dict() for c in ("status", "attempt") if c in close
    }
    print(
        f"  sandbox fee a round trip {out['live|fee_pct_round_trip']:.3f}% | closes {out['live|closes']}"
    )


# ---------------------------------------------------------------------------------------------------


def late(out: dict) -> None:
    print("\n== late: filled at the line against filled at the close of the alert minute")
    bins = [0, 0.05, 0.1, 0.25, 0.5, 1, 100]
    for span in THREE:
        e, w, wl = drops(rc.SPANS[span][0], span)
        t, sym = e["t"].to_numpy(), e["symbol"].to_numpy()
        r, lt = e["ret10"].to_numpy(), e["late"].to_numpy()
        depth = ((e["line"] - e["low0"]) / e["line"] * 100).to_numpy()
        alone = (e.groupby("t")["t"].transform("size") == 1).to_numpy()
        gap = (
            e["entry"] / e["c0"] - 1
        ).to_numpy() * 100  # + = the alert minute closed below the line
        a = ra.many(DRAWS, t=t, symbol=sym, ret=r, worst=w, compound=True)
        b = ra.many(DRAWS, t=t, symbol=sym, ret=lt, worst=wl, compound=True, first_path_minute=1)
        p = np.zeros(len(e))  # the chance each drop is taken, over the random orders
        for run in a["runs"]:
            p[run["taken"]] += 1
        p /= DRAWS

        def avg(x, wt):
            return float((x * wt).sum() / wt.sum())

        row = {
            "account_line": [a["ret_pct"], a["dd_peak"]],
            "account_late": [b["ret_pct"], b["dd_peak"]],
            "every_drop": {"line": float(r.mean()), "late": float(lt.mean())},
        }
        print(
            f"  {span}: account at the line {a['ret_pct']:+.1f}% / {a['dd_peak']:.1f}%, late {b['ret_pct']:+.1f}% / "
            f"{b['dd_peak']:.1f}% | every drop: line {r.mean():+.3f}, late {lt.mean():+.3f}"
        )
        for name, wt in (("taken", p), ("skipped", 1 - p)):
            row[name] = {
                "n": float(wt.sum()),
                "line": avg(r, wt),
                "late": avg(lt, wt),
                "late_less_line": avg(lt - r, wt),
                "alone_in_minute_pct": avg(alone * 1.0, wt) * 100,
                "closed_back_above_line_pct": avg((gap < 0) * 1.0, wt) * 100,
                "minute_close_below_line_pct": avg(gap, wt),
                "under_0p1_deep_pct": avg((depth < 0.1) * 1.0, wt) * 100,
            }
            x = row[name]
            print(
                f"    {name:7s} {x['n']:5.0f}: line {x['line']:+.3f}, late {x['late']:+.3f} (late less line "
                f"{x['late_less_line']:+.3f}) | alone in its minute {x['alone_in_minute_pct']:.0f}% | minute closed back "
                f"above the line {x['closed_back_above_line_pct']:.0f}% | under 0.1% deep {x['under_0p1_deep_pct']:.0f}%"
            )
        e["bucket"] = pd.cut(depth, bins, right=False)
        g = e.groupby("bucket", observed=True).agg(
            n=("ret10", "size"), line=("ret10", "mean"), late=("late", "mean")
        )
        g["share_pct"] = g["n"] / len(e) * 100
        row["by_depth"] = {str(k): v for k, v in g.round(3).to_dict("index").items()}
        print("    by how far the alert minute went through the line, % of price:")
        for k, v in g.iterrows():
            print(
                f"      {str(k):13s} {int(v['n']):5d} ({v['share_pct']:4.1f}%)  line {v['line']:+.3f}  late {v['late']:+.3f}"
            )
        out["late|" + span] = row


# ---------------------------------------------------------------------------------------------------


def trace(out: dict) -> None:
    print("\n== trace: 2025-10-10 under the true first-touch order")
    day = "2025-10-10"
    f = pd.read_parquet(ft.OUT)
    inside = int(((f["print_ms"] >= f["t"]) & (f["print_ms"] < f["t"] + rc.MIN)).sum())
    no_mid = int((f["mid_ms"] < 0).sum())
    print(
        f"  first print inside the replay's alert minute: {inside} of {len(f)}; no mid touch in the bar: {no_mid}"
    )
    ev, lo, hi, _ = rc.cached("second")
    m = ((ev["side"] == "down") & (ev["day"] == day)).to_numpy()
    e = ev[m].reset_index(drop=True)
    w = ra.worst_marks(True, e["entry"].to_numpy(), lo[m], hi[m])
    j = e.merge(f[["symbol", "k", "print_ms", "mid_ms", "ret_1s"]], on=["symbol", "k"])
    assert (j["symbol"].to_numpy() == e["symbol"].to_numpy()).all()
    kw = dict(
        t=e["t"].to_numpy(), symbol=e["symbol"].to_numpy(), ret=e["ret10"].to_numpy(), worst=w
    )
    true = j["print_ms"].to_numpy().astype(float)
    row = {"prints_inside_alert_minute": [inside, len(f)], "no_mid_touch": no_mid}
    for name, loss in (("no switch", None), ("loss switch", 3.0)):
        x = ra.simulate(rank=true, loss=loss, **kw)
        tk = j.iloc[x["taken"]]
        row[name] = {
            "trades": x["n"],
            "pnl": x["ret_pct"] * 100,
            "skipped_full": x["skipped_full"],
            "skipped_pause": x["skipped_pause"],
            "taken": [
                (clock(r.print_ms), r.symbol[:-4], round(r.ret10, 1)) for r in tk.itertuples()
            ],
        }
        print(
            f"  true order, {name}: {x['n']} trades, ${x['ret_pct'] * 100:+.0f}, skipped slots full "
            f"{x['skipped_full']}, skipped paused {x['skipped_pause']}"
        )
        print("    " + " | ".join(f"{a} {b} {c:+.1f}" for a, b, c in row[name]["taken"]))
    # random orders: how often does a trade close 3% down before the collapse at 21:12?
    cut = rc.ms(day) + (21 * 60 + 10) * rc.MIN
    trip, pnl = [], []
    for s in range(400):
        x = ra.simulate(seed=s, loss=3.0, **kw)
        tk = j.iloc[x["taken"]]
        trip.append(bool((tk[tk["t"] < cut]["ret10"] <= -3).any()))
        pnl.append(x["ret_pct"] * 100)
    trip, pnl = np.array(trip), np.array(pnl)
    row["random_switch"] = {
        "trips_before_2110_pct": float(trip.mean() * 100),
        "pnl_when_tripped": float(np.median(pnl[trip])),
        "pnl_when_not": float(np.median(pnl[~trip])),
        "pnl_median": float(np.median(pnl)),
    }
    x = row["random_switch"]
    print(
        f"  random orders with the loss switch: {x['trips_before_2110_pct']:.0f}% have a trade closing 3% down before "
        f"21:10 (day ${x['pnl_when_tripped']:+.0f}); the rest do not (day ${x['pnl_when_not']:+.0f})"
    )
    a, b = rc.ms(day) + (20 * 60 + 40) * rc.MIN, rc.ms(day) + (21 * 60 + 16) * rc.MIN
    wave = j[(j["t"] >= a) & (j["t"] < b)].sort_values("print_ms")
    row["wave"] = [(clock(r.print_ms), r.symbol[:-4], round(r.ret10, 1)) for r in wave.itertuples()]
    print("  every drop 20:40 to 21:16 UTC in true order (time, coin, result %):")
    print("    " + " | ".join(f"{a} {b} {c:+.1f}" for a, b, c in row["wave"]))
    # the tape: what a live-like program takes, in mid-touch order
    g = f[(f["day"] == day) & (f["mid_ms"] >= 0)].sort_values("mid_ms")
    open_, tk = [], []
    for r in g.itertuples():
        open_ = [(ex, s) for ex, s in open_ if ex > r.mid_ms]
        if len(open_) >= 3 or any(s == r.symbol for _, s in open_):
            continue
        open_.append((r.mid_ms + 1000 + ft.HOLD_MS, r.symbol))
        tk.append(r)
    row["tape"] = [
        (clock(r.mid_ms), r.symbol[:-4], round(r.ret_1s, 2), round(r.ret10, 2)) for r in tk
    ]
    print(
        "  on the tape (mid touch + 1 s, ask in, bid out): time, coin, tape result % (bar replay result %)"
    )
    print("    " + " | ".join(f"{a} {b} {c:+.2f} ({d:+.2f})" for a, b, c, d in row["tape"]))
    out["trace|" + day] = row


# ---------------------------------------------------------------------------------------------------


def sizes(out: dict) -> None:
    print(
        "\n== sizes: true first-print order on the eleven days, random elsewhere (middle of 40 orders)"
    )
    f = pd.read_parquet(ft.OUT)
    pooled = {"random": [[] for _ in range(40)], "true": [[] for _ in range(40)]}
    for span in ("Jul 2024 to May 2025", "Jul 2025 to Dec 2026"):
        e, w, _ = drops(rc.SPANS[span][0], span)
        tr = true_rank(e, f)
        crash = e["day"].isin(ft.CRASH).to_numpy()
        t, sym, r = e["t"].to_numpy(), e["symbol"].to_numpy(), e["ret10"].to_numpy()
        ranks = []
        for s in range(40):
            rnd = np.random.default_rng(s).random(len(e))
            ranks.append((rnd, np.where(np.isnan(tr), rnd, tr)))
        row = {}
        for loss in (None, 2.0, 2.5, 3.0, 4.0, 5.0):
            res = {"random": [], "true": []}
            for s, (rnd, tru) in enumerate(ranks):
                for name, rank in (("random", rnd), ("true", tru)):
                    x = ra.simulate(
                        t=t, symbol=sym, ret=r, worst=w, rank=rank, compound=True, loss=loss
                    )
                    res[name].append((x["ret_pct"], x["dd_peak"]))
                    if loss is None:
                        pooled[name][s].append(r[x["taken"]])
            label = "none" if loss is None else f"{loss}%"
            row[label] = {k: [float(v) for v in np.median(np.array(a), 0)] for k, a in res.items()}
            row[label]["true_dd_5_95"] = [
                float(np.percentile(np.array(res["true"])[:, 1], q)) for q in (5, 95)
            ]
            row[label]["random_dd_5_95"] = [
                float(np.percentile(np.array(res["random"])[:, 1], q)) for q in (5, 95)
            ]
        out["switch_size|" + span] = row
        print(f"  {span}, loss switch size: return / drawdown")
        for label, v in row.items():
            print(
                f"    {label:5s} random {v['random'][0]:+5.1f}% / {v['random'][1]:4.1f}% (drawdown 5% to 95%: "
                f"{v['random_dd_5_95'][0]:.1f} to {v['random_dd_5_95'][1]:.1f})   true {v['true'][0]:+5.1f}% / "
                f"{v['true'][1]:4.1f}% ({v['true_dd_5_95'][0]:.1f} to {v['true_dd_5_95'][1]:.1f})"
            )
        # the eleven days at a higher flat cost, no switch, true order
        row = {}
        for cost in (rc.COST, 0.5, 1.0, 2.0):
            more = np.where(crash, cost - rc.COST, 0.0)
            res = []
            for _, tru in ranks:
                x = ra.simulate(
                    t=t, symbol=sym, ret=r - more, worst=w - more[:, None], rank=tru, compound=True
                )
                res.append((x["ret_pct"], x["dd_peak"], int(crash[x["taken"]].sum())))
            row[f"{cost}%"] = [float(v) for v in np.median(np.array(res), 0)]
        out["crash_cost|" + span] = row
        print(
            "    the eleven days at a higher round-trip cost: "
            + " | ".join(
                f"{k}: {v[0]:+.1f}% / {v[1]:.1f}% ({v[2]:.0f} trades)" for k, v in row.items()
            )
        )
    row = {k: float(np.median([np.concatenate(x).mean() for x in v])) for k, v in pooled.items()}
    row["trades"] = float(np.median([len(np.concatenate(x)) for x in pooled["true"]]))
    out["pooled_three_slots"] = row
    print(
        f"  all three periods, three slots, no switch, average trade: random order {row['random']:+.3f}%, true "
        f"order on the eleven days {row['true']:+.3f}% ({row['trades']:.0f} trades)"
    )


def watch(out: dict) -> None:
    print(
        "\n== watch: a 3% / 24 h switch that reads every alert's result, taken or skipped (a variant, run once,"
        " not tuned)"
    )
    f = pd.read_parquet(ft.OUT)
    for span in rc.SPANS:
        e, w, _ = drops(rc.SPANS[span][0], span)
        tr = true_rank(e, f)
        t, sym, r = e["t"].to_numpy(), e["symbol"].to_numpy(), e["ret10"].to_numpy()
        res = {"random": [], "true": []}
        for s in range(40):
            rnd = np.random.default_rng(s).random(len(e))
            for name, rank in (("random", rnd), ("true", np.where(np.isnan(tr), rnd, tr))):
                x = ra.simulate(
                    t=t,
                    symbol=sym,
                    ret=r,
                    worst=w,
                    rank=rank,
                    compound=True,
                    loss=3.0,
                    watch_all=True,
                )
                res[name].append((x["ret_pct"], x["dd_peak"], x["n"], x["avg"], x["skipped_pause"]))
        row = {k: [float(v) for v in np.median(np.array(a), 0)] for k, a in res.items()}
        row["drops_down_3pct"] = int((r <= -3).sum())
        row["days_with_one"] = int(e[r <= -3]["day"].nunique())
        row["days"] = int(e["day"].nunique())
        out["watch_all|" + span] = row
        print(
            f"  {span}: random {row['random'][0]:+.1f}% / {row['random'][1]:.1f}% | true order on the eleven days "
            f"{row['true'][0]:+.1f}% / {row['true'][1]:.1f}%, {row['true'][2]:.0f} trades averaging "
            f"{row['true'][3]:+.3f}%, {row['true'][4]:.0f} alerts skipped while off | drops closing 3% down: "
            f"{row['drops_down_3pct']} on {row['days_with_one']} of {row['days']} days with a drop"
        )


# ---------------------------------------------------------------------------------------------------


def _levels(table: str) -> pd.DataFrame:
    """Drops of a table with: the coin's mean 10-minute move that day, and prior day, week, month lows."""
    folders, d0, d1, _ = rc.TABLES[table]
    t0, t1 = rc.ms(d0), rc.ms(d1) + rc.DAY
    ev = rc.cached(table)[0]
    e = ev[ev["side"] == "down"].copy()
    base, lv = [], []
    for coin in rc.COINS:
        df = rc.load_symbol(coin + "USDT", folders)
        if df.empty:
            continue
        g = rc.to_grid(df, t0, t1)
        c = g["c"]
        nd = len(c) // 1440
        fwd = np.full(len(c), np.nan)
        fwd[:-10] = c[10:] / c[:-10] - 1
        with np.errstate(all="ignore"):
            dmean = np.nanmean(fwd[: nd * 1440].reshape(nd, 1440), axis=1) * 100
            dlow = np.nanmin(g["l"][: nd * 1440].reshape(nd, 1440), axis=1)
        full = ~np.isnan(c[: nd * 1440].reshape(nd, 1440)).any(axis=1)
        d = pd.DataFrame({"date": pd.to_datetime(t0 + np.arange(nd) * rc.DAY, unit="ms")})
        d["low"] = np.where(full, dlow, np.nan)
        d["pdl"] = d["low"].shift(1)
        d["wk"], d["mo"] = d["date"].dt.to_period("W-SUN"), d["date"].dt.to_period("M")
        wa = d.groupby("wk")["low"].agg(["min", "count"])
        ma = d.groupby("mo")["low"].agg(["min", "count"])
        wl = wa["min"].where(wa["count"] == 7)  # whole weeks and months only
        ml = ma["min"].where(ma["count"] == ma.index.days_in_month)
        d["pwl"], d["pml"] = (d["wk"] - 1).map(wl).to_numpy(), (d["mo"] - 1).map(ml).to_numpy()
        ce = e[e["symbol"] == coin + "USDT"]
        di = ((ce["t"] - t0) // rc.DAY).to_numpy()
        base.append(pd.Series(dmean[di], index=ce.index))
        lv.append(
            pd.DataFrame({k: d[k].to_numpy()[di] for k in ("pdl", "pwl", "pml")}, index=ce.index)
        )
    e["rand"] = pd.concat(base) - rc.COST
    return e.join(pd.concat(lv))


def baseline(out: dict) -> None:
    import warnings

    warnings.simplefilter("ignore")
    frames = {t: _levels(t) for t in ("first", "second")}
    print(
        "\n== baseline: the same coins on the same days, bought at every minute instead (10 minutes, after 0.045%)"
    )
    for span in THREE:
        tb, a, b = rc.SPANS[span]
        s = frames[tb]
        s = s[(s["day"] >= a) & (s["day"] <= b)]
        diff = (s["ret10"] - s["rand"]).to_numpy()
        lo5, hi95 = rc.day_bootstrap(diff, s["day"].to_numpy())
        out["random|" + span] = {
            "drops": float(s["ret10"].mean()),
            "any_minute": float(s["rand"].mean()),
            "diff": float(diff.mean()),
            "diff_5_95": [lo5, hi95],
        }
        print(
            f"  {span}: drops {s['ret10'].mean():+.3f}% | any minute {s['rand'].mean():+.3f}% | drops less any "
            f"minute {diff.mean():+.3f} ({lo5:+.3f} to {hi95:+.3f})"
        )
    print(
        "\n== levels: drops by where the line sits against the prior low, in normal 15-minute ranges:\n"
        "   short (more than 1 above), at (within 1), past (more than 1 below): count, average % after costs"
    )
    for span in THREE:
        tb, a, b = rc.SPANS[span]
        s = frames[tb]
        s = s[(s["day"] >= a) & (s["day"] <= b)]
        cuts = [(span, s)]
        if "2025 to May 2026" in span:
            cuts.append((span + " without 2025-10-10", s[s["day"] != "2025-10-10"]))
        for label, ss in cuts:
            print(f"  {label} (all {len(ss)} {ss['ret10'].mean():+.3f})")
            for lvl, name in (("pdl", "day"), ("pwl", "week"), ("pml", "month")):
                dist = (ss["line"] - ss[lvl]) / ss["line"] * 100 / ss["ntr"]
                cells = {}
                for nm, mask in (("short", dist > 1), ("at", dist.abs() <= 1), ("past", dist < -1)):
                    v, dd = ss["ret10"][mask].to_numpy(), ss["day"][mask].to_numpy()
                    lo5, hi95 = rc.day_bootstrap(v, dd) if mask.sum() > 30 else (np.nan, np.nan)
                    cells[nm] = {
                        "n": int(mask.sum()),
                        "avg": float(v.mean()),
                        "lo": lo5,
                        "hi": hi95,
                    }
                out[f"levels|{label}|{name}"] = cells
                print(
                    f"     prior {name:5s} low: "
                    + " | ".join(
                        f"{nm} {c['n']} {c['avg']:+.2f} ({c['lo']:+.2f} to {c['hi']:+.2f})"
                        for nm, c in cells.items()
                    )
                )


SECTIONS = {
    "tables": tables,
    "live": live,
    "late": late,
    "trace": trace,
    "sizes": sizes,
    "watch": watch,
    "baseline": baseline,
}


def main() -> None:
    pd.set_option("display.width", 250)
    out = json.loads(OUT.read_text()) if OUT.exists() else {}
    for name in sys.argv[1:] or list(SECTIONS):
        SECTIONS[name](out)
    OUT.write_text(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    main()
