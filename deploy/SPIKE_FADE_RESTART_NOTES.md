# Spike fade programs: what a stop, a restart and the rollout do

Written 2026-12-23 at the close of TVB-59, from the code (file and line given) and one read of the server
that day. Simulated money only (MyFundedPerps sandbox, one key for everything). **Nothing here has been
done yet.** For the reviewers (Codex, then Claude) and for the owner, who asked to understand every
consequence of a restart before one happens.

Short names: `sandbox` = `spike_fade_sandbox.py`, `arms` = `spike_fade_arms.py`, `model_arm` =
`spike_fade_model_arm.py`, `drop_arm` = `spike_fade_drop_arm.py`, all in `analysis/momentum/`.
The new program's classes are built on the first three files, so a change to any of them reaches it too.

## 1. What exists

| Program | Accounts | Where | State on 2026-12-23 | Ends (ET) |
|---|---|---|---|---|
| Wick fills (TVB-49) | Sandbox 2 | owner's PC, a terminal tab | running | 2026-12-25 22:45 |
| Far line and market twin (TVB-50) | Sandbox 3, 4, 5 | owner's PC, a terminal tab | running | 3 and 4: 2027-01-02 10:21; 5: 2026-12-25 22:45 |
| Model arms (TVB-51), `spike-fade-model-arm.service` | Sandbox 6, 7 | server | running since 2026-12-20 23:01 UTC, no restart yet, no trade open at 19:04 UTC | 2027-01-17 18:01 |
| Drops only (TVB-59), `spike-fade-drop-arm.service` | Sandbox 8, 9 | nowhere | built, not installed, not started | 28 days from its first start |

The server runs the code of commit `a0d1019`. The twelve files its program loads or is installed from are
unchanged between that commit and `bd7446e`, so pulling the new code changes nothing for it, running or
restarted. **That stops being true the moment section 3's fix is made.**

## 2. What a stop or restart does

### 2.1 The running service, Sandbox 6 and 7

- **A clean stop closes open trades early.** `systemctl stop` or `restart` and a server reboot arrive as
  Ctrl-C (`model_arm:804`); the program then closes each open trade with one order at a fresh quote, sent again
  only if MyFundedPerps is busy or silent (`sandbox:918`). A trade cut short this way is not a ten-minute trade.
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

- **A clean stop** closes what its state file lists, tries again for up to a minute, then takes one last look at
  both accounts (`drop_arm`, `flatten_all`). The result comes from MyFundedPerps' answer and is saved, so it is
  not an estimate.
- **Kept across a restart:** the account, open trades and their position ids, waiting ten-minute readings, and
  the end of the loss switch's pause. A stop does not reset the switch.
- **Lost, and this one matters: alerts that fire while it is down are never read.** If a crash begins during an
  outage, the switch does not know about those alerts. It can still turn on from an alert seen before the outage
  (its reading counts if it is at most 5 minutes late; after that it is logged as no reading). Otherwise it needs
  a new alert after the restart, plus ten minutes.
- It trades again from the next quarter hour. Its bar history takes a little over three minutes to load.
- **If MyFundedPerps has ended one of the two accounts, a restart starts neither.**
- A crash restarts it after 5 minutes, at most 3 starts an hour.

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

### 2.4 Shared by everything on the one key

| Limit | Use after the rollout | What to watch |
|---|---|---|
| 5 price connections | 4 | `check` and `watch` need 2 each: never while both services run. After a network drop, reconnects can be refused for about a minute, for both programs |
| 60 reads an hour, 30 a minute | none in normal running; about 8 for each start and stop | both services at their restart limits: 56 of 60. trade-terminal and the MFP connector share it |
| 30 bar-history requests a minute | 30 while both load after a reboot | exactly at the limit; refused ones are asked again |
| 8 account sockets | 4 | 8 for a moment after a network drop |

A connection closed with code 4029 (too many) ends that whole program, not one account. Its service starts it
again after 5 minutes.

## 3. The gap in the program on Sandbox 6 and 7

**In trader terms:** if one of these $10,000 accounts fails, the next trade on a coin that was open at that
moment gets no ten-minute sell. It stays open, and holds one of the three slots, until the new account also
hits its floor or the service is restarted.

**Mechanism:** `fail_attempt` stores its own closing task under the coin (`model_arm:531`) and nothing removes
it when it is done. The next fill finds an entry there and starts no timer (`sandbox:705`).
**Proof:** `test_the_first_trade_after_a_failed_account_gets_its_timed_close` in
`tests/test_spike_fade_model_arm.py`, marked as a known failure. It will complain when the gap is fixed.

**When it can happen:** only after a failed account, and neither had failed by 2026-12-23 ($9,926.98 and
$9,843.33). Size comes from the room above $9,500, so with three full trades open a failure takes an average
move of about 17% against them at 2 x the room (Sandbox 6) and 8% at 4 x (Sandbox 7). That means a crash,
which is also when the next alerts come quickly and a missing sell is worst.

| Option | What it takes | What it risks |
|---|---|---|
| A. Fix it, with the rollout | one line: drop the coin's old entry in `closers` when a new trade fills, as `drop_arm:591` does. Remove the known-failure mark. Run both programs' tests. Pull, restart at a flat moment | the restart costs in 2.1. The file is shared, so the new program must be tested with it, and started after it |
| B. Leave it, restart if an account fails | someone sees `attempt ... FAILED` in the log | the leftover lives in memory only, so a restart does clear it, but nobody may be watching in a crash |
| C. Leave it | nothing | as described above, through 2027-01-17 |

The author's suggestion is A. It is the owner's decision and none has been made.

Also in that program and not proposed for change: a close is given up after 4 tries (`sandbox:718`; all 163 closes
in the logs of all the sandbox programs were accepted at the first), and an alert in the first minutes after 00:00 UTC is rated with the prior-day
level unknown.

## 4. Rollout order, if the reviews are clean and the owner says go

Each of the three is the owner's to say again in that session: ending the PC programs, connecting to the
server, starting the new service.

1. Fold the reviews. Decide section 3. Run all tests, then the crash-day replay (`spike_fade_drop_arm_replay`):
   its four result files must come out unchanged unless a rule was changed on purpose.
2. PC: Ctrl-C the Sandbox 2 tab, wait a minute, Ctrl-C the Sandbox 3 to 5 tab. Confirm on MyFundedPerps that
   the four accounts have no orders and no positions. Write their reports (`spike_fade_sandbox_report`,
   `spike_fade_arms_report`). Wait 75 seconds for the connections to clear.
3. Server, read only: service healthy, nothing held, working tree clean, commit `a0d1019`.
4. Pull as user mfp. `uv sync` is not needed: the locked packages did not change. pytest is not installed there,
   so the tests run on the PC.
5. Only with option A: restart the model service at a flat moment. Confirm the same balances, attempt and end
   date in its start lines, and one quarter hour with lines on 34 coins.
6. `check` of the new program: reads only, about three and a half minutes, needs 2 free price connections. It must
   show both accounts at $100,000 with nothing open.
7. Install the service file, enable and start it about 5 minutes before a quarter hour.
8. Watch the first hour: both accounts ready, lines on 34 coins at the bar's open, no refused connections, the
   model service still active, and the first trade bought, sold after ten minutes and booked.

**To undo it:** `systemctl disable --now spike-fade-drop-arm`. That closes its trades and leaves Sandbox 6 and 7
alone. Its logs and state stay; a later start carries on with the same 28 days.

## 5. Questions for the reviewers

1. Is anything in section 2 wrong, or missing? It was read from the code by the program's author.
2. Section 3: does the one-line fix cover every way a finished task can stay in `closers`? Could it cancel or
   double a close that is still under way for a failed account?
3. Section 2.2: is it right that a restart keeps the pause and the waiting readings, and does an alert missed
   during an outage need a rule (for example, no buying until the switch has seen a full ten minutes)? No such
   rule exists; adding one is the owner's decision.
4. Can the new service harm the running one through the shared key in a way section 2.4 does not list?
5. Does every line of `SPIKE_FADE_REVIEW_PACKET.md` section 2 match what `drop_arm` does, and does it do anything
   that is not there?
