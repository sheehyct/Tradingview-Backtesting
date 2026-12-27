# What runs on Sandbox 1 to Sandbox 9

Reading of 2026-12-27: MyFundedPerps (MFP) at 12:30 UTC (07:30 New York), the server at 12:34 UTC (07:34 New
York). Sandbox 1 was read again at 14:41 UTC (09:41 New York), after the owner closed its trades. All of it is
simulated money. Balances and trade counts are as of those readings; the rules hold until a program is changed.

Two readers: the owner, during strategy development, and a later Claude session that adds nicknames and
per-account performance to the phone app. That session needs the legend, Part 3 and "For the app" under it.

## Legend: the strategy names

| Name | What it is | Runs on |
|---|---|---|
| **Drops** | Buys every sharp 15-minute drop on 34 coins and sells ten minutes later | Sandbox 8 |
| **Drops + switch** | Drops, plus: any drop that reads 3% or more down ten minutes later stops new buys for 24 hours | Sandbox 9 |
| **Model fade** | Trades against sharp drops and sharp jumps on the same 34 coins, only when a trained model expects more than the cost; out ten minutes later | Sandbox 6 (2x), Sandbox 7 (4x) |
| **Fade limit** | Fill test, ended: resting limit orders at the alert line, both sides, 10 coins | Sandbox 2 |
| **Fade market** | Fill test, ended: the same alert line, but a market order when price reaches it | Sandbox 5 |
| **Far limit** | Fill test, ended: resting limit orders at a line about 3% to 5% away, both sides, 10 coins | Sandbox 3 |
| **Far market** | Fill test, ended: the same far line, but a market order when price reaches it | Sandbox 4 |
| **Channel breakout** | Ended: once a day, stop orders to buy above or short below a price channel, each with its own stop. Claude ran it by itself as a scheduled task | Sandbox 1 |

Words used below:

- **Alert line:** the last closed 15-minute close, plus or minus the larger of 0.75% and 3 x the coin's normal
  range. Normal range is the mean true range, in percent, of the last 20 closed 15-minute bars.
- **Book:** the $10,000 account each running program keeps for itself in its own file. The MFP account behind it
  holds $100,000, so Sandbox 6 to 9 have two balances. The book is the one the rules use.
- **Room:** the book's closed balance minus $9,500. "2x" means each trade is 2 x room.
- **Attempt:** one $10,000 book, from its start until it fails at $9,500 or passes at $11,000.

---

## Part 1: account by account

### Sandbox 1: Channel breakout, ended

- **State:** ended 2026-12-18 by the owner. Checked: its last action was at 19:11:24 New York that day, cancelling
  the day's unfilled entries and placing no new ones; no program for it on the server or the PC. **Flat since
  2026-12-27 09:33:43 New York**, when the owner closed its last two trades by hand.
- **Nothing took its place.** The same two shorts and three stops were there on December 18, December 22 and this
  morning. In that time the balance only slipped from $100,120.06 to $100,112.14, which fits the funding on the shorts.
- **Ran:** a scheduled task inside Claude, trading with no input from the owner. Start unknown; it was trading by
  2026-11-19.
- **Rules, as far as the orders show them** (the last 20 orders, read 2026-12-22; the task's own text is not found):
  - Once a day at about 19:10 New York it cancelled the day-old unfilled entries and placed new ones.
  - Entry: a stop order to buy above the price or to short below it. The owner recalls a Donchian channel (the high
    and low of the last so many days).
  - Exit: a stop placed with each entry and moved along later. DOT's went from 0.720135 to 0.64193.
  - Size: from $970 to $2,823 a trade, 1x. How it was chosen is unknown.
  - Coins seen: BTC, ETH, SOL, AVAX, LTC, NEAR, DOT. The full list, the most open at once and any pause are unknown.
- **The last two trades,** closed at market by the owner:

| Coin | Trade | Opened, New York | Closed at | Price gain | After fees and funding |
|---|---|---|---|---|---|
| BTC | Short 0.046 at 61362.1, 1x | 2026-11-19 20:54 | 49796.6 | +$532.01 | +$503.69 |
| NEAR | Short 430 at 2.256, 1x | 2026-12-14 19:46 | 2.19 | +$28.38 | +$24.13 |

- **One order is still resting:** a DOT buy stop for 2457.1 at 0.64193. Its short closed on 2026-12-14 (0.5416,
  +$189.48). It is reduce-only, so it cannot open a trade. It would close a new DOT short on this account.
- **Balance:** $100,671.480214, which is $671.48 above the $100,000 start, after fees and funding. The two closes
  explain the whole change since this morning, to the last digit.

### Sandbox 2: Fade limit, ended

- **State:** ended 2026-12-23. Checked: the PC log's last line is 2026-12-23 18:53:08 New York (its 20 resting
  orders cancelled, all accepted), no such program runs now on the PC or the server, last trade closed 2026-12-23
  17:14:52 New York.
- **Ran:** from 2026-12-18 22:45:18 New York. Planned to 2026-12-25 22:45:18, stopped two days early by hand.
- **Markets:** 10 coins: ETH, BCH, DOGE, ETC, AVAX, FIL, 1000PEPE, SOL, 1000SHIB, LINK.
- **Entry:** at each new 15-minute bar, a buy limit at the lower alert line and a sell limit at the upper one, good
  until 2 seconds before the bar ends.
- **Exit:** market order 10 minutes after the fill.
- **Size:** $500 a trade, 1x. One position a coin and no other cap, so 10 at most; the log shows 10 at once.
- **Never:** a stop, a target, a model or a $10,000 book.
- **Stops itself:** no new orders if the MFP balance falls more than $2,000 below its start, or if it finds an order
  or a position it did not make.
- **Result:** 60 trades. +$7.80 before fees (paper), -$10.26 after the sandbox's fees (log).
- **Balance:** $99,989.383308. Flat at the close-out (`deploy/SPIKE_FADE_RESTART_NOTES.md`, section 6). Today's
  balance matches the log's own trades within $0.36, so nothing has traded since.

### Sandbox 3: Far limit, ended

- **State:** ended 2026-12-23. Checked: last log line 18:54:32 New York (20 resting orders cancelled, all accepted),
  no such program runs now, its only trade closed 2026-12-20 09:10:24 New York.
- **Ran:** from 2026-12-19 10:21:47 New York. Planned to 2027-01-02 10:21:47, stopped early by hand.
- **Rules:** as Fade limit, except for the line: the last closed 15-minute close, plus or minus 0.25 x the coin's
  stress day. A stress day is the mean of the largest 10% of daily true ranges over 365 days. The distance was fixed
  for the run, from 2.9227% (ETH) to 4.7441% (1000PEPE) (`analysis/momentum/spike_fade_far_yardstick.json`).
- **Result:** 1 trade, an ETH buy: +$6.36 before fees, +$6.05 after.
- **Balance:** $100,006.049854, equal to the log to the last digit. Flat at the close-out.

### Sandbox 4: Far market, ended

- **State:** ended 2026-12-23. Checked: last log line 18:45:00 New York, the program was stopped at 18:54:13, none
  runs now, its only trade closed 2026-12-20 09:10:23 New York.
- **Ran:** 2026-12-19 10:21:47 New York, in the same program as Sandbox 3 and 5. Planned to 2027-01-02 10:21:47.
- **Rules:** as Far limit, except for the order: one market order when the middle of bid and ask reaches the far
  line, at most once a coin, side and bar, and none while the coin is held.
- **Result:** 1 trade, the same ETH buy: +$6.46 before fees, +$6.15 after.
- **Balance:** $100,006.147168, within $0.01 of the log. Flat at the close-out.

### Sandbox 5: Fade market, ended

- **State:** ended 2026-12-23. Checked: last log line 18:45:00 New York, the program was stopped at 18:54:13, none
  runs now, last trade closed 2026-12-23 17:14:53 New York.
- **Ran:** from 2026-12-19 10:21:47 New York. Planned to 2026-12-25 22:45:18, the same end as Sandbox 2.
- **Rules:** as Fade limit, except for the order: one market order when the middle of bid and ask reaches the alert
  line, at most once a coin, side and bar, and none while the coin is held.
- **Result:** 66 trades, +$40.84 before fees (paper). The account shows 67: the first, a one-minute ETH buy at 10:20
  New York on 2026-12-19, was a test order. All 67 after the sandbox's fees: +$20.92 (log).
- **Balance:** $100,020.860131, within $0.07 of the log. Flat at the close-out.

### Sandbox 6: Model fade at 2x, running

- **State:** running. Checked: service `spike-fade-model-arm` active, on the server's deployed code (commit
  `1b5235d`, same strategy code as this repo); new alert lines written at 07:30 New York today for all 34 coins;
  last trade closed 2026-12-27 03:35:09 New York (UNI short).
- **Started:** 2026-12-20 18:01:33 New York. **Ends:** 2027-01-17 18:01:33 New York (28 days).
- **Markets:** 34 crypto perps, 24 hours a day: BTC, ETH, SOL, AVAX, DOGE, SUI, LINK, XRP, AAVE, WLD, UNI, ADA, NEAR,
  ONDO, TAO, ENA, HYPE, PUMP, ZEC, LIT, XMR, 1000PEPE, ARB, ASTER, BCH, BNB, FIL, LTC, PENGU, TRUMP, TRX, XLM, ETC,
  1000SHIB.
- **Entry:** the first moment in a 15-minute bar that the middle of bid and ask reaches an alert line, once a coin,
  side and bar. Buys drops, shorts jumps. Traded only when the model's forecast is above 0.032%. One market order,
  1x, never sent twice.
- **Exit:** market order 10 minutes after the entry fill, win or lose. Given up after 4 refused tries; the log then
  says to close it by hand.
- **Size:** 2 x room: $1,000 at the start, about $909 now. Not sent under $25, or if open trades would pass 2 x the
  closed balance.
- **Most open at once:** 3. Further alerts are logged and skipped, not queued.
- **Never:** a stop, a target, or a refit of the model during the run (it was taught on data to 2026-12-17).
- **Switch or pause:** no loss switch. It stops opening if the MFP balance falls more than $20,000 below its start,
  or if it finds an order or a position it did not make. MFP itself ends the account at $4,000 down in a day or
  $6,000 in all, so the $20,000 can never come first.
- **An attempt ends:** fail when the book with its open trades is at $9,500 or lower (all open trades are closed at
  once); pass when the closed balance reaches $11,000 (open trades run to their time). Then a new $10,000 attempt.
- **Book now:** $9,954.70, attempt 1, lowest point $9,901.16. 37 trades, 25 in profit, worst -$104.83 (ZEC short,
  December 22), best +$15.30. No open trades.
- **MFP balance:** $99,940.754577.

### Sandbox 7: Model fade at 4x, running

- **State:** running. Same service, same check, same start and end as Sandbox 6. Last trade closed 2026-12-27
  03:35:08 New York (UNI short).
- **Rules:** as Sandbox 6, except size: 4 x room: $2,000 at the start, about $1,532 now.
- **Book now:** $9,882.96, attempt 1, lowest point $9,800.29. 37 trades, 25 in profit, worst -$219.09, best +$25.49.
  No open trades.
- **MFP balance:** $99,857.358157.

### Sandbox 8: Drops at 2x, running

- **State:** running. Checked: service `spike-fade-drop-arm` active, on the same deployed code; new alert lines at
  07:30 New York today for all 34 coins; last trade closed 2026-12-26 21:20:30 New York (1000PEPE).
- **Started:** 2026-12-23 20:40:00 New York. **Ends:** 2027-01-20 20:40:00 New York (28 days).
- **Markets:** the same 34 coins as Sandbox 6, 24 hours a day.
- **Entry:** the first moment in a 15-minute bar that the middle of bid and ask is at or below the lower alert line:
  one market buy, 1x. At most one buy a coin a bar, none while that coin is held.
- **Exit:** market sell 10 minutes after the entry fill, win or lose. A refused sell is retried until flat.
- **Size:** 2 x room: $1,000 at the start, about $1,036 now. Not sent under $25, or if open trades would pass 2 x the
  closed balance.
- **Most open at once:** 3. Further alerts are logged and skipped, not queued.
- **Never:** a short, a stop, a target or a model. Jumps are ignored.
- **Switch or pause:** no loss switch. No buys while the account connection is down; after an outage or a restart,
  buying resumes at the next quarter hour. It stops opening when the MFP balance is $3,000 below its start.
- **An attempt ends:** fail when the book with its open trades, entry fees included, is at $9,500 or lower (all open
  trades are sold at once); pass when closed trades reach $11,000 (open trades run to their time). Then a new $10,000
  attempt. Trades left over from the old attempt do not count in the new one.
- **Book now:** $10,018.01, attempt 1, lowest point $9,994.44. 17 trades, 10 in profit, worst -$6.95, best +$6.83. No
  open trades.
- **MFP balance:** $100,011.032729.

### Sandbox 9: Drops + switch at 2x, running

- **State:** running. Same service, same check, same start and end as Sandbox 8. Last trade closed 2026-12-26
  21:20:30 New York (1000PEPE).
- **Rules:** as Sandbox 8, plus **the loss switch:**
  - Every drop alert is read ten minutes later, bought or skipped: middle of bid and ask then, over the middle at the
    alert, minus 1, in percent, less 0.045.
  - At -3.00 or lower: no new buys for 24 hours from that reading. Each new bad reading starts the 24 hours again.
  - Open trades run to their time. The pause survives a restart and a failed attempt.
  - If prices are down at the ten minutes, the first price up to 5 minutes late counts. After that, no reading.
- **The switch so far:** never tripped. 25 drops read, the worst at -0.70907%. It is off now.
- **Book now:** $10,021.10, attempt 1, lowest point $9,996.39. 17 trades, 9 in profit, worst -$6.99, best +$6.87. No
  open trades.
- **MFP balance:** $100,014.111762.

### Both services were restarted on December 25

At 01:25 New York the server's automatic security updates stopped and started both services twice within about 17
seconds. Nothing was open, and all four books, attempts and end dates carried over. Two things to know:

- Stopping a service sells what is open. The same update during a trade would close it early.
- The services allow only a few starts an hour: 3 for Drops, 4 for Model fade. Past that the server leaves the
  program off until someone starts it (from the service files; not seen happen).

---

## Part 3: table for the app

(Part 2 is the legend at the top.)

| Account | App nickname | Status | Ends on | Sandbox fee and live fee | Book | Sibling |
|---|---|---|---|---|---|---|
| Sandbox 1 | S1 Channel breakout | ended | 2026-12-18 | 0.03 / 0.01 | none | none |
| Sandbox 2 | S2 Fade limit $500 | ended | 2026-12-23 | 0.03 / 0.01 | none | Sandbox 5: order type (this one rests a limit, that one sends a market order) |
| Sandbox 3 | S3 Far limit $500 | ended | 2026-12-23 | 0.03 / 0.01 | none | Sandbox 4: order type (this one rests a limit, that one sends a market order) |
| Sandbox 4 | S4 Far market $500 | ended | 2026-12-23 | 0.03 / 0.01 | none | Sandbox 3: order type (this one sends a market order, that one rests a limit) |
| Sandbox 5 | S5 Fade market $500 | ended | 2026-12-23 | 0.03 / 0.01 | none | Sandbox 2: order type (this one sends a market order, that one rests a limit) |
| Sandbox 6 | S6 Model fade 2x | running | 2027-01-17 | 0.03 / 0.01 | start 10000, floor 9500, target 11000 | Sandbox 7: size (this one 2x, that one 4x) |
| Sandbox 7 | S7 Model fade 4x | running | 2027-01-17 | 0.03 / 0.01 | start 10000, floor 9500, target 11000 | Sandbox 6: size (this one 4x, that one 2x) |
| Sandbox 8 | S8 Drops 2x | running | 2027-01-20 | 0.03 / 0.01 | start 10000, floor 9500, target 11000 | Sandbox 9: loss switch (this one has none) |
| Sandbox 9 | S9 Drops 2x + switch | running | 2027-01-20 | 0.03 / 0.01 | start 10000, floor 9500, target 11000 | Sandbox 8: loss switch (this one has it) |

**For the app:**

- The five ended accounts hold no trades. Sandbox 1 still has one resting DOT stop order, so a list of working
  orders will show it. Its size varied, so its nickname has none.
- "Ends on" for an ended account is the day it stopped. Dates are New York dates.
- Fees are percent of notional per fill. 0.03 is what the fills on all nine accounts were charged. 0.01 is the rate
  with the Reduced Fees add-on, and the rate the books of Sandbox 6 to 9 use (`FEE_RATE` in the code).
- For Sandbox 6 to 9 the MFP balance is not the book: it started at $100,000 and pays 0.03%. A book rebuilt from
  closed trades (at 0.01% a fill, from $10,000) is an estimate; the program's own log is the record.
- Sandbox 5's first closed trade (ETH, 2026-12-19 10:20 New York, held one minute) is a test order. Leave it out.

---

## Part 4: health check from closed trades

"Seen" is the range over every trade so far. Lines marked (my cut) are cut-offs chosen for this document, not
program rules.

### Drops (Sandbox 8) and Drops + switch (Sandbox 9)

**Healthy looks like**

- Every trade is a long. Every buy has its sell ten minutes later: seen 10.003 to 10.005 minutes.
- A middle week has 37 trades (34 with the switch). Nine weeks in ten fall between 21 and 66 (19 and 63 with it).
- Trades come in bunches: 17 trades so far, from 9 moments. A day with none is ordinary, about 1 day in 14 (1 in 11
  with the switch).
- Never more than 3 open at once, never two on the same coin.
- Each trade is about 2 x room: seen within 3.3%.
- Sandbox 8 and 9 take the same coins at the same time: 17 of 17 so far, at most 2.57 seconds apart.

**Worry if**

- A trade is still open after 11 minutes (my cut), or a buy has no sell at all.
- A trade closed well before ten minutes, unless the book hit $9,500 or the service was stopped then.
- Any short, a fourth trade open, or a second trade on a coin still held.
- Three full days with no trade on Sandbox 8 (my cut). The longest gap in 840 days of history was two.
- Sandbox 8 trades and Sandbox 9 does not, with no drop near -3% in the 24 hours before. Check the log, not the
  trades: the switch also reads drops that were skipped.
- A trade on either account closes about 3% or more down and Sandbox 9 buys again inside 24 hours. Then check the
  reading in the log: the switch reads the middle of the book, not the fill.
- Sandbox 9 trades and Sandbox 8 does not.

### Model fade (Sandbox 6 and Sandbox 7)

**Healthy looks like**

- Longs and shorts both: 20 and 17 so far. Every entry has its exit ten minutes later: seen 10.002 to 10.007 minutes.
- Trades a day so far: 9, 7, 2, 4, 12, 2 for December 21 to 26. The paper's history had about ten a day. What a
  normal week looks like for this one is not measured.
- Never more than 3 open at once, never two on the same coin.
- Each trade is about 2 x room on Sandbox 6 and 4 x room on Sandbox 7, each on its own book: seen within 4.8%.
- Both accounts take the same trades: 37 of 37 so far, at most 2.38 seconds apart. Sandbox 7's trade was 1.5 to 2.1
  times the size of Sandbox 6's; the ratio falls as Sandbox 7 loses room faster.

**Worry if**

- A trade is still open after 11 minutes (my cut). This program gives up after 4 refused tries, so an old open trade
  needs closing by hand.
- A trade closed well before ten minutes, unless the book hit $9,500 or the service was stopped then.
- One account takes a trade the other does not, and neither has just failed or passed an attempt.
- A fourth trade open, or a second trade on a coin still held.
- Two full days with no trade on either account (my cut). Drops and jumps both count here, so it should be the
  busier program.

**Not a worry on any of the four:** one large loss. There is no stop, so a coin that keeps running costs what it costs.
The ZEC short of December 22 (-$104.83 and -$219.09) was the market, not the program. Losing months are normal too:
15% of 28-day stretches in history for Drops, 20% with the switch.

---

## Unknown or in conflict

**Unknown: questions for the owner**

1. The text of Sandbox 1's old scheduled task: its exact rules, coin list, size and start date. It is not in the
   project folders or in the list of cloud scheduled tasks.
2. Can its leftover DOT stop go? It has no position behind it.
3. A normal week for Model fade is not measured. Is the paper's "about ten a day" good enough?
4. On seven accounts (Sandbox 2 and 4 to 9) the MFP balance sits $0.01 to $0.36 under the sum of the logged fills.
   Sandbox 3 matches. Probably the holding cost; not traced.

**In conflict**

1. **Sandbox 1.** The handoff says never touch it. The owner said on 2026-12-22 that it could be used, and
   flattened it on 2026-12-27; nothing has been put on it.
2. **Paper: "Both programs up, no restarts."** True on December 24. Both were restarted twice on December 25.
3. **Paper: no trades on Sandbox 8 and 9; 21 trades, $9,930.20 and $9,848.54 on Sandbox 6 and 7.** Out of date; see
   Part 1.
4. **Paper gives one fail rule for all four accounts.** In the code Sandbox 8 and 9 count the entry fees of open
   trades toward the $9,500 and Sandbox 6 and 7 do not.
5. **The paper leaves out** the stops on the MFP balance ($3,000 for Sandbox 8 and 9, $20,000 for 6 and 7) and, for
   Sandbox 6 and 7, the $25 minimum and the four tries at a close. No threshold it does give differs from the code.
6. **Pace of Model fade.** The paper's history had about 18 alerts a day above the cost and about ten taken. Live: 55
   and 37 in six and a half days, so about 8 and 6 a day. A difference, not shown to be a fault.
7. **The phone app's tracking note** (`docs/MFP_KEYS_AND_SANDBOX_TRACKING.md` in the app's repo, 2026-12-20) still
   shows Sandbox 2 to 5 with their planned ends and lacks Sandbox 8 and 9. This document replaces it on those points.

## Where the numbers come from

- **Rules:** `analysis/momentum/spike_fade_sandbox.py` (Sandbox 2), `spike_fade_arms.py` (3 to 5),
  `spike_fade_model_arm.py` (6, 7), `spike_fade_drop_arm.py` (8, 9). The server's copy is the same code.
- **State, books, trades:** each program's `state.json` and `log-*.jsonl`, on the server for 6 to 9 and on the PC for
  2 to 5; the server's service status and journal.
- **MFP:** eight reads in all: the account list, and Sandbox 1's open positions and working orders before and after
  the owner closed its trades, with its balance, recent orders and closed trades after.
- **Sandbox 1's history:** MFP reads saved in this project's sessions of 2026-12-18 and 2026-12-22, and what the owner
  said in them.
- **Weeks and gaps for Drops:** the live rules replayed for this document on 840 days (July 2024 to May 2025, July
  2025 to December 2026) with `spike_fade_deploy_check.run`. History counts a touch on the lowest trade of the minute,
  so live should run slightly under it.
- **Losing months, fill-test results before fees, the model's daily pace:** the spike-fade paper of 2026-12-24.

**Count: 4 running (Sandbox 6, 7, 8, 9), 5 ended and flat (Sandbox 1, 2, 3, 4, 5), 0 empty.**
