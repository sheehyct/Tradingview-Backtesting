"""Review add-on: the Sandbox 6 and 7 (model arms) logs, read with separate code.

    uv run python -m analysis.momentum.review.rb_model_live

Reads a COPY of the server's log folder (data is not in the repository). Three questions:

1. Is the forecast in the log what the saved model file gives for the logged inputs?
2. Are the logged inputs right? Each is rebuilt here from the public archive's one-minute bars and
   from the list of touches itself, with none of the project's code.
3. What did each alert make, traded or skipped? Entry and exit at the logged book (buy at the ask,
   sell at the bid, out at the other side 10 minutes after the touch), less the owner's fee
   (0.01% a fill). Then: the model's picks against "buy every drop" and against every alert.

Coins alert together, so a "moment" (one 15-minute bar and side) is the count that matters.
"""

from __future__ import annotations

import json
import math
from collections import defaultdict
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

from analysis.momentum.review import rb_core as rc

HERE = Path(__file__).resolve().parents[1]
LOGS = HERE / "data" / "spike_fade" / "sandbox_model_vps_copy"
MODEL = HERE / "data" / "spike_fade" / "model" / "spike_fade_model_20261217"
OUT = HERE / "results" / "review_model_live.json"
MIN, BAR = 60_000, 900_000
FEE = 0.02  # % a round trip, the owner's account
CUT = 0.032  # the arms trade a forecast above this
NY = ZoneInfo("America/New_York")
ARCHIVE_END = "2026-12-22"


def read(arm: str) -> list[dict]:
    rows = []
    for f in sorted((LOGS / arm).glob("log-*.jsonl")):
        with f.open(encoding="utf-8") as fh:
            rows += [json.loads(line) for line in fh]
    return rows


# ------------------------------------------------------------------ inputs, rebuilt


def archive(first_day: str = "2026-10-01") -> dict[str, dict]:
    """Per coin: the minute grid and the 15-minute lines, from the archive only."""
    t0, t1 = rc.ms(first_day), rc.ms(ARCHIVE_END) + rc.DAY
    out = {}
    for coin in rc.COINS:
        df = rc.load_symbol(coin + "USDT", ("2026",), extra=True)
        g = rc.to_grid(df, t0, t1)
        out[coin + "USDT"] = {"g": g, "ln": rc.lines(rc.bars15(g)), "t0": t0}
    return out


def prior_extremes(a: dict, t_ms: int, down: bool) -> dict[str, float]:
    """The prior UTC day, week (Monday start) and month low (down alert) or high (up alert)."""
    g, t0 = a["g"], a["t0"]
    ts = pd.Timestamp(t_ms, unit="ms", tz="UTC")
    day = ts.normalize()
    week = day - pd.Timedelta(days=day.dayofweek)
    month = day.replace(day=1)
    spans = {
        "d": (day - pd.Timedelta(days=1), day),
        "w": (week - pd.Timedelta(days=7), week),
        "m": ((month - pd.Timedelta(days=1)).replace(day=1), month),
    }
    out = {}
    for key, (s, e) in spans.items():
        i0, i1 = (int((x.value // 1_000_000 - t0) // MIN) for x in (s, e))
        if i0 < 0 or i1 > len(g["l"]):
            out[key] = float("nan")
            continue
        part = g["l"][i0:i1] if down else g["h"][i0:i1]
        out[key] = float(np.nanmin(part) if down else np.nanmax(part))
    return out


def state(line: float, level: float, ntr: float, down: bool) -> str:
    if not math.isfinite(level) or level <= 0:
        return "unknown"
    gap = (line / level - 1) * 100 * (-1 if down else 1)
    return "into" if abs(gap) <= ntr else ("through" if gap > 0 else "under")


def rebuilt_inputs(touches: list[dict], arc: dict, ranks: dict) -> list[dict]:
    """My own row for each touch, and where it differs from the logged one."""
    minute = lambda t: t - t % MIN  # noqa: E731
    by_bar = defaultdict(dict)  # (k, side) -> coin -> minute
    mins = {"buy": [], "sell": []}
    for r in touches:  # the tape as the runner had it: every touch, in the order logged
        by_bar[(r["k"], r["side"])].setdefault(r["s"], minute(r["t"]))
    for (_k, side), coins in by_bar.items():
        mins[side] += list(coins.values())
    for side in mins:
        mins[side] = np.sort(np.array(mins[side]))
    out = []
    for r in touches:
        m, side, down = minute(r["t"]), r["side"], r["side"] == "buy"
        other = "sell" if down else "buy"
        lo, hi = m - 60 * MIN, m
        last = {
            w: int(np.searchsorted(v, hi, "left") - np.searchsorted(v, lo, "left"))
            for w, v in mins.items()
        }
        earlier = sum(1 for c, mm in by_bar[(r["k"], side)].items() if c != r["s"] and mm < m)
        a = arc[r["s"]]
        kb = int((r["k"] - a["t0"]) // BAR)
        in_archive = kb < len(a["ln"]["th"])
        th = float(a["ln"]["th"][kb]) if in_archive else float("nan")
        ntr = float(a["ln"]["ntr"][kb]) if in_archive else float("nan")
        ts = pd.Timestamp(r["t"], unit="ms", tz="UTC")
        ny = ts.tz_convert(NY)
        nym = ny.hour * 60 + ny.minute
        ang = ts.hour * 2 * math.pi / 24
        logged_ntr = r["inputs"][2]
        lv = prior_extremes(a, r["t"], down)
        mine_lv = {k: state(r["line"], v, logged_ntr, down) for k, v in lv.items()}
        row = [
            0.0 if down else 1.0,
            th,
            ntr,
            float((r["t"] - r["k"]) // MIN),
            math.log1p(earlier),
            math.log1p(last[side]),
            math.log1p(last[other]),
            float(r["s"] in by_bar.get((r["k"] - BAR, side), {})),
            float(ts.dayofweek >= 5),
            float(9 * 60 + 30 <= nym < 10 * 60 + 30),
            math.sin(ang),
            math.cos(ang),
            float(th > 3 * ntr + 1e-12) if in_archive else float("nan"),
            ranks[r["s"]],
            *(float(mine_lv[k] == s) for k in "dwm" for s in ("into", "under", "through")),
        ]
        diff = [
            i
            for i, (x, y) in enumerate(zip(row, r["inputs"], strict=True))
            if math.isfinite(x) and abs(x - y) > 2e-6
        ]
        out.append({"row": row, "diff": diff, "levels": mine_lv, "in_archive": in_archive})
    return out


# ------------------------------------------------------------------ outcomes


def book_results(log: list[dict], touches: list[dict]) -> list[dict]:
    """Each touch at the logged book: in at the touch, out 10 minutes later, both at market."""
    tops = defaultdict(list)
    for r in log:
        if r["kind"] == "top":
            tops[r["s"]].append((r["ts"], float(r["b"]), float(r["a"])))
    out = []
    for r in touches:
        down = r["side"] == "buy"
        book = tops[r["s"]]
        ts = np.array([x[0] for x in book])
        end = r["t"] + 10 * MIN
        i = int(np.searchsorted(ts, end, "right")) - 1
        if i < 0 or end - ts[i] > 30_000 or ts[-1] < end:
            out.append({"mkt": None, "line": None, "age_s": None})
            continue
        _, b, a = book[i]
        sign = 1 if down else -1
        entry = r["a"] if down else r["b"]
        exit_ = b if down else a
        out.append(
            {
                "mkt": sign * (exit_ / entry - 1) * 100 - FEE,
                "line": sign * (exit_ / r["line"] - 1) * 100 - FEE,
                "age_s": (end - ts[i]) / 1000,
            }
        )
    return out


def archive_results(touches: list[dict], arc: dict) -> list[float | None]:
    """The replay's reading of the same alert: line to the close of the 10th minute after."""
    out = []
    for r in touches:
        a = arc[r["s"]]
        m = int((r["t"] - a["t0"]) // MIN) + 10
        if m >= len(a["g"]["c"]) or not math.isfinite(a["g"]["c"][m]):
            out.append(None)
            continue
        sign = 1 if r["side"] == "buy" else -1
        out.append(sign * (a["g"]["c"][m] / r["line"] - 1) * 100 - rc.COST)
    return out


def summary(name: str, pick: np.ndarray, val: np.ndarray, moment: np.ndarray) -> dict:
    ok = pick & np.isfinite(val)
    if not ok.any():
        return {"rule": name, "alerts": 0}
    by = pd.Series(val[ok]).groupby(moment[ok]).mean()
    return {
        "rule": name,
        "alerts": int(ok.sum()),
        "moments": int(len(by)),
        "avg_pct": round(float(val[ok].mean()), 3),
        "avg_of_moments_pct": round(float(by.mean()), 3),
        "moments_up": int((by > 0).sum()),
        "in_profit": int((val[ok] > 0).sum()),
    }


def main() -> None:
    import lightgbm

    logs = {arm: read(arm) for arm in ("model_edge", "model_full")}
    touches = [r for r in logs["model_edge"] if r["kind"] == "touch"]
    other = [r for r in logs["model_full"] if r["kind"] == "touch"]
    same = [(a["s"], a["side"], a["k"], a["forecast"]) for a in touches] == [
        (b["s"], b["side"], b["k"], b["forecast"]) for b in other
    ]
    meta = json.loads(MODEL.with_suffix(".json").read_text(encoding="utf-8"))
    booster = lightgbm.Booster(model_file=str(MODEL.with_suffix(".txt")))

    x = np.array([r["inputs"] for r in touches])
    logged = np.array([r["forecast"] for r in touches])
    rounded_diff = np.abs(booster.predict(x) - logged)
    # The log keeps inputs to 6 decimals. The trees split on the last binary digit of the hour's
    # sine and cosine (04:00 and 08:00 UTC have the same sine on paper, not in floating point), so
    # the hour goes back in at full precision before the forecast is compared.
    hour = np.array([pd.Timestamp(r["t"], unit="ms").hour for r in touches])
    x[:, 10], x[:, 11] = np.sin(hour * 2 * np.pi / 24), np.cos(hour * 2 * np.pi / 24)
    pred = booster.predict(x)
    fc_diff = float(np.abs(pred - logged).max())

    arc = archive()
    mine = rebuilt_inputs(touches, arc, meta["liq_rank"])
    names = meta["names"]
    wrong = defaultdict(list)
    for r, m in zip(touches, mine, strict=True):
        for i in m["diff"]:
            wrong[names[i]].append(
                {
                    "coin": r["s"],
                    "t": pd.Timestamp(r["t"], unit="ms").strftime("%m-%d %H:%M:%S"),
                    "logged": r["inputs"][i],
                    "mine": round(m["row"][i], 6),
                }
            )
    checked = sum(m["in_archive"] for m in mine)
    # the forecast with my inputs where they differ
    mine_x = np.array(
        [
            [a if math.isfinite(a) else b for a, b in zip(m["row"], r["inputs"], strict=True)]
            for r, m in zip(touches, mine, strict=True)
        ]
    )
    mine_x[:, 10], mine_x[:, 11] = x[:, 10], x[:, 11]
    pred_mine = booster.predict(mine_x)
    flips = int(((pred_mine > CUT) != (logged > CUT)).sum())

    side = np.array([r["side"] for r in touches])
    why = np.array([r["why"] or "traded" for r in touches])
    moment = np.array([f"{r['k']}-{r['side']}" for r in touches])
    res = book_results(logs["model_edge"], touches)
    mkt = np.array([np.nan if x["mkt"] is None else x["mkt"] for x in res])
    at_line = np.array([np.nan if x["line"] is None else x["line"] for x in res])
    arch = np.array([np.nan if v is None else v for v in archive_results(touches, arc)])
    rated = logged > CUT
    buy = side == "buy"
    every = np.ones(len(touches), bool)

    rules = [
        ("every alert", every),
        ("the model's picks (forecast above the cost)", rated),
        ("the model's skips", ~rated),
        ("buy every drop, no model", buy),
        ("drops the model picked", buy & rated),
        ("drops the model skipped", buy & ~rated),
        ("every short, no model", ~buy),
        ("shorts the model picked", ~buy & rated),
        ("shorts the model skipped", ~buy & ~rated),
        ("picked and traded (a slot was free)", why == "traded"),
        ("picked, slots full", why == "3 trades open"),
    ]
    tables = {
        "at the logged book, market in and out, after the owner's fee": [
            summary(n, p, mkt, moment) for n, p in rules
        ],
        "same exit, filled at the line": [summary(n, p, at_line, moment) for n, p in rules],
        "the replay's reading (archive bars, line fill, 0.045%), touches to Dec 22": [
            summary(n, p, arch, moment) for n, p in rules
        ],
    }

    accounts = {}
    for arm, log in logs.items():
        closed = [r for r in log if r["kind"] == "trade_closed"]
        sent = {r["s"] + str(r["k"]): r for r in log if r["kind"] == "market_sent"}
        stakes = [r["stake"] for r in [t for t in log if t["kind"] == "touch"] if r.get("stake")]
        pnl = [r["pnl"] for r in closed]
        accounts[arm] = {
            "trades": len(closed),
            "orders_sent": len(sent),
            "balance": closed[-1]["balance"] if closed else 10_000.0,
            "pnl_sum": round(sum(pnl), 2),
            "in_profit": int(sum(p > 0 for p in pnl)),
            "worst": round(min(pnl), 2),
            "best": round(max(pnl), 2),
            "pnl_pct_of_stake": [round(p / s * 100, 3) for p, s in zip(pnl, stakes, strict=False)],
            "coins": [r["s"] for r in closed],
        }

    per_touch = [
        {
            "t": pd.Timestamp(r["t"], unit="ms").strftime("%m-%d %H:%M:%S"),
            "coin": r["s"],
            "side": r["side"],
            "forecast": r["forecast"],
            "did": w,
            "book_pct": None if not math.isfinite(v) else round(float(v), 3),
            "replay_pct": None if not math.isfinite(a) else round(float(a), 3),
        }
        for r, w, v, a in zip(touches, why, mkt, arch, strict=True)
    ]
    out = {
        "touches": len(touches),
        "both_arms_same_touches_and_forecasts": same,
        "moments": int(len(set(moment))),
        "forecast_max_diff_from_model_file": fc_diff,
        "forecasts_off_when_the_logged_hour_inputs_are_used_as_rounded": int(
            (rounded_diff > 1e-4).sum()
        ),
        "largest_such_gap_pct": round(float(rounded_diff.max()), 3),
        "inputs_checked_against_archive": checked,
        "inputs_that_differ": {k: v for k, v in wrong.items()},
        "decisions_that_flip_with_my_inputs": flips,
        "book_found": int(np.isfinite(mkt).sum()),
        "tables": tables,
        "accounts": accounts,
        "per_touch": per_touch,
    }
    OUT.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="")
    print(json.dumps({k: v for k, v in out.items() if k not in ("per_touch",)}, indent=1))
    for p in per_touch:
        print(p)


if __name__ == "__main__":
    main()
