"""TVB-49 sandbox wick-fill report: what MyFundedPerps filled, against what its own book showed.

Reads the runner's logs (spike_fade_sandbox.py, data/spike_fade/sandbox/log-*.jsonl) and answers one
question: when the best price on MFP's book reaches a limit resting at the alert line, how often and
how fast does MFP fill it.

DEFINITIONS (written 2026-12-18, after the one-bar trial, which reached no line, and before any fill)
- An order counts when MFP accepted it (an answer of 200 or 201 with an order id). Its live window runs
  from its acknowledged time to the first of: its fill, a terminal order event (canceled, expired,
  rejected), or its good-till-date expiry.
- A reach is a logged top of book inside the window with the best ask at or below a buy limit (the best
  bid at or above a sell limit). An episode is a run of reaching tops; it ends at the first top that does
  not reach, or at the window's end (then marked open). Its length is book time from its first reaching
  top to that end. Its depth is how far the far side went past the limit, in basis points of the limit.
- What the log can miss: MFP sends at most one book per market every 150 ms and the runner logs a top
  only when it changes, so a reach shorter than about 150 ms may be absent from the log although MFP's
  engine saw it. A fill with no logged reach is counted on its own line, never dropped.
- Groups: by the longest episode before the fill (filled orders) or in the whole window (unfilled):
  under 0.5 s, 0.5 to 2 s, 2 to 5 s, 5 to 15 s, 15 to 60 s, over 60 s.
- A trade: the entry fill and the reduce-only fill that closed it, with both fees. Result per $1,000 of
  entry notional, before and after fees. The total is in dollars at the size traded (corrected
  2026-12-23: it had added the per-$1,000 figures, twice the dollars of a $500 trade). Spread paid on the exit: the exit price against the mid of
  the bid and ask logged when the close was sent, in basis points.

    uv run python -m analysis.momentum.spike_fade_sandbox_report            # print
    uv run python -m analysis.momentum.spike_fade_sandbox_report --write    # also results/*.md, *.json
"""

from __future__ import annotations

import argparse
import json
import statistics
from pathlib import Path

from analysis.momentum.spike_fade_sandbox import BAR, GTD_MARGIN_MS, OUT, PREFIX

RESULTS = Path(__file__).parent / "results"
TERMINAL = ("filled", "canceled", "expired", "rejected")
BUCKETS = (
    (0, 500, "under 0.5 s"),
    (500, 2_000, "0.5 to 2 s"),
    (2_000, 5_000, "2 to 5 s"),
    (5_000, 15_000, "5 to 15 s"),
    (15_000, 60_000, "15 to 60 s"),
    (60_000, float("inf"), "over 60 s"),
)


def load(out: Path = OUT) -> list[dict]:
    rows = []
    for path in sorted(out.glob("log-*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                rows.append(json.loads(line))
    return rows


def symbol_of_cid(cid: str) -> str:
    """tvb49-<bar open ms>-<SYMBOL>-<b|s> -> SYMBOL"""
    return cid.split("-")[2]


def episodes(tops: list[tuple], limit: float, side: str, start: int, end: int) -> list[dict]:
    """The reach episodes of one order, from (time, bid, ask) tops sorted by time."""
    out, cur = [], None
    for t, bid, ask in tops:
        if t < start:
            continue
        if t > end:
            break
        if side == "buy":
            reached, past = ask <= limit, (limit - ask) / limit * 1e4
        else:
            reached, past = bid >= limit, (bid - limit) / limit * 1e4
        if reached:
            if cur is None:
                cur = {"start": t, "depth_bps": past}
            else:
                cur["depth_bps"] = max(cur["depth_bps"], past)
        elif cur is not None:
            out.append({**cur, "end": t, "ms": t - cur["start"], "open": False})
            cur = None
    if cur is not None:
        out.append({**cur, "end": end, "ms": end - cur["start"], "open": True})
    return out


def bucket(ms: float) -> str:
    return next(name for lo, hi, name in BUCKETS if lo <= ms < hi)


def build(rows: list[dict]) -> dict:
    tops: dict[str, list[tuple]] = {}
    for r in rows:
        if r["kind"] == "top":
            t = r.get("t") or r["ts"]
            tops.setdefault(r["s"], []).append((t, float(r["b"]), float(r["a"])))
    for series in tops.values():
        series.sort()
    ended: dict[str, tuple] = {}
    for r in rows:
        if r["kind"] == "order" and r.get("event") in TERMINAL and r.get("id") not in ended:
            ended[r["id"]] = (r["event"], r.get("t") or r["ts"])
    fills: dict[str, dict] = {}
    for r in rows:
        if r["kind"] == "fill" and r.get("id") not in fills:
            fills[r["id"]] = r
    entries = {
        f["client_order_id"]: f
        for f in fills.values()
        if (f.get("client_order_id") or "").startswith(PREFIX + "-") and not f.get("reduce_only")
    }
    exits = sorted(
        (f for f in fills.values() if f.get("reduce_only")), key=lambda f: f.get("time") or f["ts"]
    )
    closes = [r for r in rows if r["kind"] == "close"]

    orders, refused, trades = [], [], []
    for p in rows:
        if p["kind"] != "placed":
            continue
        if p.get("status") not in (200, 201) or not p.get("id"):
            refused.append({"cid": p["cid"], "status": p.get("status"), "code": p.get("code")})
            continue
        s = symbol_of_cid(p["cid"])
        expiry = p["k"] + BAR - GTD_MARGIN_MS
        fill = entries.get(p["cid"])
        how, t_end = ended.get(p["id"], ("no end event", expiry))
        fill_t = (fill.get("time") or fill["t"]) if fill else None
        end = min(x for x in (fill_t, t_end, expiry) if x is not None)
        eps = episodes(tops.get(s, []), p["price"], p["side"], p["acked"], end)
        longest = max((e["ms"] for e in eps), default=0)
        row = {
            "cid": p["cid"],
            "symbol": s,
            "side": p["side"],
            "limit": p["price"],
            "placed_after_open_s": (p["acked"] - p["k"]) / 1000,
            "reached": bool(eps),
            "episodes": len(eps),
            "longest_ms": longest,
            "deepest_bps": max((e["depth_bps"] for e in eps), default=None),
            "first_reach": eps[0]["start"] if eps else None,
            "filled": fill is not None,
            "end": "filled" if fill else how,
        }
        if fill:
            price = float(fill["price"])
            row["fill_price_vs_limit_bps"] = (price - p["price"]) / p["price"] * 1e4
            row["reach_to_fill_ms"] = fill_t - eps[0]["start"] if eps else None
            trade = _trade(s, p, fill, fill_t, exits, closes)
            if trade:
                trades.append(trade)
        orders.append(row)
    return {"orders": orders, "refused": refused, "trades": trades}


def _trade(s, placed, fill, fill_t, exits, closes) -> dict | None:
    market = f"binance|{s}"
    out = next(
        (x for x in exits if x.get("market_id") == market and (x.get("time") or x["ts"]) > fill_t),
        None,
    )
    if out is None:
        return None
    out_t = out.get("time") or out["ts"]
    sends = [c for c in closes if c["s"] == s and fill_t <= c["sent"] <= out_t]
    entry, exit_ = float(fill["price"]), float(out["price"])
    sign = 1 if placed["side"] == "buy" else -1
    notional = float(fill.get("notional") or entry * float(fill["size"]))
    fees = float(fill.get("fee") or 0) + float(out.get("fee") or 0)
    gross = sign * (exit_ - entry) / entry * 1000
    trade = {
        "cid": placed["cid"],
        "symbol": s,
        "side": placed["side"],
        "held_s": (out_t - fill_t) / 1000,
        "gross_per_1000": gross,
        "fees_per_1000": fees / notional * 1000,
        "net_per_1000": gross - fees / notional * 1000,
        "notional": notional,
        "net_usd": (gross - fees / notional * 1000) * notional / 1000,
        "realized_pnl": out.get("realized_pnl"),
    }
    if sends:
        mid = (float(sends[-1]["b"]) + float(sends[-1]["a"])) / 2
        trade["exit_spread_bps"] = sign * (mid - exit_) / mid * 1e4
    return trade


def summary(book: dict) -> list[str]:
    orders, trades = book["orders"], book["trades"]
    lines = ["# TVB-49 sandbox: limits resting at the alert line on MyFundedPerps", ""]
    reached = [o for o in orders if o["reached"]]
    filled = [o for o in orders if o["filled"]]
    lines += [
        f"- Orders accepted: {len(orders)}; refused: {len(book['refused'])}.",
        f"- Reached on MFP's book: {len(reached)}; filled: {len(filled)}.",
        f"- Filled with no reach in the log: {sum(1 for o in filled if not o['reached'])}.",
    ]
    if orders:
        lines.append(
            "- Placed this many seconds after the bar opened (middle, latest): "
            f"{statistics.median(o['placed_after_open_s'] for o in orders):.1f}, "
            f"{max(o['placed_after_open_s'] for o in orders):.1f}."
        )
    lines += ["", "| Longest touch | Orders | Filled | Fill rate |", "| - | - | - | - |"]
    for _, _, name in BUCKETS:
        group = [o for o in reached if bucket(o["longest_ms"]) == name]
        if group:
            n_fill = sum(o["filled"] for o in group)
            lines.append(f"| {name} | {len(group)} | {n_fill} | {n_fill / len(group):.0%} |")
    lags = [o["reach_to_fill_ms"] for o in filled if o.get("reach_to_fill_ms") is not None]
    if lags:
        lines.append(f"\n- Reach to fill, middle: {statistics.median(lags) / 1000:.2f} s.")
    off = [o["fill_price_vs_limit_bps"] for o in filled]
    if off:
        lines.append(f"- Fill price against the limit, largest gap: {max(map(abs, off)):.2f} bps.")
    if trades:
        net = [t["net_per_1000"] for t in trades]
        spread = [t["exit_spread_bps"] for t in trades if "exit_spread_bps" in t]
        lines += [
            "",
            f"- Trades closed: {len(trades)}; average per $1,000 before fees "
            f"${statistics.mean(t['gross_per_1000'] for t in trades):.2f}, after fees "
            f"${statistics.mean(net):.2f}; total after fees, in dollars at the size traded, "
            f"${sum(t['net_usd'] for t in trades):.2f}.",
        ]
        if spread:
            lines.append(
                f"- Spread paid on the timed exit, middle: {statistics.median(spread):.2f} bps."
            )
    return lines


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args(argv)
    book = build(load())
    text = "\n".join(summary(book))
    print(text)
    if args.write:
        RESULTS.mkdir(exist_ok=True)
        (RESULTS / "tvb49_sandbox_fills.md").write_text(text + "\n", encoding="utf-8")
        (RESULTS / "tvb49_sandbox_fills.json").write_text(
            json.dumps(book, indent=1), encoding="utf-8"
        )


if __name__ == "__main__":
    main()
