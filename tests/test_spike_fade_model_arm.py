"""TVB-51 sandbox model arms, checked without the venue.

The venue is replaced by a recorder, as in the TVB-49 and TVB-50 tests: frames are fed in by hand
in the shape MFP's own logged frames have, and every request the arm would send is captured.
The model is replaced by a fixed forecast. Daily bars: the real Binance ETH daily bars of the
TVB-50 tests (tvb50_eth_binance_1d.txt).
"""

import asyncio
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from analysis.momentum import spike_fade_model as sm
from analysis.momentum import spike_fade_model_arm as ma
from analysis.momentum import spike_fade_sandbox as sb
from analysis.momentum.spike_fade_study import BAR, DAY, daily_levels

REPO = Path(__file__).resolve().parents[1]
EDGE, FULL = ma.SPECS
COINS = ("ETHUSDT", "SOLUSDT", "XRPUSDT", "ADAUSDT")


class FixedModel:
    name, cost = "fixed", sm.COST

    def __init__(self, forecasts=None, default=0.2):
        self.forecasts, self.default = forecasts or {}, default

    def row(self, symbol, way, lines, k, t_ms, counts, levels):
        self.last = (symbol, way, counts, levels)
        return np.zeros((1, len(sm.NAMES)))

    def forecast(self, row):
        return self.forecasts.get(self.last[0], self.default)


def _arm(tmp_path, calls, spec=EDGE, model=None):
    r = ma.ModelArm("fp_test_placeholder", spec, sb.now_ms() + DAY, model or FixedModel(), tmp_path)
    r.account_id = "acct6"
    for s in COINS:
        m = {"market_id": f"binance|{s}", "size_step": 0.001, "min_size": 0.001, "min_notional": 10}
        r.markets[s], r.symbol_of[m["market_id"]] = m, s
        r.lines[s] = {"prev_c": 100.0, "th": 1.0, "ntr": 0.3, "up_line": 101.0, "dn_line": 99.0}

    async def send(method, path, body=None, idem=None, tries=3):
        body = body() if callable(body) else body
        calls.append((method, path, body, idem, tries))
        return 201, {"data": {"id": f"o{len(calls)}", "status": "pending"}}

    r.send = send
    now = sb.now_ms()
    r.k = now - now % BAR
    return r


def _book(s, bid, ask):
    return {
        "symbol": s,
        "bids": [{"px": str(bid)}],
        "asks": [{"px": str(ask)}],
        "time": sb.now_ms(),
    }


def _frame(kind, **fields):
    return {"type": kind, "seq": 1, "time": sb.now_ms(), "account_id": "acct6", **fields}


def _fill(s, cid, side, size, price, reduce_only=False, fid=None):
    return _frame(
        "fill",
        fill={
            "id": fid or f"f-{cid}",
            "client_order_id": cid,
            "market_id": f"binance|{s}",
            "side": side,
            "size": size,
            "price": price,
            "fee": size * price * 0.0003,  # what the sandbox charges
            "reduce_only": reduce_only,
            "time": float(sb.now_ms()),
        },
    )


def _log(tmp_path, spec, kind):
    rows = []
    for f in sorted((tmp_path / spec.name).glob("log-*.jsonl")):
        rows += [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines()]
    return [r for r in rows if r["kind"] == kind]


async def _ready(r):
    r.on_account_frame(_frame("snapshot", account={"balance": 100000.0}, orders=[], positions=[]))
    await asyncio.sleep(0)


async def _open(r, calls, s, bid, ask):
    """A touch of the lower line traded, then MFP's position and fill frames for it."""
    before = len([c for c in calls if c[1] == "/v1/orders"])
    r.on_book(_book(s, bid, ask))
    await asyncio.sleep(0.01)
    orders = [c for c in calls if c[1] == "/v1/orders"]
    assert len(orders) == before + 1
    body = orders[-1][2]
    position = {"id": f"p-{s}", "market_id": f"binance|{s}", "side": "long", "size": body["size"]}
    r.on_account_frame(_frame("position", event="opened", position=position))
    r.on_account_frame(_fill(s, body["client_order_id"], "buy", body["size"], ask))
    return body


# ---------------------------------------------------------------- the simulated account


def test_the_trade_is_a_multiple_of_the_room_above_the_floor():
    edge, full = ma.Eval(EDGE.mult, EDGE.max_open), ma.Eval(FULL.mult, FULL.max_open)
    assert edge.stake(0.0) == (1000.0, None)  # 2 x ($10,000 - $9,500)
    assert full.stake(0.0) == (2000.0, None)
    edge.settle(-100.0)
    assert edge.stake(0.0) == (800.0, None)  # a loss shrinks the next trade
    edge.settle(+350.0)
    assert edge.stake(0.0) == (1500.0, None)  # a gain grows it
    edge.closed = 9_510.0
    assert edge.stake(0.0) == (None, "size under $25")
    full.closed = 10_900.0
    assert full.stake(20_000.0) == (None, "buying power")


def test_the_floor_counts_open_trades_and_the_target_counts_closed_ones():
    e = ma.Eval(2.0, 3)
    assert not e.mark(-499.99)
    assert e.low == pytest.approx(9500.01)
    assert e.mark(-500.0)  # equity with open trades touches $9,500: failed
    e.closed = 10_999.0
    assert not e.settle(0.5)
    assert e.settle(0.5)  # closed trades reach $11,000: passed
    row = e.restart("passed", 123, 11_000.0)
    assert row["attempt"] == 1 and row["outcome"] == "passed" and row["closed"] == 11_000.0
    assert (e.attempt, e.closed, e.low, e.trades, e.passed, e.failed) == (
        2,
        10_000.0,
        10_000.0,
        0,
        1,
        0,
    )


def test_a_trades_result_uses_the_owners_fee_not_the_sandboxs():
    f_in = {"side": "buy", "size": 10.0, "price": 100.0, "fee": 0.30}
    leg = ma.leg_open(None, f_in, attempt=1)
    pnl = ma.leg_close(leg, {"size": 10.0, "price": 101.0, "fee": 0.303})
    assert pnl == pytest.approx(10.0 - 1000.0 * 0.0001 - 1010.0 * 0.0001)
    assert leg["qty"] == 0
    short = ma.leg_open(None, {"side": "sell", "size": 4.0, "price": 50.0}, attempt=1)
    half = ma.leg_close(short, {"size": 2.0, "price": 49.0})
    assert half == pytest.approx(2.0 - 98.0 * 0.0001 - 0.5 * 200.0 * 0.0001)
    assert short["qty"] == 2.0 and short["cost"] == pytest.approx(100.0)


def test_open_trades_are_valued_where_they_could_be_closed():
    legs = {
        "ETHUSDT": ma.leg_open(None, {"side": "buy", "size": 10.0, "price": 100.0}, 2),
        "SOLUSDT": ma.leg_open(None, {"side": "sell", "size": 5.0, "price": 200.0}, 2),
        "XRPUSDT": ma.leg_open(
            None, {"side": "buy", "size": 1000.0, "price": 1.0}, 1
        ),  # last attempt's
    }
    tops = {"ETHUSDT": (99.0, 99.2), "SOLUSDT": (201.0, 202.0), "XRPUSDT": (0.5, 0.6)}
    # the buy at the bid (-10), the sell at the ask (-10); the earlier attempt's trade is not this one's
    assert ma.unrealized(legs, tops, attempt=2) == pytest.approx(-20.0)
    assert ma.open_notional(legs) == pytest.approx(1000.0 + 1000.0 + 1000.0)


# ---------------------------------------------------------------- the prior day, week, month


def test_prior_extremes_from_daily_bars_are_the_studys():
    d1 = pd.read_csv(REPO / "tests" / "golden" / "tvb50_eth_binance_1d.txt")
    daily = {int(r.t): (float(r.h), float(r.l)) for r in d1.itertuples()}
    last = int(d1["t"].iloc[-1])
    want = daily_levels(d1).set_index("day").loc[last]
    # the runner holds only the last 70 completed days, and asks during the day after them
    recent = {t: v for t, v in daily.items() if t > last - 70 * DAY}
    got = ma.prior_extremes({**recent, last + DAY: (1.0, 1.0)}, last + DAY + 5 * 3_600_000)
    assert got["d"] == daily[last]
    # as the runner asks: during a day that has no bar yet, from completed days only
    live = ma.prior_extremes(recent, last + DAY + 5 * 3_600_000)
    assert live["d"] == daily[last] and all(np.isfinite(v) for pair in live.values() for v in pair)
    week = ma.prior_extremes(recent, last + 3_600_000)
    assert week["d"] == (want["pdh"], want["pdl"])
    assert week["w"] == (want["pwh"], want["pwl"])
    assert week["m"] == (want["pmh"], want["pml"])
    assert all(np.isfinite(v) for pair in week.values() for v in pair)
    assert ma.prior_extremes({}, last) == {}
    states = ma.level_states(week, want["pdh"] * 1.001, 0.3, "up")
    assert states["d"] == "into" and set(states) == {"d", "w", "m"}
    assert ma.level_states({}, 100.0, 0.3, "down") == {
        "d": "unknown",
        "w": "unknown",
        "m": "unknown",
    }


# ---------------------------------------------------------------- the alert


def test_an_alert_the_model_rates_is_traded_at_the_rooms_size(tmp_path):
    calls = []

    async def scenario():
        r = _arm(tmp_path, calls)
        await _ready(r)
        r.on_book(_book("ETHUSDT", 99.9, 100.1))  # between the lines
        assert calls == []
        body = await _open(r, calls, "ETHUSDT", 98.9, 99.0)
        r.on_book(_book("ETHUSDT", 98.0, 98.1))  # the bar's one alert is spent
        await asyncio.sleep(0.01)
        return r, body

    r, body = asyncio.run(scenario())
    assert len([c for c in calls if c[1] == "/v1/orders"]) == 1
    assert body["side"] == "buy" and body["type"] == "market" and body["leverage"] == 1
    assert body["client_order_id"].startswith("tvb51me-")
    assert body["size"] * 99.0 == pytest.approx(1000.0, rel=0.01)  # 2 x the $500 of room
    touch = _log(tmp_path, EDGE, "touch")[0]
    assert touch["why"] is None and touch["forecast"] == 0.2 and touch["stake"] == 1000.0
    assert touch["attempt"] == 1 and touch["balance"] == 10_000.0 and touch["room"] == 500.0
    assert len(touch["inputs"]) == len(sm.NAMES)
    assert r.legs["ETHUSDT"]["qty"] == body["size"]


def test_an_alert_the_model_does_not_rate_is_logged_and_not_traded(tmp_path):
    calls = []
    model = FixedModel({"ETHUSDT": sm.COST, "SOLUSDT": -0.1})  # at the cost is not above it

    async def scenario():
        r = _arm(tmp_path, calls, model=model)
        await _ready(r)
        r.on_book(_book("ETHUSDT", 98.9, 99.0))
        r.on_book(_book("SOLUSDT", 101.1, 101.2))
        await asyncio.sleep(0.01)
        return r

    r = asyncio.run(scenario())
    assert calls == []
    rows = _log(tmp_path, EDGE, "touch")
    assert [x["why"] for x in rows] == ["forecast under the cost"] * 2
    assert [x["side"] for x in rows] == ["buy", "sell"] and rows[1]["forecast"] == -0.1
    assert all(r.watch_until[s] > sb.now_ms() for s in ("ETHUSDT", "SOLUSDT"))  # its book is kept


def test_the_cap_on_open_trades_skips_the_next_alert_and_counts_it(tmp_path):
    calls = []

    async def scenario():
        r = _arm(tmp_path, calls)
        await _ready(r)
        for s in ("ETHUSDT", "SOLUSDT", "XRPUSDT"):
            await _open(r, calls, s, 98.9, 99.0)
        r.on_book(_book("ADAUSDT", 98.9, 99.0))
        await asyncio.sleep(0.01)
        return r

    r = asyncio.run(scenario())
    assert len([c for c in calls if c[1] == "/v1/orders"]) == 3
    assert _log(tmp_path, EDGE, "touch")[-1]["why"] == "3 trades open"
    assert r.eval.trades == 3


def test_the_alerts_other_coins_made_this_bar_reach_the_model(tmp_path):
    calls, model = [], FixedModel(default=-1.0)

    async def scenario():
        r = _arm(tmp_path, calls, model=model)
        await _ready(r)
        r.tape.add(r.k, "SOLUSDT", "down", r.k)  # an earlier minute of this bar (the hub's tape)
        r.tape.add(r.k, "XRPUSDT", "up", r.k)
        r.on_book({**_book("ETHUSDT", 98.9, 99.0), "time": r.k + 5 * 60_000})

    asyncio.run(scenario())
    symbol, way, counts, levels = model.last
    assert (symbol, way) == ("ETHUSDT", "down")
    assert counts == {"earlier_in_bar": 1, "hour_same": 1, "hour_opp": 1, "repeat": False}
    assert levels == {"d": "unknown", "w": "unknown", "m": "unknown"}


def test_a_closed_trade_moves_the_balance_and_the_next_size(tmp_path):
    calls = []

    async def scenario():
        r = _arm(tmp_path, calls)
        await _ready(r)
        body = await _open(r, calls, "ETHUSDT", 98.9, 99.0)
        close = _fill(
            "ETHUSDT", "tvb51mex0-1-" + body["client_order_id"], "sell", body["size"], 99.99, True
        )
        r.on_account_frame(close)
        r.on_account_frame(close)  # the same fill replayed after a reconnect is counted once
        r.on_account_frame(
            _frame("position", event="closed", position={"market_id": "binance|ETHUSDT"})
        )
        return r, body

    r, body = asyncio.run(scenario())
    size = body["size"]
    want = (99.99 - 99.0) * size - (99.0 + 99.99) * size * 0.0001
    assert r.eval.closed == pytest.approx(10_000.0 + want)
    assert r.legs == {} and "ETHUSDT" not in r.held
    assert r.eval.stake(0.0)[0] == pytest.approx(2 * (500.0 + want))
    closed = _log(tmp_path, EDGE, "trade_closed")
    assert len(closed) == 1 and closed[0]["counted"] and closed[0]["sandbox_fee"] > 0
    saved = json.loads((tmp_path / EDGE.name / "state.json").read_text(encoding="utf-8"))
    assert saved["eval"]["closed"] == pytest.approx(r.eval.closed) and saved["legs"] == {}


def test_touching_the_floor_fails_the_attempt_closes_everything_and_starts_again(
    tmp_path, monkeypatch
):
    calls, closes = [], []

    async def scenario():
        r = _arm(tmp_path, calls, spec=FULL)

        async def close_now(s, cid):
            closes.append(s)

        monkeypatch.setattr(r, "close_now", close_now)
        await _ready(r)
        bodies = {
            s: await _open(r, calls, s, 98.9, 99.0) for s in ("ETHUSDT", "SOLUSDT", "XRPUSDT")
        }
        # three $2,000 trades, each 8% under water at the bid: about -$480, not yet the floor
        for s in bodies:
            r.on_book(_book(s, 91.1, 91.2))
        assert r.eval.attempt == 1 and r.eval.low < 9_530.0
        r.on_book(_book("ETHUSDT", 89.0, 89.1))  # and one more leg down: through $9,500
        await asyncio.sleep(0.01)
        after_fail = (r.eval.attempt, r.eval.closed, r.eval.failed)
        # the old attempt's trades close at a loss: the new attempt's balance does not move
        for s, b in bodies.items():
            r.on_account_frame(
                _fill(s, "tvb51mfx0-1-" + b["client_order_id"], "sell", b["size"], 90.0, True)
            )
            r.on_account_frame(
                _frame("position", event="closed", position={"market_id": f"binance|{s}"})
            )
        return r, after_fail

    r, after_fail = asyncio.run(scenario())
    assert after_fail == (2, 10_000.0, 1)
    assert sorted(closes) == ["ETHUSDT", "SOLUSDT", "XRPUSDT"]
    assert r.eval.closed == 10_000.0 and r.legs == {}
    row = _log(tmp_path, FULL, "attempt")[0]
    assert row["outcome"] == "failed" and row["equity"] <= 9_500.0 and row["trades"] == 3
    assert [x["counted"] for x in _log(tmp_path, FULL, "trade_closed")] == [False] * 3


def test_the_first_trade_after_a_failed_account_gets_its_timed_close(tmp_path):
    """fail_attempt puts its own closing task in `closers` and nothing takes it out when it is done, so
    on_entry_fill thought the coin's next trade already had a timed close. Found 2026-12-23 (TVB-59),
    fixed in the shared file on the owner's ruling of the same day (TVB-60)."""
    calls = []

    async def scenario():
        r = _arm(tmp_path, calls, spec=FULL)
        await _ready(r)

        async def close_now(s, cid):  # the failed account's close goes through at once
            for book in (r.positions, r.held, r.legs):
                book.pop(s, None)

        r.close_now = close_now
        await _open(r, calls, "ETHUSDT", 98.9, 99.0)
        r.fail_attempt()
        await asyncio.sleep(0.05)
        r.fired.clear()
        r.pending.clear()
        await _open(r, calls, "ETHUSDT", 98.9, 99.0)
        waiting = r.closers["ETHUSDT"]
        got = "ETHUSDT" in r.held, waiting.done()
        waiting.cancel()
        return got

    held, already_finished = asyncio.run(scenario())
    assert held
    assert not already_finished


def test_a_trade_due_with_no_price_yet_waits_for_one_and_is_not_given_up(tmp_path, monkeypatch):
    """After a restart a trade can be due before the price feed has sent the coin's first book. Each
    second without a price used to count as one of the four tries: after four seconds the trade was left
    open "to close by hand". Found by the Codex review, fixed 2026-12-23 (TVB-60)."""
    calls, naps = [], []

    async def scenario():
        r = _arm(tmp_path, calls, spec=FULL)
        await _ready(r)
        body = await _open(r, calls, "ETHUSDT", 98.9, 99.0)
        r.closers.pop("ETHUSDT").cancel()  # the ten-minute wait is not the question here
        del r.top["ETHUSDT"]  # as after a restart: the position is known, the price is not
        real = asyncio.sleep

        async def nap(seconds):
            naps.append(seconds)
            if len(naps) == 30:  # half a minute on, the first book arrives
                r.top["ETHUSDT"] = (99.4, 99.5)
            if seconds == 0.5:  # the wait for the position's closed event
                position = {"market_id": "binance|ETHUSDT"}
                r.on_account_frame(_frame("position", event="closed", position=position))
            await real(0)

        monkeypatch.setattr(sb.asyncio, "sleep", nap)
        await r.close_now("ETHUSDT", body["client_order_id"])
        return r

    r = asyncio.run(scenario())
    closes = [c for c in calls if c[1].endswith("/close")]
    assert len(closes) == 1 and closes[0][2]["expected_price"] == 99.45
    assert naps[:30] == [1.0] * 30 and "ETHUSDT" not in r.held
    assert _log(tmp_path, FULL, "close")[0]["attempt"] == 0
    assert _log(tmp_path, FULL, "close_failed") == []


def test_reaching_the_target_on_closed_trades_passes_and_starts_again(tmp_path):
    calls = []

    async def scenario():
        r = _arm(tmp_path, calls)
        await _ready(r)
        r.eval.closed = 10_995.0
        body = await _open(r, calls, "ETHUSDT", 98.9, 99.0)
        close = _fill(
            "ETHUSDT", "tvb51mex0-1-" + body["client_order_id"], "sell", body["size"], 99.5, True
        )
        r.on_account_frame(close)
        return r

    r = asyncio.run(scenario())
    assert (r.eval.attempt, r.eval.passed, r.eval.closed) == (2, 1, 10_000.0)
    assert _log(tmp_path, EDGE, "attempt")[0]["outcome"] == "passed"


def test_the_account_book_survives_a_restart(tmp_path):
    calls = []

    async def scenario():
        r = _arm(tmp_path, calls)
        await _ready(r)
        await _open(r, calls, "ETHUSDT", 98.9, 99.0)
        r.eval.settle(-40.0)
        r.save_state()
        return r

    r = asyncio.run(scenario())
    again = ma.ModelArm("fp_test_placeholder", EDGE, sb.now_ms() + DAY, FixedModel(), tmp_path)
    again.load_state()
    assert again.eval.closed == 9_960.0 and again.eval.trades == 1
    assert again.legs == r.legs and again.seen == r.seen and "ETHUSDT" in again.held
    again.reload_tape()
    assert "ETHUSDT" in again.tape.fired[(r.k, "down")]


def test_watching_sends_nothing(tmp_path):
    calls = []

    async def scenario():
        r = _arm(tmp_path, calls)
        r.dry = True
        r.ready.set()
        r.on_book(_book("ETHUSDT", 98.9, 99.0))
        await asyncio.sleep(0.01)
        return r

    r = asyncio.run(scenario())
    assert calls == [] and r.pending == set() and r.eval.trades == 0
    assert _log(tmp_path, EDGE, "touch")[0]["stake"] == 1000.0


def test_the_hub_keeps_daily_bars_apart_from_the_15m_bars(tmp_path):
    arm_a = ma.ModelArm("fp_test_placeholder", EDGE, 0, FixedModel(), tmp_path)
    arm_b = ma.ModelArm("fp_test_placeholder", FULL, 0, FixedModel(), tmp_path)
    hub = ma.ModelHub("fp_test_placeholder", [arm_a, arm_b], 0, tmp_path)
    assert len(hub.symbols) == 34 and arm_a.tape is arm_b.tape and arm_a.daily is hub.daily
    # MFP: at most 32 symbols a subscription, and 32 coins' bars and books a connection
    per_connection = [hub.subscriptions(), *(f.subscriptions() for f in hub.feeders)]
    assert len(per_connection) == 2 and len(hub.feeds()) == 2
    for channel in ("candles", "books", "ticks"):
        named = [
            [s for c, p in subs if c == channel for s in p["symbols"]] for subs in per_connection
        ]
        assert all(0 < len(x) <= 32 for x in named)
        assert sorted(named[0] + named[1]) == sorted(hub.symbols)
    feeder = hub.feeders[0]
    feeder.on_book({"symbol": feeder.symbols[0], "bids": [{"px": "1"}], "asks": [{"px": "1.1"}]})
    assert arm_a.top[feeder.symbols[0]] == (1.0, 1.1) and feeder.done is hub.done
    day = sb.now_ms() - sb.now_ms() % DAY - DAY
    bar = {"symbol": "ETHUSDT", "open": 1, "high": 3, "low": 0.5, "close": 2}
    hub.take_candle({**bar, "interval": "1d", "openTime": day, "closeTime": day + DAY - 1})
    hub.take_candle(
        {**bar, "interval": "1d", "openTime": day + DAY, "closeTime": day + 2 * DAY - 1}
    )
    hub.take_candle({**bar, "interval": "15m", "openTime": day, "closeTime": day + BAR - 1})
    assert hub.daily["ETHUSDT"] == {day: (3.0, 0.5)}  # today's unfinished day is not a level
    assert arm_b.closed["ETHUSDT"] == {day: (1.0, 3.0, 0.5, 2.0)}


def test_the_two_arms_do_not_share_an_account_or_a_tag_with_anything_running():
    from analysis.momentum import spike_fade_arms as arms

    taken = {a.account for a in arms.ARMS} | {sb.ACCOUNT_NAME, "API Sandbox 1"}
    tags = {a.prefix for a in arms.ARMS} | {sb.PREFIX}
    assert len({s.account for s in ma.SPECS}) == len(ma.SPECS)
    assert not taken & {s.account for s in ma.SPECS}
    for s in ma.SPECS:
        assert not any(s.prefix.startswith(t) or t.startswith(s.prefix) for t in tags)
    assert not EDGE.prefix.startswith(FULL.prefix) and not FULL.prefix.startswith(EDGE.prefix)


# ---------------------------------------------------------------- the report


def test_the_report_gives_every_alert_a_paper_result_and_reads_the_accounts(tmp_path):
    from analysis.momentum import spike_fade_model_arm_report as rep

    t0 = 1_797_800_400_000
    folder = tmp_path / EDGE.name
    folder.mkdir(parents=True)
    touch = {"kind": "touch", "k": t0, "attempt": 1, "balance": 10_000.0, "room": 500.0}
    rows = [
        # a buy the model rated and the arm traded: in at the ask 100, the bid is 100.52 at 10 minutes
        {
            **touch,
            "ts": t0 + 5,
            "t": t0,
            "s": "ETHUSDT",
            "side": "buy",
            "b": "99.9",
            "a": "100",
            "why": None,
            "forecast": 0.2,
            "stake": 1000.0,
        },
        # a sell it did not rate: in at the bid 50, the ask is 50.2 at 10 minutes (the fade lost)
        {
            **touch,
            "ts": t0 + 9,
            "t": t0,
            "s": "SOLUSDT",
            "side": "sell",
            "b": "50",
            "a": "50.1",
            "why": "forecast under the cost",
            "forecast": -0.1,
            "stake": None,
        },
        # a rated buy the cap kept out, whose book went quiet before the 10-minute mark: unread
        {
            **touch,
            "ts": t0 + 9,
            "t": t0,
            "s": "XRPUSDT",
            "side": "buy",
            "b": "1.9",
            "a": "2",
            "why": "3 trades open",
            "forecast": 0.3,
            "stake": None,
        },
        {
            "kind": "top",
            "ts": t0 + 590_000,
            "t": t0 + 590_000,
            "s": "ETHUSDT",
            "b": "100.52",
            "a": "100.6",
        },
        {
            "kind": "top",
            "ts": t0 + 601_000,
            "t": t0 + 601_000,
            "s": "ETHUSDT",
            "b": "90",
            "a": "91",
        },  # after the mark
        {
            "kind": "top",
            "ts": t0 + 580_000,
            "t": t0 + 580_000,
            "s": "SOLUSDT",
            "b": "50.1",
            "a": "50.2",
        },
        {
            "kind": "top",
            "ts": t0 + 100_000,
            "t": t0 + 100_000,
            "s": "XRPUSDT",
            "b": "2.1",
            "a": "2.2",
        },
        {
            "kind": "trade_closed",
            "ts": t0 + 600_500,
            "s": "ETHUSDT",
            "pnl": 5.0,
            "attempt": 1,
            "counted": True,
            "balance": 10_005.0,
        },
        {
            "kind": "attempt",
            "ts": t0 + 700_000,
            "attempt": 1,
            "outcome": "failed",
            "at_ms": t0 + 700_000,
            "closed": 10_005.0,
            "equity": 9_499.0,
            "low": 9_499.0,
            "trades": 1,
        },
    ]
    (folder / "log-20261220.jsonl").write_text(
        "\n".join(json.dumps(r) for r in rows), encoding="utf-8"
    )
    report = rep.build(tmp_path)
    arm = report["arms"][EDGE.name]
    papers = {t["s"]: t["paper"] for t in arm["touches"]}
    assert papers["ETHUSDT"] == pytest.approx(0.52 - 0.02)
    assert papers["SOLUSDT"] == pytest.approx(-0.4 - 0.02)
    assert papers["XRPUSDT"] is None
    assert arm["skips"] == {"forecast under the cost": 1, "3 trades open": 1}
    a = arm["attempts"][0]
    assert (a["outcome"], a["traded"], a["closed_trades"], a["won"], a["low"]) == (
        "failed",
        1,
        1,
        1,
        9_499.0,
    )
    rated, unrated = report["sorting"]
    assert (rated["alerts"], rated["read"], rated["in_profit"]) == (2, 1, 1)
    assert (unrated["alerts"], unrated["read"], unrated["in_profit"]) == (1, 1, 0)
    text = "\n".join(rep.summary(report))
    assert "attempt 1 FAILED" in text and "1 3 trades open" in text
    assert rep.summary(rep.build(tmp_path / "nothing")) == ["No model arm log yet."]


def test_a_bar_history_request_mfp_puts_off_is_asked_again(tmp_path):
    assert ma.retry_after_s('{"_tag": "RequestFailed", "retryAfterMs": 1500}') == 2.0
    assert ma.retry_after_s('{"_tag": "HistoryFetchFailed"}') is None
    hub = ma.ModelHub("fp_test_placeholder", [], 0, tmp_path)
    asked = []

    async def ask_stream(ws, method, payload=None, timeout=15.0):
        asked.append(payload["symbol"])
        if len(asked) == 1:
            raise RuntimeError('{"_tag": "RequestFailed", "retryAfterMs": 1}')
        day = sb.now_ms() - sb.now_ms() % DAY - DAY
        return [
            {
                "symbol": "ETHUSDT",
                "openTime": day,
                "closeTime": day + DAY - 1,
                "open": "1",
                "high": "3",
                "low": "0.5",
                "close": "2",
                "isFinal": True,
            }
        ]

    hub.ask_stream = ask_stream
    asyncio.run(hub.history(None, "ETHUSDT", "1d", 3))
    assert asked == ["ETHUSDT", "ETHUSDT"] and list(hub.daily["ETHUSDT"].values()) == [(3.0, 0.5)]


def test_a_trade_that_closed_while_the_program_was_away_is_settled_and_marked(tmp_path):
    calls = []

    async def scenario():
        r = _arm(tmp_path, calls)
        await _ready(r)
        body = await _open(r, calls, "ETHUSDT", 98.9, 99.0)
        await asyncio.sleep(0.3)  # the entry's own wait for its fill ends
        r.top["ETHUSDT"] = (99.5, 99.6)
        # the stream comes back with the position gone and no closing fill
        r.on_account_frame(
            _frame("snapshot", account={"balance": 100000.0}, orders=[], positions=[])
        )
        await r.settle_orphans(wait_s=0)
        return r, body

    r, body = asyncio.run(scenario())
    assert r.legs == {} and "ETHUSDT" not in r.held
    row = _log(tmp_path, EDGE, "trade_closed")[-1]
    assert row["estimated"] and row["counted"]
    want = (99.5 - 99.0) * body["size"] - (99.5 + 99.0) * body["size"] * 0.0001
    assert r.eval.closed == pytest.approx(10_000.0 + want)


def test_a_service_stop_is_handled_as_ctrl_c():
    import signal

    before = signal.getsignal(signal.SIGTERM)
    try:
        ma.stop_like_ctrl_c()
        handler = signal.getsignal(signal.SIGTERM)
        with pytest.raises(KeyboardInterrupt):
            handler(signal.SIGTERM, None)
            for _ in range(1000):  # the interrupt is delivered between two steps of the interpreter
                pass
    finally:
        signal.signal(signal.SIGTERM, before)
