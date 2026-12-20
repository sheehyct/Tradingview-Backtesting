"""TVB-51 the alert model: one set of inputs for the history and for the live runner, and its fit.

The walk-forward (spike_fade_walkforward.py) asked whether a tree model taught on the last 45 days
of alerts sorts the next alerts. This file is that model made runnable beside the sandbox: the same
tree settings, taught on the same 45-day window, but only on inputs the live runner can compute from
MyFundedPerps' own market feed (live Binance futures data is refused from this computer).

    uv run python -m analysis.momentum.spike_fade_model check   # the live inputs on the history
    uv run python -m analysis.momentum.spike_fade_model fit     # teach on the last 45 days, save

THE INPUTS (all known at the instant the mid touches the line)
  side; the line's distance from the last 15m close (%); the coin's normal 15m range (%); whole
  minutes into the 15m bar; how many OTHER MFP coins had already alerted the same way in this bar in
  an earlier minute; MFP-coin alerts in the 60 minutes before this alert's minute, the same way and
  the other way; whether this coin alerted the same way on the previous bar; weekend; the US-open
  hour; the hour of day; whether the 0.75% floor set the line; the coin's 30-day liquidity rank
  among the 173 Binance coins (fixed in the model file when it is fitted); the line against the
  prior UTC day / week / month extreme (the high for an up alert, the low for a down alert): "into"
  when within one normal range of it, "under" when it is still ahead, "through" when the line is
  already beyond it, none of the three when the level is not known.
  "MFP coins" = the 34 perps MyFundedPerps lists. Counts over them are what the runner can see, so
  the model is taught on those counts too, for every coin's alerts (173 coins teach it).
  Left out against the walk-forward's list: counts over all 173 coins, the funding rate and
  "opened beyond the line". (The first draft also left the prior extremes out; on the history that
  took most of the model's sorting on MFP coins away, and they can be had live from MFP's daily
  bars, so they are back, as the walk-forward's list had them.)

`columns()` is the single place a row is built: the history calls it with whole columns, the runner
with one alert. tests/test_spike_fade_model.py holds the two to the same numbers.

THE MODEL  LightGBM, the walk-forward's settings unchanged (200 trees, 15 leaves, at least 100
alerts a leaf, step 0.05, seed 51), taught on the 10-minute fade from the line with its tails cut at
-5% and +5%, on the alerts of the 45 days before the cut. It forecasts that result in %. The runner
trades an alert when the forecast is above the cost (0.032%).

Rebuilding weekly, every four weeks or never made no clear difference on the history (see the
receipt), so a rebuild is this command run by hand after the alert table is refreshed.
"""

from __future__ import annotations

import argparse
import json
import math
from datetime import UTC, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

from analysis.momentum.spike_fade_costs import MFP_LISTED
from analysis.momentum.spike_fade_study import MULT

HERE = Path(__file__).parent
TABLE = HERE / "data" / "spike_fade" / "events" / "scalp_binance.parquet"
MODEL_DIR = HERE / "data" / "spike_fade" / "model"
MIN, DAY, BAR = 60_000, 86_400_000, 900_000
MFP_SYMBOLS = tuple(c + "USDT" for c in MFP_LISTED)
WINDOW_DAYS = 45
KNOWN_AFTER = 16 * MIN
CUT = 5.0
COST = 0.032  # % a trade: the forecast an alert must beat
SEED = 51
NY = ZoneInfo("America/New_York")
TREES = {
    "n_estimators": 200, "learning_rate": 0.05, "num_leaves": 15, "min_child_samples": 100,
    "subsample": 0.8, "subsample_freq": 1, "colsample_bytree": 0.8, "random_state": SEED,
    "n_jobs": 1, "deterministic": True, "force_row_wise": True, "verbose": -1,
}  # fmt: skip
NAMES = (
    "side is up",
    "line distance %",
    "normal 15m range %",
    "minutes into the bar",
    "MFP coins already alerting this bar",
    "MFP alerts last hour, same way",
    "MFP alerts last hour, other way",
    "same coin alerted last bar",
    "weekend",
    "US-open hour",
    "hour (sin)",
    "hour (cos)",
    "floor set the line",
    "liquidity rank",
    *(
        f"line {state} the prior {span} extreme"
        for span in ("day", "week", "month")
        for state in ("into", "under", "through")
    ),
)
LEVEL_STATES = ("into", "under", "through")


# ---------------------------------------------------------------- the one row builder


def calendar(t_ms: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(weekend, US-open hour, hour of day UTC) for alert times in ms."""
    ts = pd.to_datetime(np.asarray(t_ms, dtype="int64"), unit="ms", utc=True)
    ny = ts.tz_convert(NY)
    mins = ny.hour * 60 + ny.minute
    us_open = (mins >= 9 * 60 + 30) & (mins < 10 * 60 + 30)
    return np.asarray(ts.dayofweek >= 5), np.asarray(us_open), np.asarray(ts.hour)


def level_state(line: float, level: float | None, ntr: float, way: str) -> str:
    """The study's rule (spike_fade_study.detect): where the line sits against a prior extreme."""
    if level is None or not math.isfinite(level) or level <= 0:
        return "unknown"
    sign = 1 if way == "up" else -1
    gap = (line / level - 1) * 100 * sign  # + = the line is already beyond the level
    return "into" if abs(gap) <= ntr else ("through" if gap > 0 else "under")


def columns(
    *, up, th, ntr, minute_in_bar, earlier_in_bar, hour_same, hour_opp, repeat, t_ms, liq_rank,
    lvl_d, lvl_w, lvl_m,
) -> np.ndarray:  # fmt: skip
    """The model's inputs, one row an alert, in the order of NAMES. Every argument is array-like;
    lvl_* hold "into" / "under" / "through" / anything else for not known."""
    th, ntr = np.asarray(th, dtype=float), np.asarray(ntr, dtype=float)
    weekend, us_open, hour = calendar(t_ms)
    angle = hour * 2 * np.pi / 24
    cols = (
        np.asarray(up, dtype=float),
        th,
        ntr,
        np.floor(np.asarray(minute_in_bar, dtype=float)),
        np.log1p(np.asarray(earlier_in_bar, dtype=float)),
        np.log1p(np.asarray(hour_same, dtype=float)),
        np.log1p(np.asarray(hour_opp, dtype=float)),
        np.asarray(repeat, dtype=float),
        weekend.astype(float),
        us_open.astype(float),
        np.sin(angle),
        np.cos(angle),
        (th > MULT * ntr + 1e-12).astype(float),
        np.asarray(liq_rank, dtype=float),
        *(
            (np.asarray(lvl, dtype=object) == state).astype(float)
            for lvl in (lvl_d, lvl_w, lvl_m)
            for state in LEVEL_STATES
        ),
    )
    return np.column_stack(cols)


# ---------------------------------------------------------------- the alert tape (live and history)


class Tape:
    """Every MFP-coin alert seen, for the counts an alert's row needs. Times are floored to the minute,
    as the history's are, so two alerts in one minute never count each other."""

    def __init__(self) -> None:
        self.minutes: dict[str, list[int]] = {"up": [], "down": []}  # sorted alert minutes
        self.fired: dict[tuple[int, str], dict[str, int]] = {}  # (bar, way) -> coin -> minute

    def add(self, k: int, symbol: str, way: str, t_ms: int) -> bool:
        """Record an alert; False when this coin already alerted this way in this bar."""
        coins = self.fired.setdefault((k, way), {})
        if symbol in coins:
            return False
        minute = int(t_ms) - int(t_ms) % MIN
        coins[symbol] = minute
        times = self.minutes[way]
        times.append(minute)
        if len(times) > 1 and times[-2] > minute:
            times.sort()
        return True

    def counts(self, k: int, symbol: str, way: str, t_ms: int) -> dict:
        minute = int(t_ms) - int(t_ms) % MIN
        other = "down" if way == "up" else "up"
        coins = self.fired.get((k, way), {})

        def last_hour(times: list[int]) -> int:
            return int(np.searchsorted(times, minute, "left") - np.searchsorted(times, minute - 60 * MIN, "left"))  # fmt: skip

        return {
            "earlier_in_bar": sum(1 for c, m in coins.items() if c != symbol and m < minute),
            "hour_same": last_hour(self.minutes[way]),
            "hour_opp": last_hour(self.minutes[other]),
            "repeat": symbol in self.fired.get((k - BAR, way), {}),
        }

    def forget(self, before_ms: int) -> None:
        """Drop what no later alert can count (older than the last hour and the previous bar)."""
        for way, times in self.minutes.items():
            self.minutes[way] = [m for m in times if m >= before_ms]
        self.fired = {key: v for key, v in self.fired.items() if key[0] >= before_ms - 2 * BAR}


def history_counts(ev: pd.DataFrame) -> pd.DataFrame:
    """The tape's four counts for every alert of the history, counting MFP coins only.

    ev: one row an alert (symbol, side 'up'/'down', k, t_trig = the alert minute's open).
    """
    is_mfp = ev["symbol"].isin(MFP_SYMBOLS).to_numpy()
    t, side, k = ev["t_trig"].to_numpy(), ev["side"].to_numpy(), ev["k"].to_numpy()
    earlier, same, opp = np.zeros(len(ev)), np.zeros(len(ev)), np.zeros(len(ev))
    pos = pd.Series(np.arange(len(ev)))
    for (_way, _k), rows in pos.groupby([side, k]):
        rows = rows.to_numpy()
        pool = np.sort(t[rows][is_mfp[rows]])
        earlier[rows] = np.searchsorted(pool, t[rows], "left")
    for way in ("up", "down"):
        pool = np.sort(t[is_mfp & (side == way)])
        for out, mask in ((same, side == way), (opp, side != way)):
            out[mask] = np.searchsorted(pool, t[mask], "left") - np.searchsorted(
                pool, t[mask] - 60 * MIN, "left"
            )
    fired = set(zip(ev["symbol"], side, k, strict=True))
    repeat = [(s, w, b - BAR) in fired for s, w, b in zip(ev["symbol"], side, k, strict=True)]
    return pd.DataFrame(
        {"earlier_in_bar": earlier, "hour_same": same, "hour_opp": opp, "repeat": repeat},
        index=ev.index,
    )


def history_inputs(ev: pd.DataFrame) -> np.ndarray:
    c = history_counts(ev)
    return columns(
        up=ev["side"] == "up",
        th=ev["th"],
        ntr=ev["ntr"],
        minute_in_bar=(ev["t_trig"] - ev["k"]) / MIN,
        earlier_in_bar=c["earlier_in_bar"],
        hour_same=c["hour_same"],
        hour_opp=c["hour_opp"],
        repeat=c["repeat"],
        t_ms=ev["t_trig"],
        liq_rank=ev["liq_rank"].fillna(ev["liq_rank"].max()),
        lvl_d=ev["lvl_d"],
        lvl_w=ev["lvl_w"],
        lvl_m=ev["lvl_m"],
    )


# ---------------------------------------------------------------- fit, save, load


def load_table(path: Path = TABLE) -> pd.DataFrame:
    ev = pd.read_parquet(path).dropna(subset=["ret_a_10"])
    return ev.sort_values("t_trig", kind="stable").reset_index(drop=True)


def fit(ev: pd.DataFrame, cut_ms: int):
    """The model as of cut_ms: taught on alerts of the 45 days before it whose hold had closed."""
    from lightgbm import LGBMRegressor

    t = ev["t_trig"].to_numpy()
    rows = (t >= cut_ms - WINDOW_DAYS * DAY) & (t + KNOWN_AFTER < cut_ms)
    part = ev[rows]
    y = np.clip(part["ret_a_10"].to_numpy() * 100, -CUT, CUT)
    model = LGBMRegressor(**TREES).fit(history_inputs(ev)[rows], y)
    return model, part


def ranks(ev: pd.DataFrame) -> dict[str, float]:
    """Each MFP symbol's latest liquidity rank in the table (the worst rank when it has none)."""
    worst = float(ev["liq_rank"].max())
    last = ev.dropna(subset=["liq_rank"]).groupby("symbol")["liq_rank"].last()
    return {s: float(last.get(s, worst)) for s in MFP_SYMBOLS}


def save(model, part: pd.DataFrame, ev: pd.DataFrame, cut_ms: int, out: Path = MODEL_DIR) -> Path:
    out.mkdir(parents=True, exist_ok=True)
    stamp = datetime.fromtimestamp(cut_ms / 1000, UTC).strftime("%Y%m%d")
    model.booster_.save_model(str(out / f"spike_fade_model_{stamp}.txt"))
    meta = {
        "cut": datetime.fromtimestamp(cut_ms / 1000, UTC).strftime("%Y-%m-%d %H:%M UTC"),
        "cut_ms": int(cut_ms),
        "window_days": WINDOW_DAYS,
        "alerts": int(len(part)),
        "first_alert_ms": int(part["t_trig"].min()),
        "last_alert_ms": int(part["t_trig"].max()),
        "names": list(NAMES),
        "cost_pct": COST,
        "trees": TREES,
        "liq_rank": ranks(ev),
    }
    path = out / f"spike_fade_model_{stamp}.json"
    path.write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8", newline="")
    return path


class Forecaster:
    """A saved model: the newest one in the folder unless a file is named."""

    def __init__(self, meta_path: Path | None = None, folder: Path = MODEL_DIR):
        import lightgbm

        if meta_path is None:
            found = sorted(folder.glob("spike_fade_model_*.json"))
            if not found:
                raise SystemExit("No saved model: run spike_fade_model fit first.")
            meta_path = found[-1]
        self.meta = json.loads(meta_path.read_text(encoding="utf-8"))
        if tuple(self.meta["names"]) != NAMES:
            raise SystemExit(
                f"{meta_path.name} was built on a different list of inputs: fit again."
            )
        self.name = meta_path.stem
        self.cost = float(self.meta["cost_pct"])
        self.liq_rank = {s: float(v) for s, v in self.meta["liq_rank"].items()}
        self.booster = lightgbm.Booster(model_file=str(meta_path.with_suffix(".txt")))

    def row(
        self, symbol: str, way: str, lines: dict, k: int, t_ms: int, counts: dict, levels: dict
    ) -> np.ndarray:
        """One alert's inputs. levels: {"d": .., "w": .., "m": ..}, each from level_state()."""
        return columns(
            up=[way == "up"],
            th=[lines["th"]],
            ntr=[lines["ntr"]],
            minute_in_bar=[(t_ms - k) / MIN],
            earlier_in_bar=[counts["earlier_in_bar"]],
            hour_same=[counts["hour_same"]],
            hour_opp=[counts["hour_opp"]],
            repeat=[counts["repeat"]],
            t_ms=[t_ms],
            liq_rank=[self.liq_rank[symbol]],
            lvl_d=[levels.get("d")],
            lvl_w=[levels.get("w")],
            lvl_m=[levels.get("m")],
        )

    def forecast(self, row: np.ndarray) -> float:
        value = float(self.booster.predict(row)[0])
        return value if math.isfinite(value) else float("-inf")


# ---------------------------------------------------------------- commands


def check(ev: pd.DataFrame) -> list[str]:
    """The walk-forward's 45-day model on these inputs, against its full list and against every alert."""
    from analysis.momentum import spike_fade_walkforward as wf

    w = wf.prepare(ev)
    x_live = pd.DataFrame(history_inputs(w), columns=[f"x{i}" for i in range(len(NAMES))])
    days = w["day"].to_numpy()
    scored = days >= days.min() + wf.BURN_DAYS
    mfp = scored & w["symbol"].isin(MFP_SYMBOLS).to_numpy()
    r10 = w["r10"].to_numpy()
    lines = [
        f"  {'taught on':44}{'traded':>8}{'total $':>9} | MFP coins: traded, avg after cost,"
        " total $; actual result by fifth of forecast"
    ]
    rows = (
        ("every alert, no model", wf.always(w)),
        ("the walk-forward's full list of inputs", wf.trees(w, wf.inputs(w), wf.RECENT_DAYS)),
        ("the live inputs (this file)", wf.trees(w, x_live, wf.RECENT_DAYS)),
    )
    for label, (take, res, notes) in rows:
        tot = lambda sel: float(((res[sel & take] - wf.COST) / 100 * wf.STAKE).sum())  # noqa: E731
        m = mfp & take
        fifths = ""
        if "pred" in notes:
            got = wf.fifths(notes["pred"], r10, mfp)
            fifths = "; " + " ".join(f"{a:+.3f}" for _p, a, _n in got)
        lines.append(
            f"  {label:44}{int((scored & take).sum()):8,d}{tot(scored):+9,.0f} | {int(m.sum()):5,d}"
            f" of {int(mfp.sum()):5,d}, {float((res[m] - wf.COST).mean()):+.3f}%, {tot(mfp):+7,.0f}{fifths}"
        )
    return lines


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split(chr(10))[0])
    ap.add_argument("cmd", choices=["check", "fit"])
    args = ap.parse_args(argv)
    ev = load_table()
    if args.cmd == "check":
        print(chr(10).join(check(ev)))
        return
    cut = int(ev["t_trig"].max()) + KNOWN_AFTER + 1
    model, part = fit(ev, cut)
    path = save(model, part, ev, cut)
    first, last = (
        pd.Timestamp(int(x), unit="ms") for x in (part["t_trig"].min(), part["t_trig"].max())
    )
    print(f"taught on {len(part):,} alerts, {first:%Y-%m-%d} to {last:%Y-%m-%d %H:%M} UTC")
    print(f"saved {path.name} (and its .txt)")
    pred = model.predict(history_inputs(ev)[ev.index.isin(part.index)])
    print(f"on its own window it would trade {float((pred > COST).mean()):.0%} of alerts")


if __name__ == "__main__":
    main()
