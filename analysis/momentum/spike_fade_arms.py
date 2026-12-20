"""TVB-50 sandbox arms: the far line traded two ways, and a market twin of the running near-line arm.

The TVB-49 runner (spike_fade_sandbox.py, account "API Sandbox 2") rests limits at the scanner's
alert line. Two things it cannot say: what the owner's own route costs (a market order sent when the
alert fires), and what either route does at a line set by a fixed yardstick. This module runs three
more arms on MyFundedPerps' SANDBOX (simulated money), in one process beside that runner, sharing one
market connection. Like that runner it never touches a live account: the host is the sandbox and a key
that does not start with fp_test_ is refused. It is a measurement, not a strategy.

FIXED BEFORE ANY ORDER IS SENT (2026-12-19, agreed with the owner the same day)
- Coins, size and exit are the TVB-49 arm's: the same ten coins, $500 a trade, 1x, cross margin, out
  with a market order 10 minutes after the entry fill. No stop and no target.
- Two lines, each measured from the close of the last 15m bar, one above and one below:
    near  the scanner rule as the TVB-49 arm computes it: max(0.75%, 3 x the mean true range % of the
          last 20 closed 15m bars).
    far   a quarter of the coin's "stress day" (the owner's fixed yardstick): 0.25 x the mean of the
          top 10% of the coin's daily true ranges (%) over the 365 completed UTC days before the run,
          Binance USDT perp daily bars. Computed once (spike_fade_far_yardstick.json) and held for
          the whole run. Neither the 0.25 nor the 10% is searched over.
- Three arms, one sandbox account each, used for nothing else:
    far_limit    "API Sandbox 3"  far line, resting limits exactly as the TVB-49 arm rests them: a buy
                                  at the lower line and a sell at the upper line at each 15m open,
                                  good-till-date to 2 seconds before the bar ends; a fill cancels the
                                  coin's other order.
    far_market   "API Sandbox 4"  far line, no resting orders: one market order when the alert fires.
    near_market  "API Sandbox 5"  near line, market order at the alert: the twin of the TVB-49 arm.
- The alert, for the market arms: the first book the runner receives inside a 15m bar, after that
  bar's lines are set, whose mid (the middle of MFP's best bid and ask) is at or beyond a line. Mid at
  or above the upper line: sell. Mid at or below the lower line: buy. At most one per coin, side and
  15m bar, and that first touch is the only one: a touch that cannot be traded (the coin holds a
  position, an entry is still unanswered, the arm is halted) is logged and skipped, not retried later
  in the bar. The order's size is $500 at the line, the same size the paired limit order has. It is
  sent once: a refusal or a lost answer is logged, never retried.
- Orders on one account go out at least 0.6 seconds apart (MFP's cooldown is half a second an
  account), so when several coins touch together the later ones are late; every delay is logged.
- Stops: the far pair after 14 days from its first start; near_market when the TVB-49 week ends
  (2026-12-26 03:45 UTC). Each arm stops opening if its balance falls $2,000 below where it started,
  and stops if it finds an order or a position on its account that it did not create. One arm
  stopping does not stop the others. Ctrl-C cancels every arm's orders and closes its positions.
- Recorded per arm, as the TVB-49 arm records: its lines each bar, the best bid and ask whenever the
  mid is within 0.3% of a line or the coin holds a position (and for 16 minutes after a fill), the
  mark price over the same windows, every order, fill and position event, and every request sent.

WHAT THE REPORT WILL COUNT (written before any fill; the report is built on these)
- A touch: the alert above, from a market arm's log. Its time is the book's own time.
- The market route: the entry fill of that touch's order, size-weighted. Its price against the line,
  in % of the line and in dollars on $500, signed so that worse than the line is positive (a buy
  filled above it, a sell below it); its price against the mid at the touch; and the delay from the
  touch to the fill. A refused or unanswered order is counted as a miss with its reason.
- The limit route, same bar, coin and side: the far_limit arm's order (far pair) or the TVB-49 arm's
  order (near pair). Whether it was resting at the touch (accepted and not yet ended), whether it
  filled and how long after the touch, and when it did not fill, whether MFP's mark price reached the
  line while it rested (MFP fills a resting limit only once both its book and its mark reach it).
- A trade's result: entry fill to the reduce-only fill that closed it, per $500, before fees, with
  the fees MFP charged, and at 0.01% a fill (the owner's rate). Holds of 1 to 15 minutes are read off
  the recorded book for both routes.
- The pair: for each touch, the market result, the limit result if it filled, and the difference.
  Touches the limit missed are listed with what the market route made on them.
- Under 20 pairs every pair is listed and no average is given. Probe trades (bar key below 10^9)
  are left out. The far and near pairs are never pooled.

ADDED AFTER THE VENUE REVIEW (2026-12-19: after the probe, before the run's first bar; none of it
changes which trades are taken)
- A fills read MFP will not answer (its request budget, or a server error) no longer stops an arm:
  the coin stays untraded and the read is asked again every two minutes.
- An arm that fails while the others run is stood down at once: its resting orders are cancelled and
  the positions it knows are its own are closed, reading nothing from MFP. A position it cannot prove
  is its own is left alone and named on screen.
- A position frame MFP replays after a reconnect no longer changes what an arm holds: the snapshot
  is the state.
- A market order answered with a server error is treated like a lost answer (it may have gone
  through and a late fill still starts the timed close), not as a refusal.

THE KEY is the owner's sandbox key, read from the MFP_SANDBOX_KEY environment variable or from a file
(--key-file, default ~/.mfp_test_key.txt). It is never written, logged or printed.

    uv run python -m analysis.momentum.spike_fade_arms yardstick     # fix the far line (once)
    uv run python -m analysis.momentum.spike_fade_arms check         # reads only
    uv run python -m analysis.momentum.spike_fade_arms probe         # one market entry and close
    uv run python -m analysis.momentum.spike_fade_arms run           # the three arms
    uv run python -m analysis.momentum.spike_fade_arms flatten       # cancel and close, all arms
    uv run python -m analysis.momentum.spike_fade_arms_report        # the pairs, touch by touch
"""

from __future__ import annotations

import argparse
import asyncio
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import websockets

from analysis.binance_archive import load_klines
from analysis.momentum.spike_fade_sandbox import (
    CLOCK,
    COINS,
    HOLD_MIN,
    LEVERAGE,
    NOTIONAL,
    Fatal,
    Runner,
    flatten,
    limit_price,
    load_key,
    next_lines,
    now_ms,
    order_id_for,
    order_size,
)
from analysis.momentum.spike_fade_study import BAR, DAY, NTR_N

TOP, MIN_DAYS, MAX_DAYS, QUARTER = 0.10, 30, 365, 0.25
DAYS_FAR = 14
NEAR_UNTIL_MS = 1_797_651_918_638 + 7 * DAY  # the TVB-49 week run's start, plus its 7 days
PROBE_K_MAX = 10**9  # a bar key below this marks a probe trade, never a bar
FILL_WAIT_S = 20.0
CLOCK_JUMP_MS = 250  # a clock difference past this is a jump, not network noise
OUT = Path(__file__).parent / "data" / "spike_fade" / "sandbox_arms"
YARD_FILE = Path(__file__).parent / "spike_fade_far_yardstick.json"


@dataclass(frozen=True)
class Arm:
    name: str  # the arm's folder and label
    account: str  # the sandbox account's name
    prefix: str  # start of its client order ids, which MFP keeps unique per user
    rule: str  # "near": the scanner rule; "far": a quarter of the coin's stress day
    entry: str  # "limit": rest at the line; "market": a market order when the mid reaches it
    until_ms: int | None = None  # a fixed end; None: DAYS_FAR from the first start


ARMS = (
    Arm("far_limit", "API Sandbox 3", "tvb50fl", "far", "limit"),
    Arm("far_market", "API Sandbox 4", "tvb50fm", "far", "market"),
    Arm("near_market", "API Sandbox 5", "tvb50nm", "near", "market", NEAR_UNTIL_MS),
)


# ---------------------------------------------------------------- pure parts


def stress_day(d1: pd.DataFrame, before_ms: int) -> tuple[float, int] | None:
    """One stress day: the mean of the top 10% of a coin's daily true ranges (%), and the days used.

    d1 holds daily bars (t = the day's open in ms, h, l, c). Only whole UTC days that ended before the
    day of before_ms count, at most 365 of them; None with fewer than 30. A day after a gap has no
    true range and is left out.
    """
    d1 = d1.sort_values("t").drop_duplicates("t").reset_index(drop=True)
    prev_c = d1["c"].shift(1).where(d1["t"].diff() == DAY)
    tr = (np.maximum(d1["h"], prev_c) - np.minimum(d1["l"], prev_c)) / prev_c * 100
    day0 = before_ms - before_ms % DAY
    inside = tr.notna() & (d1["t"] < day0) & (d1["t"] >= day0 - MAX_DAYS * DAY)
    x = np.sort(tr[inside].to_numpy(dtype=float))
    if len(x) < MIN_DAYS:
        return None
    n = max(1, int(round(len(x) * TOP)))
    return float(x[-n:].mean()), len(x)


def far_lines(base: dict | None, stress_pct: float) -> dict | None:
    """The far line for a bar: the last close, plus and minus a quarter of the coin's stress day.

    base is the scanner's answer for the same bar (next_lines); its rolling distance is kept as
    th_roll so a far-line touch can later be read against how busy the coin was.
    """
    if base is None:
        return None
    th = QUARTER * stress_pct
    prev_c = base["prev_c"]
    return {
        "prev_c": prev_c,
        "ntr": base["ntr"],
        "th_roll": base["th"],
        "th": th,
        "up_line": prev_c * (1 + th / 100),
        "dn_line": prev_c * (1 - th / 100),
    }


def touched(bid: float, ask: float, lines: dict) -> str | None:
    """The side that fades a touch: sell when the mid is at or above the upper line, buy when it is
    at or below the lower line, None while the mid is between them."""
    mid = (bid + ask) / 2
    if mid >= lines["up_line"]:
        return "sell"
    if mid <= lines["dn_line"]:
        return "buy"
    return None


def load_yardstick(path: Path = YARD_FILE) -> dict[str, float]:
    """symbol -> stress day in %, from the file fixed before the run. Every coin must be there."""
    if not path.exists():
        raise SystemExit(f"No far-line yardstick: run the yardstick command first ({path.name}).")
    coins = json.loads(path.read_text(encoding="utf-8"))["coins"]
    missing = [c for c in COINS if c not in coins]
    if missing:
        raise SystemExit(f"The far-line yardstick has no value for {missing}.")
    return {c + "USDT": float(coins[c]["stress_day_pct"]) for c in COINS}


def run_start(out: Path) -> int:
    """When the run first started (ms), kept in a file so a restart does not lengthen the run."""
    path = out / "run.json"
    if path.exists():
        return int(json.loads(path.read_text(encoding="utf-8"))["started_ms"])
    out.mkdir(parents=True, exist_ok=True)
    started = now_ms()
    path.write_text(json.dumps({"started_ms": started}), encoding="utf-8")
    return started


# ---------------------------------------------------------------- one arm


class ArmRunner(Runner):
    """One arm on its own sandbox account. Its bars come from the hub; it holds no market socket."""

    def __init__(self, key: str, arm: Arm, end_ms: int, yard: dict[str, float], out: Path = OUT):
        super().__init__(key, 0, None, out=out / arm.name)
        self.arm = arm
        self.account_name = arm.account
        self.prefix = arm.prefix
        self.end_ms = end_ms
        self.yard = yard
        self.k = 0  # the bar the current lines belong to
        self.live = True  # still opening bars
        self.fired: set[tuple[int, str, str]] = set()  # (bar, coin, side) already touched
        self.pending: set[str] = set()  # coins with a market entry sent and not yet settled

    def fail(self, why: str) -> None:
        super().fail(f"[{self.arm.name}] {why}")

    def lines_for(self, s: str, k: int) -> dict | None:
        base = next_lines(self.closed[s], k)
        return far_lines(base, self.yard[s]) if self.arm.rule == "far" else base

    async def place_bar(self, k: int) -> None:
        if self.arm.entry == "limit":
            await super().place_bar(k)
            return
        self.lines = {s: ln for s in self.symbols if (ln := self.lines_for(s, k)) is not None}
        self.k = k
        self.fired = {x for x in self.fired if x[0] == k}
        self.log("lines", k=k, lines=self.lines)
        for s in self.symbols:
            if s not in self.lines:
                self.log("skip", k=k, symbol=s, why="bars missing")

    def blocked(self, s: str) -> str | None:
        """Why a touch on this coin cannot be traded now; None when it can."""
        if not self.live or self.done.is_set() or now_ms() >= self.end_ms:
            return "the arm is over"
        if self.halted:
            return "loss limit"
        if not self.ready.is_set():
            return "account not read yet"
        if s in self.pending or s in self.held or s in self.positions:
            return "holds a position"
        return None

    def on_book(self, e: dict) -> None:
        super().on_book(e)
        if self.arm.entry != "market" or not e.get("bids") or not e.get("asks"):
            return
        s = e.get("symbol")
        ln, top = self.lines.get(s), self.top.get(s)
        if ln is None or top is None:
            return
        side = touched(top[0], top[1], ln)
        if side is None or not self.k <= now_ms() < self.k + BAR:
            return
        key = (self.k, s, side)
        if key in self.fired:
            return
        self.fired.add(key)
        why = self.blocked(s)
        line = ln["up_line"] if side == "sell" else ln["dn_line"]
        self.log(
            "touch",
            k=self.k,
            s=s,
            side=side,
            line=line,
            b=top[0],
            a=top[1],
            t=e.get("time"),
            why=why,
        )
        which = "upper" if side == "sell" else "lower"
        what = f"market {side} sent" if why is None else f"not traded ({why})"
        print(f"[{self.arm.name}] {s} reached its {which} line {line:.8g}: {what}", flush=True)
        if why is None:
            self.pending.add(s)
            asyncio.create_task(self.fire(self.k, s, side, line))

    async def fire(
        self, k: int, s: str, side: str, line: float, notional: float = NOTIONAL
    ) -> None:
        """Send the one market order of a touch, then wait for its fill to arrive on the stream."""
        try:
            m = self.markets[s]
            size = order_size(notional, line, m["size_step"], m["min_size"], m["min_notional"])
            if size is None or s not in self.top:
                self.log("skip", k=k, symbol=s, side=side, why="size too small or no book")
                return
            cid = order_id_for(k, s, side, self.prefix)
            seen: dict = {}

            def body() -> dict:  # built as the request leaves, after any wait behind other orders
                bid, ask = self.top[s]
                seen.update(b=bid, a=ask, sent=now_ms())
                return {
                    "client_order_id": cid,
                    "account_id": self.account_id,
                    "type": "market",
                    "market_id": m["market_id"],
                    "side": side,
                    "size": size,
                    "leverage": LEVERAGE,
                    "margin_mode": "cross",
                    "expected_price": limit_price((bid + ask) / 2),  # the mid this side sees
                }

            queued = now_ms()
            status, answer = await self.send("POST", "/v1/orders", body, idem=cid, tries=1)
            err = answer.get("error") or {}
            order = answer.get("data") or answer
            self.log(
                "market_sent",
                k=k,
                cid=cid,
                s=s,
                side=side,
                size=size,
                line=line,
                queued=queued,
                **seen,
                acked=now_ms(),
                status=status,
                id=order.get("id"),
                order_status=order.get("status"),
                fill_price=order.get("fill_price"),
                fee=order.get("fee"),
                settled_at=order.get("settled_at"),
                code=err.get("code"),
                rule=err.get("rule_id"),
                details=err.get("details"),
            )
            ended = order.get("status") in ("rejected", "canceled", "expired")
            refused = 400 <= status < 500 or ended
            if not refused:  # no answer or a server error: the order may still have gone through
                for _ in range(int(FILL_WAIT_S / 0.25)):
                    if s in self.held:
                        break
                    await asyncio.sleep(0.25)
                else:
                    self.log("market_unconfirmed", k=k, s=s, status=status)
        except Exception as e:  # a touch must never take the arm down
            self.log("fire_error", k=k, s=s, error=repr(e)[:300])
            print(f"[{self.arm.name}] market order for {s} failed: {e!r}", flush=True)
        finally:
            self.pending.discard(s)

    async def stand_down(self) -> None:
        """This arm failed while the others run on: cancel its orders and close the positions it
        knows are its own, from what it already holds in memory (nothing is read from MFP)."""
        for t in self.closers.values():
            t.cancel()
        cancelled, closed, left = 0, 0, []
        for oid in list(self.orders):
            await self.cancel(oid)
            cancelled += 1
        for s, p in list(self.positions.items()):
            top = self.top.get(s)
            if s not in self.held or top is None or not p.get("id"):
                left.append(s)  # not proven to be this arm's, or no book to price the close
                continue
            cid = f"{self.prefix}e-{now_ms()}-{s}"
            body = {
                "type": "market",
                "expected_price": limit_price((top[0] + top[1]) / 2),
                "client_order_id": cid,
            }
            status, answer = await self.send(
                "POST", f"/v1/positions/{p['id']}/close", body, idem=cid, tries=1
            )
            code = (answer.get("error") or {}).get("code")
            self.log("stand_down_close", s=s, b=top[0], a=top[1], status=status, code=code)
            if status in (200, 201):
                closed += 1
                self.positions.pop(s, None)
                self.held.pop(s, None)
            else:
                left.append(s)
        self.save_state()
        self.log("stand_down", cancelled=cancelled, closed=closed, left=left)
        note = f"; STILL OPEN on {self.account_name}, close by hand: {left}" if left else ""
        print(
            f"[{self.arm.name}] stood down: {cancelled} orders cancelled,"
            f" {closed} positions closed{note}",
            flush=True,
        )

    def on_entry_fill(self, s: str, f: dict) -> None:
        super().on_entry_fill(s, f)
        price = f.get("price") or f.get("fill_price")
        print(
            f"[{self.arm.name}] {s} {f.get('side')} filled at {price};"
            f" closing {HOLD_MIN} minutes after the fill",
            flush=True,
        )

    async def wind_down(self) -> None:
        """After its last bar: let resting orders expire and open positions reach their timed close."""
        while not self.done.is_set() and (self.orders or self.held or self.pending):
            await asyncio.sleep(5)
        if not self.done.is_set():
            self.log("end")
            print(f"[{self.arm.name}] finished.", flush=True)
        self.done.set()


# ---------------------------------------------------------------- the shared market side


class Hub(Runner):
    """The one market connection and the bar clock: bars, books and marks for every arm."""

    def __init__(self, key: str, arms: list[ArmRunner], max_bars: int | None, out: Path = OUT):
        super().__init__(key, 0, max_bars, out=out / "feed")
        self.arms = arms
        for a in arms:
            a.closed = self.closed  # one copy of the bars
        self.errors = 0

    def fan(self, method: str, e: dict) -> None:
        for a in self.arms:
            try:
                getattr(a, method)(e)
            except Exception as err:  # one arm's fault must not stop the feed for the others
                self.errors += 1
                if self.errors <= 20:
                    self.log("arm_error", arm=a.arm.name, where=method, error=repr(err)[:300])
                    print(f"[{a.arm.name}] error in {method}: {err!r}", flush=True)

    def on_book(self, e: dict) -> None:
        self.fan("on_book", e)

    def on_tick(self, e: dict) -> None:
        self.fan("on_tick", e)

    async def prepare(self, k: int) -> None:
        """Wait for the bar that just closed; ask again for any coin whose bar is late."""
        deadline = k + 4_000
        while now_ms() < deadline and any((k - BAR) not in self.closed[s] for s in self.symbols):
            await asyncio.sleep(0.05)
        late = [s for s in self.symbols if (k - BAR) not in self.closed[s]]
        if late and self.ws_market is not None:
            try:
                await self.backfill(self.ws_market, late, limit=3)
            except websockets.exceptions.ConnectionClosed:
                self.log("backfill_error", symbol=late, error="socket closed")

    async def sync_clock(self) -> None:
        """Measure MFP's clock again; apply a jump (Windows correcting this computer's clock)."""
        if self.ws_market is None:
            return
        try:
            before = now_ms()
            server = await self.ask_stream(self.ws_market, "ping", timeout=5.0)
            offset = int(server) - (before + now_ms()) // 2
        except (
            TimeoutError,
            RuntimeError,
            TypeError,
            ValueError,
            websockets.exceptions.ConnectionClosed,
        ):
            return
        if abs(offset) > CLOCK_JUMP_MS:
            CLOCK["offset_ms"] += offset
            self.log("clock", offset_ms=CLOCK["offset_ms"], moved=offset)

    async def watch(self, a: ArmRunner) -> None:
        """An arm that fails is stood down at once; the other arms run on."""
        await a.done.wait()
        if a.failure:
            a.live = False
            await a.stand_down()

    async def guarded(self, a: ArmRunner, k: int) -> None:
        try:
            await a.place_bar(k)
        except Fatal as e:
            a.fail(str(e))
        except Exception as e:
            a.log("bar_error", k=k, error=repr(e)[:300])
            print(f"[{a.arm.name}] error placing bar {k}: {e!r}", flush=True)

    async def bar_loop(self) -> None:
        asked, told = now_ms(), False
        while not all(a.ready.is_set() or a.done.is_set() for a in self.arms):
            await asyncio.sleep(0.2)
            if not told and now_ms() - asked > 30_000:
                told = True
                slow = [a.arm.name for a in self.arms if not a.ready.is_set()]
                self.log("waiting", arms=slow)
                print(
                    f"Still waiting for the account stream of {slow}; no bar opens yet.", flush=True
                )
        closers = []
        while not self.done.is_set():
            now = now_ms()
            k = now - now % BAR + BAR
            await asyncio.sleep((k - now) / 1000 + 0.05)
            over = self.max_bars is not None and self.bars_done >= self.max_bars
            for a in self.arms:
                if a.live and (over or a.done.is_set() or now_ms() >= a.end_ms):
                    a.live = False
                    closers.append(asyncio.create_task(a.wind_down()))
            live = [a for a in self.arms if a.live]
            if not live:
                break
            await self.prepare(k)
            await asyncio.gather(*(self.guarded(a, k) for a in live))
            self.bars_done += 1
            await self.sync_clock()
        while not self.done.is_set() and not all(a.done.is_set() for a in self.arms):
            await asyncio.sleep(1)
        self.done.set()


# ---------------------------------------------------------------- commands


def build(
    key: str,
    arms: tuple[Arm, ...],
    max_bars: int | None,
    started_ms: int,
    days: float = DAYS_FAR,
    out: Path = OUT,
):
    """The hub and one runner an arm. An arm with no fixed end runs `days` from started_ms."""
    yard = load_yardstick() if any(a.rule == "far" for a in arms) else {}
    runners = [
        ArmRunner(key, a, a.until_ms or started_ms + int(days * DAY), yard, out) for a in arms
    ]
    return Hub(key, runners, max_bars, out), runners


async def open_accounts(runners: list[ArmRunner]) -> None:
    for r in runners:
        r.load_state()
        try:
            await r.start_rest()
        except Fatal as e:
            for x in runners:
                if x.http is not None:
                    await x.http.aclose()
            raise SystemExit(f"STOPPED: [{r.arm.name}] {e}") from None


async def supervise(hub: Hub, runners: list[ArmRunner], extra: list | None = None) -> None:
    """Run the streams and the bar clock until the hub is done; a crashed task stops everything."""
    tasks = {asyncio.create_task(hub.market_loop()), *(extra or [])}
    tasks |= {asyncio.create_task(r.account_loop()) for r in runners}
    waiter = asyncio.create_task(hub.done.wait())
    try:
        while not waiter.done():
            finished, _ = await asyncio.wait({waiter, *tasks}, return_when=asyncio.FIRST_COMPLETED)
            for t in finished - {waiter}:
                tasks.discard(t)
                if not t.cancelled() and t.exception() is not None:
                    hub.fail(f"a task crashed: {t.exception()!r}")
    finally:
        waiter.cancel()
        for t in tasks:
            t.cancel()
        for r in runners:
            await r.http.aclose()


async def run_all(key: str, max_bars: int | None, days: float) -> None:
    hub, runners = build(key, ARMS, max_bars, run_start(OUT), days)
    await open_accounts(runners)
    for r in runners:
        r.log(
            "start",
            arm=r.arm.name,
            account=r.account_name,
            rule=r.arm.rule,
            entry=r.arm.entry,
            coins=list(COINS),
            notional=NOTIONAL,
            hold_min=HOLD_MIN,
            end_ms=r.end_ms,
        )
        print(f"[{r.arm.name}] on {r.account_name}, {r.arm.rule} line, {r.arm.entry} entry")
    extra = [asyncio.create_task(hub.bar_loop())]
    extra += [asyncio.create_task(hub.watch(r)) for r in runners]
    await supervise(hub, runners, extra)
    if hub.failure or any(r.failure for r in runners):
        raise SystemExit(1)


async def flatten_all(key: str) -> None:
    for arm in ARMS:
        print(f"[{arm.name}] {arm.account}:")
        await flatten(key, ArmRunner(key, arm, 0, {}))


async def settle(hub: Hub, runners: list[ArmRunner], seconds: float = 40.0) -> None:
    """Wait until every arm has read its account and every coin has bars and a book."""
    end = now_ms() + int(seconds * 1000)
    while now_ms() < end:
        up = all(r.ready.is_set() for r in runners)
        bars = all(len(hub.closed[s]) > NTR_N for s in hub.symbols)
        books = all(len(r.top) == len(r.symbols) for r in runners)
        if up and bars and books:
            return
        if hub.done.is_set() or any(r.done.is_set() for r in runners):
            break
        await asyncio.sleep(0.2)
    raise SystemExit("STOPPED: the streams did not come up (account, bars or books missing).")


async def check(key: str) -> None:
    """Read-only: the three accounts, the streams, and the lines each arm would use this bar."""
    hub, runners = build(key, ARMS, 0, now_ms())  # reads only: the run's start is not set

    async def show() -> None:
        try:
            await settle(hub, runners)
            now = now_ms()
            k = now - now % BAR
            for r in runners:
                print(
                    f"[{r.arm.name}] {r.account_name}: {len(r.orders)} resting orders,"
                    f" {len(r.positions)} positions, {r.arm.rule} line, {r.arm.entry} entry"
                )
                for s in r.symbols:
                    ln, top = r.lines_for(s, k), r.top[s]
                    if ln is None:
                        print(f"  {s:14} bars missing")
                        continue
                    print(
                        f"  {s:14} bid {top[0]:<12g} ask {top[1]:<12g} buy line"
                        f" {ln['dn_line']:<12.8g} sell line {ln['up_line']:<12.8g}"
                        f" ({ln['th']:.2f}% away)"
                    )
        finally:
            hub.done.set()

    await open_accounts(runners)
    await supervise(hub, runners, [asyncio.create_task(show())])
    if hub.failure or any(r.failure for r in runners):
        raise SystemExit(1)


async def probe(key: str, arm_name: str, coin: str, hold_s: int, n: int) -> None:
    """One real market entry on one coin through the arm's own code, closed after hold_s seconds.

    It proves the order body, the fill arriving on the stream and the timed close before a real
    touch depends on them. Its bar key is n (below 10^9), so the report leaves it out.
    """
    arm = next(a for a in ARMS if a.name == arm_name and a.entry == "market")
    hub, runners = build(key, (arm,), 0, now_ms())
    r, s = runners[0], coin + "USDT"

    async def go() -> None:
        try:
            await settle(hub, runners)
            r.end_ms = now_ms() + 3_600_000
            bid, ask = r.top[s]
            print(f"[{arm.name}] probe: market buy {s}, bid {bid:g} ask {ask:g}")
            r.pending.add(s)
            await r.fire(n, s, "buy", (bid + ask) / 2)
            if s not in r.held:
                print("no entry fill seen: read the arm's log before starting the run")
                return
            h = r.held[s]
            h["due"] = h["fill_time"] + hold_s * 1000
            if s in r.closers:
                r.closers.pop(s).cancel()
            r.closers[s] = asyncio.create_task(r.close_when_due(s, h))
            print(f"entry filled; closing in {hold_s} s")
            for _ in range((hold_s + 60) * 4):
                if s not in r.positions and s not in r.held:
                    print("closed and flat")
                    return
                await asyncio.sleep(0.25)
            print(f"still open after the wait: close {s} by hand on {r.account_name}")
        finally:
            hub.done.set()

    await open_accounts(runners)
    await supervise(hub, runners, [asyncio.create_task(go())])


def write_yardstick(before_ms: int | None = None, path: Path = YARD_FILE) -> dict:
    """Fix the far line: each coin's stress day from the cached Binance daily bars, written once."""
    if path.exists():
        raise SystemExit(
            f"{path.name} exists: the far line is fixed for the run and is not redone."
        )
    before_ms = before_ms or now_ms()
    day0 = before_ms - before_ms % DAY
    coins = {}
    for c in COINS:
        got = stress_day(load_klines(c + "USDT", "1d"), before_ms)
        if got is None:
            raise SystemExit(f"Not enough daily bars for {c}.")
        coins[c] = {
            "stress_day_pct": round(got[0], 4),
            "line_pct": round(QUARTER * got[0], 4),
            "days": got[1],
        }
    doc = {
        "rule": "line = last 15m close x (1 +/- 0.25 x stress day); stress day = mean of the top"
        " 10% of daily true ranges (%), Binance USDT perp, completed UTC days, at most 365",
        "days_before": pd.Timestamp(day0, unit="ms").strftime("%Y-%m-%d"),
        "coins": coins,
    }
    path.write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8", newline="")
    return doc


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=["yardstick", "check", "probe", "run", "flatten"])
    ap.add_argument("--key-file", type=Path, default=Path.home() / ".mfp_test_key.txt")
    ap.add_argument("--days", type=float, default=DAYS_FAR)
    ap.add_argument("--max-bars", type=int, default=None)
    ap.add_argument("--arm", default="near_market", help="probe: which market arm")
    ap.add_argument("--coin", default="ETH", help="probe: which coin")
    ap.add_argument("--hold", type=int, default=60, help="probe: seconds before the close")
    ap.add_argument("--n", type=int, default=1, help="probe: its number (a new one each time)")
    args = ap.parse_args(argv)
    if args.cmd == "yardstick":
        doc = write_yardstick()
        for c, v in doc["coins"].items():
            print(
                f"{c:10} stress day {v['stress_day_pct']:6.2f}%  line {v['line_pct']:5.2f}%"
                f"  ({v['days']} days)"
            )
        return
    key = load_key(args.key_file)
    if args.cmd == "check":
        asyncio.run(check(key))
    elif args.cmd == "probe":
        if not 0 < args.n < PROBE_K_MAX:
            raise SystemExit("--n must be a small positive number")
        asyncio.run(probe(key, args.arm, args.coin, args.hold, args.n))
    elif args.cmd == "flatten":
        asyncio.run(flatten_all(key))
    else:
        try:
            asyncio.run(run_all(key, args.max_bars, args.days))
        except KeyboardInterrupt:
            print("Stopping: cancelling orders and closing positions on every arm.", flush=True)
        finally:
            asyncio.run(flatten_all(key))


if __name__ == "__main__":
    main()
