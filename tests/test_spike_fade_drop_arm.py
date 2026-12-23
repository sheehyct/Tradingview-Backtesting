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


def _fill_frame(r, s, cid, side, size, price, reduce_only=False):
    fill = {
        "id": f"f-{cid}",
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
        clock.ms += BAR  # the next bar, trades still held
        _bar(plain, clock)
        hub.on_book(_book("ETHUSDT", 98.9))
        await _beat()
        assert len(_orders(plain)) == 3
        first = [r["due"] for r in plain.readings.values()]
        assert len(first) == 5
        plain.lines = {}  # the prices ten minutes on are not new alerts here
        for mid, s in zip((99.4, 98.9, 98.0, 97.0), COINS[:4], strict=True):
            hub.on_book(_book(s, mid))
        plain.take_readings()  # the first bar's four are due, the new one is not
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
            await plain.ask_position("ETHUSDT")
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
        plain.pending = set()
        await asyncio.wait_for(ending, 5)
        return plain

    plain = asyncio.run(scenario())
    assert sorted(closed) == ["p1-ETHUSDT", "p9"] and not any("foreign" in p for p in tries)
    assert _log(plain, "stand_down")[-1]["left"] == []


def test_an_entry_the_stream_has_not_shown_keeps_its_slot(tmp_path, clock, monkeypatch):
    monkeypatch.setattr(arms, "FILL_WAIT_S", 0.0)

    async def scenario():
        hub, (plain, _) = _build(tmp_path, clock)
        for s in ("ETHUSDT", "SOLUSDT", "XRPUSDT"):
            hub.on_book(_book(s, 98.9))
        await _beat()
        assert plain.pending == set() and len(plain.unseen) == 3  # answered, not on the stream yet
        assert plain.blocked("ADAUSDT") == "3 trades open"
        assert plain.blocked("ETHUSDT") == "holds a position"
        ended = {"market_id": "binance|SOLUSDT", "client_order_id": f"{plain.prefix}-1-SOLUSDT-b"}
        plain.on_account_frame(_frame(plain, "order", event="rejected", order=ended))
        assert plain.blocked("ADAUSDT") is None
        _filled(plain, "ETHUSDT", 98.91)
        assert set(plain.unseen) == {"XRPUSDT"} and "ETHUSDT" in plain.held
        clock.ms += da.UNSEEN_MS  # a live stream silent on it for so long: it never was a trade
        assert plain.blocked("ADAUSDT") is None and plain.unseen == {}

    asyncio.run(scenario())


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
        plain.on_account_frame(_frame(plain, "account", account={"balance": 97_001.0}))
        assert plain.blocked("ETHUSDT") is None
        plain.on_account_frame(_frame(plain, "account", account={"balance": 96_999.0}))
        return plain.blocked("ETHUSDT")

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
    assert "drops_switch: 3 drop alerts, 1 traded" in text and "Loss switch: on 1 times" in text
