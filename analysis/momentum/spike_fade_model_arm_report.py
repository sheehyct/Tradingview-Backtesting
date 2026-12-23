"""TVB-51 model arms report: the simulated $10,000 accounts, and whether the model sorted live alerts.

Reads the logs of spike_fade_model_arm.py (data/spike_fade/sandbox_model/<arm>/log-*.jsonl). The
readings, fixed 2026-12-20 before either arm had an account:

- An attempt is one life of the simulated account: from $10,000 to a pass (closed trades at $11,000),
  a fail (equity with open trades at $9,500) or still running. Days are from its first alert rated.
- Every alert is given a PAPER result whether it was traded or not, read off the logged book: in at
  the touch (a buy at the ask, a sell at the bid), out 10 minutes later at the last logged top at or
  before that instant (a buy at the bid, a sell at the ask), less 0.02% for the owner's fees. An
  alert whose book has no top in the 60 seconds before the 10-minute mark has no paper result and is
  counted as such. Paper results are what the model's sorting is read from: the same yardstick for
  the alerts it took and the ones it left.
- "Rated" = forecast above the cost. A rated alert can still go untraded (the cap, a coin already
  held); those are listed by reason.
- A trade's own result is the arm's book (fills, the owner's fee rate), per the trade_closed record.

    uv run python -m analysis.momentum.spike_fade_model_arm_report            # print
    uv run python -m analysis.momentum.spike_fade_model_arm_report --write    # also results/*.md, *.json
    uv run python -m analysis.momentum.spike_fade_model_arm_report --watch    # the no-account watch log
"""

from __future__ import annotations

import argparse
import bisect
import json
import statistics
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

from analysis.momentum.spike_fade_model_arm import BASE, FLOOR, OUT, SPECS, TARGET
from analysis.momentum.spike_fade_sandbox_report import load

RESULTS = Path(__file__).parent / "results"
HOLD_MS = 10 * 60_000
STALE_MS = 60_000
OWNER_FEE_PCT = 0.02


def when(ms: float) -> str:
    return datetime.fromtimestamp(ms / 1000, UTC).strftime("%Y-%m-%d %H:%M")


def tops_by_coin(rows: list[dict]) -> dict[str, tuple[list, list]]:
    """symbol -> (times, (bid, ask)) of the logged book, in time order."""
    got: dict[str, list] = {}
    for r in rows:
        if r["kind"] == "top":
            got.setdefault(r["s"], []).append((r.get("t") or r["ts"], float(r["b"]), float(r["a"])))
    out = {}
    for s, v in got.items():
        v.sort()
        out[s] = ([x[0] for x in v], [(x[1], x[2]) for x in v])
    return out


def paper(touch: dict, tops: dict) -> float | None:
    """The 10-minute fade of one alert off the book, in % after the owner's fees; None if unread."""
    t0 = touch.get("t") or touch["ts"]
    times, quotes = tops.get(touch["s"], ([], []))
    i = bisect.bisect_right(times, t0 + HOLD_MS) - 1
    if i < 0 or times[i] < t0 + HOLD_MS - STALE_MS:
        return None
    bid, ask = quotes[i]
    if touch["side"] == "buy":
        return (bid / float(touch["a"]) - 1) * 100 - OWNER_FEE_PCT
    return (1 - ask / float(touch["b"])) * 100 - OWNER_FEE_PCT


def build_arm(rows: list[dict]) -> dict:
    tops = tops_by_coin(rows)
    touches = [r for r in rows if r["kind"] == "touch"]
    for t in touches:
        t["paper"] = paper(t, tops)
    closed = [r for r in rows if r["kind"] == "trade_closed"]
    ended = [r for r in rows if r["kind"] == "attempt"]
    attempts: dict[int, dict] = {}
    for t in touches:
        a = attempts.setdefault(
            t["attempt"], {"attempt": t["attempt"], "first_ms": t["ts"], "alerts": 0, "traded": 0}
        )
        a["alerts"] += 1
        a["traded"] += t["why"] is None
        a["last_ms"], a["balance"] = t["ts"], t["balance"]
    for c in closed:
        if c.get("counted") and c["attempt"] in attempts:
            a = attempts[c["attempt"]]
            a["balance"] = c["balance"]
            a["closed_trades"] = a.get("closed_trades", 0) + 1
            a["won"] = a.get("won", 0) + (c["pnl"] > 0)
    for e in ended:
        a = attempts.setdefault(e["attempt"], {"attempt": e["attempt"], "alerts": 0, "traded": 0})
        a.update(outcome=e["outcome"], end_ms=e["at_ms"], balance=e["closed"], low=e["low"])
        a["equity"] = e["equity"]
    return {
        "touches": touches,
        "attempts": [attempts[k] for k in sorted(attempts)],
        "skips": dict(Counter(t["why"] for t in touches if t["why"] is not None)),
        "pnl": [c["pnl"] for c in closed],
    }


def sorting(touches: list[dict], cost: float) -> list[dict]:
    """Paper results of the alerts the model rated against the ones it did not."""
    out = []
    for label, pick in (
        ("forecast above the cost", lambda t: t["forecast"] > cost),
        ("forecast at or under the cost", lambda t: t["forecast"] <= cost),
    ):
        group = [t for t in touches if pick(t)]
        read = [t["paper"] for t in group if t["paper"] is not None]
        out.append(
            {
                "group": label,
                "alerts": len(group),
                "read": len(read),
                "avg_pct": statistics.fmean(read) if read else None,
                "median_pct": statistics.median(read) if read else None,
                "in_profit": sum(x > 0 for x in read),
                "moments": len({(t["k"], t["side"]) for t in group}),
            }
        )
    return out


def build(out: Path = OUT, names: tuple[str, ...] | None = None, cost: float = 0.032) -> dict:
    report = {"arms": {}, "cost_pct": cost}
    for name in names or tuple(s.name for s in SPECS):
        rows = load(out / name)
        if rows:
            report["arms"][name] = build_arm(rows)
    first = next(iter(report["arms"].values()), None)
    report["sorting"] = sorting(first["touches"], cost) if first else []
    return report


def account_lines(report: dict, alerts: str = "alerts rated") -> list[str]:
    """Each arm's alerts, skips, attempts and closed trades."""
    lines = []
    for name, arm in report["arms"].items():
        t = arm["touches"]
        traded = sum(x["why"] is None for x in t)
        lines.append(f"{name}: {len(t)} {alerts}, {traded} traded")
        if arm["skips"]:
            lines.append(
                "  not traded: "
                + ", ".join(f"{n} {why}" for why, n in sorted(arm["skips"].items()))
            )
        for a in arm["attempts"]:
            state = a.get("outcome", "running").upper()
            span = ""
            if "first_ms" in a:
                end = a.get("end_ms") or a.get("last_ms") or a["first_ms"]
                span = f", {when(a['first_ms'])} UTC, {(end - a['first_ms']) / 86_400_000:.1f} days"
            low = f", lowest equity ${a['low']:,.2f}" if "low" in a else ""
            lines.append(
                f"  attempt {a['attempt']} {state}: ${BASE:,.0f} to ${a.get('balance', BASE):,.2f}"
                f" (floor ${FLOOR:,.0f}, target ${TARGET:,.0f}){low}; {a['traded']} trades sent,"
                f" {a.get('closed_trades', 0)} closed, {a.get('won', 0)} in profit{span}"
            )
        if arm["pnl"]:
            lines.append(
                f"  closed trades: {len(arm['pnl'])}, total ${sum(arm['pnl']):+,.2f},"
                f" worst ${min(arm['pnl']):+,.2f}, best ${max(arm['pnl']):+,.2f}"
            )
    return lines


def summary(report: dict) -> list[str]:
    if not report["arms"]:
        return ["No model arm log yet."]
    lines = account_lines(report)
    lines.append("")
    lines.append(
        f"Did the model sort the alerts? Paper 10-minute fade off the book, every alert, after"
        f" {OWNER_FEE_PCT}% fees:"
    )
    for g in report["sorting"]:
        if not g["read"]:
            lines.append(f"  {g['group']:30} {g['alerts']} alerts, none readable yet")
            continue
        lines.append(
            f"  {g['group']:30} {g['alerts']} alerts in {g['moments']} moments, {g['read']} read:"
            f" {g['in_profit']} in profit, average {g['avg_pct']:+.3f}%, middle {g['median_pct']:+.3f}%"
        )
    lines.append(
        "  (alerts in one moment move together: count moments, not alerts, when judging this.)"
    )
    return lines


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--watch", action="store_true", help="read the no-account watch log instead")
    args = ap.parse_args(argv)
    report = build(OUT / "watch", (SPECS[0].name,)) if args.watch else build()
    text = summary(report)
    print(chr(10).join(text))
    if args.write and not args.watch:
        RESULTS.mkdir(exist_ok=True)
        (RESULTS / "spike_fade_model_arm.md").write_text(
            "# Spike fade: the model arms\n\n```\n" + chr(10).join(text) + "\n```\n",
            encoding="utf-8",
            newline="",
        )
        slim = {
            "cost_pct": report["cost_pct"],
            "sorting": report["sorting"],
            "arms": {
                n: {"attempts": a["attempts"], "skips": a["skips"], "alerts": len(a["touches"])}
                for n, a in report["arms"].items()
            },
        }
        (RESULTS / "spike_fade_model_arm.json").write_text(
            json.dumps(slim, indent=1) + "\n", encoding="utf-8", newline=""
        )


if __name__ == "__main__":
    main()
