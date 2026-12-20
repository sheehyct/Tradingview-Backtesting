"""TVB-51 exit replay and drift readout: the sandbox trades, re-read on the book the runners logged.

Reads the same logs as the two sandbox reports and places no order. Exploratory, no prereg.

    uv run python -m analysis.momentum.spike_fade_exit_replay            # print
    uv run python -m analysis.momentum.spike_fade_exit_replay --write    # also results/*.md and *.json

WHY (owner, 2026-12-20): watching the first trades he asked whether a stop set once a trade is up
0.2% to 0.3% would keep what the timed exit gives back, with the 10-minute exit staying in place when
nothing else fires, and said the hold that works "would likely change over time". Both readings were
approved for the close-out report.

THE TRADES  every closed entry of the four sandbox arms (near_market, the TVB-49 resting limit,
far_market, far_limit); probe trades are left out. Each arm is read on its own log.

THE PATH  from the entry fill to 10 minutes later, every best bid / ask the runner logged for that
coin. A buy is valued at the bid and a sell at the ask (the price a market exit would get), as a
percent of the entry price, before fees. `gap_s` is the longest stretch with no logged book.

EXCURSIONS  best = the highest point of the path, worst = the lowest, each with its seconds after the
fill; given back = best minus the result of the trade as it was actually closed. The best point is
known only afterwards: it is a description, not an exit that could have been taken.

THE RULES  fixed on 2026-12-20 after the first 32 near_market trades (5 moments) had been read with
this same list; every later trade is read against the list unchanged. Each rule is added to the trade
as run: if it never fires, the trade keeps its actual timed exit.
- lock: once the path reaches `arm`, a stop sits at `lock`.
- trail: once the path reaches `arm`, a stop follows `trail` under the highest point since entry.
- target: out the first time the path reaches `target`.
- stop: out the first time the path is at or under `stop`.
A rule's exit is a market order filled at the first logged price at or through its level, so a jump
past a stop is paid and a jump past a target is kept. A stop cannot fire on the tick that arms it.
Not modelled: the delay between the trigger and the fill (0.4 to 6 s on the entries so far), and
the exit of a resting target order (a target is read as a market order).

MOMENTS  coins spike together, so trades are not independent. A moment = one 15-minute bar and side.
Every average is shown with the count of moments, and each rule's change is listed moment by moment.

DRIFT  the moments in time order: how many trades, the result, the best point and when it came, what
was given back. Then the same by UTC day and side. It is a readout; nothing is fitted or tested.
"""

import argparse
import bisect
import json
import statistics
from dataclasses import dataclass
from pathlib import Path

from analysis.momentum import spike_fade_sandbox as sb
from analysis.momentum.spike_fade_arms import OUT, PROBE_K_MAX
from analysis.momentum.spike_fade_arms_report import Book, usd, when
from analysis.momentum.spike_fade_sandbox_report import load

RESULTS = Path(__file__).parent / "results"
HOLD_MS = 600_000
BAR_MS = 900_000
# (name, the folder of its log; None is the TVB-49 runner's folder)
ARM_LOGS = (
    ("near_market", "near_market"),
    ("near_limit (TVB-49)", None),
    ("far_market", "far_market"),
    ("far_limit", "far_limit"),
)


@dataclass(frozen=True)
class Rule:
    name: str
    arm: float | None = None
    lock: float | None = None
    trail: float | None = None
    target: float | None = None
    stop: float | None = None


RULES = (
    Rule("reach +0.2%, stop at breakeven", arm=0.2, lock=0.0),
    Rule("reach +0.2%, stop at +0.1%", arm=0.2, lock=0.1),
    Rule("reach +0.3%, stop at +0.1%", arm=0.3, lock=0.1),
    Rule("reach +0.3%, stop at +0.2%", arm=0.3, lock=0.2),
    Rule("reach +0.3%, stop at +0.25%", arm=0.3, lock=0.25),
    Rule("reach +0.5%, stop at +0.3%", arm=0.5, lock=0.3),
    Rule("reach +0.2%, trail 0.15% under the peak", arm=0.2, trail=0.15),
    Rule("reach +0.3%, trail 0.15% under the peak", arm=0.3, trail=0.15),
    Rule("reach +0.3%, trail 0.25% under the peak", arm=0.3, trail=0.25),
    Rule("take profit at +0.2%", target=0.2),
    Rule("take profit at +0.3%", target=0.3),
    Rule("take profit at +0.5%", target=0.5),
    Rule("stop-loss at -0.5%", stop=-0.5),
    Rule("stop-loss at -0.75%", stop=-0.75),
    Rule("stop-loss at -1.0%", stop=-1.0),
)


def path_of(tops: list[tuple], side: str, entry: float, t0: float) -> list[tuple[float, float]]:
    """(seconds after the fill, open result in %) for every logged book inside the hold."""
    lo = bisect.bisect_left(tops, (t0, float("-inf"), float("-inf")))
    hi = bisect.bisect_right(tops, (t0 + HOLD_MS, float("inf"), float("inf")))
    sign = 1 if side == "buy" else -1
    return [
        ((t - t0) / 1000, sign * ((bid if side == "buy" else ask) - entry) / entry * 100)
        for t, bid, ask in tops[lo:hi]
    ]


def excursion(path: list[tuple[float, float]]) -> dict | None:
    if not path:
        return None
    best = max(path, key=lambda x: x[1])
    worst = min(path, key=lambda x: x[1])
    times = [0.0] + [s for s, _ in path] + [HOLD_MS / 1000]
    return {
        "best": best[1],
        "best_s": best[0],
        "worst": worst[1],
        "worst_s": worst[0],
        "ticks": len(path),
        "gap_s": max(b - a for a, b in zip(times, times[1:], strict=False)),
    }


def apply_rule(
    path: list[tuple[float, float]], as_run: float, rule: Rule
) -> tuple[float, float, str]:
    """(result in %, seconds held, why) of the trade with this rule added to its timed exit."""
    armed, peak = False, float("-inf")
    for s, r in path:
        if rule.stop is not None and r <= rule.stop:
            return r, s, "stop"
        if rule.target is not None and r >= rule.target:
            return r, s, "target"
        peak = max(peak, r)
        if rule.arm is None:
            continue
        if not armed:
            armed = r >= rule.arm
            continue
        level = rule.lock if rule.trail is None else peak - rule.trail
        if r <= level:
            return r, s, "lock"
    return as_run, HOLD_MS / 1000, "time"


def trades_of(book: Book, arm: str) -> list[dict]:
    out = []
    for cid in book.entries:
        parts = cid.split("-")
        if len(parts) != 4 or not parts[1].isdigit() or int(parts[1]) < PROBE_K_MAX:
            continue
        k, symbol, side = int(parts[1]), parts[2], "buy" if parts[3] == "b" else "sell"
        tr = book.trade(symbol, side, cid)
        if not tr or not tr.get("closed"):
            continue
        path = path_of(book.tops.get(symbol, []), side, tr["entry"], tr["entry_t"])
        ex = excursion(path)
        if ex is None:
            continue
        out.append(
            {
                "arm": arm,
                "k": k,
                "symbol": symbol,
                "side": side,
                "entry_t": tr["entry_t"],
                "as_run": tr["gross_pct"],
                "given_back": ex["best"] - tr["gross_pct"],
                **ex,
                "rules": {r.name: apply_rule(path, tr["gross_pct"], r) for r in RULES},
            }
        )
    return sorted(out, key=lambda x: x["entry_t"])


def build(out: Path = OUT, tvb49: Path = sb.OUT) -> dict:
    return {
        arm: trades_of(Book(load(tvb49 if folder is None else out / folder)), arm)
        for arm, folder in ARM_LOGS
    }


def moments(trades: list[dict]) -> dict[tuple, list[dict]]:
    out: dict[tuple, list[dict]] = {}
    for t in trades:
        out.setdefault((t["k"], t["side"]), []).append(t)
    return dict(sorted(out.items()))


def mean(xs: list[float]) -> float:
    return statistics.fmean(xs) if xs else float("nan")


def excursion_lines(trades: list[dict]) -> list[str]:
    lines = []
    for label, part in (
        ("all", trades),
        ("buys", [t for t in trades if t["side"] == "buy"]),
        ("sells", [t for t in trades if t["side"] == "sell"]),
    ):
        if not part:
            continue
        first = sum(t["worst_s"] < t["best_s"] for t in part)
        lines.append(
            f"  {label:5} {len(part):3d} trades in {len(moments(part)):2d} moments:"
            f" result {mean([t['as_run'] for t in part]):+.3f}%"
            f" (${usd(mean([t['as_run'] for t in part])):+.2f}),"
            f" in profit {sum(t['as_run'] > 0 for t in part)};"
            f" best {mean([t['best'] for t in part]):+.3f}% at"
            f" {statistics.median([t['best_s'] for t in part]):.0f} s (middle);"
            f" worst {mean([t['worst'] for t in part]):+.3f}% at"
            f" {statistics.median([t['worst_s'] for t in part]):.0f} s;"
            f" given back {mean([t['given_back'] for t in part]):.3f}%;"
            f" worst came first on {first}"
        )
    reach = "  best point reached: " + "; ".join(
        f"+{x}% on {sum(t['best'] >= x for t in trades)}" for x in (0.1, 0.2, 0.3, 0.5, 1.0)
    )
    gaps = sum(t["gap_s"] > 30 for t in trades)
    return [
        *lines,
        f"{reach} of {len(trades)}",
        f"  trades with over 30 s of no logged book: {gaps}",
    ]


def rule_lines(trades: list[dict]) -> list[str]:
    ms = moments(trades)
    head = (
        f"  {'rule':41}{'avg %':>8}{'per $500':>10}{'in profit':>10}{'buys %':>8}{'sells %':>9}"
        f"{'fired':>6}{'better':>7}{'worse':>6}  change by moment, in time order"
    )
    base = [t["as_run"] for t in trades]
    rows = [
        f"  {'10-minute exit only (as run)':41}{mean(base):+8.3f}{usd(mean(base)):+10.2f}"
        f"{sum(x > 0 for x in base):10d}"
        f"{mean([t['as_run'] for t in trades if t['side'] == 'buy']):+8.3f}"
        f"{mean([t['as_run'] for t in trades if t['side'] == 'sell']):+9.3f}"
    ]
    for rule in RULES:
        res = [t["rules"][rule.name][0] for t in trades]
        buys = [t["rules"][rule.name][0] for t in trades if t["side"] == "buy"]
        sells = [t["rules"][rule.name][0] for t in trades if t["side"] == "sell"]
        fired = sum(t["rules"][rule.name][2] != "time" for t in trades)
        better = sum(t["rules"][rule.name][0] > t["as_run"] + 1e-9 for t in trades)
        worse = sum(t["rules"][rule.name][0] < t["as_run"] - 1e-9 for t in trades)
        change = " ".join(
            f"{mean([t['rules'][rule.name][0] - t['as_run'] for t in m]):+.2f}" for m in ms.values()
        )
        rows.append(
            f"  {rule.name:41}{mean(res):+8.3f}{usd(mean(res)):+10.2f}{sum(x > 0 for x in res):10d}"
            f"{mean(buys):+8.3f}{mean(sells):+9.3f}{fired:6d}{better:7d}{worse:6d}  {change}"
        )
    return [head, *rows]


def drift_lines(trades: list[dict]) -> list[str]:
    lines = [
        f"  {'moment (UTC)':22}{'side':5}{'trades':>7}{'result %':>10}{'in profit':>10}{'best %':>8}"
        f"{'best at s':>10}{'worst %':>9}{'given back':>11}"
    ]

    def row(label: str, side: str, m: list[dict]) -> str:
        return (
            f"  {label:22}{side:5}{len(m):7d}{mean([t['as_run'] for t in m]):+10.3f}"
            f"{sum(t['as_run'] > 0 for t in m):10d}{mean([t['best'] for t in m]):+8.3f}"
            f"{statistics.median([t['best_s'] for t in m]):10.0f}{mean([t['worst'] for t in m]):+9.3f}"
            f"{mean([t['given_back'] for t in m]):11.3f}"
        )

    for (k, side), m in moments(trades).items():
        lines.append(row(when(k)[:16], side, m))
    days: dict[tuple, list[dict]] = {}
    for t in trades:
        days.setdefault((when(t["k"])[:10], t["side"]), []).append(t)
    lines.append("  by UTC day:")
    for (day, side), m in sorted(days.items()):
        lines.append(row(f"{day} ({len(moments(m))} moments)", side, m))
    return lines


def summary(report: dict) -> list[str]:
    lines = []
    for arm, trades in report.items():
        lines.append(
            f"{arm.upper()}: {len(trades)} closed trades in {len(moments(trades))} moments"
        )
        if not trades:
            lines.append("")
            continue
        lines += ["  EXCURSIONS inside the 10-minute hold, before fees", *excursion_lines(trades)]
        lines += ["  EXIT RULES added to the timed exit, before fees", *rule_lines(trades)]
        lines += ["  DRIFT", *drift_lines(trades), ""]
    return lines


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split(chr(10))[0])
    ap.add_argument("--write", action="store_true", help="also write results/*.md and *.json")
    args = ap.parse_args(argv)
    report = build()
    lines = summary(report)
    print(chr(10).join(lines))
    if args.write:
        RESULTS.mkdir(parents=True, exist_ok=True)
        (RESULTS / "spike_fade_exit_replay.json").write_text(
            json.dumps(report, indent=1), encoding="utf-8"
        )
        body = ["# TVB-51 exit replay and drift readout", "", "```", *lines, "```", ""]
        (RESULTS / "spike_fade_exit_replay.md").write_text(chr(10).join(body), encoding="utf-8")


if __name__ == "__main__":
    main()
