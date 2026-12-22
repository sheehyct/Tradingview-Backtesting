# The spike fade on a year it has never seen (TVB-55): rules written first

Written 2026-12-22, committed BEFORE any price of the test year was downloaded. The owner said to run it.
Everything known about this strategy comes from 2026-06-01 to 2026-12-17. "Buys only" was noticed AFTER
looking at that period, so this is its first fair test.

## The data

- Binance USD-M one-minute bars, 2025-06-01 to 2026-05-31 UTC, kept in their own folder. Same 173 coins
  and same 34 MyFundedPerps coins as before, where Binance had them listed at the time.
- The first 45 days only teach. Scored days: 2025-07-16 to 2026-05-31 (320 days).
- The year before that (up to 2025-05-31) is NOT opened. It stays in reserve.
- The table builder is first rehearsed on the known period and must reproduce the known table exactly.

## The trade, unchanged

Scanner line (3 x normal 15m range, at least 0.75%), fade it, out 10 minutes later, no stop, no target.
Filled at the line, 0.045% a round trip (market order both ways). Same coins, settings and code as the
sandbox arms. Nothing is tuned on this year.

## The four rules compared

1. **Every spike:** fade all of them.
2. **Buys only:** buy every drop, never short a jump. No model.
3. **The model:** the 45-day tree model, rebuilt weekly on past alerts only, traded above 0.032%. This is
   the rule on API Sandbox 6 and 7.
4. **The model, buys only:** rule 3 with its shorts left out.

## How it will be read (fixed now)

- Each rule's average trade after cost, with the 90% range from redrawing whole days:
  **held up** = the whole range is above zero; **leaning** = average above zero, range touches zero;
  **did not hold** = average at or below zero.
- **Never short:** if shorts average zero or better after cost, the idea is dropped. If they lose, it
  stays a candidate.
- **Does the model sort:** 60 copies taught on scrambled results. It sorts if at most 3 of 60 match its
  average, and, inside the buys, if at most 3 of 60 match its rated-less-skipped gap.
- **Does the model beat the plain rule:** rule 3 less rule 2 and rule 4 less rule 2, average trade, with
  the 90% range of the difference.
- **Return against drawdown:** $10,000, 10% a trade, three slots, random order inside a minute, for all
  four. The ordinary reading comes first; the prop test (2 x and 4 x room) second.

What size of edge can be seen: the known period gave about +/-0.08% on 155 days, so expect roughly
+/-0.055% on 320. An edge of 0.06% is only just visible. "Leaning" is a likely answer even if it is real.

## Also shown, not used for the readings above

Fill at the close of the alert minute; each month by side; the average without the best five days; the
model without its clock inputs; the exact model file running on the sandboxes (taught on November and
December 2026, so this year is new to it); the coins MyFundedPerps does not list.

## Limits known now

Coins are today's list, so ones that died are missing. Fewer coins were listed in 2025. This year comes
BEFORE the known one: it tests whether the edge is general, not whether it is still there tomorrow. It is
run once. If a bug is found, the fix and both results are shown.

No result here changes a running arm. What follows from it is the owner's decision.
