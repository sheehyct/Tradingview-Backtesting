# HANDOFF -- tradingview-backtesting

> Newest session entry at the TOP. Keep under 1500 lines; archive older entries to
> `docs/session_archive/` when it grows past that.

---

## Session TVB-62: the first read of the server after the rollout, and the private strategy page brought up to date with the drops-only strategy (COMPLETE)

**Date:** 2026-12-24
**Status:** COMPLETE. Documents and one private page; no code, no rule, nothing stopped or started. Both
services still run on the owner's server on simulated money (MyFundedPerps, MFP). Suite 814 passed,
3 skipped; ruff clean; secret scan clean; pushed.
**Still open from the rollout:** no drop alert had fired by the read, so a first buy on Sandbox 8 or 9
with its sell ten minutes later has still not been seen.

### The owner's words

- On which document the page update means: "Yes this is the document" (the private page "Spike fade
  paper", first made 2026-12-22).
- On reading the server: "Yes you may connect". Read only; nothing on it was changed.

### What was accomplished

**1. The server read, 2026-12-24 16:54 UTC (11:54 ET).** Both reports were run on the server's logs, as
the service's user, with no bytecode written.

- Both services active, 0 restarts. The drops-only log has lines at all 61 quarter hours since its start
  (01:45 to 16:45 UTC).
- **Sandbox 8 and 9: 0 drop alerts, 0 trades, both at $10,000.00, attempt 1.** Fifteen hours without a
  drop. The model program's log agrees there was nothing to buy: it rates both directions on the same 34
  coins and logged 29 alerts on 2026-12-24 UTC, every one of them a jump.
- **Sandbox 6 and 7: 21 trades each (18 at the restart), 13 in profit, from 16 moments.** Closed balance
  $9,930.20 and $9,848.54. The 14 buys made +$39.75 and +$77.09 (10 in profit). The 7 shorts made
  -$109.55 and -$228.55 (3 in profit); the ZEC short of 2026-12-22 alone is -$104.83 and -$219.09.
- **The model's sorting, live, on paper (ten-minute fade off the book after 0.02% fees):** 30 alerts rated
  above the cost, 29 read, average -0.236% (16 moments); 67 rated at or under it, average +0.113%
  (18 moments). The ZEC short is inside the first figure. Too few moments to read either way.
- Three trades since the restart onto the fixed code, all shorts, each closed ten minutes after its
  fill (ARB -$2.85, ZEC +$1.49, PUMP +$4.58 on Sandbox 6).

**2. The private strategy page, redone and put back at the same private address.** The source is still
the hand-written `analysis/momentum/results/tvb53_spike_fade_paper.html` (ignored by git).

- **Order changed.** The drops-only trade now leads: the four steps, why there is no model, return
  against drawdown, the loss switch, the morning of 2026-08-22, a normal 28 days, the five days of
  sandbox fills, size, what runs now, and TVB-55 to TVB-61 as a timeline. The model study (how it learns,
  walk-forward, its account, its prop test, the stress tests, the unseen year) is the research half.
- **Numbers replaced.** Packet section 13's drawdowns stand in place of the first switch's 6.1% (which
  now appears only as a correction): +39.3% / 4.3% and +32.9% / 12.2% without the switch, +20.7% / 3.2%
  and +28.3% / 5.9% with it. The prop table uses section 13.3, with the eighth ordering stated.
- **New charts, each of numbers already in the receipt or the packet:** the average drop by period; return
  against drawdown; the five crash windows run through the finished program; the 1,540 sets of three on
  2026-08-22; a 28-day month; limit against market on the same alerts; a minute late; the switch setting
  against the readings in hand on 2025-10-10; the balance of Sandbox 6 and 7 trade by trade.
- **The stale table of 13 live trades is gone.** The 21 trades are rows in the page's data and are drawn
  from it; the sentences around the chart are still written by hand.
- A section lists what has been wrong so far (ten items, from the receipt's corrections).
- Checked at desktop and phone width in a browser: every chart drawn, no script error, no sideways
  scroll, no label outside its chart.
- The 2026-12-22 version is kept byte for byte beside the data (ignored by git), matched by checksum to
  the version that was live.

### Context for next session

- **Running. Do not stop or restart either without the owner's word in that session:**
  `spike-fade-model-arm` (Sandbox 6, 7; ends 2027-01-17 18:01 ET) and `spike-fade-drop-arm` (Sandbox 8, 9;
  ends 2027-01-20 20:40 ET). Never touch "API Sandbox 1".
- **The page's live part goes stale again.** To refresh it: read the server (the owner's word), replace
  the rows of `live` in the page's data line and the hand-written sentences in the section "What runs
  now", check it in a browser, put it back at the same address. The address is in the project memory.
- **Two replays stand side by side on the page.** The plain half and the switch table's first three rows
  are the live-rules replay (packet 13). The "minute late" chart and the last two rows of the switch
  table are the first replay (TVB-56), which gives +41.7% where the live rules give +39.3%. Each is
  labelled; do not mix them when editing.
- **The browser check:** the browser tool refuses `file:` addresses and saves screenshots only under
  `.playwright-mcp/` (ignored by git). Serve a copy on 127.0.0.1 from a scratch folder and stop it after.
- The reports cost nothing against MFP's limits: they read the logs on the server.

### Files created/modified

- `docs/HANDOFF.md`, `.session_startup_prompt.md`, `docs/reviews/REVIEW_REQUEST.md`
- `docs/ARM_LEDGER.md` (a dated read on the two running cards), `deploy/SPIKE_FADE_RESTART_NOTES.md`
  (section 6: the read at 16:54 UTC)
- Not in this repo: the private page (republished); its source and the kept 2026-12-22 copy (both ignored
  by git). Nothing was changed on the server.

### Open

- [ ] **Day-one test, second half:** a first buy on Sandbox 8 or 9 with its sell about ten minutes later,
      booked. Not seen by 2026-12-24 16:54 UTC (no drop alert in 15 hours).
- [ ] Refresh the page's live part once Sandbox 8 and 9 have trades.
- [ ] Not done on the page: nobody but its writer has read it end to end; its figures were carried by
      hand from the packet and the receipt and no test ties them to the result files.
- [ ] 2027-01-17 18:01 ET: the model arms end. `spike_fade_model_arm_report --write` on the logs, then
      receipt, ledger, card.
- [ ] 2027-01-20 20:40 ET: the drops-only arms end. `spike_fade_drop_arm_report`, then the same close-out.
- [ ] Readable without a new arm: "the model, drops only" from the Sandbox 6 and 7 logs.
- [ ] Carried unchanged from the TVB-61 entry below: the report test on a slice of the real logs and the
      TVB-51 exit replay on the full five days; Codex's fuller split of the report, a lock against two
      copies on one folder, the ten seconds after MFP's "reconnect" notice; the list carried from the
      archived TVB-49 to TVB-51 entries.
- [ ] Carried, do not resume without the owner's word: the TVB-47 list; a recorder on the relay server;
      MFP "prestige" accounts.

### External Review (for Codex / cloud review agents)

> For Codex / other external review agents: review THIS session's work (range
> below) and write a verbatim assessment to docs/reviews/tvb62-codex-audit.md.
> See docs/EXTERNAL_REVIEW_PROTOCOL.md.

- Review status: N/A (not requested. Documents only: no code, no rule and no test changed; the page is
  private and outside this repo. The owner's decision of 2026-12-23 keeps a second pass on the trading
  program for the step that risks money or for something on the sandbox nobody can explain)
- Commits to review: `8bb9fa8..134e3af` on `main` (one commit, 134e3af; a small commit after it only pins
  this range)
- Scope / what changed: the handoff, the next session's prompt, a dated read on two ledger cards and in
  the rollout notes
- Focus areas (if ever reviewed): whether the read's numbers in this entry match
  `spike_fade_model_arm_report` and `spike_fade_drop_arm_report` on the server's logs
- Reviewed by: none
- Findings: none

---

## Session TVB-61: the rollout: the two PC programs ended and closed out, Sandbox 6 and 7 restarted onto the fixed code, the drops-only program started on Sandbox 8 and 9 (COMPLETE)

**Date:** 2026-12-23 (evening ET; the server times below are UTC and fall on 2026-12-24)
**Status:** COMPLETE. Both services run on the owner's server. Simulated money only (MyFundedPerps, MFP).
Suite 814 passed, 3 skipped, no known failure; ruff clean on tracked code; secret scan clean; pushed.
**One part of the day-one test is open:** no drop alert fired in the first four and a half hours, so a
first buy with its sell ten minutes later has not been seen.

**Read with this entry:** `deploy/SPIKE_FADE_RESTART_NOTES.md` section 6 (the rollout as done, minute by
minute, and what differed from the plan).

### The owner's words, in order

- Step 1: "yes, or you can shut them down if able as I am working remote".
- Step 2 (connect to the server, read only): "yes permission granted".
- Steps 3 and 4 (pull, restart Sandbox 6 and 7, watch a quarter hour): "yes we may proceed".
- Install and start on Sandbox 8 and 9, and one deliberate stop and start afterwards: "Yes proceed".
- At the close: archive the older handoff entries; the strategy page update is the next session.

### What was accomplished

**1. The two PC programs ended (23:52 and 23:54 UTC).** The owner was away from the PC, so the Ctrl-C was
sent by a second process (attach to the program's console, send the console's own Ctrl-C event, detach).
Each program ran its normal cancel-and-close: 20 cancels on Sandbox 2, 20 on the far-line limit account,
all accepted. All four accounts were then read: no order, no position. No forced end was used.

**2. Close-out of the wick-fill week and the three arms** (ended two days early, so this is five days):

- Wick fills, Sandbox 2: of 60 resting orders the price reached, 59 filled (35 of 36 reached for under
  half a second). The question the week was built for is answered: a resting limit at the line does fill
  on a wick.
- The same alerts by limit (Sandbox 2) and by market (Sandbox 5): 60 trades by limit made +$7.80 before
  fees; 66 by market made +$40.84. After MFP's fees the limit account lost about $10 and the market
  account made about $21. Buys carried it on both (+0.15% and +0.21% a trade); sells lost on both.
- Far line, Sandbox 3 and 4: one touch in five days (ETH, a buy): +$6.36 by limit, +$6.46 by market.
- **A wrong number found and fixed.** The wick-fill report's "total after fees" added up per-$1,000
  figures for $500 trades, so it showed twice the dollars. It now reports dollars at the size traded.
  A test was added, and the older receipt line that used the doubled figure is marked.
- Receipt, ledger and strategy card updated; both reports written with `--write`.

**3. Sandbox 6 and 7 restarted with nothing open (00:40 UTC).** The server was pulled from `a0d1019` to
`1b5235d`; of the files that service loads only `spike_fade_sandbox.py` changed (the two TVB-60 fixes).
Back in five seconds: same model, same attempt 1 at $9,926.98 and $9,843.33, 18 trades each kept, same
end date. Lines on 34 coins at the next two bars.

**4. Sandbox 8 and 9 started (01:40:00 UTC, 20:40 ET).** `check` said Ready first (both accounts active
and empty, 34 of 34 coins with a line and a book). Both arms at attempt 1, $10,000.00; they end
2027-01-20 20:40 ET.

**5. The deliberate stop and start (02:51 UTC), nothing open.** Two seconds; both accounts printed
`flat, confirmed by MFP`; the unit ended `inactive`, not `failed`. Started again a minute later: same
account, attempt and end date. Lines on 34 coins at the next bar on all four accounts.

**6. Watched to 06:04 UTC.** Lines on 34 coins at every quarter hour, both services active, 0 restarts.
No drop alert and no trade. The wick-fill week had about ten drop moments in five days, so a quiet four
and a half hours is ordinary.

### Context for next session

- **Running. Do not stop or restart either without the owner's word in that session:**
  `spike-fade-model-arm` (Sandbox 6, 7; ends 2027-01-17 18:01 ET) and `spike-fade-drop-arm` (Sandbox 8, 9;
  ends 2027-01-20 20:40 ET). Sandbox 2, 3, 4 and 5 are ended and flat. Never touch "API Sandbox 1".
- **MFP dropped every connection on the key at 02:13 to 02:18 UTC.** All four accounts and both price
  feeds came back on their own, each with a fresh snapshot (0 orders, 0 positions). Nothing was open. A
  drop alert in those minutes would not have been bought: that is the approved rule.
- **A start of the drops-only service needs just under seven minutes for its bars** while the model
  service runs beside it (they share 30 bar requests a minute). Start it seven to eight minutes before a
  quarter hour, not five.
- **The drops-only service has a limit of 3 starts an hour.** Two were used at the rollout.
- **`check` finds the key file through HOME:** run it as the service's user with HOME set to that user's
  home directory.
- **A clean remote stop of a PC program** is a real Ctrl-C sent to its console by a second process. A
  forced end runs no close and leaves orders and positions behind.
- The first trade is read from `uv run python -m analysis.momentum.spike_fade_drop_arm_report` on the
  server's logs, or from the arm logs. Reading the server needs the owner's word again.

### Files created/modified

- `analysis/momentum/spike_fade_sandbox_report.py` (the dollar total), `tests/test_spike_fade_sandbox_report.py` (new, 2 tests)
- `analysis/momentum/SPIKE_FADE_RECEIPT.md` (section "The wick-fill week and the three arms, ended early";
  a dated correction under the TVB-51 line)
- `analysis/momentum/results/tvb49_sandbox_fills.md`, `spike_fade_arms_pairs.md`, `spike_fade_arms_pairs.json` (report output)
- `docs/ARM_LEDGER.md` (TVB-49 close-out; the drops-only card marked running), `docs/STRATEGY_CARD.md` (row 13)
- `deploy/SPIKE_FADE_RESTART_NOTES.md` (section 1 table, section 2.2 load time, new section 6)
- `.gitignore` (the rebuilt fills file)
- `docs/HANDOFF.md`, `docs/session_archive/HANDOFF_TVB44-TVB51.md` (new), `.session_startup_prompt.md`,
  `docs/reviews/REVIEW_REQUEST.md`
- On the server, not in this repo: the working tree pulled to `1b5235d`; the drops-only unit file
  installed and enabled; a new data folder for the drops-only logs.

### Open

- [ ] **Day-one test, second half:** a first buy on Sandbox 8 or 9 with its sell about ten minutes later,
      booked. Not seen by 06:04 UTC (no drop alert). Read it from the report at the next session's start.
- [x] **Update the private strategy page** (owner's request, three times now; the next session): the
      drops-only strategy, TVB-55 to TVB-61, packet section 13's drawdowns in place of the first switch's
      6.1%, the 2026-08-22 morning. Confirm with the owner that this page is the document meant.
      Closed in TVB-62 (2026-12-24): the owner confirmed the page and it was redone.
- [ ] 2027-01-17 18:01 ET: the model arms end. `spike_fade_model_arm_report --write` on the logs, then
      receipt, ledger, card.
- [ ] 2027-01-20 20:40 ET: the drops-only arms end. `spike_fade_drop_arm_report`, then the same close-out.
- [ ] Readable without a new arm: "the model, drops only" from the Sandbox 6 and 7 logs.
- [ ] From the close-out, not done: a report test on a slice of the real logs (the new test uses round
      numbers); the TVB-51 exit replay re-run on the full five days of logs.
- [ ] Carried from TVB-60, not built: Codex's fuller split of the report; a lock against two copies on one
      folder; the ten seconds after MFP's "reconnect" notice.
- [ ] Carried from the archived TVB-49 to TVB-51 entries, unchanged: unfilled touches valued from
      Binance's daily archive; whether the account stream's resume works (drops still come back as fresh
      snapshots, seen again this session); strategy design on the wick result, agreed with the owner first;
      whether MFP's per-coin cap is shared across sandbox accounts; the account-replay scratch scripts are
      not in the repo; the model's rebuild is by hand; the owner's check of MFP's Trading Rules on
      "cross-account coordination" before challenge accounts; the live steps are the owner's to start; the
      note for the mfp-api skill.
- [ ] Carried, do not resume without the owner's word: the TVB-47 list; a recorder on the relay server;
      MFP "prestige" accounts. The open items of TVB-44 to TVB-47 are in
      `docs/session_archive/HANDOFF_TVB44-TVB51.md`, unchanged.
- [x] `docs/HANDOFF.md` was past 1,500 lines. Closed at this close on the owner's word: TVB-44 to TVB-51
      archived, with the items this session closed ticked in place first.

### External Review (for Codex / cloud review agents)

> For Codex / other external review agents: review THIS session's work (range
> below) and write a verbatim assessment to docs/reviews/tvb61-codex-audit.md.
> See docs/EXTERNAL_REVIEW_PROTOCOL.md.

- Review status: N/A (not requested. The session changed one report's arithmetic, with two tests, and
  documents; the owner's decision of 2026-12-23 keeps a second pass on the trading program for the step
  that risks money or for something on the sandbox nobody can explain)
- Commits to review: `857e8f2..791b37b` on `main` (1b5235d, 234e860, 82e1d3b and the close-out commit
  791b37b; one small commit after it only pins this range)
- Scope / what changed: the wick-fill report's dollar total; the close-out of four sandbox arms; the
  rollout record; the handoff archive
- Focus areas (if ever reviewed): `_trade` and `summary` in `spike_fade_sandbox_report.py`; whether the
  receipt's close-out sentences are carried by the two report files
- Reviewed by: none
- Findings: none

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
- [x] The rollout, restart notes section 4. The owner says each again in that session: ending the two PC
      programs, connecting to the server, the restart of Sandbox 6 and 7, the start of 8 and 9.
      Closed in TVB-61 (2026-12-23): done step by step on the owner's word; restart notes section 6.
- [ ] After the start: update the document that explains the strategies (the owner repeated this at the
      close; taken to mean the private strategy page): the drops-only strategy, TVB-55 to TVB-60, packet
      section 13's drawdowns, the 2026-08-22 morning.
- [x] 2026-12-25 22:45 ET: the wick-fill week and its market twin end, if not ended before. Close-out:
      both reports with `--write`, receipt, ledger.
      Closed in TVB-61: both were ended early on 2026-12-23 and closed out (receipt, ledger, card).
- [ ] Not built: Codex's fuller split of the report (admitted, sent, filled, settled, by trade across
      restarts); a lock against two copies on one folder; the ten seconds after MFP's "reconnect" notice
      (needs a third edit to the shared file).
- [x] **This file is past 1,500 lines.** Ask the owner before archiving older entries.
      Closed in TVB-61 on the owner's word: TVB-44 to TVB-51 archived to `docs/session_archive/HANDOFF_TVB44-TVB51.md`.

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
- [x] Start Sandbox 8 and 9 (restart notes, section 4). The owner says each again in that session: ending the two PC
      programs, connecting to the server, the start.
      Closed in TVB-61 (2026-12-23): started 20:40 ET; restart notes section 6.
- [ ] After the start: redo the strategy page with the new strategy, TVB-55 to TVB-59 and the corrected drawdowns.
- [x] If the PC programs are ended early or run to 2026-12-25 22:45 ET: their reports, receipt and ledger.
      Closed in TVB-61: ended early on 2026-12-23; reports, receipt, ledger and card done.
- [x] Should buying wait after an outage until the switch has seen ten minutes? Ruled 2026-12-23: no wait.
- [x] This file is close to 1,500 lines: the next session asks the owner before archiving older entries.
      Closed in TVB-61 on the owner's word: TVB-44 to TVB-51 archived.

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
(Added 2026-12-27: TVB-52 now has its entry, at the bottom of this file. TVB-53 to TVB-56 and TVB-58
are recorded in the TVB-59 entry.)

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

- [x] The last review of the TVB-59 program before it starts (owner, 2026-12-23).
      Closed in TVB-60: `docs/reviews/tvb60-claude-review.md`.
- [x] A Codex review before deployment: the owner said "possibly"; not requested yet. (Requested by the
      owner at the TVB-59 close, 2026-12-23.)
- [x] `tests/test_spike_fade_drop_arm.py::test_every_alert_is_read_whatever_happened_to_it` failed
      at this close (the other terminal's work in progress). Passing minutes later, fixed by the
      TVB-59 terminal: full suite 755 passed, 3 skipped, that file included (still uncommitted).
- [x] Before any start: ending the two programs on the owner's computer (Sandbox 2, and 3 to 5) to
      free price connections, and the owner's word to connect to the server. Not verified by this
      session whether either has happened.
      Closed in TVB-61: both ended on the owner's word, and the word for the server was given.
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

## Session TVB-52: the scanner's spike alert replayed on the xyz perps by time of day, and a brief written for the scanner and app workspaces (COMPLETE; entry written late, 2026-12-27)

**Date:** 2026-12-20 to 2026-12-21. This entry was written on 2026-12-27: the work was committed and
pushed at the time (cc75fb2, d9438af) but the session was never closed. It sits here, below the newer
entries, because it is the oldest session in this file.
**Status:** COMPLETE. A measurement and a handover document. This session changed nothing in the
scanner, the apps or the sandbox programs and made no deploy. Suite at the time 688 passed, 3 skipped;
ruff clean; secret scan clean before both pushes.

### The owner's asks and rulings, in his terms

- Review how the spike alerts go out, whether the burst-vs-grind idea and the Sharp Move Detector
  v5.1 went into them, and how to improve them. The worry: at the big hours (the New York open, the
  04:00 premarket open, the UTC reset) alerts can overwhelm anyone who uses them.
- "yes run the replay on the xyz perps".
- Asked which setting suits him at the open (about 25, 11 or 3 alerts in the 09:30 New York half hour
  across the xyz list): "I would say about 11". On the measured dial that is the middle setting
  (m = 2).
- "i plan on maybe introducing user cooldowns or some parameters within the app itself so that users
  can tweak the amount of alerts they wish to receive."

### What was accomplished

- **The review.** Neither the burst-vs-grind yardstick nor the Sharp Move Detector is in the live
  alerts. The live trigger is the scanner's own rule: the price is away from the last closed
  15-minute close by at least the larger of 0.75% and three times the recent 15-minute range. One
  setting for every symbol and every hour, no cooldown, no grouping.
- **The replay** (`analysis/momentum/spike_xyz_clock.py`): that rule on all 133 live xyz perps,
  2026-10-30 to 2026-12-21, trade prices from Hyperliquid's public feed. Counts only: it says how
  often alerts fire, not which are worth trading.

| Per day, whole xyz list | Weekday | Saturday | Sunday | 09:30 half hour |
|---|---|---|---|---|
| The rule as it runs | 326 alerts | 80 | 247 | 95 (29% of the day) |
| Time-of-day floor, the owner's setting | 187 alerts | 78 | 151 | 11 |
| That floor with cooldown and grouping | 135 pushes | n/a | 102 | 6 |
| Cooldown and grouping alone | 171 pushes | n/a | 133 | 16 |

- **The time-of-day floor:** the line also has to clear a multiple of what that half hour of the New
  York day normally moves (median of the last 10 like days). At the owner's setting NVDA's line at
  the open of 2026-12-11 goes from 1.74% to 3.64%.
- **By kind of symbol:** a US stock alerts about 2.3 times a weekday. Currencies never alert on a
  weekday (0.75% is 21 times their normal range). On the weekend the flat 0.75% sets the line on
  about three quarters of US-stock bars. A floor sized to each symbol's own large bars fixes both
  ends, but the venue keeps only 52 days of 15-minute bars to build it from.
- **The cost, in hindsight** (strictest setting, all pieces on): of 236 weekday alerts a day that go
  quiet, 69 were on bars that went on to move 2% or more, 31 on 3% or more, 9 on 5% or more.
- **Pace** (3.6 days of 1-minute bars, 748 alerts): weekend alerts were as fast as weekday ones,
  which is not what the scanner's notes say. Trade prices against the mid cannot settle it. No pace
  gate is supported.
- **The brief:** `docs/design/SPIKE_ALERT_CLOCK_BRIEF_2026-12-20.md`. The exact rules as replayed,
  check values on real NVDA bars, a build order, and every line labelled measured, owner's ruling,
  proposed or open.

### Context for next session

- **What the scanner workspace has built from the brief** (read from its handoff on 2026-12-27, not
  built or checked by this repo): a log of every alert, grouping of broad moves into one push, a
  cooldown per phone, and alert settings carried on a phone's registration. Deployed there
  2026-12-24. **Not built: the time-of-day floor and the per-symbol floor.** The three sensitivity
  choices are stored and do nothing yet.
- The three presets (more, standard, fewer) are my proposal. Only the middle one is the owner's pick.
- The scanner now logs every alert it fires. Once that log holds a few weeks, it is a better source
  than this replay for any re-measure.
- The sandbox programs in this repo carry their own copy of the spike rule. A change to the scanner's
  rule does not reach them; after it, a phone alert and a program's trigger are no longer the same
  line.
- Re-run: brief section 2 (a bar download with `spike_fade_fetch --dex xyz`, then
  `spike_xyz_clock --write`). The downloaded bars are ignored by git.

### Files created/modified

- `analysis/momentum/spike_xyz_clock.py` (new), `analysis/momentum/xyz_classes.json` (new)
- `analysis/momentum/spike_fade_fetch.py` (takes a HIP-3 dex, an interval list, live symbols only)
- `analysis/momentum/results/tvb52_spike_xyz_clock.md` and `.json` (new, the receipt)
- `tests/test_spike_xyz_clock.py` (new, 8 tests), `tests/golden/tvb52_xyz_nvda_15m.txt` (new, real bars)
- `docs/design/SPIKE_ALERT_CLOCK_BRIEF_2026-12-20.md` (new)

### Open

- [ ] The time-of-day floor at the owner's setting is not built in the scanner (its work, not this
      repo's).
- [ ] The per-symbol floor needs the owner's answer on its history: the scanner collects a year of
      15-minute bars itself, or daily bars are used (not measured).
- [ ] Owner's answers still open in the brief: an early second alert inside the cooldown when the
      move grows (5a), the multiple of the per-symbol floor (6b), the same floor for the crypto
      favourites list or xyz first (9a), exchange holidays (8a).
- [ ] The replay is 52 days of one period, on trade prices; the scanner fires on the mid.
- [ ] Whether weekend alerts are slower than weekday ones: not settled.

### External Review (for Codex / cloud review agents)

- Review status: RETURNED. This session's commits were inside the range of the TVB-59 request, and
  `docs/reviews/tvb59-codex-audit.md` covers them in one line: the replay re-run matched the receipt,
  the pace section included, and the rolling baselines use only earlier bars. No finding against it.
- Commits to review: `e0aa79b..d9438af` on `main` (e0aa79b is the TVB-51 close-out).
- Scope / what changed: a count study of the scanner's spike rule on xyz perps and a design brief.
- Focus areas: that every baseline (recent range, half-hour norm, per-symbol floor) reads only bars
  before the one it judges; the New York clock across the daylight-saving change of 2026-11-01.
- Reviewed by: Codex, in the TVB-59 audit, together with TVB-53 to TVB-59.
- Findings: none against this session.

---
