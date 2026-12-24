# Arm Ledger -- every run, in plain trading terms

> **Why this exists (user request, 2026-08-16):** the arm codes (A0b, D1,
> P2, S0c...) are artifact vocabulary, not trading vocabulary. This file is
> the standing translation: what each arm actually DOES in trader terms,
> what it scored, and how it differs from its neighbors. It is updated
> with EVERY round, and plan-mode design sessions translate in both
> directions against it (a proposed profile is restated in trader terms
> here BEFORE it is coded).
>
> Numbers are GROSS combined percentage points (realized + open
> mark-to-market) on a one-position book, July window / fresh window
> (Aug 3-16), from the committed artifacts. They are readings, not
> rankings -- nothing in this file promotes an arm.

## The shared machinery, once

Every arm below trades the same way at the front door unless its card
says otherwise:

- **The gate:** no entry unless price is on the same side of the Daily,
  Weekly, AND Monthly opens (full timeframe continuity in that
  direction).
- **One bullet:** the book holds ONE position per symbol. An arm that
  exits faster gets to reload sooner. This matters constantly -- see
  "What Claude notices" at the bottom.
- **Control entries** ("breakout style"): buy the tick that breaks the
  prior completed hour's high (short the mirror), gate permitting.
- **Package entries** ("pattern style"): buy the trigger break of one of
  the ten STRAT setups you pre-committed (2-2 rev, 2-1-2, 3-1-2, 3-2,
  1-3, 1-2-2, 1-3-2, 3-2-2, 2-1-2 momo, 1-3-1-2) on the 1-hour,
  filtered by: skip if the nearest first target is closer than 0.25% of
  price (the "floor"), skip if a harvest line sits within 1% ahead, skip
  if a D/W/M open sits within 2% ("chop"). D1ATR swaps the fixed 1%/2%
  for ATR-scaled versions.

## The exit toolbox, in trader terms

- **Target (tgt):** take profit at a pre-drawn pivot level from the
  entry snapshot ("rung N of the ladder"). Fills only if price actually
  trades the level -- a gap past it earns nothing extra.
- **BF harvest (bf):** take profit when price touches a live broadening-
  formation line beyond the entry (the "let the structure pay you" exit).
- **Level break (brk):** bail at market when a bar CLOSES through a
  structure line against you.
- **Flip:** bail at market when D/W/M continuity fully flips against the
  position. The panic backstop.
- **State stop (state):** the minimal STRAT exit -- if a completed hour
  breaks the PRIOR hour's opposite extreme against you (a 2-down against
  a long), you're out at that hour's close. Your ruled "2-against"
  variant: a neutral inside hour does NOT exit.
- **Structural stop (stop):** the classic STRAT stop -- parked at the
  setup's anchor bar extreme (e.g. the 3's low for a 3-1-2 long). If the
  setup has no defined anchor, or the anchor sits on the wrong side of
  the fill, fall back to 3x the hourly ATR(14) below entry. Fills at the
  level; a gap through it fills at that bar's open (worse for us, on
  purpose).
- **Invalidation (i3):** if the ENTRY HOUR itself turns into an outside
  bar (takes out the prior hour's other side too), the pattern premise
  is dead -- out at market immediately. Active only during the entry
  hour.
- **Floor / breakeven (floor, be):** P2-only machinery -- see its card.

**Same-bar tie-break (the ruled 2026-08-16 order):** when several exits
could fire inside one 5-minute bar, the risk exits are checked first:
invalidation, then stop, then protective floors, then profit targets,
then BF harvest, then level break, then flip, then the hourly state
check. CORRECTED 2026-08-16b (the audit caught the counter missing
same-bar armings): collisions are actually common on the tranche arms --
18 of P2's 55 July entries hit one -- but nearly all are the
bank-then-floor chain, where the order is forced by the mechanics (the
floor does not exist until the bank arms it) and no convention could
change the outcome. Where order genuinely matters (a stop racing a
harvest, break, or flip), it is 3-6 bars per arm-window. CORRECTED
2026-08-26: risk-first does NOT reliably take the worse fill there --
exits that fill at the bar's close and exits that fill at a level rank
either way per bar (4 worse / 2 better across the six
invalidation-vs-stop bars; the auditor's 16-bar replay: 7 better /
9 worse) -- so the ruling is a safety CONVENTION ("assume the emergency
exit happened first"), re-ruled as exactly that by the user 2026-08-24.
CORRECTED 2026-08-26b (user-ruled, executable-only): a "collision" now
requires that both exits could actually FIRE on the bar. 13 of the
counted bars were really the floor arming AFTER the banks had already
consumed every tranche -- nothing left to protect, nothing fired --
and those now sit under their own counter instead (corrected counts:
P2 14 July / 9 fresh, PX 21 / 10; every surviving protective-vs-target
bar carries a real floor or breakeven fill). The receipt riding the
rollups is a FIRST-FILL diagnostic: exact where one exit would have
replaced one other exit (every genuinely order-sensitive bar found),
but on a bar that banked part at target and harvested the rest, it
does not re-price the whole alternative path -- that stays future,
prereg-gated work.

## Control family (breakout entries)

> WATERMARK 2026-09-06 (deep-dive review, reproduced): the arm-mode
> entry books the prior hour's level even when the bar had already opened
> beyond it, so 58 of 106 fresh-window A0b entries (63/123 A0bS, 81/492
> S0a, 82/492 S0b, 115/549 S0c) were filled at a price their own 5m
> candle never traded, some 4-7% better than available. Every number in
> this family is an UPPER BOUND until read beside the feasible-fill
> contrast receipt (`analysis/paper/tier_b_exits_feasible/`, engine
> `entry_fill: "feasible"` = max/min of level and open, the rule the
> package family already used; D1 is 1/39). The directions may survive;
> the magnitudes and the control-vs-package comparisons do not stand as
> written. FEASIBLE-FILL CONTRAST (run 2026-09-06, determinism gates
> PASS, combined pp, level -> feasible): July S0a 195.3 -> 159.5, S0b
> 197.7 -> 160.0, S0c 291.4 -> 155.0, A0bS 214.9 -> 88.2 (drawdown 55
> -> 73); fresh A0a 50.2 -> 19.6, A0b 76.5 -> 20.0, A0bS 111.1 -> 44.8
> (drawdown 36.5 -> 59.5), S0a 95.9 -> 69.5, S0b 97.2 -> 69.6, S0c 131.6
> -> 67.3; D1 28.4 -> 28.4 (unchanged, as expected). Readings that
> change: the BF-harvest state-stop arm S0c loses its lead over S0a/S0b;
> the ATR-stop overlay no longer halves drawdown (it deepens it); and in
> the fresh window the breakout control (+20.0) no longer leads the
> floored package (D1 +28.4). "The control still leads" (TVB-23) is
> withdrawn as a finding pending the July A0b anchor under feasible fills
> (not written by the runner; owed).

- **A0a -- "the control at 15-minute speed."** Breakout entries armed on
  the 15m clock; exits BF harvest + level break + flip. July +47.4 /
  fresh +50.2. Exists as the deployed-cadence reference.
- **A0b -- "THE control."** Same, armed on the 1-hour clock. July
  +104.8 / fresh +76.5. Every ladder-bottom and control-overlay claim is
  priced against this arm. Its known weakness: it can sit in a losing
  trade for days (July max drawdown 122pp roster-wide, and two-thirds of
  its realized edge was clawed back by open positions at window end).
- **A0bS -- "the control with a hard stop."** A0b plus a stop 3x hourly
  ATR from entry, frozen at fill. July +214.9 / fresh +111.1, drawdown
  roughly HALVED. The stops themselves lose money (-180pp July across 60
  stop-outs); the win is that each stop-out amputates a would-be
  catastrophic runner AND hands the bullet back for the next trade. The
  only overlay so far that also wins per-matched-trade.
- **S0a -- "enter on strength, leave the moment an hour closes against
  you."** Breakout entries; ONLY exit is the state stop -- INCLUDING the
  hour you entered on (ruled 2026-08-16b: enter on the last bar of an
  hour that already broke the other side and you are out at that same
  close; 14 such one-bar scratches in July, 6 fresh). July +195.3 /
  fresh +95.9 -- but 877 July trades vs A0b's 172. Per shared trade it
  exits WORSE than A0b; the whole-arm win is pure reload speed.
- **S0b -- "S0a plus the panic backstop."** State stop + flip. The flip
  fired five times in July for -3.0pp: once a state stop exists, the
  flip backstop is nearly dead weight. July +197.7 / fresh +97.2.
- **S0c -- "S0a that also cashes structure touches."** State stop + BF
  harvest. July +291.4 / fresh +131.6 -- the biggest number the program
  has produced, and the most misleading if read naively: on the shared
  trades it is the WORST control-family exit (harvests winners early);
  everything it gains is faster recycling plus free structure touches on
  a book the state stop keeps flat. Extreme number = question, not
  verdict.

## Package family (pattern entries with the floor + filters)

- **A1 -- "patterns, no filters, control exits."** July -7.7 / fresh
  +11.2. The original demonstration that raw pattern entries without the
  floor bleed.
- **A1F -- "A1 plus only the floor."** July +23.0 / fresh +5.3. The
  floor alone flips A1 positive; the S3.1 comparison lives here.
- **A2 / A3 -- "full package, take everything at T1 / at T2."** July
  +24.6 / +31.0; fresh +17.0 / +24.8. Pre-floor package generations.
- **D1 -- "the floored package, take the whole position at the first
  target."** July +83.8 / fresh +28.4. THE package comparator. Boring,
  effective, tiny drawdown (22pp July).
- **D2-D5 -- "same, but hold for rung 2/3/4/5 (fallback shallower)."**
  July +38.5 / +51.3 / +60.0 / +65.4; fresh +35.0 / +18.0 / +14.3 /
  +6.1. Deeper targets earn more per matched trade but hold the bullet
  longer; whole-arm July had the shallow-top shape for exactly that
  reason.
- **DINF -- "floored entries, never take a target, exit on structure."**
  July +19.4 / fresh +19.3.
- **D1ATR -- "D1 with ATR-scaled filters."** July +68.7 / fresh +21.6,
  smallest drawdowns on the board (10.6 / 5.6). Un-shuts-out the quiet
  symbols the fixed 2% chop filter was accidentally banning.
- **D1i3 -- "D1 plus the invalidation exit."** July +73.7 / fresh
  +23.1. The invalidation fired 7 times in July for -7.7pp: cheap, rare,
  behaves exactly as the methodology says. Costs about a tenth of D1's
  edge on this sample -- insurance priced slightly negative.
- **D1S -- "D1 plus the structural stop table."** July +50.2 / fresh
  +20.0. The SAME overlay that transformed the control book COSTS a
  third of D1's edge here: the floored, target-exited book has no
  catastrophic-runner class left to amputate, so the stop only clips
  recoverable dips. Stop value is book-dependent -- the cleanest
  mechanism statement of TVB-25.
- **P1 -- "bank half at the first target, run half to the structure
  touch."** July +32.5 / fresh +20.9 whole-arm -- but on the 26 shared
  trades it BEATS D1 (+18.5 vs +8.4 summed; +0.71 vs +0.32 per trade).
  Scope that claim carefully (audit correction): P1 wins per trade
  against D1 and the other NEW exits on this round's shared-trade set;
  the deeper D2-D5 targets still earn more per matched trade on their
  own earlier receipt (D5: +1.79 per trade). P1 loses whole-arm only
  because its runners occupy the bullet.
- **P2 -- "your runner profile, mechanized."** Skip T1; bank 40% at T2,
  20% at T3, 20% at T4, 10% at T5 (missing rungs fold into the runner);
  10% runner rides to the BF touch. After the first bank, a return to
  T1 dumps every un-hit middle at T1, and the runner is then protected
  at breakeven while still aiming for the BF line (your ruled reading
  A). July +6.1 / fresh +3.4, and it loses to D1 on the matched trades
  too (-3.8 vs +8.4 summed over the 26 shared July trades; -0.15 vs
  +0.32 per trade). On this sample the middles wait too long and
  the retrace rule sells them at the worst permitted price; the
  machinery is faithful to the rulings -- the profile itself
  underperformed. The ruled fractions are 40/20/20/10 + a 10% runner
  (2026-08-15) -- always check this card before quoting the profile from
  memory; nearby variants are easy to conflate.
- **X1 -- "no targets; only start harvesting once the trade proves
  extension (rung 3)."** July -37.8, drawdown 119 -- the worst cell of
  the round. The 43%-of-trades stall mode never reaches rung 3 and rides
  unprotected into level-break and flip losses. Protecting only the run
  mode is the wrong half of the bimodality.
- **PX -- "everything on at once"** (P2 + invalidation + stops). July
  +35.7 / fresh -3.3. A labeled composite reading only; it inherits its
  parts' problems simultaneously and never adjudicates any of them.

## Live executor family (Ruleset v1 control -> v2 arms; added 2026-09-04)

Different machine, different units. These arms run on the LIVE
hip3-executor (scanner-fed STRAT pattern entries on Hyperliquid perps, one
$0.50-risk ticket per signal, venue stop + take-profit resting, software
exits for a dead pattern and for the whole 15m/1h/4h/1d stack turning
against the trade). Numbers are net DOLLARS and percentage points on a
~$100 wallet from the closed live ledgers (weekend 1: 34 trades; round 2:
32 trades) and from the ledger REPLAY that receipts each arm before it goes
live. Readings, not rankings.

The control (Ruleset v1, 2026-08-26), once:
- **CONT-NB -- "continuations take profit at the near bank."** A
  continuation's take-profit rests at the nearest swing pivot beyond entry
  on its own timeframe. Round 2: 0 of 5 (0 of 12 cumulative).
- **DRIFT -- "don't fight BTC's day."** No crypto longs while BTC is below
  its midnight-UTC open, no shorts while above. Round 2: 72 refusals, pool
  positive only through eight trades, median refusal -0.65%.
- **RISK50 -- "every ticket risks half a dollar."** Size = $0.50 / stop
  distance, $10 to $100 notional. Round 2: 24 of 32 tickets landed
  $0.45-0.56 (21 was the 28-trade snapshot; corrected 2026-09-06); the
  clamps under- and over-risked the two tails (range $0.10-$1.49).
- **REACH -- "the target must live inside the tape's reach."** Refuse when
  the target is farther than 1.5x the coin's daily ATR. Round 2: 22
  refused, 2 would have won.
- **BELL -- "stock perps only while the stock market is open."** Weekday
  09:30-16:00 ET for EVERY xyz coin. Round 2: 2,491 aligned refusals,
  zero-mean in the census; the reject dig showed the bell also refused
  oil's and CRCL's pre-market runs.
- **SEATS2 / ARRIVAL / FAR-13 / T1 -- ** two positions at once, first
  qualified signal takes the seat, the 1-3 enters at the far side, full
  exit at the first target.

The replay receipt (ledger replay 1, 2026-09-04/05; hip3-executor
runs/2026-09-04_replay1/REPLAY.md): the control replays round 2 to the
decision -- all 22,401 refusals and admissions agree, 32 of 32 entries,
exit reasons 30 of 32 with both misses in a declared class (the scanner's
mid-union forming bar read an entry bar as a Type 3 that trade candles did
not, or the reverse), worst exit timing 2.8 min, net within $0.44 of the
venue. It took three fidelity amendments to get there, each calibrated on
served fields or journaled facts and never on outcomes: the scanner's
post-roll FREEZE (a bar that just rolled keeps showing the old bar for one
refetch sweep per timeframe, ~75 s each, so the daily dot lags ~6 min),
the BTC drift sign read from the live refusal where the row reveals it,
and matched trades freeing their seat at the journaled exit instant.
Weekend 1 replays 34 of 34 entries and 33 of 34 exit reasons but FAILS the
P&L check by $0.11 -- two thin weekend fills (PURR's entry 0.9% worse than
the decision mid, STX's stop 1.05% through the level) -- so its arm
numbers below are WATERMARKED and contrast against a v1 replay control
(net -$2.16 on 27 trades), not the v0 book that actually traded (-$6.86
on 34).

The control's replay card (round 2): 32 trades, net +$0.70, +8.5pp, 44%
winners, worst drawdown $1.43, both seats busy 95% of the window, median
hold 3.7 h.

The v2 arms (2026-09-04), one change each. Round 2 first (gate PASSED),
weekend 1 second (watermarked). "Matched" = the trades both books took;
"displaced" = control trades the arm refused; "admitted" = trades only
the arm took. Readings, not rankings.
- **A1 EXT -- "stock perps trade the extended session."** 04:00-20:00 ET
  weekdays, one window for every xyz coin. Round 2: 36 trades, net +$0.75
  vs +$0.70, +10.0pp, drawdown $1.89; 31 matched (identical), 1 displaced,
  5 admitted netting -$0.18. Only ONE bell-refused row ever became a
  trade (GOLD 1h at 19:51 ET); of the 6,358 bell refusals, 3,069 fall
  outside even the extended window, 1,159 fail the volume floor and 979
  the reward-to-risk floor. Oil and CRCL: 77 rows pass the bell under this
  arm, 39 die at the R:R floor, and the two 4h continuations that passed
  (BRENTOIL and CL, 08:06 ET Sep 1) found no seat. Weekend 1: no xyz
  trades on a weekend, identical to control.
- **A2 NODRIFT -- "crypto trades its own signals."** Round 2: 41 trades,
  net +$1.20 vs +$0.70 but -4.1pp (the dollars came from a few larger
  tickets), drawdown $2.87; 18 matched, 14 displaced (they had netted
  +$0.67), 23 admitted (+$1.17). Weekend 1: 31 trades, -$3.10 vs -$2.16,
  -17.0pp. Sign flips between ledgers: no reading.
- **A3 DWM -- "continuations need the big picture, not a reversal."**
  Round 2: 36 trades, +$1.26 vs +$0.70, +9.9pp, drawdown unchanged $1.43;
  24 matched, 8 displaced (-$0.21), 12 admitted (+$0.35). Weekend 1: 26
  trades, -$2.01 vs -$2.16; 23 matched, 4 displaced, 3 admitted. Small
  positive on both, inside the noise of a dozen trades; the D/W/M
  continuity it needs is reconstructed, never journaled.
- **A4 HTF1 -- "the bigger bar gets the seat."** Round 2: IDENTICAL to
  control -- the ranking never bound; no poll ever held two qualified
  candidates where the order changed the pick. Weekend 1: 2 swaps,
  -$2.73 vs -$2.16. Inert on these ledgers.
- **A5 HALF13 -- CORRECTED 2026-09-06.** The first receipt was empty by a
  BUG (the synthetic candidate's decision price equalled the halfway line,
  and the strict in-force gate refused every one; the "268 no longer
  beyond the line at the cross minute's close" story below was wrong).
  Re-run under amendment j (decision price = the cross minute's close):
  round 2 STILL has zero halfway entries, now for honest reasons -- of
  875 candidates, 359 fail the volume floor, 248 the bell, 109 the
  reward-to-risk floor (the halfway stop is the running extreme, the
  target bar 0's wick), 44 find no seat, 44 close back inside the line,
  41 lack the stack, 18 the drift veto; whole-arm numbers unchanged
  (+$0.36). Weekend 1 (watermarked): FIVE halfway entries (INJ 1h twice,
  BOME 1h, ACE 1d, TRX 1h), zero winners, -$1.67 on the five, arm -$5.85
  vs -$2.16 with the rest of the gap displacement. Five trades is a
  sighting, not a reading; and the candidate set is still conditional on
  the setup later completing a far-side 1-3 (prospective generator
  deferred). Original card (pre-fix, kept for the record): Round 2: 39 trades,
  +$0.36 vs +$0.70, -6.5pp; 25 matched, 7 displaced (incl. the SOL 4h
  far-side 1-3, +$0.36), 14 admitted (+$0.02). BUT zero halfway entries
  happened: of 1,217 scanner 1-3 rows, 875 could be re-timed to a
  halfway cross and every one was refused -- 359 volume floor, 248
  outside the bell, 268 no longer beyond the line at the cross minute's
  close (the D4 in-force convention). As run, this arm is "far-side 1-3
  removed", not "halfway 1-3 added"; the halfway tier cannot be receipted
  on this ledger under D4 as declared. Weekend 1: identical to control.
- **A6 WALKUP -- "your walk-up, on the timeframes that exist."** Round 2:
  35 trades, net -$1.51 vs +$0.70, +4.6pp, median hold 1.8 h (control 3.7
  h); on the 14 matched trades the walk-up gave back $1.30 (3 worse, 11
  same); 18 displaced, 21 admitted (-$1.44). Weekend 1: 27 trades, -$3.83
  vs -$2.16; on 26 matched trades -$1.94 (4 worse). Only 10 of 35 round-2
  holds printed a rung at all; the walked stop is what ends them.
  Ladder: 40 retained 4h bars, weekly from dailies (caveat).
- **A7 BANKHALF -- "half off at T1, run the rest to the next pivot."**
  Round 2: 30 trades, +$0.82 vs +$0.70, +9.9pp, 50% winners, drawdown
  $1.10 (best of the book); on 18 matched -$0.48 (2 worse); 14 displaced
  (-$0.32), 12 admitted (+$0.29). Weekend 1: -$2.21 vs -$2.16; matched
  -$0.33. Neutral on the trades it shares; the whole-book edge is the
  reshuffle.
- **A8 SEATS5 -- "five positions at once."** Round 2: 55 trades, -$0.14
  vs +$0.70, +15.2pp, drawdown $2.70, median hold 1.1 h; 14 matched, 18
  displaced (+$1.33), 41 admitted (+$0.50); the five seats were 46% busy
  (= 114% of two seats). Weekend 1: 31 trades, -$1.83 vs -$2.16. More
  trades, shorter holds, no dollar change: seats are not the constraint,
  candidate quality is.
- **A9 NETRR -- "the trade must clear the stop after fees."** Round 2: 32
  trades, +$3.30 vs +$0.70, +20.8pp, drawdown $0.94 (best), 47% winners;
  21 matched (identical, delta $0.00), 11 displaced, 11 admitted.
  CORRECTED 2026-09-06 (deep-dive review, reproduced): only SIX of the
  eleven displaced tickets fail the net floor directly (SP500 1h, TAO 1h
  twice, XMR 1h, GOLD 1h, VVV 4h; net -$0.90, INCLUDING the XMR winner
  +$0.51), and all six sat at net R:R 0.95-0.9997 -- in practice the arm
  is "gross floor about 1.07". The other five (ZEC, MORPHO, MINIMAX, MU,
  PAXG; -$0.71) left through the seat reshuffle, not fees. The 11
  admitted (CRCL 4h, KIOXIA 4h x2, PURR, PENGU, ZORA ...) added +$0.99,
  so the +$2.60 delta is 62% avoided losses, 38% admitted tickets.
  Weekend 1: 26 trades, -$0.36 vs -$2.16; 7 displaced had netted -$1.64,
  6 admitted +$0.16. Reading: the accounting argument (pay both legs'
  fees before counting the reward) stands on its own; the money argument
  is thin, in-sample, and partly replacement luck.

## What Claude notices (cross-arm, things easy to miss)

1. **The one-bullet lens explains almost every surprise.** Whenever a
   whole-arm number and the matched-trade receipt disagree, the gap is
   reload speed, not exit skill. Ask "did this exit make the trade
   better, or did it just hand the bullet back sooner?" before believing
   any headline.
2. **The same stop is medicine on one book and a tax on another.**
   Control book: +110pp. Floored package book: -34pp. Any future overlay
   should be priced per-book, never assumed to transfer.
3. **Your two profiles ranked opposite to intuition per-trade:** simple
   P1 beats D1 per matched trade; the sophisticated P2 loses to it. The
   T1-retrace rule is the main suspect -- it liquidates the middles at
   the lowest price the profile permits, exactly on the trades that
   already came back. Worth a targeted look before this becomes live
   habit.
4. **Breakeven exits look worthless in the P&L splits (zero by
   construction) -- their value is counterfactual** (what the runner
   would have lost). Never judge "be" by its column.
5. **Redundant safety layers cost nothing but add nothing:** the flip
   backstop fired 5 times in 866 S0b trades. Once a faster exit exists,
   slower backstops go inert -- fine to keep, wrong to credit.
6. **Fees do not kill churn at the real taker rate** (~1.25bp/side: 982
   trades cost ~24.6pp against +291). CORRECTED 2026-09-06 (deep-dive
   review): at the 0.1%/side assumption from the early rounds the July
   family stays POSITIVE (S0a +19.8, S0b +22.0, S0c +94.9 net of fees
   only); in the fresh window two of three go negative (S0a -2.2, S0b
   -0.9, S0c +22.1). The fee tier is load-bearing for the fresh-window
   readings, not a kill switch for the family.
7. **The invalidation exit (i3) is the best-behaved overlay:** rare,
   cheap, mechanically faithful to the methodology, and its cost is
   mostly composition drift rather than the exits themselves.

ROUND 3 RULING (user, 2026-09-05): v1 + A9 NETRR goes live; A1-A8 stay
off and are shadow-journaled for the next replay; walk-up deferred to a
daily-entries-only variant; per-coin fee rates (A9c) named-deferred (the
A9 receipt used dex-default rates -- amendment 2026-09-04i).

ROUND 3 PACKAGE (user-approved 2026-09-06 after the deep-dive fold; prereg
before code). The cards, trader terms first, numbers blank until the
round-3 ledger closes:
- **WEEK5 -- "the week has to agree too."** Enter only when the 15-minute,
  hourly, 4-hour, daily and weekly candles all lean the trade's way; leave
  when all five lean against it. Fewer candidates, more conviction; flips
  come later and fewer. The four-dot verdict rides every row as the
  counterfactual. Numbers: pending.
- **SEATS4 -- "four positions at once on $200."** More tape, not better
  tape (the five-seat replay took 55 trades for the same dollars). Numbers:
  pending.
- **RISK100 -- "every ticket risks a dollar."** Half a percent of the
  wallet, as round 2 was; the venue's $10 minimum now distorts only stops
  wider than 10%. Percent results are unchanged by construction; dollars
  double. Numbers: pending.
- **RANK (shadow only) -- "the strongest, most liquid fresh setup gets the
  seat."** Score times the log of 24-hour dollar volume, highest for longs,
  lowest for shorts, continuity as the tie-break; journaled on every row,
  receipted on the round-3 ledger before it trades. Numbers: pending.
- STRAT rulings for the next scanner release: 3-1-2 continuation target =
  the outside bar's wick first, then a higher-timeframe pattern's target;
  3-2-2 stop = the outside bar's wick; nested inside bars keep the bar the
  whole coil sits inside as bar x.

ROUND 3 HALTED (TVB-35, 2026-09-07 19:00:26Z, KILL_FLAT on the user's
word). Window 2026-09-06 19:52:53Z -> 2026-09-07 19:00:26Z, 18 entries /
18 exits (3 target, 5 stop, 7 flip, 1 invalidation, 2 kill_flat), venue
closedPnl -$3.92 gross, fees ~$0.88 -- 23 hours of tape, a mechanics
receipt, not a package number. Trader's read, one tape, questions only:
- **Watch list clean:** no stop ever sat beyond liquidation, no missing
  fee rate, leverage + venue liquidation price on every entry.
- **WEEK5 was nearly inert:** the week vetoed 2 of 91 continuity
  refusals. The explanation first written here ("on Sunday/Monday the
  weekly candle opens where the day opens, so the weekly dot IS the daily
  dot until midweek") was wrong (TVB-35 Codex audit F5, 2026-10-11): the
  scanner's week opens Monday 00:00 UTC, so the two opens coincide only
  during Monday UTC (Sunday 20:00 to Monday 20:00 New York); before that
  the weekly open is the previous Monday's, and from Tuesday UTC the daily
  open moves again. The 2-of-91 count stands; the arm was read on a tape
  that straddled that boundary.
- **SEATS4 bound 7 times** (no_slot_free) and the daily cap bound 7 times.
- **The sheet stack (60/D/W/M) read "mixed" on 9 of 18 entries, all
  shorts; 8 of those 9 lost.** Nine trades. A question for the replay,
  not a verdict.
- **Labor Day label:** the xyz clock has no holiday calendar; 394 stock-
  perp rows read "rth" against frozen US oracles, one entered (SK Hynix,
  Korean underlying, itself outside its session). Review R18 on tape.
- **Six of seven flips lost** (the round-2 pattern again); BCH's target
  filled in three fragments over three minutes.
- Two new shadows ride every future row (amendment 2026-09-07a): the
  hourly/daily "immediate control" verdict, and the quoted spread + top-
  of-book dollars on tickets that competed for a seat. Neither is live.
- NOT in this ledger: the user's manual ZEC liquidation (-$132.20), 15 h
  before the window on the same wallet.
Numbers on the WEEK5 / SEATS4 / RISK100 / RANK cards stay PENDING: 23
hours is not a round.

Live executor family, after ledger replay 1 (2026-09-05):
- The receipt was hard to earn and that is the finding: three fidelity
  amendments (roll freeze, drift pin, settle pin) were needed before the
  replay reproduced the live book, and each was a live-loop mechanism
  nobody had written down. Any counterfactual arm run without them would
  have been reading a different machine.
- CORRECTED 2026-09-06: A9 is NEUTRAL on matched trades (identical by
  construction); A6's loss is the only reading that shows on the matched
  axis. A9's whole-book gain is six direct refusals plus a reshuffle.
  Everything else is a reshuffle of a dozen trades around a two-seat book.
- CORRECTED 2026-09-06: A5 was empty BY A BUG (the synthetic decision
  price equalled the halfway line and the strict in-force gate refused
  every candidate; executor PREREG amendment 2026-09-06j), not by D4's
  convention -- the halfway entry had never been tested. A4 is inert as
  run (no poll ever ranked two candidates) -- an arm that never binds is
  a design fact, not a null result.
- MECHANICS (deep-dive review R1, repaired 2026-09-06): under the
  1/leverage clearance rail three round-2 stops (LITE, ACE, NBIS) and
  weekend-1's XMR rested BEYOND the venue's liquidation price; the $0.50
  ticket was not a $0.50 ticket on those. Round 3 sets the leverage per
  ticket so the stop clears and receipts the venue's liquidation price.
- Sizing makes dollars and percentage points disagree (A2: +$0.50 and
  -12.6pp vs control). Read both or neither.

PAPER MONTH (TVB-36; the round-3 package on the paper platform, 2026-09-14
to 10-02, no human input). Not a new arm: the same book, forward on paper.
Trader's read first, then numbers; receipts in analysis/parallax/RECEIPT.md.
- **The platform barely traded it.** 195 entry orders, 26 fills. One account
  was blocked from 09-29 by a missed funding check; another lost 51 of 56
  entries because the order arrived after the scanner's 15-second window. So
  most of the month is a record of what the book WANTED to do.
- **What it wanted to do, replayed.** The 116 signals it qualified and never
  filled, walked through their own stop and first target on public candles
  (the replay first reproduced all 17 actual stop and target outcomes): 25
  reached target, 77 stopped, 14 still open; -41.1R. Winners were 25% of
  resolved trades where a coin flip inside the same brackets wins 40%.
  Filled and unfilled together: 140 trades, -47.7R. Entries were at the
  break (a median 0.01R past the trigger), not late.
- **The 24 that did trade:** 6 winners, -6.6R. 11 full stops, 6 targets, 7
  bot exits (all losers, averaging about -0.4R; under stop and target only,
  6 of the 7 would have gone on to the stop). Losers ran a median 0.6R in
  favor before failing; winners first went a median 0.75R against.
- **Patterns do reach their targets -- the owner's data point.** Of 88
  stopped trades (filled and replayed), 35 touched their ORIGINAL target
  within 72 hours of the stop. The owner's correction (2026-10-04): this is
  the observation, not an argument for moving stops and not a verdict; the
  higher-timeframe context of those trades has not been looked at yet.
- **The bell refused most of the stock-perp tape.** 82% of stock-perp signals
  were refused because New York was closed; the Korea names peak at the KRX
  open. Owner ruling: start the next test with NO session calendar and look
  afterwards at what a calendar would have done.
- **Two no-human regime labels, tried on these trades:** a macro impulse
  label built from venue perps was quiet 82-88% of the time and separated
  nothing; index continuity (BTC or the Nasdaq-100 perp against its own day,
  week and month open) found 73 of 135 entries taken with the index mixed,
  holding 28 of 43R lost. The owner's read: the macro composite's pieces
  fight each other, and index agreement matters as an EVENT (every index
  breaking the same way after a hammer or shooter), not as a standing filter.
- **The lead's call (2026-10-02, invited by the owner):** as an autonomous
  book this package is dead in the water. The owner has not adopted that as
  a conclusion and asked for no jumping to conclusions; what replaces or
  extends it is the TVB-37 design discussion (higher-timeframe context,
  where the stop sits when the target timeframe is bumped up, which
  higher-timeframe event ends a trade).
Numbers on WEEK5 / SEATS4 / RISK100 / RANK: the paper month ran those
settings at $1 risk, but with 26 fills they stay unread as arms.

## Data products (counts, not arms)

### TVB-37 domino census (2026-10-10) -- no arm, no P&L

- **In trader terms:** on every live perp, every day that broke yesterday's high or low, did it
  also take out last week's, last month's or last quarter's level for the first time, and how
  close did those levels sit? Built on calendar bars from daily candles (Monday weeks, calendar
  months and quarters). Pre-registered: `docs/experiments/tvb37_domino_census_prereg.md`.
  Receipt: `analysis/domino/RECEIPT.md`.
- **Numbers:** 292 coins, 214,861 coin-days, 175,891 of them with a break. Rank 2+ (two or
  more levels in one directional break) = 31,501 events, 15.9% of all directional breaks and
  17.8% of break days (an outside day breaks both ways and is two events), a median 14.7 per
  coin per 100 days; day + week = 78% of them. Stacked (same price or within 0.25%) = 21% of
  rank 2+; the same-price ones sit almost only on shared-open days (5,003 of 5,056). Three- and
  four-level events: 1.7% and 0.3%; down's share rises with rank (52%, 61%, 71%). Reversal
  setups 29-30% of classified setups on the day, week and month, 35% on the quarter; hammer /
  shooter on those: top-third 17-21%, strict (sliver wick) 8-9%. Re-run from each coin's first
  traded day (48,331 zero-volume index-price days removed) moves no day or week share by more
  than half a point.
- **Audit:** Codex, 2026-10-10 (`docs/reviews/tvb37-codex-audit.md`): NEEDS-CHANGES, twelve
  findings (gap and duplicate handling, a nesting check that skipped rank 1, float boundaries,
  denominators, wording). Engine fixed, 16 hand vectors, re-run the same day; the counts moved
  by at most four hammer flags. Synthesis in the TVB-37 HANDOFF entry.
- **What it is for:** sample sizes and the shape of the domino space before any rule is
  written. It ranks nothing and promotes nothing.

### TVB-37 chance comparison (declared 2026-10-10) -- no arm, no P&L

- **In trader terms:** take every daily, weekly and monthly break on every live perp (venue era
  only), label it by its STRAT setup (2-2 reversal, 2-2 continuation, 1-2, 3-2) and by whether
  the setup bar was a hammer or shooter (normal on the reversal, momo on the continuation and
  the inside bar), enter at the level the instant it breaks with the stop at the other side of
  the setup bar, and ask: what is the chance of one R before the stop within 1, 3 and 5 bars,
  and does the next bar follow through? Then put the SAME pattern side by side: yesterday's level
  alone (plain) against yesterday's level stacked with last week's or last month's (the A+
  setup), with the stack split into same-price-at-the-open, same-price-midweek, within a quarter
  percent, within one percent, and spread. Pre-registered:
  `docs/experiments/tvb37_chance_comparison_prereg.md`. Receipt: `analysis/domino/CHANCE_RECEIPT.md`.
- **Owner inputs folded in:** in-favour wiggle yes (and the nesting arithmetic makes the higher
  level never sit short of the daily one); no coin-flip baseline, the owner's one-in-three
  "a 2 going 3" reference recorded; the weekly-bar stop logged as the owner's idea and run as
  one variant table; quarter recorded, not ruled; momo hammer in both forms, kept apart.
- **Hypothesis 1 (owner):** stacks that exist only because the old week or month made its
  extreme on its last day (same price at the open; it need not have closed there) do WORSE than
  the plain pattern and than the midweek stacks. Declared on DAILY units (prereg A4).
- **Numbers (venue era, one R by 3 bars):** 153,931 daily, 21,520 weekly, 4,462 monthly units.
  Plain 2-2 continuation 34.4% (55,976); same-price stack at the Monday / 1st open 32.9%
  (3,619; -1.5 [-3, +0], -2.2 by 5 bars, stops 50.7% vs 46.0%); an unbroken higher level within a
  quarter percent beyond the trigger 40.8% (804; +6.4 [+3, +10]); within 1% 38.6% (2,555; +4.2).
  Inside-bar breaks with a level just beyond: -5.2 (231). Weekly 2-2 continuation broken on the
  shared open 29.1% vs 41.6% for the rest (-12.2 [-15, -10]); weekly reversal -4.6 [-8, -1].
  Hammer flag on plain daily setups: reversal 38.0% vs 34.3%, continuation 41.1% vs 34.4%,
  inside 43.6% vs 38.3%, outside about -3 by 3 bars; fewer stops on all but the continuation. Stop traded on the entry day: 14-32% of plain units,
  all counted as stops. Splits: the continuation stack stays within two points of plain except 2023 (+4.7 [-1, +11]); the inside-bar stack reads worst on longs. The first run's look-ahead class (60-80%) is kept
  in the tables as a labelled TRAP. Amendments A1 / A2 in the prereg.
- **Book view (2b, amendment A3, same rows):** one unit per trade, no leverage / fees /
  funding, closed at one R or the stop, marked at the fifth bar. Every plain daily pattern loses:
  2-2 reversal -0.84% per trade (43,442), 2-2 continuation -0.43%, inside break -0.54%, outside
  -0.21%; the hammer flag brings each to about flat (-0.10% to +0.31%); two A+ cells are in the
  black, the stacked continuation (+0.44% near, +0.33% within 1%) and the near outside break
  (+0.28% on 218 trades, no chance uplift); the same-price-at-the-open stack loses more than
  plain (-1.19%, outside -2.23%) and on the weekly loses on every setup (-0.8% to -3.2%).
  R-matched (bar size reweighted, nothing else held equal): the daily near-continuation gap
  survives (+4.7 [+1, +8]), the daily shared-open continuation gap shrinks to -0.7 [-2, +1], the
  weekly shared-open continuation deficit keeps two thirds of its size (-8.0 [-10, -6]) in every
  bar-size bin. (Corrected 2026-10-11, close-out audit F5.) Receipt `analysis/domino/BOOK_RECEIPT.md`;
  a private chart page draws the same numbers (link not in the repo).
- **Audit:** chance engine reviewed by Codex 2026-10-10 (`docs/reviews/tvb37-chance-codex-audit.md`, NEEDS-CHANGES, 8 findings, no remaining look-ahead) and FOLDED the same day (decimal fills, valid-count greying, wording);
  the book view and chart page go in the session-end request.
- **What it is for:** the comparison the hierarchy rulings need. It picks no cell.

### TVB-37 product 3, the STRAT-management book (declared 2026-10-11, TVB-38) -- no arm, no P&L claim

- **In trader terms:** the same trades as the chance book (every daily, weekly and monthly level
  break on the live perps, entered at the level the instant it breaks), managed the way a STRAT
  trader manages instead of with a setup-bar stop. There is NO price stop. You are out when a day
  closes against you (a red daily candle for a long) AND the week is red at that close (price
  under Monday's open); you get out at that close. On a Monday that is one condition. Targets are
  a ladder of structure: T1 is the pattern's own magnitude (a reversal targets the far side of
  the bar before the pattern, the resource's "compound 3" level; an inside-bar reversal targets
  the bar before the inside bar; a 3-1-2 targets the 3's extreme), and the patterns with no
  magnitude of their own (the 2-2 continuation, the with-trend inside bar, the 3-2) take the
  next unbroken weekly or monthly level as T1, "from the higher timeframe". T2 is the next
  unbroken weekly or monthly level beyond T1, T3 the one above; the ladder is fixed when you
  enter. A trade still open after 20 trading days is marked there. Pre-registered:
  `docs/experiments/tvb37_management_book_prereg.md`. Receipt: `analysis/domino/MANAGE_RECEIPT.md`.
- **What it reports:** how often T1 is reached before the exit (and T2 after T1, T3 after T2),
  how the trades that exited before T1 died (at the entry close? after how many days? did they
  reach T1 later anyway?), how far the no-stop trades travelled against you before exiting (the
  tail that a stopless book lives or dies on), days held, and four books in percent on the same
  trades: A all out at T1; B hold through T2 with the exit; C exit only, no target; D one R or
  the exit (the lead's addition: product 2's target with the close exit in place of the stop,
  which isolates the stop); beside them the chance book's own numbers on the identical trades.
- **The two forks, owner 2026-10-11 ("both forks for the data"; "try both and see the
  results"):** headline = the continuation's T1 at the next unbroken higher level AND the daily
  close with the week's colour as the exit clock for every trade, weekly and monthly included.
  Declared variants in their own tables, nothing promoted: the measured move (the two-bar range
  projected from the trigger) as the continuation's T1; the own-bar clock for weekly and
  monthly trades (a weekly trade exits on a red weekly close with the month red; a monthly on a
  red monthly close) at a cap of 20 of its own bars, the daily clock shown beside it at that
  same cap.
- **Hypotheses stated before running:** H2 (the owner's suspect from the chance book): swapping
  the setup-bar stop for the close exit (book D) lifts the average trade of every plain daily
  pattern. H3 (the lead's counter): the close exit is itself an early exit, killing at least as
  many trades that go on to reach T1 as the stop did (a third to a half).
- **Lead's declared calls, each one line, for the owner to veto:** "against" is the candle's
  colour, not whether the trade is under water; a close exactly on an open is not against; the
  entry day can exit at its own close; the ladder holds only the week's and month's levels
  (no daily pivots, no quarter, no rung added when a bar rolls); a reversal whose anchor wick
  equals the trigger has no T1 and sits in the exit-only book; the measured move's leg is the
  two bars already held; the monthly own-bar clock has no higher confirmation because the
  quarter is context only; the cap is 20 daily bars for the headline.
- **Numbers (built 2026-10-11, 179,498 units, plain daily cells, same trades as the chance
  book):** the chance book lost -0.27 to -0.84 per trade on every plain daily pattern; the
  management books sit between -0.24 and +0.24 (2-2 reversal A -0.05 / B +0.12 / C +0.22 /
  D +0.08 against -0.84; continuation -0.23 / -0.24 / -0.24 / +0.01 against -0.45; inside
  +0.02 / -0.07 / -0.02 / +0.24 against -0.52; outside -0.00 / +0.18 / +0.18 / +0.18 against
  -0.27). The stop swap alone at the chance book's own five-bar horizon (book D5 minus the
  reference, paired; added after the Codex audit) is +0.92 [+0.86, +0.97] on the reversal,
  +0.51 on the continuation, +0.76 on the inside break, +0.48 on the outside break, and the
  20-day book D reads the same: H2 holds in sign. The exit is fast: median 2-3 days held, 99%
  of trades closed before day 20, 12-20% at the entry close. H3 (the lead's counter) does NOT
  hold on the matched read: inside the same five bars, 16-32% of the trades the close exit took
  off before one R went on to touch it, against 24-48% of the stopped trades; the lift comes
  from fewer winners thrown away AND losers that average 0.6-1.0 R instead of a full R. (A
  20-day follow-up had first read the other way; the audit's like-for-like read corrected it.)
  T1 before the exit: reversal
  63.8% (its T1 is the bar before the pattern, a median 2.6% away), inside 53.6%, outside 38.7%,
  continuation 36.2% (T1 a median 9.8% away); T2 after T1 24-40%. The tail: 32-55% of trades
  travel more than one R against before the exit, 6-20% more than two R, worst single trades
  -88% to -143% (shorts on doublings); nothing sizes it. Median trade negative in B and C on
  every pattern (the average rides the right tail); a round-trip taker fee is of the same order
  as the averages. Hammer flag: management adds a tenth to a third on top of the already-flat
  THIRD cells, two of four intervals touching zero. Stacked: the near / within-1% continuation
  stays the one A+ in the black under every rule (D +0.87 / +0.77); shared-open stacks lose
  under every book. Weekly and monthly units: the daily clock closes them in 1-5 days and loses
  to the chance book's five-bar hold on the classes where that hold won (weekly continuation
  spread A -1.18 [-1.92, -0.44]; monthly reversal spread D -5.74 [-8.64, -2.85]). Fork 1: the
  measured move sits at the level's distance on plain continuations (A +0.02 against -0.23);
  on stacked cells the level is next door. Fork 2: the own-bar clock holds a weekly trade 13-27
  days, reaches T1 more often (48-65% against 28-50%) and loses more on ten of sixteen cells.
  Week's side at entry (known at the break): a continuation against the week reaches T1 14.7%
  against 39.4%; a reversal 50.4% against 72.3%. Receipt `analysis/domino/MANAGE_RECEIPT.md`;
  tables `results/manage_tables.md`; a private chart page draws the books beside the chance
  book's (link not in the repo).
- **What it is for:** the direct comparison the setup-bar stop needed (it has it: the stop was
  the suspect and the suspect is guilty of a full R per loser, not of the pattern's edge), and
  the tables the deferred hierarchy rulings will be read from. It picks no cell.
- **Amendment A2 (2026-10-12, TVB-39; owner: "you may run your would-test-next"), five
  declared variants, one change each, on the same plain daily trades:** (1) only when the week
  is on your side at the break: better on the reversal, the continuation and the outside break
  (reversal C +0.28 with against +0.13; continuation C -0.20 against -0.53) but WORSE on the
  inside break (against the week A +0.18 / C +0.16 / D +0.38, with it -0.07 / -0.13 / +0.16), so
  by the declared reading it is not a general condition. (2) The hourly exit clock (first hour
  closing against the trade while the day is against it; 12.9k / 12.5k / 8.6k / 3.7k trades
  inside the venue's 208-day hourly window after the 2026-10-30 repair: strict entry, a fully
  observed entry day, the scan bounded by the cap; TVB-39 audit F1-F3): holds 9-11 hours instead
  of 48-72, losers shrink to less than half (-1.5 to -1.9 against -3.8 to -4.9), T1 before the
  exit falls by a third to a half; net per trade about the same (C_h - C: reversal -0.12
  [-0.26, +0.03], continuation 0.00, inside +0.23 [+0.06, +0.40], outside -0.26; A and D move
  within about a tenth). The repair moved 1,473 hourly rows (264 excluded as a partial entry day, 261 of them formerly
  scored); no paired interval gained or lost clearance of zero, and one paired point estimate
  crossed it, the inside D_h - D (-0.00 to +0.01, interval through zero both times; corrected
  2026-10-31, TVB-41 audit F2: "no sign" was wrong by that one line). (3) Half at T1 sits between A and C everywhere (reversal A -0.05,
  E +0.09, C +0.22). (4) Two taker fills (0.077-0.082 per trade): three lines stay positive net
  with their interval clear, the reversal exit-only book +0.14 [+0.02, +0.27] and the inside
  break's D +0.16 and D5 +0.16; six lines are negative net with the interval clear (reversal A
  -0.13; continuation A, B, C and E -0.31 to -0.32; inside B -0.15); the rest flat net; the
  reference -0.35 to -0.92 (corrected 2026-10-30, TVB-39 audit F8: "everything else flat" was wrong).
  (5) "Against" as under water (close through the entry price, week against): the same holding
  time, a slightly fatter tail, and the exit-only book does NOT lose more (C_u - C +0.20 [+0.09,
  +0.32] on the continuation, +0.04 / +0.04 / +0.23 elsewhere); A slips by a few hundredths, D
  unchanged. The lead's call on (5) was wrong. The trade viewer (`analysis/domino/trade_viewer.py`,
  local, 1H / 1D / 1W / 1M, grey context and coloured trade candles) draws every row with its
  three exits for the owner's own pass.

### TVB-43 the one-instrument bench (prereg 2026-11-01, `docs/experiments/tvb43_bench_prereg.md`, CONFIRMED by the owner the same day) -- a data product, no arm, no P&L claim

- **In trader terms:** the same management book (no price stop; out on a session close against
  the trade with the week against it; the ladder of structural targets; the chance book beside
  it; the hourly, under-water, own-clock and long-cap variants) run on ONE instrument, the
  E-mini S&P future, with fifteen years of tape, where "the day" is the Globex session (18:00 ET
  open, the owner's ruling of 2026-10-30). Nothing is added to the book and nothing is tuned.
- **Why:** run one read the book on 292 perps over about two years; this is a second tape for
  the same rules, with a bell, a weekend and a contract roll, to see whether the readings
  (targets get reached; the setup-bar stop is what loses; the clocks differ) look the same or
  not. Either answer is a finding.
- **Declared, side by side, none picked:** V0 the Globex day; V1 the regular-hours day (09:30 to
  16:00 ET) as the paired reading; the continuity ladder as a split of what every card already
  records (C0 every trade; C1 the week on your side at entry; C2 the week and the month).
- **The one mechanical change:** the engine's calendar counts sessions instead of calendar
  days (a holiday week of four sessions is a complete week; a Friday-to-Monday hold is one
  bar). Built 2026-11-01 on the owner's word as `census.use_calendar("session")`; the crypto
  book (`results/manage.json`, `manage_tables.md`) reproduced byte-identically through the
  switched code before any ES row existed.
- **Confounds named up front:** the contract roll (flagged and split, never dropped); one rising
  index over fifteen years (longs and shorts reported apart); short sessions and the 16:15
  break; the page's session labels (a Sunday-evening open is Monday's session).
- **Amendment 2026-11-02 (owner-ruled, prereg section 9): the entry fill.** The TVB-43 audit
  found that a session can OPEN past the trigger (a gap up for a long) and the engine still
  fills at the trigger, a price the session did not offer; on a 24/7 tape that cannot happen.
  The owner ruled both fixes as a declared pair beside the control, none picked: **open-fill**
  (the same trade filled at the session's open; a target the open had already passed is reached
  at the entry, zero) and **missed-entry** (the trade is not taken; the book on the units that
  did not gap). Computed in the runner from the control's rows, no engine change; every card
  carries `extras.gap` (open / untraded / null) and `extras.session_open`.
- **Numbers (2026-11-01, regenerated 2026-11-02, `analysis/bench/BENCH_RECEIPT.md`; percent
  per trade, equal size, no fees; both directions).** At the trigger (the control): on the
  Globex day (3,824 session units) every management book sits within a few hundredths of zero
  (exit only -0.05 [-0.11, +0.00]) and the chance book is the one line clearly below (-0.11
  [-0.15, -0.06]); on the regular-hours day (3,797) every book, the chance book included, sits a
  few hundredths above zero with the intervals clear (exit only +0.08 [+0.03, +0.14], chance
  +0.06). **The fill (1b):** 1,610 of the regular-hours day's units open past the trigger (581
  never print it); from the open its exit-only line is -0.08 [-0.13, -0.03] and on the units
  that did not gap -0.08 [-0.15, -0.01], the same reading as the Globex day (-0.05 at the
  trigger, -0.07 from the open; 204 gap units); the hourly clock's +0.16 is -0.00 from the open.
  The two days do not read a different sign once the fill is one the session offered. The gap
  units themselves, both ways: where the trigger never printed the line is the strongest under
  both fills (RTH +1.06 at the trigger, +0.42 [+0.27, +0.58] from the open), where the gap
  filled back through the trigger inside the session it is the losing line from the open (RTH
  1,029 units, -0.36); longs +0.06 and shorts -0.25 from the open on the regular-hours day. The
  stop swap (D5 minus the chance book, same rows) replicates in direction on the daily unit of
  both days (+0.11 [+0.08, +0.15] and +0.04 [+0.01, +0.06]) at a fifth to a tenth of crypto's
  size, is flat on weekly units and REVERSES on monthly units (-0.97 and -1.06, intervals
  clear). Longs carry both days at the trigger (+0.15 / +0.21); shorts lose on both (-0.32 /
  -0.09); the index rose five-fold over the sample. The roll: the units with a roll inside C's
  window read about a point higher, but that cohort is selected by how long C stays open, so
  the split does not size the roll's contribution (a back-adjusted rerun would); the flag is
  C's window only, the chance book's own window is read as a diagnostic (`extras.roll_ref`),
  and the sign difference between the two days' no-roll lines was the gap, not the roll. The
  continuity ladder as a split (at the trigger): the complement (the week against or unknown)
  reads HIGHER than the gated rung for the exit-only book on both days (RTH +0.21 [+0.11, +0.31]
  against +0.04); a gate would have removed the better-reading half. The hourly clock halves
  the losers on both days (an exit reading, survives the fill); its "every setup clear of zero
  on the regular-hours day" does not. T1 is reached at run one's rates (about two thirds of
  reversals and inside breaks, a third of continuations and outside breaks). Runs
  `es-globex-2011-2025` and `es-rth-2011-2025` sit beside run one on the viewer, Compare by role.

### TVB-44 the matched-pair study (prereg 2026-11-02, `docs/experiments/tvb44_matched_pairs_prereg.md`, CONFIRMED by the owner the same day, before any row was read) -- a data product, no arm, no selector

- **In trader terms:** take trades that looked identical at the trigger (same pattern, same
  timeframe, same direction, the week and the month on the same side) and ask what ELSE was
  visible at the trigger that differed between the ones that reached their first target and
  the ones that did not. Twelve things a trader could have seen: the setup bar's size, the
  setup bar against the instrument's normal range, whether volatility was building in the
  three bars before, how far price had already run (late entry), room to the first target in
  R, a weekly or monthly level at the trigger, how the targets were anchored, hammer or
  shooter, volume on the setup bar against normal, where in the week, bitcoin's day before
  (for crypto), liquidity and venue.
- **Why:** every surface so far says the trigger plus continuity does not pick the good trade;
  the information that does arrives after the trigger (the first hour, the fill). This asks
  whether anything BEFORE the trigger separates, and whether the same thing separates on an
  index future and on the altcoin universe (the owner's question: a common theme, or each
  tape its own story).
- **Declared, side by side, none picked:** the 292-coin run, bitcoin alone, ES Globex and ES
  regular hours on the clean-fill units (the trigger was an available fill). Every variable is
  reported whether it separates or not, with its direction and size. A variable is a THEME
  only if it separates the same way on the 292-coin run and on at least one ES day, both
  intervals clear of zero (the owner's rule); otherwise it is a reading on one tape.
- **What it is not:** no engine change, no filter, no composite score, nothing from after the
  trigger. A separation is a path worth naming; a non-separation is a path worth closing.
- **Confounds named up front:** twelve variables times three terciles will throw up chance
  separations (the theme rule is the guard); the fill on ES (clean-fill units first); the
  drift (longs and shorts are separate cells); bitcoin alone is a small sample; the altcoin
  universe is the coins listed as of 2026-10-10; the target ladder is the engine's (the one-R
  book is the check).
- **Built as fourteen, after the in-session Codex pass (prereg section 12):** liquidity
  withdrawn (the engine computes it from the snapshot's last 30 days: not known at the
  trigger); the ladder's depth and the nearest level's timeframe added as the prereg named
  them; the reach outcome read over the units that HAVE a first target, with "has a target"
  read beside it (the engine stores "no target" as "not reached", and the first run's
  late-entry theme was mostly that); the month side of weekly and monthly units from the
  unit's own trigger; the setup bar's size as the engine's `r_pct`; venue-era bars; small
  cells shown as "other".
- **Numbers (2026-11-02, `analysis/pairs/PAIRS_RECEIPT.md`; high third against low third
  inside the cells; both directions):** three variables met the theme rule. **Late entry (how
  far price had already run) is, first, "no target ahead":** the late third has a structural
  target far less often on every tape (292 coins 76% against 95%, ES 58% against 90%); when it
  has one it reaches it a little MORE (+2 pp crypto, +9 and +7 pp ES, the theme by the rule);
  and the exit-only book is worse when late on crypto (-0.31 per trade) and the Globex day
  (-0.19), inside the interval on RTH; the late crypto long makes more (+0.29, the drift), the
  late crypto short is the loser (-0.87); the equal-size book on the 292 coins +0.2k USD early
  against -166k late. **An expanded setup bar** reaches its target a little more on every tape
  (+3 to +7 pp, the one clean reach theme) and on crypto has fewer targets and makes less
  (-0.59; shorts -1.58, longs +0.47); on ES no money either way. **Room to T1 in R** is a theme
  by the rule and a construction (76 to 81 percent against 24 to 29 everywhere); its money is a
  crypto reading only (-0.74 per trade high against low, +144k against -240k USD; ES a few
  hundredths the other way). **The candle-size question:** on the 292 coins a loud run-up
  reaches less (-9.9 pp, longs and shorts alike, every unit) and makes less (-0.67 per trade),
  a big setup bar makes less (-1.08, the largest money effect of all) and heavy volume too
  (-0.33); on ES none of the three moves reach or money. Candle sizes before the move matter on
  crypto and not on the index future. **Open air is not bad money on crypto:** units with no
  target at all (14% of crypto, 22% of ES) read +0.38 per trade on the exit-only book on crypto,
  -0.17 on ES. Also crypto-only: the shared daily-and-weekly level earns +0.76 per trade
  against -0.05 for a plain break (ES nothing); Sunday entries reach 40.8% and read -0.45,
  Thursday +1.25; bitcoin's previous day moves the exit-only book by 1.3 points between its
  states but not the reach rate; the main dex earns +0.47 per trade more than xyz. Nothing
  separated anywhere: hammer or shooter on money; the anchor beyond its construction; the
  week's position on ES. Paths named, none run: "early in the move" as a declared arm on both
  tapes; "a loud run-up", "an expanded setup bar before a short" and "the weekend sessions" as
  kill tests on crypto; a direction-relative bitcoin variable as an amendment.

### TVB-45 the sector continuity breadth look (2026-11-19) -- EXPLORATORY, a count, no arm, no P&L, no prereg

- **Trader terms:** take each of the eleven sector funds and ask, at every daily close, whether
  price is above the open of the week, the month, the quarter, the half-year and the year.
  Above all of them = the sector is in full agreement up. The day it stops being so is a CRACK.
  Then watch what a crack does: heal (back above everything) or go deep (lose three or more
  of those opens). Periods that opened at the same price count as ONE level. Nothing is bought
  or sold; this is a census of states, built in conversation with the owner, who chose the
  stack (hourly out, quarter and up in) and the scope (all sectors, as breadth and rotation).
- **Why it exists:** the owner's belief that any edge sits in continuity as regime
  identification, and the observation that conflict between timeframes may be where to look
  first.
- **Numbers (`analysis/sector/RECEIPT.md`; both directions):** about half of cracks heal after
  one level; each further level is LESS likely than the last (47%, 37%, 28%); every level lost
  6 to 9%. **How tightly the levels are stacked under price is the strongest read:** third
  level about three daily swings away 31% deep, thirteen swings away 10%. **A subsector fund
  that has stayed out for one to four weeks** about doubles the chance of a deep sector crack
  within ten days (26 to 36% against 13 to 19%, four pairs); the day it first cracks carries
  nothing. **The count of large names already cracked** looks like a tell (10% deep with 0 to
  2 out, 23% with 7 to 10) and is mostly the cushion seen from inside: it does not improve the
  ranking of unseen cracks (0.694 with or without it). **High-beta followers** (beta 1.5 or
  more against the sector, not a top weight) amplify about as much up as down; after a sector
  had lost two or more levels the next day averaged up. A counting trap is recorded: counting
  shared opens separately made each further level look more likely, the opposite of the truth.
- **Paths named, none run:** the stacked-levels cushion and the stayed-out subsector as fields
  on a watch table or notice, logged forward; the leader and follower trade inside the day
  (the daily look cannot see it). **Kill tests that landed:** the count of large names as
  independent information on breakdowns; the follower as information beyond size.
- **Limits:** today's holdings and today's high-beta names (hindsight); sectors crack on the
  same dates (few independent events); daily closes only; no tests, no audit yet.
- **Addendum, TVB-46 (2026-11-21), the November 2026 drop (receipt items 8 to 11; still a
  count, no arm):** the owner asked whether the read would have warned of the fall and which
  vehicle would have carried it. **It did not call the top:** SPY made its high close on 10-06
  with only 2 of 11 sectors in full agreement up, but in history a narrow tape at a high was
  followed by FEWER 7% drops than a broad one (6% against 14%). **Shorting every crack since
  June was flat:** 87 healed cracks cost about 1% each, 12 that did not heal paid it back
  (+5.8% over 99); technology was seven small losses then +24.7%, and the false alarms carried
  the same semiconductor flag as the real one. **Vehicles, with hindsight:** the ten largest
  names tracked the fund; the high-beta followers made about twice the fund (size again); the
  pair against SPY paid only where the sector was the source (technology +13.8%,
  communications +12.6%); the spread between names inside technology (AAPL -1% to INTC +52%)
  was wider than between vehicles and nothing here picks the name. **All nine sectors in
  conflict for five sessions or more** (27 earlier cases since 1999): SPY higher 20 sessions
  later 23 of 27 times, +3.4% on average against +0.75% for an ordinary day, in every
  distance-off-the-high band; but most deep cases entered from below after a low, and this
  spell entered from above with SPY down 8.6% inside it, outside the sample. Without the week
  level the market was not in the state on 11-20 (staples still held).

### TVB-46 the near-miss study (2026-11-21) -- EXPLORATORY, a count with a theoretical book, no arm, no prereg

- **Trader terms:** the owner is weighing an exit 5 to 10% short of the target, because the
  targets (a prior day's high or low and the like) act as exhaustion points that price often
  nears without tagging. So take daily reversal patterns that triggered, did not go outside on
  the entry day, and were stopped out before reaching their target, and measure how far toward
  the target each one got. Three families whose stop and target are unambiguous: the 2-2
  reversal, the 2-1-2 reversal and the 3-1-2 (target = the far wick of the bar before the setup
  bar or of the 2 or 3 before the inside bar; stop = that bar's other extreme). 142 names (the
  sector funds, their ten largest holdings, the high-beta followers), daily bars since 2000.
- **Numbers (`analysis/nearmiss/RECEIPT.md`; both directions):** 34,940 failed patterns got 43%
  of the way at the median. Only 6.6% got within the last 10% and 2.9% within the last 5%; the
  share thins steadily toward the target with **no pile-up just short of it**. Moving the exit
  to 95% or 90% of the way rescues 3% or 7% of the losers and gives up slightly more on the
  winners (-0.012% and -0.015% per trade); the full target is best in every family and split.
  The target is close (0.4 to 1% of price) and the stop far (about 2%), so three in four
  entries that did not go outside on the entry day win, mostly the same day: +0.200% per trade
  on that cohort. **Put back the 22% of entries whose entry day went outside** (unknowable at
  entry) and the book is -0.234% per trade, or -0.081% if every such day that also touched the
  target is counted as a win.
- **The week, month and quarter (same day, the owner's direction; receipt items 6 to 9):** the
  same patterns on weekly, monthly and quarterly bars, walked on the daily bars inside them so
  the order of events is known and going outside after the entry is a real exit. Owner's
  ruling folded: the 3-2-2's stop is the 3 bar's extreme. **Same answer on every timeframe:**
  stopped-out patterns got 41 to 43% of the way at the median, 5 to 7% of them within the last
  tenth, and the share thins toward the target with no pile-up. The early exit costs more the
  higher the timeframe (week -0.014% / -0.017% per trade at 95% / 90% of the way; month
  -0.050% / -0.091%; quarter -0.174% / -0.276%). About two in three entries reach the target
  (week 68%, month 69%); one in ten goes outside after the entry and those die early (median
  20% of the way). The books sit near zero (week -0.062% per trade, month +0.131%) and split
  by side with the survivor names' drift. Week targets were reached in a median of one to two
  sessions, month targets in three to nine.
- **The owner's what-if (receipt item 10; a curiosity, one point on a curve):** take profit at
  40% of the way to the target and only trade setups with 4% or more to the target. Week:
  9,903 trades, 68% wins, average win +3.0% against average loss -6.7%, -0.14% per trade (the
  same trades held to the target: 47% wins, -0.25%). Month: 75% wins, +3.8% against -11.1%,
  +0.01% (held: 56%, +0.24%). Quarter: 77% wins, +5.2% against -18.3%, -0.21% (held: 60%,
  -0.21%). The win rate lands within about a point and a half of the break-even rate each
  time; longs gain and shorts lose under both exits (survivor names).
- **Paths named, none run:** what at the entry anticipates the bar going outside (one in ten on
  the week and above, one in five on the day); the holding period an option on a week or month
  target would need. **Kill test that landed:** the exit 5 to 10% short of the target, on the
  day, week, month and quarter.
- **Limits:** today's names (survivors); daily bars cannot order events inside one day; fills
  at the level; the rev strats still held out until the owner rules their stop.

### TVB-47 the exit lab (2026-11-23) -- EXPLORATORY, a count with a theoretical book, no arm, no prereg

- **In trader terms:** the monthly reversal trades from the near-miss study (2-2, 2-1-2, 3-1-2
  and 3-2-2 reversals on monthly bars, entered and managed on daily bars), each run nine ways:
  held to the pattern's own target and stop (the control), or with ONE simple exit laid on top:
  out at 40% of the way; out when a day breaks the prior day's low; a give-back trail (Guardian's
  trailing stop translated to the stock: on after a third of the way, out after giving back half
  the distance); a Chandelier ATR trail; a close back through the 9 EMA; RSI closing under 50; a
  Bollinger band tag; out after ten sessions. Every setting is the tool's usual default.
- **What it said (receipt item 11):** 10,376 entries on 142 names since 2000. The control makes
  +0.14% per trade (69% wins, +5.0% against -10.6%). Every added exit lands between -0.06% and
  +0.09% per trade. They are very different trades to sit in (the prior day's low: 46% wins,
  +2.1% against -1.8%, two sessions; 40% of the way: 83% wins, +2.2% against -10.4%), and the
  same trade on the bottom line: what each rule saves on the losers it gives back on the
  winners. Longs gain and shorts lose under every exit (survivor names).
- **Both directions:** the 2-1-2 reversal and the highest-beta third of names are positive under
  most exits; the middle-beta third and the short side are negative under all of them. None is
  a selection.
- **The chart tool:** `pine/reversal_exit_lab.pine`, a strategy with the exit as a toggle and a
  table of all nine exits for the chart's own ticker. Its table matches the Python count to the
  third decimal on the same bars.
- **Not counted:** option prices (the shape and the holding time are most of an option trade);
  week patterns (they need an hourly chart); continuations; the rev strats.

### TVB-49 the spike-fade event study (2026-12-18) -- EXPLORATORY, a count, no arm, costs added for MyFundedPerps only, definitions committed before the first read

- **In trader terms:** every time the hip3-scanner `[SPIKE]` alert would have fired (a coin moves
  at least 3x its normal 15-minute range, or 0.75%, off the last 15m close), fade it: short the
  up-spike, buy the down-spike, at the alert price, and look 15 minutes, 30 minutes, 1 hour and
  4 hours later. Hyperliquid 2026-10-27 to 12-18 (15,022 alerts, 179 coins) and Binance 1m
  2026-06-01 to 12-17 (34,985 alerts, 173 coins). Receipt: `analysis/momentum/SPIKE_FADE_RECEIPT.md`.
- **What it said:** shorting up-spikes was in profit 1 hour later 57-60% of the time, median
  +0.2-0.3%, but the AVERAGE was +0.04%: the worst 10% went 3.7% or more against within the hour,
  the worst 1% 14% or more, and the worst 5% of shorts gave back about 90% of what the other 95%
  made. Buying
  down-spikes: Binance 61% / average +0.27%, Hyperliquid's later window 54% / +0.04% (October and
  November were flat on both venues).
- **Both directions, the split that separates:** spike size. 3-4x spikes revert (62-64% in
  profit after 1h); 6x-and-up spikes continue (25-42%, median -0.3% to -0.9%, worst 10% 8-11%
  against). The bigger the spike, the worse the fade. Moves local to the Hyperliquid book (not on
  Binance) fade with a third of the tail (1.7% vs 5.3% worst 10%), before any fill or spread cost.
  Key levels, two-sided bars, funding and weekday showed no separation; the US open hour is worse
  for down-spike fades. None is a selection.
- **The alert text:** its "(Nx its normal range)" is 3.0x by construction, so it cannot show size.
- **SMD v5.1:** ported to Python, parity with TradingView on every bar of two 18-day tests. It fires
  about 4 times as often, has no US-open clock bias (4.5% vs the scanner's 12.8%), and its extra
  alerts fade worse (54% vs 59%).
- **Scalp view (same day, owner's ask: "how I would trade it", a timed exit after 1, 2, 3, 5, 10 or
  15 minutes, split by majors vs alts and liquidity; post-hoc to the study, its own definitions
  committed before its numbers were read):** enter at the close of the alert minute, out N minutes
  later. At 1 to 5 minutes it is a coin flip: shorts 52-55% in profit, average 0.00%; buys 56-59%,
  average -0.03% to +0.05%. At 10 to 15 minutes: shorts 58-59% / +0.03% to +0.04%, buys 60% /
  +0.10%, which is $0.30 to $1.00 per $1,000 traded before any cost. The reversion is not quick:
  a short's best point is 0.19% in the first minute while the worst 10% are 0.82% against.
  **Coin groups:** no group stands apart (51-61% in profit everywhere); majors are the weakest,
  liquid alts no better or worse than thin ones, the tail a little wider as liquidity falls.
  **The risk:** the minute the whole market spikes at once. 2026-08-22 05:09 UTC, 124 coins
  alerted down together and a $1,000 buy on each was down $10,870 two minutes later. Over six
  months a lone coin's spike fades better than a market-wide one, but that flips in December on
  both venues. **Size, entered after the big minute:** shorts of 6x up-spikes win 57-61% but
  average negative (small wins, large losers); buys of 6x down-spikes average +0.3% to +0.6%
  within 5 to 10 minutes on Binance, the opposite on Hyperliquid's four days. Hyperliquid's thin
  coins often do not trade at all in the next minute (37-45% of positions unchanged).
- **Deployment check on MyFundedPerps (same day, owner's ask: is there enough left to trade on
  his MFP account with the Reduced Fees add-on; costs looked up, definitions committed before
  any net number was read):** MFP fills crypto off the Binance book and lists 34 of the 173
  coins, which carry 18% of the alerts (about 32 a day). A round trip there costs 0.02%
  commission (0.06% without the add-on) plus about 0.02% to 0.03% of spread, which is one tick
  in calm trading and 1.6 to 1.95 ticks at the alert minute. **Shorting up-spikes:** flat before
  costs on these coins, so it loses at every hold after them (-0.03% to -0.07% a trade,
  -$907 to -$2,032 on 2,846 trades of $1,000). **Buying down-spikes:** loses at 1 to 2 minutes,
  then keeps +0.01% to +0.04% a trade at 3 to 15 minutes ($0.06 to $0.39 per $1,000; +$214 to
  +$1,351 on 3,429 trades), up on 62% of days, not distinguishable from zero day to day
  (-0.05% to +0.14%) and negative without the five best days of 194. At the standard fee it is
  zero or below. **A resting limit at the line** reads better on paper (+0.05% to +0.09% on
  buys) but all of that comes from wicks that snap back within the minute, a middle of 6 to 12
  seconds past the line, where MFP's two-check fill rule is least certain; when price keeps
  going the limit is the worse fill (-0.23%). Hyperliquid is not netted: its fee alone is 0.09%
  a round trip.
- **Sandbox wick-fill experiment (started 2026-12-18, owner's go):** real limit orders rest at
  both alert lines on ten MFP coins every 15 minutes ($500, 1x, the owner's sandbox account
  only), with a market close 10 minutes after any fill. It measures how often MFP fills the line
  when its book only touches it for a few seconds, which decides whether the resting-limit
  numbers above are reachable. It is a venue test, not a test of the fade. One-bar trial: 20 of
  20 orders accepted, no line reached. The week run started 22:45 ET the same night (ends about
  2026-12-25); its first night placed 640 orders, none refused, and still reached no line.
- **TVB-50 line check on history (2026-12-19, owner's question: the scanner's line wanders with
  how busy the coin was; would a line fixed per coin read differently? Exploratory, definitions
  fixed before any outcome was read, parity with the receipt's 6,275 touches first):** three
  lines from the last 15m close, the same 10-minute fade, 34 MFP coins, July to mid-December.
  **The scanner's rolling line** (about 1.45% away): shorts 60% in profit, -0.007% a trade; buys
  62%, +0.117%. **A near fixed line** (one "stress 15-minute bar", about 1.56% away): the same
  trade with twice the touches and no better (shorts -0.024%, buys +0.090%); it doubles the alert
  count, it does not cut it. **A far fixed line** (a quarter of the coin's "stress day", the
  owner's yardstick, about 3.6% away): one touch a coin every six days; shorts 62% in profit,
  +0.238% a trade (+0.025% to +0.434%), buys 66%, +0.237% (-0.028% to +0.567%), before costs.
  That reading leans on few days (the five busiest hold 35% and 44% of the trades; without the
  five best days +0.047% and +0.017%), the short side is positive only around the 10-minute
  hold, and the worst 5% of trades average -4.8% and -6.0%. On the ten sandbox coins: about
  $0.33 a short and $1.25 a buy on $500, neither distinguishable from zero. Entering a minute
  late halves the short's paper result and costs the buy little.
- **TVB-50 three more sandbox arms (started 2026-12-19, owner's go the same day):** the far line
  traded two ways on two accounts, and a market twin of the wick-fill arm on a third. Same ten
  coins, $500, 1x, out at market 10 minutes after the fill. **Far line, resting limits**
  ("API Sandbox 3"): a buy below and a sell above at each 15-minute open, 2.9% (ETH) to 4.7%
  (1000PEPE) away, fixed for the run. **Far line, market at the alert** ("API Sandbox 4"): one
  market order the moment the middle of MFP's book reaches the line. **Scanner line, market at
  the alert** ("API Sandbox 5"): the same market route at the line the wick-fill arm rests its
  limits on, which is how the owner trades the alert by hand. Each touch is read as a pair: the
  market fill against the line and how late it was, whether the limit filled, and what each
  made over the same 10 minutes. It measures fills and costs, not edge; under 20 pairs every
  pair is listed. Far pair 14 days (to 2027-01-02), the near twin to the end of the wick-fill
  week. A one-trade probe first: a $500 market buy of ETH filled at the ask, half a tick above
  the middle, 0.18 s after it was sent, and the sandbox charged 0.03% a fill (MFP's standard
  rate, three times the owner's). First bar: 20 of 20 far limits resting, the two far arms on
  the same lines, the near twin on the wick-fill arm's lines exactly.
- **Close-out of the four sandbox arms (ended early 2026-12-23, TVB-61, on the owner's word, to
  free the price connections for the drops-only program):** the wick-fill arm and its market twin
  ran 4 days 20 hours of 7, the far pair 4 days 8 hours of 14. Nothing was open at the stop.
  **Does MFP fill a limit resting at the line on a wick? On the sandbox, yes:** 59 of 60 reaches
  filled, 35 of 36 that lasted under half a second, at the limit price, 0.72 s after the reach in
  the middle. **The two routes on the same 66 touches (14 moments, $500 a trade):** the market
  order at the touch made +0.124% a trade before fees (+$40.84; +$34.24 at 0.01% a fill), the
  resting limit +0.026% on the 60 it traded (+$7.80; +$1.80 at 0.01%). Where both traded, the
  limit made $0.39 less: the market order filled 1.35 s later and, in a fast spike, further
  through the line. **By side, the same on both routes:** buys positive (market 29 of 45 in
  profit, +0.213%; limit 24 of 39, +0.148%), sells negative (market 10 of 21, -0.067%; limit 7 of
  21, -0.201%), from ten buy moments and four sell moments. **The far line** was touched once
  (ETH, +$6 either way). This reads fills and costs; 14 moments say nothing about edge. A
  correction came with it: the wick-fill report's dollar total had been doubled (per-$1,000
  results added for $500 trades); the account's own change showed it; fixed with a test.
- **Not counted:** a real quote history (the spread is estimated from the trade tape on 119
  sampled alerts); latency; whether MFP fills a resting limit on a wick (being measured in the
  sandbox, above); coins that died (survivorship); the mid vs trade price.

### TVB-51 first sandbox trades, the exit replay and a walk-forward what-if (2026-12-20) -- EXPLORATORY, no arm changed, no prereg

- **In trader terms:** the first day of sandbox trades read for how far each went for and against
  the fade inside its 10 minutes, a list of profit-lock, trailing, target and stop-loss exits
  replayed on the logged order book with the 10-minute exit kept underneath, and a readout by
  "moment" (coins that spike together count once) to watch whether the pattern shifts. Separately,
  on 5.5 months of replayed alerts: five ways of adapting as alerts arrive (follow the side that
  has been paying, an online model, a tree model rebuilt weekly on everything or on the last 45
  days, pick the hold that has been working) against taking every alert, each frozen at midnight
  UTC and taught only on finished trades.
- **Numbers:** scanner line by market order, 32 trades in 5 moments, +0.143% a trade before fees;
  best point +0.47% at about 170 s, worst -0.71% at about 10 s, 0.32% given back. No replayed exit
  beat the timed exit on these trades (a stop at +0.2% after +0.3%: +0.047%); on the 10 sells
  (one moment) locks and targets from +0.3% read 0.00% to +0.09% against -0.03%. Walk-forward,
  26,323 alerts after a 0.032% cost: every alert +$3,745 on $500 a trade; the weekly tree models
  +$6,835 and +$7,702 (against every alert +$3,090 and +$3,957, both ranges through zero); the
  online model +$3,511; follow-the-side +$2,134; pick-the-hold -$649.
- **Cross-arm:** the simple "do what has been working" rules lost to not adapting, while the tree
  models' forecasts did sort unseen alerts (lowest fifth about -0.04% to -0.09%, highest about
  +0.23%). Both rest on one period and perfect fills at the line.
- **Not counted:** fills and spread in the walk-forward; 5 moments is the whole live sample.

### TVB-51 the model arms: `model_edge` and `model_full` (2026-12-20) -- RUNNING on "API Sandbox 6" and "API Sandbox 7" from 2026-12-20 18:01 ET to 2027-01-17 18:01 ET, as a service on the owner's server; exploratory

- **In trader terms:** the scanner-line fade by market order with the 10-minute exit, on all 34
  MFP coins, but only on alerts a model rates. The model is the walk-forward's 45-day tree model
  rebuilt on what a live runner can see (MFP's own feed): how far the line is, the coin's normal
  range, how many other MFP coins are already alerting, the hour, and where the line sits against
  the prior day, week and month extreme. Each arm keeps a simulated $10,000 prop account (fail at
  $9,500 with open trades counted, pass at $11,000 closed, floor never moves, then start again)
  and sizes every trade as a multiple of the room above $9,500: `model_edge` 2 x room, at most 3
  trades open ($1,000 first trade); `model_full` 4 x room, at most 3 open ($2,000 first trade).
  Every alert is logged with its forecast whether traded or not.
- **Numbers (history only, no live trade yet):** on MFP coins after cost the live-input model kept
  +0.073% a trade on 2,864 of 4,800 alerts (+$1,038 on $500 a trade) against +0.012% (+$294) for
  every alert; its lowest fifth of forecasts made -0.05%, its highest +0.20%. As a $10,000 account
  over 155 days: 2 x room never touched the floor in the kind or the unkind ordering of
  same-minute alerts and took 120 to 195 days to pass; 4 x room passed in about 53 days in the
  kind ordering (92%, no fails) and failed 76% of the time in the unkind one.
- **Cross-arm:** against near_market (same trade, every alert, $500 fixed, ten coins) these add
  the model's filter, 24 more coins, and sizing that grows and shrinks with the account. With no
  model the same sizes failed far more often on the history (2 x room, unkind ordering: 72%
  against 0%). The first draft of the live inputs, without the prior levels, lost most of the
  sorting (+$414); the levels or the 173-coin counts each restored it.
- **Not counted:** fills, fast-move spread, swap; one period; the choice to add the levels was
  made on this same history. The model's edge over every alert has a range through zero.
- **Read 2026-12-24 16:54 UTC (TVB-62), 3.3 days in, not a close-out:** 21 trades each from 16 moments,
  13 in profit; $9,930.20 at 2 x room and $9,848.54 at 4 x room. The 14 buys made +$39.75 and +$77.09;
  the 7 shorts lost $109.55 and $228.55, and one ZEC short is $104.83 and $219.09 of that. On paper the
  alerts the model rated above the cost averaged -0.236% and the ones it rated under it +0.113%
  (16 and 18 moments: too few to read).

### TVB-53 the model arms read as an ordinary account, and one correction (2026-12-22) -- EXPLORATORY, no arm changed

- **In trader terms:** the same rated trades as `model_edge` and `model_full`, asked a plainer
  question: how much drawdown for how much return, with no pass or fail line.
- **Numbers (history, 155 days, alert-line fill, market-order cost 0.045%):** at 10% of the
  account a trade, rated alerts returned +5.6% with a 5.7% drawdown; every alert returned -3.5%
  with 11.6%. Doubling the size roughly doubled both. A fill at the close of the alert minute
  instead of at the line turns the rated account to -8.8%.
- **Correction to the card above:** its "kind ordering" of same-minute alerts was alphabetical by
  coin, not the order they came. With a random order and market-order cost, 2 x room passes 96%
  and fails 0%; 4 x room passes 56% and fails 43%, not 92% and 0%.
- **Cross-arm:** left to run with no target, 4 x room touched its floor in 67% of runs and ended
  at -1.0% in the middle case; 2 x room never touched it and ended at +4.3%.
- **Not counted:** the same history the filter was built on, so this is not new evidence.

### TVB-54 stress tests of the model behind `model_edge` and `model_full` (2026-12-22) -- EXPLORATORY, no arm changed

- **In trader terms:** is the model finding something, and could a plain rule do the same job?
- **Numbers (history, 155 days, 34 coins, after 0.045%):** the model averaged +0.060% a trade; only
  1 of 60 copies taught on scrambled results did as well. Buying every drop and never shorting, with
  no model, averaged +0.059%. Drops the model rated averaged +0.115%.
- **What it leans on:** taking out the prior day, week and month highs and lows cost most of the
  edge; taking out the time of day cost nothing. 30, 45 or 60 days of teaching read alike.
- **Cross-arm:** shorts lost money and used slots, but they paid in June, July and December, so
  "never short" may belong to this period and not to the trade.
- **Proposed, not agreed:** run every spike, buys only, the model, and the model on buys only, once,
  on Binance history before June 2026 with the rules written first; then a buys-only sandbox arm.

### TVB-55 the spike fade on a year it had never seen (2026-12-22) -- RULES WRITTEN FIRST, one run, no arm changed

- **In trader terms:** four versions of the ten-minute fade on June 2025 to May 2026: every spike, buy
  drops only, the model (as on Sandbox 6 and 7), and the model on drops only.
- **Numbers (320 days, 34 coins, after 0.045%):** average trade -0.192%, -0.274%, -0.329%, -0.479%. By the
  reading fixed in advance none held. The model did not sort: 48 of 60 scrambled copies did as well.
- **Why:** 2025-10-10. The fade bought into a market-wide liquidation with no stop; its 184 alerts
  averaged -10.4%.
- **After the result, without that day:** buying every drop +0.107% (+0.022 to +0.194), the model +0.033%.
- **Cross-arm:** shorts lost in both periods. Buying every drop did as well as or better than the full model in
  both. A 10% stop held the account drawdown near 5.5% in both, but the average trade stayed below zero.
- **Proposed, not agreed:** drops only, no model, three slots, a wide disaster stop, tested once on the
  still unopened year before June 2025 with the rules written first.

### TVB-56 buy the drops with a kill switch (2026-12-22) -- RULES WRITTEN FIRST, one run, no arm changed

- **In trader terms:** buy every drop alert on the 34 coins, out ten minutes later, never short, no model,
  three slots. Four versions: no switch; a 10% stop; no new trades for a day after a 3% loss; no new trades
  for a day once ten coins drop together.
- **Numbers (July 2024 to May 2025, after 0.045%, 10% a trade):** +41.5%, +33.6%, +23.6%, +10.9%, each with a
  drawdown of 3% to 4%. Average trade +0.244% / +0.203% / +0.158% / +0.107%, every range above zero: held up.
- **The switches:** none earned its place on this year, whose crashes bounced. On the days with 2025-10-10 in
  them the loss switch cut the drawdown from 14.4% to 6.1% and kept the return. It is insurance.
- **Prop test:** the loss switch passed as often or more in three of four cells and failed no more in any.
- **Cross-arm:** shorts lost in all three periods. The model did not clearly beat buying every drop in any
  of the three. Late fills take half the profit in one period and all of it in the other two. The newest
  period pays the least.
- **Correction:** the 10% stop of TVB-55 was filled too kindly; see the receipt.
- **Proposed, not agreed:** two sandbox arms, drops only, with and without the loss switch.

### TVB-57 the two drops-only arms (2026-12-22) -- BUILT 2026-12-23 (TVB-59), REVIEWED AND CHANGED (TVB-60), RUNNING on "API Sandbox 8" and "API Sandbox 9" from 2026-12-23 20:40 ET to 2027-01-20 20:40 ET (TVB-61)

- **In trader terms:** buy every drop alert on the 34 coins, out ten minutes later, three open at most, sized at
  2 x the room above $9,500. One account with no switch, one that stops buying for a day after a 3% loss.
- **Numbers:** over all three periods the three slots made +0.129% a trade after costs (+0.081 to +0.172), with
  the switch +0.102%. Every drop without the slot limit made -0.018%: one day, 2025-10-10, takes it below zero.
- **A normal 28 days:** +$228 (-$191 to +$866) without the switch, +$173 (-$156 to +$547) with it. About one
  month in six loses.
- **Cross-arm:** a month cannot settle the edge. It can settle the fills.
- **Status:** `SPIKE_FADE_REVIEW_PACKET.md` goes to a second model first. Rules not yet confirmed by the owner.
- **Changed 2026-12-23, after the review, confirmed by the owner:**
  - The switch account now stops buying for a day after ANY drop alert, bought or skipped, would have closed
    3% or more down (middle of the book at the touch to the middle ten minutes later, less 0.045%). The
    first version read only the three trades it held, and on 2025-10-10 those three closed 0.5%, 2.8% and
    2.6% down, so it never tripped.
  - Both accounts keep retrying the ten-minute sell until flat and log every try.
  - New switch, three slots, 10% a trade, true order: +21.1% with a 3.1% drawdown (Jul 2024 to May 2025) and
    +29.1% with 5.9% (Jul 2025 to Dec 2026); no switch +39.7% / 4.3% and +34.6% / 12.2%. About half the
    return given up in a calm year, drawdown halved over the crash. The numbers and the 28-day figures above
    this line are for the first version.
- **The new switch replayed under the live rules (TVB-58, 2026-12-23, hindsight):** +20.7% / 3.2% and +28.3% / 5.9%.
  Opened on any day of July 2025 to December 2026, 90% of prop accounts passed and none failed (no switch 73% / 18%).
  A normal 28 days is +$159 (-$163 to +$533), behind the no-switch account in 73% of months. On 2025-10-10 it had 13
  bad readings before the collapse, the first almost 9 minutes ahead. `SPIKE_FADE_REVIEW_PACKET.md` section 13.
- **Built (TVB-59, 2026-12-23):** the owner approved the rule table. The finished program was run on the real trades of
  four crash days. On 2025-10-10 the no-switch account lost $564 and failed at 21:17 UTC; the switch account stopped
  buying at 21:03:57 and lost $112. On the other three days the switch cost money: +$169 against -$8, +$221
  against -$20, +$36 against -$54.
- **After the Codex review (TVB-60, 2026-12-23): the rules are the same; how the program survives trouble
  is not.**
  - In trader terms: a filled buy now always has its ten-minute sell, even when the account feed is silent;
    a buy whose fate is not known keeps its slot; there is no new buy while the account feed is down; a
    stop says whether both accounts are confirmed flat.
  - Three owner rulings: the floor counts fees paid on open trades and is checked at a close; no wait after
    an outage; the two gaps in the Sandbox 6 and 7 program are fixed with the rollout.
  - The four crash days above replay to the cent as before the changes.
- **A fifth day, and a correction to "none failed" (TVB-60):**
  - 2026-08-22, 05:09 UTC: 22 coins alerted inside one minute. The program bought the first three its feed
    showed (NEAR, SUI, 1000SHIB, $989 each) and sold them ten minutes later at -$73, -$67 and -$40. Day
    result -$185 on either account. Lowest equity $9,564: $64 above the floor.
  - "90% of prop accounts passed and none failed" holds for seven of eight orderings of same-minute
    alerts. In the eighth, 101 of 459 start days fail, all at that one moment.
  - On that morning's real trades, 132 to 169 of the 1,540 possible sets of three coins take a fresh
    account through $9,500. No failure rate follows from one morning.
- **Started (TVB-61, 2026-12-23 20:40 ET):** both accounts at $10,000, running on the server beside the
  Sandbox 6 and 7 program. No trade in the first hour: no drop alert fired. One deliberate stop with nothing
  open: both accounts confirmed flat by MyFundedPerps, and the restart kept the account, the attempt and the
  end date. Still to see: a first buy with its sell ten minutes later. `deploy/SPIKE_FADE_RESTART_NOTES.md`
  section 6.
- **Read 2026-12-24 16:54 UTC (TVB-62), 15 hours in:** no drop alert, no trade, both accounts at $10,000.
  Lines at all 61 quarter hours, 0 restarts. The Sandbox 6 and 7 program saw 29 alerts that day on the
  same coins and every one was a jump, so there was nothing to buy. The first buy with its sell is
  still to see.
- **Cross-arm:** the switch protects against a crash that lasts longer than ten minutes. A wave that is
  over inside ten minutes is carried by the size and the three-trade cap alone, on both accounts alike.

## Maintenance rule

Every round: add a card per new arm (trader terms FIRST, then numbers),
update the numbers on re-run arms, and record cross-arm observations.
Plan-mode design sessions restate every proposed arm in this file's
vocabulary before the prereg is committed, and check the restatement
with the user.
