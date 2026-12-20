"""TVB-51 exit replay: rules read on paths written by hand, then one trade from log rows.

No venue and no price history. A path is (seconds after the fill, open result in %).
"""

from analysis.momentum import spike_fade_exit_replay as rp

K = 1_797_700_500_000  # a 15m bar open
T = K + 60_000
MIN = 60_000

# down first, up to +0.4, back to +0.05, then out at +0.6 on the timer
PATH = [(5, -0.3), (60, 0.25), (120, 0.4), (200, 0.15), (300, 0.05), (590, 0.6)]
AS_RUN = 0.6


def _rule(**kw):
    return rp.Rule("x", **kw)


def test_excursions_are_the_high_and_low_of_the_path_with_their_times():
    ex = rp.excursion(PATH)
    assert (ex["best"], ex["best_s"]) == (0.6, 590) and (ex["worst"], ex["worst_s"]) == (-0.3, 5)
    assert ex["ticks"] == 6 and ex["gap_s"] == 290  # 300 s to 590 s with no book
    assert rp.excursion([]) is None


def test_a_lock_fires_only_after_the_arm_level_and_fills_at_the_first_price_through_it():
    # armed at 120 s (+0.4 >= 0.3); the stop at +0.2 is met by +0.15 at 200 s, which is what it gets
    assert rp.apply_rule(PATH, AS_RUN, _rule(arm=0.3, lock=0.2)) == (0.15, 200, "lock")
    # armed at 60 s (+0.25); a stop at breakeven is never reached, so the timed exit stands
    assert rp.apply_rule(PATH, AS_RUN, _rule(arm=0.2, lock=0.0)) == (AS_RUN, 600, "time")
    # never armed: the early -0.3 is not a stop for a lock rule
    assert rp.apply_rule(PATH, AS_RUN, _rule(arm=0.7, lock=0.5)) == (AS_RUN, 600, "time")


def test_a_stop_cannot_fire_on_the_tick_that_arms_it():
    path = [(1, 0.3), (2, 0.1)]
    assert rp.apply_rule(path, 0.0, _rule(arm=0.3, lock=0.3)) == (0.1, 2, "lock")
    assert rp.apply_rule(path[:1], 0.0, _rule(arm=0.3, lock=0.3)) == (0.0, 600, "time")


def test_a_trail_follows_the_highest_point_since_entry():
    # peak +0.4 at 120 s, the trail 0.15 under it is +0.25: +0.15 at 200 s is through it
    assert rp.apply_rule(PATH, AS_RUN, _rule(arm=0.2, trail=0.15)) == (0.15, 200, "lock")
    # a 0.4 trail is never reached (lowest after arming is +0.05 against a +0.0 stop)
    assert rp.apply_rule(PATH, AS_RUN, _rule(arm=0.2, trail=0.4)) == (AS_RUN, 600, "time")


def test_a_target_keeps_a_jump_past_it_and_a_stop_loss_pays_one():
    assert rp.apply_rule(PATH, AS_RUN, _rule(target=0.3)) == (0.4, 120, "target")
    assert rp.apply_rule(PATH, AS_RUN, _rule(stop=-0.25)) == (-0.3, 5, "stop")
    assert rp.apply_rule(PATH, AS_RUN, _rule(stop=-0.5)) == (AS_RUN, 600, "time")


def _fill(cid, price, t, reduce_only=False):
    return {
        "kind": "fill",
        "ts": t,
        "id": f"f-{cid}-{t}",
        "client_order_id": cid,
        "market_id": "binance|ETHUSDT",
        "price": price,
        "size": 0.25,
        "fee": 0.15,
        "time": t,
        "reduce_only": reduce_only,
    }


def _top(t, bid, ask):
    return {"kind": "top", "ts": 0, "s": "ETHUSDT", "t": t, "b": bid, "a": ask}


def test_a_sell_is_valued_at_the_ask_and_a_probe_trade_is_left_out():
    cid = f"tvb50nm-{K}-ETHUSDT-s"
    probe = "tvb50nm-7-ETHUSDT-s"
    rows = [
        _fill(cid, 2000.0, T),
        _top(T - 1000, 1990.0, 1991.0),  # before the fill: not on the path
        _top(T + 10_000, 2009.0, 2010.0),  # the ask is 0.5% against the short
        _top(T + 2 * MIN, 1989.0, 1990.0),  # the ask is 0.5% in its favour
        _top(T + 11 * MIN, 1900.0, 1901.0),  # after the hold: not on the path
        _fill(f"tvb50nmx0-{T}-{cid}", 1998.0, T + 10 * MIN, reduce_only=True),
        _fill(probe, 2000.0, T + 20 * MIN),
        _fill(f"tvb50nmx0-{T}-{probe}", 1998.0, T + 30 * MIN, reduce_only=True),
    ]
    (tr,) = rp.trades_of(rp.Book(rows), "near_market")
    assert (tr["side"], tr["k"], tr["ticks"]) == ("sell", K, 2)
    assert round(tr["worst"], 6) == -0.5 and tr["worst_s"] == 10
    assert round(tr["best"], 6) == 0.5 and tr["best_s"] == 120
    assert round(tr["as_run"], 6) == 0.1 and round(tr["given_back"], 6) == 0.4
    res, held, why = tr["rules"]["take profit at +0.5%"]
    assert (round(res, 6), held, why) == (0.5, 120, "target")
    res, held, why = tr["rules"]["stop-loss at -0.5%"]
    assert (round(res, 6), held, why) == (-0.5, 10, "stop")
    assert tr["rules"]["reach +0.5%, stop at +0.3%"][2] == "time"  # armed on the last tick


def test_trades_in_one_bar_and_side_are_one_moment():
    trades = [
        {"k": K, "side": "buy"},
        {"k": K, "side": "buy"},
        {"k": K, "side": "sell"},
        {"k": K + rp.BAR_MS, "side": "buy"},
    ]
    assert [len(m) for m in rp.moments(trades).values()] == [2, 1, 1]
