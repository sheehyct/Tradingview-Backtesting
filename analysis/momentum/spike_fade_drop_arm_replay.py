"""TVB-59: the drop arms' own program run on the real trades of a past day, before it is trusted with one.

Nothing of the strategy is written again here. The hub, both arms, their bar clock, readings, switch,
orders and timed closes are the objects the server runs; only the clock, the price feed and the venue
are stood in for:

- Clock: moves to each event's own time; every sleep in the program wakes at its time on that clock.
- Feed: Binance USDT perp trades of the day. The book is the last trade that hit the bid and the last that
  lifted the ask (the review's stand-in), one book a coin every 150 ms at most, as MFP sends them, and only
  when it changed. 15-minute bars from the one-minute bars on disk.
- Venue: a market order fills at once at the stand-in ask, a close at the stand-in bid. No refusals and no
  slippage: this checks the program's decisions, not what a crash fill would cost.

Compared with what TVB-58 measured on the same trades outside the program (`first_touch.parquet`): when each
line was touched, and each alert's reading ten minutes later.

    uv run python -m analysis.momentum.spike_fade_drop_arm_replay                      # 2025-10-10, 20:30 to 22:30
    uv run python -m analysis.momentum.spike_fade_drop_arm_replay 2025-02-03 01:00 03:30
"""

from __future__ import annotations

import asyncio
import heapq
import itertools
import json
import logging
import math
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
from websockets.protocol import State

from analysis.momentum import spike_fade_arms as arms
from analysis.momentum import spike_fade_drop_arm as da
from analysis.momentum import spike_fade_model_arm as ma
from analysis.momentum import spike_fade_sandbox as sb
from analysis.momentum.review import rb_core as rc
from analysis.momentum.review import rb_first_touch as ft
from analysis.momentum.spike_fade_study import BAR, DAY, MIN

OUT = Path(__file__).parent / "results" / "tvb59_program_on_{}.json"
GRID_MS = 150
KEPT = (
    "touch",
    "reading",
    "trade_closed",
    "attempt",
    "close",
    "closer_restarted",
    "arm_error",
    "fatal",
)


class Time:
    """The program's clock and its sleeps."""

    def __init__(self, ms: int):
        self.ms, self.heap, self.n = ms, [], itertools.count()

    def now(self) -> int:
        return self.ms

    async def sleep(self, seconds: float) -> None:
        if seconds <= 0:
            await asyncio.sleep(0)
            return
        fut = asyncio.get_running_loop().create_future()
        heapq.heappush(self.heap, (self.ms + math.ceil(seconds * 1000), next(self.n), fut))
        await fut

    async def to(self, ms: int) -> None:
        while self.heap and self.heap[0][0] <= ms:
            wake, _, fut = heapq.heappop(self.heap)
            self.ms = max(self.ms, wake)
            if not fut.done():
                fut.set_result(None)
            for _ in range(4):
                await asyncio.sleep(0)
        self.ms = ms


class Stand:
    """asyncio for the program's modules, with the clock's sleep."""

    def __init__(self, clock: Time):
        self.sleep = clock.sleep

    def __getattr__(self, name):
        return getattr(asyncio, name)


class Socket:
    state = State.OPEN


def books(symbol: str, day: str, a: int, b: int) -> pd.DataFrame | None:
    got = ft.tape(symbol, day)
    if got is None:
        return None
    t, _, bid, ask = got
    i = np.nonzero((t >= a) & (t < b) & np.isfinite(bid) & np.isfinite(ask))[0]
    last = i[np.nonzero(np.diff(t[i] // GRID_MS, append=-1))[0]]  # the last of each 150 ms
    d = pd.DataFrame(
        {"t": t[last], "b": np.minimum(bid, ask)[last], "a": np.maximum(bid, ask)[last]}
    )
    d = d[(d["b"] != d["b"].shift()) | (d["a"] != d["a"].shift())]
    return d.assign(s=symbol)


def bars(symbol: str, a: int, b: int) -> dict[int, tuple]:
    """Closed 15-minute bars from six hours before a, by open time."""
    t0 = a - a % BAR - 24 * BAR
    folder = "2024" if a < rc.ms("2025-06-01") else "2025" if a < rc.ms("2026-06-01") else "2026"
    day = [pd.Timestamp(x, unit="ms").strftime("%Y-%m") for x in (t0, b)]
    files = [
        p for p in (rc.YEAR[folder] / symbol).glob("*.parquet") if any(m in p.name for m in day)
    ]
    if not files:
        files = list((rc.YEAR[folder] / symbol).glob("*.parquet"))
    d = pd.concat([pd.read_parquet(p, columns=["t", "o", "h", "l", "c"]) for p in files])
    d = d[(d["t"] >= t0) & (d["t"] < b)].drop_duplicates("t").sort_values("t")
    g = d.groupby(d["t"] - d["t"] % BAR)
    f = pd.DataFrame(
        {"o": g["o"].first(), "h": g["h"].max(), "l": g["l"].min(), "c": g["c"].last()}
    )
    return {int(k): tuple(map(float, r)) for k, r in zip(f.index, f.to_numpy(), strict=True)}


def venue(r: da.DropArm, clock: Time):
    """MFP's side of one arm: fills at once, and says so on the account stream in MFP's order."""
    n = itertools.count(1)

    def frame(kind: str, **x) -> None:
        r.on_account_frame({"type": kind, "account_id": r.account_id, "time": clock.ms, **x})

    async def send(method, path, body=None, idem=None, tries=3):
        body = body() if callable(body) else body
        i, close = next(n), path.endswith("/close")
        s = (
            next(s for s, p in r.positions.items() if p["id"] in path)
            if close
            else r.symbol_of[body["market_id"]]
        )
        price = r.top[s][0] if close else r.top[s][1]
        size = r.positions[s]["size"] if close else body["size"]
        fill = {
            "id": f"f{i}", "client_order_id": body["client_order_id"], "market_id": f"binance|{s}", "size": size,
            "side": "sell" if close else "buy", "price": price, "reduce_only": close, "time": clock.ms,
        }  # fmt: skip
        # a position keeps one id from its opened event to its closed one (163 of 163 in the logs of
        # the programs running on 2026-12-23): until TVB-60 this stand-in made up a new id at the close
        pid = r.positions[s]["id"] if close else f"p{i}"
        pos = {"id": pid, "market_id": f"binance|{s}", "side": "long", "size": size}
        if close:
            frame("fill", fill=fill)
            frame("position", event="closed", position=pos)
        else:
            frame("position", event="opened", position=pos)
            frame("fill", fill=fill)
        return 201, {"data": {"id": f"o{i}", "status": "filled", "fill_price": price}}

    return send


async def drive(day: str, a: int, b: int, out: Path) -> dict:
    clock = Time(a)
    for m in (sb, arms, ma, da):
        m.now_ms, m.asyncio = clock.now, Stand(clock)
    hub, both = da.build("fp_test_placeholder", None, a, out)
    hub.daily_day = a - a % DAY
    for x in (hub, *hub.feeders):
        x.ws_market = Socket()

    async def nothing(*_, **__):
        return None

    hub.sync_clock = hub.backfill = nothing
    feed, events = {}, []
    for s in hub.symbols:
        got = books(s, day, a, b)
        if got is not None:
            events.append(got)
            feed[s] = bars(s, a, b)
    ev = pd.concat(events).sort_values("t", kind="stable")
    rows: dict[str, list] = {}
    for r in both:
        rows[r.arm.name] = kept = []

        def log(kind, kept=kept, **x):
            if kind in KEPT:
                kept.append({"at": clock.ms, "kind": kind, **x})

        r.log, r.account_id = log, r.arm.name
        for (
            s
        ) in feed:  # sizes to four decimals of a coin: the venue's own steps are not the question
            r.markets[s] = {
                "market_id": f"binance|{s}",
                "size_step": 1e-4,
                "min_size": 0,
                "min_notional": 10,
            }
            r.symbol_of[f"binance|{s}"] = s
        r.send = venue(r, clock)
        r.on_account_frame(
            {
                "type": "snapshot",
                "account_id": r.account_id,
                "account": {"balance": 1e5, "status": "active"},
            }
        )
        r.ready.set()
    hub.log = both[0].log
    hub.symbols = list(feed)  # a coin not yet listed that day has no bars to wait for

    def closed_bars(upto: int) -> None:
        for s, x in feed.items():
            hub.closed[s].update({k: v for k, v in x.items() if k + BAR <= upto})

    closed_bars(a)
    tasks = [asyncio.create_task(x) for x in (hub.bar_loop(), *(r.mind() for r in both))]
    for _ in range(4):
        await asyncio.sleep(0)
    k = a - a % BAR
    for t, bid, ask, s in zip(ev["t"], ev["b"], ev["a"], ev["s"], strict=True):
        if t >= k + BAR:
            k += BAR
            await clock.to(k)
            closed_bars(k)
        if clock.heap and clock.heap[0][0] <= t:
            await clock.to(int(t))
        clock.ms = int(t)
        e = {"symbol": s, "bids": [{"px": bid}], "asks": [{"px": ask}], "time": int(t)}
        (hub.line_of.get(s) or hub).on_book(e)
    await clock.to(b)
    crashed = [repr(t.exception()) for t in tasks if t.done() and t.exception()]
    for t in tasks:
        t.cancel()
    return {"rows": rows, "arms": both, "books": len(ev), "coins": len(feed), "crashed": crashed}


def outside(day: str, a: int, b: int) -> pd.DataFrame:
    """TVB-58's touches and readings of the day, measured on the same trades outside the program."""
    f = ft.table(added=True)
    f = f[(f["day"] == day) & (f["mid_ms"] >= a + BAR) & (f["mid_ms"] + ft.HOLD_MS < b)]
    got = []
    for s, g in f.groupby("symbol"):
        t, _, bid, ask = ft.tape(s, day)
        mid = (bid + ask) / 2
        for r in g.itertuples():
            j = np.searchsorted(t, r.mid_ms + ft.HOLD_MS, side="right") - 1
            i = ft.crossing(t, mid, int(r.mid_ms), float(r.line))  # the touch itself (TVB-60)
            got.append((s, int(r.k), int(r.mid_ms), da.reading(mid[i], mid[j])))
    return pd.DataFrame(got, columns=["s", "k", "touch", "pct"])


def main(day: str = "2025-10-10", start: str = "20:30", end: str = "22:30") -> None:
    logging.disable(logging.ERROR)  # the program's own alert lines are not needed here
    a, b = (rc.ms(day) + int(x[:2]) * 60 * MIN + int(x[3:]) * MIN for x in (start, end))
    printed, sys.stdout = sys.stdout, open(Path(tempfile.gettempdir()) / "drop_replay.txt", "w")  # noqa: SIM115
    try:
        with tempfile.TemporaryDirectory() as tmp:
            got = asyncio.run(drive(day, a, b, Path(tmp)))
    finally:
        sys.stdout.close()
        sys.stdout = printed
    rep = {"day": day, "window UTC": [start, end], "coins": got["coins"], "books": got["books"]}
    rep["program errors"] = got["crashed"]
    known = outside(day, a, b)
    for r in got["arms"]:
        rows = pd.DataFrame(got["rows"][r.arm.name])
        kind = {k: g.dropna(axis=1, how="all") for k, g in rows.groupby("kind")}
        touch, read = kind["touch"], kind.get("reading", pd.DataFrame({"pct": [], "bad": []}))
        j = known.merge(touch[["s", "k", "at"]], on=["s", "k"], how="outer", indicator=True)
        j = j[(j["at"].isna()) | (j["at"] + ft.HOLD_MS < b)]
        both = j[j["_merge"] == "both"].merge(
            read[["s", "k", "pct"]], on=["s", "k"], suffixes=("", "_program")
        )
        gap = (both["pct_program"] - both["pct"]).abs()
        bad = read[read["bad"] == True]  # noqa: E712
        shut = kind.get("trade_closed", pd.DataFrame({"pnl": []}))
        on = touch[touch["why"] == "loss switch on"] if "why" in touch else touch[:0]
        one = lambda ms: str(pd.Timestamp(int(ms), unit="ms"))[11:23]  # noqa: E731
        rep[r.arm.name] = {
            "alerts": len(touch),
            "why not bought": touch["why"].value_counts().to_dict() if "why" in touch else {},
            "alerts matched / only outside / only program": [int((j["_merge"] == x).sum()) for x in ("both", "left_only", "right_only")],
            "touch later than outside, ms, median and most": [float((both["at"] - both["touch"]).median()), float((both["at"] - both["touch"]).max())],
            "readings compared": len(both), "reading gap in points, median and most": [round(float(gap.median()), 4), round(float(gap.max()), 4)],
            "bad by both / only outside / only program": [int(((both["pct"] <= -3) & (both["pct_program"] <= -3)).sum()), int(((both["pct"] <= -3) & (both["pct_program"] > -3)).sum()), int(((both["pct"] > -3) & (both["pct_program"] <= -3)).sum())],
            "bad readings": len(bad), "first bad reading": one(bad["at"].min()) if len(bad) else None,
            "first alert refused by the switch": one(on["at"].min()) if len(on) else None,
            "trades": len(shut), "result, $": round(float(shut["pnl"].sum()), 2), "worst trade, $": round(float(shut["pnl"].min()), 2) if len(shut) else None,
            "accounts": [f"{x['attempt']} {x['outcome']} at {one(x['at_ms'])}" for x in r.eval.past], "balance": round(r.eval.closed, 2),
            "trades still open": sorted(r.held), "closes needing more than one try": int((kind["close"]["attempt"] > 0).sum()) if "close" in kind else 0,
            "errors": len(kind.get("arm_error", [])) + len(kind.get("closer_restarted", [])),
        }  # fmt: skip
    text = json.dumps(rep, indent=1, default=str) + "\n"
    print(text)
    Path(str(OUT).format(day)).write_text(text, encoding="utf-8", newline="")


if __name__ == "__main__":
    main(*sys.argv[1:])
