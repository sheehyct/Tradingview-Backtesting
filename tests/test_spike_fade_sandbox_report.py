"""TVB-49 wick-fill report: a trade's result per $1,000 and its dollars at the size traded.

No venue and no price history: the fills below are records of the kind spike_fade_sandbox.py logs,
with round numbers so the result can be checked in the head.
"""

import pytest

from analysis.momentum import spike_fade_sandbox_report as rep

T = 1_797_700_560_000  # the entry fill, one minute into a 15m bar
MIN = 60_000


def _trade(side, entry, exit_):
    """A $500 trade (0.25 at 2000), 0.03% a fill, closed ten minutes later."""
    placed = {"cid": f"tvb49-1797700500000-ETHUSDT-{side[0]}", "side": side}
    fill = {"price": entry, "size": 0.25, "fee": 0.15}
    out = {"market_id": "binance|ETHUSDT", "time": T + 10 * MIN, "price": exit_, "fee": 0.15}
    return rep._trade("ETHUSDT", placed, fill, T, [out], [])


def test_a_500_dollar_trade_is_counted_in_its_own_dollars_not_per_1000():
    t = _trade("buy", 2000.0, 2010.0)
    assert t["notional"] == pytest.approx(500.0)
    assert t["gross_per_1000"] == pytest.approx(5.0)  # +0.5%
    assert t["net_per_1000"] == pytest.approx(4.4)  # less $0.30 of fees on $500
    assert t["net_usd"] == pytest.approx(2.20)  # $2.50 made, $0.30 paid


def test_the_total_is_the_dollars_the_account_made():
    trades = [_trade("buy", 2000.0, 2010.0), _trade("sell", 2000.0, 2010.0)]
    assert trades[1]["net_usd"] == pytest.approx(-2.80)  # the short lost $2.50 and paid $0.30
    text = "\n".join(rep.summary({"orders": [], "refused": [], "trades": trades}))
    # per $1,000 the two average -$0.60 after fees; the account is down $0.60, not $1.20
    assert "after fees $-0.60; total after fees, in dollars at the size traded, $-0.60." in text
