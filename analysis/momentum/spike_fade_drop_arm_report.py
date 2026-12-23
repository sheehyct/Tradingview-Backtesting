"""TVB-59 drop arms report: the two simulated $10,000 accounts, and what the loss switch did.

Reads the logs of spike_fade_drop_arm.py (data/spike_fade/sandbox_drops/<arm>/log-*.jsonl). The readings,
fixed 2026-12-23 before either arm had sent an order:

- Accounts, attempts and closed trades exactly as in the model arms' report, but for one word: an alert is
  "traded" only when its buy FILLED (MFP's answer said so, or the account stream showed the fill). A buy
  that was sent and never shown as filled is listed under "not traded" as "sent, no fill seen"; each
  account's "trades sent" still counts it. (Changed 2026-12-23, TVB-60, before either arm had sent an
  order: the model arms' report calls a sent order traded.)
- Readings: every alert's ten-minute result as the switch reads it (middle to middle, less 0.045%), from the
  first arm's log, bought or not. An alert with no reading is counted as such. Alerts of one bar move
  together: count bars, not alerts, when judging an average.
- The switch: when it went on and off, and the readings of the alerts it refused. A good average there is
  what the insurance cost; a bad one is what it saved.
- Close tries: how many closes needed more than one, and the most any needed.
- What 28 days looked like on history (packet section 13, starts on every day): without the switch a middle
  of +$226, 90% of months between -$191 and +$880, 15% losing; with it +$159, -$163 to +$533, 20% losing.
  The switch account ended behind in 73% of months. One month inside those ranges says little either way.

    uv run python -m analysis.momentum.spike_fade_drop_arm_report
    uv run python -m analysis.momentum.spike_fade_drop_arm_report --folder <a copy of sandbox_drops>
"""

from __future__ import annotations

import argparse
import statistics
from collections import Counter
from pathlib import Path

from analysis.momentum.spike_fade_drop_arm import OUT, SPECS
from analysis.momentum.spike_fade_model_arm_report import account_lines, build_arm, when
from analysis.momentum.spike_fade_sandbox_report import load


def switch_spells(readings: list[dict]) -> list[tuple[int, int]]:
    """(on, off) in ms: a bad reading while the switch is on moves the end, it does not start a new one."""
    out: list[tuple[int, int]] = []
    for r in readings:
        if not r.get("bad") or not r.get("pause_until"):
            continue
        if out and r["ts"] < out[-1][1]:
            out[-1] = (out[-1][0], r["pause_until"])
        else:
            out.append((r["ts"], r["pause_until"]))
    return out


def average(rows: list[dict]) -> dict:
    pct = [r["pct"] for r in rows if r.get("pct") is not None]
    return {
        "alerts": len(rows),
        "bars": len({r["k"] for r in rows}),
        "read": len(pct),
        "average": statistics.fmean(pct) if pct else None,
        "worst": min(pct) if pct else None,
        "in_profit": sum(x > 0 for x in pct),
    }


NO_FILL = "sent, no fill seen"


def filled_only(arm: dict, rows: list[dict]) -> dict:
    """An alert whose buy was sent and never shown as filled is moved to "not traded"."""
    sent = {(r.get("k"), r.get("s")): r for r in rows if r["kind"] == "market_sent"}
    shown = {r.get("client_order_id") for r in rows if r["kind"] == "fill"}
    for t in arm["touches"]:
        if t["why"] is None:
            order = sent.get((t["k"], t["s"]), {})
            if order.get("order_status") != "filled" and order.get("cid") not in shown:
                t["why"] = NO_FILL
    arm["skips"] = dict(Counter(t["why"] for t in arm["touches"] if t["why"] is not None))
    return arm


def build(out: Path = OUT) -> dict:
    rep: dict = {"arms": {}, "readings": None, "switch": None, "closes": {}}
    for spec in SPECS:
        rows = load(out / spec.name)
        if not rows:
            continue
        rep["arms"][spec.name] = filled_only(build_arm(rows), rows)
        read = [r for r in rows if r["kind"] == "reading"]
        tries = [r["attempt"] + 1 for r in rows if r["kind"] == "close"]
        rep["closes"][spec.name] = {"again": tries.count(2), "most": max(tries, default=0)}
        if rep["readings"] is None:
            rep["readings"] = average(read)
        if spec.switch:
            refused = [r for r in read if r.get("why") == "loss switch on"]
            rep["switch"] = {"spells": switch_spells(read), "refused": average(refused)}
    return rep


def line(label: str, a: dict) -> str:
    if not a["read"]:
        return f"{label}: {a['alerts']} alerts, none read yet"
    return (
        f"{label}: {a['alerts']} alerts in {a['bars']} bars, {a['read']} read: average"
        f" {a['average']:+.3f}%, worst {a['worst']:+.2f}%, {a['in_profit']} in profit"
    )


def summary(rep: dict) -> list[str]:
    if not rep["arms"]:
        return ["No drop arm log yet."]
    lines = account_lines(rep, "drop alerts")
    lines += ["", line("Every drop, ten minutes on", rep["readings"])]
    if rep["switch"]:
        spells = rep["switch"]["spells"]
        lines.append(f"Loss switch: on {len(spells)} times")
        lines += [f"  {when(a)} to {when(b)} UTC" for a, b in spells]
        if rep["switch"]["refused"]["alerts"]:
            lines.append("  " + line("refused while on", rep["switch"]["refused"]))
    for name, c in rep["closes"].items():
        lines.append(f"{name}: {c['again']} closes needed another try, at most {c['most']} tries")
    return lines


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--folder", type=Path, default=OUT)
    print(chr(10).join(summary(build(ap.parse_args(argv).folder))))


if __name__ == "__main__":
    main()
