"""TVB-52 alert-clock replay on HIP-3 xyz perps: when does the scanner's [SPIKE] rule fire, and what
does each borrowed piece do to the count?

A COUNT study for the phone alerts. No trade, no outcome, no P/L: it says how many alerts go out and
when, not whether any of them is worth trading. Exploratory: no prereg, one period (about 52 days),
live symbols only. Every definition below was written before any count was read (2026-12-20).

    uv run python -m analysis.momentum.spike_fade_fetch --dex xyz --intervals 15m,1d,1m --live-only --no-funding
    uv run python -m analysis.momentum.spike_xyz_clock            # add --write for the results files

BARS
- Hyperliquid candleSnapshot, dex xyz, every live symbol: 15m (the venue keeps about 52 days) and 1m
  (about 3.5 days). Trade prices. The scanner compares the MID every 4 seconds, so a bar's high can
  sit half a spread past what the scanner saw, and a bar with no trade is not in the data at all.
- Symbols are grouped by the scanner's own class map (xyz_classes.json); symbols listed after that map
  was made are shown as "newer listing", never guessed from the ticker.

THE CURRENT RULE, replayed as the scanner computes it (hip3-scanner src/rules.js:400-429,
src/metrics.js:122-134, config mult 3, minPct 0.75; read 2026-12-20)
- normal range ntr = the mean, over the 20 closed 15m bars the scanner holds, of each bar's true range
  in % of the close before it. The scanner takes the last 20 bars it HAS, whatever the gaps between
  them, and so does this replay (the TVB-49 study dropped a window with a gap; the count of bars that
  follow a gap is printed).
- line th = max(0.75%, 3 x ntr) from prevC, the close of the last closed bar. An alert = the bar's
  high reaches prevC x (1 + th) (up) or its low reaches prevC x (1 - th) (down). At most one per
  symbol, per direction, per 15m bar: the scanner's own dedupe.
- "floor-bound" = 0.75% is the larger term, so the symbol's own range is not what sets the line.

THE CLOCK
- A bar's clock time is its OPEN in New York time (daylight saving handled). Half-hour slot = the
  half hour of the New York day the bar opens in. Day group by the New York calendar date: weekday
  (Monday to Friday), Saturday, Sunday. An exchange holiday counts as a weekday; the ones inside the
  window are printed. Equity perps run on xyz's internal pricing from Friday 20:00 to Sunday 20:05
  New York, so Friday evening and Sunday evening sit in a group whose label does not match their
  pricing regime. Stated, not corrected.
- Windows reported: 04:00, 08:30, 09:30, 16:00, 18:00 and 20:00 New York half hours, the 09:30 to
  10:29 hour, and 00:00 to 00:29 UTC.

THE PIECES (each alone, then together; no multiple or length below is searched over)
- TIME-OF-DAY FLOOR (from SMD v5.1's benchmark, part a: "what this half-hour of the day normally
  does"). slot range = the mean true range % of the symbol's 15m bars in one half-hour slot of one
  day. norm = the median of that slot's range over the last 10 days of the SAME day group before the
  day of the bar, needing 3. Line = max(0.75%, 3 x max(ntr, norm)). SMD's scaling-down in half hours
  that are normally quiet is NOT taken: here it could only move the line toward the 0.75% floor.
- PER-SYMBOL FLOOR (the owner's fixed stress yardstick, the TVB-50 FIXED-15 definition unchanged):
  one "stress 15m bar" = the mean of the top 10% of the symbol's 15m true ranges (%) over the
  completed UTC days before the day of the bar, at most 365 back, at least 30. Line =
  max(1 stress bar, 3 x ntr): the flat 0.75% is replaced by a floor sized to the symbol. With 52 days
  of bars this leaves about 22 days to read; a deployed version would hold a year.
- COOLDOWN (SMD v5.1's 30 minutes, per direction). After an alert the same symbol and direction is
  quiet for the next 2 bars. SMD lets a move through inside the cooldown when it has grown by half;
  that cannot be replayed on a rule that re-anchors every 15m bar, so this is the cooldown WITHOUT
  the exception: a floor on the count, not SMD's count.
- GROUPING (not from SMD: one chart cannot see the others). In one 15m bar and one direction, when 5
  or more symbols alert (TVB-49's "broad move"), the first 4 go out singly and the rest as ONE push.
  Pushes = n if n < 5, else 5.
- STACK = time-of-day floor and per-symbol floor in one line, max(1 stress bar, 3 x max(ntr, norm)),
  then the cooldown, then the grouping.

WHAT IS COMPARED WITH WHAT
- Table A: the current rule, the time-of-day floor, the cooldown, the grouping, on the bars where the
  symbol's norm exists (weekdays from the 4th day, each weekend day from its 4th).
- Table B: the same plus the per-symbol floor and the stack, on the bars where the norm and the
  stress bar both exist. Every column of a table is counted on the same bars.

PACE (1m bars, about 3.5 days, a handful of events: a description, not a rule)
- The current rule again, with the trigger placed on the first 1m bar inside the 15m bar that
  reaches the line. For each alert: minutes from the 15m bar's open to the trigger, and the share of
  the line's distance from prevC that was covered inside the last 1, 3 and 5 minutes (the trigger
  minute counted; measured from the last 1m close before that stretch, which may lie in the bar
  before). A share of 1.0 or more means the whole move arrived inside that stretch: a burst. A small
  share means it was already most of the way there: a grind. Under 20 alerts in a group, the alerts
  are listed and no middle value is given.

POST-HOC (added 2026-12-20 AFTER the first read of Tables A and B; not in the list above)
- The first read put the time-of-day line for a large US stock near 5% at 09:30 (3 x a norm of 1.7%).
  Two views were added so that reading can be judged from both sides; neither picks a setting.
  POST-HOC 1, the dial: the same floor with the norm multiplied by 1, 1.5, 2 and 3 while the recent
  range keeps its 3: line = max(0.75%, 3 x ntr, m x norm). The spread is the reading.
  (Extended the same day, after the owner picked "about 11 at the open", m = 2: each setting is also
  shown after the cooldown and the grouping, and a second table, 1b, repeats it with the per-symbol
  floor in place of the flat 0.75% on Table B's bars.)
  POST-HOC 2, what goes quiet: the current rule's alerts split by whether the stack's line also
  alerts on that symbol, direction and bar, with how far each bar went from prevC by its close
  (hindsight: known 15 minutes later, not at the alert).
- POST-HOC 3: the by-kind table again under the stack's line with the cooldown, on Table B's bars.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

from analysis.momentum.spike_fade_lines import yard_by_day
from analysis.momentum.spike_fade_study import BAR, DAY, MIN

HERE = Path(__file__).parent
SNAPSHOTS = HERE / "data" / "spike_fade_xyz"
RESULTS = HERE / "results"
NY = ZoneInfo("America/New_York")
MULT, MIN_PCT, NTR_N = 3.0, 0.75, 20
TOD_DAYS, TOD_MIN = 10, 3
COOL_BARS = 2
BROAD = 5
GROUPS = ("weekday", "Saturday", "Sunday")
# New York half-hour windows: label -> (first slot, slots)
WINDOWS = {
    "04:00-04:29 NY": (8, 1),
    "08:30-08:59 NY": (17, 1),
    "09:30-09:59 NY": (19, 1),
    "09:30-10:29 NY": (19, 2),
    "16:00-16:29 NY": (32, 1),
    "18:00-18:29 NY": (36, 1),
    "20:00-20:29 NY": (40, 1),
}
# NYSE full-day closures that can fall inside a pull made in late 2026 / early 2027.
HOLIDAYS = {"2026-11-26", "2026-12-25", "2027-01-01"}
CLASS_LABEL = {
    "us_equity": "US stock",
    "us_etf": "US ETF",
    "adr": "ADR",
    "asia_equity": "Asia stock",
    "index": "index",
    "commodity": "commodity",
    "fx": "currency",
}


# ---------------------------------------------------------------- bars


def snapshots() -> list[Path]:
    return sorted(p for p in SNAPSHOTS.iterdir() if p.is_dir() and p.name[:8].isdigit())


def universe() -> list[str]:
    """Symbols (without the dex prefix) of the newest snapshot."""
    man = json.loads((snapshots()[-1] / "manifest.json").read_text(encoding="utf-8"))
    return [u["coin"].split(":", 1)[1] for u in man["universe"]]


def load(sym: str, iv: str) -> pd.DataFrame:
    """Every snapshot's bars for one symbol and interval, unioned, oldest first."""
    rows: dict[int, tuple] = {}
    for snap in snapshots():
        f = snap / f"xyz_{sym}_{iv}.json"
        if f.exists():
            for r in json.loads(f.read_text(encoding="utf-8")):
                rows[r["t"]] = (r["t"], float(r["o"]), float(r["h"]), float(r["l"]), float(r["c"]))
    return pd.DataFrame([rows[t] for t in sorted(rows)], columns=["t", "o", "h", "l", "c"])


def classes() -> dict[str, str]:
    return json.loads((HERE / "xyz_classes.json").read_text(encoding="utf-8"))["classes"]


# ---------------------------------------------------------------- lines


def clock(t_ms: pd.Series) -> pd.DataFrame:
    """New York date, half-hour slot and day group of each bar open; UTC day as well."""
    ny = pd.to_datetime(t_ms, unit="ms", utc=True).dt.tz_convert(NY)
    dow = ny.dt.dayofweek
    return pd.DataFrame(
        {
            "ny_date": ny.dt.strftime("%Y-%m-%d"),
            "slot": (ny.dt.hour * 60 + ny.dt.minute) // 30,
            "group": np.where(dow == 5, "Saturday", np.where(dow == 6, "Sunday", "weekday")),
            "utc_day": t_ms - t_ms % DAY,
            "utc_min": (t_ms % DAY) // MIN,
        },
        index=t_ms.index,
    )


def tod_norm(b: pd.DataFrame) -> pd.Series:
    """Per bar: the median of its slot's range over the last TOD_DAYS days of its group, before its day."""
    out = pd.Series(np.nan, index=b.index)
    for _, g in b.groupby("group"):
        rng = g.groupby(["ny_date", "slot"])["tr"].mean().unstack("slot").sort_index()
        norm = rng.rolling(TOD_DAYS, min_periods=TOD_MIN).median().shift(1)
        long = norm.stack(future_stack=True).rename("norm")
        out.loc[g.index] = long.reindex(pd.MultiIndex.from_frame(g[["ny_date", "slot"]])).to_numpy()
    return out


def lines(bars: pd.DataFrame) -> pd.DataFrame:
    """One symbol's 15m bars with the current line and each piece's line (all in % of prevC)."""
    b = bars.rename(columns={"t": "k"}).copy()
    prev_c = b["c"].shift(1)
    b["prev_c"] = prev_c
    b["gap_before"] = b["k"].diff() != BAR
    b["tr"] = (np.maximum(b["h"], prev_c) - np.minimum(b["l"], prev_c)) / prev_c * 100
    b["ntr"] = b["tr"].rolling(NTR_N, min_periods=NTR_N).mean().shift(1)
    b = pd.concat([b, clock(b["k"])], axis=1)
    b["norm"] = tod_norm(b)
    days = np.sort(b["utc_day"].unique())
    stress = yard_by_day(b["k"].to_numpy(), b["tr"].to_numpy(), days)
    b["stress"] = b["utc_day"].map(stress)
    b["th_now"] = np.maximum(MIN_PCT, MULT * b["ntr"])
    b["th_tod"] = np.maximum(MIN_PCT, MULT * np.maximum(b["ntr"], b["norm"]))
    b["th_sym"] = np.maximum(b["stress"], MULT * b["ntr"])
    b["th_stack"] = np.maximum(b["stress"], MULT * np.maximum(b["ntr"], b["norm"]))
    for name in ("now", "tod", "sym", "stack"):
        b.loc[b["ntr"].isna(), f"th_{name}"] = np.nan
    b.loc[b["norm"].isna(), ["th_tod", "th_stack"]] = np.nan
    b.loc[b["stress"].isna(), ["th_sym", "th_stack"]] = np.nan
    b["floor_bound"] = MIN_PCT > MULT * b["ntr"]
    b["up_pct"] = (b["h"] / prev_c - 1) * 100
    b["dn_pct"] = (1 - b["l"] / prev_c) * 100
    return b


def alerts(b: pd.DataFrame, th: str, mask: pd.Series) -> pd.DataFrame:
    """Alerts of one line on the bars in `mask`: one row per symbol, direction and 15m bar."""
    cols = ["sym", "k", "ny_date", "slot", "group", "utc_min"]
    up = b.loc[mask & (b["up_pct"] >= b[th]), cols].assign(side="up")
    dn = b.loc[mask & (b["dn_pct"] >= b[th]), cols].assign(side="down")
    return pd.concat([up, dn], ignore_index=True)


# ---------------------------------------------------------------- noise control


def cooldown(ev: pd.DataFrame, bars: int = COOL_BARS) -> pd.DataFrame:
    """Drop an alert that follows a KEPT alert of the same symbol and direction within `bars` bars."""
    keep = np.ones(len(ev), dtype=bool)
    ev = ev.sort_values(["sym", "side", "k"]).reset_index(drop=True)
    last_key, last_k = None, 0
    for i, (sym, side, k) in enumerate(zip(ev["sym"], ev["side"], ev["k"])):
        if (sym, side) == last_key and k - last_k <= bars * BAR:
            keep[i] = False
        else:
            last_key, last_k = (sym, side), k
    return ev[keep].reset_index(drop=True)


def pushes(ev: pd.DataFrame, broad: int = BROAD) -> pd.DataFrame:
    """One row per 15m bar and direction with the pushes sent: n, or `broad` once n reaches it."""
    n = ev.groupby(["k", "side", "ny_date", "slot", "group", "utc_min"]).size().rename("n")
    out = n.reset_index()
    out["push"] = np.minimum(out["n"], broad)
    return out


# ---------------------------------------------------------------- tables


def day_counts(ev: pd.DataFrame, dates: pd.DataFrame, weight: str | None = None) -> pd.Series:
    """Per New York date in `dates` (zero days kept): alerts, or the sum of `weight`."""
    s = ev.groupby("ny_date")[weight].sum() if weight else ev.groupby("ny_date").size()
    return s.reindex(dates["ny_date"]).fillna(0.0)


def summarise(ev: pd.DataFrame, dates: pd.DataFrame, weight: str | None = None) -> dict:
    """The clock numbers of one variant. `dates` = the New York dates counted, with their group."""
    per_day = day_counts(ev, dates, weight)
    grp = dates.set_index("ny_date")["group"]
    w = ev[weight] if weight else pd.Series(1.0, index=ev.index)
    out: dict = {"total": float(w.sum())}
    for g in GROUPS:
        d = per_day[grp[per_day.index].to_numpy() == g]
        out[g] = {
            "days": int(len(d)),
            "mean": float(d.mean()) if len(d) else float("nan"),
            "median": float(d.median()) if len(d) else float("nan"),
            "p90": float(d.quantile(0.9)) if len(d) else float("nan"),
            "max": float(d.max()) if len(d) else float("nan"),
        }
    wk = ev["group"] == "weekday"
    n_wk = max(out["weekday"]["days"], 1)
    wk_total = float(w[wk].sum())
    out["windows"] = {}
    for label, (first, n) in WINDOWS.items():
        m = wk & ev["slot"].between(first, first + n - 1)
        out["windows"][label] = {
            "per_weekday": float(w[m].sum()) / n_wk,
            "share": float(w[m].sum()) / wk_total if wk_total else float("nan"),
            "flat": n / 48,
        }
    m = ev["utc_min"] < 30
    out["windows"]["00:00-00:29 UTC"] = {
        "per_weekday": float(w[m & wk].sum()) / n_wk,
        "share": float(w[m & wk].sum()) / wk_total if wk_total else float("nan"),
        "flat": 1 / 48,
    }
    by_slot = w[wk].groupby(ev.loc[wk, "slot"]).sum()
    if len(by_slot):
        top = int(by_slot.idxmax())
        out["busiest"] = {
            "slot": f"{top // 2:02d}:{'30' if top % 2 else '00'} NY",
            "share": float(by_slot.max()) / wk_total,
        }
    return out


def fmt(x: float, nd: int = 1) -> str:
    return "-" if x != x else f"{x:,.{nd}f}"


def table(title: str, cols: dict[str, dict], note: str) -> list[str]:
    names = list(cols)
    out = [
        f"### {title}\n",
        note + "\n",
        "| | " + " | ".join(names) + " |",
        "|---|" + "---|" * len(names),
    ]

    def row(label: str, get) -> None:
        out.append(f"| {label} | " + " | ".join(get(cols[n]) for n in names) + " |")

    for g in GROUPS:
        row(f"a {g}: mean a day", lambda c, g=g: fmt(c[g]["mean"]))
    row(
        "weekday: middle day / busy day (p90) / busiest",
        lambda c: "/".join(fmt(c["weekday"][k], 0) for k in ("median", "p90", "max")),
    )
    for label in list(WINDOWS) + ["00:00-00:29 UTC"]:
        flat = cols[names[0]]["windows"][label]["flat"]
        row(
            f"{label}: a weekday, and share (flat {flat:.1%})",
            lambda c, label=label: (
                f"{fmt(c['windows'][label]['per_weekday'])} ({c['windows'][label]['share']:.1%})"
            ),
        )
    row(
        "busiest weekday half hour",
        lambda c: f"{c['busiest']['slot']} {c['busiest']['share']:.1%}" if "busiest" in c else "-",
    )
    return out + [""]


def variants(b: pd.DataFrame, mask: pd.Series, with_sym: bool) -> dict[str, dict]:
    dates = b.loc[mask, ["ny_date", "group"]].drop_duplicates().sort_values("ny_date")
    now = alerts(b, "th_now", mask)
    tod = alerts(b, "th_tod", mask)
    cols = {
        "current rule": summarise(now, dates),
        "time-of-day floor": summarise(tod, dates),
        "cooldown 30m": summarise(cooldown(now), dates),
        "grouping (pushes)": summarise(pushes(now), dates, "push"),
    }
    if with_sym:
        cols["per-symbol floor"] = summarise(alerts(b, "th_sym", mask), dates)
        stack = alerts(b, "th_stack", mask)
        cols["stack (alerts)"] = summarise(cooldown(stack), dates)
        cols["stack (pushes)"] = summarise(pushes(cooldown(stack)), dates, "push")
    else:
        both = cooldown(tod)
        cols["floor + cooldown"] = summarise(both, dates)
        cols["floor + cooldown + grouping (pushes)"] = summarise(pushes(both), dates, "push")
    return cols


def by_class(b: pd.DataFrame, mask: pd.Series) -> list[str]:
    out = [
        "### By kind of symbol (current rule, the same bars as Table A)\n",
        "Alerts a symbol a day by day group, and how often the flat 0.75% sets the line instead of the "
        "symbol's own range. The last column is how far the line sits in multiples of the symbol's "
        "normal 15m range on weekdays (3.0 = the range sets it).\n",
        "| kind | symbols | weekday | Saturday | Sunday | floor-bound: weekday / Saturday / Sunday | line in ranges, weekday middle |",
        "|---|---|---|---|---|---|---|",
    ]
    ev = alerts(b, "th_now", mask).merge(b[["sym", "cls"]].drop_duplicates(), on="sym")
    bm = b[mask]
    for cls in list(CLASS_LABEL.values()) + ["newer listing"]:
        d = bm[bm["cls"] == cls]
        if d.empty:
            continue
        cells = []
        for g in GROUPS:
            dg = d[d["group"] == g]
            sym_days = dg.groupby("sym")["ny_date"].nunique().sum()
            n = ((ev["cls"] == cls) & (ev["group"] == g)).sum()
            cells.append(fmt(n / sym_days, 2) if sym_days else "-")
        fb = "/".join(
            f"{d.loc[d['group'] == g, 'floor_bound'].mean():.0%}"
            if (d["group"] == g).any()
            else "-"
            for g in GROUPS
        )
        wk = d[d["group"] == "weekday"]
        mult = (wk["th_now"] / wk["ntr"]).median()
        out.append(
            f"| {cls} | {d['sym'].nunique()} | " + " | ".join(cells) + f" | {fb} | {fmt(mult)}x |"
        )
    return out + [""]


def half_hours(b: pd.DataFrame, mask: pd.Series) -> pd.DataFrame:
    """Alerts a weekday in each New York half hour: current rule, time-of-day floor, and pushes."""
    dates = b.loc[mask & (b["group"] == "weekday"), "ny_date"].nunique()
    now = alerts(b, "th_now", mask)
    tod = cooldown(alerts(b, "th_tod", mask))
    out = pd.DataFrame(index=range(48))
    out["current"] = now[now["group"] == "weekday"].groupby("slot").size()
    out["floor_cooldown"] = tod[tod["group"] == "weekday"].groupby("slot").size()
    p = pushes(tod)
    out["floor_cooldown_grouped"] = p[p["group"] == "weekday"].groupby("slot")["push"].sum()
    return (out.fillna(0) / max(dates, 1)).round(2)


# ---------------------------------------------------------------- post-hoc


def dial(b: pd.DataFrame, mask: pd.Series, with_sym: bool = False) -> list[str]:
    """The norm's multiple m as a dial; with_sym puts the stress bar in place of the flat 0.75%."""
    floor = "1 stress bar" if with_sym else "0.75%"
    out = [
        f"### POST-HOC 1{'b' if with_sym else 'a'}: the time-of-day dial"
        f" ({'with the per-symbol floor, Table B' if with_sym else 'Table A'}'s bars)\n",
        f"Line = max({floor}, 3 x recent range, m x this half hour's norm). 'Pushes' = after the 30-minute "
        "cooldown and the grouping. The first column is the rule as it runs today.\n",
        "| | current rule | m = 1 | m = 1.5 | m = 2 | m = 3 |",
        "|---|---|---|---|---|---|",
    ]
    dates = b.loc[mask, ["ny_date", "group"]].drop_duplicates().sort_values("ny_date")
    base = np.maximum(b["stress"], MULT * b["ntr"]) if with_sym else b["th_now"]
    evs = {"current rule": alerts(b, "th_now", mask)}
    for m in (1.0, 1.5, 2.0, 3.0):
        evs[f"m = {m:g}"] = alerts(b.assign(th_m=np.maximum(base, m * b["norm"])), "th_m", mask)
    res = {k: summarise(e, dates) for k, e in evs.items()}
    psh = {k: summarise(pushes(cooldown(e)), dates, "push") for k, e in evs.items()}
    for g in GROUPS:
        out.append(
            f"| a {g}: alerts a day | " + " | ".join(fmt(r[g]["mean"]) for r in res.values()) + " |"
        )
        out.append(
            f"| a {g}: pushes a day | " + " | ".join(fmt(r[g]["mean"]) for r in psh.values()) + " |"
        )
    out.append(
        "| weekday pushes: middle day / busy day (p90) / busiest | "
        + " | ".join(
            "/".join(fmt(r["weekday"][k], 0) for k in ("median", "p90", "max"))
            for r in psh.values()
        )
        + " |"
    )
    for w in ("04:00-04:29 NY", "08:30-08:59 NY", "09:30-09:59 NY", "20:00-20:29 NY"):
        out.append(
            f"| {w}: alerts / pushes a weekday | "
            + " | ".join(
                f"{fmt(res[k]['windows'][w]['per_weekday'])} / {fmt(psh[k]['windows'][w]['per_weekday'])}"
                for k in res
            )
            + " |"
        )
    out.append(
        "| busiest weekday half hour (alerts) | "
        + " | ".join(f"{r['busiest']['slot']} {r['busiest']['share']:.1%}" for r in res.values())
        + " |"
    )
    return out + [""]


def dropped(b: pd.DataFrame, mask: pd.Series) -> list[str]:
    out = [
        "### POST-HOC 2: what goes quiet under the stack's line (Table B's bars, before the cooldown)\n",
        "The current rule's alerts, split by whether the stack's line alerts on the same symbol, direction "
        "and bar. 'Bar went' = the furthest the 15m bar got from prevC in the alert's direction (hindsight).\n",
        "| day group | | alerts a day | bar went, middle | went 2% or more, a day | went 3% or more, a day | went 5% or more, a day |",
        "|---|---|---|---|---|---|---|",
    ]
    d = b[mask]
    rows = []
    for side, col in (("up", "up_pct"), ("down", "dn_pct")):
        hit = d[d[col] >= d["th_now"]]
        rows.append(
            pd.DataFrame(
                {
                    "group": hit["group"],
                    "ny_date": hit["ny_date"],
                    "went": hit[col],
                    "kept": hit[col] >= hit["th_stack"],
                }
            )
        )
    ev = pd.concat(rows, ignore_index=True)
    n_days = d[["ny_date", "group"]].drop_duplicates().groupby("group").size()
    for g in GROUPS:
        for kept, label in ((True, "still alerts"), (False, "goes quiet")):
            e = ev[(ev["group"] == g) & (ev["kept"] == kept)]
            nd = max(int(n_days.get(g, 0)), 1)
            out.append(
                f"| {g} | {label} | {fmt(len(e) / nd)} | {fmt(e['went'].median(), 2)}% | "
                + " | ".join(fmt((e["went"] >= x).sum() / nd) for x in (2, 3, 5))
                + " |"
            )
    return out + [""]


def by_class_stack(b: pd.DataFrame, mask: pd.Series) -> list[str]:
    out = [
        "### POST-HOC 3: by kind of symbol, current rule against the stack with its cooldown (Table B's bars)\n",
        "Alerts a symbol a day. The stack's floor in the last column is the middle symbol's stress 15m bar.\n",
        "| kind | symbols | weekday: current / stack | Saturday: current / stack | Sunday: current / stack | stack's floor |",
        "|---|---|---|---|---|---|",
    ]
    kinds = b[["sym", "cls"]].drop_duplicates()
    now = alerts(b, "th_now", mask).merge(kinds, on="sym")
    stk = cooldown(alerts(b, "th_stack", mask)).merge(kinds, on="sym")
    bm = b[mask]
    for cls in list(CLASS_LABEL.values()) + ["newer listing"]:
        d = bm[bm["cls"] == cls]
        if d.empty:
            continue
        cells = []
        for g in GROUPS:
            sym_days = d[d["group"] == g].groupby("sym")["ny_date"].nunique().sum()
            pair = [
                ((e["cls"] == cls) & (e["group"] == g)).sum() / sym_days
                if sym_days
                else float("nan")
                for e in (now, stk)
            ]
            cells.append(f"{fmt(pair[0], 2)} / {fmt(pair[1], 2)}")
        floor = d.groupby("sym")["stress"].last().median()
        out.append(
            f"| {cls} | {d['sym'].nunique()} | " + " | ".join(cells) + f" | {fmt(floor, 2)}% |"
        )
    return out + [""]


# ---------------------------------------------------------------- pace


def pace(b: pd.DataFrame, syms: list[str]) -> pd.DataFrame:
    """Current-rule alerts placed on 1m bars, with how much of the move came in the last minutes."""
    rows = []
    for sym in syms:
        m1 = load(sym, "1m")
        if m1.empty:
            continue
        bs = b[(b["sym"] == sym) & b["th_now"].notna() & (b["k"] >= m1["t"].iloc[0])]
        close_at = m1.set_index("t")["c"]
        m1 = m1.assign(k=m1["t"] - m1["t"] % BAR)
        for k, sub in m1.groupby("k"):
            hit = bs[bs["k"] == k]
            if hit.empty:
                continue
            r = hit.iloc[0]
            for side, sign in (("up", 1), ("down", -1)):
                line = r["prev_c"] * (1 + sign * r["th_now"] / 100)
                reach = sub["h"] >= line if sign == 1 else sub["l"] <= line
                if not reach.any():
                    continue
                t = int(sub.loc[reach, "t"].iloc[0])
                row = {
                    "sym": sym,
                    "side": side,
                    "k": int(k),
                    "t": t,
                    "group": r["group"],
                    "slot": int(r["slot"]),
                    "th": float(r["th_now"]),
                    "floor_bound": bool(r["floor_bound"]),
                    "min_in_bar": (t - int(k)) // MIN,
                }
                for n in (1, 3, 5):
                    before = close_at[close_at.index < t - (n - 1) * MIN]
                    ref = before.iloc[-1] if len(before) else np.nan
                    row[f"share_{n}m"] = sign * (line - ref) / (sign * (line - r["prev_c"]))
                rows.append(row)
    return pd.DataFrame(rows)


def pace_lines(p: pd.DataFrame) -> list[str]:
    out = ["### Pace: how much of the move arrived in the last minutes (1m bars, current rule)\n"]
    if p.empty:
        return out + ["No alert inside the 1m window.\n"]
    days = (p["t"].max() - p["t"].min()) / DAY
    out.append(
        f"{len(p)} alerts over {days:.1f} days of 1m bars. Share of the line's distance covered in the "
        "last N minutes: 1.0 or more = the whole move came inside that stretch.\n"
    )
    out += [
        "| day group | alerts | on the 0.75% floor | minute of the bar, middle | last 1m, middle | last 3m, middle | last 5m, middle | whole move inside 3m | under half inside 5m |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for g in GROUPS:
        d = p[p["group"] == g]
        if len(d) < 20:
            out.append(f"| {g} | {len(d)} | (under 20: no middle value) | | | | | | |")
            continue
        out.append(
            f"| {g} | {len(d)} | {d['floor_bound'].mean():.0%} | {d['min_in_bar'].median():.0f} | "
            f"{d['share_1m'].median():.2f} | {d['share_3m'].median():.2f} | {d['share_5m'].median():.2f} | "
            f"{(d['share_3m'] >= 1).mean():.0%} | {(d['share_5m'] < 0.5).mean():.0%} |"
        )
    return out + [""]


# ---------------------------------------------------------------- run


def build() -> pd.DataFrame:
    cls = classes()
    frames = []
    for sym in universe():
        bars = load(sym, "15m")
        if len(bars) <= NTR_N + 1:
            continue
        b = lines(bars)
        b["sym"] = sym
        b["cls"] = CLASS_LABEL.get(cls.get(sym, ""), "newer listing")
        frames.append(b)
    return pd.concat(frames, ignore_index=True)


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument(
        "--write", action="store_true", help="write results/tvb52_spike_xyz_clock.md and .json"
    )
    ap.add_argument("--no-pace", action="store_true", help="skip the 1m pace read")
    args = ap.parse_args(argv)

    b = build()
    scored = b["th_now"].notna()
    first, last = b.loc[scored, "k"].min(), b.loc[scored, "k"].max()
    span = f"{pd.to_datetime(first, unit='ms', utc=True):%Y-%m-%d} to {pd.to_datetime(last, unit='ms', utc=True):%Y-%m-%d %H:%M} UTC"
    hol = sorted(set(b.loc[scored, "ny_date"]) & HOLIDAYS)
    out = [
        "## TVB-52 alert clock on xyz perps: the scanner's [SPIKE] rule, replayed on 15m bars\n",
        f"{b['sym'].nunique()} live symbols, bars with a line {span}. A count of alerts, not a trade study. "
        f"Exchange holidays inside the window (counted as weekdays): {', '.join(hol) or 'none'}. "
        f"Bars that follow a gap in the data: {b['gap_before'].mean():.1%} of all bars "
        f"({(b.groupby('sym')['gap_before'].mean() > 0.05).sum()} symbols with more than 5%).\n",
    ]
    mask_a = scored & b["norm"].notna()
    mask_b = mask_a & b["stress"].notna()
    cols_a = variants(b, mask_a, with_sym=False)
    cols_b = variants(b, mask_b, with_sym=True)

    def days_note(mask: pd.Series) -> str:
        d = b.loc[mask, ["ny_date", "group"]].drop_duplicates()
        n = d.groupby("group").size()
        return (
            f"Days counted: {n.get('weekday', 0)} weekdays, {n.get('Saturday', 0)} Saturdays, "
            f"{n.get('Sunday', 0)} Sundays; {b.loc[mask, 'sym'].nunique()} symbols. All symbols together."
        )

    out += table("Table A: alerts a day, all xyz symbols together", cols_a, days_note(mask_a))
    out += table("Table B: with the per-symbol floor (shorter window)", cols_b, days_note(mask_b))
    out += by_class(b, mask_a)
    hh = half_hours(b, mask_a)
    out += [
        "### Alerts a weekday by New York half hour (Table A's bars)\n",
        "| half hour | current rule | floor + cooldown | floor + cooldown, grouped pushes |",
        "|---|---|---|---|",
    ]
    out += [
        f"| {s // 2:02d}:{'30' if s % 2 else '00'} | {r.current} | {r.floor_cooldown} | {r.floor_cooldown_grouped} |"
        for s, r in hh.iterrows()
    ]
    out.append("")
    out += (
        dial(b, mask_a)
        + dial(b, mask_b, with_sym=True)
        + dropped(b, mask_b)
        + by_class_stack(b, mask_b)
    )
    p = pd.DataFrame()
    if not args.no_pace:
        p = pace(b, sorted(b["sym"].unique()))
        out += pace_lines(p)
    text = "\n".join(out)
    print(text)
    if args.write:
        RESULTS.mkdir(exist_ok=True)
        (RESULTS / "tvb52_spike_xyz_clock.md").write_text(
            text + "\n", encoding="utf-8", newline="\n"
        )
        payload = {
            "span": span,
            "table_a": cols_a,
            "table_b": cols_b,
            "half_hours": hh.to_dict("index"),
        }
        (RESULTS / "tvb52_spike_xyz_clock.json").write_text(
            json.dumps(payload, indent=1) + "\n", encoding="utf-8", newline="\n"
        )
        if len(p):
            p.to_parquet(RESULTS / "tvb52_spike_xyz_pace.parquet", index=False)


if __name__ == "__main__":
    main()
