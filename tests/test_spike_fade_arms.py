"""TVB-50 sandbox arms: the far line, the market trigger and the arm table, checked without the venue.

Fixtures: the real Binance VVV 1m bars of the scalp tests (tvb49_vvv_binance_1m.txt) and the real
Binance ETH daily bars the far-line yardstick was fixed from (tvb50_eth_binance_1d.txt).
"""

import asyncio
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from analysis.momentum import spike_fade_arms as arms
from analysis.momentum import spike_fade_sandbox as sb
from analysis.momentum.spike_fade_study import BAR, DAY, MIN, NTR_N, to_15m

REPO = Path(__file__).resolve().parents[1]
ETH = {"market_id": "binance|ETHUSDT", "size_step": 0.001, "min_size": 0.001, "min_notional": 10}
FAR_MARKET = next(a for a in arms.ARMS if a.name == "far_market")
FAR_LIMIT = next(a for a in arms.ARMS if a.name == "far_limit")


@pytest.fixture(scope="module")
def closed():
    bars = pd.read_csv(REPO / "tests" / "golden" / "tvb49_vvv_binance_1m.txt")
    b = to_15m(bars, MIN)
    return {int(r.k): (r.o, r.h, r.l, r.c) for r in b[b["full"]].itertuples()}


@pytest.fixture(scope="module")
def eth_daily():
    return pd.read_csv(REPO / "tests" / "golden" / "tvb50_eth_binance_1d.txt")


# ---------------------------------------------------------------- the far line


def test_a_stress_day_is_the_mean_of_the_top_tenth_of_a_years_daily_ranges(eth_daily):
    before = int(pd.Timestamp("2026-12-19 14:00", tz="UTC").value // 10**6)
    value, days = arms.stress_day(eth_daily, before)
    # the same thing as a plain loop over the 365 whole days before 2026-12-19
    day0 = before - before % DAY
    rows = eth_daily.sort_values("t").reset_index(drop=True)
    ranges = []
    for i in range(1, len(rows)):
        cur, prev = rows.iloc[i], rows.iloc[i - 1]
        if cur.t - prev.t != DAY or not day0 - 365 * DAY <= cur.t < day0:
            continue
        ranges.append((max(cur.h, prev.c) - min(cur.l, prev.c)) / prev.c * 100)
    assert days == len(ranges) == 365
    top = sorted(ranges)[-round(365 * 0.10) :]
    assert len(top) == 36 and value == pytest.approx(np.mean(top))
    # the day in progress never counts, and a year is the most that is read
    assert arms.stress_day(eth_daily, before + 9 * 3_600_000) == (value, days)
    assert arms.stress_day(eth_daily[eth_daily["t"] < day0 - 350 * DAY], before) is None


def test_the_fixed_yardstick_file_is_what_the_daily_bars_give(eth_daily):
    doc = json.loads(arms.YARD_FILE.read_text(encoding="utf-8"))
    assert set(doc["coins"]) == set(sb.COINS) and doc["days_before"] == "2026-12-19"
    before = int(pd.Timestamp(doc["days_before"], tz="UTC").value // 10**6)
    value, days = arms.stress_day(eth_daily, before)
    assert doc["coins"]["ETH"]["stress_day_pct"] == pytest.approx(value, abs=1e-4)
    for c, v in doc["coins"].items():
        assert v["days"] == 365
        assert v["line_pct"] == pytest.approx(0.25 * v["stress_day_pct"], abs=1e-4)
        assert 2.5 < v["line_pct"] < 5.5  # further than the scanner's usual 1% to 1.5%
    assert arms.load_yardstick()["ETHUSDT"] == doc["coins"]["ETH"]["stress_day_pct"]


def test_the_far_line_is_a_quarter_stress_day_from_the_last_close(closed):
    k = max(closed) + BAR
    base = sb.next_lines(closed, k)
    far = arms.far_lines(base, 12.0)
    assert far["th"] == 3.0 and far["prev_c"] == closed[k - BAR][3] == base["prev_c"]
    assert far["up_line"] == pytest.approx(far["prev_c"] * 1.03)
    assert far["dn_line"] == pytest.approx(far["prev_c"] * 0.97)
    assert far["ntr"] == base["ntr"] and far["th_roll"] == base["th"]  # kept, not used
    assert arms.far_lines(None, 12.0) is None  # no line without the bars


def test_a_touch_is_the_mid_at_or_beyond_a_line():
    lines = {"up_line": 3030.0, "dn_line": 2970.0}
    assert arms.touched(2999.5, 3000.5, lines) is None
    assert arms.touched(3029.0, 3030.9, lines) is None  # the ask is through, the mid is not
    assert arms.touched(3029.5, 3030.5, lines) == "sell"  # mid exactly at the upper line
    assert arms.touched(3040.0, 3041.0, lines) == "sell"
    assert arms.touched(2969.5, 2970.5, lines) == "buy"
    assert arms.touched(2950.0, 2951.0, lines) == "buy"


# ---------------------------------------------------------------- the arm table


def test_each_arm_has_its_own_account_and_order_tag():
    accounts = [a.account for a in arms.ARMS]
    assert accounts == ["API Sandbox 3", "API Sandbox 4", "API Sandbox 5"]
    assert sb.ACCOUNT_NAME not in accounts and "API Sandbox 1" not in accounts
    tags = [a.prefix for a in arms.ARMS]
    for t in tags:  # MFP keeps client order ids unique per user, across accounts
        assert not t.startswith(sb.PREFIX) and not sb.PREFIX.startswith(t)
        assert not any(o != t and o.startswith(t) for o in tags)
    assert [(a.rule, a.entry) for a in arms.ARMS] == [
        ("far", "limit"),
        ("far", "market"),
        ("near", "market"),
    ]
    assert sum(len(sb.COINS) * 2 for a in arms.ARMS if a.entry == "limit") <= 20
    near = arms.ARMS[2]
    assert pd.Timestamp(near.until_ms, unit="ms").strftime("%Y-%m-%d %H:%M") == "2026-12-26 03:45"
    assert arms.ARMS[0].until_ms is None and arms.ARMS[1].until_ms is None  # 14 days from start


def test_the_running_arm_keeps_its_account_and_tag(tmp_path):
    r = sb.Runner("fp_test_placeholder", 1, None, out=tmp_path)
    assert (r.account_name, r.prefix) == ("API Sandbox 2", "tvb49")
    assert sb.order_id_for(900_000, "ETHUSDT", "buy") == "tvb49-900000-ETHUSDT-b"
    a = arms.ArmRunner("fp_test_placeholder", FAR_LIMIT, 0, {}, out=tmp_path)
    assert (a.account_name, a.prefix) == ("API Sandbox 3", "tvb50fl")
    assert a.out == tmp_path / "far_limit"  # its own log and state folder


def test_the_run_start_is_kept_so_a_restart_does_not_lengthen_it(tmp_path):
    first = arms.run_start(tmp_path)
    assert arms.run_start(tmp_path) == first
    assert json.loads((tmp_path / "run.json").read_text(encoding="utf-8")) == {"started_ms": first}


# ---------------------------------------------------------------- the limit arm at the far line


def test_the_far_limit_arm_rests_its_orders_at_the_far_line(tmp_path, closed):
    r = arms.ArmRunner("fp_test_placeholder", FAR_LIMIT, 0, {"VVVUSDT": 16.0}, out=tmp_path)
    r.closed = {"VVVUSDT": closed}
    k = max(closed) + BAR
    ln = r.lines_for("VVVUSDT", k)
    assert ln["th"] == 4.0
    market = {
        "market_id": "binance|VVVUSDT",
        "size_step": 0.01,
        "min_size": 0.01,
        "min_notional": 10,
    }
    orders, skips = sb.plan_bar(k, {"VVVUSDT": ln}, {}, set(), {"VVVUSDT": market}, r.prefix)
    assert skips == [] and [o["side"] for o in orders] == ["buy", "sell"]
    buy, sell = orders
    assert buy["limit_price"] == sb.limit_price(ln["dn_line"]) < ln["prev_c"] * 0.961
    assert sell["limit_price"] == sb.limit_price(ln["up_line"]) > ln["prev_c"] * 1.039
    assert buy["client_order_id"] == f"tvb50fl-{k}-VVVUSDT-b"
    assert buy["time_in_force"] == "gtd" and buy["gtd_expires_at"] == k + BAR - 2_000


# ---------------------------------------------------------------- the market arm
#
# The venue is replaced by a recorder, as in the TVB-49 tests: frames are fed in by hand in the shape
# MFP's AsyncAPI gives, and every request the arm would send is captured instead of sent.


def _arm(tmp_path, calls, arm=FAR_MARKET):
    r = arms.ArmRunner(
        "fp_test_placeholder", arm, sb.now_ms() + DAY, {"ETHUSDT": 12.0}, out=tmp_path
    )
    r.account_id = "acct4"
    r.markets = {"ETHUSDT": ETH}
    r.symbol_of = {"binance|ETHUSDT": "ETHUSDT"}

    async def send(method, path, body=None, idem=None, tries=3):
        body = body() if callable(body) else body
        calls.append((method, path, body, idem, tries))
        return 201, {"data": {"id": "o1", "status": "pending"}}

    r.send = send
    now = sb.now_ms()
    r.k = now - now % BAR
    r.lines = {"ETHUSDT": {"prev_c": 3000.0, "th": 1.0, "up_line": 3030.0, "dn_line": 2970.0}}
    return r


def _book(bid, ask):
    return {
        "symbol": "ETHUSDT",
        "bids": [{"px": str(bid)}],
        "asks": [{"px": str(ask)}],
        "time": sb.now_ms(),
    }


def _frame(kind, **fields):
    return {"type": kind, "seq": 1, "time": sb.now_ms(), "account_id": "acct4", **fields}


def _log(tmp_path, arm, kind):
    rows = []
    for f in sorted((tmp_path / arm.name).glob("log-*.jsonl")):
        rows += [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines()]
    return [r for r in rows if r["kind"] == kind]


def test_a_touch_sends_one_market_order_and_the_fill_starts_the_timed_close(tmp_path, monkeypatch):
    monkeypatch.setattr(sb, "HOLD_MIN", 0)
    calls = []

    async def scenario():
        r = _arm(tmp_path, calls)
        r.on_account_frame(
            _frame("snapshot", account={"balance": 100000.0}, orders=[], positions=[])
        )
        await asyncio.sleep(0)
        r.on_book(_book(2999.5, 3000.5))  # between the lines: nothing
        assert calls == []
        r.on_book(_book(2969.0, 2970.0))  # the mid is through the lower line: fade it, buy
        assert "ETHUSDT" in r.pending
        r.on_book(_book(2960.0, 2961.0))  # still through it: the bar's one touch is spent
        await asyncio.sleep(0.01)
        orders = [c for c in calls if c[1] == "/v1/orders"]
        assert len(orders) == 1
        # the fill arrives on the account stream, as MFP sends it: position, then fill
        position = {"id": "p1", "market_id": "binance|ETHUSDT", "side": "long", "size": 0.168}
        r.on_account_frame(_frame("position", event="opened", position=position))
        cid = orders[0][2]["client_order_id"]
        fill = {"id": "f1", "client_order_id": cid, "market_id": "binance|ETHUSDT", "side": "buy"}
        r.on_account_frame(_frame("fill", fill={**fill, "reduce_only": False, "time": sb.now_ms()}))
        assert "ETHUSDT" in r.held
        r.on_book(_book(3035.0, 3036.0))  # the upper line while the coin is held: logged, skipped
        for _ in range(40):
            await asyncio.sleep(0.01)
        return r

    r = asyncio.run(scenario())
    method, path, body, idem, tries = next(c for c in calls if c[1] == "/v1/orders")
    assert (method, tries) == ("POST", 1)  # sent once, never retried
    assert body == {
        "client_order_id": f"tvb50fm-{r.k}-ETHUSDT-b",
        "account_id": "acct4",
        "type": "market",
        "market_id": "binance|ETHUSDT",
        "side": "buy",
        "size": 0.168,  # $500 at the 2,970 line, floored to the step: the paired limit's size
        "leverage": 1,
        "margin_mode": "cross",
        "expected_price": 2960.5,  # the mid when the request left, not when the line was touched
    }
    assert idem == body["client_order_id"]
    assert len([c for c in calls if c[1] == "/v1/orders"]) == 1  # no second entry while held
    closes = [c for c in calls if c[1] == "/v1/positions/p1/close"]
    assert len(closes) == 1 and closes[0][2]["type"] == "market"
    assert r.pending == set()
    touches = _log(tmp_path, FAR_MARKET, "touch")
    assert [(t["side"], t["line"], t["why"]) for t in touches] == [
        ("buy", 2970.0, None),
        ("sell", 3030.0, "holds a position"),
    ]
    sent = _log(tmp_path, FAR_MARKET, "market_sent")[0]
    assert (sent["b"], sent["a"], sent["line"], sent["status"]) == (2960.0, 2961.0, 2970.0, 201)


def test_a_touch_is_not_traded_when_the_arm_is_halted_over_or_off_the_bar(tmp_path):
    calls = []

    async def scenario():
        r = _arm(tmp_path, calls)
        r.on_book(_book(2969.0, 2970.0))  # the account has not been read yet
        r.on_account_frame(
            _frame("snapshot", account={"balance": 100000.0}, orders=[], positions=[])
        )
        await asyncio.sleep(0)
        r.halted = True
        r.on_book(_book(3030.0, 3031.0))  # loss limit reached
        r.halted = False
        r.k -= BAR  # the lines belong to the bar that just ended
        r.fired.clear()
        r.on_book(_book(2969.0, 2970.0))
        r.k += BAR
        r.live = False  # the arm's last bar is behind it
        r.on_book(_book(2969.0, 2970.0))
        await asyncio.sleep(0.01)
        return r

    asyncio.run(scenario())
    assert calls == []
    assert [t["why"] for t in _log(tmp_path, FAR_MARKET, "touch")] == [
        "account not read yet",
        "loss limit",
        "the arm is over",
    ]  # lines of a bar that has ended log no touch at all


def test_a_refused_market_order_is_logged_and_frees_the_coin(tmp_path):
    calls = []

    async def scenario():
        r = _arm(tmp_path, calls)

        async def refuse(method, path, body=None, idem=None, tries=3):
            calls.append(body() if callable(body) else body)
            return 422, {"error": {"code": "cooldown", "rule_id": "order-cooldown"}}

        r.send = refuse
        r.on_account_frame(
            _frame("snapshot", account={"balance": 100000.0}, orders=[], positions=[])
        )
        await asyncio.sleep(0)
        r.on_book(_book(3030.0, 3031.0))
        await asyncio.sleep(0.01)
        return r

    r = asyncio.run(scenario())
    assert len(calls) == 1 and calls[0]["side"] == "sell" and r.pending == set()
    sent = _log(tmp_path, FAR_MARKET, "market_sent")[0]
    assert (sent["status"], sent["code"], sent["rule"]) == (422, "cooldown", "order-cooldown")


def test_a_limit_arm_never_sends_a_market_entry(tmp_path):
    calls = []

    async def scenario():
        r = _arm(tmp_path, calls, FAR_LIMIT)
        r.on_account_frame(
            _frame("snapshot", account={"balance": 100000.0}, orders=[], positions=[])
        )
        await asyncio.sleep(0)
        r.on_book(_book(2960.0, 2961.0))
        await asyncio.sleep(0.01)
        return r

    r = asyncio.run(scenario())
    assert calls == [] and r.top["ETHUSDT"] == (2960.0, 2961.0)  # the book is still recorded


# ---------------------------------------------------------------- the shared market side


def test_the_hub_feeds_every_arm_from_one_copy_of_the_bars(tmp_path):
    calls = []

    async def scenario():
        a, b = _arm(tmp_path, calls), _arm(tmp_path, calls, FAR_LIMIT)
        hub = arms.Hub("fp_test_placeholder", [a, b], None, out=tmp_path)
        assert a.closed is hub.closed and b.closed is hub.closed
        hub.take_candle(
            {
                "symbol": "ETHUSDT",
                "interval": "15m",
                "openTime": 900_000,
                "closeTime": 1_799_999,
                "open": "1",
                "high": "2",
                "low": "0.5",
                "close": "1.5",
                "isFinal": True,
            }
        )
        assert a.closed["ETHUSDT"][900_000] == (1.0, 2.0, 0.5, 1.5)

        def broken(e):
            raise RuntimeError("one arm's fault")

        a.on_book = broken
        hub.on_book(_book(2999.5, 3000.5))  # the broken arm does not stop the other one's book
        return hub, b

    hub, b = asyncio.run(scenario())
    assert b.top["ETHUSDT"] == (2999.5, 3000.5) and hub.errors == 1
    assert _log(tmp_path, arms.Arm("feed", "", "", "", ""), "arm_error")[0]["arm"] == "far_market"


def test_an_arm_winds_down_once_its_orders_and_positions_are_gone(tmp_path):
    async def scenario():
        r = _arm(tmp_path, [])
        await r.wind_down()
        return r

    r = asyncio.run(scenario())
    assert r.done.is_set() and len(_log(tmp_path, FAR_MARKET, "end")) == 1


def test_the_hub_applies_a_clock_jump_and_ignores_network_noise(tmp_path, monkeypatch):
    monkeypatch.setitem(sb.CLOCK, "offset_ms", 0)

    async def scenario():
        hub = arms.Hub("fp_test_placeholder", [], None, out=tmp_path)
        await hub.sync_clock()  # no market socket yet: nothing to ask
        hub.ws_market = object()
        ahead = {"ms": 40}

        async def ask(ws, method, payload=None, timeout=15.0):
            assert method == "ping"
            return sb.now_ms() + ahead["ms"]

        hub.ask_stream = ask
        await hub.sync_clock()
        small = sb.CLOCK["offset_ms"]
        ahead["ms"] = 1950  # Windows moved this computer's clock by two seconds
        await hub.sync_clock()
        return small, sb.CLOCK["offset_ms"]

    small, moved = asyncio.run(scenario())
    assert small == 0 and 1900 <= moved <= 2000


# ---------------------------------------------------------------- an arm in trouble
#
# The three paths the venue review of 2026-12-19 found: a fills read MFP will not answer, a position
# frame replayed after a reconnect, and an arm that fails while the others run on.


def test_a_fills_read_mfp_will_not_answer_is_asked_again_and_does_not_stop_the_arm(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(sb, "ADOPT_RETRY_S", 0.01)
    calls = []
    fill = {
        "id": "f1",
        "market_id": "binance|ETHUSDT",
        "client_order_id": f"{FAR_MARKET.prefix}-1797000000000-ETHUSDT-b",
        "side": "buy",
        "reduce_only": False,
        "settled_at": sb.now_ms(),
    }
    answers = [(429, {}), (200, {"data": [fill]})]

    async def scenario():
        r = _arm(tmp_path, calls)

        async def send(method, path, body=None, idem=None, tries=3):
            calls.append(method)
            return answers.pop(0) if method == "GET" else (201, {"data": {"status": "filled"}})

        r.send = send
        position = {"id": "p1", "market_id": "binance|ETHUSDT", "symbol": "ETH", "side": "long"}
        r.on_account_frame(
            _frame("snapshot", account={"balance": 100000.0}, orders=[], positions=[position])
        )
        await asyncio.sleep(0)
        first = (r.failure, r.ready.is_set(), set(r.unverified), dict(r.held), r.blocked("ETHUSDT"))
        await asyncio.sleep(0.1)
        return r, first

    r, first = asyncio.run(scenario())
    # the read was refused: the arm lives on, the coin is not traded and not yet managed
    assert first[1:] == (True, {"ETHUSDT"}, {}, "holds a position") and not first[0]
    # the next read works: the position is adopted and gets its timed close
    assert (
        not r.failure
        and r.unverified == set()
        and r.held["ETHUSDT"]["cid"] == fill["client_order_id"]
    )
    assert calls == ["GET", "GET"]
    assert len(_log(tmp_path, FAR_MARKET, "adopt_deferred")) == 1
    assert len(_log(tmp_path, FAR_MARKET, "adopted")) == 1


def test_a_replayed_position_frame_does_not_change_what_the_arm_holds(tmp_path):
    async def scenario():
        r = _arm(tmp_path, [])
        closed_frame = {"id": "p1", "market_id": "binance|ETHUSDT", "status": "closed"}
        r.positions["ETHUSDT"] = {"id": "p2"}  # the position the snapshot gave
        r.held["ETHUSDT"] = {"cid": "c2", "side": "buy", "fill_time": 1, "due": 2}
        r.on_account_frame(_frame("position", event="closed", replay=True, position=closed_frame))
        after_replay = ("ETHUSDT" in r.positions, "ETHUSDT" in r.held)
        r.on_account_frame(_frame("position", event="closed", position=closed_frame))
        return after_replay, ("ETHUSDT" in r.positions, "ETHUSDT" in r.held)

    after_replay, after_live = asyncio.run(scenario())
    assert after_replay == (True, True) and after_live == (False, False)


def test_an_arm_that_fails_is_stood_down_at_once_from_what_it_already_knows(tmp_path):
    calls = []

    async def scenario():
        r = _arm(tmp_path, calls, FAR_LIMIT)
        hub = arms.Hub("fp_test_placeholder", [r], None, out=tmp_path)
        r.orders = {"o7": {"symbol": "ETHUSDT", "side": "buy", "cid": "c7"}}
        r.positions = {"ETHUSDT": {"id": "p1"}, "SOLUSDT": {"id": "p2"}}
        r.held = {"ETHUSDT": {"cid": "c1", "side": "buy", "fill_time": 1, "due": 2}}
        r.top = {"ETHUSDT": (2999.0, 3001.0), "SOLUSDT": (100.0, 100.1)}
        watcher = asyncio.create_task(hub.watch(r))
        r.fail("the account could not be read")
        await asyncio.wait_for(watcher, 2)
        return r

    r = asyncio.run(scenario())
    methods = [c[0] for c in calls]
    assert "GET" not in methods and methods.count("DELETE") == 1
    close = next(c for c in calls if c[0] == "POST")
    assert close[1] == "/v1/positions/p1/close" and close[4] == 1
    assert close[2]["type"] == "market" and close[2]["expected_price"] == 3000.0
    assert not r.live and list(r.positions) == ["SOLUSDT"] and r.held == {}
    down = _log(tmp_path, FAR_LIMIT, "stand_down")[0]
    assert (down["cancelled"], down["closed"], down["left"]) == (1, 1, ["SOLUSDT"])


def test_a_server_error_on_a_market_entry_is_not_read_as_a_refusal(tmp_path, monkeypatch):
    monkeypatch.setattr(arms, "FILL_WAIT_S", 0.5)
    calls = []

    async def scenario():
        r = _arm(tmp_path, calls)

        async def unsure(method, path, body=None, idem=None, tries=3):
            calls.append(body() if callable(body) else body)
            return 503, {}

        r.send = unsure
        r.on_account_frame(
            _frame("snapshot", account={"balance": 100000.0}, orders=[], positions=[])
        )
        await asyncio.sleep(0)
        r.on_book(_book(3030.0, 3031.0))
        await asyncio.sleep(0.05)
        waiting = set(r.pending)
        await asyncio.sleep(0.7)
        return r, waiting

    r, waiting = asyncio.run(scenario())
    # the order may have gone through: the coin stays blocked while a fill is awaited, then is freed
    assert waiting == {"ETHUSDT"} and r.pending == set() and len(calls) == 1
    assert len(_log(tmp_path, FAR_MARKET, "market_unconfirmed")) == 1


# ---------------------------------------------------------------- the REST call both runners share


class _Http:
    def __init__(self, statuses):
        self.statuses, self.sent = list(statuses), []

    async def request(self, method, path, json=None, headers=None):
        self.sent.append(json)
        status = self.statuses.pop(0)

        class R:
            status_code = status
            headers = {"Retry-After": "0"}

            @staticmethod
            def json():
                return {"data": {}}

        return R


def test_a_market_entry_is_built_as_it_leaves_and_is_not_retried(tmp_path, monkeypatch):
    monkeypatch.setattr(sb, "SPACING_S", 0.0)

    async def scenario():
        r = sb.Runner("fp_test_placeholder", 1, None, out=tmp_path)
        r.http = _Http([503, 503, 201])
        n = iter(range(10))
        once = await r.send("POST", "/v1/orders", lambda: {"n": next(n)}, idem="a", tries=1)
        again = await r.send(
            "POST", "/v1/orders", {"fixed": True}, idem="b"
        )  # the default: 3 tries
        return r.http.sent, once[0], again[0]

    sent, once, again = asyncio.run(scenario())
    assert once == 503 and again == 201
    assert sent == [{"n": 0}, {"fixed": True}, {"fixed": True}]
    assert NTR_N == 20  # the bars the hub must hold before a line exists
