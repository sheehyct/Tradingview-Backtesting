# CURRENT REVIEW REQUEST -- tradingview-backtesting

> Entry point for external reviewers. If you are Codex (`/session-review`) or any other
> external review agent pointed at this repo: this file is your work order. It
> always describes the LATEST requested session review and is rewritten by
> `/session-end` each session. The permanent per-session record is the
> `### External Review` block in `docs/HANDOFF.md`; for the CURRENT request,
> this file wins if the two disagree. Full contract:
> `docs/EXTERNAL_REVIEW_PROTOCOL.md`.

## Status

- Status: N/A
  <!-- REQUESTED | RETURNED (audit file written) | ADDRESSED | N/A -->
- **No review is requested.** The owner's standing word, 2026-11-21: no external reviews while
  the work is exploratory. A review will be requested when a line of this research is about to
  become a notice field, a watch table or a rule.
- Earlier requests that were never picked up stay set aside: TVB-45 (`a914880..04d8612`) and
  TVB-44. No audit file exists for either, nor for TVB-46, TVB-47 or TVB-49.
- Latest session: TVB-49 (2026-12-18 to 12-19). Exploratory: the spike-fade event study on every
  hip3-scanner `[SPIKE]` alert, the scalp view, the MyFundedPerps cost check, an SMD v5.1 Python
  port, and a sandbox runner that places real limit orders on the owner's MFP sandbox account
  (simulated money). No engine change, no Pine, no prereg.

## Commits (for the record, not a work order)

| Repo | Local path | Range / commits |
|------|------------|-----------------|
| tradingview-backtesting (this repo, `main`) | `C:/Strat_Trading_Bot/tradingview-backtesting` | `edcbe00..43cfdf1` (edcbe00 is the commit the session started from; 43cfdf1 is the close-out; `git diff --name-status` over it lists all 37 files). |

Raw bars, trade tapes and the sandbox logs are gitignored and re-fetchable or re-recordable; the
run commands are at the end of the receipt.

## If a review is asked for later

Read first: `analysis/momentum/SPIKE_FADE_RECEIPT.md`, then `spike_fade_study.py` (the alert
replay), `spike_fade_scalp.py`, `spike_fade_costs.py`, then `spike_fade_sandbox.py` and
`spike_fade_sandbox_report.py`.

Focus areas: the alert replay against the scanner's rule (the first minute over the line; the
scanner reads the venue mid, the replay trade highs and lows); the spread estimate from the trade
tape and its one-tick calm-market check; the resting-limit fill assumption and the wick split
behind it; the sandbox runner's safety (sandbox-only key and hosts, a stop on any order or
position it did not create, flatten on every exit, a close confirmed by the position event, the
20-order cap, the GET budget, the clock offset); whether every receipt sentence is carried by a
script's printed output and both directions are stated with equal weight.

Write any audit to `docs/reviews/tvb49-codex-audit.md` (copy `docs/reviews/_TEMPLATE.md`).
