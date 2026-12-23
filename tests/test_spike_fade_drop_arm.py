"""TVB-59 sandbox drop arms, checked without the venue.

As in the TVB-51 tests the venue is a recorder: frames are fed in by hand in the shape MFP's own logged
frames have, and every request an arm would send is captured. Time is a clock the test moves.
"""

import asyncio
import json

import pytest
from websockets.protocol import State

from analysis.momentum import spike_fade_arms as arms
from analysis.momentum import spike_fade_drop_arm as da
from analysis.momentum import spike_fade_model_arm as ma
from analysis.momentum import spike_fade_sandbox as sb
from analysis.momentum.spike_fade_study import BAR, DAY, MIN

PLAIN, SWITCH = da.SPECS
KEY = "fp_test_placeholder"
COINS = ("ETHUSDT", "SOLUSDT", "XRPUSDT", "ADAUSDT", "DOGEUSDT")
T0 = 1_798_000_200_000 - 1_798_000_200_000 % BAR  # a bar's open


class Clock:
    def __init__(self, ms):
        self.ms = ms

    def __call__(self):
        return self.ms


class Socket:
    def __init__(self):
        self.state = State.OPEN


@pytest.fixture
def clock(monkeypatch):
    c = Clock(T0 + 1_000)
    for module in (sb, arms, ma, da):
        monkeypatch.setattr(module, "now_ms", c)
    return c


@pytest.fixture
def quick(monkeypatch):
    """No waiting between the tries of a close."""
    monkeypatch.setattr(da, "close_wait", lambda n: 0.0)
    monkeypatch.setattr(da, "CLOSED_WAIT_S", 0.5)
    monkeypatch.setattr(da, "DUE_STEP_S", 0.01)


def _build(tmp_path, clock, answers=None):
    """Both arms on their hub, ready, with lines at 99 on every coin and a recorder for a venue."""
    hub, both = da.build(KEY, None, clock(), tmp_path)
    hub.ws_market = Socket()
    for f in hub.feeders:
        f.ws_market = Socket()
    for r in both:
        r.calls, r.account_id = [], f"acct-{r.arm.name}"
        for s in COINS:
            m = {"market_id": f"binance|{s}", "size_step": 0.001, "min_size": 0.001}
            r.markets[s], r.symbol_of[m["market_id"]] = {**m, "min_notional": 10}, s
        _bar(r, clock)

        async def send(method, path, body=None, idem=None, tries=3, r=r):
            body = body() if callable(body) else body
            r.calls.append((method, path, body, idem))
            if answers is not None:
                got = answers(r, method, path, body)
                if got is not None:
                    return got
            return 201, {"data": {"id": f"o{len(r.calls)}", "status": "pending"}}

        r.send = send
        r.on_account_frame(_frame(r, "snapshot", account={"balance": 1e5}, orders=[], positions=[]))
        r.ready.set()
    return hub, both


def _bar(r, clock):
    r.k = clock() - clock() % BAR
    for s in COINS:
        r.lines[s] = {"prev_c": 100.0, "th": 1.0, "ntr": 0.3, "up_line": 101.0, "dn_line": 99.0}


def _book(s, mid, wide=0.02):
    return {
        "symbol": s,
        "bids": [{"px": str(mid - wide / 2)}],
        "asks": [{"px": str(mid + wide / 2)}],
        "time": sb.now_ms(),
    }


def _frame(r, kind, **fields):
    return {"type": kind, "seq": 1, "time": sb.now_ms(), "account_id": r.account_id, **fields}


def _filled(r, s, price, cid=None):
    """MFP's position and fill frames for the arm's last order on this coin."""
    body = [c[2] for c in r.calls if c[1] == "/v1/orders" and s in c[2]["client_order_id"]][-1]
    cid = body["client_order_id"]
    n = len([c for c in r.calls if c[1] == "/v1/orders"])
    pos = {"id": f"p{n}-{s}", "market_id": f"binance|{s}", "side": "long", "size": body["size"]}
    r.on_account_frame(_frame(r, "position", event="opened", position=pos))
    r.on_account_frame(_fill_frame(r, s, cid, "buy", body["size"], price))
    return body


def _fill_frame(r, s, cid, side, size, price, reduce_only=False, fid=None):
    fill = {
        "id": fid or f"f-{cid}",
        "client_order_id": cid,
        "market_id": f"binance|{s}",
        "side": side,
        "size": size,
        "price": price,
        "fee": size * price * 0.0003,
        "reduce_only": reduce_only,
        "time": sb.now_ms(),
    }
    return _frame(r, "fill", fill=fill)


def _gone(r, s, body, price):
    """MFP's closing fill and the position's closed event."""
    cid = f"{r.prefix}x0-1-{body['client_order_id']}"
    r.on_account_frame(_fill_frame(r, s, cid, "sell", body["size"], price, True))
    p = {"market_id": f"binance|{s}"}
    r.on_account_frame(_frame(r, "position", event="closed", position=p))


def _fills_at(price, more=None):
    """A venue that answers every buy as filled at once, as MFP has answered every one so far."""

    def answers(r, method, path, body):
        if path == "/v1/orders":
            cid = body["client_order_id"]
            order = {"id": f"ord-{cid}", "client_order_id": cid, "status": "filled"}
            order |= {"size": body["size"], "fill_price": price, "settled_at": sb.now_ms()}
            return 201, {"data": order}
        return more(r, method, path, body) if more else None

    return answers


def _no_answer(more=None):
    """A venue whose answer to a buy never arrives."""

    def answers(r, method, path, body):
        if path == "/v1/orders":
            return 0, {"error": {"code": "no_answer"}}
        return more(r, method, path, body) if more else None

    return answers


def _snapshot(r, positions=()):
    r.on_account_frame(
        _frame(r, "snapshot", account={"balance": 1e5}, orders=[], positions=list(positions))
    )


def _log(r, kind):
    rows = []
    for f in sorted(r.out.glob("log-*.jsonl")):
        rows += [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines()]
    return [x for x in rows if x["kind"] == kind]


def _orders(r):
    return [c for c in r.calls if c[1] == "/v1/orders"]


async def _beat():
    for _ in range(5):
        await asyncio.sleep(0)


# ---------------------------------------------------------------- the rules


def test_the_two_arms_are_the_same_but_for_the_switch():
    from dataclasses import asdict

    a, b = asdict(PLAIN), asdict(SWITCH)
    assert {k for k in a if a[k] != b[k]} == {"name", "account", "prefix", "switch"}
    assert (a["mult"], a["max_open"], a["switch"], b["switch"]) == (2.0, 3, False, True)
    assert (PLAIN.account, SWITCH.account) == ("API Sandbox 8", "API Sandbox 9")
    others = {x.account for x in arms.ARMS} | {x.account for x in ma.SPECS} | {sb.ACCOUNT_NAME}
    assert not others & {PLAIN.account, SWITCH.account}
    tags = [x.prefix for x in arms.ARMS] + [x.prefix for x in ma.SPECS] + [sb.PREFIX]
    tags += [PLAIN.prefix, SWITCH.prefix]
    assert not any(x != y and x.startswith(y) for x in tags for y in tags)
    assert len(set(tags)) == len(tags)


def test_a_reading_is_middle_to_middle_less_the_cost_and_trips_at_three():
    assert da.reading(100.0, 101.0) == pytest.approx(0.955)
    assert da.is_bad(da.reading(100.0, 97.045))  # exactly -3.00 after the cost
    assert not da.is_bad(da.reading(100.0, 97.046))


def test_every_drop_is_bought_at_the_rooms_size_and_rises_are_ignored(tmp_path, clock):
    async def scenario():
        hub, both = _build(tmp_path, clock)
        hub.on_book(_book("ETHUSDT", 100.0))
        hub.on_book(_book("SOLUSDT", 101.5))  # through the upper line
        await _beat()
        assert all(r.calls == [] for r in both)
        hub.on_book(_book("ETHUSDT", 98.95))
        hub.on_book(_book("ETHUSDT", 98.0))  # the bar's one alert is spent
        await _beat()
        return both

    for r in asyncio.run(scenario()):
        ((method, path, body, idem),) = r.calls
        assert (method, path) == ("POST", "/v1/orders") and idem == body["client_order_id"]
        assert body["side"] == "buy" and body["type"] == "market" and body["leverage"] == 1
        assert body["size"] * 99.0 == pytest.approx(1000.0, rel=0.001)  # 2 x the $500 of room
        assert body["client_order_id"] == f"{r.prefix}-{r.k}-ETHUSDT-b"
        (touch,) = _log(r, "touch")
        assert touch["why"] is None and touch["stake"] == 1000.0 and touch["side"] == "buy"
        assert "forecast" not in touch and touch["low_gaps"] == {"d": None, "w": None, "m": None}


def test_every_alert_is_read_whatever_happened_to_it(tmp_path, clock):
    async def scenario():
        hub, (plain, _) = _build(tmp_path, clock)
        for s in COINS[:3]:
            hub.on_book(_book(s, 98.9))
            await _beat()
            _filled(plain, s, 98.91)
        hub.on_book(_book("ADAUSDT", 98.9))  # a fourth: no slot
        assert len(plain.readings) == 4
        clock.ms += 10 * MIN
        plain.lines = {}  # the prices ten minutes on are not new alerts here
        for mid, s in zip((99.4, 98.9, 98.0, 97.0), COINS[:4], strict=True):
            hub.on_book(_book(s, mid))
        plain.take_readings()  # the first bar's four are due
        clock.ms += 5 * MIN  # the next bar, trades still held
        _bar(plain, clock)
        hub.on_book(_book("ETHUSDT", 98.9))
        await _beat()
        assert len(_orders(plain)) == 3
        return plain

    plain = asyncio.run(scenario())
    got = {x["s"]: x for x in _log(plain, "reading")}
    assert [got[s]["why"] for s in COINS[:4]] == [None, None, None, "3 trades open"]
    assert got["ETHUSDT"]["pct"] == pytest.approx((99.4 / 98.9 - 1) * 100 - 0.045, abs=1e-5)
    assert [t["why"] for t in _log(plain, "touch")][-1] == "holds a position"
    assert list(plain.readings) == [f"{plain.k}-ETHUSDT"]


# ---------------------------------------------------------------- the switch


def _crash(hub, clock, s="ADAUSDT", to=95.0):
    """An alert on this coin, then its price ten minutes later."""
    hub.on_book(_book(s, 98.9))
    clock.ms += 10 * MIN
    hub.on_book(_book(s, to))
    for r in hub.arms:
        r.take_readings()


def test_a_skipped_alert_turns_the_switch_on_for_one_account_only(tmp_path, clock):
    async def scenario():
        hub, (plain, switch) = _build(tmp_path, clock)
        for r in (plain, switch):
            r.positions = {s: {"id": s} for s in COINS[:3]}  # the slots are full
        _crash(hub, clock)
        for r in (plain, switch):
            r.positions = {}
        hub.on_book(_book("SOLUSDT", 98.9))
        await _beat()
        assert switch.pause_until == clock.ms + DAY
        return plain, switch

    plain, switch = asyncio.run(scenario())
    assert plain.pause_until == 0 and len(_orders(plain)) == 1 and _orders(switch) == []
    for r in (plain, switch):  # both write the same reading down
        (row,) = _log(r, "reading")
        assert row["why"] == "3 trades open" and row["bad"] and row["pct"] < -3.9
    assert _log(switch, "touch")[-1]["why"] == "loss switch on"
    assert f"{switch.k}-SOLUSDT" in switch.readings  # and it is followed all the same


def test_a_new_bad_reading_starts_the_day_again_and_a_mild_one_does_not(tmp_path, clock):
    async def scenario():
        hub, (_, switch) = _build(tmp_path, clock)
        _crash(hub, clock, "ADAUSDT", 95.0)
        first = switch.pause_until
        clock.ms += 5 * BAR
        _bar(switch, clock)
        _crash(hub, clock, "SOLUSDT", 97.0)  # -1.97%: not a bad one
        assert switch.pause_until == first
        clock.ms += BAR
        _bar(switch, clock)
        _crash(hub, clock, "XRPUSDT", 95.0)
        assert switch.pause_until == clock.ms + DAY > first
        clock.ms = switch.pause_until - 1
        assert switch.blocked("ETHUSDT") == "loss switch on"
        clock.ms += 1
        switch.end_ms = clock.ms + DAY
        assert switch.blocked("ETHUSDT") is None

    asyncio.run(scenario())


def test_the_pause_and_the_waiting_readings_survive_a_restart_and_a_new_account(tmp_path, clock):
    async def scenario():
        hub, (_, switch) = _build(tmp_path, clock)
        _crash(hub, clock)
        hub.on_book(_book("SOLUSDT", 98.9))
        switch.end_attempt("failed", 9_499.0)
        return switch

    old = asyncio.run(scenario())
    assert old.eval.attempt == 2 and old.blocked("ETHUSDT") == "loss switch on"
    again = da.DropArm(KEY, SWITCH, clock() + DAY, tmp_path)
    again.load_state()
    assert again.pause_until == old.pause_until > clock()
    assert again.readings == old.readings and len(again.readings) == 1
    assert again.eval.attempt == 2 and not list(again.out.glob("*.part"))


def test_a_feed_that_is_down_at_ten_minutes_is_read_when_it_is_back(tmp_path, clock):
    async def scenario():
        hub, (_, switch) = _build(tmp_path, clock)
        hub.on_book(_book("ADAUSDT", 98.9))
        clock.ms += 9 * MIN
        hub.on_book(_book("ADAUSDT", 98.8))
        hub.ws_market.state = State.CLOSED
        clock.ms += 2 * MIN
        switch.take_readings()
        assert len(switch.readings) == 1  # the price from before the outage is not used
        hub.ws_market = Socket()
        switch.take_readings()
        assert len(switch.readings) == 1  # back, but this coin has not sent a book yet
        clock.ms += 3 * MIN
        hub.on_book(_book("ADAUSDT", 95.0))
        switch.take_readings()
        return switch

    switch = asyncio.run(scenario())
    (row,) = _log(switch, "reading")
    assert row["late_ms"] == 4 * MIN and row["bad"] and switch.pause_until == clock.ms + DAY


def test_past_five_minutes_there_is_no_reading(tmp_path, clock):
    async def scenario():
        hub, (_, switch) = _build(tmp_path, clock)
        hub.on_book(_book("ADAUSDT", 98.9))
        hub.ws_market.state = State.CLOSED
        clock.ms += 15 * MIN
        switch.take_readings()
        assert len(switch.readings) == 1  # five minutes late is still in time
        clock.ms += 1
        hub.ws_market = Socket()
        hub.on_book(_book("ADAUSDT", 90.0))
        switch.take_readings()
        return switch

    switch = asyncio.run(scenario())
    (row,) = _log(switch, "reading")
    assert row["pct"] is None and switch.pause_until == 0 and switch.readings == {}


def test_a_quiet_coin_on_a_live_feed_is_read_at_its_last_book(tmp_path, clock):
    async def scenario():
        hub, (plain, _) = _build(tmp_path, clock)
        hub.on_book(_book("ADAUSDT", 98.9))
        clock.ms += 10 * MIN
        plain.take_readings()
        return plain

    (row,) = _log(asyncio.run(scenario()), "reading")
    assert row["pct"] == pytest.approx(-0.045) and row["book_age_ms"] == 10 * MIN


def test_each_coin_is_judged_by_its_own_connection(tmp_path, clock):
    hub, _ = _build_sync(tmp_path, clock)
    far = hub.feeders[0].symbols[0]
    assert hub.line_of == {s: hub.feeders[0] for s in hub.feeders[0].symbols}
    hub.on_book(_book("ETHUSDT", 100.0))
    hub.feeders[0].on_book(_book(far, 50.0))
    hub.ws_market.state = State.CLOSED
    assert hub.book_now("ETHUSDT") is None and hub.book_now(far) == pytest.approx((49.99, 50.01))


def _build_sync(tmp_path, clock):
    async def make():
        return _build(tmp_path, clock)

    return asyncio.run(make())


# ---------------------------------------------------------------- the exit


def test_a_refused_close_is_sent_again_until_the_position_is_gone(tmp_path, clock, quick):
    def answers(r, method, path, body):
        if path.endswith("/close"):
            n = len([c for c in r.calls if c[1].endswith("/close")])
            if n < 9:
                return 422, {"error": {"code": "no_liquidity", "rule_id": "x", "details": [n]}}
            _gone(r, "ETHUSDT", r.body, 99.5)
            return 201, {"data": {"status": "pending"}}
        return None

    async def scenario():
        hub, (plain, _) = _build(tmp_path, clock, answers)
        hub.on_book(_book("ETHUSDT", 98.9))
        await _beat()
        plain.body = _filled(plain, "ETHUSDT", 98.91)
        clock.ms += 10 * MIN
        await asyncio.wait_for(plain.closers["ETHUSDT"], 5)  # the trade's own timed close
        return plain

    plain = asyncio.run(scenario())
    closes = [c for c in plain.calls if c[1].endswith("/close")]
    assert len(closes) == 9 and len({c[3] for c in closes}) == 9  # a new key each time
    assert [x["attempt"] for x in _log(plain, "close")] == list(range(9))
    assert _log(plain, "close")[0]["code"] == "no_liquidity"
    assert plain.held == {} and plain.legs == {} and plain.eval.closed > 10_000.0


def test_a_position_mfp_no_longer_knows_is_looked_up_once_and_dropped(tmp_path, clock, quick):
    def answers(r, method, path, body):
        if path.endswith("/close"):
            return 404, {"error": {"code": "position_not_found"}}
        if method == "GET":
            return 200, {"data": []}
        return None

    async def scenario():
        hub, (plain, _) = _build(tmp_path, clock, answers)
        hub.on_book(_book("ETHUSDT", 98.9))
        await _beat()
        _filled(plain, "ETHUSDT", 98.91)
        clock.ms += 10 * MIN
        await asyncio.wait_for(plain.closers["ETHUSDT"], 5)  # the trade's own timed close
        return plain

    plain = asyncio.run(scenario())
    assert plain.held == {} and plain.positions == {}
    assert len([c for c in plain.calls if c[0] == "GET"]) == 1


def test_a_close_mfp_filled_is_booked_from_its_answer_when_the_stream_is_silent(
    tmp_path, clock, quick
):
    def answers(r, method, path, body):
        if path.endswith("/close"):
            return 201, {"data": {"status": "filled", "fill_price": 99.9, "fee": 0.3}}
        return None

    async def scenario():
        hub, (plain, _) = _build(tmp_path, clock, answers)
        hub.on_book(_book("ETHUSDT", 98.9))
        await _beat()
        plain.body = _filled(plain, "ETHUSDT", 98.91)
        clock.ms += 10 * MIN
        await asyncio.wait_for(plain.closers["ETHUSDT"], 5)
        made = plain.eval.closed
        _gone(plain, "ETHUSDT", plain.body, 99.9)  # the late event must not count it twice
        assert plain.eval.closed == made
        return plain

    plain = asyncio.run(scenario())
    size = plain.body["size"]
    want = (99.9 - 98.91) * size - (99.9 + 98.91) * size * 0.0001
    assert plain.eval.closed == pytest.approx(10_000 + want) and plain.held == plain.legs == {}
    assert len(_log(plain, "close")) == 1 and _log(plain, "trade_closed")[0]["from_answer"]


def test_a_close_never_waits_for_a_price(tmp_path, clock, quick):
    async def scenario():
        hub, (plain, _) = _build(tmp_path, clock)
        hub.on_book(_book("ETHUSDT", 98.9))
        await _beat()
        _filled(plain, "ETHUSDT", 98.91)
        plain.top.clear()  # a restart with the price feed down
        return plain.price_for("ETHUSDT"), plain.price_for("SOLUSDT")

    assert asyncio.run(scenario()) == (98.91, None)


def test_positions_are_read_sparingly(tmp_path, clock, monkeypatch):
    t = [0.0]
    monkeypatch.setattr(da.time, "monotonic", lambda: t[0])

    async def scenario():
        _, (plain, _) = _build(
            tmp_path, clock, lambda r, m, p, b: (429, {}) if m == "GET" else None
        )
        plain.held["ETHUSDT"] = {"cid": "x", "fill_time": 0, "due": 0}
        for minute in range(60):
            t[0] = minute * 60.0
            await plain.look()
        return plain

    plain = asyncio.run(scenario())
    assert len([c for c in plain.calls if c[0] == "GET"]) == 5  # at 0, 5, 20, 35 and 50 minutes
    assert "ETHUSDT" in plain.held  # an unanswered read is not "flat"


def test_a_service_stop_closes_from_the_state_file_and_keeps_trying(
    tmp_path, clock, quick, monkeypatch
):
    sent = []

    async def scenario():
        hub, (plain, _) = _build(tmp_path, clock)
        hub.on_book(_book("ETHUSDT", 98.9))
        await _beat()
        _filled(plain, "ETHUSDT", 98.91)

        async def send(self, method, path, body=None, idem=None, tries=3):
            sent.append((method, path, body["expected_price"], idem))
            if len(sent) < 3:
                return 503, {}
            return 201, {"data": {"status": "filled", "fill_price": 98.0}}

        monkeypatch.setattr(da.DropArm, "send", send)
        await da.stop_arm(KEY, PLAIN, tmp_path)

    asyncio.run(scenario())
    assert [x[0] for x in sent] == ["POST"] * 3 and len({x[3] for x in sent}) == 3
    assert sent[0][1] == "/v1/positions/p1-ETHUSDT/close" and sent[0][2] == 98.91
    again = da.DropArm(KEY, PLAIN, 0, tmp_path)
    again.load_state()
    assert again.held == again.legs == again.ids == {} and again.eval.closed < 10_000.0


def test_an_arm_stands_down_when_mfp_ends_its_account(tmp_path, clock, quick):
    def answers(r, method, path, body):
        if path.endswith("/close"):
            return 201, {"data": {"status": "filled", "fill_price": 98.0}}
        return None

    async def scenario():
        hub, (plain, switch) = _build(tmp_path, clock, answers)
        hub.on_book(_book("ETHUSDT", 98.9))
        await _beat()
        _filled(plain, "ETHUSDT", 98.91)
        ended = {"balance": 96_000.0, "status": "failed"}
        plain.on_account_frame(_frame(plain, "account", account=ended))
        assert "has ended" in plain.failure and not switch.done.is_set()
        await asyncio.wait_for(hub.watch(plain), 5)
        return plain

    plain = asyncio.run(scenario())
    assert plain.held == {} and _log(plain, "stand_down")[0] | {"ts": 0} == {
        "ts": 0,
        "kind": "stand_down",
        "closed": 1,
        "left": [],
    }


def test_a_failed_arm_keeps_closing_and_leaves_a_foreign_position_alone(
    tmp_path, clock, quick, monkeypatch
):
    """The snapshot that fails the arm names no position of ours; the held trade's id is still known. An
    order on its way at that moment is waited for, found by one read, and closed too."""
    monkeypatch.setattr(da, "STOP_S", 0.0)  # one try a round
    monkeypatch.setattr(da, "AGAIN_S", 0.01)
    monkeypatch.setattr(da, "MIND_S", 0.01)
    monkeypatch.setattr(da, "ASK_GAPS_S", (0.0, 0.0, 0.0))
    closed, tries = [], []

    def answers(r, method, path, body):
        if method == "GET":
            rows = [("p1-ETHUSDT", "ETHUSDT"), ("p9", "SOLUSDT"), ("foreign", "ADAUSDT")]
            data = [{"id": i, "market_id": f"binance|{s}"} for i, s in rows if i not in closed]
            return 200, {"data": data}
        if path.endswith("/close"):
            tries.append(path)
            if len(tries) < 6:
                return 422, {"error": {"code": "order_pending"}}
            closed.append(path.split("/")[3])
            return 201, {"data": {"status": "filled", "fill_price": 98.0}}
        return None

    async def scenario():
        hub, (plain, _) = _build(tmp_path, clock, answers)
        hub.on_book(_book("ETHUSDT", 98.9))
        await _beat()
        _filled(plain, "ETHUSDT", 98.91)
        plain.pending = {"SOLUSDT"}
        foreign = [{"id": "z", "client_order_id": "someone-else", "symbol": "ADA"}]
        with pytest.raises(sb.Fatal):
            plain.on_account_frame(
                _frame(plain, "snapshot", account={}, orders=foreign, positions=[])
            )
        assert plain.positions == {}
        plain.fail("an order this runner did not create")
        ending = asyncio.create_task(hub.watch(plain))
        await asyncio.sleep(0.05)
        assert tries == []  # still waiting for the answer to the order on its way
        plain.unseen["SOLUSDT"] = {"t": clock.ms, "cid": "x"}  # it comes, and says nothing sure
        plain.pending = set()
        await asyncio.wait_for(ending, 5)
        return plain

    plain = asyncio.run(scenario())
    assert sorted(closed) == ["p1-ETHUSDT", "p9"] and not any("foreign" in p for p in tries)
    assert _log(plain, "stand_down")[-1]["left"] == []


def test_a_buy_of_unknown_fate_keeps_its_slot_until_there_is_proof(tmp_path, clock):
    async def scenario():
        hub, (plain, _) = _build(tmp_path, clock)  # this venue answers "pending" and no more
        for s in ("ETHUSDT", "SOLUSDT", "XRPUSDT"):
            hub.on_book(_book(s, 98.9))
        await _beat()
        assert plain.pending == set() and len(plain.unseen) == 3
        assert plain.blocked("ADAUSDT") == "3 trades open"
        assert plain.blocked("ETHUSDT") == "holds a position"
        ended = {"market_id": "binance|SOLUSDT"}
        ended["client_order_id"] = f"{plain.prefix}-{plain.k}-SOLUSDT-b"
        plain.on_account_frame(_frame(plain, "order", event="rejected", order=ended))
        assert plain.blocked("ADAUSDT") is None  # MFP ended it: no trade
        _filled(plain, "ETHUSDT", 98.91)
        assert set(plain.unseen) == {"XRPUSDT"} and "ETHUSDT" in plain.held
        clock.ms += da.UNSEEN_MS - 1
        assert plain.blocked("XRPUSDT") == "holds a position"
        clock.ms += 1  # ninety seconds of a stream that was up all the while and never showed it
        assert plain.blocked("XRPUSDT") is None and plain.unseen == {}
        return plain

    plain = asyncio.run(scenario())
    assert [x["why"] for x in _log(plain, "slot_freed")] == ["never on the stream"]


def test_a_refused_entry_frees_its_slot_at_once(tmp_path, clock):
    async def scenario():
        hub, (plain, _) = _build(tmp_path, clock, lambda r, m, p, b: (422, {"error": {}}))
        hub.on_book(_book("ETHUSDT", 98.9))
        await _beat()
        return plain

    plain = asyncio.run(scenario())
    assert plain.unseen == {} and plain.pending == set() and plain.held == {}


def test_a_trade_found_after_a_crash_is_booked_closed_and_counted_once(tmp_path, clock, quick):
    def answers(r, method, path, body):
        if path.startswith("/v1/fills"):
            row = {"id": "ord7", "client_order_id": f"{r.prefix}-1-ETHUSDT-b", "side": "buy"}
            row |= {"market_id": "binance|ETHUSDT", "size": 10.0, "fill_price": 99.0}
            return 200, {"data": [{**row, "reduce_only": False, "settled_at": clock.ms - 11 * MIN}]}
        if path.endswith("/close"):
            return 201, {"data": {"status": "filled", "fill_price": 98.0}}
        return None

    async def scenario():
        _, (plain, _) = _build(tmp_path, clock, answers)
        plain.top.clear()  # no book since the start
        p = {"id": "p7", "market_id": "binance|ETHUSDT", "side": "long", "entry_price": 99.0}
        plain.on_account_frame(
            _frame(plain, "snapshot", account={"balance": 1e5}, orders=[], positions=[p])
        )
        assert plain.price_for("ETHUSDT") == 99.0  # no book and no record of the trade yet
        await _beat()
        assert plain.legs["ETHUSDT"]["qty"] == 10.0
        late = _fill_frame(plain, "ETHUSDT", f"{plain.prefix}-1-ETHUSDT-b", "buy", 10.0, 99.0)
        late["fill"]["id"], late["replay"] = "ord7", True
        plain.on_account_frame(late)
        assert plain.legs["ETHUSDT"]["qty"] == 10.0
        await asyncio.wait_for(plain.closers["ETHUSDT"], 5)
        return plain

    plain = asyncio.run(scenario())
    assert plain.eval.closed == pytest.approx(10_000 - 10 - 1970 * 0.0001) and plain.held == {}


def test_the_broken_program_stop_comes_before_mfps_own_limits(tmp_path, clock):
    async def scenario():
        _, (plain, _) = _build(tmp_path, clock)
        plain.on_account_frame(_frame(plain, "account", account={"balance": 97_000.01}))
        assert plain.blocked("ETHUSDT") is None
        plain.on_account_frame(_frame(plain, "account", account={"balance": 97_000.0}))
        return plain.blocked("ETHUSDT")  # at $3,000 down, not a cent past it

    assert asyncio.run(scenario()) == "loss limit"


def test_the_broken_program_stop_is_known_from_the_first_frame_after_a_restart(tmp_path, clock):
    async def scenario():
        _, (plain, _) = _build(tmp_path, clock)
        low = _frame(plain, "snapshot", account={"balance": 96_999.0}, orders=[], positions=[])
        plain.on_account_frame(low)
        return plain.blocked("ETHUSDT")

    assert asyncio.run(scenario()) == "loss limit"


def test_the_wait_between_tries_grows_to_half_a_minute():
    assert [da.close_wait(n) for n in range(9)] == [2, 2, 4, 4, 8, 8, 16, 16, 30]
    assert da.close_wait(10_000) == 30


def test_a_failed_account_closes_everything_and_the_next_trade_still_gets_its_timed_close(
    tmp_path, clock, quick
):
    """In the model arms' code the closing of a failed account left its finished task in the way, and the
    next trade on the same coin was opened with no timed close."""

    def answers(r, method, path, body):
        if path.endswith("/close"):
            _gone(r, "ETHUSDT", r.body, 80.0)
            return 201, {"data": {"status": "pending"}}
        return None

    async def scenario():
        hub, (plain, _) = _build(tmp_path, clock, answers)
        plain.eval.closed = 9_510.0
        plain.eval.mult = 100.0
        hub.on_book(_book("ETHUSDT", 98.9))
        await _beat()
        plain.body = _filled(plain, "ETHUSDT", 98.91)
        plain.lines.pop("ETHUSDT")  # the floor is watched also when the coin has no line
        hub.on_book(_book("ETHUSDT", 90.0))
        assert plain.eval.attempt == 2 and plain.eval.failed == 1
        await asyncio.sleep(0.05)
        assert plain.held == {} and plain.eval.closed == 10_000.0
        clock.ms += BAR
        plain.eval.mult = 2.0
        _bar(plain, clock)
        hub.on_book(_book("ETHUSDT", 98.9))
        await _beat()
        plain.body = _filled(plain, "ETHUSDT", 98.91)
        assert not plain.closers["ETHUSDT"].done()
        plain.held["ETHUSDT"]["due"] = clock.ms  # its ten minutes are up
        await asyncio.sleep(0.05)
        return plain

    plain = asyncio.run(scenario())
    assert plain.held == {} and len(_log(plain, "close")) == 2


def test_an_order_on_its_way_when_the_account_fails_is_closed_on_arrival_and_not_counted(
    tmp_path, clock, quick
):
    async def scenario():
        hub, (plain, _) = _build(tmp_path, clock)
        hub.on_book(_book("ETHUSDT", 98.9))
        await _beat()
        plain.end_attempt("failed", 9_500.0)
        body = _filled(plain, "ETHUSDT", 98.91)
        assert plain.held["ETHUSDT"]["due"] == clock.ms
        assert plain.legs["ETHUSDT"]["attempt"] == 1
        _gone(plain, "ETHUSDT", body, 90.0)
        return plain

    plain = asyncio.run(scenario())
    assert plain.eval.closed == 10_000.0
    assert not _log(plain, "trade_closed")[0]["counted"]


def test_a_held_trade_whose_close_task_died_gets_a_new_one(tmp_path, clock):
    async def scenario():
        hub, (plain, _) = _build(tmp_path, clock)
        hub.on_book(_book("ETHUSDT", 98.9))
        await _beat()
        _filled(plain, "ETHUSDT", 98.91)
        plain.mend_closers()
        assert _log(plain, "closer_restarted") == []

        async def broken():
            raise KeyError("x")

        plain.closers["ETHUSDT"] = asyncio.create_task(broken())
        await _beat()
        plain.mend_closers()
        return not plain.closers["ETHUSDT"].done(), _log(plain, "closer_restarted")

    alive, rows = asyncio.run(scenario())
    assert alive and "KeyError" in rows[0]["error"]


# ---------------------------------------------------------------- the program


def test_watching_sends_nothing_but_reads_and_pauses(tmp_path, clock):
    async def scenario():
        hub, both = _build(tmp_path, clock)
        for r in both:
            r.dry = True
        _crash(hub, clock)
        await _beat()
        return both

    plain, switch = asyncio.run(scenario())
    assert plain.calls == switch.calls == [] and plain.pending == set()
    assert switch.pause_until > 0 and _log(plain, "touch")[0]["stake"] == 1000.0


def test_a_refused_price_connection_is_logged_with_mfps_reason(tmp_path):
    from websockets.datastructures import Headers
    from websockets.exceptions import InvalidStatus
    from websockets.http11 import Response

    hub, _ = da.build(KEY, None, 0, tmp_path)
    for x in (hub, hub.feeders[0]):
        try:
            why = b'{"error":{"code":"too_many_connections"}}'
            raise InvalidStatus(Response(429, "", Headers({"Retry-After": "60"}), why))
        except InvalidStatus:
            x.log("market_down", error="status 429")
    rows = _log(hub, "market_down")
    assert len(rows) == 2
    assert all("too_many" in x["body"] and x["retry_after"] == "60" for x in rows)


def test_the_hub_names_every_coin_once_and_asks_for_history_slowly(tmp_path, clock, monkeypatch):
    hub, both = da.build(KEY, None, clock(), tmp_path)
    assert len(hub.symbols) == 34 and all(r.closed is hub.closed for r in both)
    named = [x.stream_symbols() for x in (hub, *hub.feeders)]
    assert sorted(sum(named, [])) == sorted(hub.symbols) and max(map(len, named)) <= 32
    asked, waits = [], []

    async def history(ws, s, interval, limit):
        asked.append((s, interval, limit))

    async def nap(x):
        waits.append(x)

    monkeypatch.setattr(da.asyncio, "sleep", nap)
    hub.history = history
    clock.ms = T0 - T0 % DAY + 30 * MIN
    asyncio.run(hub.backfill(None, hub.symbols))
    assert [x[1] for x in asked] == ["15m"] * 34 + ["1d"] * 34 and set(waits) == {6.0}
    asked.clear()
    asyncio.run(hub.backfill(None, ["ETHUSDT"], limit=3))  # a late bar is not slowed down
    assert asked == [("ETHUSDT", "15m", 3)] and waits[-1] == ma.LATE_GAP_S


def test_the_end_of_the_run_waits_for_the_last_readings(tmp_path, clock, monkeypatch):
    async def scenario():
        hub, (plain, _) = _build(tmp_path, clock)
        hub.on_book(_book("ETHUSDT", 98.9))
        await _beat()
        _gone(plain, "ETHUSDT", _filled(plain, "ETHUSDT", 98.91), 99.0)
        plain.pending.clear()
        ending = asyncio.create_task(plain.wind_down())
        await asyncio.sleep(0.05)
        assert not ending.done()
        clock.ms += 10 * MIN
        plain.take_readings()
        await asyncio.wait_for(ending, 3)
        return plain

    plain = asyncio.run(scenario())
    assert plain.done.is_set() and len(_log(plain, "reading")) == 1


def test_the_report_reads_what_the_arms_write(tmp_path, clock, quick):
    from analysis.momentum import spike_fade_drop_arm_report as rep

    assert rep.summary(rep.build(tmp_path)) == ["No drop arm log yet."]

    async def scenario():
        hub, both = _build(tmp_path, clock)
        _crash(hub, clock)  # not bought by either: the recorder never fills
        first = clock.ms
        for coin, to in (("SOLUSDT", 95.0), ("XRPUSDT", 99.5)):
            clock.ms += BAR
            for r in both:
                _bar(r, clock)
            _crash(hub, clock, coin, to)
        return first, clock.ms

    first, last = asyncio.run(scenario())
    got = rep.build(tmp_path)
    assert got["readings"]["alerts"] == 3 and got["readings"]["in_profit"] == 1
    assert got["switch"]["refused"]["alerts"] == 2
    ((on, off),) = got["switch"]["spells"]  # the second bad reading moved the end
    assert (on, off) == (first, last - BAR - 10 * MIN + DAY)
    text = "\n".join(rep.summary(got))
    # a buy that was sent and never shown as filled is not a trade (TVB-60)
    assert "drops_switch: 3 drop alerts, 0 traded" in text and "Loss switch: on 1 times" in text
    assert "1 sent, no fill seen" in text and "1 trades sent" in text

    async def bought():
        hub, both = _build(tmp_path / "filled", clock, _fills_at(98.91))
        for s in ("ETHUSDT", "SOLUSDT"):  # MFP's answer says filled, both times
            hub.on_book(_book(s, 98.9))
            await _beat()
        for r in both:
            for task in r.closers.values():
                task.cancel()

    asyncio.run(bought())
    text = "\n".join(rep.summary(rep.build(tmp_path / "filled")))
    assert "drops_plain: 2 drop alerts, 2 traded" in text and "no fill seen" not in text


def test_the_report_counts_a_buy_the_stream_alone_showed_as_filled(tmp_path, clock, quick):
    from analysis.momentum import spike_fade_drop_arm_report as rep

    async def scenario():
        hub, (plain, _) = _build(tmp_path, clock)  # the answer says pending
        hub.on_book(_book("ETHUSDT", 98.9))
        await _beat()
        _filled(plain, "ETHUSDT", 98.91)
        hub.on_book(_book("SOLUSDT", 98.9))  # and this one is never shown at all
        await _beat()
        for task in plain.closers.values():
            task.cancel()

    asyncio.run(scenario())
    text = "\n".join(rep.summary(rep.build(tmp_path)))
    assert "drops_plain: 2 drop alerts, 1 traded" in text
    assert "not traded: 1 sent, no fill seen" in text


# ---------------------------------------------------------------- TVB-60: what the Codex review found


def _one_position(s="ETHUSDT", pid="p1"):
    return {"id": pid, "market_id": f"binance|{s}", "side": "long", "entry_price": 98.91}


def test_a_buy_mfp_answers_as_filled_is_a_trade_at_once_and_is_sold_with_no_stream(
    tmp_path, clock, quick
):
    """The account stream says nothing from the buy to the sell: the answer alone starts the ten minutes,
    and the sell finds the position by one read."""

    def more(r, method, path, body):
        if method == "GET":
            return 200, {"data": [_one_position()]}
        if path.endswith("/close"):
            return 201, {"data": {"id": "c1", "status": "filled", "fill_price": 99.5}}
        return None

    async def scenario():
        hub, (plain, _) = _build(tmp_path, clock, _fills_at(98.91, more))
        hub.on_book(_book("ETHUSDT", 98.9))
        await _beat()
        size = _orders(plain)[0][2]["size"]
        assert plain.held["ETHUSDT"]["due"] == clock.ms + 10 * MIN
        assert plain.unseen == {} and plain.pending == set()
        assert plain.legs["ETHUSDT"]["qty"] == size
        saved = json.loads((plain.out / "state.json").read_text(encoding="utf-8"))
        assert saved["held"]["ETHUSDT"]["due"] == clock.ms + 10 * MIN
        assert saved["legs"]["ETHUSDT"]["qty"] == size  # the trade and its timer in one save
        clock.ms += 10 * MIN
        await asyncio.wait_for(plain.closers["ETHUSDT"], 5)
        return plain, size

    plain, size = asyncio.run(scenario())
    want = (99.5 - 98.91) * size - (99.5 + 98.91) * size * 0.0001
    assert plain.held == plain.legs == {} and plain.eval.closed == pytest.approx(10_000 + want)
    assert [(c[0], c[1].split("?")[0]) for c in plain.calls] == [
        ("POST", "/v1/orders"),
        ("GET", "/v1/positions"),
        ("POST", "/v1/positions/p1/close"),
    ]


def test_the_streams_copy_of_an_answered_buy_is_not_a_second_trade(tmp_path, clock):
    async def scenario():
        hub, (plain, _) = _build(tmp_path, clock, _fills_at(98.91))
        hub.on_book(_book("ETHUSDT", 98.9))
        await _beat()
        body = _orders(plain)[0][2]
        cid = body["client_order_id"]
        due = plain.held["ETHUSDT"]["due"]
        clock.ms += 97  # MFP's own median gap between the answer and the stream
        pos = {"id": "p1", "market_id": "binance|ETHUSDT", "side": "long", "size": body["size"]}
        plain.on_account_frame(_frame(plain, "position", event="opened", position=pos))
        copy = _fill_frame(plain, "ETHUSDT", cid, "buy", body["size"], 98.91, fid=f"ord-{cid}")
        plain.on_account_frame(copy)
        assert plain.legs["ETHUSDT"]["qty"] == body["size"] and plain.held["ETHUSDT"]["due"] == due
        return plain

    plain = asyncio.run(scenario())
    assert plain.legs["ETHUSDT"]["cost"] == pytest.approx(98.91 * plain.legs["ETHUSDT"]["qty"])


def test_a_buy_the_stream_shows_before_its_answer_is_one_trade(tmp_path, clock):
    def answers(r, method, path, body):
        if path != "/v1/orders":
            return None
        cid = body["client_order_id"]
        pos = {"id": "p1", "market_id": "binance|ETHUSDT", "side": "long", "size": body["size"]}
        r.on_account_frame(_frame(r, "position", event="opened", position=pos))
        frame = _fill_frame(r, "ETHUSDT", cid, "buy", body["size"], 98.91, fid=f"ord-{cid}")
        r.on_account_frame(frame)
        order = {"id": f"ord-{cid}", "status": "filled", "fill_price": 98.91}
        return 201, {"data": order | {"size": body["size"], "settled_at": sb.now_ms()}}

    async def scenario():
        hub, (plain, _) = _build(tmp_path, clock, answers)
        hub.on_book(_book("ETHUSDT", 98.9))
        await _beat()
        return plain

    plain = asyncio.run(scenario())
    assert plain.legs["ETHUSDT"]["qty"] == _orders(plain)[0][2]["size"] and plain.unseen == {}


def test_time_alone_frees_no_slot_while_the_account_stream_is_down(tmp_path, clock, quick):
    """An unanswered buy with the stream down, for a long time. When the stream is back and the account
    holds the position, it becomes a trade with its timed sell (overdue by then, so sold at once)."""

    def more(r, method, path, body):
        if path.startswith("/v1/fills"):
            row = {"id": "ord7", "client_order_id": _orders(r)[0][2]["client_order_id"]}
            row |= {
                "market_id": "binance|ETHUSDT",
                "side": "buy",
                "size": 10.0,
                "fill_price": 98.91,
            }
            return 200, {"data": [{**row, "reduce_only": False, "settled_at": r.sent_at}]}
        if path.endswith("/close"):
            return 201, {"data": {"id": "c1", "status": "filled", "fill_price": 99.0}}
        return None

    async def scenario():
        hub, (plain, _) = _build(tmp_path, clock, _no_answer(more))
        plain.sent_at = clock.ms
        hub.on_book(_book("ETHUSDT", 98.9))
        await _beat()
        assert set(plain.unseen) == {"ETHUSDT"} and plain.held == {}
        plain.log("account_down", error="closed None")  # what the shared stream loop writes
        clock.ms += 30 * MIN
        plain.mend()
        assert set(plain.unseen) == {"ETHUSDT"} and plain.blocked("SOLUSDT") is not None
        _snapshot(plain, [_one_position()])
        await _beat()
        assert plain.unseen == {} and plain.held["ETHUSDT"]["due"] == plain.sent_at + 10 * MIN
        await asyncio.wait_for(plain.closers["ETHUSDT"], 5)
        return plain

    plain = asyncio.run(scenario())
    assert plain.held == plain.legs == {} and plain.eval.closed != 10_000.0


def test_a_snapshot_without_the_buy_frees_its_slot_only_when_it_is_old_enough(tmp_path, clock):
    async def scenario():
        hub, (plain, _) = _build(tmp_path, clock, _no_answer())
        hub.on_book(_book("ETHUSDT", 98.9))
        await _beat()
        plain.log("account_down", error="closed None")
        clock.ms += da.FILL_SETTLED_MS - 1
        _snapshot(plain)  # too soon after the buy to say it is not there
        assert set(plain.unseen) == {"ETHUSDT"}
        clock.ms += 1
        _snapshot(plain)
        return plain

    plain = asyncio.run(scenario())
    assert plain.unseen == {} and _log(plain, "slot_freed")[0]["why"] == "not on the account"


def test_no_buy_while_the_account_stream_is_down(tmp_path, clock):
    async def scenario():
        hub, (plain, _) = _build(tmp_path, clock)
        plain.log("account_down", error="closed None")
        hub.on_book(_book("ETHUSDT", 98.9))
        await _beat()
        assert _orders(plain) == [] and _log(plain, "touch")[-1]["why"] == "account stream down"
        assert f"{plain.k}-ETHUSDT" in plain.readings  # the alert is followed all the same
        plain.log("account_hello", resumed=False)  # connected again, state not known yet
        assert plain.blocked("SOLUSDT") == "account stream down"
        clock.ms += 7_000
        _snapshot(plain)
        hub.on_book(_book("SOLUSDT", 98.9))
        await _beat()
        return plain

    plain = asyncio.run(scenario())
    assert len(_orders(plain)) == 1 and _log(plain, "account_up")[-1]["down_ms"] == 7_000


def test_a_stream_mfp_kept_or_whose_own_feed_was_behind_counts_as_up_again(tmp_path, clock):
    async def scenario():
        _, (plain, _) = _build(tmp_path, clock)
        plain.log("account_down", error="TimeoutError")
        plain.log("account_hello", resumed=True)  # MFP kept the stream: what was missed follows
        assert plain.blocked("ETHUSDT") is None
        plain.on_account_frame({"type": "heartbeat", "upstream_connected": False})
        assert plain.blocked("ETHUSDT") == "account stream down"
        plain.on_account_frame({"type": "heartbeat"})
        return plain.blocked("ETHUSDT")

    assert asyncio.run(scenario()) is None


def test_a_buy_waiting_to_leave_is_held_back_when_the_switch_comes_on(tmp_path, clock):
    async def scenario():
        hub, (_, switch) = _build(tmp_path, clock)
        gate, inner = asyncio.Event(), switch.send

        async def slow(method, path, body=None, idem=None, tries=3):
            await gate.wait()  # behind other requests, as in a busy second
            return await inner(method, path, body, idem, tries)

        switch.send = slow
        hub.on_book(_book("ETHUSDT", 98.9))
        await _beat()
        assert switch.pending == {"ETHUSDT"}
        switch.pause_until = clock.ms + DAY  # a bad reading lands while the buy waits
        gate.set()
        await _beat()
        return switch

    switch = asyncio.run(scenario())
    assert switch.calls == [] and switch.pending == set() and switch.unseen == {}
    assert _log(switch, "held_back")[0]["why"] == "loss switch on"


def test_a_bad_reading_is_taken_before_the_next_alert_is_judged(tmp_path, clock):
    """The clock that looks for due readings runs four times a second; an alert in between must not
    slip past a reading that is already due."""

    async def scenario():
        hub, (plain, switch) = _build(tmp_path, clock)
        hub.on_book(_book("ADAUSDT", 98.9))
        await _beat()
        clock.ms += 10 * MIN
        hub.on_book(_book("ADAUSDT", 95.0))  # ten minutes on: nobody has read it yet
        hub.on_book(_book("SOLUSDT", 98.9))  # and the next alert, the same instant
        await _beat()
        return plain, switch

    plain, switch = asyncio.run(scenario())
    assert _log(switch, "touch")[-1]["why"] == "loss switch on" and len(_orders(switch)) == 1
    assert len(_orders(plain)) == 2 and switch.pause_until == clock_end(switch)


def clock_end(r):
    return _log(r, "reading")[0]["ts"] + DAY


def test_a_position_with_no_trade_in_the_book_is_given_one(tmp_path, clock, quick):
    """The position's event came, its fill never did, and the buy's answer was lost."""

    def more(r, method, path, body):
        if path.startswith("/v1/fills"):
            row = {"id": "ord7", "client_order_id": _orders(r)[0][2]["client_order_id"]}
            row |= {
                "market_id": "binance|ETHUSDT",
                "side": "buy",
                "size": 10.0,
                "fill_price": 98.91,
            }
            return 200, {"data": [{**row, "reduce_only": False, "settled_at": r.sent_at}]}
        return None

    async def scenario():
        hub, (plain, _) = _build(tmp_path, clock, _no_answer(more))
        plain.sent_at = clock.ms
        hub.on_book(_book("ETHUSDT", 98.9))
        await _beat()
        plain.on_account_frame(_frame(plain, "position", event="opened", position=_one_position()))
        plain.mend()
        await _beat()
        assert plain.held == {}  # ten seconds are given to the fill
        clock.ms += da.FILL_SETTLED_MS
        plain.mend()
        await _beat()
        return plain, not plain.closers["ETHUSDT"].done()

    plain, closing = asyncio.run(scenario())
    assert plain.held["ETHUSDT"]["due"] == plain.sent_at + 10 * MIN and plain.unseen == {}
    assert plain.legs["ETHUSDT"]["qty"] == 10.0 and closing


def test_a_buy_of_unknown_fate_is_looked_up_once_when_the_stream_cannot_say(tmp_path, clock, quick):
    def more(r, method, path, body):
        if path.startswith("/v1/positions"):
            return 200, {"data": [_one_position()] if r.there else []}
        if path.startswith("/v1/fills"):
            row = {"id": "ord7", "client_order_id": _orders(r)[0][2]["client_order_id"]}
            row |= {
                "market_id": "binance|ETHUSDT",
                "side": "buy",
                "size": 10.0,
                "fill_price": 98.91,
            }
            return 200, {"data": [{**row, "reduce_only": False, "settled_at": r.sent_at}]}
        return None

    async def scenario(there):
        hub, (plain, _) = _build(tmp_path / str(there), clock, _no_answer(more))
        plain.sent_at, plain.there = clock.ms, there
        hub.on_book(_book("ETHUSDT", 98.9))
        await _beat()
        plain.log("account_down", error="closed None")
        plain.mend()
        await _beat()
        assert [c for c in plain.calls if c[0] == "GET"] == []  # not in the first ten seconds
        clock.ms += da.FILL_SETTLED_MS
        for _ in range(3):
            plain.mend()
            await _beat()
        return plain

    found = asyncio.run(scenario(True))
    assert "ETHUSDT" in found.held and found.unseen == {} and found.legs["ETHUSDT"]["qty"] == 10.0
    assert len([c for c in found.calls if c[1].startswith("/v1/positions")]) == 1
    absent = asyncio.run(scenario(False))
    assert absent.held == {} and absent.unseen == {}
    assert _log(absent, "slot_freed")[0]["why"] == "not on the account"


def test_a_slow_read_does_not_erase_a_newer_trade_on_the_coin(tmp_path, clock, quick):
    """A close MFP no longer knows asks what the account holds. The answer comes late and shows the
    account as it was, with nothing on the coin; by then the old trade has closed and a new one is open."""

    def answers(r, method, path, body):
        if path.endswith("/close"):
            return 404, {"error": {"code": "position_not_found"}}
        return None

    async def scenario():
        hub, (plain, _) = _build(tmp_path, clock, answers)
        gate, inner = asyncio.Event(), plain.send

        async def send(method, path, body=None, idem=None, tries=3):
            if method == "GET":
                await gate.wait()
                return 200, {"data": []}
            return await inner(method, path, body, idem, tries)

        plain.send = send
        hub.on_book(_book("ETHUSDT", 98.9))
        await _beat()
        first = _filled(plain, "ETHUSDT", 98.91)
        clock.ms += 10 * MIN
        await asyncio.sleep(0.1)  # its close is refused and the read is out
        _gone(plain, "ETHUSDT", first, 99.0)
        clock.ms += BAR
        _bar(plain, clock)
        hub.on_book(_book("ETHUSDT", 98.9))
        await _beat()
        second = _filled(plain, "ETHUSDT", 98.92)
        gate.set()
        await asyncio.sleep(0.1)
        return plain, second

    plain, second = asyncio.run(scenario())
    assert plain.held["ETHUSDT"]["cid"] == second["client_order_id"]
    assert plain.legs["ETHUSDT"]["qty"] == second["size"] and "ETHUSDT" in plain.positions


def test_an_old_trades_late_events_do_not_touch_the_new_trade(tmp_path, clock, quick):
    """A close taken from MFP's answer while the stream was silent, then a new trade on the coin, then
    the stream's late copies of the old close: its fill and its position's end."""

    def answers(r, method, path, body):
        if path.endswith("/close"):
            order = {"id": "c1", "client_order_id": body["client_order_id"], "status": "filled"}
            return 201, {"data": order | {"fill_price": 99.9}}
        return None

    async def scenario():
        hub, (plain, _) = _build(tmp_path, clock, answers)
        hub.on_book(_book("ETHUSDT", 98.9))
        await _beat()
        first = _filled(plain, "ETHUSDT", 98.91)
        old_pid = plain.positions["ETHUSDT"]["id"]
        clock.ms += 10 * MIN
        await asyncio.wait_for(plain.closers["ETHUSDT"], 5)
        made = plain.eval.closed
        clock.ms += BAR
        _bar(plain, clock)
        hub.on_book(_book("ETHUSDT", 98.9))
        await _beat()
        second = _filled(plain, "ETHUSDT", 98.92)
        sid = [c[2] for c in plain.calls if c[1].endswith("/close")][0]["client_order_id"]
        late = _fill_frame(plain, "ETHUSDT", sid, "sell", first["size"], 99.9, True, fid="c1")
        plain.on_account_frame(late)
        other = f"{plain.prefix}x1-5-{first['client_order_id']}"  # a second close of the old trade
        plain.on_account_frame(_fill_frame(plain, "ETHUSDT", other, "sell", 1.0, 99.9, True))
        gone = {"id": old_pid, "market_id": "binance|ETHUSDT"}
        plain.on_account_frame(_frame(plain, "position", event="closed", position=gone))
        return plain, second, made

    plain, second, made = asyncio.run(scenario())
    assert plain.eval.closed == made and plain.legs["ETHUSDT"]["qty"] == second["size"]
    assert plain.held["ETHUSDT"]["cid"] == second["client_order_id"]
    assert len(_log(plain, "fill_ignored")) == 1 and len(_log(plain, "position_ignored")) == 1


def test_a_snapshot_does_not_drop_a_trade_that_has_only_just_filled(tmp_path, clock):
    async def scenario():
        hub, (plain, _) = _build(tmp_path, clock, _fills_at(98.91))
        hub.on_book(_book("ETHUSDT", 98.9))
        await _beat()
        _snapshot(plain)  # put together a moment before the fill: the position is not in it
        assert "ETHUSDT" in plain.held and "ETHUSDT" in plain.legs
        clock.ms += da.FILL_SETTLED_MS
        _snapshot(plain)  # ten seconds on it would be there: the trade has gone
        return plain

    assert asyncio.run(scenario()).held == {}


def test_a_trade_with_no_position_is_settled_and_one_that_is_held_is_not(tmp_path, clock):
    async def scenario():
        hub, (plain, _) = _build(tmp_path, clock, _fills_at(98.91))
        hub.on_book(_book("ETHUSDT", 98.9))  # held from the answer, position not known yet
        hub.on_book(_book("SOLUSDT", 98.9))
        await _beat()
        plain.held.pop("SOLUSDT")  # its position ended and no closing fill ever came
        await plain.settle_orphans(0.0)
        assert set(plain.legs) == {"ETHUSDT"}
        plain.mend()
        clock.ms += 60_000
        plain.held.pop("ETHUSDT")
        plain.mend()  # the clock notices a trade left with no position ...
        clock.ms += 60_000
        plain.mend()  # ... and a minute later settles it
        await _beat()
        return plain

    plain = asyncio.run(scenario())
    rows = _log(plain, "trade_closed")
    assert plain.legs == {} and [x["s"] for x in rows] == ["SOLUSDT", "ETHUSDT"]
    assert all(x["estimated"] for x in rows)


def test_the_floor_counts_the_fees_paid_on_open_trades(tmp_path, clock):
    async def scenario():
        hub, (plain, _) = _build(tmp_path, clock)
        plain.eval.closed, plain.eval.mult = 9_600.0, 100.0  # one $10,000 trade
        hub.on_book(_book("ETHUSDT", 98.9))
        await _beat()
        body = _filled(plain, "ETHUSDT", 98.91)
        fee = body["size"] * 98.91 * 0.0001
        bid = 98.91 - (100.0 - fee / 2) / body["size"]  # $9,500 and half the fee, before the fee
        hub.on_book(_book("ETHUSDT", bid + 0.01))
        return plain

    plain = asyncio.run(scenario())
    assert plain.eval.attempt == 2 and plain.eval.failed == 1
    assert 9_499.0 < plain.eval.past[0]["equity"] <= 9_500.0  # above it before the fee


def test_the_floor_is_looked_at_when_a_trade_closes(tmp_path, clock):
    """No book came while the trade lost: the closed balance itself lands under the floor."""

    async def scenario():
        hub, (plain, _) = _build(tmp_path, clock)
        plain.eval.closed, plain.eval.mult = 9_600.0, 100.0
        hub.on_book(_book("ETHUSDT", 98.9))
        await _beat()
        body = _filled(plain, "ETHUSDT", 98.91)
        _gone(plain, "ETHUSDT", body, 97.9)
        return plain

    plain = asyncio.run(scenario())
    assert plain.eval.failed == 1 and plain.eval.attempt == 2 and plain.eval.closed == 10_000.0
    assert plain.eval.past[0]["closed"] < 9_500.0


def test_a_failed_account_is_saved_with_its_trades_due_now(tmp_path, clock):
    async def scenario():
        hub, (plain, _) = _build(tmp_path, clock)
        plain.eval.closed, plain.eval.mult = 9_510.0, 100.0
        hub.on_book(_book("ETHUSDT", 98.9))
        await _beat()
        _filled(plain, "ETHUSDT", 98.91)
        clock.ms += MIN
        hub.on_book(_book("ETHUSDT", 90.0))
        assert plain.eval.failed == 1
        return json.loads((plain.out / "state.json").read_text(encoding="utf-8"))

    saved = asyncio.run(scenario())
    assert saved["held"]["ETHUSDT"]["due"] == clock.ms and saved["sent_in"] == {"ETHUSDT": 1}
    again = da.DropArm(KEY, PLAIN, clock() + DAY, tmp_path)
    again.load_state()
    assert again.held["ETHUSDT"]["due"] == clock.ms and again.sent_in == {"ETHUSDT": 1}


def test_a_failed_arm_keeps_a_buy_of_unknown_fate_on_its_list(tmp_path, clock, quick, monkeypatch):
    """The first read comes too soon and shows nothing; the position is there on the second."""
    monkeypatch.setattr(da, "STOP_S", 0.0)
    monkeypatch.setattr(da, "AGAIN_S", 0.01)
    monkeypatch.setattr(da, "MIND_S", 0.01)
    monkeypatch.setattr(da, "ASK_GAPS_S", (0.0, 0.0, 0.0))
    reads, closed = [], []

    def more(r, method, path, body):
        if method == "GET":
            reads.append(path)
            return 200, {"data": [_one_position("SOLUSDT", "p9")] if len(reads) > 1 else []}
        if path.endswith("/close"):
            closed.append(path.split("/")[3])
            return 201, {"data": {"status": "filled", "fill_price": 98.0}}
        return None

    async def scenario(found):
        hub, (plain, _) = _build(tmp_path / str(found), clock, _no_answer(more if found else None))
        if not found:
            plain.send_was, calls = plain.send, plain.calls

            async def send(method, path, body=None, idem=None, tries=3):
                if method == "GET":
                    calls.append((method, path, None, None))
                    clock.ms += da.UNSEEN_MS  # each read a minute and a half after the last
                    return 200, {"data": []}
                return await plain.send_was(method, path, body, idem, tries)

            plain.send = send
        hub.on_book(_book("SOLUSDT", 98.9))
        await _beat()
        plain.fail("MFP has ended the account")
        await asyncio.wait_for(hub.watch(plain), 5)
        return plain

    plain = asyncio.run(scenario(True))
    assert closed == ["p9"] and len(reads) == 2 and _log(plain, "stand_down")[-1]["left"] == []
    quiet = asyncio.run(scenario(False))
    assert _log(quiet, "stand_down")[-1] | {"ts": 0} == {
        "ts": 0,
        "kind": "stand_down",
        "closed": 0,
        "left": [],
    }


class _Http:
    async def aclose(self):
        return None


def _last_look(tmp_path, clock, monkeypatch, capsys, close, orders=None, there=True):
    there, sent = [there], []

    async def start_rest(self):
        self.http, self.account_id = _Http(), "acct"
        self.symbol_of["binance|ETHUSDT"] = "ETHUSDT"

    async def send(self, method, path, body=None, idem=None, tries=3):
        sent.append((method, path.split("?")[0]))
        if path.startswith("/v1/orders") and method == "DELETE":
            return 200, {"data": {}}
        if path.startswith("/v1/orders"):
            n = sent.count(("GET", "/v1/orders"))
            return orders(n, self.prefix) if orders else (200, {"data": []})
        if path.startswith("/v1/positions") and method == "GET":
            return 200, {"data": [_one_position()] if there[0] else []}
        if path.startswith("/v1/fills"):
            row = {"id": "o1", "client_order_id": f"{self.prefix}-1-ETHUSDT-b", "side": "buy"}
            row |= {"market_id": "binance|ETHUSDT", "reduce_only": False, "settled_at": 1}
            return 200, {"data": [row]}
        status, answer = close(there)
        return status, answer

    monkeypatch.setattr(da, "LOOK_CLOSE_S", 0.0)  # one try
    monkeypatch.setattr(da, "LOOK_AGAIN_S", 0.0)
    monkeypatch.setattr(da.DropArm, "start_rest", start_rest)
    monkeypatch.setattr(da.DropArm, "send", send)
    flat = asyncio.run(da.last_look(KEY, PLAIN, tmp_path))
    return flat, sent, capsys.readouterr().out


def test_the_last_look_closes_what_is_left_and_says_the_account_is_flat(
    tmp_path, clock, monkeypatch, capsys
):
    def close(there):
        there[0] = False
        return 201, {"data": {"status": "filled", "fill_price": 98.0}}

    flat, sent, said = _last_look(tmp_path, clock, monkeypatch, capsys, close)
    assert flat and "flat, confirmed" in said
    assert sent.count(("GET", "/v1/positions")) == 2  # before, and after to be sure


def test_the_last_look_says_so_when_a_position_is_still_open(tmp_path, clock, monkeypatch, capsys):
    def close(there):
        return 422, {"error": {"code": "no_liquidity"}}

    flat, _, said = _last_look(tmp_path, clock, monkeypatch, capsys, close)
    assert not flat and "STILL OPEN" in said and "ETHUSDT" in said


def test_a_key_that_is_not_a_sandbox_key_is_refused_where_the_program_is_built(tmp_path):
    with pytest.raises(SystemExit):
        da.build("fp_live_placeholder", None, 0, tmp_path)


def test_a_start_knows_how_long_the_program_was_away(tmp_path, clock):
    async def scenario():
        _, (plain, _) = _build(tmp_path, clock)
        assert da.away_ms(tmp_path / "nothing-yet", clock()) is None
        plain.log("touch", s="ETHUSDT")
        clock.ms += 7 * MIN
        return da.away_ms(plain.out, clock())

    assert asyncio.run(scenario()) == 7 * MIN


def test_check_reads_and_does_nothing_else(tmp_path, clock):
    """A folder with a trade long overdue, and the account holding its position: the running program
    would sell it. `check` must not, and must not change a byte of the run's files."""

    async def scenario():
        hub, (plain, other) = _build(tmp_path, clock, _fills_at(98.91))
        hub.on_book(_book("ETHUSDT", 98.9))
        await _beat()
        for t in (*plain.closers.values(), *other.closers.values()):
            t.cancel()
        before = {p: p.read_bytes() for p in sorted(tmp_path.rglob("*")) if p.is_file()}
        clock.ms += DAY
        hub2, (seen, _) = da.build(KEY, 0, clock(), tmp_path, arm=da.Observer)
        seen.account_id, seen.calls = plain.account_id, []

        async def send(method, path, body=None, idem=None, tries=3):
            seen.calls.append((method, path))
            return 200, {"data": []}

        seen.http_send = send
        seen.load_state()
        frame = _frame(seen, "snapshot", account={"balance": 99_990.0, "status": "active"})
        seen.on_account_frame(frame | {"orders": [], "positions": [_one_position()]})
        await _beat()
        with pytest.raises(RuntimeError):
            await seen.send("POST", "/v1/positions/p1/close", {"type": "market"})
        await seen.send("GET", "/v1/accounts")
        after = {p: p.read_bytes() for p in sorted(tmp_path.rglob("*")) if p.is_file()}
        return seen, before, after

    seen, before, after = asyncio.run(scenario())
    assert before == after and seen.calls == [("GET", "/v1/accounts")]
    assert seen.held == seen.closers == {} and seen.ready.is_set()
    assert len(seen.snap["positions"]) == 1 and da.not_ready([seen], {}, [])[0].startswith(
        "drops_plain: 1 position"
    )


# ---------------------------------------------------------------- TVB-60: what the MFP document check found


def test_a_late_copy_of_a_buy_whose_trade_is_closed_and_booked_opens_nothing(
    tmp_path, clock, quick
):
    """MFP's stream can run late (it says so on its heartbeat). The trade is bought, sold and booked
    from MFP's answers; the stream's copy of the buy arrives after all of it. It is not a new trade."""

    def more(r, method, path, body):
        if method == "GET":
            return 200, {"data": [_one_position()]}
        if path.endswith("/close"):
            return 201, {"data": {"id": "c1", "status": "filled", "fill_price": 99.5}}
        return None

    async def scenario():
        hub, (plain, _) = _build(tmp_path, clock, _fills_at(98.91, more))
        hub.on_book(_book("ETHUSDT", 98.9))
        await _beat()
        body = _orders(plain)[0][2]
        clock.ms += 10 * MIN
        await asyncio.wait_for(plain.closers["ETHUSDT"], 5)
        assert plain.held == {} and plain.legs == {}
        closed = plain.eval.closed
        cid = body["client_order_id"]
        late = _fill_frame(plain, "ETHUSDT", cid, "buy", body["size"], 98.91, fid=f"ord-{cid}")
        plain.on_account_frame(late)
        await _beat()
        return plain, closed

    plain, closed = asyncio.run(scenario())
    assert plain.held == {} and plain.legs == {} and plain.closers == {}
    assert plain.eval.closed == closed and len(_log(plain, "trade_closed")) == 1
    assert _log(plain, "fill_ignored")[0]["why"] == "its trade is closed and booked"


def test_a_feed_that_is_behind_does_not_stand_in_for_a_missing_snapshot(tmp_path, clock):
    async def scenario():
        _, (plain, _) = _build(tmp_path, clock)
        plain.log("account_down", error="TimeoutError")
        plain.log("account_hello", resumed=False)  # a new stream: its snapshot has not come yet
        plain.on_account_frame({"type": "heartbeat", "upstream_connected": False})
        plain.on_account_frame({"type": "heartbeat", "upstream_connected": True})
        before = plain.blocked("ETHUSDT")
        _snapshot(plain)
        return before, plain.blocked("ETHUSDT")

    assert asyncio.run(scenario()) == ("account stream down", None)


def test_a_buy_mfp_says_it_has_had_before_is_of_unknown_fate_not_refused(tmp_path, clock):
    """409: that order id was used already (the same bar's alert, sent before a restart). An order may
    exist, so the slot stays taken until the account shows what there is."""

    def answers(r, method, path, body):
        if path == "/v1/orders":
            return 409, {"error": {"code": "client_order_id_conflict"}}
        return None

    async def scenario():
        hub, (plain, _) = _build(tmp_path, clock, answers)
        hub.on_book(_book("ETHUSDT", 98.9))
        await _beat()
        return plain

    plain = asyncio.run(scenario())
    assert "ETHUSDT" in plain.unseen and plain.blocked("ETHUSDT") == "holds a position"


def test_the_last_look_still_closes_a_position_when_the_orders_cannot_be_read(
    tmp_path, clock, monkeypatch, capsys
):
    def close(there):
        there[0] = False
        return 201, {"data": {"status": "filled", "fill_price": 98.0}}

    def orders(n, prefix):
        return 503, {"error": {"code": "service_unavailable"}}

    flat, sent, said = _last_look(tmp_path, clock, monkeypatch, capsys, close, orders)
    assert ("POST", "/v1/positions/p1/close") in sent  # the position was closed all the same
    assert not flat and "COULD NOT READ THE ORDERS" in said and "flat, confirmed" not in said


def test_the_last_look_reads_the_orders_again_after_a_cancel(tmp_path, clock, monkeypatch, capsys):
    """A cancel is only asked for: MFP may fill the order first. Flat is said only once a second read
    shows no working order of ours."""

    def close(there):
        return 201, {"data": {"status": "filled", "fill_price": 98.0}}

    def gone(n, prefix):
        ours = {"id": "w1", "client_order_id": f"{prefix}-1-ETHUSDT-b", "symbol": "ETHUSDT"}
        return 200, {"data": [ours] if n == 1 else []}

    def stays(n, prefix):
        return 200, {"data": [{"id": "w1", "client_order_id": f"{prefix}-1-ETHUSDT-b"}]}

    flat, sent, said = _last_look(tmp_path, clock, monkeypatch, capsys, close, gone, there=False)
    assert flat and sent.count(("GET", "/v1/orders")) == 2 and ("DELETE", "/v1/orders/w1") in sent
    flat, sent, said = _last_look(tmp_path, clock, monkeypatch, capsys, close, stays, there=False)
    assert not flat and "STILL WORKING" in said


def test_a_last_look_that_hangs_is_cut_off_and_is_not_a_clean_stop(tmp_path, monkeypatch, capsys):
    """MFP can make a read wait for minutes when the hour's reads are spent; the service stop has three.
    The look is cut off in time and the stop says it could not confirm."""

    async def stop_arm(key, spec, out=None):
        return None

    async def last_look(key, spec, out=None):
        await asyncio.sleep(3600)

    monkeypatch.setattr(da, "stop_arm", stop_arm)
    monkeypatch.setattr(da, "last_look", last_look)
    monkeypatch.setattr(da, "LOOK_S", 0.01)
    assert asyncio.run(da.flatten_all(KEY)) is False
    assert capsys.readouterr().out.count("COULD NOT CHECK") == 2


def test_a_buy_on_its_way_when_the_account_fails_and_the_program_dies_stays_the_old_accounts(
    tmp_path, clock
):
    """The buy has left and has no answer yet; the $10,000 account fails; the program dies. After the
    restart the position is found on the account. It belongs to the account that sent it: it is closed
    on arrival and its result is not counted in the new one."""

    async def before():
        hub, (plain, _) = _build(tmp_path, clock, _no_answer())
        hub.on_book(_book("ETHUSDT", 98.9))
        await _beat()
        assert "ETHUSDT" in plain.unseen
        plain.end_attempt("failed", 9_500.0)  # and the process ends here

    async def after():
        again = da.DropArm(KEY, PLAIN, clock() + DAY, tmp_path)
        again.load_state()  # as a start does, before any stream
        assert again.eval.attempt == 2 and again.sent_in == {"ETHUSDT": 1}
        again.account_id, again.symbol_of = "acct-drops_plain", {"binance|ETHUSDT": "ETHUSDT"}
        _snapshot(again)
        cid = f"{again.prefix}-{clock() - clock() % BAR}-ETHUSDT-b"
        pos = {"id": "p1", "market_id": "binance|ETHUSDT", "side": "long", "size": 10.0}
        again.on_account_frame(_frame(again, "position", event="opened", position=pos))
        again.on_account_frame(_fill_frame(again, "ETHUSDT", cid, "buy", 10.0, 98.91))
        got = again.held["ETHUSDT"]["due"], again.legs["ETHUSDT"]["attempt"]
        for task in again.closers.values():
            task.cancel()
        return got

    asyncio.run(before())
    assert asyncio.run(after()) == (clock.ms, 1)


def test_a_reading_is_the_book_held_at_ten_minutes_not_one_that_comes_after(tmp_path, clock):
    """The clock that looks for due readings runs four times a second. A book that arrives between
    the ten minutes and the clock's next look must not become the reading."""

    async def scenario():
        hub, (_, switch) = _build(tmp_path, clock)
        hub.on_book(_book("ADAUSDT", 98.9))
        clock.ms += 10 * MIN - 1_000
        hub.on_book(_book("ADAUSDT", 94.9))  # the price held when the ten minutes are up
        clock.ms += 1_100
        hub.on_book(_book("ADAUSDT", 98.9))  # a tenth of a second after them it is back up
        switch.take_readings()
        return switch

    switch = asyncio.run(scenario())
    (row,) = _log(switch, "reading")
    assert row["pct"] == pytest.approx(da.reading(98.9, 94.9), abs=1e-4) and row["bad"]
    assert row["late_ms"] == 100 and row["book_age_ms"] == 1_100
    assert switch.pause_until == clock.ms + DAY


def test_after_an_outage_the_first_book_back_is_the_reading_not_a_later_one(tmp_path, clock):
    """The feed is down at the ten minutes and back ten seconds later, 4% down; a tenth of a second
    after that the price is back up, before the clock has looked."""

    async def scenario():
        hub, (_, switch) = _build(tmp_path, clock)
        hub.on_book(_book("ADAUSDT", 98.9))
        clock.ms += 9 * MIN
        hub.on_book(_book("ADAUSDT", 98.8))
        hub.ws_market.state = State.CLOSED
        clock.ms += MIN + 10_000
        hub.ws_market = Socket()
        hub.on_book(_book("ADAUSDT", 94.9))
        clock.ms += 100
        hub.on_book(_book("ADAUSDT", 98.9))
        switch.take_readings()
        return switch

    switch = asyncio.run(scenario())
    (row,) = _log(switch, "reading")
    assert row["pct"] == pytest.approx(da.reading(98.9, 94.9), abs=1e-4) and row["bad"]
    assert row["late_ms"] == 10_000 and switch.pause_until == clock.ms - 100 + DAY


def test_a_book_in_the_last_moment_of_the_five_minutes_is_still_read(tmp_path, clock):
    async def scenario():
        hub, (_, switch) = _build(tmp_path, clock)
        hub.on_book(_book("ADAUSDT", 98.9))
        hub.ws_market.state = State.CLOSED
        clock.ms += 15 * MIN - 100
        hub.ws_market = Socket()
        hub.on_book(_book("ADAUSDT", 94.9))  # a tenth of a second inside the five minutes
        clock.ms += 200  # and the clock's next look falls outside them
        switch.take_readings()
        return switch

    switch = asyncio.run(scenario())
    (row,) = _log(switch, "reading")
    assert row["late_ms"] == 5 * MIN - 100 and row["bad"] and switch.pause_until > 0


# ------------------------------------- TVB-60: what a second reader of the change found (rare paths)


def _closes(r):
    return [c for c in r.calls if c[1].endswith("/close")]


def _late_events(r, body, pid, close_cid, opened=True, entry=True):
    """The stream's own account of a trade, arriving after the trade was bought and sold from MFP's
    answers: position opened, the buy's fill, the sell's fill, position closed."""
    s, cid = "ETHUSDT", body["client_order_id"]
    pos = {"id": pid, "market_id": f"binance|{s}", "side": "long", "size": body["size"]}
    if opened:
        r.on_account_frame(_frame(r, "position", event="opened", position=pos))
    if entry:
        r.on_account_frame(_fill_frame(r, s, cid, "buy", body["size"], 98.91, fid=f"ord-{cid}"))
    r.on_account_frame(_fill_frame(r, s, close_cid, "sell", body["size"], 99.5, True, fid="c1"))
    r.on_account_frame(_frame(r, "position", event="closed", position=pos))


@pytest.mark.parametrize(("opened", "entry"), [(True, True), (False, True), (True, False)])
def test_a_trade_bought_and_sold_from_mfps_answers_is_not_opened_again_by_its_late_events(
    tmp_path, clock, quick, monkeypatch, opened, entry
):
    """MFP's stream ran late over the whole trade. When its events come, nothing is opened, nothing is
    sold a second time and the trade's result stays counted once."""
    monkeypatch.setattr(da, "ASK_GAPS_S", (0.0, 0.0, 0.0))

    def more(r, method, path, body):
        if path.startswith("/v1/positions?"):
            return 200, {"data": [_one_position()] if r.open else []}
        if path.startswith("/v1/fills"):
            b = _orders(r)[0][2]
            row = {"id": f"ord-{b['client_order_id']}", "client_order_id": b["client_order_id"]}
            row |= {"market_id": "binance|ETHUSDT", "side": "buy", "size": b["size"]}
            return 200, {"data": [row | {"fill_price": 98.91, "reduce_only": False}]}
        if path.endswith("/close"):
            if not r.open:
                return 404, {"error": {"code": "position_not_found"}}
            r.open = False
            order = {"id": "c1", "client_order_id": body["client_order_id"]}
            return 201, {"data": order | {"status": "filled", "fill_price": 99.5}}
        return None

    async def scenario():
        hub, (plain, _) = _build(tmp_path, clock, _fills_at(98.91, more))
        hub.arms = [plain]
        plain.open = True
        hub.on_book(_book("ETHUSDT", 98.9))
        await _beat()
        body = _orders(plain)[0][2]
        clock.ms += 10 * MIN
        await asyncio.wait_for(plain.closers["ETHUSDT"], 5)
        good = plain.eval.closed
        assert plain.held == {} and plain.legs == {}
        plain.lines = {}
        _late_events(plain, body, "p1", _closes(plain)[0][2]["client_order_id"], opened, entry)
        for _ in range(4):
            plain.mend()
            await asyncio.sleep(0.05)
            clock.ms += 20_000
        clock.ms += 60_000
        hub.on_book(_book("ETHUSDT", 95.0))
        for _ in range(30):
            plain.mend()
            await asyncio.sleep(0.03)
            clock.ms += 20_000
        return good, plain

    good, plain = asyncio.run(scenario())
    assert plain.eval.closed == good and len(_closes(plain)) == 1
    assert not plain.held and not plain.positions


def test_a_late_opened_event_of_the_old_position_does_not_take_the_new_trades_sell(
    tmp_path, clock, quick, monkeypatch
):
    """The old trade (position p1) was sold from MFP's answer; a new trade is open on the coin (p2).
    The stream's late "opened" for p1 must not make the new trade's sell go to p1."""
    monkeypatch.setattr(da, "ASK_GAPS_S", (0.0, 0.0, 0.0))

    def more(r, method, path, body):
        if path.startswith("/v1/positions?"):
            return 200, {"data": [_one_position(pid=r.pid)] if r.pid else []}
        if path.endswith("/close"):
            if r.pid is None or r.pid not in path.split("/"):
                return 404, {"error": {"code": "position_not_found"}}
            r.pid = None
            order = {"id": "c1", "client_order_id": body["client_order_id"]}
            return 201, {"data": order | {"status": "filled", "fill_price": 99.5}}
        return None

    async def scenario():
        hub, (plain, _) = _build(tmp_path, clock, _fills_at(98.91, more))
        hub.arms = [plain]
        plain.pid = "p1"
        hub.on_book(_book("ETHUSDT", 98.9))
        await _beat()
        body = _orders(plain)[0][2]
        clock.ms += 10 * MIN
        await asyncio.wait_for(plain.closers["ETHUSDT"], 5)
        clock.ms += BAR
        _bar(plain, clock)
        plain.pid = "p2"
        hub.on_book(_book("ETHUSDT", 98.9))
        await _beat()
        assert "ETHUSDT" in plain.held
        _late_events(plain, body, "p1", _closes(plain)[0][2]["client_order_id"])
        clock.ms += 10 * MIN
        for _ in range(100):
            await asyncio.sleep(0.02)
            clock.ms += 1_000
            if plain.pid is None:
                break
        plain.done.set()
        return plain

    assert asyncio.run(scenario()).pid is None  # MFP no longer holds p2: it was sold


def test_a_failed_arm_closes_a_buy_of_unknown_fate_whose_position_is_on_the_account(
    tmp_path, clock, quick, monkeypatch
):
    """The buy has no answer, a snapshot shows its position, and MFP will not let the fills be read, so
    it is not yet a trade in the book. Ninety seconds on the arm fails. The position is still its own."""
    monkeypatch.setattr(da, "AGAIN_S", 0.01)

    def more(r, method, path, body):
        if path.startswith("/v1/fills"):
            return 429, {}
        if path.startswith("/v1/positions?"):
            return 200, {"data": [_one_position()]}
        if path.endswith("/close"):
            return 201, {"data": {"id": "c1", "status": "filled", "fill_price": 99.5}}
        return None

    async def scenario():
        hub, (plain, _) = _build(tmp_path, clock, _no_answer(more))
        hub.arms = [plain]
        hub.on_book(_book("ETHUSDT", 98.9))
        await _beat()
        plain.log("account_down", error="closed None")
        plain.log("account_hello", resumed=False)
        clock.ms += 11_000
        _snapshot(plain, [_one_position()])
        await _beat()
        clock.ms += 91_000
        plain.mend()
        await _beat()
        assert "ETHUSDT" in plain.unseen  # its position is there: the slot is not given back
        plain.fail("MFP has ended it")
        await asyncio.wait_for(plain.stand_down(), 2)
        return plain

    assert len(_closes(asyncio.run(scenario()))) == 1


def test_a_buy_whose_fill_was_replayed_before_its_answer_still_gets_its_sell(
    tmp_path, clock, quick
):
    """The buy's answer is slow. The stream drops and comes back, and the buy's fill arrives as a
    replayed event, which opens the trade's record but no trade. Then the answer says filled."""

    def answers(r, method, path, body):
        if path.startswith("/v1/fills"):
            return 429, {"data": []}
        if path.startswith("/v1/positions?"):
            return 200, {"data": [_one_position()]}
        if path.endswith("/close"):
            return 201, {"data": {"id": "c1", "status": "filled", "fill_price": 99.5}}
        return None

    async def scenario():
        hub, (plain, _) = _build(tmp_path, clock, answers)
        hub.arms = [plain]
        gate, inner, t0 = asyncio.Event(), plain.send, clock.ms

        async def send(method, path, body=None, idem=None, tries=3):
            if path != "/v1/orders":
                return await inner(method, path, body, idem, tries)
            b = body()
            plain.calls.append((method, path, b, idem))
            await gate.wait()
            order = {"id": "ord1", "client_order_id": b["client_order_id"], "status": "filled"}
            return 201, {"data": order | {"size": b["size"], "fill_price": 98.91, "settled_at": t0}}

        plain.send = send
        hub.on_book(_book("ETHUSDT", 98.9))
        await _beat()
        b = _orders(plain)[0][2]
        plain.log("account_down", error="closed None")
        plain.log("account_hello", resumed=False)
        _snapshot(plain, [_one_position()])
        fill = _fill_frame(
            plain, "ETHUSDT", b["client_order_id"], "buy", b["size"], 98.91, fid="ord1"
        )
        plain.on_account_frame(fill | {"replay": True})
        await _beat()
        gate.set()
        await _beat()
        await _beat()
        held = dict(plain.held)
        clock.ms += 11 * MIN
        for _ in range(20):
            plain.mend()
            await asyncio.sleep(0.02)
        plain.done.set()
        return plain, held, b["client_order_id"]

    plain, held, cid = asyncio.run(scenario())
    assert held["ETHUSDT"]["cid"] == cid and len(_closes(plain)) == 1


def test_a_replayed_fill_of_a_buy_with_no_answer_is_a_trade_and_is_sold(
    tmp_path, clock, quick, monkeypatch
):
    """The buy's answer is lost and the stream drops. MFP keeps the stream and replays what was missed:
    the buy's fill, and no snapshot. That fill is the proof: a trade, its ten minutes, its sell."""
    monkeypatch.setattr(da, "ASK_GAPS_S", (0.0, 0.0, 0.0))

    def more(r, method, path, body):
        if path.startswith("/v1/positions?"):
            return 200, {"data": [_one_position()]}
        if path.endswith("/close"):
            return 201, {"data": {"id": "c1", "status": "filled", "fill_price": 99.5}}
        return None

    async def scenario():
        hub, (plain, _) = _build(tmp_path, clock, _no_answer(more))
        hub.arms = [plain]
        hub.on_book(_book("ETHUSDT", 98.9))
        await _beat()
        b = _orders(plain)[0][2]
        assert "ETHUSDT" in plain.unseen and not plain.held
        plain.log("account_down", error="closed None")
        plain.log("account_hello", resumed=True)
        fill = _fill_frame(plain, "ETHUSDT", b["client_order_id"], "buy", b["size"], 98.91)
        plain.on_account_frame(fill | {"replay": True})
        plain.on_account_frame(fill | {"replay": True})  # and a second copy changes nothing
        held, qty = dict(plain.held), plain.legs["ETHUSDT"]["qty"]
        clock.ms += 10 * MIN
        for _ in range(100):
            await asyncio.sleep(0.01)
            if _closes(plain):
                break
        plain.done.set()
        return plain, held, qty, b

    plain, held, qty, b = asyncio.run(scenario())
    assert held["ETHUSDT"]["cid"] == b["client_order_id"] and "ETHUSDT" not in plain.unseen
    assert qty == pytest.approx(b["size"]) and len(_closes(plain)) == 1


def test_a_replayed_fill_of_an_older_buy_is_not_taken_for_the_buy_on_its_way(
    tmp_path, clock, quick
):
    """A buy is on its way and its answer is slow. MFP replays a fill the program never saw, of an
    EARLIER buy on the same coin. That is not this buy's proof: the trade is the one MFP's answer
    names, timed from that answer, and nothing is taken from the replayed fill."""

    def answers(r, method, path, body):
        if path.startswith("/v1/positions?"):
            return 200, {"data": [_one_position()]}
        if path.endswith("/close"):
            return 201, {"data": {"id": "c1", "status": "filled", "fill_price": 99.5}}
        return None

    async def scenario():
        hub, (plain, _) = _build(tmp_path, clock, answers)
        hub.arms = [plain]
        gate, inner, t0 = asyncio.Event(), plain.send, clock.ms

        async def send(method, path, body=None, idem=None, tries=3):
            if path != "/v1/orders":
                return await inner(method, path, body, idem, tries)
            b = body()
            plain.calls.append((method, path, b, idem))
            await gate.wait()
            order = {"id": "ordB", "client_order_id": b["client_order_id"], "status": "filled"}
            return 201, {"data": order | {"size": b["size"], "fill_price": 98.91, "settled_at": t0}}

        plain.send = send
        hub.on_book(_book("ETHUSDT", 98.9))
        await _beat()
        b = _orders(plain)[0][2]
        older = sb.order_id_for(plain.k - BAR, "ETHUSDT", "buy", plain.prefix)
        assert "ETHUSDT" in plain.pending and older != b["client_order_id"]
        fill = _fill_frame(plain, "ETHUSDT", older, "buy", b["size"], 97.0, fid="ordA")
        plain.on_account_frame(fill | {"replay": True})
        after_replay = dict(plain.held)
        gate.set()
        await _beat()
        await _beat()
        held = dict(plain.held)
        plain.done.set()
        return plain, after_replay, held, b

    plain, after_replay, held, b = asyncio.run(scenario())
    assert not after_replay and _log(plain, "replayed_fill_taken") == []
    assert held["ETHUSDT"]["cid"] == b["client_order_id"]
    assert _log(plain, "entry_clash") == []


def _sold_with_its_position_already_counted(tmp_path, clock, sold):
    """A trade whose position id is among those already counted (a read once left the position out and
    the trade was taken up again), then its sell's fill if `sold`, then its position's closed event."""

    async def scenario():
        hub, (plain, _) = _build(tmp_path, clock)
        hub.arms = [plain]
        hub.on_book(_book("ETHUSDT", 98.9))
        await _beat()
        body = _filled(plain, "ETHUSDT", 98.91)
        pid = plain.positions["ETHUSDT"]["id"]
        plain.counted(pid)  # what a read that leaves the position out does to its id
        if sold:
            sell = f"{plain.prefix}x0-1-{body['client_order_id']}"
            fill = _fill_frame(plain, "ETHUSDT", sell, "sell", body["size"], 99.5, True)
            plain.on_account_frame(fill)
        before = ("ETHUSDT" in plain.held, "ETHUSDT" in plain.legs)
        pos = {"id": pid, "market_id": "binance|ETHUSDT"}
        plain.on_account_frame(_frame(plain, "position", event="closed", position=pos))
        plain.done.set()
        return plain, before

    return asyncio.run(scenario())


def test_a_late_closed_event_gives_back_the_slot_of_a_trade_already_sold(tmp_path, clock, quick):
    """The sell has filled and is booked; only the position's closed event is still to come, and it is
    one of an id already counted. It must still give the slot back: left aside whole, the coin stayed
    taken until the next read of the account, up to ten minutes."""
    plain, before = _sold_with_its_position_already_counted(tmp_path, clock, sold=True)
    assert before == (True, False)
    assert "ETHUSDT" not in plain.held and "ETHUSDT" not in plain.positions
    assert "ETHUSDT" not in plain.busy()


def test_a_late_closed_event_does_not_drop_a_trade_that_is_not_sold_yet(tmp_path, clock, quick):
    """The same event while the trade's record is still open: the trade stays, with its timed sell."""
    plain, before = _sold_with_its_position_already_counted(tmp_path, clock, sold=False)
    assert before == (True, True)
    assert "ETHUSDT" in plain.held and "ETHUSDT" in plain.legs


def test_a_failed_arm_sells_a_trade_the_stream_shows_after_its_first_read(
    tmp_path, clock, quick, monkeypatch
):
    """The arm fails with a buy unanswered; its first read shows nothing; then the stream delivers the
    fill and the position's id. The sell goes out then, not at the next read minutes later."""
    monkeypatch.setattr(da, "AGAIN_S", 0.01)

    def more(r, method, path, body):
        if path.startswith("/v1/positions?"):
            return 200, {"data": [_one_position()] if r.there else []}
        if path.endswith("/close"):
            return 201, {"data": {"id": "c1", "status": "filled", "fill_price": 99.5}}
        return None

    async def scenario():
        hub, (plain, _) = _build(tmp_path, clock, _no_answer(more))
        hub.arms = [plain]
        plain.there = False
        hub.on_book(_book("ETHUSDT", 98.9))
        await _beat()
        assert "ETHUSDT" in plain.unseen
        plain.fail("MFP has ended it")
        ending = asyncio.create_task(plain.stand_down())
        await asyncio.sleep(0.05)
        plain.there = True
        _filled(plain, "ETHUSDT", 98.91)
        clock.ms += 11 * MIN
        await asyncio.sleep(0.5)
        n = len(_closes(plain))
        hub.done.set()
        await asyncio.sleep(0.05)
        ending.cancel()
        return n

    assert asyncio.run(scenario()) == 1


def test_a_close_that_lands_the_account_on_the_floor_is_not_sent_twice(tmp_path, clock, quick):
    """The sell's fill takes the closed balance through the floor, and the position's "closed" event
    is still to come. The failed account must not send that trade a second sell."""

    def answers(r, method, path, body):
        if path.startswith("/v1/positions?"):
            return 200, {"data": []}
        if path.endswith("/close"):
            if len(_closes(r)) > 1:
                return 404, {"error": {"code": "position_not_found"}}
            order = {"id": "c1", "client_order_id": body["client_order_id"]}
            return 201, {"data": order | {"status": "filled", "fill_price": 50.0}}
        return None

    async def scenario():
        hub, (plain, _) = _build(tmp_path, clock, answers)
        hub.arms = [plain]
        hub.on_book(_book("ETHUSDT", 98.9))
        await _beat()
        b = _filled(plain, "ETHUSDT", 98.91)
        pid = plain.positions["ETHUSDT"]["id"]
        clock.ms += 10 * MIN
        for _ in range(50):
            await asyncio.sleep(0.01)
            if _closes(plain):
                break
        sell = _closes(plain)[0][2]["client_order_id"]
        plain.on_account_frame(
            _fill_frame(plain, "ETHUSDT", sell, "sell", b["size"], 40.0, True, fid="c1")
        )
        await asyncio.sleep(0.01)  # the closed event is in the next packet
        gone = {"id": pid, "market_id": "binance|ETHUSDT"}
        plain.on_account_frame(_frame(plain, "position", event="closed", position=gone))
        await asyncio.sleep(0.1)
        return plain

    plain = asyncio.run(scenario())
    assert plain.eval.failed == 1 and len(_closes(plain)) == 1
    assert _log(plain, "position_read") == []


def test_a_due_sell_does_not_wait_for_another_coins_fills_read(tmp_path, clock, quick):
    """ETH is due and its position's id is not known; the one read finds it, and also a position for a
    SOL buy of unknown fate. MFP then holds the fills read back. ETH's sell must not wait for it."""

    def more(r, method, path, body):
        if path.startswith("/v1/positions?"):
            rows = [_one_position("ETHUSDT", "px"), _one_position("SOLUSDT", "py")]
            return 200, {"data": rows}
        if path.endswith("/close"):
            return 201, {"data": {"id": "c1", "status": "filled", "fill_price": 99.5}}
        return None

    async def scenario():
        hub, (plain, _) = _build(tmp_path, clock, _fills_at(98.91, more))
        hub.arms = [plain]
        gate, inner = asyncio.Event(), plain.send

        async def send(method, path, body=None, idem=None, tries=3):
            if path.startswith("/v1/fills"):
                await gate.wait()
                return 429, {}
            return await inner(method, path, body, idem, tries)

        plain.send = send
        hub.on_book(_book("ETHUSDT", 98.9))
        await _beat()
        plain.unseen["SOLUSDT"] = {"t": clock.ms, "cid": f"{plain.prefix}-1-SOLUSDT-b"}
        plain.log("account_down", error="closed None")
        clock.ms += 10 * MIN
        await asyncio.sleep(0.3)
        n = len(_closes(plain))
        gate.set()
        await asyncio.sleep(0.05)
        plain.done.set()
        return n

    assert asyncio.run(scenario()) == 1


def test_the_last_look_closes_the_state_files_trade_when_the_fills_cannot_be_read(
    tmp_path, clock, monkeypatch, capsys
):
    """The state file holds ETH (its position's id not yet saved). MFP shows ETH and also SOL, which
    the state file does not know, and will not let the fills be read. ETH is sold; SOL is left alone
    and named; the stop is not a clean one."""

    async def before():
        hub, (plain, _) = _build(tmp_path, clock, _fills_at(98.91))
        hub.on_book(_book("ETHUSDT", 98.9))
        await _beat()
        assert "ETHUSDT" in plain.held and plain.ids == {}
        for task in plain.closers.values():
            task.cancel()

    asyncio.run(before())
    sent = []

    async def start_rest(self):
        self.http, self.account_id = _Http(), "acct"
        self.symbol_of |= {"binance|ETHUSDT": "ETHUSDT", "binance|SOLUSDT": "SOLUSDT"}

    async def send(self, method, path, body=None, idem=None, tries=3):
        sent.append((method, path.split("?")[0]))
        if path.startswith("/v1/fills"):
            return 429, {}
        if path.startswith("/v1/positions") and method == "GET":
            rows = [_one_position("ETHUSDT", "p1"), _one_position("SOLUSDT", "p9")]
            return 200, {"data": rows}
        if path.startswith("/v1/orders"):
            return 200, {"data": []}
        return 201, {"data": {"status": "filled", "fill_price": 98.0}}

    monkeypatch.setattr(da.DropArm, "start_rest", start_rest)
    monkeypatch.setattr(da.DropArm, "send", send)
    monkeypatch.setattr(da, "LOOK_CLOSE_S", 0.0)
    flat = asyncio.run(da.last_look(KEY, PLAIN, tmp_path))
    said = capsys.readouterr().out
    closes = [p for m, p in sent if p.endswith("/close")]
    assert closes == ["/v1/positions/p1/close"] and flat is False
    assert "COULD NOT READ THE FILLS" in said and "SOLUSDT" in said
