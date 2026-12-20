"""TVB-51 walk-forward: would a rule that learns as the alerts come in have traded the fade differently?

Exploratory, no prereg, asked as a what-if. Not a strategy and not a recommendation: one period,
survivor coins, alerts that cluster in broad moves, and no fills (1m bars).

    uv run python -m analysis.momentum.spike_fade_walkforward            # print
    uv run python -m analysis.momentum.spike_fade_walkforward --write    # also results/*.md and *.json

WHY (owner, 2026-12-20): "could we run these models without leaking future data to see how in theory
they would have adapted over time, and what the difference (if any) in performance would be? Not that
we need to use it for the current strategy."

DEFINITIONS, FIXED BEFORE ANY OUTCOME OF THIS STUDY WAS READ (what had been seen: the receipt's
tables, and the all-alert averages of the 10-minute fade, +0.097% from the line and +0.072% from the
close of the alert minute, when the table was opened to list its columns)

THE ALERTS  spike_fade_scalp's Binance table: every scanner [SPIKE] alert replayed on 1m bars,
173 coins, 2026-06-01 to 2026-12-17. THE TRADE is the one the sandbox runs: fade at the alert line
(the minute's open if it opened beyond the line), out at the close N minutes later. Results are a
percent of the entry, before costs; the after-cost column takes 0.032% a trade off (the TVB-49 cost
check's figure for a resting limit in and a market order out on MyFundedPerps).

THE CLOCK (how the future is kept out)
- Every method is frozen at 00:00 UTC and decides all of that day's alerts with what it knew then.
- An alert becomes known history 16 minutes after its minute opened (its longest hold has closed). A
  method may only learn from alerts that were known history before 00:00 UTC of the day it decides.
- Scaling (the mean and spread of each input) is learned from known history only.
- No setting below is searched or tuned. Each was written here once.
- Scored window: 2026-07-16 to the end (the first 45 days only teach). Every method is scored on the
  same alerts.
- The test suite changes every outcome after a date and checks that no decision before it moves.

WHAT A METHOD MAY SEE AT THE ALERT (all known at the instant price touches the line)
  side; the line's distance from the last 15m close (%); the coin's normal 15m range (%); minutes into
  the 15m bar; how many other coins had already alerted the same way in this bar in an EARLIER minute;
  alerts in the previous 60 minutes, same way and opposite way, any coin; whether this coin alerted the
  same way on the previous bar; the line against the prior day / week / month extreme (into, under,
  through); the last settled funding rate, signed so positive = the crowd paying to be with the spike;
  the coin's 30-day liquidity rank; weekend; the US-open hour; the hour of day; opened beyond the line;
  the 0.75% floor set the line.
  NOT allowed: the size of the spike by the end of its minute or bar, the count of coins over the whole
  bar, anything about the bar's close.

THE METHODS
- ALWAYS    every alert, 10-minute exit. What the sandbox does.
- FOLLOW    no model. Each side is traded today only if that side's alerts averaged more than the cost
            over the previous 14 days. The plainest "adapt to what has been working".
- ONLINE    online learning: one straight-line model of the 10-minute result, nudged by each day's new
            history and never refitted (constant step, so old days fade). Trades an alert when it
            predicts more than the cost. scikit-learn SGDRegressor, Huber loss, step 0.001.
- RETRAIN   a tree model (LightGBM, 200 small trees) rebuilt every 7 days from ALL known history.
            Trades an alert when it predicts more than the cost. It learns; it does not forget.
- RECENT    the same model rebuilt every 7 days from the last 45 days only. It forgets.
- HOLD      no model of the alert; it adapts the EXIT. Per side, each day it takes the hold (1, 2, 3, 5,
            10 or 15 minutes) whose results were best over known history with a 14-day half-life, and
            stands aside on that side if the best is not above the cost. (The textbook "bandit" exists
            for when only the chosen option's result is seen. Here every hold's result is on the tape
            whether or not it was traded, so nothing has to be explored.)
  The models learn the 10-minute result with its tails cut at -5% and +5% (so one freak print does not
  steer them); every method is SCORED on the uncut result.

WHAT IS REPORTED  for each method on the scored window: alerts traded, the average per trade and the
total on $500 a trade (before and after the cost), the share of UTC days that finished up, the worst
day, month by month, and the after-cost total against ALWAYS with a 90% range from resampling whole
days (2,000 draws, seed 51). For the three models: whether their forecasts sort the alerts at all
(actual result by fifth of forecast, fifths cut on the scored window, so that table is a description).
How each adapted: sides traded by month, the hold chosen by month, the ONLINE model's largest weights
at each month end, the tree models' most-used inputs at the first and last rebuild. The MFP-listed
coins (34) are shown alone as well; the methods are the same ones, taught on every coin.
"""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from analysis.momentum.spike_fade_costs import MFP_LISTED

HERE = Path(__file__).parent
TABLE = HERE / "data" / "spike_fade" / "events" / "scalp_binance.parquet"
RESULTS = HERE / "results"
MIN, DAY = 60_000, 86_400_000
HOLDS = (1, 2, 3, 5, 10, 15)
BASE_HOLD = 10
KNOWN_AFTER = 16 * MIN
COST = 0.032  # % a trade
STAKE = 500.0
BURN_DAYS = 45
FOLLOW_DAYS = 14
HALF_LIFE_DAYS = 14.0
REFIT_DAYS = 7
RECENT_DAYS = 45
CUT = 5.0
SEED = 51
LEVELS = ("into", "under", "through")
METHODS = ("ALWAYS", "FOLLOW", "ONLINE", "RETRAIN", "RECENT", "HOLD")


# ---------------------------------------------------------------- the table


def prepare(ev: pd.DataFrame) -> pd.DataFrame:
    """Sort by time, turn results into %, add the inputs that are counted across alerts."""
    ev = ev.dropna(subset=[f"ret_a_{n}" for n in HOLDS]).sort_values("t_trig", kind="stable")
    ev = ev.reset_index(drop=True)
    for n in HOLDS:
        ev[f"r{n}"] = ev[f"ret_a_{n}"] * 100
    ev["day"] = ev["t_trig"] // DAY
    ev["up"] = (ev["side"] == "up").astype(float)
    ev["minute_in_bar"] = (ev["t_trig"] - ev["k"]) / MIN
    # other coins that alerted the same way in this bar in an earlier minute (one alert a coin, side, bar)
    earlier = np.zeros(len(ev))
    for _key, grp in ev.groupby(["side", "k"]):
        times = np.sort(grp["t_trig"].to_numpy())
        earlier[grp.index.to_numpy()] = np.searchsorted(times, grp["t_trig"].to_numpy(), "left")
    ev["earlier_in_bar"] = earlier
    t = ev["t_trig"].to_numpy()
    for name, same in (("hour_same", True), ("hour_opp", False)):
        out = np.zeros(len(ev))
        for side in ("up", "down"):
            pool = np.sort(t[(ev["side"] == side).to_numpy()])
            mask = (ev["side"] == side).to_numpy() if same else (ev["side"] != side).to_numpy()
            out[mask] = np.searchsorted(pool, t[mask], "left") - np.searchsorted(
                pool, t[mask] - 60 * MIN, "left"
            )
        ev[name] = out
    return ev


def inputs(ev: pd.DataFrame) -> pd.DataFrame:
    sign = np.where(ev["side"] == "up", 1.0, -1.0)
    hour = ev["hour_utc"].to_numpy() * 2 * np.pi / 24
    x = {
        "side is up": ev["up"],
        "line distance %": ev["th"],
        "normal 15m range %": ev["ntr"],
        "minutes into the bar": ev["minute_in_bar"],
        "coins already alerting this bar": np.log1p(ev["earlier_in_bar"]),
        "alerts last hour, same way": np.log1p(ev["hour_same"]),
        "alerts last hour, other way": np.log1p(ev["hour_opp"]),
        "same coin alerted last bar": ev["repeat"].astype(float),
        "funding with the spike": (ev["funding_h"].fillna(0.0) * sign * 1e4).clip(-5, 5),
        "liquidity rank": ev["liq_rank"].fillna(ev["liq_rank"].max()),
        "weekend": ev["weekend"].astype(float),
        "US-open hour": ev["us_open_hour"].astype(float),
        "hour (sin)": np.sin(hour),
        "hour (cos)": np.cos(hour),
        "opened beyond the line": ev["gapped_open"].astype(float),
        "floor set the line": ev["floor_binds"].astype(float),
    }
    for tf, label in (("d", "day"), ("w", "week"), ("m", "month")):
        for lv in LEVELS:
            x[f"line {lv} the prior {label} extreme"] = (ev[f"lvl_{tf}"] == lv).astype(float)
    return pd.DataFrame(x, index=ev.index).astype(float)


def clock(ev: pd.DataFrame) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(the days decided, first row of each day, rows known before each day opened)."""
    days = np.arange(ev["day"].min(), ev["day"].max() + 1)
    first = np.searchsorted(ev["day"].to_numpy(), days, "left")
    known = np.searchsorted(ev["t_trig"].to_numpy() + KNOWN_AFTER, days * DAY, "left")
    return days, first, known


# ---------------------------------------------------------------- the methods
# Each returns (take: bool per alert, result: % per alert of what it did, notes)


def always(ev: pd.DataFrame) -> tuple[np.ndarray, np.ndarray, dict]:
    return np.ones(len(ev), bool), ev[f"r{BASE_HOLD}"].to_numpy().copy(), {}


def follow(ev: pd.DataFrame) -> tuple[np.ndarray, np.ndarray, dict]:
    days, first, known = clock(ev)
    r, up, t = ev[f"r{BASE_HOLD}"].to_numpy(), ev["up"].to_numpy() > 0, ev["t_trig"].to_numpy()
    take = np.zeros(len(ev), bool)
    for i, d in enumerate(days):
        rows = slice(first[i], first[i + 1] if i + 1 < len(days) else len(ev))
        past = np.arange(known[i])
        past = past[t[past] >= d * DAY - FOLLOW_DAYS * DAY]
        for side in (True, False):
            p = past[up[past] == side]
            if len(p) and r[p].mean() > COST:
                take[rows] |= up[rows] == side
    return take, r.copy(), {}


def online(ev: pd.DataFrame, x: pd.DataFrame) -> tuple[np.ndarray, np.ndarray, dict]:
    from sklearn.linear_model import SGDRegressor
    from sklearn.preprocessing import StandardScaler

    days, first, known = clock(ev)
    xv, r = x.to_numpy(), ev[f"r{BASE_HOLD}"].to_numpy()
    y = np.clip(r, -CUT, CUT)
    scaler = StandardScaler()
    model = SGDRegressor(
        loss="huber", epsilon=1.0, penalty="l2", alpha=1e-4, learning_rate="constant", eta0=0.001,
        random_state=SEED, shuffle=False,
    )  # fmt: skip
    pred = np.full(len(ev), np.nan)
    weights, seen = {}, 0
    for i, d in enumerate(days):
        if known[i] > seen:
            new = slice(seen, known[i])
            scaler.partial_fit(xv[new])
            model.partial_fit(scaler.transform(xv[new]), y[new])
            seen = known[i]
        rows = slice(first[i], first[i + 1] if i + 1 < len(days) else len(ev))
        if seen and rows.stop > rows.start:
            pred[rows] = model.predict(scaler.transform(xv[rows]))
        month = pd.Timestamp(int(d) * DAY, unit="ms").strftime("%Y-%m")
        if seen:
            weights[month] = dict(zip(x.columns, model.coef_.tolist(), strict=True))
    return np.nan_to_num(pred, nan=-np.inf) > COST, r.copy(), {"pred": pred, "weights": weights}


def trees(
    ev: pd.DataFrame, x: pd.DataFrame, window_days: int | None
) -> tuple[np.ndarray, np.ndarray, dict]:
    from lightgbm import LGBMRegressor

    days, first, known = clock(ev)
    r, t = ev[f"r{BASE_HOLD}"].to_numpy(), ev["t_trig"].to_numpy()
    xv = x.to_numpy()
    y = np.clip(r, -CUT, CUT)
    pred = np.full(len(ev), np.nan)
    model, used = None, {}
    start = days[0] + BURN_DAYS
    for i, d in enumerate(days):
        if d >= start and (d - start) % REFIT_DAYS == 0 and known[i]:
            lo = 0 if window_days is None else np.searchsorted(t, d * DAY - window_days * DAY)
            model = LGBMRegressor(
                n_estimators=200, learning_rate=0.05, num_leaves=15, min_child_samples=100,
                subsample=0.8, subsample_freq=1, colsample_bytree=0.8, random_state=SEED,
                n_jobs=1, deterministic=True, force_row_wise=True, verbose=-1,
            )  # fmt: skip
            model.fit(xv[lo : known[i]], y[lo : known[i]])
            gain = model.booster_.feature_importance("gain")
            day = pd.Timestamp(int(d) * DAY, unit="ms").strftime("%Y-%m-%d")
            used[day] = dict(zip(x.columns, (gain / max(gain.sum(), 1e-12)).tolist(), strict=True))
        rows = slice(first[i], first[i + 1] if i + 1 < len(days) else len(ev))
        if model is not None and rows.stop > rows.start:
            pred[rows] = model.predict(xv[rows])
    return np.nan_to_num(pred, nan=-np.inf) > COST, r.copy(), {"pred": pred, "used": used}


def hold_chooser(ev: pd.DataFrame) -> tuple[np.ndarray, np.ndarray, dict]:
    days, first, known = clock(ev)
    up, t = ev["up"].to_numpy() > 0, ev["t_trig"].to_numpy()
    rs = np.column_stack([ev[f"r{n}"].to_numpy() for n in HOLDS])
    take = np.zeros(len(ev), bool)
    res = np.zeros(len(ev))
    chosen = np.zeros(len(ev), int)
    for i, d in enumerate(days):
        rows = np.arange(first[i], first[i + 1] if i + 1 < len(days) else len(ev))
        if not known[i] or not len(rows):
            continue
        past = np.arange(known[i])
        w = 0.5 ** ((d * DAY - t[past]) / (HALF_LIFE_DAYS * DAY))
        for side in (True, False):
            p = up[past] == side
            if not p.any():
                continue
            means = (rs[past][p] * w[p, None]).sum(0) / w[p].sum()
            best = int(np.argmax(means))
            mine = rows[up[rows] == side]
            chosen[mine] = HOLDS[best]
            if means[best] > COST:
                take[mine] = True
                res[mine] = rs[mine, best]
    return take, res, {"hold": chosen}


def run_all(ev: pd.DataFrame) -> dict[str, tuple[np.ndarray, np.ndarray, dict]]:
    x = inputs(ev)
    return {
        "ALWAYS": always(ev),
        "FOLLOW": follow(ev),
        "ONLINE": online(ev, x),
        "RETRAIN": trees(ev, x, None),
        "RECENT": trees(ev, x, RECENT_DAYS),
        "HOLD": hold_chooser(ev),
    }


# ---------------------------------------------------------------- the report


def usd(pct_sum: float) -> float:
    return pct_sum / 100 * STAKE


def score(ev: pd.DataFrame, take: np.ndarray, res: np.ndarray, scored: np.ndarray) -> dict:
    m = scored & take
    r = res[m]
    days = ev["day"].to_numpy()
    all_days = np.unique(days[scored])
    by_day = (
        pd.Series(r - COST, index=days[m]).groupby(level=0).sum().reindex(all_days, fill_value=0)
    )
    month = pd.to_datetime(ev["t_trig"].to_numpy()[m], unit="ms").strftime("%Y-%m")
    by_month = pd.Series(r - COST).groupby(np.asarray(month)).agg(["size", "sum"])
    up = ev["up"].to_numpy()[m] > 0
    return {
        "alerts": int(scored.sum()),
        "traded": int(m.sum()),
        "avg_before": float(r.mean()) if len(r) else float("nan"),
        "avg_after": float(r.mean() - COST) if len(r) else float("nan"),
        "in_profit": float((r > 0).mean()) if len(r) else float("nan"),
        "total_before_usd": usd(float(r.sum())),
        "total_after_usd": usd(float((r - COST).sum())),
        "days": int(len(all_days)),
        "days_traded": int((pd.Series(days[m]).nunique())),
        "days_up": int((by_day > 0).sum()),
        "days_down": int((by_day < 0).sum()),
        "worst_day_usd": usd(float(by_day.min())),
        "best_day_usd": usd(float(by_day.max())),
        "shorts": int(up.sum()),
        "buys": int((~up).sum()),
        "short_avg_before": float(r[up].mean()) if up.any() else float("nan"),
        "buy_avg_before": float(r[~up].mean()) if (~up).any() else float("nan"),
        "by_day_usd": {int(k): usd(float(v)) for k, v in by_day.items()},
        "by_month": {k: [int(v["size"]), usd(float(v["sum"]))] for k, v in by_month.iterrows()},
    }


def against_always(a: dict, b: dict, draws: int = 2000) -> tuple[float, float, float]:
    """After-cost total of a method minus ALWAYS, with a 90% range from resampling whole days."""
    d = np.array([b["by_day_usd"][k] - a["by_day_usd"][k] for k in a["by_day_usd"]])
    rng = np.random.default_rng(SEED)
    sums = d[rng.integers(0, len(d), (draws, len(d)))].sum(1)
    return float(d.sum()), float(np.quantile(sums, 0.05)), float(np.quantile(sums, 0.95))


def fifths(pred: np.ndarray, r: np.ndarray, scored: np.ndarray) -> list[tuple[float, float, int]]:
    m = scored & np.isfinite(pred)
    cuts = np.quantile(pred[m], [0.2, 0.4, 0.6, 0.8])
    grp = np.searchsorted(cuts, pred[m], "right")
    return [
        (float(pred[m][grp == g].mean()), float(r[m][grp == g].mean()), int((grp == g).sum()))
        for g in range(5)
    ]


def build(ev: pd.DataFrame) -> dict:
    out = run_all(ev)
    days = ev["day"].to_numpy()
    scored = days >= days.min() + BURN_DAYS
    mfp = scored & ev["coin"].isin(MFP_LISTED).to_numpy()
    r10 = ev[f"r{BASE_HOLD}"].to_numpy()
    month = np.asarray(pd.to_datetime(ev["t_trig"].to_numpy(), unit="ms").strftime("%Y-%m"))
    up = ev["up"].to_numpy() > 0
    rep = {"window": [int(days[scored].min()), int(days.max())], "methods": {}, "mfp": {}}
    for name, (take, res, notes) in out.items():
        rep["methods"][name] = score(ev, take, res, scored)
        rep["mfp"][name] = score(ev, take, res, mfp)
        sides = {}
        for mo in np.unique(month[scored]):
            sel = scored & (month == mo)
            sides[mo] = {
                "alerts": int(sel.sum()),
                "shorts_traded": float(take[sel & up].mean()) if (sel & up).any() else None,
                "buys_traded": float(take[sel & ~up].mean()) if (sel & ~up).any() else None,
            }
        rep["methods"][name]["sides_by_month"] = sides
        if "pred" in notes:
            rep["methods"][name]["fifths"] = fifths(notes["pred"], r10, scored)
        if "weights" in notes:
            rep["methods"][name]["weights"] = notes["weights"]
        if "used" in notes:
            rep["methods"][name]["used"] = notes["used"]
        if "hold" in notes:
            holds = {}
            for mo in np.unique(month[scored]):
                for side, label in ((True, "short"), (False, "buy")):
                    sel = scored & (month == mo) & (up == side)
                    d = pd.Series(notes["hold"][sel])
                    stood = float((~take[sel]).mean()) if sel.any() else None
                    holds[f"{mo} {label}"] = {
                        "by_hold": {
                            int(k): int(v) for k, v in d.value_counts().sort_index().items()
                        },
                        "stood_aside": stood,
                    }
            rep["methods"][name]["holds_by_month"] = holds
    for part in ("methods", "mfp"):
        base = rep[part]["ALWAYS"]
        for name in METHODS[1:]:
            rep[part][name]["vs_always_usd"] = against_always(base, rep[part][name])
    for part in ("methods", "mfp"):
        for name in METHODS:
            rep[part][name].pop("by_day_usd")
    return rep


def day_text(d: int) -> str:
    return pd.Timestamp(d * DAY, unit="ms").strftime("%Y-%m-%d")


def table(part: dict) -> list[str]:
    lines = [
        f"  {'method':8}{'traded':>8}{'of':>7}{'avg %':>8}{'after cost':>11}{'in profit':>10}"
        f"{'total $':>10}{'after cost':>11}{'days up/down':>13}{'worst day $':>12}"
        f"{'short avg %':>12}{'buy avg %':>10}   after-cost total against ALWAYS (90% range)"
    ]
    for name in METHODS:
        s = part[name]
        vs = ""
        if "vs_always_usd" in s:
            a, lo, hi = s["vs_always_usd"]
            vs = f"   {a:+,.0f}  ({lo:+,.0f} to {hi:+,.0f})"
        lines.append(
            f"  {name:8}{s['traded']:8,d}{s['alerts']:7,d}{s['avg_before']:+8.3f}{s['avg_after']:+11.3f}"
            f"{s['in_profit']:10.0%}{s['total_before_usd']:+10,.0f}{s['total_after_usd']:+11,.0f}"
            f"{str(s['days_up']) + '/' + str(s['days_down']):>13}{s['worst_day_usd']:+12,.0f}"
            f"{s['short_avg_before']:+12.3f}{s['buy_avg_before']:+10.3f}{vs}"
        )
    return lines


def month_table(part: dict) -> list[str]:
    months = sorted(part["ALWAYS"]["by_month"])
    lines = ["  after-cost total on $500 a trade, by month (trades)"]
    lines.append(f"  {'method':8}" + "".join(f"{m:>18}" for m in months))
    for name in METHODS:
        cells = []
        for m in months:
            n, tot = part[name]["by_month"].get(m, [0, 0.0])
            cells.append(f"{tot:+10,.0f} ({n:5,d})")
        lines.append(f"  {name:8}" + "".join(cells))
    return lines


def summary(rep: dict) -> list[str]:
    lo, hi = rep["window"]
    m = rep["methods"]
    lines = [
        f"SCORED WINDOW {day_text(lo)} to {day_text(hi)}: {m['ALWAYS']['alerts']:,} alerts on"
        f" {m['ALWAYS']['days']} days, 173 coins; $500 a trade; cost {COST}% a trade",
        "",
        "ALL COINS",
        *table(m),
        "",
        *month_table(m),
        "",
        "MFP-LISTED COINS ONLY (same methods, taught on every coin)",
        *table(rep["mfp"]),
        "",
        *month_table(rep["mfp"]),
        "",
        "DO THE FORECASTS SORT THE ALERTS? actual 10-minute result by fifth of forecast, lowest first",
    ]
    for name in ("ONLINE", "RETRAIN", "RECENT"):
        cells = "  ".join(f"{a:+.3f}% (forecast {p:+.3f}%)" for p, a, _n in m[name]["fifths"])
        lines.append(f"  {name:8}{cells}")
    lines += [
        "",
        "HOW EACH ADAPTED",
        "  share of each side's alerts traded, by month (shorts / buys)",
    ]
    months = sorted(m["ALWAYS"]["sides_by_month"])
    lines.append(f"  {'method':8}" + "".join(f"{x:>14}" for x in months))
    for name in METHODS[1:]:
        cells = []
        for mo in months:
            s = m[name]["sides_by_month"][mo]
            cells.append(f"{s['shorts_traded'] or 0:6.0%} /{s['buys_traded'] or 0:5.0%}")
        lines.append(f"  {name:8}" + "".join(f"{c:>14}" for c in cells))
    lines.append(
        "  HOLD: the exit it used, by month (alerts at each hold in minutes; share stood aside)"
    )
    for key, v in m["HOLD"]["holds_by_month"].items():
        holds = ", ".join(f"{k}m x{n:,d}" for k, n in v["by_hold"].items())
        lines.append(f"    {key:14} {holds}; stood aside {v['stood_aside']:.0%}")
    lines.append(
        "  ONLINE: its five largest weights at each month end (+ = it expects a better fade)"
    )
    for mo, w in m["ONLINE"]["weights"].items():
        top = sorted(w.items(), key=lambda kv: -abs(kv[1]))[:5]
        lines.append(f"    {mo}  " + "; ".join(f"{k} {v:+.3f}" for k, v in top))
    for name in ("RETRAIN", "RECENT"):
        used = m[name]["used"]
        lines.append(f"  {name}: the five inputs it leaned on most, first and last rebuild")
        for day in (min(used), max(used)):
            top = sorted(used[day].items(), key=lambda kv: -kv[1])[:5]
            lines.append(f"    {day}  " + "; ".join(f"{k} {v:.0%}" for k, v in top))
    return lines


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split(chr(10))[0])
    ap.add_argument("--write", action="store_true", help="also write results/*.md and *.json")
    args = ap.parse_args(argv)
    rep = build(prepare(pd.read_parquet(TABLE)))
    lines = summary(rep)
    print(chr(10).join(lines))
    if args.write:
        RESULTS.mkdir(parents=True, exist_ok=True)
        (RESULTS / "spike_fade_walkforward.json").write_text(
            json.dumps(rep, indent=1), encoding="utf-8"
        )
        body = ["# TVB-51 walk-forward on the spike alerts", "", "```", *lines, "```", ""]
        (RESULTS / "spike_fade_walkforward.md").write_text(chr(10).join(body), encoding="utf-8")


if __name__ == "__main__":
    main()
