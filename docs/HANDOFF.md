# HANDOFF -- tradingview-backtesting

> Newest session entry at the TOP. Keep under 1500 lines; archive older entries to
> `docs/session_archive/` when it grows past that.

---

## Session TVB-60: the Codex review folded into the drops-only program, the Claude review done, two more readers, the evidence restated; built and tested, NOT started (COMPLETE)

**Date:** 2026-12-23
**Status:** COMPLETE. Nothing was stopped, started, installed or connected to: no server, no MyFundedPerps
(MFP) account, no order. The start is the owner's decision. Suite 812 passed, 3 skipped, no known failure;
ruff clean; secret scan clean; pushed.

**Read with this entry:** `docs/reviews/tvb60-claude-review.md` (what was checked, changed and left) and
`deploy/SPIKE_FADE_RESTART_NOTES.md` (sections 2.2, 2.4, 3, 4 and 5 rewritten).

### The owner's asks and rulings, in their terms

- "A very very important session": be diligent, assess everything appropriately. Plan mode for the fold;
  the plan was approved before any code.
- **Three rulings, 2026-12-23, written into packet section 2 before any code:**
  1. Sandbox 6 and 7: fix both gaps with the rollout. Restart that service at a flat moment as the first
     server step and watch it a quarter hour before 8 and 9 go in.
  2. After a restart or an outage: no wait. Buying resumes at the next quarter hour; the program says how
     long it was away.
  3. The $10,000 account's floor counts the fees paid on open trades and is looked at when a trade closes.

### What was accomplished

- **Every Codex finding marked "before a start" was real, and each is changed**, with a test built from
  Codex's own sequence. The two worst: a filled buy with no ten-minute sell and a fourth trade on three
  slots; a "read-only" check that could send sells and overwrite the state file.
- **What the program does differently now, in trader terms:**
  - A buy MFP answers as filled is a trade at once; its ten minutes do not wait for the account stream.
  - A buy whose fate is not known keeps its slot until there is proof. No new buy while the account
    stream is down. Sells keep running.
  - A sell, a result or a read is applied only to the trade it was sent for.
  - A stop reads both accounts afterwards and says "flat, confirmed by MFP" or what is still open; if
    it could not confirm, the service shows `failed`. That is the signal to look.
  - The switch reads the book held when the ten minutes are up, and reads before the next alert is judged.
  - `check` only reads.
- **Sandbox 6 and 7's two gaps are fixed in the shared file** (`f94e331`): a trade after a failed account
  always gets its timed sell; a trade due with no price yet is waited for, not given up after 4 seconds.
  **The server still runs the old code** until its service is restarted.
- **Two more readers after the fold.** One checked the change against MFP's documents: six points, five
  fixed. One looked for orderings of events that go wrong: seven defects on rare paths, all real, all
  fixed, plus one more found while checking them (a buy whose answer was lost and whose fill came only as a
  replayed event had no sell). Its recheck of the fixed program, about 15,900 random trades: the realistic
  mixes are clean, and two small cases it turned up were closed.
- **The evidence, restated** (receipt, section TVB-60; packet 13.1 to 13.4 corrected with dates):

| Day and hours (UTC) | No switch | With the switch |
|---|---|---|
| 2025-10-10 | -$564, account failed 21:17 | -$112, buying stopped 21:03:57 |
| 2025-02-03 | +$221 | -$20 |
| 2024-12-09 | +$169 | -$8 |
| 2026-12-04 | +$36 | -$54 |
| **2026-08-22, new** | -$185, low $9,564 | the same: the switch never came on in time |

  - The four known days come out to the cent as before the changes.
  - **"No account failed at 2 x room" held for the orderings tested, not for the rule.** On 2026-08-22,
    22 coins alerted inside one minute. In 1 of 8 orderings of that minute, 101 of 459 start days fail,
    all at that moment. On that morning's real trades, 132 to 169 of the 1,540 possible sets of three
    coins take a fresh account through $9,500. The three the tape shows first do not (low $9,562).
  - **The switch cannot help in a wave that is over inside ten minutes**: its first reading comes ten
    minutes after the first alert. Only size and the three-trade cap carry that.

### Critical synthesis of the Codex review (verdict BLOCK)

- **Agree, and acted in code:** A1 to A8, both extra findings in part B, the two low ones, C1, C2, and
  the report's "traded" (C5).
- **Agree, recorded only:** C3 (the older prop simulation redraws the past), C4 (one model input uses
  later rows) and the wording points of C5. Dated corrections in the receipt, labelled as Codex's numbers
  where not rerun. The drops-only program has no model.
- **Differ:**
  - The read budget in the worst hour is 56 of 60, not 84: MFP's page puts the market list outside the
    limit. The margin of 4 is still thin.
  - Partial fills are not handled: MFP's documents say a market order is never left partly filled, and
    103 of 103 were whole.
  - The list of unknown buys is not saved to disk; after a restart the account's own snapshot and fills
    say what is there.
  - Codex's 276 failing sets of three are from the bar replay; on real trades it is 132 to 169.
  - Codex favoured a ten-minute wait after an outage. The owner ruled no wait.
- **Left as approved, and said so:** a failed account closes every open trade; an account between $9,500
  and $9,512.50 with nothing open can neither trade nor fail; no lock against two copies on one folder.
- **What the three passes say together:** Codex found 8, the document check 6, the second reader 7 and
  one behind them. Each fresh pass over this program found ways a buy can end with no sell when two
  things go wrong at once. They are fixed; more pairs exist than were tried.

### Context for next session

- **The rollout is restart notes section 4**, each step on the owner's word in that session: end the two
  PC programs; read the server; pull; restart the model service first and watch one quarter hour; `check`;
  install and start; watch. 24 counted reads if all is flat, of 60 an hour shared by everything on the key.
- **A stop of the new service that ends `failed` means "could not confirm flat", not "crashed".** Its
  output says which account and what is open.
- No older program's `check` is read-only. Only `spike_fade_drop_arm check` is safe beside a live service,
  and it needs 2 free price connections.
- In the logs so far every reconnect of the account stream came back as a new stream with a snapshot
  (125 of 125) and no fill was ever a replayed one (0 of 328). The program's handling of a kept stream
  rests on MFP's documents alone.
- The second reader's proofs and random-trade script are outside the repo and not kept.
- **A known limit:** the program believes MFP's list of open positions once a trade is ten seconds old. In
  random runs where that list left out an open position, a trade was booked twice and once a fourth was
  open. The same before and after this session's fixes. Review file, sections 8 and 9.
- The commit before any code of this session is `5c99e8d`.

### Files created/modified

- `analysis/momentum/spike_fade_drop_arm.py` (largely rewritten), `spike_fade_drop_arm_report.py`,
  `spike_fade_drop_arm_replay.py`; `tests/test_spike_fade_drop_arm.py` (33 tests to 82)
- `analysis/momentum/spike_fade_sandbox.py` (two edits; shared with the running programs),
  `tests/test_spike_fade_model_arm.py`
- `analysis/momentum/spike_fade_amended_switch.py` (commands `orders`, `triples`; `tape` corrected),
  `review/rb_first_touch.py`; `results/tvb60_slot_order.json`, `tvb60_triples.json`,
  `tvb59_program_on_2026-08-22.json`, and the four older windows and `tvb58_tape.json` rerun
- `SPIKE_FADE_REVIEW_PACKET.md` (rulings, build list, dated corrections), `SPIKE_FADE_RECEIPT.md`
  (section TVB-60), `docs/ARM_LEDGER.md`, `deploy/SPIKE_FADE_RESTART_NOTES.md`,
  `deploy/spike-fade-drop-arm.service` (comment only)
- `docs/reviews/tvb59-codex-audit.md` (the audit, as returned), `docs/reviews/tvb60-claude-review.md` (new)

### Open

- [x] **The owner's decision on the start: deploy, in the next session, with no second Codex pass first**
      (2026-12-23, at the close). A second pass is kept for the step that risks money, or for something on
      the sandbox nobody can explain.
- [ ] The rollout, restart notes section 4. The owner says each again in that session: ending the two PC
      programs, connecting to the server, the restart of Sandbox 6 and 7, the start of 8 and 9.
- [ ] After the start: update the document that explains the strategies (the owner repeated this at the
      close; taken to mean the private strategy page): the drops-only strategy, TVB-55 to TVB-60, packet
      section 13's drawdowns, the 2026-08-22 morning.
- [ ] 2026-12-25 22:45 ET: the wick-fill week and its market twin end, if not ended before. Close-out:
      both reports with `--write`, receipt, ledger.
- [ ] Not built: Codex's fuller split of the report (admitted, sent, filled, settled, by trade across
      restarts); a lock against two copies on one folder; the ten seconds after MFP's "reconnect" notice
      (needs a third edit to the shared file).
- [ ] **This file is past 1,500 lines.** Ask the owner before archiving older entries.

### External Review (for Codex / cloud review agents)

> For Codex / other external review agents: review THIS session's work (range
> below) and write a verbatim assessment to docs/reviews/tvb60-codex-audit.md.
> See docs/EXTERNAL_REVIEW_PROTOCOL.md.

- Review status: N/A (not requested; the owner's order was one Codex review and one Claude review, both
  done. At the close the owner decided not to wait for a second pass before the sandbox start; the work
  order stays written for later)
- Commits to review: `060f308..HEAD` on `main` at the close of TVB-60 (5c99e8d, f94e331, 6e3938f, 8e88ffe,
  fcb8b45, da562e4, the record commit 67cfa20 and the three small commits after it)
- Scope / what changed: the drops-only program after the fold; two edits to the shared runner; the
  read-only check; the restart notes; the evidence corrections
- Focus areas: any path that leaves a filled buy with no sell or sells the wrong position; the stop's
  last look; the stream-health rule (no buy while down); the two shared-file edits against the three
  programs that run them
- Reviewed by: Claude (this session), a read-only agent on MFP's documents, a second reader for races
- Findings: `docs/reviews/tvb60-claude-review.md`

---

## Session TVB-59: the drops-only program for Sandbox 8 and 9 built and checked, not started; what a restart does, written down; and the record of TVB-53 to TVB-58 (COMPLETE)

**Date:** 2026-12-22 to 2026-12-23
**Status:** COMPLETE. The program is committed and pushed (bd7446e). Nothing was stopped, started, installed
or traded. Next: one Codex review of everything, then a Claude review, then the owner decides on the
start. Suite 761 passed, 3 skipped, 1 known failure (the gap below); ruff clean; secret scan clean.

**Read with this entry:** `deploy/SPIKE_FADE_RESTART_NOTES.md` (what a stop, a restart and the rollout do,
the gap, the rollout order, questions for the reviewers). This entry also stands in for the missing
entries of TVB-53 to TVB-56 and TVB-58, all from this session. The next entry down is the second
model's review session, which ran beside this one; its text is unchanged except one ticked item.

### The owner's asks and rulings, in their terms

- A paper on the Sandbox 6 and 7 strategy, judged on drawdown against return, not only prop passes. Made
  (a private page). **After the new program runs, redo that page with the updates.**
- Test on history nobody has looked at. A kill switch is worth having: it works like an option premium.
- Two sandbox accounts supplied: API Sandbox 8 and 9. No more Ascent work.
- **2026-12-23, 13:49 ET:** the whole rule table approved, the late reading included; ending the two PC
  programs approved; deployment approved.
- **13:57 ET, in the other terminal:** one last review first, possibly one by Codex. The start was held for it.
- **At the close:** Codex runs one review on everything; Claude reviews too before any deployment; every
  possible consequence of a restart is to be understood first.

### What was accomplished

- **TVB-53:** the model arms read as an ordinary account. Correction: 4 x the room passes 56% and fails 43% of
  prop accounts, not 92% and 0% (the first figures took same-minute alerts in alphabetical order).
- **TVB-54:** the model beat 59 of 60 copies taught on scrambled results, and buying every drop with no model
  did as well.
- **TVB-55, rules written first:** June 2025 to May 2026. No version held up. One day did it, 2025-10-10.
- **TVB-56, rules written first:** July 2024 to May 2025. Buying every drop held up (+0.244% a trade after costs);
  no switch earned its place in that year. A switch is insurance.
- **TVB-57:** the review packet, then the owner's two rule changes after the second model's review.
- **TVB-58:** the changed loss switch replayed with separate code in the true order of touches: +20.7% with a 3.2%
  drawdown and +28.3% with 5.9%. **My earlier claim that the first 3% switch cut the drawdown to 6.1% was wrong
  in the true order; the second model caught it.**
- **TVB-59, the program** (`spike_fade_drop_arm.py`): every rule of packet section 2, on the running arms' code
  without changing it. Report, service file, 33 tests.
  - Two reviews against MyFundedPerps' documents. The second found nothing that had to be fixed before a start and
    five weak spots, all fixed (a failed account that stopped trying to close; a silent stream that could let a fourth
    trade through; a buy merging with an old trade; a trade found after a crash with no price and no booked result;
    the last look taken one account at a time), plus two smaller points: one fixed, one written down (if
    MyFundedPerps has ended one account, a restart starts neither).
  - The finished program run on the real trades of four crash days, twice, before and after those fixes: the
    same result files. All 291 alerts match the outside measurement, all 93 bad readings agree.

| Crash day | No switch (Sandbox 8 rules) | Loss switch (Sandbox 9 rules) |
|---|---|---|
| 2025-10-10 | -$564, account failed 21:17 UTC | -$112, buying stopped 21:03:57 UTC |
| 2025-02-03 | +$221 | -$20 |
| 2024-12-09 | +$169 | -$8 |
| 2026-12-04 | +$36 | -$54 |

  Days already studied: this checks the program and adds no evidence for the strategy.

### Context for next session

- **A gap in the program running on Sandbox 6 and 7, not touched:** after a failed $10,000 account, the next trade
  on a coin that was open at the failure gets no ten-minute sell. Neither had failed. It can be run:
  `test_the_first_trade_after_a_failed_account_gets_its_timed_close`, marked as a known failure. Options and
  risks: restart notes, section 3. **The owner has not decided.**
- **A restart with no trade open costs at most the rest of one 15-minute bar.** With a trade open on Sandbox 6 or 7
  it sells early and books an estimate.
- **What the new program cannot know:** alerts that fire while it is down are never read, so the switch can be
  late if a crash starts during an outage. There is no rule for that; adding one is the owner's decision.
- Server read once on the owner's word, 2026-12-23 19:04 UTC: model service active since 2026-12-20, no restarts,
  nothing held, $9,926.98 and $9,843.33, 63 GB free, code at a0d1019, clean tree. The files it uses are the
  same at bd7446e. pytest is not installed there. The word is per session; its address is in no file of this repo.
- API Sandbox 8 and 9 were active at $100,000 and untouched. MyFundedPerps ends one at $96,000 in a day or $94,000 in
  all, so the program's own stop is $3,000.
- The strategy page's source is one hand-written HTML file, `analysis/momentum/results/tvb53_spike_fade_paper.html`
  (ignored by git, no build script). It still shows the first switch's 6.1%: replace with packet section 13.
- A safety hook refuses a `git push` that shares a command line with any `-f` flag. Push on its own line.

### Files created/modified (this session; TVB-57's review files are in the next entry)

- New programs: `analysis/momentum/spike_fade_` `accounts`, `model_stress`, `unseen`, `switch`, `deploy_check`,
  `amended_switch`, `drop_arm`, `drop_arm_replay`, `drop_arm_report` (`.py`), with tests for all but the replay and
  `amended_switch`
- `deploy/spike-fade-drop-arm.service`, `deploy/SPIKE_FADE_RESTART_NOTES.md` (new)
- `SPIKE_FADE_UNSEEN_PREREG.md`, `SPIKE_FADE_SWITCH_PREREG.md`, `SPIKE_FADE_REVIEW_PACKET.md` (new);
  `SPIKE_FADE_RECEIPT.md`, `docs/ARM_LEDGER.md` (cards TVB-53 to TVB-59)
- `spike_fade_model_arm_report.py` (one function split in two, same output)
- `tests/test_spike_fade_model_arm.py` (the known-failure test); `results/tvb53_*` to `tvb59_*`

### Open

- [x] The Codex review of everything: `docs/reviews/REVIEW_REQUEST.md`, answer in `docs/reviews/tvb59-codex-audit.md`.
- [x] A Claude review before any deployment, restart notes included; then fold both. (TVB-60)
- [x] The owner's decision on the Sandbox 6 and 7 gap: fix with the rollout. (Ruled 2026-12-23, TVB-60)
- [ ] Start Sandbox 8 and 9 (restart notes, section 4). The owner says each again in that session: ending the two PC
      programs, connecting to the server, the start.
- [ ] After the start: redo the strategy page with the new strategy, TVB-55 to TVB-59 and the corrected drawdowns.
- [ ] If the PC programs are ended early or run to 2026-12-25 22:45 ET: their reports, receipt and ledger.
- [x] Should buying wait after an outage until the switch has seen ten minutes? Ruled 2026-12-23: no wait.
- [ ] This file is close to 1,500 lines: the next session asks the owner before archiving older entries.

### External Review (for Codex / cloud review agents)

> For Codex / other external review agents: review THIS session's work (range
> below) and write a verbatim assessment to docs/reviews/tvb59-codex-audit.md.
> See docs/EXTERNAL_REVIEW_PROTOCOL.md.

- Review status: ADDRESSED (2026-12-23, TVB-60; verdict was BLOCK; `docs/reviews/tvb59-codex-audit.md`;
  what was done with each finding: `docs/reviews/tvb60-claude-review.md` section 3)
- Commits to review: `e0aa79b..1f670ed` on `main` (e0aa79b is the TVB-51 close-out; the range holds TVB-52 to
  TVB-59, both sessions). This session's own commits: 5498cbc, b434347, 09af3ff, 2f5fd79, a1b1ea9, e970f23,
  4a9f1ed, ae5a609, bd7446e, 8083d38, 1f670ed.
- Scope / what changed: the drops-only program and its rollout plan first; then the evidence behind it, TVB-52 to
  TVB-58, the second model's review included.
- Focus areas: the program against packet section 2, line by line; the timed close and the loss switch through a
  stop, a crash and a feed outage; the five questions in the restart notes; the shared limits of the one key.
- Reviewed by: Codex (GPT-6, Codex Remote) 2026-12-23; the Claude review followed in TVB-60
- Findings: 8 before a start (2 critical, 6 high), 2 more in the restart answers, 5 on the evidence. All
  confirmed; the critical synthesis is in the TVB-60 entry above.

---

## Session TVB-57 review: the drops-only packet rebuilt with separate code by a second model; the model and the Sandbox 6 and 7 logs checked; two rules changed on the owner's word; a Helsinki relay server set up (COMPLETE)

**Date:** 2026-12-22 to 2026-12-23
**Status:** COMPLETE. The review the packet asked for is written, pushed and itself checked by the
packet's author (TVB-58). Nothing was built, started, stopped or traded by this session. Suite 728
passed, 3 skipped, with `tests/test_spike_fade_drop_arm.py` left out: that file belongs to the
TVB-59 build in progress in another terminal and had one failing test at this close. Ruff clean.

**Note on this file.** No entries exist here for TVB-52 to TVB-56, TVB-58 or TVB-59. Their record
is `analysis/momentum/SPIKE_FADE_RECEIPT.md`, the review packet and `docs/ARM_LEDGER.md`.

### The owner's asks and rulings, in his terms

- Prove the packet, do not attack or defend it: rebuild section 10's claims with own code before
  opening the project's, claims 8 and 9 first. Read only.
- "Wouldn't you think this is something we should do before providing the final answer?" (on my
  first opinion, given with the model and the Sandbox 6 and 7 logs unchecked). He then gave the
  word for one read of the server.
- **Proceed with the drops-only plan; do not reopen the model's training.**
- **Keep the kill switch, not a "when not to buy" model.** One crash cannot teach a model.
- **Two rule changes, confirmed 2026-12-23:** Sandbox 9's loss switch reads every alert, bought or
  skipped; the ten-minute sell is retried until flat and every try logged.
- At the close: one last review, possibly one Codex review, then deploy.

### What was found

- **Claims 1, 2, 3, 5, 6, 7 confirmed.** Alerts identical on 21,177 rows.
- **Claim 8 (replay against live) confirmed.** All 65 Sandbox 5 touches of December 22 are in the
  replay, 62 in the same minute; the line matches on 3,220 coin-bars; live buys +0.213% a trade
  against +0.196% in the replay.
- **Claim 9 (true order of touches).** The three-slot benefit holds without a switch (+39.7% with a
  4.3% drawdown, +34.5% with 12.2%). The first 3% loss switch does NOT trip on 2025-10-10: the three
  slots held ETH, UNI and AAVE, which closed 0.5%, 2.8% and 2.6% down. Jul 2025 to Dec 2026: +27.6%
  with a 12.7% drawdown, against the packet's +32.0% with 6.1%.
- **The new switch (reads every alert), run once at 3% and 24 hours:** +21.1% / 3.1% and +29.1% /
  5.9% in the true order. About half the return given up in a calm year, drawdown halved over the
  crash. TVB-58 replayed it under the live rules: +20.7% / 3.2% and +28.3% / 5.9%.
- **Sandbox 6 and 7, December 20 to 23.** All 65 logged forecasts reproduce from the model file;
  the file on the server is the file on the PC. After 18 trades the accounts stood at $9,926.98 and
  $9,843.33; one ZEC short the model picked (about 10% against it in ten minutes) is the whole loss.
  Two small faults that touched no trade: the prior-day level reads "unknown" just after midnight
  UTC, and the log rounds the inputs to six decimals.
- **The model on history, rebuilt.** It sorted the drops on Jul 2024 to May 2025 and on Jul to Dec
  2026, not on the crash year (it picked 126 of 136 drops on 2025-10-10). With three slots, buying
  every drop made as much or more in two of three periods. The shorts it picks lost in all three.
- **Two statements of mine were wrong and are corrected in the answer (found by TVB-58, packet
  13.5):** the model HAD been run on Jul 2024 to May 2025 (TVB-56); and "beats every drop" on Jul to
  Dec 2026 does not repeat under the project's own code. I also told the owner the first of these
  in chat.

### Context for next session

- **TVB-59 is being built in another terminal:** `analysis/momentum/spike_fade_drop_arm.py`,
  `deploy/spike-fade-drop-arm.service`, `tests/test_spike_fade_drop_arm.py`, all untracked at this
  close. Its docstring says the owner approved the whole rule table on 2026-12-23. This session did
  not read or change those files beyond the docstring.
- The server log copy is at `analysis/momentum/data/spike_fade/sandbox_model_vps_copy/` (ignored by
  git). The server was read once, on the owner's word; the word is per session.
- **A second server exists (Helsinki, set up 2026-12-23):** a relay for Binance's public data,
  reached by a free host name, password login off. No recorder runs on it. Its address and token
  are in no file of this repo. The sibling repo's deploy README still says nothing is deployed.
- TradingView's connector serves Binance bars (daily call quota); the public archive is one day
  late and works from the US.

### Files created/modified

- `analysis/momentum/SPIKE_FADE_REVIEW_ANSWER.md` (new; the answer, sections 1 to 4)
- `analysis/momentum/review/` (new): `rb_fetch`, `rb_core`, `rb_account`, `rb_live_match`,
  `rb_first_touch`, `rb_claim9`, `rb_lookahead`, `rb_claims`, `rb_extra`, `rb_tv_dec22`,
  `rb_model_live`, `rb_model_history`
- `analysis/momentum/results/review_*.json` (new, ten files)
- `tests/test_review_rebuild.py` (new, 13 tests)
- `analysis/momentum/SPIKE_FADE_REVIEW_PACKET.md` (section 2 and a note at the top, on the owner's
  word); `docs/ARM_LEDGER.md` (the TVB-57 card)

### Open

- [ ] The last review of the TVB-59 program before it starts (owner, 2026-12-23).
- [x] A Codex review before deployment: the owner said "possibly"; not requested yet. (Requested by the
      owner at the TVB-59 close, 2026-12-23.)
- [x] `tests/test_spike_fade_drop_arm.py::test_every_alert_is_read_whatever_happened_to_it` failed
      at this close (the other terminal's work in progress). Passing minutes later, fixed by the
      TVB-59 terminal: full suite 755 passed, 3 skipped, that file included (still uncommitted).
- [ ] Before any start: ending the two programs on the owner's computer (Sandbox 2, and 3 to 5) to
      free price connections, and the owner's word to connect to the server. Not verified by this
      session whether either has happened.
- [ ] A model arm that buys drops only has never been run live. It can be read from the Sandbox 6
      and 7 logs through 2027-01-17 without a new arm. Not proposed as an arm.
- [ ] Answer section 4.2: the deployed model file itself was not run on history; the liquidity
      rank input is my own definition (the other 22 inputs match the project's).
- [ ] The relay server: no recorder, no own domain, deploy README not updated.

### External Review (for Codex / cloud review agents)

> For Codex / other external review agents: review THIS session's work (range
> below) and write a verbatim assessment to docs/reviews/tvb57-review-codex-audit.md.
> See docs/EXTERNAL_REVIEW_PROTOCOL.md.

- Review status: N/A for this session's own commits (the session is itself a review, and TVB-58
  checked it: packet section 13). A Codex review before deployment is the owner's open decision;
  its subject would be the TVB-59 program once committed.
- Commits to review: `4a9f1ed..52d03cb` on `main`.
  4a9f1ed is the commit the session started from. The range also holds ae5a609 (TVB-58, another
  session).
- Scope / what changed: a second, separate rebuild of the packet's nine claims, the live logs and
  the model; two rule lines in packet section 2.
- Focus areas (if ever reviewed): that `review/` imports none of the project's replay code; the
  true-order replay of the eleven liquidation days; the walk-forward cut (no alert whose hold
  closes after the cut is taught on).
- Reviewed by: the packet's author (TVB-58), for sections 1(a), 3.2 and 4.
- Findings: packet section 13.5; folded into the answer as dated corrections.

---

## Session TVB-51: first sandbox trades read for best and worst point; an exit replay; a walk-forward what-if; two model-filtered arms sized as a $10,000 prop account, built and started on the owner's server (COMPLETE)

**Date:** 2026-12-20
**Status:** COMPLETE. The first sandbox trades were read, the owner's exit question was replayed
on them, adaptive methods were walked forward on history with no look ahead, and the one that
sorted alerts became two sandbox arms that started the same day on his go. Three programs now
run: two on the owner's computer, one on his server. Committed and pushed (01430f7 through the
close-out). Suite 680 passed, 3 skipped; ruff clean on everything touched; secret scan clean on
every push.

### The owner's asks and rulings, in his terms

- Read the first trades: giving back 0.3% to 0.47% from the best point "seems avoidable". Add a
  lock or stop once a trade reaches +0.2% to +0.3%, with the 10-minute exit kept underneath?
- "Would some type of ML be interesting ... to see if things change over time?" Then: run the
  adaptive methods on the historical alerts without leaking future data. "Not that we need to
  use it for the current strategy."
- The 45-day tree model reads to him as a way to identify regime change, more than as a number.
- **The prop-account frame.** His MyFundedPerps accounts are the elite $10,000 evaluation: +10%
  target, a 5% drawdown that is STATIC from the starting balance (the floor never moves, also
  once funded), open positions count, no daily loss limit, no time limit, 80% split, about $159
  an account, Reduced Fees (0.01% a fill) "necessary". The account fee is the real risk, like an
  option premium. Automated trading is encouraged there.
- **Size to the room.** Scale position size to the distance from the $9,500 floor.
- **Aggressive first on a sandbox.** "Lets build the edge of the boundary aggressive version, and
  maybe the full out aggressive version": a slow pass is easy to simulate, a fast one gathers
  data sooner. MFP "prestige" accounts (choose your own parameters) are coming; tucked away.
- He corrected two of my statements: a "lost $2,613 in a day" that was an intraday trough on two
  up days, and a Dec 4 account reading that ignored the buffer built before it.
- **Run it on the server.** An unnoticed shutdown of his computer "could foul the results". He
  gave explicit word to connect to the server and to set it up, placed the sandbox key there
  himself, and said go on the start.
- **API keys.** MFP allows five keys including the sandbox key; he wants one Read Only key for
  all live accounts plus a Read And Trade key per account that trades, and the sandbox key in the
  apps to track these arms. A handoff note for the hip3-mobile workspaces was written (see Files).

### What was built and what it said

- **Best and worst point** (`spike_fade_exit_replay.py`). 32 scanner-line market trades in 5
  moments: +0.143% a trade before fees; best point +0.47% at about 170 seconds, worst -0.71% at
  about 10 seconds, 0.32% given back. No lock, trail, target or stop-loss beat the 10-minute exit
  on these trades; on the 10 sells (one moment) locks and targets from +0.3% read slightly
  better. The rule list is frozen in the script for the 12/25 close-out.
- **Walk-forward** (`spike_fade_walkforward.py`). 26,323 alerts, 155 days, 0.032% cost, $500 a
  trade, every method frozen at 00:00 UTC, a test that changing every later outcome moves no
  earlier decision. Every alert +$3,745; the tree model on the last 45 days +$7,702 (against
  every alert +$3,957, range -$254 to +$8,859); "follow what has been working" rules did worse
  than not adapting. A daily loss limit made every method worse; a cap on trades open at once
  cut the deepest drop from -$2,613 to -$518.
- **The model on live inputs** (`spike_fade_model.py`). Live Binance futures data is refused from
  the owner's computer and server (HTTP 451), so the arm sees MFP's 34 coins only. Without the
  prior day / week / month levels the model kept +$414 on MFP coins; with them +$1,038, against
  +$294 for every alert. That choice was made on the same 155 days.
- **The two arms** (`spike_fade_model_arm.py`; every rule is in its docstring). The scanner-line
  market fade with the 10-minute exit on all 34 MFP coins, traded only when the forecast is above
  the cost, every alert logged with its forecast and its book. Each arm keeps a simulated $10,000
  account (fail at $9,500 with open trades counted, pass at $11,000 closed, restart, count
  attempts) at the owner's fee rate. model_edge: 2 x the room, 3 open. model_full: 4 x the room,
  3 open. On history 2 x never touched the floor (120 to 195 days to pass); 4 x passed in about
  53 days in the kind ordering of same-minute alerts and failed 76% in the unkind one.
- **A no-account watch** found two MFP limits (32 symbols a subscription; 32 coins' bars and
  books a connection, so the program holds two market connections) and a bug (prior levels all
  unknown during a day still open), both fixed. My first watch reconnected about 28 times in 40
  seconds on the refused subscription before I stopped it; the running programs were not
  disturbed, and a refused subscription now waits a minute.
- **The model leans on the clock.** Late-UTC hours and Sundays read negative now, partly the
  2026-12-04 liquidation remembered. Not changed. The skipped alerts are logged with their book.

### Context for next session

- **Three programs, seven sandbox accounts** (the startup prompt has the table and the commands).
  The server one is a service: `systemctl status spike-fade-model-arm` on the server; its logs
  are there, not on the owner's computer. Connecting to the server needs the owner's word each
  session; the address is never written in this repo.
- The model file is not rebuilt automatically. A rebuild is: refresh the alert table here,
  `spike_fade_model fit`, copy the two files to the server, restart the service. Dec 4 leaves the
  45-day window in mid-January. Rebuilding mid-run changes the arm: say so in the receipt.
- The sandbox charges 0.03% a fill; the arms' own books use 0.01%.
- Five market connections per key: 2 on the owner's computer plus 2 on the server until
  2026-12-25, so one spare. A `check` or `watch` opens two more.

### Files created/modified

- Created: `analysis/momentum/spike_fade_exit_replay.py`, `spike_fade_walkforward.py`,
  `spike_fade_model.py`, `spike_fade_model_arm.py`, `spike_fade_model_arm_report.py`;
  `analysis/momentum/results/spike_fade_walkforward.md` and `.json`;
  `deploy/spike-fade-model-arm.service`; tests `test_spike_fade_exit_replay.py`,
  `test_spike_fade_walkforward.py`, `test_spike_fade_model.py`, `test_spike_fade_model_arm.py`
  (37 new tests).
- Modified: `spike_fade_sandbox.py` (subscriptions split at 32 symbols, a refused subscription
  waits a minute, loss limit and missing-coin handling made settable; defaults unchanged),
  `spike_fade_arms.py` (a market entry can take a size), `SPIKE_FADE_RECEIPT.md`,
  `docs/ARM_LEDGER.md`, `docs/STRATEGY_CARD.md`, `pyproject.toml` and `uv.lock` (websockets
  declared at the version already installed).
- Outside this repo, not committed by this session: `docs/MFP_KEYS_AND_SANDBOX_TRACKING.md` in
  `hip3-mobile` and `hip3-mobile-next` (the handoff note for those workspaces).
- Not in the repo: the account replays behind the pass / fail table (scratch scripts; the
  numbers are in the receipt), the model file and all logs (gitignored).

### Open

- [ ] 2026-12-25 22:45 ET: the wick-fill week and the near twin end. Run both reports and the exit replay with `--write`, add report tests on real logs, update receipt, ledger, card.
- [ ] 2027-01-02 10:21 ET: the far pair ends. Same close-out.
- [ ] 2027-01-17 18:01 ET: the model arms end on the server. Run `spike_fade_model_arm_report --write` on the logs, then the same close-out.
- [ ] The account replays (kind and unkind ordering) are scratch scripts, not in the repo. Commit them if the pass / fail table is to be re-run.
- [ ] Whether MFP's per-coin exposure cap is shared across sandbox accounts is unknown; read the first refused order.
- [ ] The model's rebuild is by hand; decide with the owner whether and when to rebuild during the run.
- [ ] The hip3-mobile workspaces have a handoff note on the key layout, sandbox tracking and MFP charts; nothing there was changed.
- [ ] Before the same layout runs on challenge accounts the owner checks MFP's Trading Rules ("cross-account coordination" is prohibited and not defined in the pages read).

### External Review (for Codex / cloud review agents)

> For Codex / other external review agents: review THIS session's work (range
> below) and write a verbatim assessment to docs/reviews/tvb51-codex-audit.md.
> See docs/EXTERNAL_REVIEW_PROTOCOL.md.

- Review status: N/A (the owner's standing word, 2026-11-21: no external reviews while the work
  is exploratory; a review is requested when a line is about to become a notice field or a rule)
- Commits to review: none requested. For the record the session is `3501cd4..7da929c` on
  `main` (3501cd4 is the commit the session started from).
- Scope / what changed: an exit replay and a walk-forward what-if on the spike fade, a tree model
  on live inputs, two model-filtered sandbox arms sized as a prop account with their report and a
  server service, and changes to the shared sandbox runner. Real orders on MFP sandbox accounts
  only (simulated money). No engine change, no Pine, no prereg.
- Focus areas (if a review is asked for later): that the live row builder and the history's give
  the same numbers and a fit cannot see past its cut; the simulated account (floor with open
  trades at bid / ask, target on closed trades, attempts, fees at the owner's rate); the cap and
  the room-based size; what a restart does to open trades and the book; the choice of the prior
  levels made on the scored period; whether every receipt sentence is carried by a script's
  printed output and both directions are stated with equal weight.
- Reviewed by: pending (none requested)
- Findings:

---

## Session TVB-50: deploy first on sandboxes; the spike line checked against two fixed lines; three more sandbox arms on MyFundedPerps (the far line by resting limit and by market order, a market twin of the wick-fill arm) with a pair report (COMPLETE)

**Date:** 2026-12-19
**Status:** COMPLETE. A direction talk, a desk check on history, then three sandbox arms built,
trialled and started the same day on the owner's go. Both sandbox programs are live in terminal
tabs on the owner's machine. Committed and pushed (51ffeb7, 97af84d, plus this close-out). Suite
643 passed, 3 skipped (26 new tests); ruff clean; secret scan clean on every push.

### The owner's asks and rulings, in his terms

- **Deploy first.** "We take forever before deploying testing every little component for
  perfection when these components could still potentially fail." With several sandbox accounts
  he sees no downside to deploying and deciding from the data. After that: live with extremely
  small capital (it captures the % return, not a real gain), and only then scale.
- **The line logic holds.** He trades the alert with a market order when it fires; he cannot
  manage orders every 15 minutes, so a resting order at the line is fine for a bot.
- **A fixed percentage per ticker** is the thing he wanted explored, because "3x the distance"
  alone moves with recent price action. He attached his Burst vs Grind note (the fixed stress
  yardstick) as context, "not saying we need to use it".
- He agreed to a quick desk check of 15-minute against daily yardsticks before deploying.
- "Yes write up the far-line arm design", then: should the market order be run too, "so that we
  can compare the limit vs real market order". Then: "Yes to all of these", and he created the
  sandbox accounts 3, 4 and 5 himself (one key covers every sandbox account).
- A passing thought, not an ask: this work might later help tune the hip3-mobile alerts, where he
  is swamped. Nothing was started on it.

### What was built and what it said

- **Desk check** (`spike_fade_lines.py`; exploratory, definitions fixed before any outcome was
  read; it first reproduces the receipt's 6,275 touches). Three lines from the last 15m close,
  the same 10-minute fade, 34 MFP coins, 170 days, before costs. The scanner's rolling line
  (about 1.45% away): shorts 60% in profit, -0.007% a trade; buys 62%, +0.117%. A near fixed line
  (one stress 15-minute bar): the same trade with twice the touches, no better. The far line (a
  quarter of a stress day, about 3.6% away): one touch a coin every six days; shorts 62%,
  +0.238%; buys 66%, +0.237%. That reading rests on few days (the five busiest hold 35% and 44% of
  the trades; without the five best days +0.047% and +0.017%), the short is positive only
  around the 10-minute hold, and the worst 5% of trades average -4.8% and -6.0%. On the ten
  sandbox coins: about $0.33 a short and $1.25 a buy on $500, neither distinguishable from zero.
  A hindsight-sorted cut in the script (touched by both lines or by one) is flagged there and not
  reported.
- **The three arms** (`spike_fade_arms.py`; every rule and what the report counts is in its
  docstring, written before any order). One program, one market connection, one sandbox account
  an arm, the TVB-49 arm's ten coins, $500, 1x and 10-minute market exit. far_limit ("API
  Sandbox 3") rests a buy and a sell at the far line each bar. far_market ("API Sandbox 4")
  sends one market order when the middle of MFP's book reaches the far line. near_market ("API
  Sandbox 5") does the same at the scanner's line: the twin of the TVB-49 arm. The far line is
  fixed in `spike_fade_far_yardstick.json` (ETH 2.92% up to 1000PEPE 4.74%).
- **The shared runner** (`spike_fade_sandbox.py`) was parameterised (account name, order tag,
  line rule, a single-try send) without changing what the TVB-49 arm does; its 12 tests still
  pass. The running TVB-49 program loaded the old copy and was not touched.
- **The pair report** (`spike_fade_arms_report.py`): each touch read two ways. The market fill
  against the line and how late it was; whether the resting limit on the same bar, coin and side
  was resting, filled, or missed with or without the mark reaching it; what each made, before
  fees, with the fees charged and at 0.01% a fill. Under 20 pairs it lists every pair and gives
  no average. Its readings were written while every log held no touch.
- **Probe** (10:20 ET, "API Sandbox 5", through the arm's own code): a $500 market buy of ETH
  filled at the ask, half a tick above the middle, 0.18 s after it left; closed at the bid 60 s
  later. Fees 0.030% a fill: the sandbox charges MFP's standard rate, not the owner's 0.01%.
- **Code review against MFP's docs** (the venue-expert agent, read-only). The order, the fill
  handling and the stream handling were confirmed. It found three paths that could leave a
  position without its timed close; all three are fixed with tests: a fills read MFP will not
  answer is asked again every two minutes instead of stopping the arm; an arm that fails is
  stood down at once (orders cancelled, its own positions closed, nothing read) while the others
  run on; a position message replayed after a reconnect no longer changes what an arm holds.
- **Order of events, stated plainly:** the probe and a first start (10:21 ET) went out before
  the review had reported, against what was said at the time. The review then found no fault in
  the order. The first start was stopped at 10:25 with no order placed (which also ran the stop
  path on three flat accounts) and the program restarted at 10:28 with the fixes.
- **First two bars** (10:30 and 10:45 ET): far_limit 20 of 20 accepted each bar and the first
  bar's 20 expired on their own; the two far arms carry the same lines; the near twin's lines
  equal the TVB-49 arm's on all ten coins; no touch, no error. The TVB-49 arm placed its own
  orders beside them undisturbed (980 accepted, none refused, no line reached since its start).

### Context for next session

- Everything here is EXPLORATORY: no prereg, one period, survivor coins. The arms measure fills
  and costs. They cannot say whether the fade has an edge.
- **Ends:** the far pair on 2027-01-02 at 10:21 ET (14 days from the first start, kept in
  `data/spike_fade/sandbox_arms/run.json`); the near twin with the TVB-49 week on 2026-12-25 at
  22:45 ET.
- **Expect few far touches:** history gives under two a day across the ten coins.
- **The reads:** `spike_fade_arms_report` and `spike_fade_sandbox_report`. Logs are under
  `analysis/momentum/data/spike_fade/sandbox_arms/<arm>/` and `.../sandbox/` (gitignored).
- **Stopping:** Ctrl-C in a program's tab cancels and flattens its accounts. MFP's read budget
  (30 a minute, 60 an hour) and its bar-history budget (30 requests a minute, 10 per start) are
  shared by everything on the key, so stop the two programs a minute apart and do not run a
  check, a probe and a start inside one minute.
- **MFP facts found on the way:** a resting limit fills only once both the opposing top of book
  and the mark reach it, so the TVB-49 report's book-only "reach" has to be read beside the
  logged mark; a market order fills off the book from the mid with slippage capped by rule, so
  its cost is mostly delay; order limits are per account, read budgets per user, client order ids
  unique per user; ten sandbox accounts for life, five used.
- **"Cross-account coordination"** is on MFP's list of prohibited automated trading, undefined
  in the pages read. The arms run one signal on several sandbox accounts, which is what sandbox
  accounts are for. The owner was told to check the Trading Rules before challenge accounts.
- The desk check's first run had daily bars from 2026-01-01 only (393 and 537 far touches,
  +0.247% and +0.255%); the receipt carries the re-run with bars from 2025-12-01.

### Files created/modified

- `analysis/momentum/`: `spike_fade_arms.py`, `spike_fade_arms_report.py`, `spike_fade_lines.py`,
  `spike_fade_far_yardstick.json` (new); `spike_fade_sandbox.py`, `SPIKE_FADE_RECEIPT.md`
  (changed).
- `tests/`: `test_spike_fade_arms.py` (20 tests), `test_spike_fade_arms_report.py` (6 tests),
  the real-data fixture `golden/tvb50_eth_binance_1d.txt`.
- `docs/ARM_LEDGER.md` (two TVB-50 paragraphs in the TVB-49 card), `docs/STRATEGY_CARD.md`
  (row 13), `docs/HANDOFF.md`, `.session_startup_prompt.md`, `docs/reviews/REVIEW_REQUEST.md`.

### Open

- [ ] **2026-12-25, 22:45 ET: the TVB-49 week and the near twin end.** Read both reports, write
      them with `--write`, add report tests on a slice of the real logs, update the receipt, the
      ledger and the strategy card.
- [ ] **2027-01-02, 10:21 ET: the far pair ends.** The same close-out for the far pair.
- [ ] **The TVB-49 program still runs the old runner code.** The two shared fixes (a refused
      fills read is retried; replayed position messages are ignored) reach it only at a restart.
      The every-bar clock check exists only in the three-arm program, so the TVB-49 item on the
      clock stays open for that program.
- [ ] **A stop when MFP's read budget is spent** still leaves positions for a second `flatten` a
      minute later (it says so on screen). Only an arm that fails mid-run is flattened without
      reading.
- [ ] **Trading Rules check by the owner** on "cross-account coordination" before the same
      layout runs on challenge accounts.
- [ ] **The live steps** (very small capital, then scale) are the owner's to start; nothing is
      designed for them.
- [ ] **A note for the mfp-api skill** proposed by the review (never apply replayed position
      messages to state kept by coin) is not added; the skill sits outside this repo.
- [ ] Carried from TVB-49, unchanged: value unfilled touches from Binance's daily archive after
      the runs; whether the account stream's resume works; strategy design on the wick result,
      agreed with the owner before anything runs.
- [ ] Carried from TVB-47 and the archived TVB-41 entry, unchanged: see the TVB-49 entry's last
      two items.

### External Review (for Codex / cloud review agents)

> For Codex / other external review agents: review THIS session's work (range
> below) and write a verbatim assessment to docs/reviews/tvb50-codex-audit.md.
> See docs/EXTERNAL_REVIEW_PROTOCOL.md.

- Review status: N/A (the owner's standing word, 2026-11-21: no external reviews while the work
  is exploratory; a review is requested when a line is about to become a notice field or a rule)
- Commits to review: none requested. For the record the session is `6a85f52..eb95b2c` on `main`
  (6a85f52 is the commit the session started from; eb95b2c is the close-out).
- Scope / what changed: a desk check of three spike-line rules on history, three more sandbox
  arms with their pair report, and failure-path fixes in the shared sandbox runner. Real orders
  on MFP sandbox accounts only (simulated money). No engine change, no Pine, no prereg.
- Focus areas (if a review is asked for later): the market arm's touch rule against the
  scanner's (first book whose middle is at or beyond the line, once per coin, side and bar); the
  pairing of a market touch with the limit order of the same bar, coin and side; the three
  failure paths and their fixes (deferred adoption, stand-down, replayed frames); the shared
  read budgets across two programs; whether every receipt sentence is carried by a script's
  printed output and both directions are stated with equal weight.
- Reviewed by: pending (none requested)
- Findings:

---

## Session TVB-49: the spike-fade event study (every scanner [SPIKE] alert, both venues, both directions), the scalp view, the MyFundedPerps cost check, and a week-long sandbox run measuring wick fills (COMPLETE)

**Date:** 2026-12-18 to 2026-12-19
**Status:** COMPLETE. The owner's handoff prompt (fade the hip3-scanner `[SPIKE]` alert on crypto
perps) ran as an event study, then three asks on top of it: a scalp view, the deployment check on
his MyFundedPerps (MFP) account, and a sandbox experiment. All committed and pushed (through
5004bae plus this close-out). The sandbox week run is live in a terminal tab on the owner's machine.
Suite 617 passed, 3 skipped (35 new tests); ruff clean; secret scan clean on every push. The
handoff prompt named the ticket TVB-49; this repo has no TVB-48 entry.

### The owner's asks and rulings, in his terms

- The handoff prompt: an event study, not a strategy. Every alert, not hand-picked coins; both
  directions in the same pass; the worst adverse move on every event; research in Python, not
  Pine; alert text kept short ("VVV spike fade"); any STRAT framing designed with him first (none
  came up).
- He corrected the SMD version to v5.1 and attached it as Pine. He agreed to Binance perps from
  the public archive (more liquidity, long 1m history) over TradingView data, "could be used for
  future research as well".
- The scalp ask: "how I would trade it myself ... a scalpel timed exit", at 1, 2, 3, 5, 10 and 15
  minutes, split majors against alts and by liquidity. No 30-minute view: time is his only
  profit exit.
- The MFP account: new, with the Reduced Fees add-on (0.01% a crypto fill). "If you think there
  is enough potential edge here even for a small strategy that is part of a bigger system then
  yes let's go for it."
- The sandbox: he disabled the old crypto test run, which held account "API Sandbox 1" (its
  leftover positions and orders are not ours and are never touched), and called this "a perfect
  sandbox experiment". He confirmed the reading: the run shows how a real strategy built on this
  would actually be filled on the venue.
- Before resting (2026-12-19) he gave permission to keep going, including strategy design and
  deployment to the MFP sandbox "depending on what you find with the wick tests". Not used yet:
  no line has been touched.

### What was built and what it said

- **The event study** (`spike_fade_study.py`, `spike_fade_fetch.py`, `spike_fade_report.py`,
  `analysis/binance_archive.py`; receipt sections 1 to 3). Hyperliquid 2026-10-27 to 12-18
  (15,022 alerts, 179 coins) and Binance 1m 2026-06-01 to 12-17 (34,985 alerts, 173 coins).
  Shorting up-spikes: in profit an hour later 57% to 60% of the time, average +0.04%, the worst
  5% giving back about 90% of what the rest made. Buying down-spikes: Binance 61% / +0.27%,
  Hyperliquid's later window 54% / +0.04%. Size is the one split that separates: 3-4x spikes
  revert, 6x-and-up continue. The alert text's "(Nx its normal range)" is 3.0x by construction.
- **SMD v5.1 in Python** (`smd51.py`): matches TradingView on every bar of two 18-day tests. It
  fires about four times as often with no US-open clock bias; its extra alerts fade worse.
- **The scalp view** (`spike_fade_scalp.py`): at 1 to 5 minutes the fade is a coin flip; at 10
  to 15 minutes $0.30 to $1.00 per $1,000 before any cost. No coin group stands apart. The risk
  is the minute the whole market spikes at once (124 coins down together on 2026-08-22).
- **The MFP cost check** (`spike_fade_costs.py`): MFP lists 34 of the coins (18% of the alerts)
  and fills off the Binance book. A round trip costs 0.02% commission plus 0.02% to 0.03% spread.
  After costs, shorting loses at every hold; buying keeps +0.01% to +0.04% a trade from 3
  minutes on, not distinguishable from zero day to day. A resting limit at the line reads
  better, and all of that comes from wicks that sit past the line a middle of 6 to 12 seconds.
- **The sandbox runner** (`spike_fade_sandbox.py`, its rules fixed in the docstring before any
  fill): ten coins, a $500 buy limit at the lower line and a $500 sell limit at the upper line
  each 15-minute bar, 1x, expiring 2 s before the bar ends; on a fill the other order is
  cancelled and the position closed at market 10 minutes later; MFP's best bid and ask logged
  near a line. Checked against the MFP docs by the venue-expert agent before and after; its 8
  defects were fixed before the first order.
- **The report** (`spike_fade_sandbox_report.py`, definitions written before any fill): every
  order whose line was reached, grouped by how long MFP's book stayed at the line, against how
  many filled.
- **The trial and the week run.** One-bar trial at 22:30 ET 2026-12-18: 20 of 20 accepted, all
  expired on time, no line reached, account left flat. The week run started 22:45 ET. Its first
  night, to 06:30 ET: 640 orders accepted over 32 bars, none refused, no line reached. Two
  market-socket drops and two account-socket drops each came back within two seconds; the
  account stream returned fresh snapshots both times (no resume), and they matched the runner's
  state (20 orders, no positions).

### Context for next session

- Everything here is EXPLORATORY: no prereg, no audit, one period (June to December 2026),
  survivor coins, alerts that overlap in broad moves.
- **The week run** lives in the owner's terminal tab "TVB-49 sandbox week" and ends about
  2026-12-25. To stop it: Ctrl-C in that tab (it cancels its orders and closes its own
  positions), or `uv run python -m analysis.momentum.spike_fade_sandbox flatten`. Restarting is
  safe; it adopts its own open positions and stops on anything it did not create.
- **The read:** `uv run python -m analysis.momentum.spike_fade_sandbox_report` (add `--write`
  for the results files). The log and state are in `analysis/momentum/data/spike_fade/sandbox/`
  (gitignored).
- **The clock:** the computer's clock was 1.95 s behind MFP at the start. Windows corrected it
  overnight (84 ms by 01:47 ET). The runner re-measures only when the market socket reconnects,
  so log times ran about 1.9 s ahead of MFP between the correction and 01:47. No line was
  reached in that stretch. Orders were not affected: lines come only from bars MFP marks final,
  and order expiry is an absolute time.
- The sandbox key is read from `~/.mfp_test_key.txt` and never printed; the runner refuses any
  key that is not a sandbox key and any host that is not a sandbox host.
- Hyperliquid's 1m history only grows if `spike_fade_fetch` is re-run about every 3 days (it
  serves the latest 5,000 candles).
- A private chart page of the scalp view exists (pointer in the memory index); it is never
  linked from this public repo.
- Outside this repo: the MFP skill's `GOTCHAS.md` got a dated 2026-12-18 line (REST fills are
  order-shaped, newest first by settlement; GTD expiry must be 1 minute to 90 days ahead; a
  close's 201 means accepted, not closed).

### Files created/modified

- `analysis/momentum/`: `spike_fade_study.py`, `spike_fade_fetch.py`, `spike_fade_report.py`,
  `smd51.py`, `spike_fade_scalp.py`, `spike_fade_chart_page.py`, `spike_fade_costs.py`,
  `spike_fade_sandbox.py`, `spike_fade_sandbox_report.py`, `SPIKE_FADE_RECEIPT.md`, and the
  `results/tvb49_*` tables.
- `analysis/binance_archive.py` (the Binance public-archive fetcher, sha256-checked).
- `tests/`: `test_spike_fade_study.py`, `test_smd51.py`, `test_spike_fade_scalp.py`,
  `test_spike_fade_costs.py`, `test_spike_fade_sandbox.py`; real-data fixtures
  `golden/tvb49_vvv_binance_1m.txt` and `golden/tvb49_tape_slice.txt`.
- `.gitignore` (the private chart page's HTML), `docs/ARM_LEDGER.md` (the TVB-49 card),
  `docs/STRATEGY_CARD.md` (row 13), `docs/HANDOFF.md`, `.session_startup_prompt.md`,
  `docs/reviews/REVIEW_REQUEST.md`.

### Open

- [ ] **The week run finishes** (about 2026-12-25): read the report, write the results with
      `--write`, add report tests on a slice of the real log, update the receipt and the ledger.
- [ ] **Re-measure the clock against MFP every bar**, not only on a market reconnect. Change it
      only at a restart, and say in the receipt which log stretch ran on which code.
- [ ] **Whether the account stream's resume works** at all: 2 of 2 drops came back as fresh
      snapshots. Harmless while the runner re-syncs from snapshots and fills.
- [ ] **Unfilled touches:** value them from Binance's daily archive after the run (the live
      Binance API answers 451 from this machine).
- [ ] **Strategy design on the wick result** (the owner's permission, conditional on what the
      wick test finds): present the design to the owner and agree it before anything runs.
- [x] **`docs/HANDOFF.md` was past 1,500 lines** with this entry. Closed in the TVB-49
      close-out on the owner's word (2026-12-19): TVB-41 to TVB-43 archived verbatim to
      `docs/session_archive/HANDOFF_TVB41-TVB43.md`.
- [ ] Carried from the archived TVB-41 entry (in no later list): the STRAT ML vessel's cloud
      handoff section 5 questions, when that thread resumes locally; one drawing slot across
      the viewer's panes.
- [ ] Carried from TVB-47, unchanged: the paper trader goes live (other repo); the owner looks
      at the exit-lab Pine script on a chart; the META data gap; the historical tagging pass;
      the offered-not-run items; a room floor for the paper trader's questions; the TVB-46 carry
      list.

### External Review (for Codex / cloud review agents)

> For Codex / other external review agents: review THIS session's work (range
> below) and write a verbatim assessment to docs/reviews/tvb49-codex-audit.md.
> See docs/EXTERNAL_REVIEW_PROTOCOL.md.

- Review status: N/A (the owner's standing word, 2026-11-21: no external reviews while the work
  is exploratory; a review is requested when a line is about to become a notice field or a rule)
- Commits to review: none requested. For the record the session is `edcbe00..43cfdf1` on `main`
  (edcbe00 is the commit the session started from; 43cfdf1 is the close-out).
- Scope / what changed: an exploratory event study with its scalp view and cost check, an SMD
  v5.1 Python port, a Binance archive fetcher, and a sandbox runner that places real limit orders
  on the owner's MFP sandbox account. No engine change, no Pine.
- Focus areas (if a review is ever asked for): the alert replay against the scanner's rule (first
  minute over the line, mid against trade prices); the cost model's spread estimate from the
  trade tape; the sandbox runner's safety (sandbox-only key and hosts, stop on a foreign order or
  position, flatten on every exit, the close confirmed by the position event, the 20-order cap
  and the GET budget); whether each receipt sentence is carried by a script's printed output.
- Reviewed by: none (the venue-expert agent checked the runner against the MFP docs in-session)
- Findings:

---

## Session TVB-47: the exit lab on monthly reversal patterns (eight simple exits, the Pine mirror, parity on the same bars); the direction moves from counts to a paper trader that records the owner's decisions (COMPLETE)

**Date:** 2026-11-23
**Status:** COMPLETE. The owner gave his reading of TVB-46, asked for an exit toggle, and then
chose to stop running counts and build a paper trader with Telegram approval in a separate
private repo. One exploratory product here (committed and pushed, 65b6f85); the paper trader's
stage 1 was written in its own repo. Suite 583 passed, 2 skipped (19 new hand-vector tests);
ruff clean; secret scan clean on every push.

### The owner's reading and direction, in the owner's terms

- The sector receipt is "dense, very dense", hard to find a place to start from. The chart page
  rendered well. "We have a basket of decent winners ... the losers are the issue. Tightening
  stops or cutting targets just takes away from the winners so it cuts both ways."
- The question he brought: the pattern gives a target and nothing in between; 40% of the way
  is "a good start/fallback but its not enough". Two ideas: a Pine strategy with the exit as a
  toggle over simple indicators, and what Guardian's exit rules would have done.
- His intent for the indicator exits: the pattern's target comes first and the indicator is the
  backup. That is how the count was run; the catch is that a backup is live from the entry day
  and cannot know the target would have been reached.
- On the result: the strategy "just doesnt seem to overfit ... we just look breakeven(ish)".
- Scope rulings: month patterns on a daily chart first; the four reversal families only
  (2-2, 2-1-2, 3-1-2, 3-2-2); continuations are a separate study.
- **The direction:** he would rather "analyze trades instead of countless tests", and wants it
  running now because the tape is volatile. Telegram approval "like the old alpaca paper
  trading implementation", with the declined setups logged too, to find the theme in what he
  takes against what he passes. Index layer: four indices, ideally futures (ES, NQ, RTY, YM),
  because divergence between them is a signal. The historical tagging pass is "interesting"
  and ranks below the paper trader.

### What was built and what it said

- **The exit lab (`analysis/nearmiss/exits.py`, `run_exits.py`; receipt item 11).** The monthly
  reversal entries of the near-miss study (10,376 entries, 142 names, 2000-04 to 2026-11;
  median target 4.2% away, stop 9.5% away), each run nine ways: the pattern alone, or with ONE
  backup exit on top at its usual default setting. Per trade, % of price: pattern only +0.141
  (69% wins, +5.03 against -10.55); 40% of the way -0.007; prior day's low +0.018; give-back
  trail (Guardian's, in stock terms) -0.060; Chandelier -0.018; 9 EMA -0.003; RSI 50 +0.002;
  Bollinger tag +0.061; ten-session time stop +0.091. Each exit made most losers smaller and
  took about the same back from the winners (net against the control -0.05 to -0.20 points).
  The shape changes a great deal (win rate 46% to 83%, average loss -1.8% to -10.6%); the
  per-trade result does not move off zero. Longs +1.19 and shorts -0.88 under the control
  (survivor names). Both directions: the 2-1-2 reversal is positive under every exit and the
  highest-beta third under most; the middle-beta third and the short side are negative under
  all eight added exits.
- **A scratch count, not in the receipt:** EMA against SMA as the backup. At the same length
  they are nearly the same trade; the length matters more (9 lets 40% reach the target, 21
  about 47%).
- **The Pine mirror (`pine/reversal_exit_lab.pine`).** A `strategy()` with the exit as a toggle
  and an on-chart table of all nine exits on the chart's own entries. Built, saved and
  backtested through the hosted TradingView connector (no Desktop, no editor tab). Parity on
  the same bars: CRWV daily bars, week patterns, 25 trades in each of nine exits, counts and
  summed P/L equal to the third decimal. The Strategy Tester side is TradingView's own engine
  (one position at a time; a gap through the target fills at the open): its 33 META trades
  were read against the Python list one by one.
- **Setup volume (scratch count for the paper trader):** armed setups are far more than
  triggered trades. Since 2024, all 142 names: about 110 weekly and 112 monthly setups per
  period; the 14 funds and indices: about 11 and 12. The plain 2-2 reversal is three quarters
  of them.
- **The paper trader (separate PRIVATE repo `strat-paper-trader`, not this one).** Plan approved
  by the owner in plan mode: 15 index and sector funds, weekly and monthly reversal setups, a
  Sunday batch and a month-start batch, asked at the setup and filled on the break, yes / no /
  no answer with one-tap reasons, every setup tracked whether taken or not, fills at the quote,
  six option contracts per setup (two expiries, each at the money, about 0.40 delta and about
  0.20 delta), VPS, option prices from Schwab through his market-data service. Stage 1 (ask,
  answer, watch, ledger, on the underlying) is written with 43 tests; its setup finder matches
  this repo's `analysis/nearmiss/htf.py` on 17,321 historical setups. It has NOT run live.

### Context for next session

- Everything here is EXPLORATORY: no prereg, no audit, today's names (survivors), daily bars,
  fills at the levels, no fees.
- All nine exits landing near zero was treated as a question first: the walker has hand
  vectors, a randomized test holds the control and the 40% mode equal to the near-miss walker,
  and the Pine table reproduces the totals independently.
- NOT traced: on META month patterns the control, give-back and Chandelier totals differ by 2
  to 8 points between TradingView's bars and the cached Yahoo bars. One trade's family differs
  between the feeds (August 2019); the rest of the gap is unexplained.
- NOT looked at: the Pine script's drawing (boxes, lines, labels) on a real chart. It compiles
  and the numbers match. The account copy was pasted by hand and is not byte-checked against
  the repo file; the repo file is the source of truth.
- Not run: week patterns on an hourly chart (the script has the setting; no Python count);
  a backup that acts only on a losing trade (offered, not asked for).
- The hosted TradingView connector's limits are in the memory index (every run returns about
  9 KB of input metadata; every save needs the whole source).
- The paper trader's own state, gaps and next steps live in that repo's `docs/HANDOFF.md`.

### Files created/modified

- `analysis/nearmiss/exits.py`, `analysis/nearmiss/run_exits.py`, `analysis/nearmiss/RECEIPT.md`
  (item 11 and four "read both ways" lines). Row files are gitignored.
- `pine/reversal_exit_lab.pine`.
- `tests/test_nearmiss_exits.py` (19 cases).
- `docs/ARM_LEDGER.md` (the TVB-47 card), `docs/STRATEGY_CARD.md`, `docs/HANDOFF.md`,
  `.session_startup_prompt.md`, `docs/reviews/REVIEW_REQUEST.md`.
- Outside this repo: the new private repo; one row in the workstation's project map.

### Open

- [ ] **The paper trader goes live** (other repo): the owner creates a Telegram bot and the
      `.env`; then a test batch, then the VPS deploy on his go-ahead. Stages 2 and 3 (option
      prices, the six contracts) follow.
- [ ] **The owner looks at the Pine script on a chart** and says whether the drawing is right.
- [ ] **The META data gap** (2 to 8 points on three exits between the two feeds): not traced.
- [ ] **The historical tagging pass** (market, sector, name, room, days left on the existing
      10,376 entries; tags fixed before any number is read; longs and shorts apart): agreed as
      a bounded later job, with four indices rather than SPY alone.
- [ ] **Offered, not run:** week patterns on an hourly chart; a backup exit that acts only on a
      losing trade; an SMA option in the script; how often NQ breaking first is followed by ES.
- [ ] **A room floor for the paper trader's questions** (two of last week's setups had 0.1%
      and 0.4% to the target): the owner has not asked for one.
- [ ] Carried from TVB-46, unchanged: the rev strats' stop ruling; the count of turns near a
      prior week's or month's high or low with no pattern; OpenMemory's remaining wiring; the
      first TradingView port prereg draft; the owner's readings of `PAIRS_RECEIPT.md` and
      `BENCH_RECEIPT.md`; the with-trend inside break's T1 STOP-and-ASK; the viewer items; the
      exit and hierarchy rulings; the skill's 4.1 against 4.3 wording; the ATLAS live-trigger
      fix.

### External Review (for Codex / cloud review agents)

> For Codex / other external review agents: review THIS session's work (range
> below) and write a verbatim assessment to docs/reviews/tvb47-codex-audit.md.
> See docs/EXTERNAL_REVIEW_PROTOCOL.md.

- Review status: N/A (the owner's standing word, 2026-11-21: no external reviews while the work
  is exploratory; a review is requested when a line is about to become a notice field or a rule)
- Commits to review: none requested. For the record the session is `748d83b..65b6f85` on `main`
  plus the docs-only close-out after it (748d83b is the commit the session started from).
- Scope / what changed: one exploratory analysis module with its runner and tests, one Pine
  strategy, the session docs. No engine change.
- Focus areas (if a review is ever asked for): the fill conventions in
  `analysis/nearmiss/exits.py` (a resting level uses the best price as it stood at the previous
  close; close rules fill at that close; ties go to the adverse side); the indicator arithmetic
  against TradingView's; the engine block of `pine/reversal_exit_lab.pine` (orders rest a bar
  ahead, the calendar test for a period's last bar, the first-bar stop-limit); whether each
  receipt sentence is carried by the script's output.
- Reviewed by: none
- Findings:

---

## Session TVB-46: the November drop through the sector read, the near-miss study on four timeframes, the owner's 40% what-if and a chart page of real trades (COMPLETE)

**Date:** 2026-11-21
**Status:** COMPLETE. The owner ran `/session-start`, kept the work in this workspace and asked
questions; each answer was a count, built in conversation with definitions agreed first. Three
exploratory products, all committed and pushed. No engine, no Pine, no prereg. Suite 564
passed, 2 skipped (39 new hand-vector tests); ruff clean on tracked files; secret scan clean on
every push.

### The owner's direction, in the owner's terms

- The work stays in this workspace ("the most up to date").
- No external reviews for now: the past sessions' pieces may be reused, "we shall see".
- OpenMemory is retired from the session-start and session-end sequences.
- All eleven sectors in conflict is "a fairly major sign", almost a regime state of its own.
  Survivorship in exploration is accepted as how strategy development works.
- The pipeline he wants: identify the crack (up or down); find sector rotation or divergence
  for early weakness or strength; look inside that sector for the candidate (more weak or
  strong names helped, guaranteed nothing); trade it as a basic STRAT daily options strategy,
  timeframe undecided; exit within 5 to 10% of the distance to a target such as a prior high
  or low. STRAT is "just basic day/week/month lows/highs for purposes of an exit".
- Both sides of a crack stay in view (with it and against it): "just data points".
- The higher timeframes "definitely interest me more".
- **Rulings:** "failed" = triggered, did not go 3, stopped before the target. The 3-2-2's stop
  is the 3 bar's extreme; that the reversing 2 traded through it before the entry does not
  matter, no trade was on yet.
- **At the close, a flag for the future:** he is leaning toward analysing actual trades
  instead of "countless tests", on the model of a paper trader of our own (our own fill
  simulator and ledger, option fills at the quote, a positions and trade-log screen). A
  direction to design with him, not yet a request.

### What was built and what it said

- **Housekeeping:** the OpenMemory query and store steps removed from `.claude/commands/`
  session-start and session-end, steps renumbered (60f5c1c).
- **The November 2026 drop (`analysis/sector/` `nov_fetch.py`, `nov_drop.py`,
  `conflict_state.py`; receipt items 8 to 11).** SPY's high close was 10-06; at the 11-20 close
  it was 11.5% below, QQQ 19.9%. At the high only 2 of 11 sectors were in full agreement up;
  three had been out for months; semiconductors sat below the half-year open for the whole
  run-up. The read did not call the top: a narrow tape at a high was followed by FEWER 7%
  drops than a broad one (6% against 14%). Shorting every crack since June: 99 cracks, 87
  healed at about -1% each, 12 paid it back, +5.8% in all. With hindsight the vehicles ranked
  fund, ten largest names (about the same), followers (about twice the fund); the pair against
  SPY paid only where the sector was the source. All nine long-history sectors in conflict for
  five sessions or more: 27 earlier cases, SPY higher 20 sessions later 23 times, +3.4% on
  average; this spell entered from above with SPY down 8.6% inside it, outside the sample.
- **The near-miss study (`analysis/nearmiss/` `core.py`, `htf.py`, `run.py`, `run_htf.py`,
  `fetch.py`; receipt items 1 to 9).** 142 names since 2000. Daily: 34,940 failed patterns got
  43% of the way at the median; 6.6% within the last tenth; no pile-up under the target. The
  daily book is +0.20% per trade only while the 22% of entries whose entry day went outside
  are left out; put back it is -0.23% (or -0.08% if every such day that also tagged the target
  is a win). Week, month and quarter, walked on daily bars so going 3 after the entry is a
  real exit: the same answer (stopped trades 41 to 43% of the way; 5 to 7% in the last tenth);
  about 68% reach the target; one in ten goes 3 after entry and dies early (20% of the way);
  the early exit costs more the higher the timeframe; books near zero and split by side with
  the survivor names' drift. The 3-2-2 with the owner's stop wins about half the time with a
  target about as far as the stop.
- **The what-if (`whatif.py`; receipt item 10).** Out at 40% of the way, only setups with 4%+
  to the target: week 9,903 trades, 67.7% wins, +2.96% against -6.66%, -0.14% per trade; month
  74.7%, +3.78% against -11.11%, +0.01%; quarter 76.9%, +5.20% against -18.25%, -0.21%. The win
  rate lands within about a point and a half of the break-even rate each time.
- **The chart page (`chart_page.py`).** A private page: ten real weekly and monthly trades on
  daily candles with the pattern's bars boxed, the levels and both exits marked, a five-line
  story each, the how-far bars and the what-if table. Examples are picked by a stated rule
  (the most recent of each kind among 17 fixed names). Its link is in the memory index, not
  here.

### Context for next session

- Everything is EXPLORATORY: no prereg, no audit, today's names and holdings (survivors and
  hindsight), clustered dates, daily bars, fills at the levels.
- Extreme numbers that were checked rather than reported: the 73 to 89% daily win rates (a
  close target, a far stop, and a filter that removes the entry days that went outside); the
  near-zero heat on shorts from each sector's last crack (the last crack is by construction
  the one that did not heal, so every crack was priced instead).
- The daily near-miss code and the higher-timeframe code are held equal by a randomized test:
  run on one daily bar per period the new walker reproduces the daily study to the trade.
- The three small bar charts on the chart page had a layout bug at the one look; it was fixed
  and not re-checked.
- Data depth on the hosted TradingView connector: stock 5-minute bars about one year, hourly
  several years, listed option contracts back to their listing, expired contracts gone.
- `uv run` failed over SSH from the laptop (untrusted mount point) and works on the
  workstation.

### Files created/modified

- `.claude/commands/session-start.md`, `.claude/commands/session-end.md`.
- `analysis/sector/`: `nov_fetch.py`, `nov_drop.py`, `conflict_state.py`, `RECEIPT.md`.
- `analysis/nearmiss/`: `__init__.py`, `core.py`, `htf.py`, `fetch.py`, `run.py`, `run_htf.py`,
  `whatif.py`, `chart_page.py`, `RECEIPT.md`. Raw bars, row files and the page output are
  gitignored.
- `tests/test_nearmiss.py` (39 cases).
- `docs/ARM_LEDGER.md`, `docs/STRATEGY_CARD.md`, `docs/HANDOFF.md`, `.session_startup_prompt.md`,
  `docs/reviews/REVIEW_REQUEST.md`.

### Open

- [ ] **The owner reviews** the two receipts and the chart page (and says whether the page's
      three small bar charts render correctly).
- [ ] **The paper-trade direction** (the owner's flag at the close): a design conversation
      first; which workspace, which setups, what a trade record holds, option fills at the
      quote.
- [ ] **The rev strats' stop** (the trap bar's far side or the inside bar's): unruled, so the
      1-2-2, 1-3-2 and 1-3 are held out of the near-miss study.
- [ ] **Offered, not run:** how often price comes within 5 to 10% of a prior week's or month's
      high or low and turns, with no pattern required.
- [ ] **Paths named, none run:** what at the entry anticipates the bar going outside; the
      holding period an option on a week or month target needs; anything that picks the name
      inside a sector; the sector strip without the week level.
- [ ] **OpenMemory's remaining wiring** (`.mcp.json`, `.claude/settings.json`, README, the MCP
      setup guide, the cloud context note, `/adhd`): offered, not removed.
- [ ] Carried unchanged: the first TradingView port prereg draft; the owner's readings of
      `PAIRS_RECEIPT.md` and `BENCH_RECEIPT.md`; the with-trend inside break's T1 STOP-and-ASK;
      the viewer items; the exit and hierarchy rulings; the skill's removals and its 4.1
      against 4.3 wording; the ATLAS live-trigger fix.

### External Review (for Codex / cloud review agents)

> For Codex / other external review agents: review THIS session's work (range
> below) and write a verbatim assessment to docs/reviews/tvb46-codex-audit.md.
> See docs/EXTERNAL_REVIEW_PROTOCOL.md.

- Review status: N/A (the owner's word, 2026-11-21: no external reviews while the work is
  exploratory; a review is requested when a line is about to become a notice field or a rule)
- Commits to review: none requested. For the record the session is `3594558..dd70032` on
  `main` plus the docs-only close-out after it (3594558 is the commit the session started
  from).
- Scope / what changed: two exploratory analysis folders, one test file, the two session
  commands, the session docs. No engine, no Pine.
- Focus areas (if a review is ever asked for): the pattern levels and the walk in
  `analysis/nearmiss/core.py` and `htf.py` (strict breaks, the gap rule, the order of events
  inside the entry bar, the 3-2-2's stop); the level state reused in `analysis/sector/`;
  whether each receipt sentence is carried by a script's output.
- Reviewed by: none
- Findings:

---

## Session TVB-45: a re-grounding session after the pause; TheStrat Suite read; sector continuity breadth, first look (COMPLETE)

**Date:** 2026-11-18 / 19
**Status:** COMPLETE. The owner returned after a pause (too many variations to follow, the
entry and exit wording no longer readable) to re-establish a baseline, not to build. No arm was
run and no engine was touched. One exploratory data product was built on the owner's direction
during the conversation and committed: `analysis/sector/` (count only, no prereg, no tests, no
audit; `RECEIPT.md` is the record). Suite 525 passed, 2 skipped; ruff clean; secret scan clean.
The planned TVB-45 work (the headline mirror prereg, `docs/experiments/tvb45_headline_mirror_prereg.md`)
was NOT started and stays a draft. Numbering: the first commit's message (3095029) says TVB-46 by
mistake; the session is TVB-45. OpenMemory refused the session summary (429), as in TVB-44; the
memory index carries it.

### The owner's direction, in the owner's terms

- Tweaking stops. The patterns are an aid for a human eye choosing a discretionary entry and
  exit; alone they do not help; trading experience bridges the gap. The original indicator
  (`pine/strat_magnitude_targets_plus.pine`) was meant to fill the discretionary side and did
  not.
- Where an edge might be (belief, untested): timeframe continuity, possibly as regime
  identification.
- Domino = multiple levels breaking together. The owner's observation from the recent tape
  (untested): when they all break, the common case is short-term exhaustion and a bounce, with
  continuation perhaps the next session; the real break is less frequent and violent.
- Destination as the owner sees it: (a) a hybrid system, likely options and perps, where an
  entry is allowed only after the owner's quick review of a notice; or (b) regime-specific
  algorithms, continuity used for regime change, the edge being knowing when to turn things
  off. The owner thinks fixing the ATLAS workspace and bringing this workspace's research into
  it may be the best starting point.
- For any breadth or regime read combined with continuity: the hourly is out (noise), the day
  may be too noisy, and higher context goes in: quarter at minimum, half-year and year. The
  stack agreed for the look: week, month, quarter, half-year, year.
- Conflict (a sector or name up on one timeframe and down on another) may be where to look
  first: a sector in agreement, then one timeframe flips, then another follows; then look at
  the most liquid names. It runs both ways.
- The leader and follower thought (one of several, the owner says it is not a true pairs
  trade): when several heavyweights in a sector crack, trade a high-beta name that is NOT a top
  weight but still moves with them, ideally inside the weakest subsector. The edge is not the
  delay between the two (seconds or less); it is identifying developing weakness and using the
  amplified name. Subsectors can be read through thematic funds instead of scanning names.

### What was read

- **TheStrat Suite** (github.com/345-strategies/thestrat-suite, MPL-2.0, found by the owner):
  a maintained Pine v6 six-timeframe indicator, a screener for TradingView's Pine Screener, and
  a separate grammar spec with a Python reference and parity tests. It keeps "what a candle is"
  apart from "what to trade". Two target levels only (magnitude = the far side of the bar two
  back; exhaustion = the nearest untested swing; a continuation has spent its magnitude);
  continuity built only from close against open; the continuity filter is a veto, not a
  prerequisite; seven signal families. Its research note: an NQ study, reproduced by the
  maintainer and re-run on ES, finds the combo label alone does not beat a random break of the
  prior bar. Same conclusion as this repo's daily census and ES bench. It is a vocabulary and a
  chart surface, not a strategy. Its "Domino" means stacked inside bars across timeframes, not
  levels breaking together.
- **One wording conflict inside the STRAT skill, flagged, not ruled:** section 4.1 defines bias
  as price against the timeframe's own open; section 4.3 scores continuity with bar type first
  and colour second. The suite uses colour only. Section 8 (VectorBT Pro) is stale.
- **The uncommitted Codex work:** `artifacts/visualizations/` (BTC case cards, decide before
  the reveal), `docs/strategy-assessment-2026-11-02.md`. Left untracked, untouched.
- **The ATLAS workspace** (a read-only sweep; five key points spot-checked): the Telegram
  approve / reject gate exists in code and was switched off on the server in March 2026; the
  pattern detector passed its cross-check in June; the open defect is the LIVE trigger, which
  uses the bid-ask midpoint as "price" for breaks and stops (root cause confirmed there in
  July, fix never started). On the owner's word the three unused services on that server were
  stopped and disabled (the equity paper daemon, a crypto daemon that had been crash-looping,
  and the exit manager, which was only polling a sandbox). Paper and sandbox positions were
  left open and unmanaged; records stay on disk.

### The sector look, in plain words (`analysis/sector/RECEIPT.md` has every number)

A LEVEL here is a period's opening price (week, month, quarter, half-year, year), not a prior
bar's high or low. A sector fund is in FULL AGREEMENT UP when its daily close is above every
level. A CRACK is the day it stops being so. Eleven sector funds, daily closes, 1998 to
2026-11-19.

1. **A counting trap.** Periods that share one opening price are one level, not several
   (quarter, half-year and year share all of the first quarter; five distinct levels exist only
   in November and December). Counted separately, each further level looked MORE likely to
   break than the last. Counted once, it reverses. The owner agreed the one-level rule "for
   now"; it is the skill's coupling rule.
2. **Most cracks are nothing.** About half heal after losing one level, usually within three
   days. Of cracks that lose one level 47% lose a second; of those 37% a third; of those 28% a
   fourth. Every level lost: 6 to 9%.
3. **The strongest read found: how tightly the levels are stacked under price.** With the third
   level about three daily swings away, 31% of cracks go deep (three or more levels); with it
   thirteen swings away, 10%. This is known before the crack.
4. **The count of large names already cracked is mostly that same cushion seen from inside.**
   On its face it works (0 to 2 of the ten largest already out: 10% deep; 7 to 10 out: 23%).
   But a fund is the sum of its members: adding the count to a cushion-only model does not
   improve its ranking of cracks it has not seen (0.694 both). It adds a little only where the
   cushion is already thin, and it holds up better on recoveries than on breakdowns.
5. **A subsector that has STAYED out is a real tell; the day it cracks is not.** A theme fund
   (semiconductors, software, regional banks, homebuilders) that has been out of agreement for
   one to four weeks about doubles the chance of a deep sector crack in the next ten days (26
   to 36% against 13 to 19%), in all four pairs. The day the theme first cracks and the few
   days after carry nothing. It keeps part of its lift inside thin and middling cushions. For
   technology, both themes out: 29% deep; neither: 9%.
6. **High-beta followers are a size tool on daily closes.** With a beta floor of 1.5 against
   the parent sector the rule picks the intended kind of name (technology: NBIS, HUT, CRWV,
   MRVL, IREN, ENTG, LRCX, HOOD; financials: AFRM, HOOD, SOFI, COIN, SHOP, CRCL, COF, XYZ;
   discretionary: W, CVNA, KSS; no regional bank or homebuilder passes). They amplify the
   sector about as much up as down. The "dragged down harder" lean shows only in the neocloud
   and miner names, on short histories. After a sector had lost two or more levels, the sector
   and the followers averaged UP the next day.
7. **What the daily look cannot see:** the move inside the day, during the crack, which is
   where the owner's trade happens.
8. **The state on 2026-11-19:** all eleven sectors in conflict (about one day in ten for the
   nine long-history sectors). Crack order this autumn: industrials 08-17, technology 10-08,
   energy 11-02, materials 11-05, real estate 11-12, discretionary 11-13, financials, health
   care and staples 11-16. Technology's crack began with only two of its ten largest names
   out and still lost four levels: the no-warning kind.

### Context for next session

- Everything in `analysis/sector/` is EXPLORATORY. Before any of it becomes a watch table, a
  notice field or an arm, it needs a prereg with the owner, tests on the level-state code
  (`common.py`) and an external review. One cross-check exists: the states printed for
  2026-11-19 match a hand calculation from TradingView monthly bars.
- Hindsight is built in: today's ten largest holdings, today's high-beta names. Sectors crack
  on the same dates, so the counts overstate the number of independent events.
- Tooling facts learned: the second TradingView connector serves `change_from_open` per
  timeframe through the month (quarter, half-year and year opens come from monthly bars); its
  screener silently ignores filters on timeframe-suffixed columns and on industry and market
  cap; its headless Pine runner failed on both published suite scripts. `yfinance` is not a
  project dependency: run the sector scripts with `uv run --no-project --with yfinance ...`.
- The safety hook blocks any command containing the live Tradier hostname, even as a search
  pattern; count the non-sandbox lines instead.
- ARM_LEDGER has a card for the look under "Data products"; STRATEGY_CARD row 12 names it.

### Files created/modified

- `analysis/sector/`: `common.py` (level state, cracks), `fetch.py`, `levels.py`, `holdings.py`,
  `inside.py`, `themes.py`, `followers.py`, `cushion.py`, `stayed_out.py`, `census.py` and
  `refine.py` (the first passes, kept for the trap), `probe.py`, `holdings.json` and
  `followers.json` (the selection receipts), `RECEIPT.md`. Raw bars and row files gitignored.
- `docs/HANDOFF.md`, `docs/ARM_LEDGER.md`, `docs/STRATEGY_CARD.md`, `.session_startup_prompt.md`,
  `docs/reviews/REVIEW_REQUEST.md`.

### Open

- [ ] **The owner reads `analysis/sector/RECEIPT.md`** and says which lines become something:
      the stacked-levels cushion and the stayed-out subsector are the two paths worth naming;
      the count of large names and the follower-as-information are the two kill tests that
      landed.
- [ ] **Candidate next explorations, none started, each needs the owner's word and a prereg:**
      (a) the intraday version of the leader and follower trade (needs intraday bars for a few
      dozen names; the daily look cannot confirm or kill it); (b) the cushion and the
      stayed-out subsector as two fields on a watch table or notice, logged forward; (c) more
      themes, chosen up front, and holdings as they stood at the time instead of today's lists;
      (d) the same read on recoveries, where the inside count held up better; (e) whether the
      neocloud names' downside lean is real or a short-history artifact; (f) a private chart
      page of the sector strip over time (the owner reads charts).
- [ ] **The ATLAS workspace:** fix the live trigger (trade-confirmed breaks, a design-with-the-
      owner item under the STRAT rules), then switch the approval gate back on with a better
      notice (the case card is the model). The three server services are stopped and disabled;
      bring one back with `sudo systemctl enable --now <name>`. Sessions for that work run in
      that workspace.
- [ ] **The strat-methodology skill:** the owner expects removals and simplifications (the
      example given: Motor City Madhouse); the 4.1 against 4.3 continuity wording needs the
      owner's ruling; section 8 is stale.
- [ ] **The case review with Codex** (`artifacts/visualizations/`, untracked) may continue in
      this workspace; the cards could adopt the suite's vocabulary.
- [ ] Carried unchanged from TVB-44: the first TradingView port (prereg drafted, section 7
      asks four rulings); the owner's readings of `PAIRS_RECEIPT.md` and `BENCH_RECEIPT.md`;
      the with-trend inside break's T1 STOP-and-ASK; the viewer items; the exit and hierarchy
      rulings.
- [x] The `docs/reviews/tvb44-codex-audit.md` check was not done this session (no
      `/session-start`); next session looks for it. (TVB-46: looked, no file exists; reviews
      set aside on the owner's word.)

### External Review (for Codex / cloud review agents)

> For Codex / other external review agents: review THIS session's work (range
> below) and write a verbatim assessment to docs/reviews/tvb45-codex-audit.md.
> See docs/EXTERNAL_REVIEW_PROTOCOL.md.

- Review status: N/A (2026-11-21, TVB-46: the owner's word, no external reviews while the work
  is exploratory; no audit file was ever written)
- Commits to review: `a914880..04d8612` on `main` (a914880 is the commit the session started
  from; 3095029 the first look; 04d8612 the two checks and the close-out docs; the docs-only pin
  after it names this range). `git diff --name-status a914880..04d8612` lists every file the
  session touched.
- Scope / what changed: a new exploratory folder, `analysis/sector/` (count-only scripts and a
  receipt), plus the session docs. No engine, no Pine, no test changed.
- Focus areas (scrutinize these): the level-state code in `common.py` (period keys, shared
  opens as one level, the tie at the open); look-ahead in every "day before" read
  (`inside.py`, `cushion.py`, `stayed_out.py`); the forward tables' horizon; whether each
  sentence in `RECEIPT.md` is supported by a script's output; whether the kill tests are
  stated as strongly as the paths.
- Reviewed by: pending
- Findings:

---

## Session TVB-44: the TVB-43 audit folded in code, the entry-fill pair owner-ruled and run as a prereg amendment, the receipt and ledger re-read both ways, the card's gap label, housekeeping (COMPLETE)

**Date:** 2026-11-02
**Status:** COMPLETE. Commits on `main`, pushed: `099025c` (the audit fold, the entry-fill
pair, the receipt and ledger, the viewer, the tests), `29b9faa` (a docs pin), `c8e4a6f` (the
matched-pair study with its in-session Codex fold) and the docs-only close-out pin after it.
Suite 525 passed, 2 skipped; ruff clean; `node --check` clean; the crypto gate (`manage.py --as-of
2026-10-10`, then `git diff` on `results/manage.json` and `manage_tables.md`) EMPTY after the
rerun through the touched `manage.py`. The owner's direction at the start: run `/session-start`;
the brief's three forks were answered in one message: audit F1's declared comparison = "Both, as
a pair"; next after the fold = the owner's reading of the bench receipt; housekeeping = delete
`proto_codex/` and the old flat viewer files. Everything below was done the same session, on
the standing direction (fold audits in code, in-session Codex pass before the commit, few
check-ins). OpenMemory was unavailable (429) for the whole session; the memory index carried.

### TVB-43 audit: critical synthesis (F1-F5 and the smaller items), all ACCEPTED and repaired

Every finding was re-read against the cited lines and the saved rows before acting; all held.
None was disputed.

- **F1 HIGH, gap-through entries credited at a trigger the session never offered:** CONFIRMED
  by an independent count on the saved rows and the tape (Globex 204 of 3,824 session units
  open past the trigger, 39 never print it; regular hours 1,610 of 3,797, 581 never print it;
  the 2011-01-12 example holds: session low 1,276.00, trigger 1,273.75). The mechanism: the
  hourly walker's entry is `high > level` on the first hour and every book measures from
  `level`; a 24/7 tape always trades through the trigger, a session tape excises the overnight.
  The repair is NOT an engine change. The owner ruled the declared comparison as a pair
  (`docs/experiments/tvb43_bench_prereg.md` section 9, written BEFORE the code): F1 open-fill
  (the fill at the session's open where it opened past the trigger; every price and exit path
  the control's; a target the open had passed is reached at the entry, zero; the under-water
  books excluded because their exit reads the entry price) and F2 missed-entry (the unit not
  taken; the control on the units that did not gap). Built in the runner (`run_bench.gap_flags`,
  `open_fill`, `fill_blocks`, `table_fill`, `_at_entry`): the exit price is recovered exactly
  from the control's return and re-measured from the open; non-gap units keep the control's
  bytes; the control rows in the regenerated tables are byte-identical (git diff shows only the
  header line, the footer, the relabeled roll rows and the new blocks). Labels at three levels:
  the run card's entry rule and notes (counts), `extras.gap` (open / untraded / null) and
  `extras.session_open` on every card, and the card's plain-words story ("The session opened
  at 1,278.50, above the trigger, so a fill at the trigger was not on offer at the open ...";
  `story.gapWords`, `core.prep` reads the two keys; run one's cards carry neither). The
  reviewer's exits-fixed sensitivity reproduced (RTH exit only +0.08 to -0.08; the hourly clock
  +0.16 to -0.00). Readings in the next block.
- **F2 MEDIUM, the bench exporter truncated the live run before the staged importer:** CONFIRMED
  in code (`export_run` opened `data/runs/<id>/run.json` for writing). Now the source is a
  `tempfile.mkdtemp(prefix=".export-", dir=data)` folder handed to `import_run` and removed in
  `finally`; `export_run` takes `data=` for tests. Test: a `json.dump` failure on the instrument
  file during a rerun leaves the registered run's files and `runs.json` byte-identical and no
  `.export-*` / `.import-*` debris; a clean rerun replaces through the staged swap with one
  listing entry.
- **F3 MEDIUM, a run switch stranded a pending comparison in "loading run B...":** CONFIRMED in
  code (`loadOther` dropped the stale response by generation and nothing cleared `loading`).
  `loadRun` now, after `fillRunCompare` (which drops a comparison that became the current run),
  restarts `loadOther` for a comparison that has no table yet (loading or failed) under the new
  generation. Source-level test (DOM-bound). In Chrome: Compare against run one restored from
  the address, then the RUN select switched to the Globex run: the by-role table re-rendered
  for the new run (4,823 rows against 179,498), no console errors. The pending-race shape itself
  was the reviewer's Node reproduction; it was not timed by hand in the browser.
- **F4 MEDIUM, the roll split is the headline window and "adds about a point" was causal:**
  AGREED. The 235 Globex and 202 regular-hours null-flag rows whose reference window crosses a
  roll reproduced exactly (D 36 / 23, W 107 / 89, M 92 / 90). `roll_flags` now also writes
  `roll_ref` (the chance book's own window, `days_ref`); the splits read "no roll through C's
  window (headline)", "roll inside C's window" and add a diagnostic row (no roll through C's nor
  the chance book's window: 3,574 / 3,547 session units; the chance book moves a hundredth or
  two). The receipt and the ledger withdraw the "adds about a point" reading (the cohort is
  selected by how long C stays open) and name a back-adjusted rerun as the declared way to
  size the roll. `extras.roll_ref` on every card.
- **F5 LOW, unicode casefold merged two ids into one listing:** CONFIRMED (`_slug` accepted any
  unicode alphanumeric; `register` casefolds; KELVIN SIGN folds to k). Ids and instrument file
  stems are ASCII only (`_plain_char`; `_fname` maps a unicode letter to an underscore, and the
  casefold collision check then refuses K beside KELVIN SIGN). Test with U+212A and a combining
  mark.
- **Smaller, all CONFIRMED and fixed:** the receipt's RTH hours 26,900 -> 26,570 (120 early
  closes); "twelve of fifteen years" -> thirteen positive (2012 within a hundredth of zero) and
  two negative; the crypto footer under the ES candidates table -> `manage.table_candidates(cands,
  footer=...)` with the default text byte-identical (the gate proves it) and a bench footer
  (no 208-day window, no dex taker fee, gross of every cost); `bench_*.json` strict (`_finite`
  maps NaN / inf to null, `allow_nan=False`; 12 literal NaN before, 0 after); "the intervals are
  honest" -> descriptive, overlapping trades are not independent observations.
- **Held by the audit and not re-done:** the crypto gate hashes, the ES rows reproduced to
  1e-12, the calendar and tape checks, the export-time mapping (21,838 checks), the earlier
  importer and viewer repairs on the named cards. The reviewer's browser host was unavailable;
  this session's Chrome pass covered the ES card, the Compare restore and the run switch.

### The entry-fill pair: what the bench reads now (both ways; `analysis/bench/BENCH_RECEIPT.md` section 1b, the ledger card)

- **The regular-hours day's positive sign was the fill, not the trade.** At the trigger the
  exit-only book reads +0.08 [+0.03, +0.14] per trade; from the open -0.08 [-0.13, -0.03]; on
  the 2,187 units that did not gap -0.08 [-0.15, -0.01]. The hourly clock's +0.16, the one clock
  with every setup clear of zero, is -0.00 from the open and +0.02 on the no-gap units. Both
  read as the Globex day does (-0.05 at the trigger, -0.07 from the open, 204 gap units): the two
  days do not read a different sign once the fill is one the session offered.
- **The gap units themselves, both ways:** where the trigger never printed, the strongest line
  under BOTH fills (RTH +1.06 at the trigger, +0.42 [+0.27, +0.58] from the open; Globex +1.28
  and +0.85): a gap that holds all session carries on. Where the gap filled back through the
  trigger inside the session, the losing line from the open (RTH 1,029 units -0.36; Globex 165
  -0.52). A declared-arm path and a kill test, named, not picked; "holds all session" is known
  at the close.
- **Longs and shorts from the open (RTH):** longs +0.06 (from +0.21), shorts -0.25 (from -0.09):
  the gap is directional on a rising index. **Targets the open had passed:** RTH 343 of 1,610 A
  fills, 162 one-R fills, 150 chance-book one-R fills (wins at the trigger, zero from the open).
  **Paired difference on gap units:** +0.38 [+0.36, +0.40] per RTH session unit, +0.24 Globex;
  +0.41 / +0.33 per weekly unit. Weekly RTH +0.01 -> -0.13; monthly +0.15 -> +0.04.
- **What survives the fill:** the setup-bar stop loses on session units (the swap keeps its
  direction by the row means), the monthly reversal of the swap, the hourly clock halving the
  losers (an exit reading), the T1 reach rates. **What does not:** the "different sign by day
  definition" reading, the regular-hours hourly clock clear of zero, and the roll's "survives
  the roll split" sign difference (it was the gap).

### Housekeeping (owner's word 2026-11-02)

`analysis/domino/viewer/proto_codex/` deleted (19 MB, untracked); the 295 old flat files under
`viewer/data/*.json` deleted (302 MB, gitignored; `data/runs/` and `data/runs.json` stay); the
`.gitignore` line for `proto_codex/vendor/` dropped. `User_Notes.md` stays untracked.

### The owner's reading, and the matched-pair study (the second half of the session)

The owner opened the viewer for the first time and said so plainly: clunky to navigate, the
charts messy, the candles without their real colour context; the run names and the catalogue
of exit tweaks impossible to keep track of; not enough footing to decide anything, review
still paramount; a thought of naming the strategies on a reference card and viewing them on
the TradingView backtester again. The question the owner wanted answered: out of everything
run, is there really no correlation that says why a trade of the same pattern and continuity
went one way once and the other way another time. The honest answer given: there are
correlations, but almost all of them are known AFTER the trigger (the fill, the first hour,
the exit); the pre-entry variables tried so far do not separate, or separate the wrong way;
the study not yet done is matched pairs. The owner chose it ("if we can find correlations
about why something did something once but not at another time, it could lead to
something"), asked for a different class (bitcoin against ES) and for candle sizes before the
move. The reference card and the plain chart mode (or the TradingView route) were offered and
not yet chosen.

**Prereg first** (`docs/experiments/tvb44_matched_pairs_prereg.md`): the cell (pattern x unit
x direction x week side x month side), the outcomes (T1 reached before the exit; the exit-only
book; the one-R book as the construction check), twelve pre-entry variables, the tapes (292
coins, bitcoin alone, ES both days clean-fill first), the theme rule. The owner froze the
twelve and chose the theme rule in one message ("Freeze the twelve as drafted"; "Same direction
on crypto AND an ES day"). Built as `analysis/pairs/` (`features.py`: the variables on the
unit's own timeframe with the windows strictly before the entry session; `cells.py`: the match,
the within-cell terciles, the cell-stratified pooled difference, the theme rule;
`run_pairs.py`: the run, the tables, the JSON, the book view); `tests/test_pairs.py` (6: the
windows on hand vectors, weekly units, room / week position / the index state, a known split
recovered, the theme rule). Run in about ninety seconds; no engine change.

**The in-session Codex pass on the study (before the commit; read-only, 7 minutes through the
runtime's `status` / `result`) changed the reading, and was folded before the receipt was
written.** VERIFIED by the reviewer: every bar window strictly before the entry session (all
189,109 rows recomputed, no discrepancy), the terciles, the pooled arithmetic, the headline
differences reproduced, the card fields' provenance. DISPUTED and folded, all ten:
(1) HIGH, the reach outcome mixed "no target exists" (the engine's `t1` null, stored as not
reached) with "target not reached"; late entries lack a target far more often, and excluding
them REVERSED the travel theme on all three tapes: the reach outcome is now read over units
with a target and "has a target" is its own reading beside it; (2) HIGH, `liquid` is computed
from the snapshot's last 30 days and copied onto history: withdrawn; (3) HIGH, the engine's
`m_support` on weekly and monthly units compared the daily trigger (1,632 W + 372 M crypto
rows, 62 + 86 ES): rebuilt from the unit's own trigger (`features.month_side`), the engine's
label kept as `m_support_engine`; (4) MEDIUM, room-to-T1 is a target-definition effect and its
ES money points the other way inside the interval: said so; (5) MEDIUM, travel not uniform by
direction, unit or outcome: the splits are in the receipt; (6) MEDIUM, small cells vanished
instead of "other": shown; (7) MEDIUM, the expansion variable used the setup bar's range over
its close instead of `r_pct`: fixed; (8) MEDIUM, pre-venue index candles (3,164 units): the
bars trimmed with the engine's `venue_era`; (9) MEDIUM, `ladder_len` and `near_tf` declared but
unreported: added; `stack` excluded as outcome-side; (10) LOW, an all-missing book level read
as 0.0 and the tape's last week cannot know it is the last: the first fixed, the second named.
UNVERIFIED: clustered intervals (named as a limit). Prereg section 12 records the fold.

**The readings after the fold** (`analysis/pairs/PAIRS_RECEIPT.md`, the ledger card): three
themes by the rule, two of them saying less than their label. Late entry is first of all "no
target ahead" (the late third has a structural target 76% of the time on the 292 coins against
95% for the early third; 58% against 90% on ES), reaches the target it has slightly MORE (+2 pp
crypto, +7 to +9 pp ES) and makes less on crypto (-0.31 per trade) and the Globex day (-0.19).
An expanded setup bar reaches its target a little more on every tape (+3 to +7 pp) and on
crypto has fewer targets and makes less (-0.59; shorts -1.58, longs +0.47); ES money nil. Room
to T1 is construction on reach with crypto-only money. The candle-size answer is unchanged: a
loud run-up (-9.9 pp of reach, -0.67 per trade), a big setup bar (-1.08 per trade) and heavy
volume (-0.33) matter on the 292 coins and not on ES. New: open air (no target at all) is not
bad money on crypto (+0.38 per trade on 14% of units; ES -0.17). Crypto-only readings as
before: the shared level (+0.76), Sunday (-0.45, reach 40.8%), bitcoin's day (1.3 points of
money, no reach effect), the main dex (+0.47). Nothing anywhere: hammer or shooter on money,
the anchor beyond construction, the week's position on ES. Paths named, none run.

### In-session Codex pass on the diff (before the commit): 5 items, all folded

Run through the `codex:codex-rescue` agent as a read-only background job (7 min; the agent
itself is a forwarder, the report came back through the runtime's `status` / `result`).

- **REPAIRED, verified by the reviewer:** F1's arithmetic on mirrored never-printed probes
  (long 102/105 from a 100 trigger = +2.941%, short 98/95 = +3.061%), targets behind the open
  zero, the chance book's hit on `out5`, all nine fill columns and both fill tables reproduced;
  every gap row's hourly entry is hour zero whose open is the session open; the control rows
  and the legacy summary values unchanged; F2 under an injected write failure AND an actual
  Windows open handle on the destination `run.json` (PermissionError, old run and listing
  byte-identical, no debris); F4 `roll` identical on all 9,611 saved rows, `roll_ref`
  recomputed; F5 K accepted, U+212A refused, `run_export.export_run` refuses the id before
  writing; the default crypto footer identical and both crypto artifact diffs empty; strict
  JSON; 516 passed at that point, ruff and `node --check` clean.
- **DISPUTED (incomplete repairs), all folded the same hour:**
  1. **F3, a FAILED run switch still stranded the comparison** (the catch restored the old run
     and nobody restarted the pending load). Now `resumeOther(gen)` runs on the failure path
     and on the success path alike.
  2. **F3, an older request for the same run could win** (a restart beside the select's own
     request shared one generation; a late rejection turned a success into an error). Every
     `loadOther` request carries its own number (`state.otherReq`); a request writes only when
     generation, id AND number are still its own.
  3. **F3, the restart's await let a later switch's metadata be overwritten.** The restart now
     comes after the page's metadata and `localStorage` writes (no await between the generation
     check and those writes) and re-checks the generation before the universe load.
  4. **F5, the crypto exporter folded two instrument names onto one file** (`ABC` + KELVIN SIGN
     and `ABC` + e-acute both become `ABC_.json`; the second was written over the first).
     `run_export.file_names` refuses any pair that shares a file, compared without case (the
     inline importer's rule), before anything is written.
  5. **F1 reporting, longs and shorts were shown for the open-fill only** though section 9 asks
     for them under both variants. The fill blocks carry "longs / shorts, missed-entry" rows;
     both variants regenerated (control rows still byte-identical); the receipt's 1b bullet
     has the numbers (RTH missed-entry longs +0.04, shorts -0.22; Globex +0.15, -0.31).
- **UNVERIFIED by the reviewer:** F3 at runtime (source-level only; this session's Chrome pass
  covered the loaded-comparison switch, not the pending race); the full regeneration (done
  here: both variants rerun, the crypto gate empty); the receipt and ledger prose.
- Source-level tests updated for 1-3 (`test_run_switch_restarts_a_pending_comparison_under_the_new_generation`)
  and 4 (`test_run_ids_and_file_names_are_ascii_so_the_listing_and_the_folder_fold_alike`).

### Files created/modified (TVB-44)

- `analysis/bench/run_bench.py` (gap flag, open-fill, fill blocks and table, `roll_ref`, the
  relabeled splits, the staged export, strict JSON, the bench footer, the run card's entry rule
  and notes, the extras), `analysis/bench/BENCH_RECEIPT.md` (section 1b, every section
  re-read), `analysis/bench/results/bench_*.json`, `bench_*_tables.md` (regenerated; control
  rows byte-identical)
- `analysis/domino/contract.py` (`_plain_char`, ASCII `_slug` / `_fname`), `analysis/domino/manage.py`
  (`table_candidates(footer=)`), `analysis/domino/viewer/app.js` (the comparison restart),
  `core.js` (`gap`, `session_open`), `story.js` (`gapWords`)
- `tests/test_domino_bench_runner.py` (new, 6), `tests/test_domino_contract.py` (+1),
  `tests/test_domino_viewer_js.py` (+2)
- `docs/experiments/tvb43_bench_prereg.md` (section 9, the amendment), `docs/ARM_LEDGER.md`
  (the bench card: the amendment bullet, the numbers re-read), `docs/reviews/tvb43-codex-audit.md`
  (committed as RETURNED), `docs/reviews/REVIEW_REQUEST.md`, `.gitignore`,
  `.session_startup_prompt.md`, this file
- Deleted (untracked / ignored): `analysis/domino/viewer/proto_codex/`, `viewer/data/*.json`
  except `runs.json`
- The study: `analysis/pairs/__init__.py`, `features.py`, `cells.py`, `run_pairs.py`,
  `PAIRS_RECEIPT.md`, `results/pairs.json`, `results/pairs_tables.md` (new; the row files
  ignored), `tests/test_pairs.py` (new, 6), `docs/experiments/tvb44_matched_pairs_prereg.md`
  (new), `docs/ARM_LEDGER.md` (the study's card), `.gitignore`

### Open

- [x] The TVB-43 audit folded in code the same session; the entry-fill pair owner-ruled,
      prereg'd, built, run, received and carded; the card's gap label; housekeeping.
- [x] The matched-pair study: prereg frozen by the owner, built, run, received, carded.
- [x] The owner chose (2026-11-02): the TradingView route as the quick intermediary viewing
      surface (the plain chart mode on the viewer dropped) and the reference card, built as
      `docs/STRATEGY_CARD.md` (one screen, twelve rows, the names the owner's to change). The
      HANDOFF archived to 1,008 lines on the owner's word (`docs/session_archive/HANDOFF_TVB39-TVB40.md`).
- [ ] **The first TradingView port, on the owner's word:** the management book's headline (exit
      only C) as a parity-gated `strategy()` mirror on BTC and ES; then the hourly clock; then
      the chance book. Prereg the parity cells first; STOP-and-ASK on the bar logic. The owner ruled the headline first (2026-11-02); the mirror's prereg is DRAFTED at
      `docs/experiments/tvb45_headline_mirror_prereg.md` (the rules verbatim from the engine, seven
      gate cells, the gapped-session fill as a declared residual; section 7 asks four rulings).
      TradingView Desktop was not up on CDP 9222 at the session's end.
- [ ] **The owner's reading of `analysis/pairs/PAIRS_RECEIPT.md`**: which named paths become
      declared arms ("early in the move", both tapes) or kill tests ("a loud run-up", "the
      weekend sessions", crypto); a direction-relative bitcoin variable as an amendment.
- [ ] **The owner's reading of `BENCH_RECEIPT.md`**, now with section 1b: which lines become
      declared arms (the never-printed gap units? the hourly exit?) and which kill tests (the
      gap-that-fills units; the regular-hours sign; the monthly stop swap). Candidate declared
      variants if asked (prereg amendment first, one change each): a back-adjusted series (the
      declared way to size the roll); NQ / RTY / the micros from the same cache; a retest fill
      or a next-session entry for the gap units; the session-time against traded-time hold.
- [ ] The with-trend inside break's T1 STOP-and-ASK (open since TVB-39; the owner rules; A3
      before code); the exit and hierarchy rulings (carried).
- [ ] Viewer: the open-fill and missed-entry books as a GROUP on the page (today the pair lives
      in the receipt and the tables; a card shows the gap sentence and the extras); the other
      run's curve on its own axis in Compare across runs; drawing persistence across coin
      switches proven in a live browser; the journal layer; the hourly archive.
- [ ] Carried: the phone review page's four Codex findings; the paper rule set for the other
      workspace; the monthly broadening-formation target; the Friday-close oracle / SOXL
      research; fresh wallet and executor restart checklist; scanner STRAT rulings.

### External Review (for Codex / cloud review agents)

> For Codex / other external review agents: review THIS session's work (range below) and write
> a verbatim assessment to docs/reviews/tvb44-codex-audit.md. See docs/EXTERNAL_REVIEW_PROTOCOL.md.
> The next session folds it IN CODE the same session (owner's direction 2026-11-01).

- Review status: REQUESTED
- Commits to review: `5ee9b84..c8e4a6f` on `main` (5ee9b84 is the TVB-43 close-out pin;
  099025c the audit fold and the entry-fill pair; 29b9faa a docs pin; c8e4a6f the matched-pair
  study with its Codex fold; the pin commit after it is docs only), as pinned in
  `docs/reviews/REVIEW_REQUEST.md`.
- Scope / what changed: see "Files created/modified" above.
- Focus areas: **the entry-fill pair** (`run_bench.gap_flags` strictness and direction;
  `open_fill`'s exit recovery and the targets-behind-the-open rule, shorts mirrored; the hourly
  books' entry hour on a gap unit; `_at_entry` against `open_fill`; the control rows
  byte-identical in the regenerated tables; the receipt's section 1b against the tables and the
  JSON, both directions, nothing promoted); **the staged export** (`.export-*` under `data`, the
  importer's `recover` untouched by it; an open handle on the destination during a rerun);
  **the comparison restart** (`loadRun` after `fillRunCompare`; the old response can never win;
  `cmpRun` restore in `init`); **the roll diagnostic** (`roll_ref` for the entry case; `roll`
  unchanged for every row); **ASCII ids** (`_plain_char` everywhere an id or stem is accepted);
  **the card's gap sentence** (`gapWords` reads `w.above` for the trade's side; run one's cards
  unchanged); hygiene (ruff, 517 passed, 2 skipped; no secrets; data and vendor gitignored).
- Reviewed by: pending
- Findings: {blank until docs/reviews/tvb44-codex-audit.md exists}

---
