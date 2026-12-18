"""TVB-49 spike-fade study: tables in trader terms, from the event files spike_fade_study writes.

Every cell reads as: "after <these spikes>, a fader (short the up-spike / buy the down-spike) entered at
the alert line was in profit 1 hour later X% of the time, by a median of Y%; the worst 10% of cases
went at least Z% against him within that hour." No costs; no cell is selected or promoted.

Confidence ranges: spikes cluster in time (a broad move fires many coins in one bar), so ranges come
from resampling whole UTC days (a day-block bootstrap), not single events.

    uv run python -m analysis.momentum.spike_fade_report --venue binance
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).parent
EV = HERE / "data" / "spike_fade" / "events"
RESULTS = HERE / "results"
DAY = 86_400_000
SIDES = {"up": "fade UP-spikes (short)", "down": "fade DOWN-spikes (buy)"}
rng = np.random.default_rng(49)


def cell(df: pd.DataFrame, h: str = "1h", ret: str = "ret_a", boot: int = 0) -> dict:
    r = df[f"{ret}_{h}"].dropna()
    mae_col = {"ret_close": f"mae_close_{h}", "ret_b": f"mae_b_{h}"}.get(ret, f"mae_{h}")
    mae = df.loc[r.index, mae_col] if mae_col in df else pd.Series(dtype=float)
    out = {
        "n": int(len(r)),
        "days": int(df.loc[r.index, "t_trig"].floordiv(DAY).nunique()) if len(r) else 0,
        "coins": int(df.loc[r.index, "coin"].nunique()) if len(r) else 0,
        "win": float((r > 0).mean()) if len(r) else np.nan,
        "med": float(r.median()) if len(r) else np.nan,
        "mean": float(r.mean()) if len(r) else np.nan,
        "worst10": float(mae.quantile(0.9)) if len(mae) else np.nan,
        "worst1": float(mae.quantile(0.99)) if len(mae) else np.nan,
    }
    if boot and len(r) >= 20:
        day = df.loc[r.index, "t_trig"].floordiv(DAY).to_numpy()
        vals = r.to_numpy()
        uniq, inv = np.unique(day, return_inverse=True)
        groups = [vals[inv == i] for i in range(len(uniq))]
        wins, meds = [], []
        for _ in range(boot):
            pick = rng.integers(0, len(groups), len(groups))
            s = np.concatenate([groups[i] for i in pick])
            wins.append((s > 0).mean())
            meds.append(np.median(s))
        out["win_lo"], out["win_hi"] = np.percentile(wins, [5, 95]).tolist()
        out["med_lo"], out["med_hi"] = np.percentile(meds, [5, 95]).tolist()
    return out


def pct(x: float, nd: int = 2) -> str:
    return "-" if x is None or not np.isfinite(x) else f"{x * 100:+.{nd}f}%"


def share(x: float) -> str:
    return "-" if x is None or not np.isfinite(x) else f"{x * 100:.0f}%"


def row(label: str, c1: dict, c4: dict) -> str:
    ci = f" ({share(c1['win_lo'])}-{share(c1['win_hi'])})" if "win_lo" in c1 else ""
    return (
        f"| {label} | {c1['n']} | {c1['coins']} | {share(c1['win'])}{ci} | {pct(c1['med'])} | "
        f"{pct(c1['worst10'])} | {share(c4['win'])} | {pct(c4['med'])} | {pct(c4['worst10'])} |"
    )


HEAD = (
    "| spikes | events | coins | in profit after 1h (90% range) | median 1h | worst 10% went against by (1h) "
    "| in profit after 4h | median 4h | worst 10% (4h) |\n|---|---|---|---|---|---|---|---|---|"
)


def size_bin(m: pd.Series) -> pd.Series:
    return pd.cut(m, [0, 4, 6, np.inf], right=False, labels=["3-4x", "4-6x", "6x+"]).astype(str)


def splits(ev: pd.DataFrame) -> list[tuple[str, pd.Series, str]]:
    """(title, grouping series, return basis). Basis 'ret_close' = measured from the 15m bar close."""
    lvl_any = np.where(
        (ev[["lvl_d", "lvl_w", "lvl_m"]] == "into").any(axis=1),
        "into a prior D/W/M level",
        np.where(
            (ev[["lvl_d", "lvl_w", "lvl_m"]] == "unknown").all(axis=1),
            "unknown",
            "not at any level",
        ),
    )
    fund_aligned = np.where(
        ev["funding_h"].isna(),
        "unknown",
        np.where(
            np.sign(ev["funding_h"]) == np.where(ev["side"] == "up", 1, -1),
            "crowded with the spike",
            "against",
        ),
    )
    return [
        (
            "Key level at the alert (any of prior day / week / month)",
            pd.Series(lvl_any, index=ev.index),
            "ret_a",
        ),
        ("Prior DAY level at the alert", ev["lvl_d"], "ret_a"),
        ("Prior WEEK level at the alert", ev["lvl_w"], "ret_a"),
        ("Prior MONTH level at the alert", ev["lvl_m"], "ret_a"),
        (
            "Size by the end of the alert minute (known ~1 bar later)",
            size_bin(ev["mult_alert_min"]),
            "ret_a",
        ),
        (
            "Size the spike reached by its bar's end (HINDSIGHT)",
            size_bin(ev["mult_bar_end"]),
            "ret_a",
        ),
        (
            "First alert vs repeat on the next bar",
            ev["repeat"].map({True: "repeat", False: "first"}),
            "ret_a",
        ),
        (
            "Two-sided spike bar (known at bar close; measured FROM THE BAR CLOSE)",
            ev["two_sided"].map({True: "gave back half+", False: "held"}),
            "ret_close",
        ),
        (
            "Rejected at the prior WEEK level (bar tagged it, closed back; FROM THE BAR CLOSE)",
            ev["rejected_w"].map({True: "rejected", False: "not"}).fillna("unknown"),
            "ret_close",
        ),
        ("Breadth: coins firing the same way in the same 15m bar", ev["breadth"], "ret_a"),
        (
            "Weekday vs weekend (UTC)",
            ev["weekend"].map({True: "weekend", False: "weekday"}),
            "ret_a",
        ),
        (
            "US equity open hour (09:30-10:29 New York)",
            ev["us_open_hour"].map({True: "US open hour", False: "other"}),
            "ret_a",
        ),
        (
            "Funding at the alert (added by Claude before the first read; not in the handoff list)",
            pd.Series(fund_aligned, index=ev.index),
            "ret_a",
        ),
    ]


def report(ev: pd.DataFrame, venue: str, boot: int = 300) -> tuple[str, dict]:
    lines, data = [], {"venue": venue, "sides": {}}
    span = pd.to_datetime([ev["t_trig"].min(), ev["t_trig"].max()], unit="ms", utc=True)
    lines.append(
        f"## {venue}: {len(ev)} alerts on {ev['coin'].nunique()} coins, "
        f"{span[0]:%Y-%m-%d} to {span[1]:%Y-%m-%d}\n"
    )
    for side, title in SIDES.items():
        s = ev[ev["side"] == side]
        d = data["sides"][side] = {"all": {}, "splits": {}}
        lines.append(f"### {title}: {len(s)} alerts\n")
        lines.append(
            "| horizon | in profit (entry at the line) | median | mean | worst 10% against | worst 1% against | in profit (entry 1 bar late) | median (late) |"
        )
        lines.append("|---|---|---|---|---|---|---|---|")
        for h in ("15m", "30m", "1h", "4h"):
            a = cell(s, h, "ret_a", boot)
            b = cell(s, h, "ret_b")
            d["all"][h] = {"entry_line": a, "entry_late": b}
            ci = f" ({share(a['win_lo'])}-{share(a['win_hi'])})" if "win_lo" in a else ""
            lines.append(
                f"| {h} | {share(a['win'])}{ci} | {pct(a['med'])} | {pct(a['mean'])} | {pct(a['worst10'])} | "
                f"{pct(a['worst1'])} | {share(b['win'])} | {pct(b['med'])} |"
            )
        lines.append("")
        for stitle, grp, basis in splits(s):
            lines.append(f"**{stitle}**\n")
            lines.append(HEAD)
            d["splits"][stitle] = {}
            for val in sorted(grp.dropna().unique(), key=str):
                g = s[grp == val]
                c1, c4 = cell(g, "1h", basis, boot), cell(g, "4h", basis)
                d["splits"][stitle][str(val)] = {"1h": c1, "4h": c4}
                lines.append(row(str(val), c1, c4))
            lines.append("")
        top = s.groupby("coin").size().sort_values(ascending=False)
        lines.append(
            f"Most frequent alerters ({side}): "
            + ", ".join(f"{c} {n}" for c, n in top.head(12).items())
            + f". Top 10 coins = {top.head(10).sum() / max(1, top.sum()):.0%} of alerts.\n"
        )
    return "\n".join(lines), data


def profile(ev: pd.DataFrame) -> dict:
    days = (ev["t_trig"].max() - ev["t_trig"].min()) / DAY
    hours = ev["hour_utc"].value_counts(normalize=True)
    return {
        "alerts": len(ev),
        "per_coin_day": len(ev) / ev["coin"].nunique() / days,
        "us_open_share": float(ev["us_open_hour"].mean()),
        "busiest_hour": f"{hours.idxmax():02d}:00 UTC {hours.max():.1%}",
        "weekend_share": float(ev["weekend"].mean()),
        "repeat_share": float(ev["repeat"].mean()),
        "broad_share": float((ev["breadth"] == "broad 5+").mean()),
    }


def compare(scan: pd.DataFrame, smd: pd.DataFrame, boot: int = 300) -> str:
    """Scanner rule vs SMD v5.1 on the same bars, both entered at the close of the alert minute."""
    out = [
        "## Scanner rule vs SMD v5.1 (strong and above), same Binance 1m bars, entry at the alert minute's close\n"
    ]
    ps, pm = profile(scan), profile(smd)
    out.append("| | scanner rule | SMD v5.1 |\n|---|---|---|")
    labels = {
        "alerts": "alerts",
        "per_coin_day": "alerts per coin per day",
        "us_open_share": "share in the US open hour (1/24 = 4.2% if flat)",
        "busiest_hour": "busiest hour of the day",
        "weekend_share": "share on weekends (2/7 = 28.6% if flat)",
        "repeat_share": "share that repeat the previous 15m bar",
        "broad_share": "share in a broad move (5+ coins same bar)",
    }
    for k, lab in labels.items():
        a, b = ps[k], pm[k]
        fmt = (
            (lambda x: f"{x:.1%}")
            if k.endswith("share")
            else (lambda x: f"{x:.2f}" if isinstance(x, float) else str(x))
        )
        out.append(f"| {lab} | {fmt(a)} | {fmt(b)} |")
    out.append("")
    sk = set(zip(scan["coin"], scan["side"], scan["k"]))
    mk = set(zip(smd["coin"], smd["side"], smd["k"]))
    scan = scan.assign(
        flag=[
            ("both" if x in mk else "scanner only")
            for x in zip(scan["coin"], scan["side"], scan["k"])
        ]
    )
    smd = smd.assign(
        flag=[("both" if x in sk else "SMD only") for x in zip(smd["coin"], smd["side"], smd["k"])]
    )
    out.append(
        f"Same coin, same direction, same 15m bar: {(scan['flag'] == 'both').mean():.0%} of scanner alerts are also "
        f"SMD alerts; {(smd['flag'] == 'both').mean():.0%} of SMD alerts are also scanner alerts.\n"
    )
    for side, title in SIDES.items():
        out.append(f"### {title}, entry one minute after the alert\n")
        out.append(HEAD)
        groups = [
            ("scanner rule, all", scan[scan["side"] == side]),
            ("SMD v5.1, all", smd[smd["side"] == side]),
            (
                "both flagged it (scanner row)",
                scan[(scan["side"] == side) & (scan["flag"] == "both")],
            ),
            ("scanner only", scan[(scan["side"] == side) & (scan["flag"] == "scanner only")]),
            ("SMD only", smd[(smd["side"] == side) & (smd["flag"] == "SMD only")]),
            ("SMD strong", smd[(smd["side"] == side) & (smd["tier"] == 2)]),
            ("SMD extreme", smd[(smd["side"] == side) & (smd["tier"] == 3)]),
        ]
        for lab, g in groups:
            out.append(row(lab, cell(g, "1h", "ret_b", boot), cell(g, "4h", "ret_b")))
        out.append("")
    return "\n".join(out)


BAR = 900_000


def venue_split(hl: pd.DataFrame, bn: pd.DataFrame, boot: int = 300) -> str:
    """Hyperliquid alerts on the window both venues cover: did Binance fire the same coin, same
    direction, in the same or an adjacent 15m bar? 'HL only' = a move local to the HL book."""
    lo, hi = (
        max(hl["t_trig"].min(), bn["t_trig"].min()),
        min(hl["t_trig"].max(), bn["t_trig"].max()),
    )
    h = hl[(hl["t_trig"] >= lo) & (hl["t_trig"] <= hi) & hl["coin"].isin(set(bn["coin"]))].copy()
    keys = set(zip(bn["coin"], bn["side"], bn["k"]))
    h["also_binance"] = [
        any((c, s, k + d * BAR) in keys for d in (-1, 0, 1))
        for c, s, k in zip(h["coin"], h["side"], h["k"])
    ]
    span = pd.to_datetime([lo, hi], unit="ms", utc=True)
    out = [
        f"## Venue: Hyperliquid alerts that Binance did / did not also fire ({span[0]:%Y-%m-%d} to {span[1]:%Y-%m-%d}, "
        f"coins on both venues)\n",
        f"{h['also_binance'].mean():.0%} of {len(h)} Hyperliquid alerts also fired on Binance (same coin and direction, "
        "same or adjacent 15m bar). Outcomes are Hyperliquid prices, entry at the line.\n",
    ]
    for side, title in SIDES.items():
        out.append(f"### {title}\n")
        out.append(HEAD)
        for lab, g in (
            ("also on Binance (market-wide)", h[(h["side"] == side) & h["also_binance"]]),
            (
                "Hyperliquid only (local to the HL book)",
                h[(h["side"] == side) & ~h["also_binance"]],
            ),
        ):
            out.append(row(lab, cell(g, "1h", "ret_a", boot), cell(g, "4h", "ret_a")))
        out.append("")
    return "\n".join(out)


def resolution_check(every: pd.DataFrame) -> str:
    """The same Hyperliquid alerts measured with 1m, 5m and 15m bars: how much coarse bars move the result."""
    out = ["## Resolution check: the same Hyperliquid alerts measured at 1m, 5m and 15m bars\n"]
    piv = every.pivot_table(
        index=["coin", "side", "k"], columns="res_min", values="ret_a_1h", aggfunc="first"
    )
    for fine, coarse in ((1, 15), (5, 15), (1, 5)):
        if fine in piv and coarse in piv:
            both = piv[[fine, coarse]].dropna()
            if len(both):
                out.append(
                    f"- {len(both)} alerts seen at both {fine}m and {coarse}m: in profit after 1h "
                    f"{(both[fine] > 0).mean():.0%} at {fine}m vs {(both[coarse] > 0).mean():.0%} at {coarse}m; "
                    f"median {both[fine].median() * 100:+.2f}% vs {both[coarse].median() * 100:+.2f}%."
                )
    cnt = every.groupby("res_min").size()
    out.append(
        f"- alerts found per resolution (each over its own history window): {cnt.to_dict()}\n"
    )
    return "\n".join(out)


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--venue", choices=["binance", "hyperliquid", "compare"], required=True)
    ap.add_argument("--boot", type=int, default=300)
    args = ap.parse_args(argv)
    if args.venue == "compare":
        md = compare(
            pd.read_parquet(EV / "events_binance.parquet"),
            pd.read_parquet(EV / "events_binance_smd.parquet"),
            args.boot,
        )
        RESULTS.mkdir(exist_ok=True)
        (RESULTS / "tvb49_spike_fade_scanner_vs_smd.md").write_text(md, encoding="utf-8")
        print(md)
        return
    ev = pd.read_parquet(EV / f"events_{args.venue}.parquet")
    md, data = report(ev, args.venue, args.boot)
    if args.venue == "hyperliquid":
        md += "\n" + venue_split(ev, pd.read_parquet(EV / "events_binance.parquet"), args.boot)
        md += "\n" + resolution_check(pd.read_parquet(EV / "events_hyperliquid_every_res.parquet"))
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / f"tvb49_spike_fade_{args.venue}.md").write_text(md, encoding="utf-8")
    (RESULTS / f"tvb49_spike_fade_{args.venue}.json").write_text(
        json.dumps(data, indent=1, default=float), encoding="utf-8"
    )
    print(md)


if __name__ == "__main__":
    main()
