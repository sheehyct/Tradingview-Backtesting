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
  TVB-44. No audit file exists for either, nor for TVB-46, TVB-47, TVB-49, TVB-50 or TVB-51.
- Latest session: TVB-51 (2026-12-20). Exploratory: the first sandbox trades read for best and
  worst point with an exit replay, a walk-forward what-if on the replayed alerts, a tree model on
  live inputs, and two model-filtered sandbox arms sized as a $10,000 prop account, started as a
  service on the owner's server. Real orders on sandbox accounts only (simulated money). No
  engine change, no Pine, no prereg.

## Commits (for the record, not a work order)

| Repo | Local path | Range / commits |
|------|------------|-----------------|
| tradingview-backtesting (this repo, `main`) | `C:/Strat_Trading_Bot/tradingview-backtesting` | `3501cd4..{pending push}` (3501cd4 is the commit the session started from). |

Raw bars, the model file and the sandbox logs are gitignored and re-fetchable or re-recordable;
the run commands are at the end of the receipt.

## If a review is asked for later

Read first: `analysis/momentum/SPIKE_FADE_RECEIPT.md` (the two TVB-51 sections), then
`spike_fade_model_arm.py` (its docstring holds every rule), `spike_fade_model.py`,
`spike_fade_walkforward.py`, `spike_fade_exit_replay.py`, and the changed parts of
`spike_fade_sandbox.py`.

Focus areas: that the live row builder and the history's give the same numbers and a fit cannot
see past its cut; the walk-forward's daily freeze and its no-leak test; the simulated account
(floor with open trades at bid / ask, target on closed trades, attempts, fees at the owner's
rate); the cap on open trades and the room-based size; what a restart does to open trades and to
the book; the choice of the prior levels, made on the scored period; whether every receipt
sentence is carried by a script's printed output and both directions are stated with equal
weight.

Write any audit to `docs/reviews/tvb51-codex-audit.md` (copy `docs/reviews/_TEMPLATE.md`).
