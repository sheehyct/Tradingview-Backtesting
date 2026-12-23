"""TVB-49 sandbox experiment: does MyFundedPerps fill a limit resting at the alert line on a wick?

The cost check (spike_fade_costs.py) left one thing no published rule answers: a limit resting at the
alert line only beats a market entry when price snaps back within the minute, and MyFundedPerps (MFP)
fills a resting limit after "two consecutive order book checks" at a cadence it does not publish. This
runner rests real limit orders at the alert line on MFP's SANDBOX (simulated money, the same fill
engine and the same live Binance books as a challenge account) and records what MFP's own book showed
beside what its engine did. It is a measurement, not a strategy, and it never touches a live account:
the host is fixed to the sandbox and a key that does not start with fp_test_ is refused.

FIXED BEFORE ANY FILL IS SEEN (2026-12-18)
- Account: the sandbox account named "API Sandbox 2", used for nothing else. The runner stops if it
  finds an order or a position there that it did not create.
- Coins: the ten MFP-listed coins with the most alerts in the study (ETH, BCH, DOGE, ETC, AVAX, FIL,
  1000PEPE, SOL, 1000SHIB, LINK). Ten because MFP allows 20 resting orders an account; picked by alert
  count to see the most touches, not by how they faded.
- The line: the scanner rule, computed by the study's own scanner_lines() on MFP's Binance 15m bars:
  ntr = mean true range % of the last 20 closed bars, th = max(0.75%, 3 x ntr), lines = the last
  close x (1 +/- th).
- Orders: at each 15m bar open, for each coin, a buy limit at the lower line and a sell limit at the
  upper line. $500 each, 1x leverage, cross margin, good-till-date, expiring 2 seconds before the bar
  ends. No order for a coin that holds a position, whose line is already crossed, or with bars missing.
  Placing 20 orders takes about 12 seconds (MFP wants half a second between orders), so the first
  seconds of a bar are not covered; each order's acknowledged time is recorded.
- A fill: the coin's other order is cancelled and the position is closed with a market order 10
  minutes after the fill. MFP's best bid and ask keep being recorded for 16 minutes after the fill, so
  every hold from 1 to 15 minutes can be read off the book.
- Recorded, from MFP's own streams: the best bid and ask whenever a coin's mid is within 0.3% of one of
  its lines or it holds a position (book snapshots, at most one every 150 ms), the mark price over the
  same windows, every order, fill and position event, and each close request with the bid and ask at
  the moment it was sent.
- What the analysis will count (written when the first data exists, on these definitions): for each
  resting order, every stretch in which the best ask was at or below a buy limit (best bid at or above
  a sell limit), how long it lasted and how far it went, and whether and when the fill came; the fill
  price against the line; the close fill against the mid when it was sent (the spread actually paid);
  and the result per $1,000.
- Stops: after 7 days; or if the account's balance falls $2,000 below where it started, the runner
  stops opening (open positions still close on their timer). Ctrl-C cancels the runner's orders and closes its positions.

THE KEY is the owner's sandbox key, read from the MFP_SANDBOX_KEY environment variable or from a file
(--key-file, default ~/.mfp_test_key.txt). It is never written, logged or printed.

    uv run python -m analysis.momentum.spike_fade_sandbox check          # reads only: account, markets, streams
    uv run python -m analysis.momentum.spike_fade_sandbox run --max-bars 1   # one bar, then flatten
    uv run python -m analysis.momentum.spike_fade_sandbox run            # the week
    uv run python -m analysis.momentum.spike_fade_sandbox flatten        # cancel the runner's orders, close positions
"""

from __future__ import annotations

import argparse
import asyncio
import json
import math
import os
import time
from pathlib import Path

import httpx
import pandas as pd
import websockets

from analysis.momentum.spike_fade_study import BAR, MIN, NTR_N, scanner_lines

REST = "https://sandbox.myfundedperpetuals.com"
ACCOUNT_STREAM = "wss://account-stream.myfundedperpetuals.com/v1/sandbox/stream"
MARKET_STREAM = "wss://api-stream.myfundedperpetuals.com/v1/market-data"
TEST_KEY_PREFIX = "fp_test_"
SUB_MAX = 32  # MFP: symbols in one market subscription
SUB_ERR_WAIT_S = 60.0  # after a refused subscription, before connecting again
ACCOUNT_NAME = "API Sandbox 2"
COINS = ("ETH", "BCH", "DOGE", "ETC", "AVAX", "FIL", "1000PEPE", "SOL", "1000SHIB", "LINK")
NOTIONAL = 500.0
LEVERAGE = 1
HOLD_MIN = 10
WATCH_MIN = 16
GTD_MARGIN_MS = 2_000
SPACING_S = 0.6  # MFP: orders at least half a second apart
GATE = 0.003  # record the book while the mid is within 0.3% of a line
MAX_LOSS = 2_000.0
ADOPT_RETRY_S = 120.0  # between tries to read the fills when MFP would not answer
DAYS = 7
PREFIX = "tvb49"
OUT = Path(__file__).parent / "data" / "spike_fade" / "sandbox"


# ---------------------------------------------------------------- pure parts


def next_lines(closed: dict[int, tuple[float, float, float, float]], k: int) -> dict | None:
    """The scanner's lines for the bar opening at k, from the 21 closed 15m bars before it.

    closed maps a bar's open time (ms) to (open, high, low, close). None when a bar is missing.
    """
    need = [k - (i + 1) * BAR for i in range(NTR_N + 1)]
    if any(t not in closed for t in need):
        return None
    rows = [dict(zip(("k", "o", "h", "l", "c"), (t, *closed[t])), full=True) for t in sorted(need)]
    rows.append({"k": k, "o": math.nan, "h": math.nan, "l": math.nan, "c": math.nan, "full": True})
    r = scanner_lines(pd.DataFrame(rows)).iloc[-1]
    if not all(math.isfinite(r[x]) for x in ("prev_c", "ntr", "th", "up_line", "dn_line")):
        return None
    return {x: float(r[x]) for x in ("prev_c", "ntr", "th", "up_line", "dn_line")}


def order_size(
    notional: float, price: float, step: float, min_size: float, min_notional: float
) -> float | None:
    """Base-asset size for a notional, floored to the market's step; None when it is too small."""
    size = math.floor(notional / price / step + 1e-9) * step
    size = round(size, max(0, round(-math.log10(step))))
    if size < min_size or size * price < min_notional:
        return None
    return size


def order_id_for(k: int, symbol: str, side: str, prefix: str = PREFIX) -> str:
    """The caller-side identity of one entry: one per bar, coin and side, so a restart cannot double up."""
    return f"{prefix}-{k}-{symbol}-{'b' if side == 'buy' else 's'}"


def limit_price(line: float) -> float:
    return round(float(f"{line:.10g}"), 8)  # MFP keeps 8 decimals


def near_a_line(bid: float, ask: float, lines: dict) -> bool:
    mid = (bid + ask) / 2
    return mid <= lines["dn_line"] * (1 + GATE) or mid >= lines["up_line"] * (1 - GATE)


def plan_bar(
    k: int,
    lines: dict[str, dict | None],
    tops: dict[str, tuple[float, float]],
    busy: set[str],
    markets: dict,
    prefix: str = PREFIX,
) -> tuple[list[dict], list[dict]]:
    """The entry orders for the bar opening at k, and the reasons for each one not sent."""
    orders, skips = [], []
    for symbol, ln in lines.items():
        if symbol in busy:
            skips.append({"symbol": symbol, "why": "holds a position"})
            continue
        if ln is None:
            skips.append({"symbol": symbol, "why": "bars missing"})
            continue
        m = markets[symbol]
        top = tops.get(symbol)
        for side, line in (("buy", ln["dn_line"]), ("sell", ln["up_line"])):
            if top and ((side == "buy" and top[1] <= line) or (side == "sell" and top[0] >= line)):
                skips.append({"symbol": symbol, "side": side, "why": "line already crossed"})
                continue
            size = order_size(NOTIONAL, line, m["size_step"], m["min_size"], m["min_notional"])
            if size is None:
                skips.append({"symbol": symbol, "side": side, "why": "size too small"})
                continue
            orders.append(
                {
                    "client_order_id": order_id_for(k, symbol, side, prefix),
                    "type": "limit",
                    "market_id": m["market_id"],
                    "side": side,
                    "size": size,
                    "limit_price": limit_price(line),
                    "leverage": LEVERAGE,
                    "margin_mode": "cross",
                    "time_in_force": "gtd",
                    "gtd_expires_at": k + BAR - GTD_MARGIN_MS,
                }
            )
    return orders, skips


def load_key(key_file: Path) -> str:
    key = os.environ.get("MFP_SANDBOX_KEY", "").strip()
    if not key and key_file.exists():
        key = key_file.read_text(encoding="utf-8").strip()
    if not key:
        raise SystemExit(f"No sandbox key: set MFP_SANDBOX_KEY, or put the key alone in {key_file}")
    if not key.startswith(TEST_KEY_PREFIX):
        raise SystemExit(
            "Refused: this runs on the sandbox only, and that is not a sandbox (fp_test_) key."
        )
    return key


CLOCK = {"offset_ms": 0}  # MFP's clock minus this computer's, measured on each market connect


def now_ms() -> int:
    """Unix ms on MFP's clock."""
    return int(time.time() * 1000) + CLOCK["offset_ms"]


# ---------------------------------------------------------------- the runner


class Fatal(Exception):
    """A condition the runner must not work past (bad key, a foreign order or position)."""


class Busy(Exception):
    """A read MFP would not answer for now (its request budget, or a server error): ask again later."""


class Runner:
    def __init__(self, key: str, days: float, max_bars: int | None, out: Path = OUT):
        self.auth = {"Authorization": f"Bearer {key}"}
        self.symbols = [c + "USDT" for c in COINS]
        self.out = out
        self.account_name = ACCOUNT_NAME
        self.prefix = PREFIX
        self.max_bars = max_bars
        self.end_ms = now_ms() + int(days * 86_400_000)
        self.http: httpx.AsyncClient | None = None
        self.account_id = ""
        self.markets: dict[str, dict] = {}  # symbol -> market row
        self.symbol_of: dict[str, str] = {}  # market_id -> symbol
        self.closed: dict[str, dict[int, tuple]] = {s: {} for s in self.symbols}
        self.lines: dict[str, dict] = {}
        self.top: dict[str, tuple[float, float]] = {}
        self.last_top: dict[str, tuple] = {}
        self.last_mark: dict[str, str] = {}
        self.watch_until: dict[str, int] = {}
        self.orders: dict[str, dict] = {}  # order id -> {symbol, side, cid}
        self.positions: dict[str, dict] = {}  # symbol -> position
        self.held: dict[
            str, dict
        ] = {}  # symbol -> {cid, fill_time, due, side}; saved to the state file
        self.closers: dict[str, asyncio.Task] = {}
        self.start_balance: float | None = None
        self.max_loss = MAX_LOSS  # the balance drop that stops new orders
        self.allow_missing = False  # True: a coin MFP does not list is dropped, not fatal
        self.halted = False
        self.ready = asyncio.Event()
        self.failure: str | None = None
        self.done = asyncio.Event()
        self.send_lock = asyncio.Lock()
        self.last_send = 0.0
        self.replies: dict[int, asyncio.Future] = {}
        self.req_id = 1000
        self.bars_done = 0
        self.ws_market = None
        self.unverified: set[str] = set()
        self.readopt: asyncio.Task | None = None
        self.resume: dict = {}

    # ---- files

    def log(self, kind: str, **fields) -> None:
        self.out.mkdir(parents=True, exist_ok=True)
        day = time.strftime("%Y%m%d", time.gmtime())
        with (self.out / f"log-{day}.jsonl").open("a", encoding="utf-8") as f:
            f.write(
                json.dumps({"ts": now_ms(), "kind": kind, **fields}, separators=(",", ":")) + "\n"
            )

    def save_state(self) -> None:
        self.out.mkdir(parents=True, exist_ok=True)
        state = {"held": self.held, "start_balance": self.start_balance}
        (self.out / "state.json").write_text(json.dumps(state, indent=1), encoding="utf-8")

    def load_state(self) -> None:
        path = self.out / "state.json"
        if path.exists():
            state = json.loads(path.read_text(encoding="utf-8"))
            self.held = state.get("held", {})
            self.start_balance = state.get("start_balance")

    def fail(self, why: str) -> None:
        if not self.failure:
            self.failure = why
            self.log("fatal", why=why)
            print("STOPPED:", why, flush=True)
        self.done.set()

    # ---- REST

    async def send(
        self,
        method: str,
        path: str,
        body=None,
        idem: str | None = None,
        tries: int = 3,
    ):
        """One REST call, spaced from the last, retried only where MFP says a retry is safe."""
        headers = {"Idempotency-Key": idem} if idem else {}
        for attempt in range(tries):
            async with self.send_lock:
                wait = SPACING_S - (time.monotonic() - self.last_send)
                if wait > 0:
                    await asyncio.sleep(wait)
                try:
                    payload = body() if callable(body) else body  # built when it is sent
                    r = await self.http.request(method, path, json=payload, headers=headers)
                except httpx.HTTPError as e:
                    r, err = None, type(e).__name__
                self.last_send = time.monotonic()
            if r is None:
                self.log("rest_error", method=method, path=path, error=err, attempt=attempt)
                await asyncio.sleep(1 + attempt)
                continue
            if r.status_code in (401, 403):
                self.fail(f"MFP refused the key ({r.status_code}) on {method} {path}")
                return r.status_code, {}
            if r.status_code in (429, 500, 503) and attempt < tries - 1:
                pause = float(r.headers.get("Retry-After", 60 if r.status_code == 429 else 2))
                if r.status_code == 429 and method == "GET":
                    pause = max(pause, 60.0)  # MFP: an hourly GET cooldown is at least a minute
                self.log("rest_retry", method=method, path=path, status=r.status_code, pause=pause)
                await asyncio.sleep(pause)
                continue
            try:
                return r.status_code, r.json()
            except ValueError:
                return r.status_code, {}
        return 0, {"error": {"code": "no_answer"}}

    async def start_rest(self) -> None:
        self.http = httpx.AsyncClient(base_url=REST, headers=self.auth, timeout=20.0)
        status, body = await self.send("GET", "/v1/accounts")
        if status != 200:
            raise Fatal(f"could not list sandbox accounts ({status})")
        named = [a for a in body.get("data", []) if a.get("name") == self.account_name]
        if len(named) != 1 or named[0].get("status") != "active":
            raise Fatal(f'expected exactly one active sandbox account named "{self.account_name}"')
        self.account_id = named[0]["id"]
        status, body = await self.send("GET", "/v1/markets")
        if status != 200:
            raise Fatal(f"could not read the market list ({status})")
        wanted = {f"binance|{s}": s for s in self.symbols}
        for m in body.get("data", []):
            s = wanted.get(m.get("market_id"))
            if s and m.get("trading_enabled", True) and not m.get("reduce_only", False):
                self.markets[s] = m
                self.symbol_of[m["market_id"]] = s
        missing = [s for s in self.symbols if s not in self.markets]
        if missing and self.allow_missing and self.markets:
            self.log("not_listed", symbols=missing)
            print(f"Not tradable on MFP now, left out: {missing}", flush=True)
        elif missing:
            raise Fatal(f"not in MFP's market list: {missing}")

    # ---- market stream

    async def ask_stream(self, ws, method: str, payload: dict | None = None, timeout: float = 15.0):
        self.req_id += 1
        rid = self.req_id
        fut = asyncio.get_running_loop().create_future()
        self.replies[rid] = fut
        msg = {"op": "req", "id": rid, "method": method}
        if payload is not None:
            msg["payload"] = payload
        await ws.send(json.dumps(msg))
        try:
            return await asyncio.wait_for(fut, timeout)
        finally:
            self.replies.pop(rid, None)

    def take_candle(self, c: dict) -> None:
        if c.get("interval", "15m") != "15m" or c.get("symbol") not in self.closed:
            return
        final = c.get("isFinal")
        if final is None:
            final = c.get("closeTime", 0) < now_ms()
        if final:
            bar = tuple(float(c[x]) for x in ("open", "high", "low", "close"))
            self.closed[c["symbol"]][int(c["openTime"])] = bar

    async def after_connect(self, ws) -> None:
        """The clock offset against MFP, then the bar history."""
        try:
            before = now_ms()
            server = await self.ask_stream(ws, "ping")
            offset = int(server) - (before + now_ms()) // 2
            CLOCK["offset_ms"] += offset
            self.log("clock", offset_ms=CLOCK["offset_ms"])
            if abs(CLOCK["offset_ms"]) > 1500:
                print(f"This computer's clock is {offset} ms off MFP's.", flush=True)
        except (
            TimeoutError,
            RuntimeError,
            TypeError,
            ValueError,
            websockets.exceptions.ConnectionClosed,
        ):
            pass
        await self.backfill(ws, self.symbols)

    async def backfill(self, ws, symbols: list[str], limit: int = NTR_N + 5) -> None:
        for s in symbols:
            payload = {"provider": "binance", "symbol": s, "interval": "15m", "limit": limit}
            try:
                for c in await self.ask_stream(ws, "candles.history", payload) or []:
                    self.take_candle(c)
            except (TimeoutError, RuntimeError, websockets.exceptions.ConnectionClosed) as e:
                self.log("backfill_error", symbol=s, error=str(e)[:200])

    def on_book(self, e: dict) -> None:
        s = e.get("symbol")
        if s not in self.closed or not e.get("bids") or not e.get("asks"):
            return
        bid, ask = float(e["bids"][0]["px"]), float(e["asks"][0]["px"])
        self.top[s] = (bid, ask)
        ln = self.lines.get(s)
        watched = self.watch_until.get(s, 0) > now_ms()
        if (ln and near_a_line(bid, ask, ln)) or watched:
            key = (e["bids"][0]["px"], e["asks"][0]["px"])
            if self.last_top.get(s) != key:
                self.last_top[s] = key
                self.log("top", s=s, t=e.get("time"), b=key[0], a=key[1])

    def on_tick(self, e: dict) -> None:
        s = e.get("symbol")
        if e.get("kind") != "mark" or s not in self.top:
            return
        ln = self.lines.get(s)
        watched = self.watch_until.get(s, 0) > now_ms()
        if ((ln and near_a_line(*self.top[s], ln)) or watched) and self.last_mark.get(s) != e.get(
            "price"
        ):
            self.last_mark[s] = e.get("price")
            self.log("mark", s=s, t=e.get("time"), p=e.get("price"))

    def stream_symbols(self) -> list[str]:
        """The coins this runner's own market connection names."""
        return self.symbols

    def subscriptions(self) -> list[tuple[str, dict]]:
        """(channel, payload) for the market stream; MFP takes at most 32 symbols a subscription."""
        subs, symbols = [], self.stream_symbols()
        for i in range(0, len(symbols), SUB_MAX):
            base = {"symbols": symbols[i : i + SUB_MAX], "providers": ["binance"]}
            subs += [
                ("candles", {**base, "intervals": ["15m"], "historyLimit": 0}),
                ("books", base),
                ("ticks", base),
            ]
        return subs

    async def market_loop(self) -> None:
        delay = 1.0
        while not self.done.is_set():
            hold = 0.0
            try:
                async with websockets.connect(
                    MARKET_STREAM, additional_headers=self.auth, max_size=None
                ) as ws:
                    self.ws_market = ws
                    for i, (channel, payload) in enumerate(self.subscriptions(), 1):
                        await ws.send(
                            json.dumps(
                                {"op": "sub", "id": i, "channel": channel, "payload": payload}
                            )
                        )
                    filler = asyncio.create_task(self.after_connect(ws))
                    self.log("market_connected")
                    delay = 1.0
                    try:
                        async for raw in ws:
                            frame = json.loads(raw)
                            op = frame.get("op")
                            if op == "events":
                                for e in frame.get("events", []):
                                    if "bids" in e:
                                        self.on_book(e)
                                    elif "openTime" in e:
                                        self.take_candle(e)
                                    elif "kind" in e:
                                        self.on_tick(e)
                            elif op in ("res", "err"):
                                fut = self.replies.get(frame.get("id"))
                                if fut and not fut.done():
                                    if op == "res":
                                        fut.set_result(frame.get("result"))
                                    else:
                                        fut.set_exception(
                                            RuntimeError(json.dumps(frame.get("error"))[:300])
                                        )
                            elif op in ("sub_err", "end"):
                                self.log("market_resubscribe", op=op, error=frame.get("error"))
                                if op == "sub_err":  # a refused filter: asking again at once
                                    hold = SUB_ERR_WAIT_S  # would only spend connection admissions
                                break
                            elif op == "draining":
                                break
                    finally:
                        filler.cancel()
            except websockets.exceptions.InvalidStatus as e:
                if e.response.status_code in (400, 401):
                    self.fail(f"market stream refused the connection ({e.response.status_code})")
                    return
                self.log("market_down", error=f"status {e.response.status_code}")
            except (websockets.exceptions.ConnectionClosed, OSError, TimeoutError) as e:
                self.log("market_down", error=type(e).__name__)
                code = getattr(getattr(e, "rcvd", None), "code", None)
                if code in (4001, 4002, 4003, 4029):
                    self.fail(f"market stream closed with code {code}")
                    return
            await asyncio.sleep(max(delay, hold))
            delay = min(delay * 2, 30.0)

    # ---- account stream

    def adopt_snapshot(self, frame: dict) -> None:
        """Take the account's working orders and positions; anything the runner did not create is fatal."""
        self.orders.clear()
        self.positions.clear()
        for o in frame.get("orders", []):
            cid = o.get("client_order_id") or ""
            if not cid.startswith(self.prefix):
                raise Fatal(
                    f"an order this runner did not create rests on {self.account_name}"
                    f" ({o.get('symbol')})"
                )
            self.track_order(o)
        for p in frame.get("positions", []):
            s = self.symbol_of.get(p.get("market_id"))
            if s is None:
                raise Fatal(
                    f"a position this runner did not open is on {self.account_name}"
                    f" ({p.get('symbol')})"
                )
            if s not in self.held:  # filled while the runner or its stream was away
                self.unverified.add(s)
            self.positions[s] = p
        for s in [s for s in self.held if s not in self.positions]:
            del self.held[s]  # closed while the runner was away
        balance = (frame.get("account") or {}).get("balance")
        if self.start_balance is None and balance is not None:
            self.start_balance = float(balance)
        self.save_state()

    def track_order(self, o: dict) -> None:
        s = self.symbol_of.get(o.get("market_id"))
        if s and o.get("id"):
            self.orders[o["id"]] = {
                "symbol": s,
                "side": o.get("side"),
                "cid": o.get("client_order_id"),
            }

    def on_account_frame(self, frame: dict) -> None:
        kind = frame.get("type")
        if frame.get("account_id") not in (None, self.account_id):
            return
        if kind == "snapshot":
            self.adopt_snapshot(frame)
            self.log(
                "snapshot",
                orders=len(frame.get("orders", [])),
                positions=len(frame.get("positions", [])),
            )
            asyncio.create_task(self.after_snapshot())
        elif kind == "order":
            o = frame.get("order", {})
            keep = (
                "id",
                "client_order_id",
                "symbol",
                "side",
                "status",
                "limit_price",
                "size",
                "cancel_reason",
            )
            self.log(
                "order",
                event=frame.get("event"),
                t=frame.get("time"),
                **{x: o.get(x) for x in keep},
            )
            if frame.get("event") in ("created", "edited", "triggered", "partially_filled"):
                self.track_order(o)
            else:
                self.orders.pop(o.get("id"), None)
            if frame.get("event") == "rejected":
                self.log(
                    "order_rejected",
                    id=o.get("id"),
                    reason=o.get("reject_reason"),
                    rule=o.get("reject_rule_id"),
                )
        elif kind == "fill":
            f = frame.get("fill", {})
            self.log("fill", t=frame.get("time"), replay=frame.get("replay", False), **f)
            cid = f.get("client_order_id") or ""
            s = self.symbol_of.get(f.get("market_id"))
            opening = cid.startswith(self.prefix + "-") and not f.get("reduce_only")
            if s and opening and not frame.get("replay") and s not in self.held:
                self.on_entry_fill(s, f)
        elif kind == "position":
            p = frame.get("position", {})
            s = self.symbol_of.get(p.get("market_id"))
            keep = (
                "id",
                "symbol",
                "side",
                "size",
                "entry_price",
                "status",
                "close_reason",
                "realized_pnl",
                "fees",
            )
            self.log(
                "position",
                event=frame.get("event"),
                t=frame.get("time"),
                **{x: p.get(x) for x in keep},
            )
            if frame.get("replay"):
                pass  # after a reconnect the snapshot is the state; a replayed frame can be older
            elif s and frame.get("event") in ("opened", "changed"):
                self.positions[s] = p
            elif s:
                self.positions.pop(s, None)
                self.held.pop(s, None)
                self.save_state()
        elif kind == "account":
            balance = (frame.get("account") or {}).get("balance")
            if balance is not None and self.start_balance is not None:
                if float(balance) < self.start_balance - self.max_loss and not self.halted:
                    self.halted = True
                    self.log("halted", balance=balance, start=self.start_balance)
                    print("Loss limit of the experiment reached: no new orders.", flush=True)

    async def our_entry_fills(self) -> dict[str, dict]:
        """symbol -> its newest opening fill, kept only when that fill came from one of this runner's entries."""
        status, body = await self.send("GET", f"/v1/fills?account_id={self.account_id}&limit=100")
        if status in (0, 429) or status >= 500:
            raise Busy(f"could not read the fills of {self.account_name} ({status})")
        if status != 200:
            raise Fatal(f"could not read the account's fills ({status})")
        newest: dict[str, dict] = {}
        for row in body.get("data", []):  # newest settlement first
            s = self.symbol_of.get(row.get("market_id"))
            if s and s not in newest and not row.get("reduce_only"):
                newest[s] = {**row, "time": row.get("settled_at") or row.get("requested_at")}
        return {
            s: x
            for s, x in newest.items()
            if (x.get("client_order_id") or "").startswith(self.prefix + "-")
        }

    async def after_snapshot(self) -> None:
        """Adopt positions the runner's own entries opened while it was away; anything else is fatal."""
        try:
            ours = None
            if self.unverified:
                try:
                    ours = await self.our_entry_fills()
                except Busy as e:
                    self.adopt_later(str(e))
            if ours is not None:
                for s in sorted(self.unverified):
                    if s not in self.positions or s in self.held:
                        continue
                    if s not in ours:
                        raise Fatal(
                            f"a position this runner did not open is on {self.account_name} ({s})"
                        )
                    self.log("adopted", s=s, fill=ours[s].get("id"))
                    self.on_entry_fill(s, ours[s])
                self.unverified.clear()
            for s, h in self.held.items():
                if s not in self.closers:
                    self.closers[s] = asyncio.create_task(self.close_when_due(s, h))
            self.ready.set()
        except Fatal as e:
            self.fail(str(e))

    def adopt_later(self, why: str) -> None:
        """The fills could not be read now: those coins stay untraded and unclosed until a read works."""
        coins = sorted(self.unverified)
        self.log("adopt_deferred", why=why, coins=coins)
        print(
            f"{why}: asking again every {ADOPT_RETRY_S:.0f} s; until then {coins} on"
            f" {self.account_name} has a position with no timed close.",
            flush=True,
        )
        if self.readopt is None or self.readopt.done():
            self.readopt = asyncio.create_task(self.readopt_loop())

    async def readopt_loop(self) -> None:
        while self.unverified and not self.done.is_set():
            await asyncio.sleep(ADOPT_RETRY_S)
            await self.after_snapshot()

    def on_entry_fill(self, s: str, f: dict) -> None:
        fill_time = int(f.get("time") or now_ms())
        self.held[s] = {
            "cid": f.get("client_order_id"),
            "side": f.get("side"),
            "fill_time": fill_time,
            "due": fill_time + HOLD_MIN * MIN,
        }
        self.watch_until[s] = fill_time + WATCH_MIN * MIN
        self.save_state()
        for oid, o in list(self.orders.items()):
            if o["symbol"] == s and o["cid"] != f.get("client_order_id"):
                asyncio.create_task(self.cancel(oid))
        # always this trade's own timed close: an earlier trade's finished one may still sit here
        # (after a failed account; found 2026-12-23, TVB-59, fixed TVB-60)
        self.closers[s] = asyncio.create_task(self.close_when_due(s, self.held[s]))

    async def cancel(self, order_id: str) -> None:
        status, body = await self.send("DELETE", f"/v1/orders/{order_id}")
        self.log("cancel", id=order_id, status=status, code=(body.get("error") or {}).get("code"))

    async def close_when_due(self, s: str, h: dict) -> None:
        await asyncio.sleep(max(0.0, (h["due"] - now_ms()) / 1000))
        await self.close_now(s, h["cid"])
        if self.closers.get(s) is asyncio.current_task():
            self.closers.pop(s, None)

    async def close_now(self, s: str, cid: str) -> None:
        """Close one position with a market order; MFP wants the mid the client sees. Four tries. A
        second with no price for the coin yet (a restart, the feed still connecting) is waited out and
        is not one of the four (TVB-60, 2026-12-23: it used to be, and gave the trade up in 4 s)."""
        attempt, waited = 0, 0
        while attempt < 4:
            p = self.positions.get(s)
            if self.held.get(s, {}).get("cid") != cid:
                self.log("close_skipped", s=s, why="a different position is held now")
                return
            if p is None:
                self.log("close_skipped", s=s, why="already flat")
                return
            top = self.top.get(s)
            if top is None:
                if self.done.is_set():
                    return  # the runner is stopping: its stop path closes what is open
                waited += 1
                if waited % 60 == 5:  # said after 5 s, then once a minute
                    self.log("close_waiting", s=s, why="no price for the coin yet", seconds=waited)
                    print(f"{s} is due to close and has no price yet: waiting for one.", flush=True)
                await asyncio.sleep(1.0)
                continue
            body = {
                "type": "market",
                "expected_price": limit_price((top[0] + top[1]) / 2),
                "client_order_id": f"{self.prefix}x{attempt}-{now_ms()}-{cid}"[:128],
            }
            sent = now_ms()
            status, answer = await self.send(
                "POST", f"/v1/positions/{p['id']}/close", body, idem=body["client_order_id"]
            )
            code = (answer.get("error") or {}).get("code")
            self.log(
                "close",
                s=s,
                sent=sent,
                b=top[0],
                a=top[1],
                status=status,
                code=code,
                attempt=attempt,
            )
            order_status = (answer.get("data") or {}).get("status")
            if status in (200, 201) and order_status not in ("rejected", "canceled", "expired"):
                for _ in range(40):  # wait up to 20 s for the position's closed event
                    if s not in self.positions:
                        return
                    await asyncio.sleep(0.5)
            self.log("close_unconfirmed", s=s, status=status, order_status=order_status)
            attempt += 1
            await asyncio.sleep(2.0)
        self.log("close_failed", s=s)
        print(f"Could not close {s}: close it by hand on {self.account_name}.", flush=True)

    async def account_loop(self) -> None:
        delay = 1.0
        while not self.done.is_set():
            try:
                url = ACCOUNT_STREAM
                if self.resume.get("stream_id"):
                    r = self.resume
                    url += f"?resume={r['stream_id']}&last_seq={r.get('seq', 0)}&since={r.get('time', 0)}"
                async with websockets.connect(
                    url, additional_headers=self.auth, max_size=None
                ) as ws:
                    delay = 1.0
                    while True:
                        raw = await asyncio.wait_for(
                            ws.recv(), 45
                        )  # MFP: 45 s of silence is a dead socket
                        frame = json.loads(raw)
                        if frame.get("type") == "hello":
                            self.resume["stream_id"] = frame.get("stream_id")
                            self.log("account_hello", resumed=frame.get("resumed"))
                        if frame.get("seq") is not None:
                            self.resume["seq"] = frame["seq"]
                        if frame.get("time") is not None:
                            self.resume["time"] = frame["time"]
                        if frame.get("type") == "snapshot_end":
                            self.log("snapshot_end", replay=frame.get("replay"))
                        if frame.get("type") == "error":
                            self.log("account_error", code=frame.get("code"))
                        elif frame.get("type") == "reconnect":
                            break
                        else:
                            self.on_account_frame(frame)
            except Fatal as e:
                self.fail(str(e))
                return
            except websockets.exceptions.InvalidStatus as e:
                if e.response.status_code in (401, 403):
                    self.fail(f"account stream refused the key ({e.response.status_code})")
                    return
                self.log("account_down", error=f"status {e.response.status_code}")
            except websockets.exceptions.ConnectionClosed as e:
                code = getattr(e.rcvd, "code", None)
                self.log("account_down", error=f"closed {code}")
                if code == 4001:
                    self.fail("account stream: the key was revoked or sandbox access lapsed")
                    return
            except (OSError, TimeoutError) as e:
                self.log("account_down", error=type(e).__name__)
            await asyncio.sleep(delay)
            delay = min(delay * 2, 30.0)

    # ---- the bar clock

    def lines_for(self, s: str, k: int) -> dict | None:
        """The lines of one coin for the bar opening at k: the scanner rule."""
        return next_lines(self.closed[s], k)

    async def place_bar(self, k: int) -> None:
        deadline = k + 4_000
        while now_ms() < deadline and any((k - BAR) not in self.closed[s] for s in self.symbols):
            await asyncio.sleep(0.05)
        late = [s for s in self.symbols if (k - BAR) not in self.closed[s]]
        if late and self.ws_market is not None:
            try:
                await self.backfill(self.ws_market, late, limit=3)
            except websockets.exceptions.ConnectionClosed:
                self.log("backfill_error", symbol=late, error="socket closed")
        while self.orders and now_ms() < k + 20_000:  # the 20-order cap: let the last bar's expire
            await asyncio.sleep(0.2)
        if self.orders:
            self.log("still_resting", k=k, n=len(self.orders))
        self.lines = {s: ln for s in self.symbols if (ln := self.lines_for(s, k)) is not None}
        self.log("lines", k=k, lines=self.lines)
        lines = {s: self.lines.get(s) for s in self.symbols}
        orders, skips = plan_bar(
            k, lines, self.top, set(self.held) | set(self.positions), self.markets, self.prefix
        )
        for skip in skips:
            self.log("skip", k=k, **skip)
        for body in orders:
            if self.halted or self.done.is_set() or now_ms() > k + BAR - 90_000:
                break
            if self.symbol_of[body["market_id"]] in self.held:
                continue
            body = {**body, "account_id": self.account_id}
            sent = now_ms()
            status, answer = await self.send(
                "POST", "/v1/orders", body, idem=body["client_order_id"]
            )
            err = answer.get("error") or {}
            order = answer.get("data") or answer
            self.log(
                "placed",
                k=k,
                cid=body["client_order_id"],
                side=body["side"],
                price=body["limit_price"],
                size=body["size"],
                sent=sent,
                acked=now_ms(),
                status=status,
                id=order.get("id"),
                order_status=order.get("status"),
                code=err.get("code"),
                rule=err.get("rule_id"),
                details=err.get("details"),
            )

    async def bar_loop(self) -> None:
        await self.ready.wait()
        while not self.done.is_set():
            now = now_ms()
            k = now - now % BAR + BAR
            await asyncio.sleep((k - now) / 1000 + 0.05)
            if now_ms() >= self.end_ms or (
                self.max_bars is not None and self.bars_done >= self.max_bars
            ):
                break
            await self.place_bar(k)
            self.bars_done += 1
        # let the last bar's orders expire and any position reach its timed close
        while not self.done.is_set() and (self.orders or self.held):
            await asyncio.sleep(5)
        self.done.set()

    async def run(self) -> None:
        self.load_state()
        try:
            await self.start_rest()
        except Fatal as e:
            await self.http.aclose()
            raise SystemExit(f"STOPPED: {e}") from None
        self.log(
            "start",
            account=self.account_name,
            coins=list(COINS),
            notional=NOTIONAL,
            hold_min=HOLD_MIN,
        )
        tasks = [
            asyncio.create_task(t()) for t in (self.account_loop, self.market_loop, self.bar_loop)
        ]
        try:
            await self.done.wait()
        finally:
            for t in tasks:
                t.cancel()
            await self.http.aclose()
        if self.failure:
            raise SystemExit(1)


# ---------------------------------------------------------------- one-shot commands


async def flatten(key: str, r: Runner | None = None) -> None:
    """Cancel the runner's resting orders and close the positions its entries opened."""
    r = r or Runner(key, 0, 0)
    try:
        await r.start_rest()
        status, body = await r.send("GET", f"/v1/orders?account_id={r.account_id}&status=working")
        for o in body.get("data", []) if status == 200 else []:
            if (o.get("client_order_id") or "").startswith(r.prefix):
                await r.cancel(o["id"])
                print("cancelled", o.get("symbol"), o.get("side"))
        status, body = await r.send("GET", f"/v1/positions?account_id={r.account_id}")
        if status != 200:
            print(f"Could not read positions ({status}): check {r.account_name} by hand.")
        positions = body.get("data", []) if status == 200 else []
        ours = await r.our_entry_fills() if positions else {}
        for p in positions:
            s = r.symbol_of.get(p.get("market_id"))
            if s not in ours:
                print("left alone (not opened by this experiment):", p.get("symbol"))
                continue
            market = p["market_id"].replace("|", "%7C")
            status, quote = await r.send("GET", f"/v1/markets/{market}/quote")
            mid = (quote.get("data") or {}).get("mid")
            if mid is None:
                print("no quote, close it by hand:", p.get("symbol"))
                continue
            body = {
                "type": "market",
                "expected_price": mid,
                "client_order_id": f"{r.prefix}f-{now_ms()}-{s}",
            }
            path = f"/v1/positions/{p['id']}/close"
            status, answer = await r.send("POST", path, body, idem=body["client_order_id"])
            r.log(
                "flatten_close",
                s=s,
                mid=mid,
                status=status,
                code=(answer.get("error") or {}).get("code"),
            )
            print(
                "closed" if status in (200, 201) else f"close refused ({status})", p.get("symbol")
            )
    except Fatal as e:
        print("STOPPED:", e)
    finally:
        if r.http is not None:
            await r.http.aclose()


async def check(key: str) -> None:
    """Read-only: the account, the markets, both streams, and the lines the next bar would get."""
    r = Runner(key, 0, 0)
    try:
        await r.start_rest()
    except Fatal as e:
        await r.http.aclose()
        raise SystemExit(f"STOPPED: {e}") from None
    print(f'account "{ACCOUNT_NAME}" found; {len(r.markets)} of {len(r.symbols)} markets listed')
    tasks = [asyncio.create_task(t()) for t in (r.account_loop, r.market_loop)]
    try:
        await asyncio.wait_for(r.ready.wait(), 30)
        print(f"account stream: {len(r.orders)} resting orders, {len(r.positions)} positions")
        for _ in range(100):
            if all(len(r.closed[s]) > NTR_N for s in r.symbols) and len(r.top) == len(r.symbols):
                break
            await asyncio.sleep(0.2)
        now = now_ms()
        k = now - now % BAR
        for s in r.symbols:
            ln, top = next_lines(r.closed[s], k), r.top.get(s)
            if ln is None or top is None:
                print(f"{s:14} bars {len(r.closed[s])}, book {'yes' if top else 'no'}: not ready")
                continue
            print(
                f"{s:14} bid {top[0]:<12g} ask {top[1]:<12g} buy line {ln['dn_line']:<12.8g}"
                f" sell line {ln['up_line']:<12.8g} ({ln['th']:.2f}% away)"
            )
    finally:
        for t in tasks:
            t.cancel()
        await r.http.aclose()
    if r.failure:
        raise SystemExit(1)


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=["check", "run", "flatten"])
    ap.add_argument("--key-file", type=Path, default=Path.home() / ".mfp_test_key.txt")
    ap.add_argument("--days", type=float, default=DAYS)
    ap.add_argument("--max-bars", type=int, default=None)
    args = ap.parse_args(argv)
    key = load_key(args.key_file)
    if args.cmd == "check":
        asyncio.run(check(key))
    elif args.cmd == "flatten":
        asyncio.run(flatten(key))
    else:
        try:
            asyncio.run(Runner(key, args.days, args.max_bars).run())
        except KeyboardInterrupt:
            print("Stopping: cancelling orders and closing positions.", flush=True)
        finally:
            asyncio.run(flatten(key))


if __name__ == "__main__":
    main()
