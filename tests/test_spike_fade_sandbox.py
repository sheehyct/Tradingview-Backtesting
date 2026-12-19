"""TVB-49 sandbox runner: the parts that decide what is sent, checked without the venue.

Fixture: the real Binance VVV 1m bars used by the scalp tests (tvb49_vvv_binance_1m.txt).
"""

from pathlib import Path

import pandas as pd
import pytest

from analysis.momentum import spike_fade_sandbox as sb
from analysis.momentum.spike_fade_study import BAR, MIN, MIN_PCT, MULT, NTR_N, scanner_lines, to_15m

REPO = Path(__file__).resolve().parents[1]
MARKET = {"market_id": "binance|VVVUSDT", "size_step": 0.01, "min_size": 0.01, "min_notional": 10}


@pytest.fixture(scope="module")
def b15():
    bars = pd.read_csv(REPO / "tests" / "golden" / "tvb49_vvv_binance_1m.txt")
    b = to_15m(bars, MIN)
    return b[b["full"]].reset_index(drop=True)


@pytest.fixture(scope="module")
def closed(b15):
    return {int(r.k): (r.o, r.h, r.l, r.c) for r in b15.itertuples()}


def test_lines_match_the_study_and_a_plain_loop(b15, closed):
    study = scanner_lines(b15).dropna(subset=["up_line"])
    assert len(study) >= 5
    for row in study.itertuples():
        got = sb.next_lines(closed, int(row.k))
        assert got["up_line"] == pytest.approx(row.up_line, rel=1e-12)
        assert got["dn_line"] == pytest.approx(row.dn_line, rel=1e-12)
    k = int(study.iloc[-1].k)
    ranges = []
    for i in range(1, NTR_N + 1):
        _, h, lo, _ = closed[k - i * BAR]
        prev_close = closed[k - (i + 1) * BAR][3]
        ranges.append((max(h, prev_close) - min(lo, prev_close)) / prev_close * 100)
    th = max(MIN_PCT, MULT * sum(ranges) / NTR_N)
    last_close = closed[k - BAR][3]
    got = sb.next_lines(closed, k)
    assert got["up_line"] == pytest.approx(last_close * (1 + th / 100))
    assert got["dn_line"] == pytest.approx(last_close * (1 - th / 100))


def test_lines_need_no_bar_of_the_new_bar_and_refuse_a_gap(b15, closed):
    k = int(b15.iloc[-1].k) + BAR  # the bar that has not printed yet
    assert sb.next_lines(closed, k) is not None
    holed = dict(closed)
    del holed[k - 7 * BAR]
    assert sb.next_lines(holed, k) is None


def test_size_is_floored_to_the_step_and_small_orders_are_refused():
    assert sb.order_size(500, 27.7, 0.01, 0.01, 10) == 18.05
    assert sb.order_size(500, 3000.0, 0.001, 0.001, 10) == 0.166
    assert sb.order_size(500, 0.00001234, 1.0, 1.0, 10) == 40518638.0
    assert sb.order_size(5, 27.7, 0.01, 0.01, 10) is None
    assert sb.order_size(500, 90000.0, 0.01, 0.01, 10) is None


def test_a_bar_gets_a_buy_below_and_a_sell_above(b15, closed):
    k = int(b15.iloc[-1].k) + BAR
    ln = sb.next_lines(closed, k)
    mid = ln["prev_c"]
    orders, skips = sb.plan_bar(
        k, {"VVVUSDT": ln}, {"VVVUSDT": (mid - 0.001, mid + 0.001)}, set(), {"VVVUSDT": MARKET}
    )
    assert skips == []
    buy, sell = orders
    assert (buy["side"], sell["side"]) == ("buy", "sell")
    assert buy["limit_price"] < mid < sell["limit_price"]
    assert buy["limit_price"] == pytest.approx(ln["dn_line"], rel=1e-9)
    for o in orders:
        assert o["type"] == "limit" and o["time_in_force"] == "gtd"
        assert o["gtd_expires_at"] == k + BAR - sb.GTD_MARGIN_MS < k + BAR
        assert o["leverage"] == 1 and o["margin_mode"] == "cross"
        assert 490 < o["size"] * o["limit_price"] <= 500
        assert "marketable_limit_acknowledged" not in o and "stop_loss_price" not in o
    assert buy["client_order_id"] != sell["client_order_id"]
    assert buy["client_order_id"] == sb.order_id_for(k, "VVVUSDT", "buy")


def test_no_order_through_a_crossed_line_on_a_held_coin_or_without_bars(b15, closed):
    k = int(b15.iloc[-1].k) + BAR
    ln = sb.next_lines(closed, k)
    crossed = (ln["dn_line"] - 0.02, ln["dn_line"] - 0.01)  # the ask is already under the buy line
    orders, skips = sb.plan_bar(
        k, {"VVVUSDT": ln}, {"VVVUSDT": crossed}, set(), {"VVVUSDT": MARKET}
    )
    assert [o["side"] for o in orders] == ["sell"]
    assert skips == [{"symbol": "VVVUSDT", "side": "buy", "why": "line already crossed"}]
    orders, skips = sb.plan_bar(k, {"VVVUSDT": ln}, {}, {"VVVUSDT"}, {"VVVUSDT": MARKET})
    assert orders == [] and skips[0]["why"] == "holds a position"
    orders, skips = sb.plan_bar(k, {"VVVUSDT": None}, {}, set(), {"VVVUSDT": MARKET})
    assert orders == [] and skips[0]["why"] == "bars missing"


def test_the_book_is_recorded_only_near_a_line():
    ln = {"dn_line": 99.0, "up_line": 101.0}
    assert not sb.near_a_line(99.99, 100.01, ln)
    assert sb.near_a_line(99.20, 99.22, ln)
    assert sb.near_a_line(100.75, 100.77, ln)
    assert sb.near_a_line(98.0, 98.1, ln)


def test_only_a_sandbox_key_is_accepted(tmp_path, monkeypatch):
    monkeypatch.setenv("MFP_SANDBOX_KEY", "fp_live_not_a_real_key")
    with pytest.raises(SystemExit, match="sandbox only"):
        sb.load_key(tmp_path / "none")
    monkeypatch.delenv("MFP_SANDBOX_KEY")
    with pytest.raises(SystemExit, match="No sandbox key"):
        sb.load_key(tmp_path / "none")
    path = tmp_path / "key"
    path.write_text("fp_test_placeholder\n", encoding="utf-8")
    assert sb.load_key(path) == "fp_test_placeholder"


def test_the_runner_can_only_reach_the_sandbox():
    assert sb.REST == "https://sandbox.myfundedperpetuals.com"
    assert sb.ACCOUNT_STREAM.endswith("/v1/sandbox/stream")
    assert sb.ACCOUNT_NAME == "API Sandbox 2"
    assert len(sb.COINS) * 2 <= 20  # MFP: 20 resting orders an account


# ---------------------------------------------------------------- the fill-to-close sequence
#
# The venue is replaced by a recorder: frames are fed in by hand in the shape MFP's AsyncAPI gives,
# and every request the runner would send is captured instead of sent.


def _runner(tmp_path, calls, fills=()):
    r = sb.Runner("fp_test_placeholder", 1, None, out=tmp_path)
    r.account_id = "acct"
    r.symbol_of = {"binance|ETHUSDT": "ETHUSDT", "binance|SOLUSDT": "SOLUSDT"}

    async def send(method, path, body=None, idem=None):
        calls.append((method, path, body, idem))
        if path.startswith("/v1/fills"):
            return 200, {"data": list(fills)}
        return 201, {"data": {"id": "x", "status": "filled"}}

    r.send = send
    return r


def _order(oid, cid, side):
    return {
        "id": oid,
        "client_order_id": cid,
        "market_id": "binance|ETHUSDT",
        "side": side,
        "status": "resting",
    }


def _frame(kind, **fields):
    return {"type": kind, "seq": 1, "time": sb.now_ms(), "account_id": "acct", **fields}


def test_a_fill_cancels_the_other_side_and_closes_on_the_timer(tmp_path, monkeypatch):
    import asyncio

    monkeypatch.setattr(sb, "HOLD_MIN", 0)
    calls = []

    async def scenario():
        r = _runner(tmp_path, calls)
        r.on_account_frame(
            _frame("snapshot", account={"balance": 100000.0}, orders=[], positions=[])
        )
        await asyncio.sleep(0)
        assert r.ready.is_set() and r.start_balance == 100000.0
        k = 1_800_000_000_000
        buy, sell = sb.order_id_for(k, "ETHUSDT", "buy"), sb.order_id_for(k, "ETHUSDT", "sell")
        r.on_account_frame(_frame("order", event="created", order=_order("o-buy", buy, "buy")))
        r.on_account_frame(_frame("order", event="created", order=_order("o-sell", sell, "sell")))
        assert set(r.orders) == {"o-buy", "o-sell"}
        r.top["ETHUSDT"] = (2999.5, 3000.5)
        position = {"id": "p1", "market_id": "binance|ETHUSDT", "side": "long", "size": 0.166}
        r.on_account_frame(_frame("position", event="opened", position=position))
        fill = {"id": "f1", "client_order_id": buy, "market_id": "binance|ETHUSDT", "side": "buy"}
        r.on_account_frame(_frame("fill", fill={**fill, "reduce_only": False, "time": sb.now_ms()}))
        r.on_account_frame(_frame("order", event="filled", order=_order("o-buy", buy, "buy")))
        assert "ETHUSDT" in r.held and set(r.orders) == {"o-sell"}
        for _ in range(20):
            await asyncio.sleep(0.01)
        return r

    r = asyncio.run(scenario())
    assert ("DELETE", "/v1/orders/o-sell", None, None) in calls
    closes = [c for c in calls if c[0] == "POST"]
    assert len(closes) == 1
    method, path, body, idem = closes[0]
    assert path == "/v1/positions/p1/close"
    assert body["type"] == "market" and body["expected_price"] == 3000.0
    assert idem == body["client_order_id"] and not idem.startswith(sb.PREFIX + "-")
    saved = (tmp_path / "state.json").read_text(encoding="utf-8")
    assert "ETHUSDT" in saved  # the hold survives a restart until the position event clears it
    r.on_account_frame(
        _frame("position", event="closed", position={"id": "p1", "market_id": "binance|ETHUSDT"})
    )
    assert r.held == {} and r.positions == {}


def test_a_close_fill_does_not_start_a_new_hold(tmp_path):
    import asyncio

    calls = []

    async def scenario():
        r = _runner(tmp_path, calls)
        r.on_account_frame(_frame("snapshot", account={"balance": 1.0}, orders=[], positions=[]))
        await asyncio.sleep(0)
        fill = {"id": "f2", "market_id": "binance|ETHUSDT", "side": "sell", "reduce_only": True}
        r.on_account_frame(
            _frame("fill", fill={**fill, "client_order_id": sb.PREFIX + "x0-anything"})
        )
        r.on_account_frame(
            _frame(
                "fill", replay=True, fill={**fill, "client_order_id": sb.PREFIX + "-1-ETHUSDT-b"}
            )
        )
        return r

    assert asyncio.run(scenario()).held == {}


def test_someone_elses_order_or_position_stops_the_runner(tmp_path):
    import asyncio

    foreign = {
        "id": "o9",
        "client_order_id": "manual",
        "market_id": "binance|ETHUSDT",
        "symbol": "ETHUSDT",
    }
    r = _runner(tmp_path, [])
    with pytest.raises(sb.Fatal, match="did not create"):
        r.adopt_snapshot(_frame("snapshot", account={}, orders=[foreign], positions=[]))

    position = {"id": "p7", "market_id": "binance|SOLUSDT", "side": "short", "symbol": "SOLUSDT"}

    async def scenario(fills):
        runner = _runner(tmp_path / str(len(fills)), [], fills)
        runner.on_account_frame(_frame("snapshot", account={}, orders=[], positions=[position]))
        for _ in range(5):
            await asyncio.sleep(0)
        return runner

    stranger = asyncio.run(scenario([]))
    assert stranger.failure and "did not open" in stranger.failure and not stranger.ready.is_set()
    own = {"id": "f3", "market_id": "binance|SOLUSDT", "side": "sell", "reduce_only": False}
    own = {**own, "client_order_id": sb.order_id_for(1, "SOLUSDT", "sell"), "time": sb.now_ms()}
    adopted = asyncio.run(scenario([own]))
    assert adopted.failure is None and adopted.ready.is_set() and "SOLUSDT" in adopted.held


def test_rest_fills_are_read_newest_first_and_timed_by_settlement(tmp_path):
    import asyncio

    old = {"market_id": "binance|SOLUSDT", "reduce_only": False, "client_order_id": "manual"}
    new = {**old, "client_order_id": sb.order_id_for(2, "SOLUSDT", "buy"), "settled_at": 123}
    close = {**old, "reduce_only": True, "client_order_id": "tvb49x0-1-x"}
    r = _runner(tmp_path, [], fills=[close, new, {**old, "settled_at": 99}])
    ours = asyncio.run(r.our_entry_fills())
    assert ours["SOLUSDT"]["time"] == 123
    r = _runner(tmp_path / "b", [], fills=[{**old, "settled_at": 200}, new])
    assert asyncio.run(r.our_entry_fills()) == {}  # the newest opening fill is someone else's
