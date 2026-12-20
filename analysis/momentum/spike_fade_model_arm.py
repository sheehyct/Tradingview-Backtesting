"""TVB-51 sandbox model arms: the scanner alert traded only when the model rates it, sized to the room
above a prop-account floor, with a cap on trades open at once.

Runs on MyFundedPerps' SANDBOX (simulated money) as its own program beside the TVB-49 and TVB-50
runners. Like them it refuses a key that does not start with fp_test_ and never touches a live
account. It measures; it is not a strategy.

FIXED BEFORE ANY ORDER IS SENT (2026-12-20; the owner's choices are marked)
- Coins: every crypto perp MyFundedPerps lists (34), not the ten of the earlier arms. A coin MFP is
  not trading at the start is left out and named. (MFP lets one market connection carry 32 coins'
  bars and books, so the program holds two market connections; the key allows five.)
- The alert: the scanner's line, exactly as the near_market arm reads it: max(0.75%, 3 x the mean
  true range % of the last 20 closed 15m bars) from the last 15m close; the first book of the bar
  whose mid is at or beyond a line, once a coin, side and bar. Mid above the upper line: sell. Mid
  below the lower line: buy.
- The model: spike_fade_model.py, the newest saved fit. Every alert on every coin is rated, traded
  or not. An alert is traded only when its forecast is above the cost (0.032%).
- The entry and exit are the near_market arm's: one market order when the alert fires, sent once,
  1x, cross margin, out with a market order 10 minutes after the entry fill. No stop, no target.
- THE PROP ACCOUNT IS SIMULATED. The sandbox account holds $100,000; the arm keeps its own book as
  if it were the owner's $10,000 MyFundedPerps account: it starts at $10,000, FAILS when its equity
  (closed trades plus open trades at the price they could be closed at) touches $9,500, the floor
  never moves, and it PASSES when closed trades reach $11,000. There is no daily loss limit.
  When an attempt fails, every open trade is closed at market at once (the account would be gone);
  when it passes, open trades run to their timed close. Either way the next attempt starts at
  $10,000 on the next alert, and the count of attempts is the result.
- Fees in that book are the owner's account's, not the sandbox's: 0.01% a fill (Reduced Fees). The
  sandbox charges 0.03% a fill; its fee is logged beside every trade and is not what the book uses.
- Size (the owner's rule): a multiple of the room, room = closed balance minus $9,500, read when the
  alert fires. A loss shrinks the next trade; a gain grows it. A trade under $25, or one that would
  take the open trades past twice the closed balance, is not sent.
- A cap on trades open at once; an alert beyond it is rated, logged and skipped.
- Two arms, one sandbox account each (the owner, 2026-12-20: "the edge of the boundary aggressive
  version, and maybe the full out aggressive version"):
    model_edge  2 x room, at most 3 open: $1,000 a trade at the start.
    model_full  4 x room, at most 3 open: $2,000 a trade at the start.
  On the history (155 days, MFP coins, this model, open trades counted at their worst point) the
  first never touched the floor, in the order the alerts came or with each minute's worst coins
  taken first, and took about 4 to 6 months to pass. The second passed in about 7 weeks in the
  order the alerts came and failed three times in four with the worst coins taken first: its
  result turns on which coins of a broad move fill the three slots (receipt, TVB-51).
- IF THE COMPUTER STOPS: nothing on MFP closes a trade for the arm, so a trade open at that moment
  stays open until the program runs again; it is then closed at once if its 10 minutes have passed.
  The simulated account, the attempt count and the open trades are kept in a file and picked up on
  restart; alerts during the gap are missed, and equity is not watched during it. A trade that
  closed during the gap with no fill seen is settled at the book on restart and marked estimated.
- Runs 28 days from its first start. Each arm stops opening when its real sandbox balance is
  $20,000 below where it started (a broken-program stop, far outside anything the rules produce), and
  stops if it finds an order or a position on its account that it did not create.

RECORDED  as the earlier arms record, plus, on every alert: the forecast, the inputs it was made
from, the attempt, the closed balance, the room, the size asked for, and why it was not traded when
it was not. The book is recorded for 16 minutes after EVERY alert, so a skipped alert can be read
for what it would have made.

As a service on a server: deploy/spike-fade-model-arm.service starts it at boot and restarts it if
it dies; a stop or a reboot closes the arms' trades first (SIGTERM is handled as Ctrl-C).

    uv run python -m analysis.momentum.spike_fade_model fit           # (first) teach and save the model
    uv run python -m analysis.momentum.spike_fade_model_arm watch     # no account: rates live alerts
    uv run python -m analysis.momentum.spike_fade_model_arm check     # reads only, needs the accounts
    uv run python -m analysis.momentum.spike_fade_model_arm run       # both arms
    uv run python -m analysis.momentum.spike_fade_model_arm flatten   # cancel and close, both arms
"""

from __future__ import annotations

import argparse
import asyncio
import json
import re
import signal
from dataclasses import dataclass, field
from pathlib import Path

import httpx
import pandas as pd
import websockets

from analysis.momentum import spike_fade_model as sm
from analysis.momentum.spike_fade_arms import (
    Arm,
    ArmRunner,
    Hub,
    open_accounts,
    run_start,
    supervise,
    touched,
)
from analysis.momentum.spike_fade_sandbox import (
    HOLD_MIN,
    REST,
    WATCH_MIN,
    Fatal,
    Runner,
    flatten,
    load_key,
    now_ms,
)
from analysis.momentum.spike_fade_study import BAR, DAY, MIN, NTR_N, daily_levels

OUT = Path(__file__).parent / "data" / "spike_fade" / "sandbox_model"
DAYS_RUN = 28
BASE, FLOOR, TARGET = 10_000.0, 9_500.0, 11_000.0
MIN_STAKE = 25.0
BUYING_POWER = 2.0
FEE_RATE = 0.0001  # a fill, the owner's Reduced Fees account; the sandbox charges 0.0003
REAL_MAX_LOSS = 20_000.0
HISTORY_GAP_S = (
    3.0  # between bar-history requests: the key has 30 a minute, shared with the other runners
)
LATE_GAP_S = 0.3  # between requests for a bar that is late at a bar's open
DAILY_BARS = 70  # enough for the whole prior month
SEEN_KEPT = 400
ORPHAN_WAIT_S = 60.0  # for a closing fill to arrive before a vanished trade is settled at the book
PER_CONNECTION = 32  # coins one market connection may carry bars and books for


@dataclass(frozen=True)
class Spec:
    name: str
    account: str
    prefix: str
    mult: float  # trade size as a multiple of the room above the floor
    max_open: int


SPECS = (
    Spec("model_edge", "API Sandbox 6", "tvb51me", 2.0, 3),
    Spec("model_full", "API Sandbox 7", "tvb51mf", 4.0, 3),
)


# ---------------------------------------------------------------- pure parts


@dataclass
class Eval:
    """The simulated $10,000 prop account of one arm."""

    mult: float
    max_open: int
    attempt: int = 1
    closed: float = BASE  # the balance from closed trades
    passed: int = 0
    failed: int = 0
    low: float = BASE  # the lowest equity of this attempt, open trades counted
    trades: int = 0  # entries of this attempt
    past: list = field(default_factory=list)  # one row a finished attempt

    def room(self) -> float:
        return self.closed - FLOOR

    def stake(self, open_notional: float) -> tuple[float | None, str | None]:
        """(dollars for the next trade, None) or (None, why it cannot be sent)."""
        size = self.mult * self.room()
        if size < MIN_STAKE:
            return None, "size under $25"
        if open_notional + size > BUYING_POWER * self.closed:
            return None, "buying power"
        return size, None

    def equity(self, unrealized: float) -> float:
        return self.closed + unrealized

    def mark(self, unrealized: float) -> bool:
        """Note the equity with open trades at this instant; True when it has touched the floor."""
        eq = self.equity(unrealized)
        self.low = min(self.low, eq)
        return eq <= FLOOR

    def settle(self, pnl: float) -> bool:
        """A closed trade's result (after fees); True when the closed balance has reached the target."""
        self.closed += pnl
        self.low = min(self.low, self.closed)
        return self.closed >= TARGET

    def restart(self, outcome: str, at_ms: int, equity: float) -> dict:
        row = {
            "attempt": self.attempt,
            "outcome": outcome,
            "at_ms": at_ms,
            "closed": round(self.closed, 2),
            "equity": round(equity, 2),
            "low": round(self.low, 2),
            "trades": self.trades,
        }
        self.past.append(row)
        self.passed += outcome == "passed"
        self.failed += outcome == "failed"
        self.attempt += 1
        self.closed, self.low, self.trades = BASE, BASE, 0
        return row

    def state(self) -> dict:
        keys = ("attempt", "closed", "passed", "failed", "low", "trades", "past")
        return {k: getattr(self, k) for k in keys}

    def load(self, state: dict) -> None:
        for k, v in state.items():
            if hasattr(self, k):
                setattr(self, k, v)


def retry_after_s(error: str) -> float | None:
    """The wait MFP names in a refused request ("retryAfterMs"), in seconds, at most a minute."""
    m = re.search(r'"retryAfterMs":\s*(\d+)', error)
    return min(int(m.group(1)) / 1000 + 0.5, 60.0) if m else None


def leg_open(leg: dict | None, f: dict, attempt: int) -> dict:
    """Add an opening fill to a trade's record (size-weighted entry; fees at FEE_RATE)."""
    leg = leg or {"side": f.get("side"), "qty": 0.0, "cost": 0.0, "fees": 0.0, "attempt": attempt}
    size, price = float(f["size"]), float(f["price"])
    leg["qty"] += size
    leg["cost"] += size * price
    leg["fees"] += size * price * FEE_RATE
    return leg


def leg_close(leg: dict, f: dict) -> float:
    """Take a closing fill off a trade's record; its result in dollars after both fills' fees at
    FEE_RATE."""
    size, price = min(float(f["size"]), leg["qty"]), float(f["price"])
    if size <= 0:
        return 0.0
    entry = leg["cost"] / leg["qty"]
    share = size / leg["qty"]
    sign = 1 if leg["side"] == "buy" else -1
    pnl = sign * (price - entry) * size - size * price * FEE_RATE - leg["fees"] * share
    leg["fees"] -= leg["fees"] * share
    leg["cost"] -= entry * size
    leg["qty"] -= size
    return pnl


def unrealized(legs: dict[str, dict], tops: dict[str, tuple[float, float]], attempt: int) -> float:
    """What this attempt's open trades would lose or make if closed at market now (bid / ask)."""
    total = 0.0
    for s, leg in legs.items():
        top = tops.get(s)
        if top is None or leg["qty"] <= 0 or leg["attempt"] != attempt:
            continue
        entry = leg["cost"] / leg["qty"]
        if leg["side"] == "buy":
            total += (top[0] - entry) * leg["qty"]
        else:
            total += (entry - top[1]) * leg["qty"]
    return total


def open_notional(legs: dict[str, dict]) -> float:
    return sum(leg["cost"] for leg in legs.values() if leg["qty"] > 0)


def prior_extremes(daily: dict[int, tuple[float, float]], t_ms: int) -> dict[str, tuple]:
    """{"d": (prior day high, low), "w": .., "m": ..} for the UTC day of t_ms, from daily (high, low)
    bars keyed by the day's open. A period counts only when every one of its days is there."""
    if not daily:
        return {}
    d1 = pd.DataFrame(
        [{"t": t, "h": h, "l": lo} for t, (h, lo) in sorted(daily.items())], dtype=float
    )
    d1["t"] = d1["t"].astype("int64")
    day = t_ms - t_ms % DAY
    if day not in daily:  # the day being asked about is still open: it has no bar of its own yet
        today = pd.DataFrame([{"t": day, "h": float("nan"), "l": float("nan")}])
        d1 = pd.concat([d1[d1["t"] < day], today], ignore_index=True)
    lv = daily_levels(d1).set_index("day")
    if day not in lv.index:
        return {}
    row = lv.loc[day]
    return {
        "d": (float(row["pdh"]), float(row["pdl"])),
        "w": (float(row["pwh"]), float(row["pwl"])),
        "m": (float(row["pmh"]), float(row["pml"])),
    }


def level_states(extremes: dict, line: float, ntr: float, way: str) -> dict[str, str]:
    pick = 0 if way == "up" else 1
    return {
        tf: sm.level_state(line, extremes[tf][pick] if tf in extremes else None, ntr, way)
        for tf in ("d", "w", "m")
    }


# ---------------------------------------------------------------- one arm


class ModelArm(ArmRunner):
    def __init__(self, key: str, spec: Spec, end_ms: int, model: sm.Forecaster, out: Path = OUT):
        arm = Arm(spec.name, spec.account, spec.prefix, "near", "market")
        super().__init__(key, arm, end_ms, {}, out)
        self.spec = spec
        self.symbols = list(sm.MFP_SYMBOLS)
        self.closed = {s: {} for s in self.symbols}
        self.allow_missing = True
        self.max_loss = REAL_MAX_LOSS
        self.model = model
        self.tape = sm.Tape()  # the hub gives every arm the same one
        self.daily: dict[str, dict[int, tuple[float, float]]] = {s: {} for s in self.symbols}
        self.extremes: dict[tuple[str, int], dict] = {}
        self.eval = Eval(spec.mult, spec.max_open)
        self.legs: dict[str, dict] = {}  # symbol -> the open trade's fills
        self.seen: list[str] = []  # fill ids already counted
        self.dry = False  # True: no account is read and no order is sent (the watch command)

    # ---- files

    def save_state(self) -> None:
        self.out.mkdir(parents=True, exist_ok=True)
        state = {
            "held": self.held,
            "start_balance": self.start_balance,
            "eval": self.eval.state(),
            "legs": self.legs,
            "seen": self.seen[-SEEN_KEPT:],
        }
        (self.out / "state.json").write_text(json.dumps(state, indent=1), encoding="utf-8")

    def load_state(self) -> None:
        super().load_state()
        path = self.out / "state.json"
        if path.exists():
            state = json.loads(path.read_text(encoding="utf-8"))
            self.eval.load(state.get("eval") or {})
            self.legs = state.get("legs") or {}
            self.seen = list(state.get("seen") or [])

    def reload_tape(self) -> None:
        """After a restart: the alerts of the last two hours, from this arm's own log."""
        since = now_ms() - 2 * 3_600_000
        for path in sorted(self.out.glob("log-*.jsonl"))[-2:]:
            for line in path.read_text(encoding="utf-8").splitlines():
                if '"kind":"touch"' not in line:
                    continue
                r = json.loads(line)
                t = r.get("t") or r["ts"]
                if t >= since:
                    self.tape.add(r["k"], r["s"], "up" if r["side"] == "sell" else "down", t)

    async def start_rest(self) -> None:
        if not self.dry:
            await super().start_rest()
            return
        self.http = httpx.AsyncClient(base_url=REST, headers=self.auth, timeout=20.0)
        status, body = await self.send("GET", "/v1/markets")
        if status != 200:
            raise Fatal(f"could not read the market list ({status})")
        for m in body.get("data", []):
            s = (m.get("market_id") or "").removeprefix("binance|")
            if s in self.closed and m.get("trading_enabled", True) and not m.get("reduce_only"):
                self.markets[s] = m
                self.symbol_of[m["market_id"]] = s
        self.ready.set()

    # ---- the alert

    def blocked(self, s: str) -> str | None:
        why = super().blocked(s)
        if why is not None:
            return why
        if s not in self.markets:
            return "not tradable on MFP"
        busy = set(self.pending) | set(self.held) | set(self.positions)
        if len(busy) >= self.spec.max_open:
            return f"{self.spec.max_open} trades open"
        return None

    def levels_for(self, s: str, t_ms: int) -> dict:
        key = (s, t_ms - t_ms % DAY)
        if key not in self.extremes:
            got = prior_extremes(self.daily.get(s, {}), t_ms)
            if not got:
                return {}
            self.extremes = {k: v for k, v in self.extremes.items() if k[1] == key[1]}
            self.extremes[key] = got
        return self.extremes[key]

    def on_book(self, e: dict) -> None:
        Runner.on_book(self, e)
        if not e.get("bids") or not e.get("asks"):
            return
        s = e.get("symbol")
        ln, top = self.lines.get(s), self.top.get(s)
        if ln is None or top is None:
            return
        if s in self.legs and self.eval.mark(unrealized(self.legs, self.top, self.eval.attempt)):
            self.fail_attempt()
        side = touched(top[0], top[1], ln)
        if side is None or not self.k <= now_ms() < self.k + BAR:
            return
        key = (self.k, s, side)
        if key in self.fired:
            return
        self.fired.add(key)
        way = "up" if side == "sell" else "down"
        line = ln["up_line"] if side == "sell" else ln["dn_line"]
        t_alert = int(e.get("time") or now_ms())
        counts = self.tape.counts(self.k, s, way, t_alert)
        self.tape.add(self.k, s, way, t_alert)
        levels = level_states(self.levels_for(s, t_alert), line, ln["ntr"], way)
        row = self.model.row(s, way, ln, self.k, t_alert, counts, levels)
        forecast = self.model.forecast(row)
        stake = None
        why = None if forecast > self.model.cost else "forecast under the cost"
        if why is None:
            why = self.blocked(s)
        if why is None:
            stake, why = self.eval.stake(open_notional(self.legs))
        self.watch_until[s] = max(self.watch_until.get(s, 0), now_ms() + WATCH_MIN * MIN)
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
            forecast=round(forecast, 5),
            inputs=[round(float(x), 6) for x in row[0]],
            levels=levels,
            attempt=self.eval.attempt,
            balance=round(self.eval.closed, 2),
            room=round(self.eval.room(), 2),
            stake=None if stake is None else round(stake, 2),
        )
        sent = "would be sent" if self.dry else "sent"
        what = f"market {side} ${stake:,.0f} {sent}" if why is None else f"not traded ({why})"
        print(
            f"[{self.arm.name}] {s} {way} alert, forecast {forecast:+.3f}%: {what}",
            flush=True,
        )
        if why is None and not self.dry:
            self.pending.add(s)
            self.eval.trades += 1
            asyncio.create_task(self.fire(self.k, s, side, line, notional=stake))

    # ---- the simulated account

    def on_account_frame(self, frame: dict) -> None:
        super().on_account_frame(frame)
        if frame.get("type") != "fill" or frame.get("account_id") not in (None, self.account_id):
            return
        f = frame.get("fill", {})
        s = self.symbol_of.get(f.get("market_id"))
        fid = f"{f.get('id')}:{f.get('time')}"  # a fill's id is its order's: the time tells partials apart
        if not f.get("id") or fid in self.seen or s is None or f.get("price") is None:
            return
        cid = f.get("client_order_id") or ""
        if not f.get("reduce_only"):
            if not cid.startswith(self.prefix + "-"):
                return
            self.seen.append(fid)
            self.legs[s] = leg_open(self.legs.get(s), f, self.eval.attempt)
            self.save_state()
            return
        leg = self.legs.get(s)
        if leg is None:
            return
        self.seen.append(fid)
        pnl = leg_close(leg, f)
        mine = leg["attempt"] == self.eval.attempt
        if leg["qty"] <= 1e-12:
            self.legs.pop(s, None)
        self.log(
            "trade_closed",
            s=s,
            pnl=round(pnl, 4),
            sandbox_fee=f.get("fee"),
            attempt=leg["attempt"],
            counted=mine,
            balance=round(self.eval.closed + (pnl if mine else 0), 2),
        )
        if mine and self.eval.settle(pnl):
            self.end_attempt("passed", self.eval.closed)
        self.save_state()

    def adopt_snapshot(self, frame: dict) -> None:
        super().adopt_snapshot(frame)
        if any(s not in self.positions for s in self.legs):
            asyncio.create_task(self.settle_orphans())

    async def settle_orphans(self, wait_s: float = ORPHAN_WAIT_S) -> None:
        """A trade in the book with no position on the account (it closed while the program or its
        stream was away). Its closing fill is waited for; if none comes it is settled at the book
        now and marked estimated, so the book never carries a trade that no longer exists."""
        await asyncio.sleep(wait_s)
        for s in [s for s in self.legs if s not in self.positions and s not in self.pending]:
            leg, top = self.legs.pop(s), self.top.get(s)
            entry = leg["cost"] / leg["qty"] if leg["qty"] else 0.0
            price = entry if top is None else (top[0] if leg["side"] == "buy" else top[1])
            mine = leg["attempt"] == self.eval.attempt
            pnl = leg_close(leg, {"size": leg["qty"], "price": price})
            self.log(
                "trade_closed",
                s=s,
                pnl=round(pnl, 4),
                estimated=True,
                attempt=leg["attempt"],
                counted=mine,
                balance=round(self.eval.closed + (pnl if mine else 0), 2),
            )
            print(f"[{self.arm.name}] {s} closed while away: settled at the book now.", flush=True)
            if mine and self.eval.settle(pnl):
                self.end_attempt("passed", self.eval.closed)
        self.save_state()

    def end_attempt(self, outcome: str, equity: float) -> None:
        row = self.eval.restart(outcome, now_ms(), equity)
        self.log("attempt", **row)
        print(
            f"[{self.arm.name}] attempt {row['attempt']} {outcome.upper()}: closed balance"
            f" ${row['closed']:,.2f}, equity ${row['equity']:,.2f}, {row['trades']} trades."
            f" Attempt {self.eval.attempt} starts at ${BASE:,.0f}.",
            flush=True,
        )
        self.save_state()

    def fail_attempt(self) -> None:
        """Equity with open trades touched the floor: the account is gone, so close everything now."""
        eq = self.eval.equity(unrealized(self.legs, self.top, self.eval.attempt))
        self.end_attempt("failed", eq)
        for s, h in list(self.held.items()):
            task = self.closers.pop(s, None)
            if task is not None:
                task.cancel()
            self.closers[s] = asyncio.create_task(self.close_now(s, h["cid"]))


# ---------------------------------------------------------------- the market side


class Feeder(Runner):
    """A second market connection for the coins past the first one's limit. MFP allows one
    connection 64 coin leases across bars and books, so 32 coins; everything it hears goes to the
    hub, which keeps the bars, the clock and the bar history."""

    def __init__(self, key: str, hub: ModelHub, symbols: list[str]):
        super().__init__(key, 0, None, out=hub.out)
        self.hub, self.symbols, self.closed, self.done = hub, symbols, hub.closed, hub.done

    def fail(self, why: str) -> None:
        self.hub.fail(why)

    def on_book(self, e: dict) -> None:
        self.hub.on_book(e)

    def on_tick(self, e: dict) -> None:
        self.hub.on_tick(e)

    def take_candle(self, c: dict) -> None:
        self.hub.take_candle(c)

    async def after_connect(self, ws) -> None:
        return  # the hub reads the bar history for every coin on its own connection


class ModelHub(Hub):
    """The market side for the 34 coins: 15m bars, daily bars, books and marks."""

    def __init__(self, key: str, arms: list[ModelArm], max_bars: int | None, out: Path = OUT):
        super().__init__(key, arms, max_bars, out)
        self.symbols = list(sm.MFP_SYMBOLS)
        self.closed = {s: {} for s in self.symbols}
        self.daily: dict[str, dict[int, tuple[float, float]]] = {s: {} for s in self.symbols}
        self.daily_day = 0
        tape = sm.Tape()
        for a in arms:
            a.closed, a.daily, a.tape = self.closed, self.daily, tape
        if arms:
            arms[0].reload_tape()
        rest = self.symbols[PER_CONNECTION:]
        self.feeders = [
            Feeder(key, self, rest[i : i + PER_CONNECTION])
            for i in range(0, len(rest), PER_CONNECTION)
        ]

    def stream_symbols(self) -> list[str]:
        return self.symbols[:PER_CONNECTION]

    def feeds(self) -> list:
        """The market connections to run: the hub's own and one a feeder."""
        return [self.market_loop, *(f.market_loop for f in self.feeders)]

    def take_candle(self, c: dict) -> None:
        if c.get("interval") == "1d":
            final = c.get("isFinal")
            if final is None:
                final = c.get("closeTime", 0) < now_ms()
            if final and c.get("symbol") in self.daily:
                self.daily[c["symbol"]][int(c["openTime"])] = (float(c["high"]), float(c["low"]))
            return
        super().take_candle(c)

    async def history(self, ws, s: str, interval: str, limit: int) -> None:
        """One coin's bar history. A request MFP puts off (its 30-a-minute budget) is asked again
        after the wait it names, twice at most; without that the coin would have no line for hours."""
        payload = {"provider": "binance", "symbol": s, "interval": interval, "limit": limit}
        for attempt in range(3):
            try:
                for c in await self.ask_stream(ws, "candles.history", payload) or []:
                    self.take_candle({**c, "interval": c.get("interval", interval)})
                return
            except RuntimeError as e:
                wait = retry_after_s(str(e))
                self.log("backfill_error", symbol=s, interval=interval, error=str(e)[:200])
                if wait is None or attempt == 2:
                    return
                await asyncio.sleep(wait)
            except (TimeoutError, websockets.exceptions.ConnectionClosed) as e:
                self.log("backfill_error", symbol=s, interval=interval, error=str(e)[:200])
                return

    async def backfill(self, ws, symbols: list[str], limit: int = NTR_N + 5) -> None:
        """15m history for these coins, paced; then the daily bars when today's are not in yet.
        A request for a late bar (limit 3, at a bar's open) is not slowed to the start-up pace."""
        whole = limit > 3
        for s in symbols:
            await self.history(ws, s, "15m", limit)
            await asyncio.sleep(HISTORY_GAP_S if whole else LATE_GAP_S)
        today = now_ms() - now_ms() % DAY
        if whole and self.daily_day != today:
            for s in self.symbols:
                await self.history(ws, s, "1d", DAILY_BARS)
                await asyncio.sleep(HISTORY_GAP_S)
            have = sum(1 for s in self.symbols if (today - DAY) in self.daily[s])
            self.log("daily_bars", day=today, coins=have)
            if have == len(self.symbols):
                self.daily_day = today

    async def prepare(self, k: int) -> None:
        await super().prepare(k)
        today = k - k % DAY
        if self.daily_day != today and k - today >= 5 * MIN and self.ws_market is not None:
            self.daily_day = today  # ask once; a failed coin keeps yesterday's levels unknown
            asyncio.create_task(self.refresh_daily(self.ws_market, today))
        cutoff = k - 2 * 3_600_000
        if self.arms:
            self.arms[0].tape.forget(cutoff)

    async def refresh_daily(self, ws, today: int) -> None:
        for s in self.symbols:
            await self.history(ws, s, "1d", 3)
            await asyncio.sleep(HISTORY_GAP_S)
        have = sum(1 for s in self.symbols if (today - DAY) in self.daily[s])
        self.log("daily_bars", day=today, coins=have)


# ---------------------------------------------------------------- commands


def build(key: str, max_bars: int | None, started_ms: int, out: Path = OUT):
    model = sm.Forecaster()
    end = started_ms + DAYS_RUN * DAY
    runners = [ModelArm(key, spec, end, model, out) for spec in SPECS]
    return ModelHub(key, runners, max_bars, out), runners, model


async def run_all(key: str, max_bars: int | None) -> None:
    hub, runners, model = build(key, max_bars, run_start(OUT))
    await open_accounts(runners)
    for r in runners:
        r.log(
            "start",
            arm=r.arm.name,
            account=r.account_name,
            model=model.name,
            model_cut=model.meta["cut"],
            coins=sorted(r.markets),
            mult=r.spec.mult,
            max_open=r.spec.max_open,
            base=BASE,
            floor=FLOOR,
            target=TARGET,
            hold_min=HOLD_MIN,
            end_ms=r.end_ms,
            eval=r.eval.state(),
        )
        print(
            f"[{r.arm.name}] on {r.account_name}: {r.spec.mult:g} x room, at most"
            f" {r.spec.max_open} open, {len(r.markets)} coins, model {model.name};"
            f" attempt {r.eval.attempt} at ${r.eval.closed:,.2f}"
        )
    extra = [asyncio.create_task(hub.bar_loop())]
    extra += [asyncio.create_task(f.market_loop()) for f in hub.feeders]
    extra += [asyncio.create_task(hub.watch(r)) for r in runners]
    await supervise(hub, runners, extra)
    if hub.failure or any(r.failure for r in runners):
        raise SystemExit(1)


async def flatten_all(key: str) -> None:
    model = sm.Forecaster()
    for spec in SPECS:
        print(f"[{spec.name}] {spec.account}:")
        r = ModelArm(key, spec, 0, model)
        await flatten(key, r)


def rated_now(hub: ModelHub, r: ModelArm, model: sm.Forecaster) -> list[str]:
    """Each coin's nearer line, its prior levels, and the forecast if that line were touched now."""
    now = now_ms()
    k = now - now % BAR
    out = []
    for s in hub.symbols:
        ln, top = r.lines_for(s, k), r.top.get(s)
        if ln is None or top is None:
            out.append(
                f"  {s:14} bars {len(hub.closed[s])}, book {'yes' if top else 'no'}: not ready"
            )
            continue
        mid = (top[0] + top[1]) / 2
        way = "up" if ln["up_line"] - mid <= mid - ln["dn_line"] else "down"
        line = ln["up_line"] if way == "up" else ln["dn_line"]
        levels = level_states(r.levels_for(s, now), line, ln["ntr"], way)
        counts = r.tape.counts(k, s, way, now)
        f = model.forecast(model.row(s, way, ln, k, now, counts, levels))
        out.append(
            f"  {s:14} mid {mid:<12.8g} {way:4} line {line:<12.8g} ({ln['th']:.2f}% away)"
            f"  day/week/month {levels['d']}/{levels['w']}/{levels['m']}"
            f"  forecast if touched now {f:+.3f}%"
        )
    return out


async def check(key: str, seconds: float = 330.0) -> None:
    """Read-only: both accounts, the streams for 34 coins, the model, the levels, and how each
    coin's nearer line would be rated if it were touched now."""
    hub, runners, model = build(key, 0, now_ms())

    async def show() -> None:
        try:
            end = now_ms() + int(seconds * 1000)
            while now_ms() < end:
                up = all(r.ready.is_set() for r in runners)
                bars = all(len(hub.closed[s]) > NTR_N for s in hub.symbols)
                books = all(len(r.top) >= len(r.markets) for r in runners)
                if up and bars and books and hub.daily_day:
                    break
                if hub.done.is_set() or any(r.done.is_set() for r in runners):
                    break
                await asyncio.sleep(0.5)
            print(f"model {model.name}: cut {model.meta['cut']}, {model.meta['alerts']:,} alerts")
            for r in runners:
                print(
                    f"[{r.arm.name}] {r.account_name}: ready {r.ready.is_set()},"
                    f" {len(r.orders)} resting orders, {len(r.positions)} positions,"
                    f" {len(r.markets)} of {len(r.symbols)} coins tradable;"
                    f" attempt {r.eval.attempt} at ${r.eval.closed:,.2f}"
                )
            print(chr(10).join(rated_now(hub, runners[0], model)))
        finally:
            hub.done.set()

    await open_accounts(runners)
    extra = [asyncio.create_task(f.market_loop()) for f in hub.feeders]
    await supervise(hub, runners, [asyncio.create_task(show()), *extra])
    if hub.failure or any(r.failure for r in runners):
        raise SystemExit(1)


async def watch(key: str, max_bars: int | None, out: Path = OUT / "watch") -> None:
    """No account and no order: the 34 coins' feed, every alert rated and logged as the first arm
    would rate it, with its simulated balance never moving. Proves the feed, the levels and the
    model on live alerts before an account is involved."""
    model = sm.Forecaster()
    arm = ModelArm(key, SPECS[0], now_ms() + DAYS_RUN * DAY, model, out)
    arm.dry = True
    hub = ModelHub(key, [arm], max_bars, out)
    try:
        await arm.start_rest()
    except Fatal as e:
        await arm.http.aclose()
        raise SystemExit(f"STOPPED: {e}") from None
    print(
        f"watching {len(arm.markets)} coins with model {model.name}; nothing is sent."
        f" Start-up reads bar history for about {2 * len(hub.symbols) * HISTORY_GAP_S / 60:.0f} minutes.",
        flush=True,
    )
    arm.log("start", arm="watch", model=model.name, coins=sorted(arm.markets))

    async def table() -> None:
        while not hub.daily_day and not hub.done.is_set():
            await asyncio.sleep(1)
        days = {s: len(hub.daily[s]) for s in hub.symbols}
        print(f"bar history in: daily bars a coin {min(days.values())} to {max(days.values())}")
        print(chr(10).join(rated_now(hub, arm, model)), flush=True)

    tasks = [asyncio.create_task(t()) for t in (*hub.feeds(), hub.bar_loop, table)]
    try:
        await hub.done.wait()
    finally:
        for t in tasks:
            t.cancel()
        await arm.http.aclose()
    if hub.failure:
        raise SystemExit(1)


def stop_like_ctrl_c() -> None:
    """A service's stop (and a server's reboot) arrives as SIGTERM: treat it as Ctrl-C, so the
    arms cancel and close before the program ends and no trade is left open with no timed close."""
    signal.signal(signal.SIGTERM, lambda *_: signal.raise_signal(signal.SIGINT))


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=["watch", "check", "run", "flatten"])
    ap.add_argument("--key-file", type=Path, default=Path.home() / ".mfp_test_key.txt")
    ap.add_argument("--max-bars", type=int, default=None)
    args = ap.parse_args(argv)
    key = load_key(args.key_file)
    if args.cmd == "check":
        asyncio.run(check(key))
    elif args.cmd == "watch":
        try:
            asyncio.run(watch(key, args.max_bars))
        except KeyboardInterrupt:
            print("Stopped watching.", flush=True)
    elif args.cmd == "flatten":
        asyncio.run(flatten_all(key))
    else:
        stop_like_ctrl_c()
        try:
            asyncio.run(run_all(key, args.max_bars))
        except KeyboardInterrupt:
            print("Stopping: cancelling orders and closing positions on both arms.", flush=True)
        finally:
            asyncio.run(flatten_all(key))


if __name__ == "__main__":
    main()
