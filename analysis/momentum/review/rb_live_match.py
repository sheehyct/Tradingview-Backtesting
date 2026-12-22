"""Review rebuild, claim 8: does the replay on Binance one-minute bars find what Sandbox 5 logged?

Reads the Sandbox 5 log (near line, market order, ten coins, both sides) and replays the same days
with rb_core. Three comparisons:

1. the line of every coin and 15-minute bar: my formula on Binance bars against the logged line;
2. every logged touch against a replay alert in the same coin, side and 15-minute bar;
3. every replay alert against a logged touch, with the reason when there is none.

    uv run python -m analysis.momentum.review.rb_live_match
"""

from __future__ import annotations

import glob
import json

import numpy as np
import pandas as pd

from analysis.momentum.review import rb_core as rc

LOG = rc.REPO / "analysis" / "momentum" / "data" / "spike_fade" / "sandbox_arms"
OUT = rc.REPO / "analysis" / "momentum" / "results" / "review_claim8_live_match.json"


def read_log(arm: str = "near_market") -> dict[str, pd.DataFrame]:
    kinds = {"touch": [], "market_sent": [], "close": [], "lines": [], "fill": [], "start": []}
    for f in sorted(glob.glob(str(LOG / arm / "log-*.jsonl"))):
        with open(f, encoding="utf-8") as fh:
            for line in fh:
                for kind, rows in kinds.items():
                    if f'"kind":"{kind}"' in line:
                        rows.append(json.loads(line))
                        break
    lines = [dict(k=d["k"], symbol=s, **v) for d in kinds["lines"] for s, v in d["lines"].items()]
    out = {k: pd.DataFrame(v) for k, v in kinds.items() if k != "lines"}
    out["lines"] = pd.DataFrame(lines)
    return out


def feed_gaps() -> list[tuple[int, int]]:
    """(down, up) times of the price feed, from the feed log."""
    rows = []
    for f in sorted(glob.glob(str(LOG / "feed" / "log-*.jsonl"))):
        with open(f, encoding="utf-8") as fh:
            rows += [json.loads(x) for x in fh]
    gaps, down = [], None
    for r in rows:
        if r["kind"] == "market_down" and down is None:
            down = r["ts"]
        elif r["kind"] == "market_connected" and down is not None:
            gaps.append((down, r["ts"]))
            down = None
    return gaps


def archive_end() -> int:
    """End (ms) of the last day for which all ten coins have a fetched archive day.

    Fetch a newer day with rb_fetch (bars and trades) and every check here widens to it.
    """
    days = None
    for coin in rc.TEN:
        have = {p.stem[-10:] for p in (rc.EXTRA / (coin + "USDT")).glob("*.parquet")}
        have &= {
            p.stem
            for p in (rc.DATA / "review_rebuild" / "aggTrades" / (coin + "USDT")).glob("*.parquet")
        }
        days = have if days is None else days & have
    return rc.ms(max(days)) + rc.DAY


def day_of(t: int) -> str:
    return pd.to_datetime(t, unit="ms").strftime("%Y-%m-%d")


def replay(first_day: str, last_day: str) -> pd.DataFrame:
    t0, t1 = rc.ms(first_day) - rc.DAY, rc.ms(last_day) + rc.DAY
    frames = []
    for coin in rc.TEN:
        df = rc.load_symbol(coin + "USDT", ("2026",), extra=True)
        f, _ = rc.coin_alerts(coin + "USDT", rc.to_grid(df, t0, t1 + 20 * rc.MIN), t0)
        if f is not None:
            frames.append(f)
    return pd.concat(frames, ignore_index=True)


def main() -> None:
    log = read_log()
    touch, sent, lines, start = log["touch"], log["market_sent"], log["lines"], log["start"]
    began = int(start["ts"].max())  # the last (re)start before the first bar
    first_bar = int(lines["k"].min())
    have_to = archive_end()  # the end of the last archive day fetched
    touch = touch.assign(side=touch["side"].map({"buy": "down", "sell": "up"}), symbol=touch["s"])
    rep = replay(day_of(first_bar), day_of(have_to - 1))
    rep = rep[(rep["k"] >= first_bar) & (rep["k"] < have_to)]
    live = touch[touch["k"] < have_to]
    later = touch[touch["k"] >= have_to]

    # 1. lines
    cmp_rows = []
    t0 = rc.ms("2026-12-17")
    for coin in rc.TEN:
        df = rc.load_symbol(coin + "USDT", ("2026",), extra=True)
        ln = rc.lines(rc.bars15(rc.to_grid(df, t0, have_to)))
        k = t0 + np.arange(len(ln["dn"])) * rc.BAR * rc.MIN
        cmp_rows.append(
            pd.DataFrame({"k": k, "symbol": coin + "USDT", "my_dn": ln["dn"], "my_up": ln["up"]})
        )
    j = lines.merge(pd.concat(cmp_rows), on=["k", "symbol"]).dropna(subset=["my_dn"])
    line_err = np.maximum(
        (j["my_dn"] / j["dn_line"] - 1).abs(), (j["my_up"] / j["up_line"] - 1).abs()
    )

    # 2 and 3. touches against alerts
    key = ["k", "symbol", "side"]
    m = live.merge(rep, on=key, how="outer", suffixes=("_live", "_rep"), indicator=True)
    both = m[m["_merge"] == "both"].copy()
    live_only = m[m["_merge"] == "left_only"]
    rep_only = m[m["_merge"] == "right_only"].copy()
    both["minute_live"] = both["t_live"] // rc.MIN * rc.MIN
    both["same_minute"] = both["minute_live"] == both["t_rep"]
    both["lag_s"] = (
        both["t_live"] - both["t_rep"]
    ) / 1000  # live touch after the open of the replay's alert minute

    # why a replay alert has no live touch
    gaps = feed_gaps()
    sent_ok = sent[sent["k"] > 1]
    held = [
        (int(r["settled_at"]), int(r["settled_at"]) + 10 * rc.MIN + 5_000, r["s"])
        for _, r in sent_ok.iterrows()
    ]
    reasons = []
    for _, r in rep_only.iterrows():
        a, b = r["t_rep"], r["t_rep"] + rc.MIN
        why = "no outage, coin not held: see the tape check in rb_extra live"
        if any(s == r["symbol"] and lo < b and hi > r["k"] for lo, hi, s in held):
            why = "coin already held from the bar before"
        if any(lo < b and hi > a for lo, hi in gaps):
            why = "price feed was down in that minute"
        depth = (
            (r["line_rep"] - r["low0"]) / r["line_rep"] * 100
            if r["side"] == "down"
            else (r["high0"] - r["line_rep"]) / r["line_rep"] * 100
        )
        reasons.append((why, depth))
    rep_only["why"] = [w for w, _ in reasons]
    rep_only["depth_pct"] = [d for _, d in reasons]

    pd.set_option("display.width", 250)
    print(
        f"program (re)started {pd.to_datetime(began, unit='ms')}, first bar {pd.to_datetime(first_bar, unit='ms')}"
    )
    print(f"lines compared: {len(j)} coin-bars, largest difference {line_err.max() * 100:.2e}%")
    print(
        f"live touches in bars with archive data: {len(live)}; later (no archive day yet): {len(later)}"
    )
    print(f"replay alerts in the same window: {len(rep)}")
    print(
        f"live touches found by the replay: {len(both)} of {len(live)} = {len(both) / len(live):.1%}"
    )
    print(
        f"  in the same minute: {int(both['same_minute'].sum())}; lag after the minute opened, s: "
        f"median {both['lag_s'].median():.1f}, max {both['lag_s'].max():.1f}"
    )
    print(f"live touches the replay does not have: {len(live_only)}")
    if len(live_only):
        print(live_only[["k", "symbol", "side", "t_live", "line_live", "b", "a"]].to_string())
    print(f"replay alerts with no live touch: {len(rep_only)}")
    if len(rep_only):
        show = rep_only.assign(
            bar=pd.to_datetime(rep_only["k"], unit="ms"),
            minute=pd.to_datetime(rep_only["t_rep"], unit="ms"),
        )
        print(show[["bar", "minute", "symbol", "side", "line_rep", "depth_pct", "why"]].to_string())
    print(
        both.assign(bar=pd.to_datetime(both["k"], unit="ms"))[
            ["bar", "symbol", "side", "same_minute", "lag_s"]
        ].to_string()
    )

    OUT.write_text(
        json.dumps(
            {
                "window": [
                    pd.to_datetime(first_bar, unit="ms").strftime("%Y-%m-%dT%H:%MZ"),
                    pd.to_datetime(have_to - rc.MIN, unit="ms").strftime("%Y-%m-%dT%H:%MZ"),
                ],
                "lines_compared": int(len(j)),
                "line_max_diff_pct": float(line_err.max() * 100),
                "live_touches": int(len(live)),
                "live_touches_after_archive": int(len(later)),
                "replay_alerts": int(len(rep)),
                "found": int(len(both)),
                "found_same_minute": int(both["same_minute"].sum()),
                "live_only": int(len(live_only)),
                "replay_only": rep_only[["k", "symbol", "side", "depth_pct", "why"]].to_dict(
                    "records"
                ),
            },
            indent=1,
        )
    )


if __name__ == "__main__":
    main()
