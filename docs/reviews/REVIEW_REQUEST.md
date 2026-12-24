# CURRENT REVIEW REQUEST -- tradingview-backtesting

> Entry point for external reviewers. If you are Codex (`/session-review`) or any other
> external review agent pointed at this repo: this file is your work order. It
> always describes the LATEST requested session review and is rewritten by
> `/session-end` each session. The permanent per-session record is the
> `### External Review` block in `docs/HANDOFF.md`; for the CURRENT request,
> this file wins if the two disagree. Full contract:
> `docs/EXTERNAL_REVIEW_PROTOCOL.md`.

## Status

- Status: ADDRESSED (2026-12-23, in TVB-60; the verdict was BLOCK; `docs/reviews/tvb59-codex-audit.md`)
  <!-- REQUESTED | RETURNED (audit file written) | ADDRESSED | N/A -->
- Session: TVB-59, the drops-only program for two sandbox accounts, and everything behind it since TVB-52.
  Requested by the owner 2026-12-23: one review of everything, before anything is started.
- Audit output: `docs/reviews/tvb59-codex-audit.md` (copy `docs/reviews/_TEMPLATE.md`).
- What was done with each finding: `docs/reviews/tvb60-claude-review.md`, section 3. The Claude review the
  owner asked for is that same file. API Sandbox 8 and 9 were started in TVB-61 on the owner's word
  (2026-12-23 20:40 ET); when this line was first written nothing was running on them.
- Set aside, not part of this request: TVB-45 (`a914880..04d8612`) and TVB-44.
- **TVB-61 (2026-12-23) requested no review.** It changed one report's arithmetic (two tests) and documents,
  and carried out the rollout: both services now run on the server, API Sandbox 6 and 7 on the fixed code and
  API Sandbox 8 and 9 on the program reviewed here. Its range and
  focus are in the TVB-61 entry's External Review block in `docs/HANDOFF.md`.
- **TVB-62 (2026-12-24) requested no review.** Documents only: the handoff, the next session's prompt, and a
  dated read of the server on two ledger cards and in the rollout notes. No code, rule or test changed. Its
  range is in the TVB-62 entry's External Review block in `docs/HANDOFF.md`.

### If a second pass is wanted (not requested; the owner decides)

Owner, 2026-12-23: not before the sandbox start. Worth requesting before this logic goes near a paid
evaluation or a live account, or if the sandbox run shows something nobody can explain.

The program was largely rewritten after this review, so the text below describes the old one. A second
pass would review `060f308..HEAD` on `main` and write to `docs/reviews/tvb60-codex-audit.md`. Read first:
the TVB-60 entry at the top of `docs/HANDOFF.md`, then `docs/reviews/tvb60-claude-review.md` (sections 3,
8 and 9), then `analysis/momentum/spike_fade_drop_arm.py` from its docstring. Most useful: any path that
leaves a filled buy with no sell, or sends a sell to the wrong position, when two things go wrong at once;
the stop's last look; and the two edits to `spike_fade_sandbox.py` against the three programs that run it.
Expected from `uv run pytest tests -q`: 814 passed, 3 skipped, no known failure (812 at the close of TVB-60;
TVB-61 added two report tests).

---

The request as it was sent for TVB-59 follows, unchanged.

## Commits to review

| Repo | Local path | Range / commits |
|------|------------|-----------------|
| tradingview-backtesting (this repo, `main`) | `C:/Strat_Trading_Bot/tradingview-backtesting` | `e0aa79b..1f670ed` (e0aa79b is the TVB-51 close-out, so the range starts with TVB-52's first commit; it holds this session, TVB-52, and the second model's TVB-57 review session) |

The new program is `bd7446e` (one commit). It is built on three older files that this range does not show; read them
whole at the head commit, because they run on the server today and the new program inherits them:
`analysis/momentum/spike_fade_sandbox.py`, `spike_fade_arms.py`, `spike_fade_model_arm.py`.

Raw bars, trade data, the model file and the sandbox logs are ignored by git, so the replays cannot be rerun from a
fresh clone without fetching the data first (commands at the end of `SPIKE_FADE_RECEIPT.md`). The tests need none of it:
`uv run pytest tests -q`. Expected: 1 known failure, listed below. (At the TVB-59 pin. After TVB-60: none.)

## Read first, in this order

1. `CLAUDE.md`, then the TVB-59 entry at the top of `docs/HANDOFF.md`.
2. `analysis/momentum/SPIKE_FADE_REVIEW_PACKET.md`: section 2 (every rule, approved by the owner) and section 13
   (the numbers that count now; where earlier sections disagree with it, 13 wins).
3. `deploy/SPIKE_FADE_RESTART_NOTES.md`: what a stop, a restart and the rollout do, with five questions for you.
4. `analysis/momentum/spike_fade_drop_arm.py`, its docstring first, then `deploy/spike-fade-drop-arm.service` and
   `tests/test_spike_fade_drop_arm.py`.
5. For part C: `SPIKE_FADE_RECEIPT.md` from TVB-53 on, and `SPIKE_FADE_REVIEW_ANSWER.md`.

## What to review, most important first

**A. The program, before it is trusted with an account.**
- Does it do each line of packet section 2, and nothing that is not there?
- The ten-minute sell: is there any path (a refusal, an outage, a crash, a restart, a failed account, an order still
  on its way) that leaves a trade open with nothing trying to close it?
- The loss switch: every drop alert read, bought or skipped; middle of the book at the touch to the middle ten
  minutes later, less 0.045%; at -3.00 or lower no buying for 24 hours from the reading, started again by every new
  one; kept across a restart and into the next $10,000 account.
- Three open at most and the size from the room above $9,500, also while the account stream is silent.
- The $10,000 account: the floor counts open trades, the target counts closed ones, fees at 0.01% a fill, no trade
  counted twice or never.
- It refuses any key that is not a sandbox key. No key, account id or server address is in the repo.

**B. The restart and the rollout** (`deploy/SPIKE_FADE_RESTART_NOTES.md`). The owner wants every consequence understood
before any program is restarted. Check section 2 against the code. Judge the options in section 3. Answer section 5.

**C. The evidence.** Whether the receipt's sentences are carried by the scripts' output, in both directions; anything
that looks ahead; whether the rules fixed in advance (TVB-55 and TVB-56) were followed; whether the three-slot results
depend on the order of same-minute alerts. This part is replayed history already studied: say what it does and does
not show. It is not asked whether the strategy should exist.

## Known, so not a finding

- **The gap in the program running on Sandbox 6 and 7:** after a failed $10,000 account, the next trade on a coin that
  was open at the failure gets no timed close. Test: `test_the_first_trade_after_a_failed_account_gets_its_timed_close`
  in `tests/test_spike_fade_model_arm.py`, marked as a known failure. The new program does not have it. Useful from you:
  whether the one-line fix is enough.
- Alerts that fire while the new program is down are never read. No rule covers it.
- Fees and spread in the replays are flat, the same in a crash. The crash-day runs of the program fill at once at the
  traded price, which is kinder than a crash would be.
- Checked twice against MyFundedPerps' documents on 2026-12-23 by a read-only agent: requests, fields, limits.

## Output

Write the audit to `docs/reviews/tvb59-codex-audit.md`. For each finding: severity, file and line, the exact case in
which it goes wrong, and what it would do to an open trade or to the account. Put the ones that must be fixed before a
start first, and say plainly if there are none. Do not change code, start or stop any program, or connect to
MyFundedPerps or a server.
