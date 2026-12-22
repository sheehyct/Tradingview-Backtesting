# Buy the drops with a kill switch, on the last closed year (TVB-56): rules written first

Written 2026-12-22, committed BEFORE any price of the test year was downloaded. The owner agreed to run the
simple version on this year and asked for a kill switch. Everything below was chosen on 2025-07-16 to
2026-12-17, with the crash of 2025-10-10 already known, so it needs a year it has not seen.

## The data

Binance USD-M one-minute bars, 2024-06-01 to 2025-05-31 UTC, in their own folder. Same coin list, where
Binance had the coin then. First 45 days only teach; scored days 2024-07-16 to 2025-05-31 (320 days).
Known from the news, not from our data: liquidation days on 2024-08-05, 2024-12-09, 2025-02-03 and
2025-04-07. No price of ours from this year has been looked at.

## The trade, unchanged

A drop through the scanner line (3 x normal 15m range, at least 0.75%) on the 34 MyFundedPerps coins: buy,
out 10 minutes later. Never short, no model. Three slots, 10% of the account a trade, random order inside a
minute, 0.045% a round trip.

## The four versions

1. **No switch.**
2. **Stop 10%:** each trade is closed 10% down, filled at the worse of 1 point past it and that minute's
   close.
3. **Loss switch (the lead):** after a trade closes 3% or more down, no new trade for 24 hours.
4. **Crowd switch:** once 10 coins have alerted the same way within 15 minutes, no new trade for 24 hours.

Known weak spot: on the seen days a loss switch at 2% or 3% works, and at 5% it misses 2025-10-10 entirely.
The crowd switch is steadier to its settings but sits out about half the trades. No setting is changed here.

## How it will be read (fixed now)

- **The trade:** average of the trades taken after cost, 90% range from redrawing whole days. **Held up** =
  whole range above zero; **leaning** = average above zero, range touches zero; **did not hold** = zero or
  below.
- **The switch:** it earned its place on this year if its return divided by its drawdown is higher than with
  no switch. If this year has no day like 2025-10-10, a switch may show only its cost; that is said as it is.
- **Never short:** if all shorts average zero or better after cost, the idea is dropped.
- **Starting again after a crash:** Elite rules at 4 x room, an account opened 1, 2, 3, 5, 7, 10 and 14 days
  after each of the four liquidation days, passed and failed. Four events: described, not judged.

## Also shown, not used for the readings above

The model, the model on drops only, sides switched on by their own last 45 days, and every spike, each with
no switch and with the loss switch; standard fees (0.085%, the Ascent account); the Elite test started on
every day; the average trade 0 to 14 days after a liquidation day.

## Limits known now

Coins are today's list: ones that died are missing, and a ticker may have belonged to another coin then
(LIT). Fewer coins were listed. It is the oldest data so far, so it tests whether the trade is general, not
whether it is there tomorrow. Run once. A bug found later is fixed with both results shown. After this no
closed year is left in this data; the next clean test is live.

No result here changes a running arm. What follows from it is the owner's decision.
