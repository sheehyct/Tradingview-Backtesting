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
- **No review is requested yet.** On 2026-12-23 the owner said a Codex review before the next
  deployment is possible ("possibly one codex review before deployment"). He has not asked for it.
  Its subject would be the TVB-59 program (`analysis/momentum/spike_fade_drop_arm.py`, its service
  file and its tests), committed 2026-12-23 as `bd7446e` and not started. If the owner asks, set the
  status to REQUESTED; the rest of this file is ready.
- Earlier requests that were never picked up stay set aside: TVB-45 (`a914880..04d8612`) and
  TVB-44. No audit file exists for either, nor for TVB-46, TVB-47 or TVB-49 to TVB-56.
- Latest session: the TVB-57 review (2026-12-22 to 2026-12-23). It is itself a review: a second
  model rebuilt the nine claims of `analysis/momentum/SPIKE_FADE_REVIEW_PACKET.md` with separate
  code (`analysis/momentum/review/`) and answered in `SPIKE_FADE_REVIEW_ANSWER.md`. The packet's
  author checked that answer in TVB-58 (packet section 13). Read only: nothing built, started,
  stopped or traded.

## Commits (for the record, not a work order)

| Repo | Local path | Range / commits |
|------|------------|-----------------|
| tradingview-backtesting (this repo, `main`) | `C:/Strat_Trading_Bot/tradingview-backtesting` | `4a9f1ed..52d03cb` (4a9f1ed is the commit the session started from; the range also holds ae5a609, TVB-58, another session). |
| tradingview-backtesting (this repo, `main`) | `C:/Strat_Trading_Bot/tradingview-backtesting` | `27a6d67..bd7446e`: the TVB-59 program, one commit. This is the range for the Codex review, if asked for. |

Raw bars, trade data, the model file and the sandbox logs are gitignored and re-fetchable or
re-recordable; the rerun commands are at the end of the answer.

## If the Codex review is asked for

Read first: packet section 2 (the rules, with the two lines changed 2026-12-23) and section 13,
then the program's docstring (it holds every rule), then `SPIKE_FADE_REVIEW_ANSWER.md` sections 1
and 3.2.

Focus areas: that the program does each line of packet section 2 and nothing else; the loss switch
(reads EVERY drop alert, bought or skipped; the middle of the book at the touch to the middle ten
minutes later, less 0.045%; 3%; 24 hours from the reading; kept across a restart and across a
failed account); the ten-minute sell retried until flat with every try logged; three open at most
and the room-based size; the simulated $10,000 account (floor with open trades counted, target on
closed trades, fees at the owner's rate); that it refuses any key that is not a sandbox key; what a
restart or a feed outage does to open trades, waiting readings and the pause; MFP's shared limits
beside the running model arms (requests a minute, price connections); that no key, account id or
server address is in the repo.

Already checked, so not needed again unless something looks wrong: the requests, fields and limits
against MyFundedPerps' documents (two passes, 2026-12-23), and the program run on the real trades of
four crash days (`SPIKE_FADE_RECEIPT.md`, "The program for Sandbox 8 and 9").

Write any audit to `docs/reviews/tvb59-codex-audit.md` (copy `docs/reviews/_TEMPLATE.md`).
