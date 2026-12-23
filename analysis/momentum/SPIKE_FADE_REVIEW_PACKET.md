# Buying the drops: everything found, what is about to be deployed, and what to prove

Written 2026-12-22 for a second model to check before two new sandbox accounts are started. It stands on its
own. Full detail: `SPIKE_FADE_RECEIPT.md` (every table), `SPIKE_FADE_UNSEEN_PREREG.md` and
`SPIKE_FADE_SWITCH_PREREG.md` (rules written before each closed year was opened), `docs/ARM_LEDGER.md`.

**Amended 2026-12-23, after the review (`SPIKE_FADE_REVIEW_ANSWER.md`).** Two rules in section 2 were changed
and confirmed by the owner: Sandbox 9's loss switch now reads every alert, and the timed exit retries until
flat. Both are marked "changed 2026-12-23" where they stand. **Section 13 holds the numbers for the new switch
and replaces 4.3, 4.4 and 6 for it.** Sections 1 and 3 to 12 are left as written on
2026-12-22: every loss-switch number in them is for the first rule (a switch that reads only the trades it
holds). The review found that rule does not trip on 2025-10-10 in the true order of touches. For the new rule
see the answer, sections 1(a) and 3.2.

Contents: 1 short version. 2 what would be deployed. 3 how history was replayed. 4 findings. 5 live fills so
far. 6 what a 28-day run should look like. 7 test against live, known differences. 8 what has been wrong
before. 9 weak points. 10 what to prove. 11 how to answer. 12 files and commands. 13 the new switch in numbers.

---

## 1. The short version

- **The trade.** When a coin drops through a line set by its own recent range, buy it and sell ten minutes
  later. Never short. No model.
- **For it.** On July 2024 to May 2025, opened once with the rules fixed first, it made +0.244% a trade after
  costs (90% range +0.169 to +0.322): +41.5% on the account with a 3.8% drawdown.
- **Against it.** On July 2025 to May 2026, also opened once with the rules fixed first, the average drop lost
  0.274%. One day did it, the 2025-10-10 liquidation. There is no stop.
- **All three periods in one number.** Every drop, 11,063 of them: **-0.018% a trade** (-0.328 to +0.182).
  Without that one day: +0.139% (+0.076 to +0.200). With three slots, as an account would trade it:
  **+0.129%** (+0.081 to +0.172).
- **So the account result rests on the three slots** keeping most of a crash out. That is the first thing to
  check.
- **The fill matters most.** Filled at the end of the alert minute instead of at the line, the account's
  profit halves in one period and disappears in the other two.
- **The kill switch is insurance.** It cut the drawdown from 14.4% to 6.1% over the days that hold the crash
  (hindsight), and only cost money on the year tested blind. (Figures for the first rule; see the amendment
  note at the top.)
- **The model is not used.** It did not clearly beat buying every drop in any period.

---

## 2. What would be deployed

Status: **built 2026-12-23 (TVB-59), not started.** Simulated money only (MyFundedPerps sandbox). The program is
`spike_fade_drop_arm.py`; its docstring repeats every rule below. The owner approved the whole table on
2026-12-23, the late reading included, and asked for one last review before the start.

### The rules, the same for both accounts

| | Rule |
|---|---|
| Coins | The 34 crypto perps MyFundedPerps lists, 24 hours a day |
| Normal range | Mean true range, in %, of the last 20 closed 15-minute bars |
| Line | Last closed 15-minute close, less the larger of 0.75% and 3 x the normal range |
| Entry | First moment in the bar that the middle of bid and ask is at or below the line: one market buy |
| Repeat | At most one buy a coin a 15-minute bar; none while that coin is already held |
| Exit | Market sell 10 minutes after the entry fill, win or lose. A refused close is retried until the position is flat, and every try is logged (changed 2026-12-23: the first build stopped after four refusals) |
| Stop, target, shorts, model | None |
| Open at once | 3. Further alerts are logged and skipped, not queued |
| Size | 2 x (closed balance - $9,500), read at the alert: $1,000 at the start, $2,000 at $10,500, $500 at $9,750 |
| Not sent | Under $25, or if open trades would pass 2 x the closed balance |
| Account kept in the program | $10,000 start; fails when equity with open trades touches $9,500 (never moves); passes when closed trades reach $11,000; then a new $10,000 |
| Fees in that account | 0.01% a fill (the Reduced Fees add-on). The sandbox charges 0.03%; logged, not used |
| Length | 28 days |

### The only difference

- **API Sandbox 8:** no kill switch.
- **API Sandbox 9 (changed 2026-12-23):** after any alert, taken or skipped, would have closed 3% or more
  down after costs, no new buy for 24 hours. "Would have closed": in at the middle of the book at the touch,
  out at the middle ten minutes later, less 0.045% (the replay's round-trip cost), the same reading for a
  taken and a skipped alert. Open trades run to their time. The pause carries into the next $10,000 if the
  account fails meanwhile.
  - Why: the switch then trips the same way whichever three coins hold the slots. Run once at 3% and 24
    hours, nothing tuned: +21.1% / 3.1% on July 2024 to May 2025 and +29.1% / 5.9% on July 2025 to December
    2026 in the true order, against +39.7% / 4.3% and +34.6% / 12.2% with no switch (answer 3.1 and 3.2).
  - The first rule, replaced: "after any trade closes 3% or more down after costs, no new buy for 24 hours".
  - An alert with no book ten minutes on has no reading and cannot trip the switch; it is logged as such.
    **Changed and confirmed 2026-12-23: a late reading counts** (below).
  - **The exact wording, as built (confirmed by the owner 2026-12-23):**
    1. Drop alerts only. One reading for each, whatever happened to it: bought, slots full, coin held, too
       small, or switch already on.
    2. Reading = (middle at touch + 10:00) / (middle on the book that fired the alert) - 1, in %, less 0.045.
       At -3.00 or lower the switch goes on. The bought trade's own fill and result are never used.
    3. The 24 hours run from the moment of the reading, not from the touch. **Every new bad reading starts
       them again, also while the switch is on.** The replay does this.
    4. While the feed is connected, the last book held for the coin is its price, however old (books are sent
       on change; one coin went 100 s without one). If the feed is down at the ten minutes, the first book
       after it is back is used, up to 5 minutes late; after that there is no reading. Why: an outage hits
       every coin at once and is likeliest in a crash, so "no reading" would leave the switch blind then.
    5. Waiting readings and the end of the pause are saved, and picked up after a restart under rule 4.
    6. Both accounts log every reading. Only Sandbox 9 acts on it.

### Where it runs, and what has to happen first

- There is one sandbox key. It allows 5 price connections across all programs. The three running programs
  use 4 (the sandbox week on the PC 1, the three-arm program on the PC 1, the model arms on the server 2). A
  34-coin program needs 2, and reconnects were already refused (HTTP 429) on December 21 and 22 with 4 open.
- **Proposed:** end the two PC programs (Sandbox 2, and Sandbox 3 to 5), which leaves 4 of 5 in use. Sandbox
  6 and 7 stay untouched on the server until 2027-01-17.
- **Build:** a separate program and service reusing `ModelArm` in `spike_fade_model_arm.py`, with the forecast
  test taken out, up alerts ignored, the 24-hour pause added and saved in the state file, and new order-id
  prefixes. The pause must survive a restart. Changed 2026-12-23: every down alert, taken or skipped, is
  followed for ten minutes so the switch can read it, and the timed close is retried until flat. The close that
  follows a failed account goes through the same code and needs the same retry.

**What the owner has agreed:** on 2026-12-23 the rule table as a whole, ending the two PC programs, and the
server. The same day they asked for one last review, possibly a second one by Codex, before the start. Nothing
has been stopped or started.

**Settled in the build, not rules of the strategy (2026-12-23):**

- An arm stops opening when its real sandbox balance is $3,000 down. MyFundedPerps ends that $100,000 account
  itself at 4% down in a day or 6% in all; the earlier arms' $20,000 stop could never have come first.
- A service stop closes what the state file says is open, tries again for a minute, then takes one last look.
- An order still on its way when the $10,000 account fails is closed on arrival and not counted in the next one.
- An order MFP has answered, or left unanswered, keeps its slot until the account stream shows what became of it (at
  most 90 seconds). Without this a silent stream could have let a fourth trade through.
- A failed account keeps closing its own trades every half minute for as long as the program runs, and leaves alone
  any position it did not open. It gave up after a minute before.
- A trade found on the account after a hard crash is closed on time at its entry price if there is no quote yet, and
  its result is counted.
- If MyFundedPerps has ended one of the two accounts, a restart starts neither.
- Every alert also logs its distance to the prior day's, week's and month's low. No rule uses it.
- **Found in the shared code, still in the program running Sandbox 6 and 7:** after a failed $10,000 account, the
  next trade on a coin that was open at the failure gets no timed close. Neither account has failed yet. The new
  program does not have it; the running one was not touched.

**Ruled by the owner on 2026-12-23 after the Codex review (TVB-60), written here before any code:**

1. **The floor counts fees, and is checked when a trade closes.** Equity for the $9,500 test is the closed
   balance, plus open trades at the price they could be sold at, less the entry fees already paid on them. The
   test also runs at every close. An account at or under $9,500 is always marked failed and a new $10,000
   starts. Why: as first built it could end flat a little under $9,500, unmarked, and never trade again. The
   history replay already counts costs in this test.
2. **No wait after a restart or an outage.** Buying resumes at the next quarter hour, as at the very first
   start. The program logs how long it was down. A ten-minute wait was considered and not taken: it would
   only cover alerts from the first moment.
3. **The two gaps in the program on Sandbox 6 and 7 are fixed with the rollout:** the missing timed close after a
   failed account, and a trade overdue at a restart being given up when no price arrives within 4 seconds.
   Two edits to the shared file, then a restart at a flat moment as the first step on the server.

**Changed in the build after the Codex review (2026-12-23, TVB-60), not rules of the strategy:**

- A buy MFP answers as filled is a trade from that answer on: its ten-minute sell no longer waits for the
  account stream to repeat it.
- **Replaces the 90-second line above:** a buy keeps its slot until it is known what became of it. That is the
  stream showing a fill or an end, a fresh account snapshot without it, or 90 seconds of a stream that was up
  the whole time. Time alone frees nothing.
- No new buy while the account stream is down. Open trades are still sold on time.
- A sell or a result is only ever applied to the trade it was sent for.
- A failed arm and a service stop keep looking until MFP shows nothing open, and say so if they could not check.
- A failed $10,000 account is saved as "close now", so a crash in that moment does not leave its trades waiting.
- A bad reading is taken before the next buy is judged, not up to a quarter second after.
- Each reading is the book held when its ten minutes are up, and after an outage the first book that comes
  back, as rule 4 of the switch says. Before, a book up to a quarter second later could stand in.
- A buy still on its way when the $10,000 account fails is saved as that account's, so it is closed on
  arrival and not counted in the new account after a restart too.
- `check` reads only: it cannot send an order or write a file of the run.
- A stop that could not confirm both accounts flat ends with an error, and its last look is cut off in time
  for the service's three minutes.
- The broken-program stop acts at exactly $3,000 down, not one cent past it.
- The report calls an alert "traded" only when its buy filled.

**Added the same day from a check of the changed program against MFP's documents (not rules either):**

- MFP's stream can run late. A late copy of a buy whose trade is already sold and booked opens nothing.
- MFP answering "that order id was used before" (409) to a buy is treated as unknown, not as refused.
- "MFP's own feed is behind" never stands in for a dropped connection or a snapshot that has not come.
- The stop's last look reads the working orders again after a cancel, and closes positions even when the
  orders could not be read.

**Added the same day from a second reader of the change (rare paths, not rules; each with its test):**

- Every late event of a position already closed and booked is left aside, not only its "closed".
- A buy of unknown fate keeps its slot while a position is on its coin, so a failed arm still sells it.
- A buy's fill that MFP replays after a dropped stream is a trade, with or without the buy's answer.
  Only the fill that names that buy counts.
- A failed arm takes up a trade the stream shows after its first read, at once.
- The stop sells the state file's trades first and reads MFP's fills only for a position that file does
  not know; if MFP will not say whose it is, the position is named, left alone, and the stop is not clean.
- A sell never waits behind the fills read for another coin, and is not sent twice when its own fill
  lands the account on the floor.

**Considered and left as approved:** a failed account closes every open trade, a passed account's leftover
included; an account between $9,500 and $9,512.50 with nothing open cannot trade (the $25 minimum) and cannot
fail, the same as in the replay; no lock against two copies of the program on one folder (`check` can no
longer write, which was the way it could happen).

---

## 3. How history was replayed

- **Data.** Binance USD-M one-minute bars from the public archive, checksums verified. MyFundedPerps prices and
  fills crypto perps off the Binance book, so it is the right venue.
- **Alert.** The first one-minute bar whose low is at or below the line. A bar that opens beyond the line is
  filled at its open (none of the reserve year's drops did).
- **Result.** In at the line, out at the close of the tenth minute after the alert minute, so the hold is 10 to
  11 minutes.
- **Cost.** 0.045% a round trip: 0.020% commission and about 0.025% spread. **Flat, the same in a crash.** The
  spread was estimated from 119 sampled alerts, before any crash was looked at.
- **Account.** Stepped a minute at a time. Every open trade is counted at the worst price of the minute, all at
  once. Coins that alert in the same minute are taken in a random order, drawn many times; middle shown.
- **Ranges.** 90%, from redrawing whole days, because coins alert together.
- **First 45 days of each table** only taught the model and are not scored.

| Period | Scored days | Drops | How it was used |
|---|---|---|---|
| Jun 1 to Dec 17, 2026 | 155 scored for the model, 200 days in the joined table | 3,429 | **Everything was designed here**: the ten-minute exit, the model, and "buys only" |
| Jul 16, 2025 to May 31, 2026 | 320 | 4,547 | Opened once for four fixed rules (TVB-55). Then used, with the period above, to design the switches |
| Jul 16, 2024 to May 31, 2025 | 320 | 3,087 | Opened once for four fixed versions (TVB-56) |

No closed year is left in this folder. **The next clean test is live.**

---

## 4. Findings

### 4.1 The two blind tests

**TVB-55, July 2025 to May 2026.** Average trade after 0.045%, every alert:

| Rule | Trades | Average % (90% range) | Reading fixed in advance |
|---|---|---|---|
| Every spike, both ways | 8,774 | -0.192 (-0.597 to +0.067) | did not hold |
| **Buy every drop, no model** | 4,547 | -0.274 (-0.967 to +0.169) | **did not hold** |
| The model (Sandbox 6 and 7) | 5,214 | -0.329 (-0.986 to +0.077) | did not hold |
| The model, buys only | 2,990 | -0.479 (-1.488 to +0.156) | did not hold |

**TVB-56, July 2024 to May 2025.** Buy every drop, 10% a trade, three slots:

| Version | Return / drawdown | Average % (90% range) | Reading fixed in advance |
|---|---|---|---|
| **No switch** | +41.5% / 3.8% | +0.244 (+0.169 to +0.322) | **held up** |
| Stop 10% | +33.6% / 3.6% | +0.203 (+0.131 to +0.279) | held up |
| **Off 24h after a 3% loss** | +23.6% / 3.0% | +0.158 (+0.093 to +0.222) | **held up** |
| Off 24h once 10 coins alert together | +10.9% / 3.9% | +0.107 (+0.031 to +0.184) | held up |

**The two tests did not measure the same thing.** TVB-55 judged the average of EVERY alert. TVB-56 judged the
trades the three slots TOOK. On the same footing:

| Period | Every drop % | Taken by three slots % | Taken, with the loss switch % |
|---|---|---|---|
| Jul 2024 to May 2025 | +0.261 (+0.116 to +0.411) | +0.241 (+0.170 to +0.316) | +0.154 (+0.088 to +0.220) |
| Jul 2025 to May 2026 | -0.274 (-0.967 to +0.169) | +0.062 (-0.043 to +0.141) | +0.079 (+0.016 to +0.137) |
| Jun to Dec 2026 | +0.072 (-0.020 to +0.163) | +0.105 (+0.055 to +0.155) | +0.082 (+0.030 to +0.134) |
| **All three** | **-0.018 (-0.328 to +0.182)** | **+0.129 (+0.081 to +0.172)** | **+0.102 (+0.067 to +0.137)** |

Read on three slots, July 2025 to May 2026 would have been "leaning", not "did not hold". Read on every drop,
July 2024 to May 2025 still held up. (Three-slot rows here also refuse a second trade in a coin already held.)

### 4.2 The crash

- 2025-10-10: 184 alerts on the 34 coins averaged -10.4%; its 136 drops averaged -12.6%; the 25 buys at 21:13
  UTC averaged -31.7%. WLD went from about 1.02 to 0.2625 in six minutes. Checked in the raw bars.
- At $1,000 a trade, three slots lost $900 that day. With a 10% stop $841, with the loss switch $312, with
  the crowd switch $0.
- **Eleven liquidation days** from a published ranking. Average drop in %, after costs: 2024-08-05 +1.26,
  2024-12-09 +0.68, 2025-02-03 +3.42, 2025-04-07 -0.39, 2025-09-22 -0.56, **2025-10-10 -12.63**, 2025-11-21
  +0.65, 2026-01-31 +1.02, 2026-02-05 -0.96, 2026-08-19 +0.41, 2026-12-04 +0.79. Two of the losing days had 4
  and 7 drops.
- **One such day in 840 scored days.** Nobody can say from this how often it comes.

### 4.3 The kill switch

**The first rule only. For the one to be deployed see section 13.**

- **Why 3%.** On 2025-10-10 the first wave (20:53 to 20:56 UTC) closed 3% to 4% down before the collapse at
  21:12, so a 3% rule is tripped in time.
- **Hindsight, July 2025 to December 2026:** no switch +30.3% / 14.4%; stop 10% +28.8% / 9.6%; loss switch
  +32.0% / 6.1%; crowd switch +17.5% / 3.2%.
- **It is touchy.** Losses of 2% or 3% with 6, 24 or 72 hours off all cut the drawdown to between 4% and 6%. At
  5% it misses the crash (16% drawdown). Twenty-three switch settings were looked at on those days.
- **It does not close open trades.** Three trades bought into the collapse itself are not protected.
- **On the blind year no switch earned its place** by the fixed rule (return divided by drawdown). Its crashes
  bounced.

### 4.4 The prop account

**The loss-switch rows are the first rule. For the one to be deployed see section 13.**

$10,000, +10% to pass, floor $9,500. One account opened on every day, pass / fail in %, the rest still open:

| | Jul 2024 to May 2025, 2 x room | 4 x room | Jul 2025 to Dec 2026, 2 x room | 4 x room |
|---|---|---|---|---|
| No switch | 100 / 0 | 84 / 16 | 69 / 23 | 66 / 27 |
| Loss switch | 99 / 0 | 90 / 10 | 79 / 11 | 67 / 26 |

- Middle time to pass at 2 x room: 61 days without the switch and 98 with it on the first year, 74 and
  80 on the second span.
- Neighbouring start days share most of their trades. Hundreds of starts are not hundreds of tests.
- **Opening a new account after a crash.** On seven crashes known beforehand, days 1 to 3 passed 57% and days 5
  to 7 71% (4 x room, no switch); the whole gap was one event, 2026-08-19. On the four blind ones days 1 to 3
  passed 97% to 100%, days 5 and 7 94% and 97%. No dependable waiting time was found.

### 4.5 The fill

Account of 10% a trade, three slots, no switch, return / drawdown:

| Period | Filled at the line | Filled at the end of the alert minute |
|---|---|---|
| Jul 2024 to May 2025 | +41.7% / 3.7% | +22.1% / 4.0% |
| Jul 2025 to May 2026 | +13.4% / 14.2% | -4.2% / 14.9% |
| Jun to Dec 2026 | +16.6% / 5.0% | -0.5% / 7.4% |

**An unexplained point.** For EVERY drop the late fill is about as good as the line (+0.269% against +0.261% on
the first year, -0.227% against -0.274% on the second). For the drops the slots take it is far worse. No
mechanism has been shown.

### 4.6 Shorts

All shorts after cost: -0.078% (-0.179 to +0.013) on the first year and -0.105% (-0.211 to -0.010) on the
second. On the design period they lost from August to November 2026 and made money in June, July and December.
"Never short" is a fixed choice. A version that switches a side on only if it paid over its last 45 days made
+27.4% / 6.2% and +10.2% / 15.1%, behind buying drops only on both spans.

### 4.7 The model

A LightGBM tree model taught on the last 45 days and rebuilt weekly. It runs on Sandbox 6 and 7.

- **Design period:** its average trade (+0.060%) beat 59 of 60 copies taught on scrambled results, but buying
  every drop made +0.059%.
- **Second year:** 48 of 60 scrambled copies did as well or better. It gave the crash some of its highest
  forecasts.
- **First year:** model +26.0% / 5.8%; model on drops only +28.1% / 3.8%; every drop +41.5% / 3.8%.
- Forecast against result: correlation 0.61 on the alerts it was taught on, 0.07 on the week after.

### 4.8 Is anything about it special?

Average of every drop after cost, by how long it is held:

| Period | 1 min | 2 | 3 | 5 | **10** | 15 |
|---|---|---|---|---|---|---|
| Jul 2024 to May 2025 | +0.01 | +0.05 | +0.18 | +0.22 | **+0.26** | +0.20 |
| Jul 2025 to May 2026 | -0.11 | -0.18 | -0.32 | -0.41 | **-0.27** | -0.23 |
| Jun to Dec 2026 | -0.02 | -0.03 | +0.04 | +0.04 | **+0.07** | +0.07 |

- Ten minutes was chosen on the design period. It is also the best column on the first year; on the second all
  are negative.
- **Coins averaging above zero:** 31 of 32, then 3 of 34 (29 of 34 without 2025-10-10), then 25 of 34.
- **Few days carry a lot.** Without the best five days the average drop falls from +0.261% to +0.126% on the
  first year and from +0.072% to +0.019% on the design period.
- **The newest period pays less than the oldest.** Chance or a shrinking edge; these data cannot say.

---

## 5. Live fills so far (sandbox, ten coins, December 18 to 22)

| Account | Question | So far |
|---|---|---|
| Sandbox 2 | Does a limit resting at the line fill? | 59 orders reached, 59 filled, middle 0.72 s after the touch |
| Sandbox 5 | Market order at the line | 65 trades |
| Sandbox 3, 4 | The same trade at a much farther line | 1 trade each |
| Sandbox 6, 7 | The model, 34 coins, since December 20 | Logs are on the server and were not read for this document |

Sandbox 5 by side, $500 a trade:

| | Trades | Quarter-hours they came from | Delay, middle / slowest tenth | Fill against the line | Before fees | In profit |
|---|---|---|---|---|---|---|
| **Buys** | 45 | about 10 | 0.72 s / 3.9 s | 0.07% better on average, middle 0.00% | +0.21% a trade | 64% |
| Shorts | 20 | about 3 | 2.4 s / 5.1 s | 0.15% better on average | -0.08% a trade | 45% |

- **This speaks to the fill question in the right direction:** live buys were filled at or slightly better than
  the line, not at the end of the minute.
- **It is about ten separate moments.** It says next to nothing about the edge.
- No live fill has been seen in a crash.

---

## 6. What a 28-day run should look like (TVB-57, exploratory)

**The loss-switch column is the first rule. Compare the live run with section 13, not with this table.**

`spike_fade_deploy_check.py` replays the exact live rules, including one trade a coin and the pause carried over,
started on each of 786 days. The account is written separately from the TVB-56 code and gives the same balance to
the cent when the same-coin rule is off.

| After 28 days, on $10,000 | No switch (Sandbox 8) | Loss switch (Sandbox 9) |
|---|---|---|
| Profit, middle (5% to 95%) | +$228 (-$191 to +$866) | +$173 (-$156 to +$547) |
| Months that lost money | 15% | 18% |
| Average trade, middle (5% to 95%) | +0.13% (-0.11 to +0.43) | +0.12% (-0.11 to +0.27) |
| Trades, middle (5% to 95%) | 153 (104 to 233) | 143 (91 to 230) |
| First account passed / failed / still open | 4 / 4 / 92% | 0 / 2 / 98% |
| Trades down 3% or more, middle | 2 | 2 |

- **A losing month would not disprove it, and a winning month would not prove it.**
- **The two accounts will usually be close.** Middle difference: the switch behind by $18. It finished ahead in
  22% of months; in its worst twentieth it was behind by $451 or more.
- **What 28 days can settle:** delay and price of the fill against the line on 34 coins, spread paid on the exit,
  refused orders, and whether live alerts match the replay.

---

## 7. Test against live: known differences

| | History | Live | Likely effect |
|---|---|---|---|
| Touch | Lowest trade of the minute | Middle of bid and ask | Live misses the thinnest wicks |
| Entry price | The line exactly, plus flat cost | Market order about 1 s later | Section 5; unmeasured in a crash |
| Same-minute coins | Random order | First to touch gets the slot | **Unmeasured. Could go either way** |
| Same coin twice | TVB-56 allowed two slots in one coin | Refused | Measured: +41.6 to +40.6% and +32.1 to +28.6%, no switch |
| Hold | 10 to 11 minutes from the alert minute | 10 minutes from the fill | Small |
| Spread | Flat 0.025% | Whatever the book shows | **Too kind in a crash** |
| Swap, funding | Not counted | Charged hourly by MyFundedPerps | Tiny at a 10-minute hold |
| Outages | None | Reconnects, restarts, refused orders | Missed trades; a dead program leaves a trade open |
| Coins | 34 listed today | The same 34 | **Survivors only** |

---

## 8. What has already been wrong

- **"92% pass, 0% fail" for Sandbox 7.** Coins in the same minute had been taken in alphabetical order. In
  random order it was 56% / 43%.
- **The 10% stop in TVB-55** (drawdown 15.1% to 5.4%). Every stop was filled 1 point past its price and freed
  slots were not refilled. Followed by the minute: 14.4% to 9.6%, and the crash day hardly helped.
- **"The model ended the December 4 crash up about $600."** That was 347 trades across 173 coins with no slot
  limit, after being $2,613 down. Three slots on the 34 coins ended near zero.
- **The model's first live inputs** lost most of its sorting on history; the version that brought it back was
  picked out of five on the same 155 days.
- **The first draft of this document's pooled numbers** took the cost off twice. Fixed before use.
- **"Five sandbox keys."** The general docs' wording was read as covering sandbox keys. There is one.

---

## 9. Where I would look first

Ordered by how much each could change the decision.

1. **Is the three-slot benefit real or an accident of ordering?** It turns -0.018% into +0.129%. In a crash the
   coins that touch first may be the worst ones. One-minute bars cannot show it; trade-by-trade data can.
2. **Why does a late fill hurt only the trades the slots take?** (4.5) If nobody can explain it, something may be
   wrong in the replay.
3. **Crash costs.** Rerun the liquidation days with 0.5%, 1% and 2% a round trip.
4. **The switch rests on one day.** Its first wave closing 3% down may never repeat.
5. **Survivors.** The 34 coins are listed in December 2026 because they lived. Buying drops is the trade that
   flatters most. Coins that MyFundedPerps or Binance dropped are the missing test.
6. **Replay against live.** Nobody has replayed December 19 to 22 on Binance bars and matched it, alert by
   alert, to what Sandbox 5 logged. This needs no new theory and tests the whole chain.
7. **A quiet downtrend.** Is the profit a bounce, or just a rising market? Compare with buying the same coins
   at random moments for ten minutes.
8. **Real accounts later.** MyFundedPerps lists "cross-account coordination" as prohibited without defining it,
   and caps one user's size in a coin. Fine in the sandbox; check before two real accounts share a signal.

---

## 10. What to prove

**Do not grade the idea. Rebuild it and see if the same numbers come out.** Write your own code from sections 2
and 3. Do not import `spike_fade_switch.py`, `spike_fade_unseen.py` or `spike_fade_deploy_check.py` until your
own numbers exist. Raw bars: `data/binance_um` (June 2026 on), `data/binance_um_2025_26`,
`data/binance_um_2024_25`.

| # | Claim | Counts as confirmed when your own code gives |
|---|---|---|
| 1 | July 2024 to May 2025 has 3,087 drops averaging +0.261% after 0.045% | Count within 1%, average within 0.01 points |
| 2 | July 2025 to May 2026 has 4,547 drops averaging -0.274%, and one day explains it | The same, and 2025-10-10 found without being told where to look |
| 3 | Three slots, 10% a trade: +41.5% / 3.8% and +30.3% / 14.4% (July 2025 to December 2026) | Return within 4 points, drawdown within 1.5 (the order is random) |
| 4 | The loss switch: +23.6% / 3.0% and +32.0% / 6.1% | The same |
| 5 | Nothing uses later information | Change every price after a moment; no line, alert or trade before it moves |
| 6 | Filling at the end of the minute halves or removes the account's profit | Same direction in all three periods, **with a reason why** |
| 7 | Shorts lose in the two blind years | Same sign in both |
| 8 | The replay matches live | December 19 to 22, ten coins: at least 90% of Sandbox 5's touches found, and the misses explained |
| 9 | The three-slot benefit survives a realistic order | On crash days, slots filled by true first touch from trade data |

Claims 8 and 9 have never been done and would add the most. Claims 1 to 5 are the proof that nothing is broken.

---

## 11. How to answer

For each claim: **confirmed**, **not confirmed** (both numbers side by side) or **could not check** (why). Then:

1. **Would any finding change a rule in section 2, or stop the start?** Name the rule and the number. If nothing
   qualifies, say so plainly. That is a full and acceptable answer.
2. **Everything else** goes in one list called "worth knowing, changes nothing".
3. **Better ideas** go in a separate list, each as a new sandbox version with its own rules written first. They
   do not replace these rules. Any period can be made to look better by a rule picked after looking at it, and
   no closed year is left to catch that.

**Limits.** Read only. Do not start, stop or change any program, place or cancel any order, connect to the server,
or change the rules. Do not merge the year folders. Put the answer in
`analysis/momentum/SPIKE_FADE_REVIEW_ANSWER.md`. The repository is public: no keys, account numbers, server
address or private links.

**The bar for starting.** This is simulated money meant to measure fills. A reason to hold it back is a bug, use
of later information, or a rule the program cannot carry out. "The edge might not be real" is already known and
is what the run is for.

---

## 12. Files and commands

| File in `analysis/momentum/` | What it does |
|---|---|
| `spike_fade_study.py` | `scanner_lines`, `detect`: the line and the alert |
| `spike_fade_scalp.py` | Timed exits |
| `spike_fade_unseen.py` | Fetches and builds the two closed years; TVB-55 |
| `spike_fade_switch.py` | The minute-by-minute account and the switches; TVB-56 |
| `spike_fade_deploy_check.py` | Exact live rules, pooled numbers, 28-day ranges; TVB-57 |
| `spike_fade_model.py`, `spike_fade_model_stress.py`, `spike_fade_accounts.py` | The model and its stress tests |
| `spike_fade_sandbox.py`, `spike_fade_arms.py`, `spike_fade_model_arm.py` | The live sandbox programs |
| `results/tvb53*` to `results/tvb57*` | The numbers quoted here |

    uv run python -m analysis.momentum.spike_fade_unseen run --period unseen          # TVB-55
    uv run python -m analysis.momentum.spike_fade_switch                              # TVB-56, days already seen
    uv run python -m analysis.momentum.spike_fade_switch --period reserve             # TVB-56, the blind year
    uv run python -m analysis.momentum.spike_fade_switch --checks                     # late fills, best days
    uv run python -m analysis.momentum.spike_fade_deploy_check                        # TVB-57
    uv run python -m analysis.momentum.spike_fade_arms_report                         # Sandbox 3 to 5, from the logs

| Commit | What |
|---|---|
| `09af3ff`, then `2f5fd79` | TVB-55 rules, then its result |
| `a1b1ea9`, then `e970f23` | TVB-56 rules, then its result |

The rules commits come before the downloads; the file dates in the year folders can be checked against them.

---

## 13. The new switch in numbers, and the model rebuild checked (TVB-58, 2026-12-23)

`spike_fade_amended_switch.py`. Live rules, one trade a coin, after 0.045%. True order of touches on the eleven
liquidation days, random elsewhere. Written apart from the review's code. **All of it is hindsight: the new switch
was designed after both years had been read.**

### 13.1 Return and drawdown, 10% a trade

| | Jul 2024 to May 2025 | Jul 2025 to Dec 2026 |
|---|---|---|
| No switch (Sandbox 8) | +39.3% / 4.3% | +32.9% / 12.2% |
| First switch (replaced) | +22.2% / 2.8% | +27.4% / 12.7% |
| **New switch (Sandbox 9)** | **+20.7% / 3.2%** | **+28.3% / 5.9%** |

- The review's own code gives +21.1% / 3.1% and +29.1% / 5.9% (it lets one coin hold two slots).
- In random order the new switch gives the same drawdowns: 3.2% and 5.9%. The coins in the slots no longer matter.
- **Corrected 2026-12-23 (TVB-60, Codex C1):** they no longer matter for WHEN the switch trips. They still
  decide what the account loses before it trips: 13.3 below.

### 13.2 Is 3% still touchy?

| Switch at | Jul 2024 to May 2025 | Jul 2025 to Dec 2026 | 2025-10-10: bad readings in hand before the collapse |
|---|---|---|---|
| 2% | +17.0% / 3.3% | +30.8% / 4.4% | 22 |
| 2.5% | +19.4% / 3.2% | +28.9% / 5.7% | 20 |
| **3%** | +20.7% / 3.2% | +28.3% / 5.9% | **13** |
| 3.5% | +22.2% / 2.9% | +33.8% / 5.8% | 8 |
| 4% | +22.9% / 4.3% | +35.8% / 4.6% | 6 |
| 5% | +26.6% / 4.3% | +36.8% / 4.6% | **0** |
| 6% | +26.8% / 4.3% | +29.3% / 12.2% | 0 |

- **Much less than before.** The first switch hung on one coin and 0.2 of a point. This one had 13 coins over the
  line on that day.
- **Do not move it to 5%.** It is the best row on one-minute bars and would have missed the crash live: read on
  the book as the program will, no coin was 5% down in time. The bar replay trips on ONDO (-5.16%; book -4.96%).
- The last column is read on every trade of that day, the way the program will: middle of the book to middle.
- **The time margin was 8 minutes 41 seconds.** First bad reading 21:03:57 UTC, first touch of the collapse
  21:12:38. A crash whose first wave comes less than ten minutes before the fall gets past any setting.
- Over the eleven days the book reading trips on 100 drops, the bar reading on 116, both on 98. Live will switch
  off slightly less often than the replay.
- **Corrected 2026-12-23 (TVB-60, Codex C2):** read at the trade that crossed the line, not the last trade of
  that millisecond, it is 101 and 99 (275 of 578 touches had a later trade in the same millisecond). The 13
  and the 0 in the last column do not change. And the last sentence above does not follow from these counts:
  a second bad reading while the switch is on only moves its end.

### 13.3 The prop account, opened on every day (pass / fail in %, middle days to pass)

| | Jul 2024 to May 2025, 2 x room | 4 x room | Jul 2025 to Dec 2026, 2 x room | 4 x room |
|---|---|---|---|---|
| No switch | 100 / 0, 64 days | 75 / 25 | 73 / 18, 75 days | 67 / 26 |
| First switch | 100 / 0, 99 days | 81 / 19 | 71 / 19, 78 days | 64 / 28 |
| **New switch** | **100 / 0, 102 days** | 81 / 19 | **90 / 0, 86 days** | 67 / 25 |

- At 2 x room no account opened on any of these days failed with the new switch. **That is one crash avoided, not
  many**: neighbouring days share most of their trades.
- At 4 x room no switch helps. The size is the risk there.

**Added 2026-12-23 (TVB-60, Codex C1): the row above used two orderings of the alerts that share a minute.
With eight, one fails.** New switch, July 2025 to December 2026, 2 x room, 459 start days
(`results/tvb60_slot_order.json`):

| Ordering | Passed | Failed | Still open |
|---|---|---|---|
| 0 and 1 (the two used above) | 417, 408 | 0, 0 | 42, 51 |
| 2, 4, 5, 6, 7 | 406 to 415 | 0 | 44 to 53 |
| **3** | **308** | **101** | 50 |

- All 101 failures are one moment, 2026-08-22 05:11 UTC: 22 coins alerted in one minute, and that draw put
  DOGE, WLD and XLM in the three slots. The switch cannot help there: its first reading comes ten minutes
  after the first alert, and the wave was over in two.
- With that morning's alerts in the order the trade tape shows, the bar replay fails it in none of the
  eight. On the tape's own prices the three touched first (NEAR, SUI, 1000SHIB) took a fresh account to a
  low of $9,562. Of all 1,540 sets of three among the 22 coins, 132 to 169 touch $9,500
  (`results/tvb60_triples.json`; receipt, section TVB-60).
- **So "none failed" is a statement about seven draws of eight on one morning, not about the rule.** No
  failure odds are claimed in either direction. July 2024 to May 2025 has no failure in any ordering.

### 13.4 What a 28-day run should look like (replaces the switch column of section 6)

786 start days, true order.

| After 28 days, on $10,000 | No switch (Sandbox 8) | New switch (Sandbox 9) |
|---|---|---|
| Profit, middle (5% to 95%) | +$226 (-$191 to +$880) | +$159 (-$163 to +$533) |
| Months that lost money | 15% | 20% |
| Worst month | -$675 | -$285 |
| Average trade, middle (5% to 95%) | +0.13% (-0.12 to +0.40) | +0.11% (-0.12 to +0.27) |
| Trades, middle (5% to 95%) | 153 (104 to 233) | 142 (88 to 227) |
| First account passed / failed / still open | 4 / 4 / 91% | 0 / 1 / 99% |

- **Added 2026-12-23 (TVB-60):** every "failed" in the new switch's column is the one morning of 13.3
  (2026-08-22) under one of the four orderings this table used.
- **Expect Sandbox 9 to look worse.** It finished behind in 73% of months and ahead in 19%; middle difference -$44.
  That is what the insurance costs. It is not a reason to drop it, and beating Sandbox 8 is not a proof of it.

### 13.5 The model rebuild (answer section 4.2)

Checked against the forecasts this project saved in TVB-56, before the review was written.

| | Jul 2024 to May 2025 | Jul 2025 to May 2026 | Jul 16 to Dec 17 2026 |
|---|---|---|---|
| Alerts given the same yes or no | 88% | 91% | 91% |
| Picked / skipped drops, this project's code | +0.371 / +0.023 | -0.479 / +0.121 | +0.112 / -0.047 |
| Picked / skipped drops, the review's code | +0.373 / +0.010 | -0.476 / +0.109 | +0.134 / -0.086 |
| Picked less every drop, this project's code | +0.035 to +0.190 | -0.512 to +0.023 | -0.005 to +0.120 |
| 2025-10-10: drops picked, of 136 | | 123 (review 126) | |

- **The rebuild is right.** On the first year none of 60 scrambled copies sorts as well under this project's code
  (the review: 1 of 60).
- **Two lines in the answer need a correction.** (a) The model HAD been run on July 2024 to May 2025, in TVB-56
  (+26.0% / 5.8%; drops only +28.1% / 3.8%). What is new is reading how it sorts the drops there. (b) "Beats every
  drop: yes" on July to December 2026 does not survive a second build: the range touches zero.
- Without its best five days the first year's gain over every drop also touches zero (-0.009 to +0.124).
- **Nothing changes for the plan.** The model sorts drops in calm markets, picked 9 in 10 of the crash drops, and
  did not raise the three-slot account.
- Section 4.1 was read again from the copied logs: balances, 18 trades, the ZEC short and the averages agree.

    uv run python -m analysis.momentum.spike_fade_amended_switch switch     # 13.1 to 13.4
    uv run python -m analysis.momentum.spike_fade_amended_switch tape       # 13.2, last column
    uv run python -m analysis.momentum.spike_fade_amended_switch model      # 13.5
