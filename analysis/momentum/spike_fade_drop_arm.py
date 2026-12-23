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
  trade is then closed at once. Equity is the closed balance, plus open trades at the price they could be
  sold at, less the entry fees paid on them; it is looked at on every book and at every close (ruled
  2026-12-23). It passes when closed trades reach $11,000. Then a new $10,000 starts.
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

WHERE IT DIFFERS FROM THE MODEL ARMS' CODE, whose files this one leaves alone (they are running; the two
edits TVB-60 made to spike_fade_sandbox.py are the owner's ruling of 2026-12-23 for that program, listed in
deploy/SPIKE_FADE_RESTART_NOTES.md section 3, and this program runs neither of them):
closes have no limit of four tries, on a service stop too (for a minute, then a last look); a trade opened
after a failed account always gets its timed close; an order still on its way when the account fails is closed on
arrival and not counted in the next account; the floor is watched also for a coin whose bars are missing; bar
history is asked for at a slower pace, because MFP's 30 requests a minute are shared by both programs; an
arm stops opening when its REAL sandbox balance is $3,000 down (a broken-program stop: MFP itself ends that
account at $4,000 down in a day or $6,000 in all), and stands down when MFP says the account has ended, closing
its own trades for as long as the program runs. If MFP has ended one account, a restart starts neither arm.

AFTER THE CODEX REVIEW (TVB-60, 2026-12-23; docs/reviews/tvb59-codex-audit.md)
- A buy MFP answers as filled is a trade from that answer on: its record and its ten minutes do not wait
  for the account stream. The stream's own copy of the fill is known by its id and counted once.
- A buy whose fate is not known keeps its slot until there is proof: the stream shows its fill or its end, a
  snapshot or a read taken ten seconds or more after it shows nothing on the coin, or the stream has been
  up for ninety seconds since without showing it. Time alone frees nothing.
- No new buy while the account stream is down, or while MFP says its own feed is behind. Sells go on.
- A buy that waited behind other requests is held back if the switch, the loss stop or a new $10,000
  came in the meantime.
- A sell, a result or a "nothing there" read is applied only to the trade it was meant for.
- A position on the account with no trade in the book for ten seconds is given one from MFP's fills, and a
  trade in the book with no position for a minute is settled.
- A reading that is due is taken before the next alert is judged. And it is taken from the book held
  when its ten minutes were up, or after an outage from the first book that comes back: the arm's clock
  looks four times a second, which let a book up to a quarter second later stand in for either.
- A buy still on its way when the $10,000 account fails is saved as that account's, so a restart that
  finds it on MFP closes it on arrival and does not count it in the new account.
- A stop and a failed arm keep looking until MFP shows nothing open, and say so when they could not check.
  A stop that could not confirm both accounts flat ends with an error.
- `check` reads. It cannot send an order, and it writes no file of the run.
And from the check of this change against MFP's documents, the same day:
- The stream can run late. A late copy of a buy whose trade is already sold and booked opens nothing.
- MFP answering 409 to a buy (that order id was used before) is a buy of unknown fate, not a refusal.
- "MFP's own feed is behind" ends with its next good heartbeat; it never stands in for a dropped
  connection or a snapshot that has not come.
- The stop's last look reads the working orders again after a cancel, and closes positions even when the
  orders could not be read.

And from a second reader of the change, the same day (rare paths, each with its test):
- Every late event of a position already closed and booked is left aside, not only its "closed": a
  late "opened" could give the coin a position that was gone, or take the place of a new trade's.
  Its "closed" still gives back the slot of a trade whose sell has filled.
- A buy of unknown fate keeps its slot for as long as a position is on its coin, so a failed arm still
  knows to close it.
- A buy's fill that MFP replays after a dropped stream is a trade: with the answer lost that fill is
  the proof, and with the answer still to come the answer no longer finds a record in its way. Only
  the fill that names that buy counts, not an older buy's on the same coin.
- A failed arm takes up a trade the stream shows after its first read, at once.
- The stop's last look sells the state file's trades first and reads MFP's fills only for a position
  the state file does not know, for 15 seconds at most; if MFP will not say, that position is named
  and left alone, and the stop is not a clean one.
- A sell never waits behind the read of the fills for another coin, and a sell whose fill itself
  lands the account on the floor is not sent a second time.

LIMITS OF THE ONE SANDBOX KEY: 5 price connections (this program holds 2, the model arms 2: do not start
`check` or `watch` while both services run), 60 reads an hour, 30 bar-history requests a minute.

    uv run python -m analysis.momentum.spike_fade_drop_arm check      # reads only; fails unless ready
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
    ORPHAN_WAIT_S,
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
    LEVERAGE,
    REST,
    TEST_KEY_PREFIX,
    WATCH_MIN,
    Busy,
    Fatal,
    Runner,
    limit_price,
    load_key,
    now_ms,
    order_id_for,
    order_size,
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
LOOK_AGAIN_S = (
    5.0  # the stop's last look: the wait before a read MFP answered "busy" is tried again
)
# ...and how long it keeps trying to close what the minute before it left open, and how long the look may
# take in all (MFP can make a read wait a minute or more when the hour's reads are spent). The whole stop,
# a minute of closes and then this look on both accounts at once, has to end inside the service's 180 s.
LOOK_CLOSE_S = 20.0
LOOK_FILLS_S = 15.0  # the last look's read of the fills, which MFP can hold back for a minute
LOOK_S = 60.0
UNSEEN_MS = 90_000  # a stream up this long that never showed a buy: it was not a trade
DUE_STEP_S = 1.0  # a timed close looks at its due time this often: the time can move
KEPT_IDS = 400  # orders already counted from MFP's answer, remembered to know their stream copies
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


def away_ms(out: Path, now: int) -> int | None:
    """How long ago this arm last wrote to its log: at a start, how long the program was away."""
    files = sorted(out.glob("log-*.jsonl"))
    if not files:
        return None
    with files[-1].open("rb") as f:
        f.seek(max(0, files[-1].stat().st_size - 4_096))
        lines = f.read().splitlines()
    try:
        return now - int(json.loads(lines[-1])["ts"])
    except (IndexError, KeyError, ValueError):
        return None


BEHIND = "MFP's own feed is behind"


class HeldBack(Exception):
    """A buy stopped as it was about to leave."""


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
        self.unseen: dict[str, dict] = {}  # coin -> {t, cid}: a buy whose fate is not known yet
        self.going: dict[str, str] = {}  # coin -> the id of the buy on its way, until MFP answers
        self.adopted: dict[str, int] = {}  # order ids and our ids already counted from an answer
        self.stream_up = False  # the account stream: False from a drop until the state is known
        self.stream_since = 0  # when it last came up (ms)
        self.down_at = 0  # when it went down (ms)
        self.down_why: str | None = "not connected yet"
        self.strays: dict[str, int] = {}  # coin -> when a position with no trade was first seen
        self.lost: dict[str, int] = {}  # coin -> when a trade with no position was first seen
        self.closing_all = False  # a stop or a stand-down is closing every trade itself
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
        owed = set(self.held) | set(self.legs) | set(self.pending) | set(self.unseen)
        state = {
            "held": self.held,
            "ids": self.ids,
            "start_balance": self.start_balance,
            "eval": self.eval.state(),
            "legs": self.legs,
            "seen": self.seen[-400:],
            "readings": self.readings,
            "pause_until": self.pause_until,
            # which $10,000 account each trade was sent in: also for a buy still on its way, so that
            # one found on the account after a failure and a restart is not taken for the new account's
            "sent_in": {s: a for s, a in self.sent_in.items() if s in owed},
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
            self.sent_in = {s: int(a) for s, a in (state.get("sent_in") or {}).items()}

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
        if not self.stream_up and not self.dry:
            return "account stream down"
        self.free_slots(now)
        busy = self.busy()
        if s in busy or s in self.legs:
            return "holds a position"
        if len(busy) >= self.spec.max_open:
            return f"{self.spec.max_open} trades open"
        return None

    def busy(self) -> set[str]:
        """The coins that take a slot: a trade, a position, a buy on its way or of unknown fate, and a
        working order of ours."""
        working = {o["symbol"] for o in self.orders.values()}
        return set(self.pending) | set(self.held) | set(self.positions) | set(self.unseen) | working

    def free_slots(self, now: int) -> None:
        """A buy of unknown fate gives its slot back when the account stream has been up for ninety
        seconds since it left and never showed it. While the stream is down nothing is freed here, and
        never while a position is on the coin: that buy most likely opened it, and a failed arm must
        still know to close it."""
        if not self.stream_up:
            return
        for s, u in list(self.unseen.items()):
            if s in self.pending or s in self.positions:
                continue
            if now - max(u["t"], self.stream_since) >= UNSEEN_MS:
                del self.unseen[s]
                self.log("slot_freed", s=s, cid=u["cid"], why="never on the stream")

    def held_back(self, s: str) -> str | None:
        """Why a buy let through at its alert must not leave now, after its wait behind other requests."""
        if self.failure or self.done.is_set():
            return "the arm has stopped"
        if self.halted:
            return "loss limit"
        if now_ms() < self.pause_until:
            return "loss switch on"
        if self.sent_in.get(s) != self.eval.attempt:
            return "its $10,000 account has ended"
        if not self.stream_up:
            return "account stream down"
        return None

    # ---- the account stream's own health

    def log(self, kind: str, **fields) -> None:
        if kind == "account_down":  # the shared stream loop's record of a drop
            self.stream_lost("the connection dropped")
        elif kind == "account_hello":
            if fields.get("resumed"):  # MFP kept the stream: what was missed follows, in order
                self.stream_back("resumed")
            else:  # a new stream: nothing is known until its snapshot
                self.stream_lost("a new stream, no snapshot yet")
        super().log(kind, **fields)

    def stream_lost(self, why: str) -> None:
        """Down for the first reason given, or for a worse one: "MFP's own feed is behind" ends with the
        next good heartbeat, so it must never replace "no snapshot yet" or a dropped connection."""
        if self.stream_up:
            self.stream_up, self.down_at, self.down_why = False, now_ms(), why
        elif why != BEHIND:
            self.down_why = why

    def stream_back(self, how: str) -> None:
        if self.stream_up:
            return
        now = now_ms()
        self.stream_up, self.stream_since, self.down_why = True, now, None
        self.log("account_up", how=how, down_ms=now - self.down_at if self.down_at else None)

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
        if s in self.legs:
            self.check_floor()
        now = now_ms()
        if ln is None or s not in self.markets or not self.k <= now < self.k + BAR:
            return
        if touched(top[0], top[1], ln) != "buy" or (self.k, s, "buy") in self.fired:
            return
        self.take_readings()  # a reading that is due counts before this alert is judged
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
            open=len(self.busy()),
            pause_until=self.pause_until or None,
        )
        sent = "would be sent" if self.dry else "sent"
        what = f"market buy ${stake:,.0f} {sent}" if why is None else f"not traded ({why})"
        print(f"[{self.arm.name}] {s} drop alert: {what}", flush=True)

    # ---- the buy

    async def fire(self, k: int, s: str, side: str, line: float, notional: float = 0.0) -> None:
        """One market buy. MFP's answer "filled" is the trade; a refusal frees the slot; anything else
        keeps the slot until it is known what became of the order."""
        cid, seen = order_id_for(k, s, side, self.prefix), {}
        self.going[s] = cid
        try:
            m = self.markets[s]
            size = order_size(notional, line, m["size_step"], m["min_size"], m["min_notional"])
            if size is None or s not in self.top:
                self.log("skip", k=k, symbol=s, side=side, why="size too small or no book")
                return

            def body() -> dict:  # built as the request leaves, after any wait behind other orders
                why = self.held_back(s)
                if why:
                    raise HeldBack(why)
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
            try:
                status, answer = await self.send("POST", "/v1/orders", body, idem=cid, tries=1)
            except HeldBack as e:
                self.log("held_back", k=k, s=s, cid=cid, why=str(e), queued=queued)
                print(f"[{self.arm.name}] {s} buy not sent after all ({e})", flush=True)
                return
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
            if (400 <= status < 500 and status != 409) or order.get("status") in ENDED:
                return  # refused: no trade (409 is not: that id was used before, an order may exist)
            if status == 201 and order.get("status") == "filled" and order.get("fill_price"):
                self.enter(s, cid, side, size, order)
                return
            # no answer, a server error, a repeated answer, or accepted and not filled yet
            if self.held.get(s, {}).get("cid") != cid:
                self.unseen[s] = {"t": seen.get("sent", queued), "cid": cid}
                self.log("market_unconfirmed", k=k, s=s, status=status, order=order.get("status"))
        except Exception as e:  # a touch must never take the arm down
            if seen and self.held.get(s, {}).get("cid") != cid:  # it may have left: keep its slot
                self.unseen.setdefault(s, {"t": seen["sent"], "cid": cid})
            self.log("fire_error", k=k, s=s, error=repr(e)[:300])
            print(f"[{self.arm.name}] market order for {s} failed: {e!r}", flush=True)
        finally:
            self.pending.discard(s)
            self.going.pop(s, None)

    def enter(self, s: str, cid: str, side: str, size: float, order: dict) -> None:
        """MFP answered that the buy filled. The trade is booked and its ten minutes start here,
        whatever the account stream says or does not say afterwards."""
        if self.held.get(s, {}).get("cid") == cid:
            return  # the stream said so first
        if s in self.held or self.legs.get(s, {}).get("cid"):
            self.log("entry_clash", s=s, cid=cid, held=self.held.get(s, {}).get("cid"))
            return  # (a record with no buy named on it is this buy's own, opened by a replayed fill)
        now, at = now_ms(), order.get("settled_at")
        at = int(at) if at and abs(int(at) - now) <= MIN else now
        fill = {"id": order.get("id"), "client_order_id": cid, "side": side, "time": at}
        fill |= {"size": float(order.get("size") or size), "price": float(order["fill_price"])}
        self.counted(order.get("id"), cid)
        self.on_entry_fill(s, fill)

    def counted(self, *ids: str | None) -> None:
        """These orders are in the book already: their copies on the stream are not counted again."""
        now = now_ms()
        self.adopted |= {x: now for x in ids if x}
        if len(self.adopted) > 2 * KEPT_IDS:
            self.adopted = dict(list(self.adopted.items())[-KEPT_IDS:])

    # ---- the loss switch

    def take_readings(self, only: str | None = None, before: bool = False) -> None:
        """Read every alert whose ten minutes are up; a coin whose feed is down waits up to 5 more.
        The hub also calls this for one coin around each of its books (`only`): just before the new
        book replaces the one held (`before`: what was already due is read at the price held when its
        time was up), and just after (a reading that waited for a price gets the first one back)."""
        now = now_ms()
        for key, r in list(self.readings.items()):
            if only is not None and r["s"] != only:
                continue
            late = now - r["due"]
            if late < 0 or (
                before and late == 0
            ):  # a book at the very millisecond is the reading's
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
        """The arm's clock: due readings, and every few seconds what should have happened by itself."""
        while not self.done.is_set():
            self.take_readings()
            if self.ready.is_set() and time.monotonic() - self.mended >= MEND_S:
                self.mended = time.monotonic()
                self.mend()
            await asyncio.sleep(MIND_S)

    def mend(self) -> None:
        """What should have happened by itself and has not: a held trade with no timed close, a buy of
        unknown fate, a position with no trade in the book, a trade in the book with no position."""
        now = now_ms()
        self.mend_closers()
        self.free_slots(now)
        if self.closing_all:
            return
        idle = lambda s: s not in self.held and s not in self.pending  # noqa: E731
        self.strays = {s: self.strays.get(s, now) for s in self.positions if idle(s)}
        late = {s for s, t in self.strays.items() if now - t >= FILL_SETTLED_MS} - self.unverified
        if late:  # its fill never came: MFP's own list of fills says whose it is
            self.unverified |= late
            self.log("stray_position", coins=sorted(late))
            self.spawn(self.after_snapshot())
        gone = [
            s for s in self.legs if idle(s) and s not in self.positions and s not in self.unseen
        ]
        self.lost = {s: self.lost.get(s, now) for s in gone}
        over = {s for s, t in self.lost.items() if now - t >= ORPHAN_WAIT_S * 1000}
        if over:
            self.lost = {s: t for s, t in self.lost.items() if s not in over}
            self.spawn(self.settle_orphans(0.0, only=over))
        waiting = [u for s, u in self.unseen.items() if s not in self.pending]
        if not self.stream_up and any(now - u["t"] >= FILL_SETTLED_MS for u in waiting):
            self.spawn(self.look())  # the stream cannot say: one read can

    def mend_closers(self) -> None:
        for s, h in list(self.held.items()):
            task = self.closers.get(s)
            if task is not None and not task.done():
                continue
            err = task.exception() if task is not None and not task.cancelled() else None
            self.log("closer_restarted", s=s, error=repr(err)[:300] if err else None)
            self.closers[s] = asyncio.create_task(self.close_when_due(s, h))

    # ---- the $10,000 account

    def equity_now(self) -> float:
        """Closed balance, plus open trades at the price they could be sold at, less the entry fees
        paid on them (ruled 2026-12-23)."""
        mine = self.eval.attempt
        fees = sum(x["fees"] for x in self.legs.values() if x["attempt"] == mine and x["qty"] > 0)
        return self.eval.closed + unrealized(self.legs, self.top, mine) - fees

    def check_floor(self) -> None:
        eq = self.equity_now()
        self.eval.low = min(self.eval.low, eq)
        if eq <= FLOOR:
            self.fail_attempt()

    def fail_attempt(self) -> None:
        """Equity touched the floor: the account is gone. Every open trade is due now, and is saved as
        such before anything is sent, so a crash at this moment leaves a restart nothing to wait for."""
        eq, now = self.equity_now(), now_ms()
        for h in self.held.values():
            h["due"] = min(h["due"], now)
        self.end_attempt("failed", eq)  # logs it and saves
        if self.closing_all:
            return  # a stop or a stand-down is closing them itself
        for s, h in list(self.held.items()):
            if s not in self.legs:
                continue  # its sell has filled; only the position's "closed" event is still to come
            task = self.closers.pop(s, None)
            if task is not None:
                task.cancel()
            self.closers[s] = asyncio.create_task(self.close_now(s, h["cid"]))

    async def settle_orphans(
        self, wait_s: float = ORPHAN_WAIT_S, only: set[str] | None = None
    ) -> None:
        """A trade in the book with no position on the account: its closing fill is waited for, then it
        is settled at the book now and marked estimated. Unlike the model arms' own, a trade that is held
        or a buy of unknown fate is never taken for one (its position may only not be known yet), and
        the floor is looked at after."""
        await asyncio.sleep(wait_s)
        skip = set(self.positions) | set(self.pending) | set(self.held) | set(self.unseen)
        for s in [s for s in self.legs if s not in skip and (only is None or s in only)]:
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
        self.check_floor()

    # ---- the exit

    async def close_when_due(self, s: str, h: dict) -> None:
        """Wait for this trade's time in short steps: the time can move (a failed account makes it now,
        and MFP's clock is measured again every bar)."""
        while not self.done.is_set() and self.held.get(s) is h and now_ms() < h["due"]:
            await asyncio.sleep(min(DUE_STEP_S, (h["due"] - now_ms()) / 1000))
        await self.close_now(s, h["cid"])
        if self.closers.get(s) is asyncio.current_task():
            self.closers.pop(s, None)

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
                    await self.look()
                if self.positions.get(s) is None or self.price_for(s) is None:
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
                await self.look()
            if attempt == 4 or attempt % 20 == 0:
                print(
                    f"[{self.arm.name}] {s} is still open after {attempt} tries to close it;"
                    f" trying again until it is flat ({self.account_name}).",
                    flush=True,
                )
            await asyncio.sleep(close_wait(attempt - 1))

    def booked(self, s: str, order: dict) -> None:
        """MFP answered that the close filled and no stream event says so: take it from the answer.
        The stream's own copy of that fill, if it comes later, is known by the order's id."""
        pid = self.positions.get(s, {}).get("id") or self.ids.get(s)
        self.counted(order.get("id"), order.get("client_order_id"), pid)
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
        self.check_floor()

    async def read_open(self) -> dict[str, dict] | None:
        """coin -> open position, read over REST: at once, then after 5 minutes, then every 15. None when it
        is too soon to ask or MFP did not answer, which says nothing about what is open."""
        now = time.monotonic()
        self.asked = [t for t in self.asked if now - t < 3_600]
        if self.asked and now - self.asked[-1] < ASK_GAPS_S[min(len(self.asked), 2)]:
            return None
        self.asked.append(now)
        return await self.positions_now()

    async def positions_now(self) -> dict[str, dict] | None:
        """coin -> open position, from one read; None when MFP did not answer."""
        status, body = await self.send(
            "GET", f"/v1/positions?account_id={self.account_id}&limit=100", tries=1
        )
        rows = None
        if status == 200:
            rows = {self.symbol_of.get(p.get("market_id")): p for p in body.get("data") or []}
        seen = None if rows is None else sorted(map(str, rows))
        self.log("position_read", status=status, open=seen)
        return rows

    async def look(self) -> None:
        """One read of what the account holds, used for every coin at once. A held trade MFP no longer
        has is dropped and settled; a buy of unknown fate becomes a trade or gives its slot back. The
        read can be slow: what it says is applied only to the trade or the buy it was asked about, and
        "not there" only when that was ten seconds old as the read left."""
        asked = now_ms()
        held = {s: h.get("cid") for s, h in self.held.items()}
        waiting = dict(self.unseen)
        rows = await self.read_open()
        if rows is None:
            return
        dropped = []
        for s, cid in held.items():
            h = self.held.get(s)
            if h is None or h.get("cid") != cid:
                continue  # it closed, or a new trade is on the coin, while the read was out
            if s in rows:
                self.positions[s] = rows[s]  # the read says which position: not an older event's
            elif asked - h["fill_time"] >= FILL_SETTLED_MS:
                self.counted(self.positions.get(s, {}).get("id") or self.ids.get(s))
                self.positions.pop(s, None)
                self.held.pop(s, None)
                dropped.append(s)
        for s, u in waiting.items():
            if self.unseen.get(s) is not u or s in self.held or s in self.pending:
                continue
            if (
                s in rows
            ):  # it did fill: MFP's list of fills gives the trade its record and its time
                self.positions[s] = rows[s]
                self.unverified.add(s)
            elif asked - u["t"] >= FILL_SETTLED_MS:
                del self.unseen[s]
                self.log("slot_freed", s=s, cid=u["cid"], why="not on the account")
        if dropped:
            self.log("gone_from_account", coins=dropped)
            self.save_state()
            self.spawn(self.settle_orphans())
        if self.unverified and not self.closing_all:
            self.spawn(
                self.after_snapshot()
            )  # its read of the fills can be slow: no sell waits for it

    async def shut(self, s: str, pid: str, seconds: float) -> bool | None:
        """Close with no stream to listen to (a service stop, or an arm that failed): MFP's own answer
        says when it is done. True: MFP answered that the close filled. None: MFP does not know the
        position (404), which a read has to confirm. False: still open as far as is known."""
        end, cid = time.monotonic() + seconds, self.held.get(s, {}).get("cid", s)
        for attempt in itertools.count():
            status, order, _ = await self.try_close(s, pid, f"stop-{cid}", attempt, tries=1)
            if status in (200, 201) and order.get("status") == "filled":
                self.booked(s, order)
                return True
            if status == 404:
                return None
            self.no_key = status in (401, 403)
            if self.no_key or time.monotonic() + close_wait(attempt) > end:
                return False
            await asyncio.sleep(close_wait(attempt))
        return False

    async def stand_down(self) -> None:
        """This arm failed while the other runs on: cancel its working orders, close every trade that is
        its own, and keep at it for as long as the program runs. A buy of unknown fate stays on the list
        until a read taken ninety seconds after it shows nothing. A position it did not open is left
        alone."""
        self.closing_all = True
        for t in self.closers.values():
            t.cancel()
        while self.pending:  # an order on its way when the arm failed: wait for its answer
            await asyncio.sleep(MIND_S)
        for oid in list(self.orders):
            await self.cancel(oid)
        owed = {s: u["t"] for s, u in self.unseen.items()}  # buys that may still be trades
        left, closed, told, unsure = set(self.held), 0, False, set()
        while not self.no_key and not self.hub.done.is_set():
            # the stream may have shown an owed buy's fill since the last round: it is a trade now
            left |= set(self.held)
            owed = {s: t for s, t in owed.items() if s not in left}
            if not (left or owed):
                break
            blind = any(s not in self.positions and s not in self.ids for s in left)
            if told or owed or unsure or blind:
                asked = now_ms()
                rows = await self.read_open()
                if rows is not None:
                    for s in [s for s in owed if s in rows]:
                        left.add(s)
                        del owed[s]
                    owed = {s: t for s, t in owed.items() if asked - t < UNSEEN_MS}
                    self.positions |= {s: rows[s] for s in left if s in rows}
                    young = {s for s in left if s in self.held}
                    young = {
                        s for s in young if asked - self.held[s]["fill_time"] < FILL_SETTLED_MS
                    }
                    shown_gone = [s for s in left if s not in rows and s not in young]
                    for s in shown_gone:  # MFP shows nothing on it: it has closed
                        left.discard(s)
                        self.positions.pop(s, None)
                        self.held.pop(s, None)
                    unsure = set()
                    if shown_gone:
                        self.spawn(self.settle_orphans(0.0))
            ids = {s: self.positions.get(s, {}).get("id") or self.ids.get(s) for s in left}
            ids = {s: i for s, i in ids.items() if i}
            gone = await asyncio.gather(*(self.shut(s, i, STOP_S) for s, i in ids.items()))
            done = {s for s, ok in zip(ids, gone, strict=True) if ok}
            unsure = {s for s, ok in zip(ids, gone, strict=True) if ok is None}
            closed, left = closed + len(done), left - done
            if (left or owed) and not told:
                told = True
                self.log("stand_down", closed=closed, left=sorted(left | set(owed)))
                print(
                    f"[{self.arm.name}] NOT YET FLAT on {self.account_name}:"
                    f" open {sorted(left)}, buys not yet accounted for {sorted(owed)};"
                    " trying again every half minute.",
                    flush=True,
                )
            if left or owed:
                await asyncio.sleep(AGAIN_S)
        self.save_state()
        rest = sorted(left | set(owed))
        self.log("stand_down", closed=closed, left=rest)
        note = f"; CLOSE BY HAND on {self.account_name}: {rest}" if rest else ""
        print(f"[{self.arm.name}] stood down: {closed} positions closed{note}", flush=True)

    def on_entry_fill(self, s: str, f: dict) -> None:
        """A buy of ours filled, as told by the stream, by MFP's answer, or by a read of the fills. The
        trade's record is opened here, so that it and the timed close are saved together."""
        self.closers.pop(
            s, None
        )  # an earlier trade's finished close must not stand in for this one's
        self.unseen.pop(s, None)
        self.strays.pop(s, None)
        price = f.get("price") if f.get("price") is not None else f.get("fill_price")
        if s not in self.legs and price:
            fid = f"{f.get('id')}:{f.get('time')}"
            if f.get("id") and fid not in self.seen:
                self.seen.append(fid)  # the shared code must not add this fill a second time
            if f.get("price") is None:  # a whole order, from a read of the fills
                self.counted(f.get("id"))
            attempt = self.sent_in.get(s, self.eval.attempt)
            self.legs[s] = leg_open(None, {**f, "price": price}, attempt)
        if s in self.legs and not self.legs[s].get("cid"):  # also a record a replayed fill opened
            self.legs[s]["cid"] = f.get("client_order_id")
        super().on_entry_fill(s, f)
        if self.sent_in.get(s, self.eval.attempt) != self.eval.attempt:
            if self.eval.past and self.eval.past[-1]["outcome"] == "failed":
                self.held[s]["due"] = now_ms()  # its account is already gone: close it on arrival
                self.save_state()

    def adopt_snapshot(self, frame: dict) -> None:
        """A snapshot is the account's whole state, but one put together a moment before a fill does not
        hold that trade yet: a trade younger than ten seconds is not dropped for being absent."""
        now = now_ms()
        at = min(int(frame.get("time") or now), now)
        young = {s: h for s, h in self.held.items() if at - h["fill_time"] < FILL_SETTLED_MS}
        super().adopt_snapshot(frame)
        kept = {s: h for s, h in young.items() if s not in self.held}
        if kept:
            self.held |= kept
            self.save_state()
        working = {o["symbol"] for o in self.orders.values()}
        for s, u in list(self.unseen.items()):
            if s in self.pending or s in self.positions or s in working:
                continue  # still on its way, or there: the fills will say whose it is
            if at - u["t"] >= FILL_SETTLED_MS:
                del self.unseen[s]
                self.log("slot_freed", s=s, cid=u["cid"], why="not on the account")

    def other_trades(self, s: str | None, f: dict) -> bool:
        """A closing fill of ours that was sent for an earlier trade on the coin than the one in the
        book. Our closes carry the id of the buy they close."""
        cid, leg = f.get("client_order_id") or "", self.legs.get(s)
        if not f.get("reduce_only") or leg is None or not leg.get("cid"):
            return False
        if not cid.startswith(self.prefix + "x"):
            return False
        named = cid.split("-", 2)[-1].removeprefix("stop-")
        return named.startswith(self.prefix + "-") and named != leg["cid"]

    def on_account_frame(self, frame: dict) -> None:
        kind, account = frame.get("type"), frame.get("account") or {}
        if kind == "heartbeat":  # MFP: its own feed is behind, events may be late
            if frame.get("upstream_connected") is False:
                self.stream_lost(BEHIND)
            elif self.down_why == BEHIND:
                self.stream_back("MFP's feed caught up")
            return
        if frame.get("account_id") not in (None, self.account_id):
            return
        f = frame.get("fill") or {}
        s = self.symbol_of.get((f or frame.get("position") or {}).get("market_id"))
        fresh = False  # a fill not seen before
        if kind == "fill" and f.get("id"):
            fid, cid = f"{f['id']}:{f.get('time')}", f.get("client_order_id")
            fresh = fid not in self.seen
            stale = self.other_trades(s, f)
            known = any(x in self.adopted for x in (f["id"], f.get("order_id"), cid) if x)
            if (known or stale) and fid not in self.seen:
                self.seen.append(fid)  # in the book already, or not this trade's
                if not known:
                    self.log("fill_ignored", s=s, cid=cid, id=f["id"])
            if known and not f.get("reduce_only") and self.held.get(s, {}).get("cid") != cid:
                # the stream ran late: this buy's trade was closed and booked before its copy came.
                # Passed on, the shared code would open it again as a trade with no position.
                self.log(
                    "fill_ignored", s=s, cid=cid, id=f["id"], why="its trade is closed and booked"
                )
                return
        if kind == "position" and not frame.get("replay"):
            pid, ours = (frame.get("position") or {}).get("id"), self.positions.get(s, {}).get("id")
            done = pid in self.adopted  # closed and booked already: every event of it comes late
            if pid and (done or (frame.get("event") == "closed" and ours and pid != ours)):
                if done and ours == pid:
                    self.positions.pop(s, None)
                    if frame.get("event") == "closed" and s not in self.legs and s in self.held:
                        # sold and booked already: this event is all that still held the slot
                        self.held.pop(s, None)
                        self.save_state()
                self.log("position_ignored", s=s, id=pid, event=frame.get("event"), held=ours)
                return  # an earlier position's: it must not stand in for the one on the coin now
        super().on_account_frame(frame)
        if kind == "snapshot":  # what the account holds is known again
            self.stream_back("snapshot")
            balance = account.get("balance")
            if balance is not None and float(balance) <= self.start_balance - self.max_loss:
                self.halted = True
        if kind == "account":  # at $3,000 down, not only past it
            balance = account.get("balance")
            if balance is not None and self.start_balance is not None and not self.halted:
                if float(balance) <= self.start_balance - self.max_loss:
                    self.halted = True
                    self.log("halted", balance=balance, start=self.start_balance)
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
            cid = o.get("client_order_id") or ""
            if cid.startswith(self.prefix + "x"):
                self.refused.add(cid)
            else:
                coin = self.symbol_of.get(o.get("market_id"))
                if not cid or self.unseen.get(coin, {}).get("cid", cid) == cid:
                    self.unseen.pop(coin, None)
        if kind != "fill":
            return
        if f.get("reduce_only"):
            self.check_floor()  # a close can itself land the closed balance on the floor
            return
        cid = f.get("client_order_id") or ""
        waited = cid in (self.going.get(s), self.unseen.get(s, {}).get("cid"))
        if frame.get("replay") and fresh and waited and s not in self.held:
            if cid.startswith(self.prefix + "-"):
                # MFP kept the stream and replays what it missed: the fill of the very buy that is on
                # its way or of unknown fate, by its id. That is the proof. (The shared code opens no
                # trade from a replayed fill, and an older buy's fill on the coin is not this one's.)
                self.log("replayed_fill_taken", s=s, cid=cid, id=f.get("id"))
                self.on_entry_fill(s, f)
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
            for (
                a
            ) in self.arms:  # the arms' own clock looks four times a second: too coarse for this
                a.take_readings(s, before=True)
            self.top[s] = (float(e["bids"][0]["px"]), float(e["asks"][0]["px"]))
            self.book_ws[s] = self.line_of.get(s, self).ws_market
            self.book_at[s] = now_ms()
            for a in self.arms:
                a.take_readings(s)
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


class Observer(DropArm):
    """An arm that only looks: for `check`. It loads and saves no state, writes no log, sends nothing
    but reads, and takes nothing from the account stream but the snapshot, which it keeps as it came."""

    def __init__(self, key: str, spec: DropSpec, end_ms: int, out: Path = OUT):
        super().__init__(key, spec, end_ms, out)
        self.snap: dict | None = None

    def load_state(self) -> None:
        return

    def save_state(self) -> None:
        return

    def log(self, kind: str, **fields) -> None:
        return

    async def send(
        self, method: str, path: str, body=None, idem: str | None = None, tries: int = 3
    ):
        if method != "GET":
            raise RuntimeError(f"check only reads: {method} {path} was not sent")
        return await self.http_send(method, path, body, idem, tries)

    async def http_send(self, method: str, path: str, body, idem, tries: int):
        return await Runner.send(self, method, path, body, idem, tries)

    def on_account_frame(self, frame: dict) -> None:
        if frame.get("type") == "snapshot" and frame.get("account_id") == self.account_id:
            self.snap = frame
            self.ready.set()

    def fail(self, why: str) -> None:
        self.failure = self.failure or f"[{self.arm.name}] {why}"
        print("STOPPED:", self.failure, flush=True)
        self.done.set()


def build(
    key: str,
    max_bars: int | None,
    started_ms: int,
    out: Path = OUT,
    dry: bool = False,
    arm: type[DropArm] = DropArm,
):
    if not key.startswith(TEST_KEY_PREFIX):  # also refused where the key is read
        raise SystemExit("Refused: this runs on the sandbox only (an fp_test_ key).")
    end = started_ms + DAYS_RUN * DAY
    arms = [arm(key, spec, end, out) for spec in SPECS]
    for a in arms:
        a.dry = dry
    return DropHub(key, arms, max_bars, out), arms


async def run_all(key: str, max_bars: int | None, out: Path = OUT, dry: bool = False) -> None:
    hub, arms = build(key, max_bars, now_ms() if dry else run_start(out), out, dry)
    away = {r.arm.name: away_ms(r.out, now_ms()) for r in arms}
    await open_accounts(arms)
    for r in arms:
        r.log(
            "start",
            arm=r.arm.name,
            account=r.account_name,
            dry=dry,
            away_ms=away[r.arm.name],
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
        if away[r.arm.name] is not None:  # no wait after a restart (ruled 2026-12-23): only said
            print(
                f"[{r.arm.name}] last wrote {away[r.arm.name] / MIN:,.1f} minutes ago: alerts in"
                " that time were not seen. Buying resumes at the next quarter hour.",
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
    r.closing_all = True
    if not r.ids:
        return
    r.http = httpx.AsyncClient(base_url=REST, headers=r.auth, timeout=20.0)
    try:
        gone = await asyncio.gather(*(r.shut(s, i, STOP_S) for s, i in list(r.ids.items())))
    finally:
        await r.http.aclose()
    n = sum(1 for x in gone if x)
    print(f"[{spec.name}] {n} of {len(gone)} open trades closed from the state file", flush=True)


async def last_look(key: str, spec: DropSpec, out: Path = OUT) -> bool:
    """After a stop: what MFP itself shows on the arm's account. The arm's working orders are cancelled
    and read again (a cancel is only asked for: MFP may fill the order first), a position its own buys
    opened is closed, and the positions are read once more. True only when MFP shows no working order
    of ours and no position; anything else is said in capitals. A read MFP does not answer never stops
    the rest: the positions are closed even when the orders could not be read."""
    r = DropArm(key, spec, 0, out)
    r.load_state()
    r.closing_all = True
    name = f"[{spec.name}] {spec.account}"

    async def working() -> list[dict] | None:
        for wait in (0.0, LOOK_AGAIN_S):  # MFP can answer this read "busy": once more, then give up
            await asyncio.sleep(wait)
            status, body = await r.send(
                "GET", f"/v1/orders?account_id={r.account_id}&status=working", tries=1
            )
            if status == 200:
                rows = body.get("data") or []
                return [o for o in rows if (o.get("client_order_id") or "").startswith(r.prefix)]
        return None

    try:
        await r.start_rest()
        sure = True
        ours = await working()
        for o in ours or []:
            await r.cancel(o["id"])
            print(f"{name}: asked MFP to cancel a working order on {o.get('symbol')}", flush=True)
        if ours:
            ours = await working()
        if ours is None:
            print(f"{name}: COULD NOT READ THE ORDERS. Check them by hand.", flush=True)
            sure = False
        elif ours:
            ids = sorted(str(o.get("id")) for o in ours)
            print(f"{name}: STILL WORKING after a cancel: {ids}. Cancel by hand.", flush=True)
            sure = False
        rows = await r.positions_now()
        if rows is None:
            print(f"{name}: COULD NOT READ THE POSITIONS. Check it by hand.", flush=True)
            return False
        if rows:
            r.positions = dict(rows)
            known = [(s, pos["id"]) for s, pos in rows.items() if s in r.held and pos.get("id")]
            other = [s for s in rows if s not in r.held]  # not in the state file: whose are they?

            async def whose() -> set | None:
                """The coins whose newest buy is this arm's, from MFP's list of fills; None when MFP
                will not say. Asked only when there is a position the state file does not know."""
                if not other:
                    return set()
                try:
                    return set(await asyncio.wait_for(r.our_entry_fills(), LOOK_FILLS_S))
                except (Busy, Fatal, TimeoutError):
                    return None

            # the state file's own trades are closed at once: they do not wait for the fills read
            ours, *_ = await asyncio.gather(
                whose(), *(r.shut(s, pid, LOOK_CLOSE_S) for s, pid in known)
            )
            if ours is None:
                coins = sorted(map(str, other))
                print(
                    f"{name}: COULD NOT READ THE FILLS: {coins} left alone, not known to be this"
                    " arm's. Check by hand.",
                    flush=True,
                )
                sure = False
            else:
                for s in [s for s in other if s not in ours]:
                    print(
                        f"{name}: {rows[s].get('symbol')} left alone (not this arm's)", flush=True
                    )
                more = [(s, rows[s]["id"]) for s in other if s in ours and rows[s].get("id")]
                await asyncio.gather(*(r.shut(s, pid, LOOK_CLOSE_S) for s, pid in more))
            rows = await r.positions_now()
            if rows is None:
                print(f"{name}: COULD NOT READ THE POSITIONS AGAIN. Check it by hand.", flush=True)
                return False
        if rows:
            print(f"{name}: STILL OPEN: {sorted(map(str, rows))}. Close by hand.", flush=True)
            return False
        if sure:
            print(f"{name}: flat, confirmed by MFP.", flush=True)
        return sure
    except (Fatal, Busy) as e:
        print(f"{name}: COULD NOT CHECK ({e}). Check it by hand.", flush=True)
        return False
    finally:
        if r.http is not None:
            await r.http.aclose()


async def flatten_all(key: str) -> bool:
    """Close both arms' trades and look at both accounts. True when MFP shows both flat."""
    await asyncio.gather(*(stop_arm(key, spec) for spec in SPECS))
    print("last look at both accounts:", flush=True)

    async def look(spec: DropSpec) -> bool:
        try:
            return await asyncio.wait_for(last_look(key, spec), LOOK_S)
        except TimeoutError:
            name = f"[{spec.name}] {spec.account}"
            print(f"{name}: COULD NOT CHECK in {LOOK_S:.0f} seconds. Check it by hand.", flush=True)
            return False

    return all(await asyncio.gather(*(look(spec) for spec in SPECS)))


def not_ready(arms: list[Observer], lines: dict, books: list[str]) -> list[str]:
    """Why a start should wait, in plain lines; empty when everything `check` looks at is in order.
    lines: coin -> its line now (None when its bars are missing). books: coins with a live book."""
    out = []
    for r in arms:
        if r.snap is None:
            out.append(f"{r.arm.name}: {r.account_name} did not answer on the account stream")
            continue
        status = (r.snap.get("account") or {}).get("status")
        n_pos, n_ord = len(r.snap.get("positions") or []), len(r.snap.get("orders") or [])
        if n_pos:
            out.append(f"{r.arm.name}: {n_pos} position(s) open on {r.account_name}")
        if n_ord:
            out.append(f"{r.arm.name}: {n_ord} working order(s) on {r.account_name}")
        if status != "active":
            out.append(f"{r.arm.name}: {r.account_name} is {status!r}, not active")
    no_line = sorted(s for s, ln in lines.items() if ln is None)
    no_book = sorted(s for s in lines if s not in books)
    if no_line:
        out.append(f"no line (bars missing): {no_line}")
    if no_book:
        out.append(f"no book: {no_book}")
    return out


async def check(key: str, seconds: float = 330.0) -> None:
    """Read-only: both accounts as MFP shows them now, the 34 coins' bars and books, and each coin's
    line. Sends nothing but reads and writes no file. Fails unless a start would find all in order."""
    hub, arms = build(key, 0, now_ms(), OUT / "check", arm=Observer)
    for x in (hub, *hub.feeders):
        x.log = lambda kind, **fields: None
    why: list[str] = ["the check did not finish"]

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
                acct = (r.snap or {}).get("account") or {}
                print(
                    f"[{r.arm.name}] {r.account_name}: answered {r.snap is not None},"
                    f" status {acct.get('status')}, balance {acct.get('balance')},"
                    f" {len((r.snap or {}).get('orders') or [])} working orders,"
                    f" {len((r.snap or {}).get('positions') or [])} positions,"
                    f" {len(r.markets)} of {len(r.symbols)} coins tradable"
                )
            k = now_ms() - now_ms() % BAR
            lines = {s: arms[0].lines_for(s, k) for s in arms[0].markets}
            books = [s for s in lines if hub.book_now(s)]
            for s, ln in lines.items():
                top = hub.book_now(s)
                if ln is None or top is None:
                    n = len(hub.closed[s])
                    print(f"  {s:14} bars {n}, book {'yes' if top else 'no'}: not ready")
                    continue
                away = (middle(top) / ln["dn_line"] - 1) * 100
                print(
                    f"  {s:14} mid {middle(top):<12.8g} line {ln['dn_line']:<12.8g}"
                    f" ({ln['th']:.2f}% under the last close; price is {away:+.2f}% from it)"
                )
            why[:] = not_ready(arms, lines, books)
        finally:
            hub.done.set()

    await open_accounts(arms)
    extra = [asyncio.create_task(f.market_loop()) for f in hub.feeders]
    await supervise(hub, arms, [asyncio.create_task(show()), *extra])
    why += [x for x in [hub.failure, *(r.failure for r in arms)] if x]
    if why:
        print("NOT READY TO START:", flush=True)
        for line in why:
            print(f"  {line}", flush=True)
        raise SystemExit(1)
    n = len(arms[0].markets)
    print(f"Ready: both accounts active and empty; {n} of {n} coins have a line and a book.")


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
        if not asyncio.run(flatten_all(key)):
            raise SystemExit(1)
    else:
        stop_like_ctrl_c()
        flat = False
        try:
            asyncio.run(run_all(key, args.max_bars))
        except KeyboardInterrupt:
            print("Stopping: cancelling orders and closing positions on both arms.", flush=True)
        finally:
            flat = asyncio.run(flatten_all(key))
        if not flat:  # MFP did not show both accounts flat: the stop is not a clean one
            raise SystemExit(1)


if __name__ == "__main__":
    main()
