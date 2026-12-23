# Buying the drops: the review answer

Written 2026-12-22 in answer to `SPIKE_FADE_REVIEW_PACKET.md`, in the order its section 11 asks for.

- **Whose numbers.** Every number marked "mine" comes from code written for this review from sections 2 and 3
  of the packet (`analysis/momentum/review/`), before the project's replay code was opened. The project's code
  was read afterwards for claim 5 only, and its saved alert tables were compared with mine row by row.
- **What was touched.** Nothing was started, stopped or traded. No account was contacted. The server was
  not contacted for the review itself; on 2026-12-23, on the owner's word, the Sandbox 6 and 7 log folder was
  copied from it once, read only, for the section on the model. The year folders were not merged (they are
  joined in memory). New data: public Binance archive files, about
  1.2 GB, in `data/review_rebuild/` (not in the repository). For December 22 only, a few minutes of
  TradingView's Binance bars around each touch.
- **Reading the tables.** "x% / y%" is account return / drawdown. Ranges in brackets are 5% to 95%.

Contents: the short version. Claim by claim. 1 would any finding change a rule or stop the start. 2 worth
knowing, changes nothing. 3 better ideas. 4 the model and the Sandbox 6 and 7 logs (added 2026-12-23). What
was not checked. How to rerun.

---

## The short version

- **Claims 1, 2, 3, 5, 6 and 7 are confirmed.** My alerts are the project's alerts: same coin, bar, minute and
  result on all 21,177 rows the two builds share.
- **Claim 8, never done before: confirmed.** All 65 touches Sandbox 5 logged from December 19 to 22 are in
  the replay, and the line the live program computed equals mine on 3,220 coin-bars. (December 22 was added
  on the 23rd, when its archive day was published.)
- **Claim 9, never done before: the three-slot benefit survives the true first-touch order when there is no
  switch.** +39.7% / 4.3% and +34.5% / 12.2%, against +41.6% / 3.7% and +31.0% / 14.3% in random order.
- **The same test does not confirm the loss switch.** In the true order on 2025-10-10 the three slots held ETH,
  UNI and AAVE, which closed 0.5%, 2.8% and 2.6% down. The 3% switch never tripped. July 2025 to December
  2026: +27.6% / 12.7%, against the packet's +32.0% / 6.1%.
- **Nothing found is a bug or a use of later information.** One build item: the timed exit stops trying after
  four refused closes.
- **The "unexplained point" about late fills (packet 4.5) has an explanation**, and it is not a fault in the
  replay.
- **Added 2026-12-23, section 4: the model and the Sandbox 6 and 7 logs.** The arms do what is written
  (all 65 live forecasts reproduce). Both accounts are down after 18 trades, on one short that ran 10%
  against them. On history the model sorted the drops in two of three periods and picked almost every drop
  of the 2025-10-10 crash. (Corrected 2026-12-23: this line said one of the two periods was "never seen
  before". The project had run the model on it in TVB-56; see the correction in 4.2.) In the three-slot account, buying every drop
  made as much or more in two of the three periods. The shorts the model picks lost in all three.

---

## Claim by claim

| # | Claim | Verdict | Packet | Mine |
|---|---|---|---|---|
| 1 | Jul 2024 to May 2025: 3,087 drops, +0.261% | **Confirmed** | 3,087, +0.261% (+0.116 to +0.411) | 3,087, +0.261% (+0.111 to +0.420) |
| 2 | Jul 2025 to May 2026: 4,547 drops, -0.274%, one day explains it | **Confirmed** | 4,547, -0.274% (-0.967 to +0.169) | 4,547, -0.274% (-0.991 to +0.161). Worst day found by sorting days: 2025-10-10 |
| 3 | Three slots, 10% a trade | **Confirmed** | +41.5% / 3.8% and +30.3% / 14.4% | +41.6% / 3.7% and +31.0% / 14.3% |
| 4 | The loss switch | **Confirmed as a replay** (random order). Its second pair does **not** survive claim 9 | +23.6% / 3.0% and +32.0% / 6.1% | Random order: +22.6% / 2.9% and +31.8% / 6.3%. True order: +22.6% / 2.8% and +27.6% / 12.7% |
| 5 | Nothing uses later information | **Confirmed**, on the project's own code | - | 18 of 18 and 8 of 8 test cases unchanged |
| 6 | A fill at the end of the minute halves or removes the profit | **Confirmed, with a reason** | +41.7 to +22.1, +13.4 to -4.2, +16.6 to -0.5 | +41.6 to +22.1, +12.8 to -4.7, +16.8 to -0.4 |
| 7 | Shorts lose in the two blind years | **Confirmed** | -0.078% (-0.179 to +0.013), -0.105% (-0.211 to -0.010) | -0.078% (-0.181 to +0.016), -0.105% (-0.214 to -0.009) |
| 8 | The replay matches live | **Confirmed** | at least 90% of touches found | 65 of 65 found, 62 in the same minute |
| 9 | The three-slot benefit survives a realistic order | **Confirmed with no switch. Not confirmed for the loss switch** | Three-slot average trade +0.129% | +0.134% in the true order, +0.133% in random order |

### Claims 1 to 4 and 7: the rebuild

- **Same alerts.** Against the project's saved tables, 34 coins: 6,128 of 6,128 alerts (Jul 2024 to May 2025)
  and 8,774 of 8,774 (Jul 2025 to May 2026) are the same coin, side, bar and minute, and the results agree to
  rounding error.
- **Two extra alerts in June to December 2026:** 3,431 drops against 3,429. They are BCH and BNB on
  2026-06-01 at 01:00 and 01:30 UTC. They exist only when the two year folders are joined, because the 20-bar
  range then reaches back into May 31. Pooled: 11,065 drops, -0.018%, the packet's number.
- **Claim 2, found without being told.** Sorting days by their summed result puts 2025-10-10 first: 136
  drops averaging -12.63%, a sum about 29 times the next worst day's. Without it the period averages +0.107%.
- **"10% a trade" means 10% of the current balance.** With a fixed $1,000 the same replay gives +35.1% / 3.3%
  and +27.6% / 13.6%. The packet's numbers are the compounding ones.
- **The hold table in 4.8** comes out the same to two decimals in all three periods.

### Claim 5: later information

- **Test.** Pick a moment, multiply every price after it by a random factor between 0.5 and 1.5, rebuild.
- **Alerts** (the project's `detect` and `scalp_outcomes`, six coins, three moments each): 2,730 alerts before
  the moment. Bar, minute, line and entry price are unchanged for every one of them, and so is the ten-minute
  result of every alert whose ten minutes ended before the moment: 18 of 18 cases. Alerts after the moment
  changed in 18 of 18, so the test can fail.
- **Account** (the project's `play`, both tables, with and without the loss switch): 10,071 trades before the
  moment, unchanged in 8 of 8 cases.
- My own code passes the same test.

### Claim 6: why a late fill hurts only the trades the slots take

**Finding.** It is selection, not a fault. The slots mostly take lone wicks, where waiting for the end of the
minute costs money. They mostly skip drops in the middle of a slide, where waiting saves money.

**Mechanism.** For any drop, "late less line" is simply how far the alert minute closed from the line.

- The minute closes back **above** the line (a wick): the late buyer pays more. Worse.
- The minute closes **below** the line (still falling): the late buyer pays less. Better.
- Over every drop the two cancel, which is why the packet saw +0.269% against +0.261%.
- A slot is usually free only when a drop comes alone, and lone drops are mostly wicks. Drops that find the
  slots full come in crowded minutes, mid-slide.

| Period | Taken: late less line | Taken: alone in their minute | Taken: minute closed back above the line | Skipped: late less line | Skipped: alone | Skipped: closed back above |
|---|---|---|---|---|---|---|
| Jul 2024 to May 2025 | -0.104 | 65% | 63% | +0.105 | 4% | 49% |
| Jul 2025 to May 2026 | -0.089 | 65% | 69% | +0.145 | 5% | 48% |
| Jun to Dec 2026 | -0.112 | 62% | 70% | +0.023 | 6% | 56% |

- About 0.1 of a point a trade, on 1,400 to 1,900 trades at 10% of the balance, is the 17 to 20 points of
  return that go missing.
- **By depth.** Alert minutes that went less than 0.05% through the line: +0.196% at the line, -0.020% late
  (first year). Minutes that went 1% or more through it: +0.527% at the line, +1.419% late.
- **Live.** The 45 matched live buys were filled 0.068% better than the line on average (middle +0.003%),
  0.72 s after the touch. Live fills are at the line, not at the end of the minute.

### Claim 8: the replay against Sandbox 5

All 65 touches in the Sandbox 5 log (45 buys, 20 shorts) fall between December 19 17:25 UTC and December 22
20:28 UTC. The program was started on December 19 at 15:28.

- **The line.** My formula on Binance archive bars against the line the program logged, ten coins: 3,220
  coin-bars, largest difference 0.00000000000002%. Two other ways of reading "normal range" do not match, so
  this pins the definition: each bar's true range is divided by the close before it.
- **Live touches found by the replay:** 65 of 65 (45 buys, 20 shorts). None missed.
- **Same minute:** 62 of 65. The other three:
  - SHIB and DOGE, December 20 21:37: the replay's alert minute is 21:37, live touched 0.2 s into 21:38.
  - AVAX, December 21 08:45 bar: a 4-second wick of 46 trades at 08:56:59 that the middle of the book did not
    follow. The middle crossed 149 s later and live touched 0.13 s after that.
- **How fast live sees a touch.** After the first trade through the line: middle 0.18 s, slowest tenth 4.0 s.
  After the middle of the book (rebuilt from trades) crossed: middle 0.10 s, slowest tenth 1.0 s.
- **The other direction: replay drops live never saw.** 5 of 50, one in ten, all on December 20:

| Bar (UTC) | Coin | Trades through the line | Lasted | Depth | Replay credits |
|---|---|---|---|---|---|
| Dec 20 03:00 | ETH | 25 | 1 s | 0.011% | +0.34% |
| Dec 20 03:00 | SOL | 20 | 2 s | 0.042% | +0.35% |
| Dec 20 21:30 | PEPE | 16 | 2 s | 0.038% | +0.84% |
| Dec 20 22:30 | PEPE | 185 | 1 s | 0.369% | +1.06% |
| Dec 20 22:30 | DOGE | 10 | 1 s | 0.068% | +0.66% |

  - None is a feed outage or a coin already held. All are one- or two-second wicks the middle of the book
    never reached.
  - The replay credits these five with +0.65% each after costs, against +0.15% for the 45 it shares with live.
- **Same trade, live against replay.** 45 buys in 10 quarter-hours: live +0.213% before fees, replay +0.196%
  before costs. Correlation 0.84. 20 shorts in 3 quarter-hours: live -0.078%, replay -0.253%, filled 0.15%
  better than the line 2.4 s after the touch.
- **Exits.** All 66 closes were accepted at the first try.
- **December 22 was first checked on TradingView's Binance bars** (`rb_tv_dec22.py`), before the archive had
  the day: 17 of 17 touches through the logged line in the minute live touched. The archive run above agrees.
  TradingView's bars against the archive, December 20: 15 ETH bars the same in every value; a whole day of ETH
  and of PEPE the same open, high, low and close; ETH's volume 0.03% lower on TradingView, not chased.

### Claim 9: the true order on liquidation days

**Data.** Every trade on Binance for each coin with a drop on the eleven liquidation days: 263 coin-days, 595
drops. The first trade through the line falls inside the replay's alert minute for 595 of 595.

**A. The packet's replay, only the same-minute order changed.** $1,000 a trade, three slots, each day alone.

| Day | Drops | Random order, middle | True order, first trade through the line | True order, middle of the book |
|---|---|---|---|---|
| 2024-08-05 | 60 | +$64 (+20 to +115) | +$8 | +$22 |
| 2024-12-09 | 49 | +$215 (+154 to +278) | +$196 | +$179 |
| 2025-02-03 | 56 | +$298 (+202 to +386) | +$236 | +$236 |
| 2025-04-07 | 7 | -$36 | -$37 | -$48 |
| 2025-09-22 | 68 | -$109 (-143 to -75) | -$106 | -$103 |
| **2025-10-10** | 136 | **-$1,045** (-1,103 to -645) | **-$639** | **-$692** |
| 2025-11-21 | 33 | +$15 (0 to +32) | +$23 | +$8 |
| 2026-01-31 | 111 | +$175 (+145 to +205) | +$141 | +$116 |
| 2026-02-05 | 4 | -$39 | -$39 | -$36 |
| 2026-08-19 | 5 | +$21 | +$21 | +$20 |
| 2026-12-04 | 66 | +$43 (+9 to +91) | +$33 | +$66 |
| **All eleven** | 595 | **-$398** | **-$164** | **-$231** |
| Without 2025-10-10 | 459 | +$647 | +$475 | +$461 |

- **On the crash day the true order lost less** than the middle of random orders, near the kind end of them.
- **On the ten other days it earned about a quarter less.** The coins that touch first there are somewhat
  worse than the ones that follow: first three to touch +0.36% a trade, later ones +1.28%.
- Every drop on 2025-10-10 at $1,000 each would have been about -$17,000. Three slots keep nearly all of it
  out in any order.

**B. The whole account,** 10% of the balance, true order on those eleven days, random elsewhere:

| Span | Version | Random order | True order on the eleven days |
|---|---|---|---|
| Jul 2024 to May 2025 | No switch | +41.6% / 3.7% | +39.7% / 4.3% |
| | Loss switch 3% | +22.6% / 2.9% | +22.6% / 2.8% |
| Jul 2025 to May 2026 | No switch | +12.8% / 14.3% | +15.5% / 12.2% |
| | Loss switch 3% | +19.0% / 3.6% | **+12.5% / 12.7%** |
| Jul 2025 to Dec 2026 | No switch | +31.0% / 14.3% | +34.5% / 12.2% |
| | Loss switch 3% | +31.8% / 6.3% | **+27.6% / 12.7%** |

**C. On the trade tape with real bid and ask.** Buy at the ask 1 s after the middle of the book crosses, sell
at the bid ten minutes after the fill, 0.02% commission, three slots, one trade a coin.

- Eleven days: -$191 (1 s delay), -$240 (4 s). With the loss switch: -$698. It sat out the bounces of
  2024-08-05, 2024-12-09 and 2025-02-03 and did not help on 2025-10-10 (-$640 against -$618).
- The same 578 drops, average: -2.220% in the packet's way (line, flat cost), -2.238% on the tape at 1 s,
  -2.120% at 4 s. Without 2025-10-10: +0.984%, +1.061%, +1.183%.
- Spread at the buy on those days: middle 0.052%, worst tenth 0.31%, worst 2.25%.
- Bid and ask here are rebuilt from trades, not read from the book, and size is assumed to fill at the top.

---

## 1. Would any finding change a rule in section 2, or stop the start?

**Nothing found stops the start by the packet's bar.** No replay bug. No use of later information (claim 5).
The line, the touch, the market entry and the timed exit are things the live code is seen doing (claim 8).

Two findings touch a rule. Both are the owner's call.

### (a) Sandbox 9: "after any trade closes 3% or more down after costs, no new buy for 24 hours"

**Finding.** The evidence that 3% is the size that protects does not hold in the true order.

**Mechanism.** Packet 4.3 says the first wave on 2025-10-10 "closed 3% to 4% down before the collapse at
21:12, so a 3% rule is tripped in time". Most of the wave did. The three coins holding the slots did not.

| Touched (UTC) | Coin | Closed | |
|---|---|---|---|
| 20:52:52 | ETH | -0.5% | slot 1 |
| 20:52:57 | UNI | -2.8% | slot 2 |
| 20:53:54 | AAVE | -2.6% | slot 3 |
| 20:53:55 to 20:53:59 | SHIB, BTC, ARB, ENA, XLM, TRUMP, ADA, WLD, ONDO | -0.4% to -5.2%, seven of nine at -3% or worse | skipped, slots full |
| 21:12:38 | SOL | -10.9% | slot 1 |
| 21:12:39 | BNB | -10.6% | slot 2 |
| 21:12:49 | DOGE | -38.6% | slot 3 |

- No held trade closed 3% down, so the switch was never tripped. Day at $1,000 a trade: -$639 with no switch,
  -$672 with it (it only blocked a +3.3% trade at 21:48).
- On the tape the same three: ETH -0.31%, UNI -2.87%, AAVE -2.51%. The middle-of-book order picks the same
  three coins.
- **Why the packet's number differs.** ETH and UNI alerted a minute before the crowd, so every order takes
  them. In the random-order replay the third slot goes to one of ten coins that alerted in minute 20:53, and
  seven of the ten closed 3% or more down. About two orders in three trip the switch (day about -$100). One
  in three does not (day about -$1,080). The packet's 6.1% drawdown and its $312 for the day both come out
  of that mix: across random orders the switch's drawdown runs from 5.6% to 18.0%.
- **How fine the margin is.** AAVE was first by one second. SHIB, BTC and ARB touched within the next two
  seconds, which is inside the live program's own delay. Of those four, three closed less than 3% down.

**The numbers, July 2025 to December 2026.**

| | Return / drawdown |
|---|---|
| Packet, loss switch | +32.0% / 6.1% |
| Mine, loss switch, random order | +31.8% / 6.3% |
| Mine, loss switch, true order on the eleven days | **+27.6% / 12.7%** |
| Mine, no switch, same true order | +34.5% / 12.2% |

- On that span the 3% switch then costs 7 points of return and takes no drawdown off.
- On July 2024 to May 2025 nothing changes: +22.6% / 2.8% against +22.6% / 2.9%.
- **At section 2's size the simulated account fails that day in both versions.** The size is 2 x the room, and
  SOL, BNB and DOGE together lost 60% of one trade's size, which is 1.2 x the room at any balance. This is
  arithmetic on the three trades, not a rebuild of section 6.

**What it does not show.** That a loss switch cannot work. A 2% or 2.5% switch trips on UNI's -2.8% in either
order (section 3). It shows the margin: 0.2 of a point, on one coin, on one day.

**Effect on the start.** None on Sandbox 8. Sandbox 9's rule can be carried out exactly as written. What
changes is what packet section 1 ("cut the drawdown from 14.4% to 6.1%") and 4.3 ("Why 3%") can claim, and
what the two accounts should be expected to show against each other in a crash like that one: on the measured
order, the same loss, not a smaller one.

If a change is wanted, 3.1 and 3.2 below are two ways. Each is a separate version, not an edit of Sandbox 9.

### (b) The exit: "market sell 10 minutes after the entry fill, win or lose"

**Finding.** The close code the new program would reuse does not keep trying.

- `close_now` in `spike_fade_sandbox.py` (lines 718 to 761) sends the market close at most four times,
  waiting up to 20 seconds for each. Then it logs `close_failed`, prints "close it by hand" and stops.
- The trade then stays open with no exit and keeps one of the three slots (`spike_fade_model_arm.py`, lines
  366 to 367) until someone closes it or restarts the program.
- **It has not happened.** All 66 closes in the Sandbox 5 log were accepted at the first try.
- **When it would matter** is a fast market. The venue's documentation says a market order is refused when
  its fill would pass the account's maximum slippage from the expected price sent with it. That was read from
  the documentation by a helper, not tested here.
- This is the one place where "win or lose" is not what the code does. The new program is not written yet,
  so it is one line for the build list (keep retrying until flat, and log each try), not a reason to hold the
  start.

---

## 2. Worth knowing, changes nothing

**The same-minute order**

- **It can move the result a long way.** If every tie went to the worst coin: +22.2%, -3.5% and +2.5% on the
  three periods. To the best coin: +64.9%, +31.0% and +32.4%. Random: +41.6%, +12.8% and +16.8%.
- **The true order is known on eleven days only.** Everywhere else it is still random.
- **Touch order and result, eleven days:** 548 drops in 62 crowded minutes, rank correlation +0.07 (without
  2025-10-10 +0.12). First to touch is slightly worse on bounce days and slightly better on the crash day.

**Live against replay**

- **Live does not see about one replay drop in ten** (5 of 50). The price feed gives at most one book
  snapshot per 150 ms, and a one-second wick of trades need not move the middle of the book.
- **On bar data the shallowest alerts are average, not bad.** Less than 0.05% through the line: 17% to 19% of
  drops, +0.196%, +0.115% and +0.179% at the line. So missing them should cost trades more than quality. The
  five live ones were credited +0.65%, which leans the other way. Ten quarter-hours is too few to say.
- **Where live and replay share a trade they agree:** +0.213% against +0.196% on 45 buys.

**Costs and the crash**

- **Liquidation days at a higher round-trip cost,** true order, no switch:

| Cost on those eleven days | Jul 2024 to May 2025 (42 trades) | Jul 2025 to Dec 2026 (72 trades) |
|---|---|---|
| 0.045% | +39.7% / 4.3% | +34.6% / 12.2% |
| 0.5% | +37.1% / 4.5% | +30.2% / 13.1% |
| 1% | +34.3% / 5.0% | +25.6% / 14.2% |
| 2% | +28.7% / 6.4% | +16.8% / 16.5% |

- **Measured from trades, the whole live-like trade came out level with the flat-cost replay on those days**
  (claim 9, part C), although the spread at the buy was about double the flat 0.025% in the middle and 0.31%
  in the worst tenth. The worst single spread was 2.25%.
- **Packet 4.2's "$900" for 2025-10-10** is an average over random orders (mine: $920). The middle order
  loses $1,045 (5% to 95%: $645 to $1,103). With the loss switch: $397 on average, $112 in the middle, because
  the day is either about $100 or about $1,080.

**Is it just a rising market? (packet 9.7)**

- Buying the same coins on the same days at every minute, for ten minutes, loses the cost: -0.062%, -0.061%
  and -0.063%.
- Drops less that: +0.323 (+0.175 to +0.481), -0.213 (-0.929 to +0.222) and +0.134 (+0.044 to +0.227).

**Small things**

- **One trade a coin** changes little: +41.1% / 3.7% and +29.7% / 14.3% with no switch.
- **The loss switch on the blind year** costs what the packet says: +22.6% against +41.6%.
- **My pause runs one minute longer** than the project's (from the minute after the close). No effect on any
  number above.

**For the build** (read from the venue's documentation and the live code by a helper; not tested here)

- An order too small for a coin's minimum size is dropped after the touch is logged. The replay counts that
  trade.
- Order ids must be unique for the user: Sandbox 8 and 9 need prefixes that differ from each other, not only
  from the running programs.
- A refused connection (HTTP 429) carries a reason in its body that the code does not read.
- The venue passes an account on equity with open profit; the program counts closed trades. The documentation
  lists 59 crypto markets; the code trades 34. Both are questions for the owner, not faults.
- "High-frequency trading", "exploiting stale or delayed prices" and "cross-account coordination" are
  prohibited and undefined. Sandbox only for now (packet 9.8).

---

## 3. Better ideas

Each is a separate sandbox version. None replaces a rule in section 2. **Every number below was picked or
computed after looking at these periods, and no closed year is left to catch that.**

### 3.1 A loss switch at 2.5%

- **Rules.** Section 2 and Sandbox 9 exactly, with 2.5% in place of 3%.
- **What is known.** True order on the eleven days, return / drawdown (middle of 40 orders):

| Switch size | Jul 2024 to May 2025 | Jul 2025 to Dec 2026 |
|---|---|---|
| None | +39.7% / 4.3% | +34.6% / 12.2% |
| 2% | +19.3% / 3.2% | +29.1% / 5.1% |
| 2.5% | +21.4% / 3.0% | +31.3% / 5.7% |
| **3% (Sandbox 9)** | +22.6% / 2.8% | **+27.6% / 12.7%** |
| 4% | +26.4% / 4.3% | +31.8% / 12.7% |
| 5% | +32.8% / 4.3% | +32.7% / 12.7% |

- **Against it.** It works because UNI closed 2.8% down on one day. The packet already counts twenty-three
  switch settings looked at on those days; this is a twenty-fourth.

### 3.2 A loss switch that reads every alert, not only the three it holds

- **Why.** The switch missed the crash because it saw 3 of about 30 coins. The program already logs the
  alerts it skips; it can follow each for ten minutes without trading it.
- **Rules.** Section 2. After any alert, taken or skipped, would have closed 3% or more down after costs (in
  at the middle of the book at the touch, out at the middle ten minutes later), no new buy for 24 hours.
- **What is known.** Run once at 3% and 24 hours, nothing tuned, on the replay's result for each alert. Which
  coins hold the slots no longer matters:

| Span | Random order | True order on the eleven days |
|---|---|---|
| Jul 2024 to May 2025 | +20.7% / 3.2% | +21.1% / 3.1% |
| Jul 2025 to Dec 2026 | +28.6% / 5.9% | +29.1% / 5.9% |

- **Against it.** It is off more often (a drop closing 3% down came on 23 of 285 and 37 of 497 days with a
  drop), and on the blind year it gives up about half the return, as the packet's switch does.

### 3.3 Log what the skipped alerts would have made

- **Rules.** No trading rule changes. For every alert skipped because the slots were full: the touch time,
  the book at the touch, and the middle of the book ten minutes later.
- **Why.** Twenty-eight days would then measure, live and on 34 coins, the two things this review could only
  get from trade data on eleven days: who touches first, and whether first is better or worse.

### 3.4 Prior day, week and month lows (asked separately)

**The question.** In TVB-54, taking the prior day, week and month levels out of the model cut its average
from +0.060% to +0.017%. The new plan ignores levels. Is that a gap?

**Reading.** Not a gap in the rules. A gap in what is logged.

- **What the TVB-54 number measures.** How much the fitted model leaned on those inputs, on the 155 days it
  was fitted on. On the year it had not seen, the same model did not sort (packet 4.7). It says nothing yet
  about what a level is worth to a plain drop.
- **Plain drops, no model, split by where the line sits against the prior low.** Distance in normal 15-minute
  ranges: "short" is more than one above the low, "at" is within one, "past" is more than one below. Count and
  average after costs:

| Period | Level | Short of it | At it | Past it |
|---|---|---|---|---|
| Jul 2024 to May 2025 | Day | 1,272: +0.09 | 382: +0.08 | 1,431: +0.45 |
| | Week | 2,177: +0.13 | 150: +0.01 | 754: +0.63 |
| | Month | 2,437: +0.16 | 44: +0.04 | 544: +0.67 |
| Jul 2025 to May 2026 | Day | 1,717: +0.04 | 629: -0.00 | 2,201: -0.60 |
| | Week | 2,892: +0.04 | 204: -0.34 | 1,447: -0.90 |
| | Month | 3,407: -0.06 | 83: -0.81 | 1,018: -0.96 |
| The same without 2025-10-10 | Day | 1,704: +0.07 | 616: +0.05 | 2,091: +0.15 |
| | Week | 2,853: +0.10 | 194: -0.09 | 1,360: +0.15 |
| | Month | 3,331: +0.07 | 76: +0.10 | 968: +0.24 |
| Jun to Dec 2026 | Day | 1,311: -0.01 | 440: +0.13 | 1,680: +0.12 |
| | Week | 2,168: +0.05 | 167: -0.07 | 1,096: +0.13 |
| | Month | 2,200: +0.03 | 59: -0.10 | 1,172: +0.16 |

- **"At the level" shows nothing steady.** The sign flips between periods, and the weekly and monthly cells
  hold 44 to 204 drops.
- **"Already past the low" paid more in all three periods outside the crash,** and it is also where the crash
  sits: -0.60%, -0.90% and -0.96% with 2025-10-10 in. Bigger bounce and bigger disaster in the same group.
- The ranges overlap in the two later periods (day, without the crash: +0.01 to +0.30 past it against -0.02
  to +0.16 short of it). One definition was used, set before looking. All three periods had been seen.
- Only prior lows were tested. Not prior highs, and not full timeframe continuity.

**As a separate idea, not a rule change.**

- **Log only:** on every alert in Sandbox 8 and 9, record the distance from the line to the prior day, week
  and month low. No trade changes. Twenty-eight days would be the first unseen data on the question.
- **A later version, if the log points that way:** section 2, buying only when the line is more than one
  normal range past the prior day's low. It would need its own rules written first, and its own answer for
  the crash, which sits inside that group.

---

## 4. The model and the Sandbox 6 and 7 logs (added 2026-12-23)

Not in the packet's claims list. The owner asked for it before a final view on the model arms against the
drops-only plan. Same method: my own code first (`rb_model_live.py`, `rb_model_history.py`), the project's
code read only for the written rules, then compared.

### 4.1 Sandbox 6 and 7, live: 2026-12-20 23:01 UTC to 2026-12-23 16:30 UTC

65 alerts in 22 moments (a moment is one 15-minute bar and side). Both arms saw the same 65 and made the
same 65 forecasts. 18 trades each.

| | Sandbox 6 (2 x room) | Sandbox 7 (4 x room) |
|---|---|---|
| Balance of the simulated $10,000 | $9,926.98 | $9,843.33 |
| Trades in profit | 11 of 18 | 11 of 18 |
| The worst trade | -$104.83 | -$219.09 |
| Everything else together | +$31.81 | +$62.42 |

- **One trade is the result.** A ZEC short at 19:53 UTC on December 22, forecast +0.51%: ZEC ran 10% further
  up in the ten minutes. The model picked 4 of the 29 short alerts.
- **The program does what is written.**
  - The model file on the server is the file on the PC (same checksum).
  - All 65 logged forecasts are what that file gives (largest gap 0.000005%).
  - The logged inputs match my rebuild from the archive on the 61 touches through December 22, except one
    input on two touches: ONDO at 00:14 and 00:28 UTC on December 22 logged the prior day's level as
    "unknown". Just after midnight UTC the program does not yet have the day that just closed. Neither
    decision changes with the right level.
  - 18 of 18 entries and 18 of 18 timed exits were accepted at the first try. Fill against the line: 0.07%
    better on average (middle 0.01% better), worst 0.50% worse.
  - The price feed dropped 20 times, 177 seconds in all, two of them 61 seconds.
- **A log detail to fix, not a trading fault.** Inputs are logged to six decimals. From the logged inputs 27
  of 65 forecasts do not reproduce (by up to 0.30%, and one sits on the other side of the trade cut), because
  the trees split on the last binary digit of the hour's sine and cosine. With the hour put back at full
  precision all 65 match. Log the hour itself, or the inputs unrounded.

**The same alerts under each rule.** In and out at the logged book (buy at the ask, sell at the bid, ten
minutes), less the owner's fee of 0.02%. 64 of 65 alerts have a book ten minutes on.

| Rule | Alerts | Moments | Average | Moments in profit |
|---|---|---|---|---|
| Every alert | 64 | 22 | -0.095% | 13 |
| The model's picks | 26 | 13 | -0.276% | 9 |
| The model's picks without the ZEC short | 25 | 12 | +0.131% | 9 |
| The model's skips | 38 | 12 | +0.029% | 6 |
| Buy every drop, no model | 35 | 14 | +0.219% | 12 |
| Drops the model picked | 22 | 9 | +0.158% | 8 |
| Drops the model skipped | 13 | 7 | +0.324% | 5 |
| Every short | 29 | 8 | -0.474% | 1 |
| Shorts the model picked | 4 | 4 | -2.659% | 1 |
| Shorts the model skipped | 25 | 5 | -0.124% | 1 |

- Three days and 22 moments settle nothing about which rule earns more. 50 of the 65 alerts came on
  December 22.
- What it does show: the arms' loss so far is a short, and the drops-only plan never shorts.
- The replay reads the same alerts the same way (line fill, archive bars, 0.045%, 61 alerts): the model's
  picks -0.325%, buy every drop +0.131%.

### 4.2 The model on history, rebuilt week by week

**What was built.** The written rules only: the 23 inputs, the tree settings in the saved file, taught on
the 45 days before each cut, rebuilt every 7 days, an alert traded when the forecast is above 0.032%. Results
after 0.045%, line fill, scored on the 34 MyFundedPerps coins.

**The reading, written in the script before the first run.**

- "Sorts the drops": picked drops less skipped drops is above zero and beats at least 57 of 60 scrambled
  copies (the same model taught on results slid along its teaching alerts).
- "Beats buying every drop": picked drops less every drop has a 5% to 95% range above zero.
- Three periods, read separately.

**Two passes.** The first taught on the 34 coins only. It did not reproduce the project's sorting on the 155
days, and the number of coins taught on was the one known difference, so a second pass was added: taught on
every coin in the archive folder (147 and 173 coins), as the deployed file is. The reading was not changed.
The table is the second pass.

| | Jul 2024 to May 2025 | Jul 2025 to May 2026 | Jul 16 to Dec 17 2026 |
|---|---|---|---|
| Had the model been run on it | Yes (TVB-56, as an account; corrected, this said No) | Yes (TVB-55) | Yes, the arms were designed on it |
| Every drop, no model | 3,087: +0.261% | 4,547: -0.274% | 2,742: +0.059% |
| Drops the model picked | 2,133: +0.373% | 2,975: -0.476% | 1,812: +0.134% |
| Drops the model skipped | 954: +0.010% | 1,572: +0.109% | 930: -0.086% |
| Scrambled copies that sorted as well, of 60 | 1 | 37 | 1 |
| Picked drops less every drop | +0.112 (+0.040 to +0.190) | -0.202 (-0.515 to +0.031) | +0.075 (+0.013 to +0.139) |
| Sorts the drops / beats every drop | Yes / yes | No / no | Yes / yes by this code, not repeated by the project's (see the correction) |
| Shorts the model picked | 1,760: -0.055% | 2,236: -0.118% | 1,025: -0.071% |
| The model's picks, shorts included | 3,893: +0.180% | 5,211: -0.322% | 2,837: +0.060% |

The same three rules as a $10,000 account, 10% a trade, three slots, the middle of 60 same-minute orders:

| | Jul 2024 to May 2025 | Jul 2025 to May 2026 | Jul 16 to Dec 17 2026 |
|---|---|---|---|
| Every drop, no model (the Sandbox 8 trade) | +41.6% / 3.7% | +12.8% / 14.3% | +10.4% / 4.8% |
| Drops the model picked | +30.4% / 3.7% | +7.7% / 16.0% | +11.5% / 3.4% |
| The model's picks, shorts included (the Sandbox 6 and 7 trade) | +30.4% / 4.4% | +6.5% / 15.8% | +5.2% / 5.5% |

- **The project's numbers on the model reproduce.** Unseen year: 5,211 picks at -0.322% and 2,975 picked
  drops at -0.476%, against the receipt's 5,214 at -0.329% and 2,990 at -0.479%. The 155 days: 2,837 picks at
  +0.060%, picked drops +0.134% against skipped -0.086%, 1 scrambled copy of 60 as good; the receipt has
  2,864 at +0.060%, +0.115% against -0.044%, 1 of 60.
- **Correction, 2026-12-23, from the project's check of this section (packet 13.5).** Two things here were
  wrong or too strong. (a) The model HAD been run on July 2024 to May 2025: TVB-56 has it as an account
  (+26.0% / 5.8%; drops only +28.1% / 3.8%; receipt, TVB-56 table). I had read that table and still wrote
  "never run". What is new below is only how it sorts the drops there. (b) "Beats every drop: yes" on July
  to December 2026 holds in my build (+0.013 to +0.139) and not in the project's (-0.005 to +0.120): it
  does not survive a second build. The project also found that without its five best days the first
  year's gain over every drop touches zero (-0.009 to +0.124). The two builds give the same yes or no on
  88% to 91% of alerts.
- **On July 2024 to May 2025 the model sorted the drops.** Picked +0.373%,
  skipped +0.010%, 1 scrambled copy of 60 as good. The first pass agrees: +0.369% against +0.018%, none of
  60. Drops by fifth of forecast, lowest to highest: +0.00, +0.06, +0.14, +0.09, +1.02.
- **It failed where it mattered most.** On 2025-10-10 it picked 126 of the 136 drops, and those averaged
  -13.4%. Without that day it still did not sort that year: picked +0.097%, every drop +0.107%.
- **The sorting on the 155 days needs the other coins.** Taught on the 34 coins only: picked +0.057%, skipped
  +0.063%, 23 scrambled copies of 60 as good. The live arms use the file taught on 173.
- **Sorting the drops did not raise the account.** With three slots, every drop made more in two of the
  three periods. In 2024 to 2025 the skipped drops were flat, not losers, and skipping them left slots
  empty (1,029 trades against 1,437). On the 155 days the picked drops made slightly more with less
  drawdown.
- **The shorts are the drag.** The shorts the model picks lost in all three periods, in both passes. They
  are in Sandbox 6 and 7 and not in the drops-only plan. A model arm that buys drops only has not been run
  live.
- **Limits.** The 2024 to 2025 result is one run of my rebuild, not of the deployed file. My liquidity rank
  is my own definition; the other 22 inputs equal the project's on all 34,984 alerts the two share. The
  second pass was added after the first was read.

---

## What was not checked

- **Survivors (packet 9.5).** No list of coins the venue or Binance dropped is in the repository.
- **Packet section 6** (28-day ranges at the live size) and **4.4** (pass and fail rates). Not in the claims
  list. 1(a) bears on the loss-switch columns of both.
- **The deployed model file on history.** Section 4 rebuilds the model week by week with my code; the one
  saved file (taught to 2026-12-17) has only its live forecasts checked.
- **The liquidity rank as the project computes it.** Mine is my own definition (22 of 23 inputs equal the
  project's on 34,984 alerts; the rank tracks it at 0.97).
- **The true order outside the eleven days.**
- **Whether the venue refuses a market close in a fast market.** Documentation only.

---

## How to rerun

Data fetched from the public Binance archive, each file checked against its published checksum:

    uv run python -m analysis.momentum.review.rb_fetch live 2026-12-18 2026-12-22   # ten coins, bars and trades
    uv run python -m analysis.momentum.review.rb_fetch crash                        # eleven days, about 1.2 GB

| Command (`uv run python -m analysis.momentum.review.`...) | Gives | Result file in `results/` |
|---|---|---|
| `rb_claims` | Claims 1 to 4, 6, 7 | `review_claims_1_to_7.json` |
| `rb_lookahead` | Claim 5 | `review_claim5_lookahead.json` |
| `rb_live_match` | Claim 8: lines and touches | `review_claim8_live_match.json` |
| `rb_first_touch build` then `rb_claim9` | Claim 9 | `review_claim9_first_touch.json` |
| `rb_tv_dec22` | Claim 8, December 22 on TradingView's bars (recorded by hand in the script, no download) | `review_claim8_dec22_tv_bars.json` |
| `rb_extra` | Every other number here (sections `tables`, `live`, `late`, `trace`, `sizes`, `watch`, `baseline`) | `review_extra_checks.json`, `review_claim8_touch_detail.json` |
| `rb_model_live` | Section 4.1, from a copy of the server's log folder (not in the repository) | `review_model_live.json` |
| `rb_model_history 34`, then `rb_model_history wide` | Section 4.2 | `review_model_history_34.json`, `review_model_history_wide.json` |

- `rb_core.py` is the line, the alert and the result. `rb_account.py` is the three-slot account.
  `tests/test_review_rebuild.py` covers both.
- Random same-minute orders: the middle of 60 (40 in the switch-size, cost and 3.2 tables).
