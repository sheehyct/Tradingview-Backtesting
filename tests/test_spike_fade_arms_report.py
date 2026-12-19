"""TVB-50 pair report: one touch read two ways, from log rows written by hand in the runners' shape.

No venue and no price history: each row below is a log record of the kind spike_fade_arms.py and
spike_fade_sandbox.py write, with round numbers so every result can be checked in the head.
"""

import json

from analysis.momentum import spike_fade_arms_report as rep
from analysis.momentum import spike_fade_sandbox as sb

K = 1_797_700_500_000  # a 15m bar open
T = K + 60_000  # the touch, one minute into the bar
MIN = 60_000


def _fill(cid, price, t, reduce_only=False, size=0.25, fee=0.15):
    return {
        "kind": "fill",
        "ts": t,
        "id": f"f-{cid}-{t}",
        "client_order_id": cid,
        "market_id": "binance|ETHUSDT",
        "price": price,
        "size": size,
        "fee": fee,
        "time": t,
        "reduce_only": reduce_only,
    }


def _touch(side, line, bid, ask, why=None, k=K):
    return {
        "kind": "touch",
        "ts": T,
        "k": k,
        "s": "ETHUSDT",
        "side": side,
        "line": line,
        "b": bid,
        "a": ask,
        "t": T,
        "why": why,
    }


def _market_log():
    """A buy touch at 2000: the market order fills 0.4 s later at 2001, out at 2011 ten minutes on."""
    cid = f"tvb50fm-{K}-ETHUSDT-b"
    rows = [
        _touch("buy", 2000.0, 1999.0, 2001.0),
        {"kind": "market_sent", "ts": T + 300, "k": K, "cid": cid, "s": "ETHUSDT", "status": 201},
        _fill(cid, 2001.0, T + 400),
        _fill(f"tvb50fmx0-{T}-{cid}", 2011.0, T + 400 + 10 * MIN, reduce_only=True),
    ]
    for m, bid in ((1, 2003.0), (5, 2007.0), (10, 2011.0)):
        rows.append(
            {
                "kind": "top",
                "ts": 0,
                "s": "ETHUSDT",
                "t": T + 400 + m * MIN - 1000,
                "b": bid,
                "a": bid + 1,
            }
        )
    return rows


def _placed(cid, price, order_id="o1"):
    return {
        "kind": "placed",
        "ts": K + 5000,
        "k": K,
        "cid": cid,
        "side": "buy",
        "price": price,
        "size": 0.25,
        "acked": K + 5000,
        "status": 201,
        "id": order_id,
    }


def test_a_touch_the_limit_also_filled_is_read_as_a_pair():
    cid = f"tvb50fl-{K}-ETHUSDT-b"
    limit_rows = [
        _placed(cid, 2000.0),
        _fill(cid, 2000.0, T + 2000),
        _fill(f"tvb50flx0-{T}-{cid}", 2012.0, T + 2000 + 10 * MIN, reduce_only=True),
    ]
    pair = rep.build_pair(rep.Book(_market_log()), rep.Book(limit_rows), "tvb50fm", "tvb50fl")
    (row,) = pair["touches"]
    m, lim = row["market"], row["limit"]

    # the market route: 2001 against a 2000 line is 0.05% worse, $0.25 on $500; 2000 mid at the touch
    assert m["state"] == "filled" and m["delay_ms"] == 400
    assert round(m["vs_line_pct"], 6) == 0.05 and round(m["vs_line_usd"], 6) == 0.25
    assert round(m["vs_mid_pct"], 6) == 0.05
    mt = m["trade"]
    assert round(mt["gross_pct"], 4) == round(10 / 2001 * 100, 4) and round(mt["held_s"]) == 600
    # fees: 0.15 in and out on 500.25 of notional; the owner's rate is $0.10 on $500
    assert round(mt["fees_usd"], 4) == round(0.30 / 500.25 * 500, 4)
    assert round(mt["net_owner_usd"], 6) == round(mt["gross_usd"] - 0.10, 6)
    # valued on the book: the bid one second before each mark
    assert {k: round(v, 3) for k, v in mt["holds"].items()} == {1: 0.1, 5: 0.3, 10: 0.5}

    # the limit route: resting at the touch, filled at the line 2 s after it, out at 2012
    assert (
        lim["state"] == "filled" and lim["resting_at_touch"] and lim["fill_after_touch_ms"] == 2000
    )
    assert round(lim["trade"]["gross_usd"], 6) == 3.0
    assert round(row["limit_minus_market_usd"], 4) == round(3.0 - 10 / 2001 * 500, 4)
    assert pair["limit_fills_without_a_touch"] == []


def test_a_touch_the_limit_missed_says_whether_the_mark_reached_the_line():
    cid = f"tvb50fl-{K}-ETHUSDT-b"
    limit_rows = [
        _placed(cid, 2000.0),
        {"kind": "mark", "ts": 0, "s": "ETHUSDT", "t": T + 500, "p": 2000.4},
        {"kind": "order", "ts": 0, "event": "expired", "id": "o1", "t": K + sb.BAR - 2000},
    ]
    pair = rep.build_pair(rep.Book(_market_log()), rep.Book(limit_rows), "tvb50fm", "tvb50fl")
    lim = pair["touches"][0]["limit"]
    assert (lim["state"], lim["end"], lim["resting_at_touch"]) == ("not filled", "expired", True)
    assert lim["mark_reached"] is False and lim["marks"] == 1
    assert "limit_minus_market_usd" not in pair["touches"][0]

    limit_rows[1]["p"] = 1999.9  # the mark went through the buy limit and it still did not fill
    pair = rep.build_pair(rep.Book(_market_log()), rep.Book(limit_rows), "tvb50fm", "tvb50fl")
    assert pair["touches"][0]["limit"]["mark_reached"] is True


def test_untraded_touches_probes_and_refusals_are_kept_apart():
    cid = f"tvb50fm-{K}-ETHUSDT-s"
    rows = [
        _touch("buy", 2000.0, 1999.0, 2001.0, why="holds a position"),
        _touch("sell", 2100.0, 2099.5, 2100.5),
        {
            "kind": "market_sent",
            "ts": T,
            "k": K,
            "cid": cid,
            "s": "ETHUSDT",
            "status": 422,
            "code": "cooldown",
        },
        _touch("buy", 2000.0, 1999.0, 2001.0, k=1),  # a probe: bar key below 10^9
    ]
    pair = rep.build_pair(rep.Book(rows), rep.Book([]), "tvb50fm", "tvb50fl")
    states = [(r["side"], r["market"]["state"], r["market"].get("why")) for r in pair["touches"]]
    assert sorted(states) == [
        ("buy", "not traded", "holds a position"),
        ("sell", "missed", "cooldown"),
    ]
    assert all(r["limit"]["state"] == "no order" for r in pair["touches"])


def test_a_limit_fill_with_no_touch_in_the_market_log_is_listed():
    cid = f"tvb50fl-{K}-ETHUSDT-b"
    limit_rows = [_placed(cid, 2000.0), _fill(cid, 2000.0, T)]
    pair = rep.build_pair(rep.Book([]), rep.Book(limit_rows), "tvb50fm", "tvb50fl")
    (alone,) = pair["limit_fills_without_a_touch"]
    assert (alone["symbol"], alone["side"], alone["trade"]["closed"]) == ("ETHUSDT", "buy", False)


def test_a_stale_book_is_not_used_to_value_a_hold():
    rows = _market_log()
    rows = [r for r in rows if r["kind"] != "top"]
    rows.append(
        {"kind": "top", "ts": 0, "s": "ETHUSDT", "t": T + 400 + 3 * MIN, "b": 2005.0, "a": 2006.0}
    )
    holds = rep.Book(rows).trade("ETHUSDT", "buy", f"tvb50fm-{K}-ETHUSDT-b")["holds"]
    assert list(holds) == [3]  # at 5 minutes the last book is two minutes old: left out


def test_the_report_reads_the_real_folders_and_lists_every_pair_under_twenty(tmp_path):
    for name, rows in (("far_market", _market_log()), ("far_limit", []), ("near_market", [])):
        (tmp_path / name).mkdir()
        text = chr(10).join(json.dumps(r) for r in rows)
        (tmp_path / name / "log-20261219.jsonl").write_text(text, encoding="utf-8")
    (tmp_path / "tvb49").mkdir()
    report = rep.build(tmp_path, tmp_path / "tvb49")
    text = chr(10).join(rep.summary(report))
    assert "FAR LINE PAIR: far_market against far_limit" in text
    assert "NEAR LINE PAIR: near_market against the TVB-49 arm" in text
    assert "under 20 pairs: every pair is listed, no average is given" in text
    assert "0.050% ($0.25) worse than the line" in text and "average" not in text.replace(
        "no average", ""
    )
    assert len(report["far"]["touches"]) == 1 and report["near"]["touches"] == []
