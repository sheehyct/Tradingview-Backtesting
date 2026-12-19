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
  TVB-44. No audit file exists for either, nor for TVB-46, TVB-47, TVB-49 or TVB-50.
- Latest session: TVB-50 (2026-12-19). Exploratory: a desk check of three spike-line rules on
  history (the scanner's rolling line against two lines fixed per coin), three more sandbox arms
  on the owner's MyFundedPerps sandbox accounts (the far line traded by resting limit and by
  market order, plus a market twin of the TVB-49 wick-fill arm) with a pair report, and
  failure-path fixes in the shared sandbox runner. Real orders on sandbox accounts only
  (simulated money). No engine change, no Pine, no prereg.

## Commits (for the record, not a work order)

| Repo | Local path | Range / commits |
|------|------------|-----------------|
| tradingview-backtesting (this repo, `main`) | `C:/Strat_Trading_Bot/tradingview-backtesting` | `6a85f52..eb95b2c` (6a85f52 is the commit the session started from; eb95b2c is the close-out; `git diff --name-status` over it lists all 14 files). |

Raw bars, trade tapes and the sandbox logs are gitignored and re-fetchable or re-recordable; the
run commands are at the end of the receipt.

## If a review is asked for later

Read first: `analysis/momentum/SPIKE_FADE_RECEIPT.md` (the TVB-50 section), then
`spike_fade_arms.py` (its docstring holds every rule and what the report counts),
`spike_fade_arms_report.py`, `spike_fade_lines.py`, and the changed parts of
`spike_fade_sandbox.py`.

Focus areas: the market arm's touch rule against the scanner's (the first book whose middle is at
or beyond the line, once per coin, side and 15-minute bar); the pairing of a market touch with the
limit order of the same bar, coin and side, and the report's readings of "resting at the touch"
and "the mark reached the line"; the three failure paths and their fixes (a refused fills read is
retried, a failed arm is stood down at once, replayed position messages are ignored); the read
budgets two programs share on one key; the desk check's fixed-line definitions and its flagged
hindsight cut; whether every receipt sentence is carried by a script's printed output and both
directions are stated with equal weight.

Write any audit to `docs/reviews/tvb50-codex-audit.md` (copy `docs/reviews/_TEMPLATE.md`).
