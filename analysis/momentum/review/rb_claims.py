"""Review rebuild, claims 1 to 4, 6 and 7 from my own replay (rb_core, rb_account).

uv run python -m analysis.momentum.review.rb_claims
"""

from __future__ import annotations

import json

import numpy as np

from analysis.momentum.review import rb_account as ra
from analysis.momentum.review import rb_core as rc

OUT = rc.REPO / "analysis" / "momentum" / "results" / "review_claims_1_to_7.json"
DRAWS = 60


def main() -> None:
    rep = {}
    for table in ("first", "second"):
        ev, lo, hi, _ = rc.cached(table)
        for span, (tb, _a, _b) in rc.SPANS.items():
            if tb != table:
                continue
            m = rc.span_mask(ev, span)
            out = rep.setdefault(span, {})
            # claims 1, 2, 7: every alert
            for side in ("down", "up"):
                s = ev[m & (ev["side"] == side).to_numpy()]
                r = s["ret10"].to_numpy()
                a, b = rc.day_bootstrap(r, s["day"].to_numpy())
                out[side] = {
                    "n": len(s),
                    "avg": float(r.mean()),
                    "lo": a,
                    "hi": b,
                    "late": float(s["late"].mean()),
                    "holds": {h: float(s[f"ret{h}"].mean()) for h in rc.HOLDS},
                }
            d = m & (ev["side"] == "down").to_numpy()
            e = ev[d].reset_index(drop=True)
            by_day = e.groupby("day")["ret10"].agg(["sum", "count", "mean"]).sort_values("sum")
            worst = by_day.index[0]
            out["worst_day"] = {
                "day": worst,
                "drops": int(by_day.iloc[0]["count"]),
                "avg": float(by_day.iloc[0]["mean"]),
                "sum": float(by_day.iloc[0]["sum"]),
                "next_sum": float(by_day.iloc[1]["sum"]),
                "avg_without": float(e[e["day"] != worst]["ret10"].mean()),
            }
            # claims 3, 4, 6: the account
            t, sym, r = e["t"].to_numpy(), e["symbol"].to_numpy(), e["ret10"].to_numpy()
            w = ra.worst_marks(True, e["entry"].to_numpy(), lo[d], hi[d])
            wl = ra.worst_marks(True, e["c0"].to_numpy(), lo[d], hi[d])
            runs = {
                "no switch": dict(ret=r, worst=w),
                "loss switch": dict(ret=r, worst=w, loss=3.0),
                "no switch, one a coin": dict(ret=r, worst=w, one_per_coin=True),
                "loss switch, one a coin": dict(ret=r, worst=w, loss=3.0, one_per_coin=True),
                "no switch, $1,000 fixed": dict(ret=r, worst=w, compound=False),
                "no switch, filled at the end of the minute": dict(
                    ret=e["late"].to_numpy(), worst=wl, first_path_minute=1
                ),
            }
            for name, kw in runs.items():
                kw.setdefault("compound", True)
                x = ra.many(DRAWS, t=t, symbol=sym, **kw)
                out[name] = {k: v for k, v in x.items() if k != "runs"}
                if name == "loss switch":
                    dds = np.array([q["dd_peak"] for q in x["runs"]])
                    out[name]["dd_peak_lo"], out[name]["dd_peak_hi"] = (
                        float(np.percentile(dds, 5)),
                        float(np.percentile(dds, 95)),
                    )
            for name, rank in (
                ("worst coin first in every tie", r),
                ("best coin first in every tie", -r),
            ):
                x = ra.simulate(t=t, symbol=sym, ret=r, worst=w, rank=rank, compound=True)
                out[name] = {
                    "ret_pct": x["ret_pct"],
                    "dd_peak": x["dd_peak"],
                    "avg": x["avg"],
                    "n": x["n"],
                }
            print(f"\n== {span}")
            print(
                f"  drops {out['down']['n']} avg {out['down']['avg']:+.3f} ({out['down']['lo']:+.3f} to {out['down']['hi']:+.3f}); "
                f"shorts {out['up']['n']} avg {out['up']['avg']:+.3f} ({out['up']['lo']:+.3f} to {out['up']['hi']:+.3f})"
            )
            wd = out["worst_day"]
            print(
                f"  worst day {wd['day']}: {wd['drops']} drops avg {wd['avg']:+.2f}; without it {wd['avg_without']:+.3f}"
            )
            for name in list(runs) + [
                "worst coin first in every tie",
                "best coin first in every tie",
            ]:
                x = out[name]
                print(
                    f"  {name:44s} {x['ret_pct']:+6.1f}% / {x['dd_peak']:4.1f}%  avg taken {x['avg']:+.3f}  trades {x['n']:.0f}"
                )
    OUT.write_text(json.dumps(rep, indent=1, default=float))


if __name__ == "__main__":
    main()
