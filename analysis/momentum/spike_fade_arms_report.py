"""TVB-50 pair report: the market order at the alert against the limit resting at the same line.

Reads the arms' logs (spike_fade_arms.py, data/spike_fade/sandbox_arms/<arm>/log-*.jsonl) and, for the
near pair, the TVB-49 runner's log. What is counted was fixed in spike_fade_arms.py's docstring before
any order was sent ("WHAT THE REPORT WILL COUNT"). Building it forced these readings, written
2026-12-19 while every arm's log still held no touch:

- Times are MFP's: a touch is timed by its book, a fill by the fill's own time.
- "Resting at the touch": MFP accepted the order at or before the touch and it had not ended by then.
- "The mark reached the line": a logged mark price, while the order rested, at or beyond the order's
  price (at or below a buy, at or above a sell). Marks are logged only near a line, so the wording is
  "no logged mark reached it", never "the mark did not".
- A trade's exit: the reduce-only fills on that coin after the entry fill, up to the entry's size.
- Holds read off the book: the last logged top at or before the entry fill plus 1, 2, 3, 5, 10 and 15
  minutes, used only if it is at most 60 seconds old (these books change many times a minute, so an
  older one means a gap in the log). A long is valued at the bid, a short at the ask.
- Dollars are on $500: a result in % of the entry price, times $500. Fees charged are MFP's own, per
  $500 of entry notional; the owner's rate is 0.01% a fill, 0.02% a round trip.
- A limit fill on a bar, coin and side with no touch in the market arm's log is listed on its own
  line, never dropped.

    uv run python -m analysis.momentum.spike_fade_arms_report            # print
    uv run python -m analysis.momentum.spike_fade_arms_report --write    # also results/*.md, *.json
"""

from __future__ import annotations

import argparse
import bisect
import json
import statistics
from datetime import UTC, datetime
from pathlib import Path

from analysis.momentum import spike_fade_sandbox as sb
from analysis.momentum.spike_fade_arms import ARMS, OUT, PROBE_K_MAX
from analysis.momentum.spike_fade_sandbox_report import TERMINAL, load

RESULTS = Path(__file__).parent / "results"
HOLDS = (1, 2, 3, 5, 10, 15)
STALE_MS = 60_000
OWNER_FEE_PCT = 0.02  # 0.01% a fill, in and out
MIN_FOR_AVERAGES = 20
ARM = {a.name: a for a in ARMS}
# (label, the market arm, the limit arm; None is the TVB-49 runner)
PAIRS = (("far", "far_market", "far_limit"), ("near", "near_market", None))


def usd(pct: float) -> float:
    return pct / 100 * sb.NOTIONAL


def when(ms: float) -> str:
    return datetime.fromtimestamp(ms / 1000, UTC).strftime("%Y-%m-%d %H:%M:%S")


class Book:
    """One runner's log, keyed the ways a pair needs."""

    def __init__(self, rows: list[dict]):
        self.tops: dict[str, list[tuple]] = {}
        self.marks: dict[str, list[tuple]] = {}
        self.entries: dict[str, list[dict]] = {}
        self.exits: dict[str, list[dict]] = {}
        self.ended: dict[str, tuple] = {}
        self.placed: dict[str, dict] = {}
        self.sent: dict[str, dict] = {}
        self.touches: list[dict] = []
        seen = set()
        for r in rows:
            kind = r["kind"]
            if kind == "top":
                t = r.get("t") or r["ts"]
                self.tops.setdefault(r["s"], []).append((t, float(r["b"]), float(r["a"])))
            elif kind == "mark" and r.get("p") is not None:
                self.marks.setdefault(r["s"], []).append((r.get("t") or r["ts"], float(r["p"])))
            elif kind == "fill":
                key = r.get("id") or (r.get("client_order_id"), r.get("time"), r.get("size"))
                if key in seen:
                    continue
                seen.add(key)
                if r.get("reduce_only"):
                    self.exits.setdefault(r.get("market_id"), []).append(r)
                else:
                    self.entries.setdefault(r.get("client_order_id") or "", []).append(r)
            elif kind == "order" and r.get("event") in TERMINAL:
                self.ended.setdefault(r.get("id"), (r["event"], r.get("t") or r["ts"]))
            elif kind == "placed":
                self.placed.setdefault(r["cid"], r)
            elif kind == "market_sent":
                self.sent.setdefault(r["cid"], r)
            elif kind == "touch" and r["k"] >= PROBE_K_MAX:
                self.touches.append(r)
        for series in (*self.tops.values(), *self.marks.values()):
            series.sort()
        for fills in self.exits.values():
            fills.sort(key=fill_time)

    def trade(self, symbol: str, side: str, cid: str) -> dict | None:
        """The entry under this id and the reduce-only fills that closed it; None with no entry."""
        fills = self.entries.get(cid)
        if not fills:
            return None
        size = sum(float(f["size"]) for f in fills)
        entry = sum(float(f["price"]) * float(f["size"]) for f in fills) / size
        t0 = min(fill_time(f) for f in fills)
        notional = entry * size
        fees = sum(float(f.get("fee") or 0) for f in fills)
        sign = 1 if side == "buy" else -1
        out = {"entry": entry, "entry_t": t0, "size": size, "holds": {}}
        tops = self.tops.get(symbol, [])
        for m in HOLDS:
            at = t0 + m * 60_000
            i = bisect.bisect_right(tops, (at, float("inf"), float("inf"))) - 1
            if i >= 0 and at - tops[i][0] <= STALE_MS:
                px = tops[i][1] if side == "buy" else tops[i][2]
                out["holds"][m] = sign * (px - entry) / entry * 100
        closed, got = [], 0.0
        for f in self.exits.get(f"binance|{symbol}", []):
            if fill_time(f) > t0 and got < size * 0.999:
                closed.append(f)
                got += float(f["size"])
        if not closed or got < size * 0.999:
            return out | {"closed": False}
        exit_ = sum(float(f["price"]) * float(f["size"]) for f in closed) / got
        fees += sum(float(f.get("fee") or 0) for f in closed)
        gross = sign * (exit_ - entry) / entry * 100
        return out | {
            "closed": True,
            "exit": exit_,
            "held_s": (max(fill_time(f) for f in closed) - t0) / 1000,
            "gross_pct": gross,
            "gross_usd": usd(gross),
            "fees_usd": fees / notional * sb.NOTIONAL,
            "net_charged_usd": usd(gross) - fees / notional * sb.NOTIONAL,
            "net_owner_usd": usd(gross - OWNER_FEE_PCT),
        }


def fill_time(f: dict) -> float:
    return f.get("time") or f.get("t") or f["ts"]


def market_route(book: Book, t: dict, prefix: str) -> dict:
    side, line = t["side"], float(t["line"])
    if t.get("why"):
        return {"state": "not traded", "why": t["why"]}
    cid = sb.order_id_for(t["k"], t["s"], side, prefix)
    sent = book.sent.get(cid)
    trade = book.trade(t["s"], side, cid)
    if trade is None:
        if sent is None:
            return {"state": "no order logged"}
        why = sent.get("code") or sent.get("order_status") or f"status {sent.get('status')}"
        return {"state": "missed", "why": why}
    sign = 1 if side == "buy" else -1  # worse than the line is positive
    mid = (float(t["b"]) + float(t["a"])) / 2
    vs_line = sign * (trade["entry"] - line) / line * 100
    return {
        "state": "filled",
        "vs_line_pct": vs_line,
        "vs_line_usd": usd(vs_line),
        "vs_mid_pct": sign * (trade["entry"] - mid) / mid * 100,
        "delay_ms": trade["entry_t"] - (t.get("t") or t["ts"]),
        "trade": trade,
    }


def limit_route(book: Book, t: dict, prefix: str) -> dict:
    side, at = t["side"], t.get("t") or t["ts"]
    cid = sb.order_id_for(t["k"], t["s"], side, prefix)
    p = book.placed.get(cid)
    if p is None or p.get("status") not in (200, 201) or not p.get("id"):
        return {"state": "no order", "why": (p or {}).get("code") or "none placed on this bar"}
    how, t_end = book.ended.get(p["id"], ("expired", p["k"] + sb.BAR - sb.GTD_MARGIN_MS))
    trade = book.trade(t["s"], side, cid)
    resting = p["acked"] <= at < (trade["entry_t"] if trade else t_end)
    out = {"price": p["price"], "resting_at_touch": resting}
    if trade:
        return out | {
            "state": "filled",
            "fill_after_touch_ms": trade["entry_t"] - at,
            "trade": trade,
        }
    marks = [x for x in book.marks.get(t["s"], []) if p["acked"] <= x[0] <= t_end]
    reached = any(x[1] <= p["price"] if side == "buy" else x[1] >= p["price"] for x in marks)
    return out | {"state": "not filled", "end": how, "mark_reached": reached, "marks": len(marks)}


def build_pair(market: Book, limit: Book, market_prefix: str, limit_prefix: str) -> dict:
    rows = []
    for t in sorted(market.touches, key=lambda x: x.get("t") or x["ts"]):
        m = market_route(market, t, market_prefix)
        lim = limit_route(limit, t, limit_prefix)
        row = {
            "k": t["k"],
            "symbol": t["s"],
            "side": t["side"],
            "line": float(t["line"]),
            "t": t.get("t") or t["ts"],
            "after_open_s": ((t.get("t") or t["ts"]) - t["k"]) / 1000,
            "market": m,
            "limit": lim,
        }
        a, b = m.get("trade") or {}, lim.get("trade") or {}
        if a.get("closed") and b.get("closed"):
            row["limit_minus_market_usd"] = b["gross_usd"] - a["gross_usd"]
        rows.append(row)
    touched = {(r["k"], r["symbol"], r["side"]) for r in rows}
    alone = []
    for cid, p in limit.placed.items():
        side = "buy" if cid.endswith("-b") else "sell"
        symbol = cid.split("-")[2]
        if p["k"] >= PROBE_K_MAX and cid in limit.entries and (p["k"], symbol, side) not in touched:
            alone.append(
                {
                    "cid": cid,
                    "symbol": symbol,
                    "side": side,
                    "trade": limit.trade(symbol, side, cid),
                }
            )
    return {"touches": rows, "limit_fills_without_a_touch": alone}


def build(out: Path = OUT, tvb49: Path = sb.OUT) -> dict:
    report = {}
    for label, market_arm, limit_arm in PAIRS:
        market = Book(load(out / market_arm))
        if limit_arm is None:
            limit, limit_prefix = Book(load(tvb49)), sb.PREFIX
        else:
            limit, limit_prefix = Book(load(out / limit_arm)), ARM[limit_arm].prefix
        report[label] = build_pair(market, limit, ARM[market_arm].prefix, limit_prefix)
    return report


def money(x: float) -> str:
    return f"{'-' if x < 0 else '+'}${abs(x):.2f}"


def trade_text(tr: dict | None) -> str:
    if not tr:
        return ""
    if not tr.get("closed"):
        return f"in at {tr['entry']:.8g}, still open"
    return (
        f"in {tr['entry']:.8g}, out {tr['exit']:.8g} after {tr['held_s'] / 60:.1f} min:"
        f" {money(tr['gross_usd'])} before fees, {money(tr['net_charged_usd'])} with the fees charged,"
        f" {money(tr['net_owner_usd'])} at 0.01% a fill"
    )


def row_text(r: dict) -> list[str]:
    m, lim = r["market"], r["limit"]
    head = (
        f"{when(r['t'])} UTC  {r['symbol']} {r['side']} at the line {r['line']:.8g}"
        f" ({r['after_open_s']:.0f} s into the bar)"
    )
    if m["state"] == "filled":
        worse = "worse" if m["vs_line_pct"] >= 0 else "better"
        mt = (
            f"filled {m['delay_ms'] / 1000:.2f} s after the touch, {abs(m['vs_line_pct']):.3f}%"
            f" (${abs(m['vs_line_usd']):.2f}) {worse} than the line, {m['vs_mid_pct']:+.3f}% from the"
            f" mid at the touch; {trade_text(m['trade'])}"
        )
    else:
        mt = m["state"] + (f" ({m['why']})" if m.get("why") else "")
    if lim["state"] == "filled":
        lt = f"filled {lim['fill_after_touch_ms'] / 1000:.2f} s after the touch; {trade_text(lim['trade'])}"
    elif lim["state"] == "not filled":
        mark = "a logged mark reached it" if lim["mark_reached"] else "no logged mark reached it"
        rest = "resting at the touch" if lim["resting_at_touch"] else "not resting at the touch"
        lt = f"not filled ({rest}, ended {lim['end']}; {mark}, {lim['marks']} marks logged)"
    else:
        lt = f"{lim['state']} ({lim['why']})"
    lines = [head, f"    market: {mt}", f"    limit:  {lt}"]
    for name, route in (("market", m), ("limit", lim)):
        holds = (route.get("trade") or {}).get("holds") or {}
        if holds:
            cells = "  ".join(f"{k}m {v:+.3f}%" for k, v in holds.items())
            lines.append(f"    {name} entry valued on the book: {cells}")
    if "limit_minus_market_usd" in r:
        lines.append(f"    limit minus market, before fees: {money(r['limit_minus_market_usd'])}")
    return lines


def averages(rows: list[dict]) -> list[str]:
    filled = [r for r in rows if r["market"]["state"] == "filled"]
    both = [r for r in rows if "limit_minus_market_usd" in r]
    missed = [
        r["market"]["trade"]["gross_usd"]
        for r in filled
        if r["limit"]["state"] != "filled" and r["market"]["trade"].get("closed")
    ]
    out = []
    if filled:
        slip = [r["market"]["vs_line_pct"] for r in filled]
        late = [r["market"]["delay_ms"] / 1000 for r in filled]
        out.append(
            f"market fills {len(filled)}: against the line, average {statistics.mean(slip):+.3f}%"
            f" (middle {statistics.median(slip):+.3f}%), positive is worse; delay middle"
            f" {statistics.median(late):.2f} s"
        )
    if both:
        d = [r["limit_minus_market_usd"] for r in both]
        out.append(
            f"both routes traded {len(both)}: limit minus market, average {money(statistics.mean(d))}"
        )
    if missed:
        out.append(
            f"touches the limit missed {len(missed)}: the market route averaged"
            f" {money(statistics.mean(missed))} on them before fees"
        )
    return out


def summary(report: dict) -> list[str]:
    lines = []
    for label, market_arm, limit_arm in PAIRS:
        pair = report[label]
        rows = pair["touches"]
        lim_name = "the TVB-49 arm" if limit_arm is None else limit_arm
        traded = sum(r["market"]["state"] == "filled" for r in rows)
        lim_filled = sum(r["limit"]["state"] == "filled" for r in rows)
        resting = sum(bool(r["limit"].get("resting_at_touch")) for r in rows)
        lines.append(f"{label.upper()} LINE PAIR: {market_arm} against {lim_name}")
        lines.append(
            f"  touches {len(rows)}: market route filled {traded}; limit resting at the touch"
            f" {resting}, filled {lim_filled}"
        )
        if len(rows) >= MIN_FOR_AVERAGES:
            lines += ["  " + x for x in averages(rows)]
        elif rows:
            lines.append(
                f"  under {MIN_FOR_AVERAGES} pairs: every pair is listed, no average is given"
            )
        for r in rows:
            lines += ["  " + x for x in row_text(r)]
        for x in pair["limit_fills_without_a_touch"]:
            lines.append(
                f"  limit fill with no touch in the market arm's log: {x['symbol']} {x['side']};"
                f" {trade_text(x['trade'])}"
            )
        lines.append("")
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
        (RESULTS / "spike_fade_arms_pairs.json").write_text(
            json.dumps(report, indent=1), encoding="utf-8"
        )
        body = ["# TVB-50 pair report", "", "```", *lines, "```", ""]
        (RESULTS / "spike_fade_arms_pairs.md").write_text(chr(10).join(body), encoding="utf-8")


if __name__ == "__main__":
    main()
