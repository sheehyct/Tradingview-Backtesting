# Spike fade programs: what a stop, a restart and the rollout do

Written 2026-12-23 at the close of TVB-59, from the code (file and line given) and one read of the server
that day. Simulated money only (MyFundedPerps sandbox, one key for everything). **Nothing here had been
done when this was written; the rollout was done in TVB-61 and is recorded in section 6.** For the reviewers (Codex, then Claude) and for the owner, who asked to understand every
consequence of a restart before one happens.

**Updated the same day in TVB-60**, after the Codex review (`docs/reviews/tvb59-codex-audit.md`), the
owner's three rulings on it (review packet section 2) and the Claude review
(`docs/reviews/tvb60-claude-review.md`). What changed here: section 2.2 (the new program was changed),
section 2.4 (the read counts, recounted from the code and MFP's documents), section 3 (decided: fixed, and a
second gap with it), section 4 (the order of the rollout) and section 5 (answered). Line numbers below
that name `drop_arm` were dropped: the file was largely rewritten, so its functions are named instead.

Short names: `sandbox` = `spike_fade_sandbox.py`, `arms` = `spike_fade_arms.py`, `model_arm` =
`spike_fade_model_arm.py`, `drop_arm` = `spike_fade_drop_arm.py`, all in `analysis/momentum/`.
The new program's classes are built on the first three files, so a change to any of them reaches it too.

## 1. What exists

| Program | Accounts | Where | State on 2026-12-23 | Ends (ET) |
|---|---|---|---|---|
| Wick fills (TVB-49) | Sandbox 2 | owner's PC, a terminal tab | ENDED 2026-12-23 23:52 UTC (TVB-61, section 6) | was 2026-12-25 22:45 |
| Far line and market twin (TVB-50) | Sandbox 3, 4, 5 | owner's PC, a terminal tab | ENDED 2026-12-23 23:54 UTC (TVB-61, section 6) | was 3 and 4: 2027-01-02 10:21; 5: 2026-12-25 22:45 |
| Model arms (TVB-51), `spike-fade-model-arm.service` | Sandbox 6, 7 | server | running; restarted once, 2026-12-24 00:40 UTC, with no trade open, onto the TVB-60 code (section 6) | 2027-01-17 18:01 |
| Drops only (TVB-59), `spike-fade-drop-arm.service` | Sandbox 8, 9 | server | running since 2026-12-24 01:40 UTC (section 6) | 2027-01-20 20:40 |

The server runs the code of commit `a0d1019`. The twelve files its program loads or is installed from are
unchanged between that commit and `bd7446e`. **TVB-60 changed one of them, `sandbox`** (the two edits of
section 3). A pull still changes nothing for the running process, which keeps the code it loaded; the next
restart of the model service loads the changed file. The same holds for the two PC programs: either one, if
restarted before the rollout, runs the changed file.

**Since the rollout (TVB-61, section 6) the server holds commit `1b5235d` and both services run it.** The
paragraph above is kept as written: it describes the day before.

## 2. What a stop or restart does

### 2.1 The running service, Sandbox 6 and 7

- **A clean stop closes open trades early.** `systemctl stop` or `restart` and a server reboot arrive as
  Ctrl-C (`model_arm:804`); the program then closes each open trade with one order at a fresh quote, sent again
  only if MyFundedPerps is busy or silent (`sandbox`, `flatten`). A trade cut short this way is not a
  ten-minute trade. It does not read the account again afterwards: nothing in its output says "flat".
- **That trade's booked result is an estimate.** The closing step does not write the result to the state
  file. After the restart the program finds a trade in its book that the account no longer has, waits 60
  seconds for a closing fill, then books it at the price of that moment and marks it `estimated`
  (`model_arm:487`). The longer the service was down, the further that can be from the real sale.
- **If a close is refused during the stop**, the position stays open with no timer until the program runs
  again. It is then closed at once if its ten minutes have passed.
- **Kept across a restart:** the $10,000 account, attempt count, open trades, fills already counted
  (`state.json`), the start date (`run.json`: a restart does not lengthen the 28 days).
- **Lost:** alerts while it is down, and the rest of the current 15-minute bar. Lines are only set at a bar's
  open (`arms:506`), so it trades again from the next quarter hour. That same rule means a restart cannot buy a
  coin twice in one bar.
- **The model's inputs:** the count of other coins' alerts is rebuilt from the log, minus the ones missed while
  down. The prior day, week and month levels take about three and a half minutes to load. An alert before that is
  rated with those inputs unknown.
- **If MyFundedPerps has ended one of the two sandbox accounts, a restart starts neither** (`arms:558`). Both were
  far from that: down $80 and $171 of a real $100,000 each.
- **Read again from disk at a start:** the code and the model file. A model refitted on the server would change
  the strategy without a word. Do not run the `fit` command there.
- **A crash** (not a stop) restarts it after 5 minutes, at most 4 starts an hour. After that it stays down
  until someone starts it. A power cut or a forced kill closes nothing.

**With no trade open, a restart costs at most the rest of one bar, and nothing else.** Restart only when both
state files show nothing held, about 5 minutes before a quarter hour. Read the state again right before.

### 2.2 The new program, Sandbox 8 and 9

As changed in TVB-60. Every line here has a test in `tests/test_spike_fade_drop_arm.py`.

- **A clean stop** has two steps (`flatten_all`). First it closes what its state file lists, on both
  accounts at once, trying again for up to a minute (`stop_arm`). Then it takes a last look at both accounts
  (`last_look`): it reads the working orders, asks MyFundedPerps to cancel its own and reads them again;
  reads the positions, closes the ones its own buys opened (up to 20 seconds more) and reads them again.
  A position that is in the state file is sold at once. For one that is not, it reads the account's fills
  (15 seconds at most) to see whether its own buy opened it; if MyFundedPerps will not say, the position is
  named, left alone, and the stop is not a clean one.
  For each account it prints `flat, confirmed by MFP`, or says in capitals what is not (`STILL OPEN`,
  `STILL WORKING`, `COULD NOT READ`). If either account is not confirmed flat the process ends with an
  error, so after `systemctl stop` the unit shows `failed` and not `inactive`. That is the signal to look.
  The whole stop takes seconds when all is well and about two and a half minutes at most (a minute of
  closes, then a look that is cut off after a minute and then says `COULD NOT CHECK`); the service allows three.
- A close made by the stop is booked from MyFundedPerps' own answer and saved: not an estimate.
- **Kept across a restart:** the $10,000 account, open trades with their position ids and the account each
  was bought in, waiting ten-minute readings, and the end of the loss switch's pause. A stop does not reset
  the switch. A trade that was due while the program was down is sold at once at the start. If the account
  had failed, its trades are saved as due at that moment, so a crash in that second leaves nothing waiting.
- **A buy whose fate was unknown at the stop** (sent, no answer) is not in the state file. If it filled,
  the start's first snapshot shows its position; after ten seconds the program reads the account's fills,
  takes the trade into its book and counts its ten minutes from that fill. A position that none of its buys
  opened stops that arm: it does not trade around a stranger's position.
- **Lost, and this one matters: alerts that fire while it is down are never read.** If a crash begins during
  an outage, the switch does not know about those alerts. It can still turn on from an alert seen before the
  outage (its reading counts if it is at most 5 minutes late; after that it is logged as no reading).
  Otherwise it needs a new alert after the restart, plus ten minutes. **Ruled by the owner on 2026-12-23: no
  wait after a restart.** The start line says how many minutes the program was away, and nothing else changes.
- **It does not buy while its account stream is down** (the connection dropped, a new stream whose snapshot
  has not arrived, or MyFundedPerps reporting its own feed behind). Sells keep running the whole time. An
  alert in that time is logged as not traded, "account stream down", and is still read for the switch.
- It trades again from the next quarter hour. Its bar history takes a little over three minutes to load
  alone, and just under seven with the model service running beside it (seen at the rollout, section 6).
- **If MyFundedPerps has ended one of the two accounts, a restart starts neither.**
- A crash restarts it after 5 minutes, at most 3 starts an hour. A crash also runs the two closing steps
  above on its way out, unless the process was killed outright (power cut, `kill -9`, the 180 seconds running out).
- **`check` is read-only** (TVB-60): it loads no state, writes no file, sends nothing but reads, and takes
  nothing from the account stream but the first snapshot. It ends with an error unless both accounts
  answered, are active and empty, and all 34 coins have a line and a book. It still needs 2 free price
  connections.

### 2.3 The two programs on the owner's PC

- **Ctrl-C in their own tab** cancels resting orders and closes open trades. Never end them by force.
- **Both tabs belong to the same Claude app window's process** (seen 2026-12-23). Closing that app, a PC
  reboot or a power cut most likely ends them without the closing step. Resting orders then run out by
  themselves at the end of the 15-minute bar (`sandbox:169`); a position already open stays open until the
  program's `flatten` command is run.
- **Ending them early loses data:** two days of wick fills (Sandbox 2 and its twin, 5) and ten days of the
  far line (3 and 4). The logs so far stay on the PC.
- **They cannot run beside the new program:** the key allows 5 price connections. Today 4 are in use. After the
  rollout 4 are again in use (2 and 2).
- Starting Sandbox 2 again counts 7 new days unless `--days` is given. The other program keeps its end dates.
- Either one, restarted after a pull of the TVB-60 code, runs the two edits of section 3. They change
  nothing for a program that has not had a failed account and whose price feed is up.

### 2.4 Shared by everything on the one key

| Limit | Use after the rollout | What to watch |
|---|---|---|
| 5 price connections | 4 | every `check` and `watch` needs 2: never while both services run. After a network drop, reconnects can be refused for about a minute, for both programs |
| 60 counted reads an hour, 30 a minute | none in normal running; 8 for each start-and-stop of either service when it is flat | both services at their restart limits, flat each time: 56 of 60. See below |
| 30 bar-history requests a minute | 30 while both load after a reboot | exactly at the limit; refused ones are asked again |
| 8 account sockets | 4 | 8 for a moment after a network drop |

**The read count, recounted in TVB-60.** MyFundedPerps' page on limits says the market list
(`GET /v1/markets`) is outside the key's read budget and uses only the per-address one, and that orders,
closes and cancels are not counted. One market's quote is counted. The budget belongs to the user, not to
one key: trade-terminal and the MFP connector in Claude spend from the same 60.

| Step | Counted reads |
|---|---|
| A start of either service | 2 (the account list, once an account) |
| A stop of the new service, both accounts flat | 6 (account list, working orders, positions, an account) |
| ...with something still open or working on an account | up to 6 more (orders again, positions again, and the fills if a position is not in the state file; an account) |
| A stop of the model service, flat | 6; plus 1 for each position it closes (the quote) and 1 for the fills |
| The new program while running | none, unless the account stream fails it: then at most about 5 position reads an hour an account |

So 56 is the flat case: 3 starts-and-stops of the new service (24) and 4 of the model service (32). **It
leaves 4.** A crash loop with trades open on both, or the connector used in the same hour, goes over. Over
the limit MyFundedPerps answers reads with "busy" and a wait that grows from 1 to 5 to 15 minutes; orders
and closes still go through. A stop in that state closes its trades from the state file (no reads needed)
and then says `COULD NOT READ`, which is correct: it could not confirm. The Codex review counted 84 for this
hour by counting the market list; by MyFundedPerps' own page that read is not counted. This was checked
against the page, not against a live count.

**No `check` of the older programs is read-only.** The model service's `check` and the PC programs' build
the trading program itself with its real state folder: one run beside the live service can take a position
into its book, start a sell and overwrite the state file. Only the new program's `check` is safe to run
(and only with 2 price connections free).

A connection closed with code 4029 (too many) ends that whole program, not one account. Its service starts it
again after 5 minutes.

## 3. The two gaps in the program on Sandbox 6 and 7: fixed in the code, not yet on the server

**Ruled by the owner on 2026-12-23: fix both with the rollout** (two small edits to the shared file, then a
restart of the model service at a flat moment as the first step on the server). The edits are made and
tested. **The server still runs the old code until that restart**, so until then both gaps are live there.

**Gap 1, in trader terms:** if one of these $10,000 accounts fails, the next trade on a coin that was open at
that moment gets no ten-minute sell. It stays open, and holds one of the three slots, until the new account
also hits its floor or the service is restarted.

**Mechanism:** `fail_attempt` stores its own closing task under the coin (`model_arm:531`) and nothing removed
it when it was done. The next fill found an entry there and started no timer.
**Fix:** `sandbox`, `on_entry_fill`: a new trade always gets its own timed close.
**Proof:** `test_the_first_trade_after_a_failed_account_gets_its_timed_close` in
`tests/test_spike_fade_model_arm.py`. It was marked as a known failure; the mark is gone and it passes.

**Gap 2, found by the Codex review:** a trade that is due while the price feed has not yet sent that coin's
first book (the seconds after a restart) was given up after four seconds and left open "to close by hand".
**Mechanism:** each second without a price counted as one of the close's four tries.
**Fix:** `sandbox`, `close_now`: a second without a price is waited out and is not a try; it says so after
5 seconds and then once a minute, and stops waiting when the program stops.
**Proof:** `test_a_trade_due_with_no_price_yet_waits_for_one_and_is_not_given_up`, same file. It failed
before the edit.

**When gap 1 can happen:** only after a failed account, and neither had failed by 2026-12-23 ($9,926.98 and
$9,843.33). Size comes from the room above $9,500, so with three full trades open a failure takes an average
move of about 17% against them at 2 x the room (Sandbox 6) and 8% at 4 x (Sandbox 7). That means a crash,
which is also when the next alerts come quickly and a missing sell is worst.

**What the two edits change for the other programs on that file** (the two on the PC, and the new one):
nothing unless an account has failed or a close is due with no price. The new program replaces both
functions with its own and does not run either edit.

Still in that program and not changed: a close is given up after 4 real tries (all 163 closes in the logs of
all the sandbox programs were accepted at the first); an alert in the first minutes after 00:00 UTC is rated
with the prior-day level unknown; its stop does not read the account again to confirm it is flat; and it
keeps a slot by the clock alone when the account stream is silent (the fault the Codex review found in the
new program, which the new program no longer has). From the check against MyFundedPerps' documents, also
still there and fixed only in the new program: a buy answered 409 (that order id was used before, so an
order may exist) is taken as refused; a position's late "closed" event is applied without comparing the
position's id; and it does not use the buy's own "filled" answer, so a trade exists for it only once the
account stream shows the fill. The comment at `model_arm:450` ("a fill's id is its order's") is wrong for
a partial fill; the key built there does not depend on it.

## 4. Rollout order, if the owner says go

Each of the three is the owner's to say again in that session: ending the PC programs, connecting to the
server, starting the new service. The reviews are folded (TVB-60); the tests and the crash-day replays were
rerun on the final code (receipt, section TVB-60).

1. PC: Ctrl-C the Sandbox 2 tab, wait a minute, Ctrl-C the Sandbox 3 to 5 tab. Look at the four accounts on
   the MyFundedPerps website (not through the connector: its reads count): no orders, no positions. Write
   their reports (`spike_fade_sandbox_report`, `spike_fade_arms_report`). Wait 75 seconds for the
   connections to clear. Counted reads: 12 if all four are flat.
2. Server, read only: service healthy, nothing held, working tree clean, commit `a0d1019`.
3. Pull as user mfp. `uv sync` is not needed: the locked packages did not change. pytest is not installed there,
   so the tests run on the PC.
4. **Restart the model service at a flat moment** (both state files show nothing held, about 5 minutes before
   a quarter hour; read the state again right before). This is what puts section 3's two fixes on the
   server. Confirm the same balances, attempt and end date in its start lines. **Then watch one full quarter
   hour**: lines on 34 coins at the bar's open, no refused connections. Counted reads: 8.
5. `check` of the new program: reads only, about three and a half minutes, needs 2 free price connections. It
   ends with `Ready` only if both accounts are active with nothing open and all 34 coins have a line and a
   book; anything else is listed under `NOT READY TO START`. Counted reads: 2.
6. Install the service file, enable and start it about 5 minutes before a quarter hour. Counted reads: 2.
7. Watch the first hour: both accounts ready, lines on 34 coins at the bar's open, no refused connections, the
   model service still active, and the first trade bought, sold after ten minutes and booked.

The whole rollout spends 24 counted reads if nothing is open anywhere: inside the 60 for the hour even if
done at once, and never more than 12 in a minute.

**To undo it:** `systemctl disable --now spike-fade-drop-arm`. That closes its trades and leaves Sandbox 6 and 7
alone. Read its last lines: each account must say `flat, confirmed by MFP`. Its logs and state stay; a later
start carries on with the same 28 days. To take the two shared-file edits back off the server as well:
check out `a0d1019` there and restart the model service at a flat moment.

## 5. The questions put to the reviewers, and what came back

Asked at the close of TVB-59. Codex answered all five (`docs/reviews/tvb59-codex-audit.md`, part B); the
Claude review (`docs/reviews/tvb60-claude-review.md`) checked each answer against the code.

1. *Is anything in section 2 wrong, or missing?* Yes, both. Wrong: "one bar at most" for a restart holds
   only with every feed healthy; the read count's reason (the number itself stands, see 2.4); `check` was
   not read-only. Missing: a stop that did not confirm the account flat, a failed account not saved as
   closing, a buy with no sell when the account stream was silent. All are changed in the new program and
   written into 2.2. For the model service the same stop behaviour remains (section 3, last paragraph).
2. *Does the one-line fix cover every way a finished task can stay in `closers`?* Yes for the case found;
   and the review found the second gap, fixed with it. The fix cannot cancel a close under way: it replaces
   the entry only when a NEW trade fills on that coin, and a new trade cannot fill while the old one is
   still held.
3. *Does an alert missed during an outage need a rule?* The owner ruled no (2026-12-23): buying resumes at
   the next quarter hour and the start line says how long the program was away.
4. *Can the new service harm the running one through the shared key?* Through the read budget in a crash
   loop (2.4), through the 5 price connections (unchanged), and by anyone running an older program's `check`
   beside it (2.4). No other way was found.
5. *Does every line of the packet's section 2 match what the program does?* It did not: the floor ignored
   fees and was not checked at a close, the switch could judge an alert before a reading that was already
   due, and the broken-program stop was one cent late. All three match now, each with its test; the Claude
   review lists the lines one by one.

## 6. The rollout as done (TVB-61; evening of 2026-12-23 ET, times below in UTC)

Every step was done on the owner's word in that session. Simulated money only.

| UTC | Step | What was seen |
|---|---|---|
| 12-23 23:52:48 | Ctrl-C to the Sandbox 2 program | ended in about 18 s; 20 cancels, every one accepted |
| 12-23 23:54:13 | Ctrl-C to the Sandbox 3, 4, 5 program | ended in about 21 s; 20 cancels on the far-line limit account, none needed on the other two |
| 12-23 about 23:56 | The four accounts read | no order and no position on any of the four |
| 12-24 00:37 | Server, read only | model service up since 12-20 23:01, 0 restarts, nothing held, commit `a0d1019`, tree clean |
| 00:39 | Pull | `a0d1019` to `1b5235d`; of the files the model service loads, only `sandbox` changed |
| 00:40:01 | Model service restarted with nothing held | back at 00:40:06; same model, attempt 1 at $9,926.98 and $9,843.33, 18 trades each kept, same end date; lines on 34 coins at 00:45 and 01:00 |
| 01:01 to 01:05 | `check` of the new program | `Ready`: both accounts active and empty, 34 of 34 coins with a line and a book; it wrote nothing |
| 01:40:00 | New service installed, enabled and started | both arms at attempt 1, $10,000.00, end 2027-01-21 01:40 UTC |
| 01:40 to 02:43 | First hour | lines on 34 coins at the 01:45, 02:00, 02:15 and 02:30 bars on both arms; no drop alert, so no trade |
| 02:13 to 02:18 | MyFundedPerps dropped the connections | the account streams of all four accounts (02:13:28 to 02:14:16) and the price connections of both programs (02:18:05) came back on their own; each account's new snapshot showed 0 orders and 0 positions; no restart of either service |
| 02:51:30 | Deliberate stop of the new service, nothing open | took 2 s; both accounts printed `flat, confirmed by MFP`; unit `inactive`, result `success` |
| 02:52:30 | Started again | same attempt, same $10,000.00, same end date, same `run.json`; start line "last wrote 1.0 minutes ago"; daily bars back at 02:59:32; lines on 34 coins at the 03:00 bar on both arms |

The model service was not touched by the new service's start, stop or second start: same process from
00:40:06 on, 0 restarts, lines on 34 coins at every bar looked at (01:45 to 03:00).

**What differed from section 4:**

- Step 1. The owner was away from the PC, so the Ctrl-C was sent by a second process: it attached to the
  program's console, sent the console's own Ctrl-C event and detached. The program cannot tell that from
  the key, and ran the same cancel-and-close. A forced end (`taskkill`, `Stop-Process`) was not used: it
  runs no close. The four accounts were then read through the connector and not on the website: 9
  counted reads, inside the hour's 60.
- Step 5. `check` finds the key file through HOME. Run it as the service's user with HOME set to that
  user's home directory; under another HOME it looks for the key in the wrong place.
- Step 6. The first start loaded its fifteen-minute bars in under five minutes and its daily bars in
  just under seven (01:46:52), because both programs share the 30 bar requests a minute. The second
  start was therefore made seven and a half minutes before the quarter hour, not five.
- Step 7 is **not complete**. The first hour had no drop alert, so no trade was bought, sold after ten
  minutes and booked. A second watch, 03:00 to 06:04 UTC, saw the same: lines on 34 coins at all 13 bars on
  both arms, both services active with 0 restarts, no connection drop, no drop alert, no trade. That part of the day-one test is still open; read it from the first report that
  has a trade (`uv run python -m analysis.momentum.spike_fade_drop_arm_report`).

**Read again at 16:54 UTC on 2026-12-24 (TVB-62, on the owner's word, read only).** Step 7 is still not
complete: no drop alert in the first 15 hours, no trade, both accounts at $10,000.00. Lines at all 61 quarter
hours since the start, both services active with 0 restarts. The Sandbox 6 and 7 program logged 29 alerts
that day on the same 34 coins and every one was a jump, so no drop was missed. Since their restart those two
accounts took three trades, all shorts, each closed ten minutes after its fill.

**Seen once and worth knowing:** the 02:13 to 02:18 drop was MyFundedPerps' side, on every connection of the
key at once. With nothing open it cost nothing. A drop alert in those minutes would not have been bought
(section 2.2: no buy while the account stream is down, and an alert while the price connection is down is
never read). The 02:15 lines were set 10 seconds after the bar opened and the 02:30 lines 5 seconds after,
against under 1 second at the other bars.

**Starts used:** the new service has been started twice inside one hour (01:40 and 02:52). Its limit is 3
starts an hour (section 2.2).
