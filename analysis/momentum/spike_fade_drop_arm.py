"""TVB-59 sandbox drop arms: buy every drop alert, sell ten minutes later, with and without a loss switch.

Runs on MyFundedPerps' SANDBOX (simulated money) as its own program beside the TVB-51 model arms. It
refuses a key that does not start with fp_test_ and never touches a live account. It measures.

FIXED BEFORE ANY ORDER IS SENT (the owner approved the whole table on 2026-12-23; the reasons and the
history behind each line are in SPIKE_FADE_REVIEW_PACKET.md, sections 2 and 13)
- Coins: the 34 crypto perps MyFundedPerps (MFP) lists. One it is not trading at the start is left out.
- Line: the last closed 15m close, less max(0.75%, 3 x the mean true range % of the last 20 closed bars).
- Entry: the first book of the bar whose mid is at or below the line: one market buy, 1x, cross margin.
  At most one a coin a bar, none while the coin is held. Rises are ignored. No model, stop or target.
- Exit: a market close 10 minutes after the entry fill. A close that is refused or not confirmed is sent
  again until the position is gone, and every try is logged.
- At most 3 trades open. An alert beyond that is logged and skipped, not queued.
- Size: 2 x (closed balance - $9,500), read at the alert. Not sent under $25, or if the open trades would
  pass 2 x the closed balance.
- The $10,000 account is kept in the program, at 0.01% a fill (the owner's Reduced Fees; the sandbox's own
  0.03% is logged). It fails when equity with open trades touches $9,500, which never moves: every open
  trade is then closed at once. It passes when closed trades reach $11,000. Then a new $10,000 starts.
- 28 days from the first start.
- Two arms, one sandbox account each, the same in everything but the switch:
    drops_plain    API Sandbox 8   no switch
    drops_switch   API Sandbox 9   the loss switch

THE LOSS SWITCH (drops_switch acts on it; both arms log every reading)
- Every drop alert is followed for ten minutes, whatever happened to it: bought, slots full, coin held, too
  small, or switch already on.
- Reading = the middle of the book ten minutes after the touch, over the middle of the book that fired the
  alert, less 1, in %, less 0.045 (the replay's round-trip cost). The trade's own fill is never used.
- A reading of -3.00 or lower stops new buys for 24 hours, counted from the reading. Every new one starts
  the 24 hours again, also while the switch is on. Open trades run to their time. The pause carries into
  the next $10,000.
- While the coin's price connection is up, the last book held is its price, however old. If the connection is
  down at the ten minutes, the first book after it is back is used, up to 5 minutes late; after that there is no
  reading, and it is logged as such.
- Waiting readings and the end of the pause are kept in the state file and picked up after a restart.

ALSO LOGGED, used by no rule: how far each alert is from the prior day's, week's and month's low.

WHERE IT DIFFERS FROM THE MODEL ARMS' CODE, whose files this one does not change (they are running):
closes have no limit of four tries, on a service stop too (for a minute, then a last look); a trade opened
after a failed account always gets its timed close; an order still on its way when the account fails is closed on
arrival and not counted in the next account; the floor is watched also for a coin whose bars are missing; bar
history is asked for at a slower pace, because MFP's 30 requests a minute are shared by both programs; an
arm stops opening when its REAL sandbox balance is $3,000 down (a broken-program stop: MFP itself ends that
account at $4,000 down in a day or $6,000 in all), and stands down when MFP says the account has ended, closing
its own trades for as long as the program runs; an order MFP has answered or left unanswered keeps its slot
until the account stream shows what became of it. If MFP has ended one account, a restart starts neither arm.

LIMITS OF THE ONE SANDBOX KEY: 5 price connections (this program holds 2, the model arms 2: do not start
`check` or `watch` while both services run), 60 reads an hour, 30 bar-history requests a minute.

    uv run python -m analysis.momentum.spike_fade_drop_arm check      # reads only
    uv run python -m analysis.momentum.spike_fade_drop_arm watch      # live alerts and readings, no orders
    uv run python -m analysis.momentum.spike_fade_drop_arm run        # both arms
    uv run python -m analysis.momentum.spike_fade_drop_arm flatten    # cancel and close, both arms
"""

from __future__ import annotations

import argparse
import asyncio
import itertools
import json
import math
import os
import sys
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import httpx
from websockets.protocol import State

from analysis.momentum.spike_fade_arms import (
    ArmRunner,
    Hub,
    open_accounts,
    run_start,
    supervise,
    touched,
)
from analysis.momentum.spike_fade_model_arm import (
    BASE,
    FLOOR,
    LATE_GAP_S,
    TARGET,
    Feeder,
    ModelArm,
    ModelHub,
    Spec,
    leg_close,
    leg_open,
    open_notional,
    prior_extremes,
    stop_like_ctrl_c,
    unrealized,
)
from analysis.momentum.spike_fade_sandbox import (
    HOLD_MIN,
    REST,
    WATCH_MIN,
    Runner,
    flatten,
    limit_price,
    load_key,
    now_ms,
)
from analysis.momentum.spike_fade_study import BAR, DAY, MIN, NTR_N

OUT = Path(__file__).parent / "data" / "spike_fade" / "sandbox_drops"
DAYS_RUN = 28
READ_AFTER_MS = HOLD_MIN * MIN
READ_LATE_MS = 5 * MIN
READ_COST = 0.045  # %, the replay's round trip
BAD = -3.0  # %, a reading at or under this turns the switch on
PAUSE_MS = DAY
MIND_S = 0.25  # how often due readings are looked for
MEND_S = 5.0  # how often a held trade is checked to have its timed close
ASK_GAPS_S = (
    0.0,
    300.0,
    900.0,
)  # between one hour's position reads: the key has 60 GETs an hour in all
REAL_MAX_LOSS = 3_000.0
STOP_S = 60.0  # how long a service stop, or an arm that failed, keeps trying to close
FILL_SETTLED_MS = 10_000  # a fill younger than this may not be in a position read yet
CLOSED_WAIT_S = 20.0  # after an accepted close, for the position's closed event
ENDED = ("rejected", "canceled", "expired")
UNSEEN_MS = (
    90_000  # an entry the stream never shows: a dead stream is noticed and read again in 45 s
)
AGAIN_S = 30.0  # between a failed arm's rounds of closing
START_GAP_S = 6.0  # between bar-history requests at a start or reconnect
DAILY_AFTER = 25 * MIN  # yesterday's daily bars: after the model arms have asked for theirs


@dataclass(frozen=True)
class DropSpec(Spec):
    switch: bool = False


SPECS = (
    DropSpec("drops_plain", "API Sandbox 8", "tvb59dp", 2.0, 3, switch=False),
    DropSpec("drops_switch", "API Sandbox 9", "tvb59ds", 2.0, 3, switch=True),
)


# ---------------------------------------------------------------- pure parts


def middle(top: tuple[float, float]) -> float:
    return (top[0] + top[1]) / 2


def reading(mid_touch: float, mid_later: float) -> float:
    """What the alert would have closed at, in %: middle to middle, less the replay's cost."""
    return (mid_later / mid_touch - 1) * 100 - READ_COST


def is_bad(pct: float) -> bool:
    return pct <= BAD + 1e-9


def close_wait(attempt: int) -> float:
    """Seconds before the next try of a close: 2, 2, 4, 4, 8, 8, 16, 16, then 30."""
    return min(2.0 * 2 ** min(attempt // 2, 10), 30.0)


def low_gaps(extremes: dict, mid: float) -> dict[str, float | None]:
    """How far the price is above (+) or below (-) the prior day's, week's and month's low, in %."""
    out = {}
    for tf in ("d", "w", "m"):
        low = extremes[tf][1] if tf in extremes else math.nan
        out[tf] = round((mid / low - 1) * 100, 3) if math.isfinite(low) and low > 0 else None
    return out


def utc(ms: int) -> str:
    return datetime.fromtimestamp(ms / 1000, UTC).strftime("%Y-%m-%d %H:%M:%S UTC")


# ---------------------------------------------------------------- one arm


class DropArm(ModelArm):
    def __init__(self, key: str, spec: DropSpec, end_ms: int, out: Path = OUT):
        super().__init__(key, spec, end_ms, None, out)
        self.hub: DropHub | None = None
        self.readings: dict[str, dict] = {}  # "bar-coin" -> an alert waiting for its ten minutes
        self.pause_until = 0  # no new buy before this moment (ms); only the switch arm sets it
        self.sent_in: dict[str, int] = {}  # coin -> the attempt its last order was sent in
        self.max_loss = REAL_MAX_LOSS
        self.asked: list[float] = []  # when the positions were read over REST, the last hour
        self.ids: dict[
            str, str
        ] = {}  # coin -> its position's id, so a stop can close without a read
        self.refused: set[str] = set()  # our closes that MFP accepted and then ended unfilled
        self.unseen: dict[
            str, int
        ] = {}  # coin -> when its order went out, until the stream shows it
        self.adopted: set[str] = (
            set()
        )  # entry orders taken from a read of the fills, not the stream
        self.no_key = False  # MFP refused the key: nothing more can be closed from here
        self.mended = -math.inf
        self.tasks: set[asyncio.Task] = set()

    def spawn(self, work) -> asyncio.Task:
        task = asyncio.create_task(work)
        self.tasks.add(task)
        task.add_done_callback(self.tasks.discard)
        return task

    # ---- files

    def save_state(self) -> None:
        """Everything a restart needs, swapped in whole so a crash cannot leave half a file."""
        self.out.mkdir(parents=True, exist_ok=True)
        self.ids |= {s: p["id"] for s, p in self.positions.items() if p.get("id")}
        self.ids = {s: i for s, i in self.ids.items() if s in self.held}
        state = {
            "held": self.held,
            "ids": self.ids,
            "start_balance": self.start_balance,
            "eval": self.eval.state(),
            "legs": self.legs,
            "seen": self.seen[-400:],
            "readings": self.readings,
            "pause_until": self.pause_until,
        }
        part = self.out / "state.json.part"
        part.write_text(json.dumps(state, indent=1), encoding="utf-8")
        os.replace(part, self.out / "state.json")

    def load_state(self) -> None:
        super().load_state()
        path = self.out / "state.json"
        if path.exists():
            state = json.loads(path.read_text(encoding="utf-8"))
            self.ids = state.get("ids") or {}
            self.readings = state.get("readings") or {}
            self.pause_until = int(state.get("pause_until") or 0)

    def reload_tape(self) -> None:
        return  # the count of other coins' alerts was the model's input

    # ---- the alert

    def blocked(self, s: str) -> str | None:
        now = now_ms()
        if now < self.pause_until:
            return "loss switch on"
        why = ArmRunner.blocked(self, s)
        if why is not None:
            return why
        self.unseen = {x: t for x, t in self.unseen.items() if now - t < UNSEEN_MS}
        busy = set(self.pending) | set(self.held) | set(self.positions) | set(self.unseen)
        if s in busy or s in self.legs:
            return "holds a position"
        if len(busy) >= self.spec.max_open:
            return f"{self.spec.max_open} trades open"
        return None

    def log(self, kind: str, **fields) -> None:
        if kind == "market_sent":  # the shared code's record of an entry's answer
            status, s = fields["status"], fields["s"]
            refused = 400 <= status < 500 or fields.get("order_status") in ENDED
            if not refused and s not in self.held:
                self.unseen[s] = now_ms()  # it may be a trade: its slot stays taken until we know
        super().log(kind, **fields)

    def levels_for(self, s: str, t_ms: int) -> dict:
        day = t_ms - t_ms % DAY
        if day - DAY not in self.daily.get(
            s, {}
        ):  # yesterday's bar is not in yet: do not keep this
            return prior_extremes(self.daily.get(s, {}), t_ms)
        return super().levels_for(s, t_ms)

    def on_book(self, e: dict) -> None:
        Runner.on_book(self, e)
        if not e.get("bids") or not e.get("asks"):
            return
        s = e.get("symbol")
        ln, top = self.lines.get(s), self.top.get(s)
        if top is None:
            return
        if s in self.legs and self.eval.mark(unrealized(self.legs, self.top, self.eval.attempt)):
            self.fail_attempt()
        now = now_ms()
        if ln is None or s not in self.markets or not self.k <= now < self.k + BAR:
            return
        if touched(top[0], top[1], ln) != "buy" or (self.k, s, "buy") in self.fired:
            return
        self.fired.add((self.k, s, "buy"))
        mid, stake = middle(top), None
        why = self.blocked(s)
        if why is None:
            stake, why = self.eval.stake(open_notional(self.legs))
        self.watch_until[s] = max(self.watch_until.get(s, 0), now + WATCH_MIN * MIN)
        self.readings[f"{self.k}-{s}"] = {
            "s": s,
            "k": self.k,
            "mid": mid,
            "t": now,
            "due": now + READ_AFTER_MS,
            "why": why,
        }
        if why is None and not self.dry:
            self.pending.add(s)
            self.eval.trades += 1
            self.sent_in[s] = self.eval.attempt
            self.spawn(self.fire(self.k, s, "buy", ln["dn_line"], notional=stake))
        self.save_state()
        self.log(
            "touch",
            k=self.k,
            s=s,
            side="buy",
            line=ln["dn_line"],
            b=top[0],
            a=top[1],
            t=e.get("time"),
            why=why,
            th=ln["th"],
            low_gaps=low_gaps(self.levels_for(s, now), mid),
            attempt=self.eval.attempt,
            balance=round(self.eval.closed, 2),
            room=round(self.eval.room(), 2),
            stake=None if stake is None else round(stake, 2),
            open=len(set(self.pending) | set(self.held) | set(self.positions)),
            pause_until=self.pause_until or None,
        )
        sent = "would be sent" if self.dry else "sent"
        what = f"market buy ${stake:,.0f} {sent}" if why is None else f"not traded ({why})"
        print(f"[{self.arm.name}] {s} drop alert: {what}", flush=True)

    # ---- the loss switch

    def take_readings(self) -> None:
        """Read every alert whose ten minutes are up; a coin whose feed is down waits up to 5 more."""
        now = now_ms()
        for key, r in list(self.readings.items()):
            late = now - r["due"]
            if late < 0:
                continue
            top = self.hub.book_now(r["s"]) if late <= READ_LATE_MS else None
            if top is None and late <= READ_LATE_MS:
                continue
            del self.readings[key]
            row = {"s": r["s"], "k": r["k"], "t": r["t"], "why": r["why"], "late_ms": late}
            if top is None:
                self.log("reading", **row, pct=None)
                print(
                    f"[{self.arm.name}] {r['s']}: no price at ten minutes, no reading", flush=True
                )
            else:
                pct = reading(r["mid"], middle(top))
                bad = is_bad(pct)
                if bad and self.spec.switch:
                    self.pause_until = now + PAUSE_MS
                self.log(
                    "reading",
                    **row,
                    pct=round(pct, 5),
                    bad=bad,
                    mid=r["mid"],
                    b=top[0],
                    a=top[1],
                    book_age_ms=now - self.hub.book_at[r["s"]],
                    pause_until=self.pause_until or None,
                )
                if bad:
                    then = (
                        f"no new buy until {utc(self.pause_until)}"
                        if self.spec.switch
                        else "this account has no switch"
                    )
                    print(f"[{self.arm.name}] {r['s']} read {pct:+.2f}%: {then}", flush=True)
            self.save_state()

    async def mind(self) -> None:
        """The arm's clock: due readings, and a check that every held trade has its timed close."""
        while not self.done.is_set():
            self.take_readings()
            if self.ready.is_set() and time.monotonic() - self.mended >= MEND_S:
                self.mended = time.monotonic()
                self.mend_closers()
            await asyncio.sleep(MIND_S)

    def mend_closers(self) -> None:
        for s, h in list(self.held.items()):
            task = self.closers.get(s)
            if task is not None and not task.done():
                continue
            err = task.exception() if task is not None and not task.cancelled() else None
            self.log("closer_restarted", s=s, error=repr(err)[:300] if err else None)
            self.closers[s] = asyncio.create_task(self.close_when_due(s, h))

    # ---- the exit

    def price_for(self, s: str) -> float | None:
        """The price a close names. MFP requires one and fills at its own book whatever it says, so an old
        one, or the entry's, never holds a close up."""
        if s in self.top:
            return limit_price(middle(self.top[s]))
        leg = self.legs.get(s)
        if leg and leg["qty"] > 0:
            return limit_price(leg["cost"] / leg["qty"])
        entry = self.positions.get(s, {}).get("entry_price")
        return limit_price(float(entry)) if entry else None

    async def try_close(self, s: str, pid: str, cid: str, attempt: int, tries: int = 3) -> tuple:
        """One close request, logged: (MFP's status, its order, the order id sent)."""
        body = {
            "type": "market",
            "expected_price": self.price_for(s),
            "client_order_id": f"{self.prefix}x{attempt}-{now_ms()}-{cid}"[:128],
        }
        sent, top, sid = now_ms(), self.top.get(s, (None, None)), body["client_order_id"]
        status, answer = await self.send(
            "POST", f"/v1/positions/{pid}/close", body, idem=sid, tries=tries
        )
        err, order = answer.get("error") or {}, answer.get("data") or {}
        self.log(
            "close",
            s=s,
            sent=sent,
            b=top[0],
            a=top[1],
            status=status,
            order_status=order.get("status"),
            fill_price=order.get("fill_price"),
            code=err.get("code"),
            rule=err.get("rule_id"),
            details=err.get("details"),
            attempt=attempt,
        )
        return status, order, sid

    async def close_now(self, s: str, cid: str) -> None:
        """Close one position at market, again and again until it is gone; every try is logged."""
        attempt = 0
        while not self.done.is_set():
            h, p = self.held.get(s), self.positions.get(s)
            if h is None or h.get("cid") != cid:
                self.log("close_skipped", s=s, why="already flat or a different position")
                return
            if p is None or self.price_for(s) is None:
                if p is None and now_ms() - h["fill_time"] >= FILL_SETTLED_MS:
                    await self.ask_position(s)
                await asyncio.sleep(1.0)
                continue
            status, order, sid = await self.try_close(s, p["id"], cid, attempt)
            accepted = status in (200, 201)
            if accepted and order.get("status") not in ENDED:
                for _ in range(int(CLOSED_WAIT_S / 0.25)):
                    if self.positions.get(s, {}).get("id") != p["id"]:
                        return
                    if sid in self.refused:
                        break
                    await asyncio.sleep(0.25)
                else:
                    if order.get("status") == "filled":  # closed; only the stream did not say so
                        self.booked(s, order)
                        return
            attempt += 1
            if status == 404 or attempt >= 4:
                await self.ask_position(s)
            if attempt == 4 or attempt % 20 == 0:
                print(
                    f"[{self.arm.name}] {s} is still open after {attempt} tries to close it;"
                    f" trying again until it is flat ({self.account_name}).",
                    flush=True,
                )
            await asyncio.sleep(close_wait(attempt - 1))

    def booked(self, s: str, order: dict) -> None:
        """MFP answered that the close filled and no stream event says so: take it from the answer."""
        self.positions.pop(s, None)
        self.held.pop(s, None)
        leg, price = self.legs.get(s), order.get("fill_price")
        if leg is not None and price:
            del self.legs[s]
            pnl = leg_close(leg, {"size": leg["qty"], "price": price})
            mine = leg["attempt"] == self.eval.attempt
            passed = mine and self.eval.settle(pnl)
            self.log(
                "trade_closed",
                s=s,
                pnl=round(pnl, 4),
                sandbox_fee=order.get("fee"),
                attempt=leg["attempt"],
                counted=mine,
                from_answer=True,
                balance=round(self.eval.closed, 2),
            )
            if passed:
                self.end_attempt("passed", self.eval.closed)
        self.save_state()

    async def read_open(self) -> dict[str, dict] | None:
        """coin -> open position, read over REST: at once, then after 5 minutes, then every 15. None when it
        is too soon to ask or MFP did not answer, which says nothing about what is open."""
        now = time.monotonic()
        self.asked = [t for t in self.asked if now - t < 3_600]
        if self.asked and now - self.asked[-1] < ASK_GAPS_S[min(len(self.asked), 2)]:
            return None
        self.asked.append(now)
        status, body = await self.send(
            "GET", f"/v1/positions?account_id={self.account_id}&limit=100", tries=1
        )
        rows = None
        if status == 200:
            rows = {self.symbol_of.get(p.get("market_id")): p for p in body.get("data") or []}
        seen = None if rows is None else sorted(map(str, rows))
        self.log("position_read", status=status, open=seen)
        return rows

    async def ask_position(self, s: str) -> None:
        """Does MFP still hold this coin? When it does not, the trade is dropped here and settled from its
        closing fill, or at the book."""
        rows = await self.read_open()
        if rows is None:
            return
        if s in rows:
            self.positions[s] = rows[s]
            return
        self.positions.pop(s, None)
        self.held.pop(s, None)
        self.save_state()
        if s in self.legs:
            self.spawn(self.settle_orphans())

    async def shut(self, s: str, pid: str, seconds: float) -> bool:
        """Close with no stream to listen to (a service stop, or an arm that failed): MFP's own answer
        says when it is done. True when the position is gone."""
        end, cid = time.monotonic() + seconds, self.held.get(s, {}).get("cid", s)
        for attempt in itertools.count():
            status, order, _ = await self.try_close(s, pid, f"stop-{cid}", attempt, tries=1)
            if status in (200, 201) and order.get("status") == "filled":
                self.booked(s, order)
                return True
            if status == 404:
                return True
            self.no_key = status in (401, 403)
            if self.no_key or time.monotonic() + close_wait(attempt) > end:
                return False
            await asyncio.sleep(close_wait(attempt))
        return False

    async def stand_down(self) -> None:
        """This arm failed while the other runs on: close every trade that is its own, and keep at it for as
        long as the program runs. A position it did not open is left alone."""
        for t in self.closers.values():
            t.cancel()
        left, closed, told = set(self.pending) | set(self.unseen), 0, False
        while self.pending:  # an order on its way when the arm failed: wait for its answer
            await asyncio.sleep(MIND_S)
        left |= set(self.held)
        while left and not self.no_key and not self.hub.done.is_set():
            if told or any(s not in self.positions and s not in self.ids for s in left):
                rows = await self.read_open()
                if rows is not None:
                    self.positions |= {s: rows[s] for s in left if s in rows}
                    left &= set(rows)
            ids = {s: self.positions.get(s, {}).get("id") or self.ids.get(s) for s in left}
            ids = {s: i for s, i in ids.items() if i}
            gone = await asyncio.gather(*(self.shut(s, i, STOP_S) for s, i in ids.items()))
            done = {s for s, ok in zip(ids, gone, strict=True) if ok}
            closed, left = closed + len(done), left - done
            if left and not told:
                told = True
                self.log("stand_down", closed=closed, left=sorted(left))
                print(
                    f"[{self.arm.name}] STILL OPEN on {self.account_name}: {sorted(left)};"
                    " trying again every half minute.",
                    flush=True,
                )
            if left:
                await asyncio.sleep(AGAIN_S)
        self.save_state()
        self.log("stand_down", closed=closed, left=sorted(left))
        note = f"; CLOSE BY HAND on {self.account_name}: {sorted(left)}" if left else ""
        print(f"[{self.arm.name}] stood down: {closed} positions closed{note}", flush=True)

    def on_entry_fill(self, s: str, f: dict) -> None:
        # an earlier trade's finished close must not stand in for this one's
        self.closers.pop(s, None)
        self.unseen.pop(s, None)
        if s not in self.legs and f.get("price") is None and f.get("fill_price"):
            # found on the account by a read of the fills (a crash, or a lost stream): book its entry too
            if f.get("id"):
                self.adopted.add(f["id"])
            row = {**f, "price": f["fill_price"]}
            self.legs[s] = leg_open(None, row, self.eval.attempt)
        super().on_entry_fill(s, f)
        if self.sent_in.get(s, self.eval.attempt) != self.eval.attempt:
            if self.eval.past and self.eval.past[-1]["outcome"] == "failed":
                self.held[s]["due"] = now_ms()  # its account is already gone: close it on arrival
                self.save_state()

    def on_account_frame(self, frame: dict) -> None:
        f = frame.get("fill") or {}
        if f.get("id") in self.adopted:
            self.seen.append(f"{f['id']}:{f.get('time')}")  # booked already, from the read
        super().on_account_frame(frame)
        kind, account = frame.get("type"), frame.get("account") or {}
        if frame.get("account_id") not in (None, self.account_id):
            return
        if kind == "snapshot":  # what the account holds is known again
            self.unseen = {s: t for s, t in self.unseen.items() if s in self.pending}
            balance = account.get("balance")
            if balance is not None and float(balance) < self.start_balance - self.max_loss:
                self.halted = True
        if kind in ("snapshot", "account") and account.get("status") in (
            "passed",
            "failed",
            "closed",
        ):
            self.fail(f"MFP has ended {self.account_name}: {account['status']}")
        if kind == "position" and frame.get("event") == "opened":
            self.save_state()  # with the position's id
        o = frame.get("order") or {}
        if kind == "order" and (frame.get("event") in ENDED or o.get("status") in ENDED):
            if (o.get("client_order_id") or "").startswith(self.prefix + "x"):
                self.refused.add(o["client_order_id"])
            else:
                self.unseen.pop(self.symbol_of.get(o.get("market_id")), None)
        if kind != "fill" or f.get("reduce_only"):
            return
        s = self.symbol_of.get(f.get("market_id"))
        if (
            s in self.legs
            and self.sent_in.get(s, self.legs[s]["attempt"]) != self.legs[s]["attempt"]
        ):
            self.legs[s]["attempt"] = self.sent_in[s]
            self.save_state()

    # ---- the end

    async def account_loop(self) -> None:
        if self.dry:
            await self.done.wait()
        else:
            await super().account_loop()

    async def wind_down(self) -> None:
        """After the last bar: open trades reach their timed close and waiting alerts their reading."""
        while not self.done.is_set() and self.readings:
            await asyncio.sleep(1)
        await super().wind_down()


# ---------------------------------------------------------------- the market side


class SaysWhy:
    """Logs what MFP answered when it refuses a price connection (the shared code keeps the status)."""

    def log(self, kind: str, **fields) -> None:
        if kind == "market_down":
            r = getattr(sys.exception(), "response", None)
            if r is not None:
                fields["body"] = (r.body or b"")[:300].decode("utf-8", "replace")
                fields["retry_after"] = r.headers.get("Retry-After")
        super().log(kind, **fields)


class DropFeeder(SaysWhy, Feeder):
    pass


class DropHub(SaysWhy, ModelHub):
    """The 34 coins' bars and books, and which connection each coin's last book came over."""

    def __init__(self, key: str, arms: list[DropArm], max_bars: int | None, out: Path = OUT):
        super().__init__(key, arms, max_bars, out)
        self.feeders = [DropFeeder(key, self, f.symbols) for f in self.feeders]
        self.line_of = {s: f for f in self.feeders for s in f.symbols}
        self.book_ws: dict[str, object] = {}
        self.book_at: dict[str, int] = {}
        for a in arms:
            a.hub = self

    def on_book(self, e: dict) -> None:
        s = e.get("symbol")
        if s in self.closed and e.get("bids") and e.get("asks"):
            self.top[s] = (float(e["bids"][0]["px"]), float(e["asks"][0]["px"]))
            self.book_ws[s] = self.line_of.get(s, self).ws_market
            self.book_at[s] = now_ms()
        super().on_book(e)

    def book_now(self, s: str) -> tuple[float, float] | None:
        """The coin's last book; None while its connection is down, or has sent none since it came up."""
        ws = self.line_of.get(s, self).ws_market
        if ws is None or ws.state is not State.OPEN or self.book_ws.get(s) is not ws:
            return None
        return self.top[s]

    async def backfill(self, ws, symbols: list[str], limit: int = NTR_N + 5) -> None:
        """The model hub's, at half its pace: MFP's 30 requests a minute are shared by both programs."""
        whole = limit > 3
        for s in symbols:
            await self.history(ws, s, "15m", limit)
            await asyncio.sleep(START_GAP_S if whole else LATE_GAP_S)
        today = now_ms() - now_ms() % DAY
        if whole and self.daily_day != today and now_ms() - today >= DAILY_AFTER:
            self.daily_day = today
            await self.refresh_daily(ws, today, 70)

    async def prepare(self, k: int) -> None:
        await Hub.prepare(self, k)
        today = k - k % DAY
        if self.daily_day != today and k - today >= DAILY_AFTER and self.ws_market is not None:
            self.daily_day = today
            asyncio.create_task(self.refresh_daily(self.ws_market, today))

    async def refresh_daily(self, ws, today: int, limit: int = 70) -> None:
        for s in self.symbols:
            await self.history(ws, s, "1d", limit)
            await asyncio.sleep(START_GAP_S)
        have = sum(1 for s in self.symbols if (today - DAY) in self.daily[s])
        self.log("daily_bars", day=today, coins=have)


# ---------------------------------------------------------------- commands


def build(key: str, max_bars: int | None, started_ms: int, out: Path = OUT, dry: bool = False):
    end = started_ms + DAYS_RUN * DAY
    arms = [DropArm(key, spec, end, out) for spec in SPECS]
    for a in arms:
        a.dry = dry
    return DropHub(key, arms, max_bars, out), arms


async def run_all(key: str, max_bars: int | None, out: Path = OUT, dry: bool = False) -> None:
    hub, arms = build(key, max_bars, now_ms() if dry else run_start(out), out, dry)
    await open_accounts(arms)
    for r in arms:
        r.log(
            "start",
            arm=r.arm.name,
            account=r.account_name,
            dry=dry,
            coins=sorted(r.markets),
            mult=r.spec.mult,
            max_open=r.spec.max_open,
            switch=r.spec.switch,
            base=BASE,
            floor=FLOOR,
            target=TARGET,
            hold_min=HOLD_MIN,
            end_ms=r.end_ms,
            pause_until=r.pause_until or None,
            waiting=len(r.readings),
            eval=r.eval.state(),
        )
        print(
            f"[{r.arm.name}] {'no orders, watching only' if dry else 'on ' + r.account_name}:"
            f" every drop on {len(r.markets)} coins, {r.spec.mult:g} x room, at most"
            f" {r.spec.max_open} open, loss switch {'yes' if r.spec.switch else 'no'}; attempt"
            f" {r.eval.attempt} at ${r.eval.closed:,.2f}; ends {utc(r.end_ms)}",
            flush=True,
        )
    extra = [asyncio.create_task(hub.bar_loop())]
    extra += [asyncio.create_task(f.market_loop()) for f in hub.feeders]
    extra += [asyncio.create_task(hub.watch(r)) for r in arms]
    extra += [asyncio.create_task(r.mind()) for r in arms]
    await supervise(hub, arms, extra)
    if hub.failure or any(r.failure for r in arms):
        raise SystemExit(1)


async def stop_arm(key: str, spec: DropSpec, out: Path = OUT) -> None:
    """Close what the arm's own state file says is open, trying again for a minute; no reads needed."""
    r = DropArm(key, spec, 0, out)
    r.load_state()
    if not r.ids:
        return
    r.http = httpx.AsyncClient(base_url=REST, headers=r.auth, timeout=20.0)
    try:
        gone = await asyncio.gather(*(r.shut(s, i, STOP_S) for s, i in list(r.ids.items())))
    finally:
        await r.http.aclose()
    print(f"[{spec.name}] {sum(gone)} of {len(gone)} open trades closed", flush=True)


async def flatten_all(key: str) -> None:
    await asyncio.gather(*(stop_arm(key, spec) for spec in SPECS))
    print("last look at both accounts:", flush=True)  # closes anything of the arms' still there
    await asyncio.gather(*(flatten(key, DropArm(key, spec, 0)) for spec in SPECS))


async def check(key: str, seconds: float = 330.0) -> None:
    """Read-only: both accounts, the 34 coins' bars and books, and each coin's line now."""
    hub, arms = build(key, 0, now_ms())

    async def show() -> None:
        try:
            end = now_ms() + int(seconds * 1000)
            while (
                now_ms() < end and not hub.done.is_set() and not any(r.done.is_set() for r in arms)
            ):
                up = all(r.ready.is_set() for r in arms)
                bars = all(len(hub.closed[s]) > NTR_N for s in hub.symbols)
                if up and bars and all(hub.book_now(s) for s in arms[0].markets):
                    break
                await asyncio.sleep(0.5)
            for r in arms:
                print(
                    f"[{r.arm.name}] {r.account_name}: ready {r.ready.is_set()},"
                    f" {len(r.orders)} resting orders, {len(r.positions)} positions,"
                    f" {len(r.markets)} of {len(r.symbols)} coins tradable, balance"
                    f" ${r.start_balance or 0:,.2f}; attempt {r.eval.attempt} at ${r.eval.closed:,.2f}"
                )
            k = now_ms() - now_ms() % BAR
            for s in hub.symbols:
                ln, top = arms[0].lines_for(s, k), hub.book_now(s)
                if ln is None or top is None:
                    n = len(hub.closed[s])
                    print(f"  {s:14} bars {n}, book {'yes' if top else 'no'}: not ready")
                    continue
                away = (middle(top) / ln["dn_line"] - 1) * 100
                print(
                    f"  {s:14} mid {middle(top):<12.8g} line {ln['dn_line']:<12.8g}"
                    f" ({ln['th']:.2f}% under the last close; price is {away:+.2f}% from it)"
                )
        finally:
            hub.done.set()

    await open_accounts(arms)
    extra = [asyncio.create_task(f.market_loop()) for f in hub.feeders]
    await supervise(hub, arms, [asyncio.create_task(show()), *extra])
    if hub.failure or any(r.failure for r in arms):
        raise SystemExit(1)


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=["check", "watch", "run", "flatten"])
    ap.add_argument("--key-file", type=Path, default=Path.home() / ".mfp_test_key.txt")
    ap.add_argument("--max-bars", type=int, default=None)
    args = ap.parse_args(argv)
    key = load_key(args.key_file)
    if args.cmd == "check":
        asyncio.run(check(key))
    elif args.cmd == "watch":
        try:
            asyncio.run(run_all(key, args.max_bars, OUT / "watch", dry=True))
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
