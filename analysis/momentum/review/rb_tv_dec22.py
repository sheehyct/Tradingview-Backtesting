"""Review rebuild, claim 8, December 22: a bars-only check from TradingView's Binance bars.

The Binance archive day for 2026-12-22 was not published when the review was written. TradingView serves
the same contracts (BINANCE:<coin>USDT.P) up to the current minute, so the 1-minute bars around each of the
17 touches Sandbox 5 logged that day were pulled by hand through the TradingView connector and recorded
below. The connector answers in the chat, not to a file: this script holds what it returned.

Two checks:
  1. each live touch: is the logged line traded through in the minute live touched, and not the minute before
  2. are TradingView's bars the archive's bars (one day of two coins, and fifteen bars one by one)

    uv run python -m analysis.momentum.review.rb_tv_dec22
"""

from __future__ import annotations

import json

import pandas as pd

from analysis.momentum.review import rb_core as rc
from analysis.momentum.review import rb_live_match as lm

OUT = rc.REPO / "analysis" / "momentum" / "results" / "review_claim8_dec22_tv_bars.json"
KLINES = rc.REPO / "data" / "review_rebuild" / "klines_1m"
MIN_S = 60

# 05:15 UTC bar, all fifteen minutes from 05:15: the LOW of each minute
BUYS_FROM = 1797916500
BUY_LOWS = {
    "FILUSDT": [
        0.4424,
        0.4422,
        0.4423,
        0.4425,
        0.4423,
        0.4418,
        0.4416,
        0.4234,
        0.4296,
        0.431,
        0.4297,
        0.43,
    ]
    + [0.4289, 0.4281, 0.4283],
    "ETHUSDT": [
        1491.07,
        1490.51,
        1490.33,
        1490,
        1489.33,
        1487.1,
        1487.73,
        1477.71,
        1477.04,
        1477.56,
    ]
    + [1473.29, 1473.66, 1466, 1464.6, 1466.36],
    "ETCUSDT": [
        4.826,
        4.821,
        4.819,
        4.82,
        4.821,
        4.816,
        4.816,
        4.785,
        4.79,
        4.791,
        4.787,
        4.785,
        4.768,
    ]
    + [4.762, 4.771],
    "DOGEUSDT": [
        0.04781,
        0.04781,
        0.04781,
        0.04782,
        0.04783,
        0.04777,
        0.04778,
        0.04749,
        0.04745,
        0.04749,
    ]
    + [0.04738, 0.04733, 0.04724, 0.04714, 0.04719],
    "LINKUSDT": [
        7.653,
        7.651,
        7.649,
        7.651,
        7.648,
        7.639,
        7.636,
        7.597,
        7.594,
        7.601,
        7.584,
        7.577,
        7.561,
    ]
    + [7.545, 7.555],
    "SOLUSDT": [
        57.77,
        57.74,
        57.73,
        57.73,
        57.71,
        57.65,
        57.67,
        57.42,
        57.27,
        57.31,
        57.16,
        57.17,
        57.05,
    ]
    + [56.92, 56.97],
    "AVAXUSDT": [
        5.701,
        5.698,
        5.698,
        5.7,
        5.699,
        5.692,
        5.695,
        5.667,
        5.659,
        5.667,
        5.655,
        5.654,
        5.642,
    ]
    + [5.638, 5.643],
}

# 19:30 UTC bar, all fifteen minutes from 19:30: the HIGH of each minute
FIL_SHORT_FROM = 1797967800
FIL_SHORT_HIGHS = [
    0.4342,
    0.435,
    0.435,
    0.4373,
    0.4365,
    0.4369,
    0.4373,
    0.4387,
    0.4377,
    0.4417,
    0.4422,
]
FIL_SHORT_HIGHS += [0.4426, 0.4437, 0.4427, 0.4421]

# 20:15 UTC bar, pulled from 20:22 only (eight minutes): the HIGH of each minute
SHORTS_FROM = 1797970920
SHORT_HIGHS = {
    "AVAXUSDT": [5.605, 5.6, 5.596, 5.638, 5.65, 5.664, 5.7, 5.697],
    "DOGEUSDT": [0.04851, 0.04844, 0.04843, 0.04896, 0.04908, 0.04922, 0.04969, 0.04969],
    "1000PEPEUSDT": [
        0.0039191,
        0.003913,
        0.0039138,
        0.0039565,
        0.0039599,
        0.0039773,
        0.0040199,
        0.0040216,
    ],
    "BCHUSDT": [177.99, 177.74, 177.53, 179.02, 179.42, 180.1, 181.7, 181.46],
    "ETHUSDT": [1481.51, 1480.3, 1480.39, 1491.23, 1495.57, 1497.93, 1506.16, 1507.36],
    "ETCUSDT": [4.831, 4.824, 4.815, 4.857, 4.866, 4.878, 4.904, 4.904],
    "LINKUSDT": [7.602, 7.592, 7.587, 7.647, 7.668, 7.686, 7.727, 7.737],
    "1000SHIBUSDT": [
        0.003135,
        0.003131,
        0.003128,
        0.003151,
        0.003158,
        0.003163,
        0.003181,
        0.003179,
    ],
    "SOLUSDT": [58.09, 58, 57.93, 58.58, 58.63, 58.81, 59.16, 59.15],
}

# TradingView against the archive, 2026-12-20: the whole day of two coins, as the connector summed it
TV_DAY = {
    "ETHUSDT": {
        "o": 1563.16,
        "h": 1583.46,
        "l": 1513.26,
        "c": 1540.74,
        "v": 4099868.416,
        "bars": 1440,
    },
    "1000PEPEUSDT": {
        "o": 0.0041341,
        "h": 0.0041622,
        "l": 0.003935,
        "c": 0.0040194,
        "v": 38623130756,
        "bars": 1440,
    },
}
# ... and ETH 03:00 to 03:14 UTC bar by bar
TV_ETH_FROM = 1797735600
TV_ETH = {
    "o": [
        1549.55,
        1547.87,
        1548.15,
        1548.46,
        1539.19,
        1539.47,
        1543.34,
        1543.1,
        1544.45,
        1538.22,
        1538.66,
    ]
    + [1537.76, 1537.61, 1540.92, 1540.12],
    "h": [
        1549.85,
        1548.84,
        1549.16,
        1548.91,
        1540.61,
        1543.34,
        1544.12,
        1544.72,
        1544.68,
        1540.22,
        1539.37,
    ]
    + [1538.52, 1540.92, 1541.69, 1540.78],
    "l": [
        1547.53,
        1547.5,
        1548.15,
        1535.56,
        1537.79,
        1538.82,
        1542.37,
        1542.18,
        1533.33,
        1537.83,
        1534.28,
    ]
    + [1537.09, 1537.61, 1540.11, 1539.74],
    "c": [
        1547.88,
        1548.15,
        1548.47,
        1539.19,
        1539.47,
        1543.34,
        1543.09,
        1544.44,
        1538.21,
        1538.66,
        1537.76,
    ]
    + [1537.61, 1540.92, 1540.11, 1540.62],
    "v": [
        1923.161,
        3126.988,
        1491.154,
        48166.216,
        10388.412,
        10418.88,
        5544.491,
        5370.917,
        21418.973,
    ]
    + [4793.499, 7582.989, 3757.64, 2712.937, 3974.645, 1629.481],
}


def pulled(symbol: str, side: str, bar_s: int) -> tuple[int, list[float]] | None:
    """The recorded minutes for one touch: (start second of the first minute, its lows or highs)."""
    if side == "buy" and bar_s == BUYS_FROM:
        return BUYS_FROM, BUY_LOWS[symbol]
    if side == "sell" and bar_s == FIL_SHORT_FROM and symbol == "FILUSDT":
        return FIL_SHORT_FROM, FIL_SHORT_HIGHS
    if side == "sell" and symbol in SHORT_HIGHS:
        return SHORTS_FROM, SHORT_HIGHS[symbol]
    return None


def touches() -> list[dict]:
    log = lm.read_log()["touch"]
    day = log[(log["k"] >= 1797897600000) & (log["k"] < 1797984000000)].sort_values("t")
    rows = []
    for r in day.itertuples():
        got = pulled(r.s, r.side, int(r.k // 1000))
        if got is None:
            rows.append({"coin": r.s, "side": r.side, "checked": False})
            continue
        start, ext = got
        through = [(x <= r.line) if r.side == "buy" else (x >= r.line) for x in ext]
        first = start + MIN_S * through.index(True) if any(through) else None
        live_min = int(r.t // 1000) // MIN_S * MIN_S
        rows.append(
            {
                "coin": r.s,
                "side": r.side,
                "bar": pd.to_datetime(r.k, unit="ms").strftime("%H:%M"),
                "line": float(r.line),
                "live_touch": pd.to_datetime(r.t, unit="ms").strftime("%H:%M:%S.%f")[:-3],
                "first_minute_through": pd.to_datetime(first, unit="s").strftime("%H:%M")
                if first
                else None,
                "minutes_looked_from": pd.to_datetime(start, unit="s").strftime("%H:%M"),
                "whole_bar_looked_at": start == int(r.k // 1000),
                "checked": True,
                "found": first is not None,
                "same_minute": first == live_min,
            }
        )
    return rows


def against_archive() -> dict:
    out: dict = {"day_2026_12_20": {}}
    for sym, tv in TV_DAY.items():
        a = pd.read_parquet(KLINES / sym / f"{sym}-1m-2026-12-20.parquet")
        mine = {
            "o": float(a["o"].iloc[0]),
            "h": float(a["h"].max()),
            "l": float(a["l"].min()),
            "c": float(a["c"].iloc[-1]),
            "v": float(a["v"].sum()),
            "bars": len(a),
        }
        out["day_2026_12_20"][sym] = {
            "tradingview": tv,
            "archive": mine,
            "prices_same": all(abs(mine[k] - tv[k]) <= 1e-9 * max(1.0, abs(tv[k])) for k in "ohlc"),
            "volume_difference_pct": round(100 * (tv["v"] - mine["v"]) / mine["v"], 4),
        }
    a = pd.read_parquet(KLINES / "ETHUSDT" / "ETHUSDT-1m-2026-12-20.parquet")
    a = a[
        (a["t"] >= TV_ETH_FROM * 1000) & (a["t"] < (TV_ETH_FROM + 15 * MIN_S) * 1000)
    ].reset_index(drop=True)
    cells = sum(len(v) for v in TV_ETH.values())
    same = sum(
        int(abs(float(a[k].iloc[i]) - x) < 1e-9) for k, v in TV_ETH.items() for i, x in enumerate(v)
    )
    out["eth_0300_to_0314"] = {"values": cells, "same": same}
    return out


def main() -> None:
    rows = touches()
    done = [r for r in rows if r["checked"]]
    rep = {
        "source": "TradingView connector, BINANCE:<coin>USDT.P 1-minute bars, pulled by hand 2026-12-22",
        "touches_in_log_dec22": len(rows),
        "checked": len(done),
        "found": sum(r["found"] for r in done),
        "same_minute": sum(r["same_minute"] for r in done),
        "whole_bar_looked_at": sum(r["whole_bar_looked_at"] for r in done),
        "touches": rows,
        "tradingview_against_archive": against_archive(),
    }
    OUT.write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print(
        {
            k: rep[k]
            for k in (
                "touches_in_log_dec22",
                "checked",
                "found",
                "same_minute",
                "whole_bar_looked_at",
            )
        }
    )
    for r in done:
        print(
            r["coin"],
            r["side"],
            r["bar"],
            "live",
            r["live_touch"],
            "bars",
            r["first_minute_through"],
            r["same_minute"],
        )
    print(json.dumps(rep["tradingview_against_archive"], indent=1))


if __name__ == "__main__":
    main()
