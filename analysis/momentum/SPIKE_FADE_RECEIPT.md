# Spike-fade event study: what happens after a hip3-scanner [SPIKE] alert? (TVB-49, 2026-12-18)

Question from the owner: when the scanner's `[SPIKE]` alert fires on an altcoin for an unusually large
15-minute move, does fading it (short the up-spike, buy the down-spike) for a quick mean reversion
work, and in which conditions? This study generates the data; it selects nothing and is not a
strategy. Every alert is counted, not hand-picked coins. No costs are in any number below.

Definitions were fixed in `spike_fade_study.py`'s docstring and committed (fc039b5, 2879875) before
the first outcome was read. The cuts labeled post-hoc below were added after.

## Data

| leg | venue | bars | window | coins | alerts |
|---|---|---|---|---|---|
| A, the venue the alert sees | Hyperliquid main dex | finest available per alert: 1m (last 3.5 days), 5m (17 days), 15m (52 days); daily for levels; hourly funding | 2026-10-27 to 2026-12-18 | 179 with alerts (235 listed, 57 delisted) | 15,022 |
| B, long history | Binance USD-M public archive | 1m, June to December; daily for levels; funding | 2026-06-01 to 2026-12-17 | 173 (the HL coins Binance lists) | 34,985 |

Hyperliquid serves only the latest 5000 candles per interval (docs, confirmed by the pull), so 1m
history is 3.5 days. The Binance live API answers HTTP 451 from this machine; its public archive is
reachable and every file is sha256-checked. Resolution check on the HL leg: the same alerts measured
on 15m bars read 4 points lower in profit after 1h than on 1m bars (59% vs 63%, 1,138 alerts), so the
older HL alerts slightly understate the fade.

## The alert, replayed

`[SPIKE]` fires when the live price is at least max(0.75%, 3 x the coin's mean 15m true range over the
last 20 closed bars) away from the last closed 15m close, once per coin, direction and 15m bar. The
replay finds the first minute that crosses that line; a test recomputes it longhand from real bars.

**Finding about the alert itself:** the multiple printed in the alert ("(4.2x its normal range)") is
3.0x on almost every alert by construction: it fires on the first tick over a 3x line. It is higher
only when the 0.75% floor binds (quiet coins) or price jumps past the line. So the size of a spike
cannot be read from the alert text. The study uses the size by the end of the alert minute (known about
a minute later) and, as hindsight, the size by the end of the 15m bar.

## Results in trader terms (entry at the alert line, no costs)

**Fading up-spikes (short).** After an up-spike alert, price was lower 1 hour later 60% of the time on
Binance (57-63% across resampled days) and 57% on Hyperliquid, by a median of +0.31% / +0.21%. The
average is +0.04% on both: the worst 10% of cases went at least 3.7% against the short within the hour
and the worst 1% at least 14-15%. The worst 5% of shorts give back about 90% of what all the other 95%
make (Binance: -6,142% against +6,863%, summed per-trade returns; Hyperliquid 91%); without them the
average would be +0.42%. That is the shape the handoff warned about: small, frequent
wins and rare large losses that eat them. Month by month on Binance the average is near zero in every
month except July.

**Fading down-spikes (buy).** On Binance, price was higher 1 hour later 61% of the time, median +0.34%,
average +0.27%, worst 10% 3.9% against. On Hyperliquid (a shorter, later window) 54%, median +0.15%,
average +0.04%. The Binance months that overlap the HL window (October, November) were also flat for
this side, so the venue gap is mostly the period. The owner's prior ("down moves continue more often
than they revert") is not what Binance June-December shows; it is closer to what October-December shows.

**The split that separates: size.** Both venues, both directions, every horizon, the same order:

| size at the alert minute | fade up, in profit 1h (Binance / HL) | fade down, in profit 1h (Binance / HL) | worst 10% against (1h) |
|---|---|---|---|
| 3-4x | 62% / 64%, median +0.35% / +0.40% | 64% / 63% | 2-3.5% |
| 4-6x | 56% / 51% | 54% / 53% | 4-5% (HL up 3.8%) |
| 6x and more | 42% / 34%, median -0.33% / -0.53% | 35% / 25%, median -0.43% / -0.94% | 8-11% |

The biggest spikes, the ones the idea is about, continue more often than they revert, and they carry
the tail. The modest ones revert.

**Venue: is the move local to the Hyperliquid book?** (HL leg, coins on both venues, Oct 27 to Dec 17.)
61% of Hyperliquid alerts also fired on Binance within a bar. The other 39% are moves local to the HL
book (a squeeze or a large order on a thinner book), which is the owner's "liquidation-driven" picture.

| | fade up: in profit 1h, median, worst 10% | fade down: in profit 1h, median, worst 10% |
|---|---|---|
| also fired on Binance (market-wide) | 56%, +0.19%, 5.4% against | 50%, -0.01%, 5.3% against |
| Hyperliquid only (local) | 59%, +0.26%, 1.7% against | 63%, +0.36%, 1.7% against |

Local moves fade with a third of the tail. Caveats before this means anything: a local move is by
nature on a thinner book, so a fill at the alert line is less likely there than anywhere else; the
measure uses HL trade prices, not fills; and this split was named by Claude during design, not in the
handoff list (it was fixed before the first read).

**The other splits** (full tables: `results/tvb49_spike_fade_binance.md`,
`results/tvb49_spike_fade_hyperliquid.md`):
- Key level (prior day / week / month high for up, low for down, within one normal 15m range at the
  alert): no separation. "Into a level" reads 58% vs 61% (Binance up) and 52% vs 58% (HL up), ranges
  overlapping. Spikes into last month's high: 62% on 149 alerts (57-69%). The "rejected at last week's
  high" bar-close split: 60% vs 57%. Neither is a selection.
- First alert vs a repeat on the next bar: repeats revert more often (down: 75% Binance, 68% HL) with
  bigger tails (6% against at 1h on up repeats). Small samples, wide ranges.
- Two-sided spike bar (gave back half its move by the bar close, measured from the close): no better
  than bars that held, on either venue.
- Lone coin vs breadth: Binance up-spikes fade a little better lone (63%, +0.47%) than in a broad move
  (57%, +0.17%) with a larger tail (4.7% vs 3.1%); HL shows no separation; down-spikes none.
- US equity open hour: down-spike fades are worse in that hour on both venues (Binance 50% vs 63%,
  HL 38% vs 57%, wide ranges): those moves carry information.
- Weekday vs weekend: no consistent difference.
- Funding sign at the alert (crowded with the spike or against it): no separation.

The owner's three examples (Binance, post-hoc look): VVV, TRUMP and ASTER up-spike fades were in
profit after 1h 58-60% of the time, like every other coin, with single worst moves of 20%, 35% and 26%
against the short. None of the three is among the most frequent alerters.

## Scanner rule vs SMD v5.1 (Binance 1m, entry at the alert minute's close)

The SMD v5.1 port (`smd51.py`) matches TradingView on every alert and tier of 25,920 1m bars each on
VVVUSDT.P and BTCUSDT.P (2026-11-30 to 2026-12-17; one BTC bar's high differs by a tick in the data).

| | scanner rule | SMD v5.1 (strong and extreme) |
|---|---|---|
| alerts per coin per day | 1.0 | 3.9 |
| share in the US open hour (4.2% if flat) | 12.8% | 4.5% |
| share on weekends (28.6% if flat) | 28.7% | 23.2% |
| fade up, in profit 1h / median | 59% / +0.27% | 54% / +0.10% |
| fade down, in profit 1h / median | 59% / +0.25% | 55% / +0.12% |

The scanner's clock bias is measured: three times its share in the US open hour. SMD removes it. 72%
of scanner alerts are also SMD alerts; SMD's extra alerts fade worse (54-56%). SMD finds more unusual
moves; it does not find better ones to fade.

## Scalp view: a timed exit after 1 to 15 minutes, by coin group (added 2026-12-18)

Asked for by the owner after reading the tables above: "how I would trade it myself ... a scalpel timed
exit ... 1, 2, 3, 5, 10, 15 minutes", split by majors vs alts and by liquidity. This view is post-hoc
relative to the main study. Its own definitions (the docstring of `spike_fade_scalp.py`) were committed
(d6106c5) before any of its numbers were read; the views added after its first read are marked. No costs.

**The trade.** Same alerts. Hand entry = the close of the alert minute (a trader who sees the alert and
is filled inside the minute); out exactly N minutes later, no other exit. Fast entry = the alert line
itself. Coin groups use the liquidity a trader knew the day before: the median daily dollar volume on
that venue over the prior 30 days, ranked across the coins. Majors = BTC, ETH, SOL; liquid alts = rank
25 or better; mid alts = 26 to 75; thin alts = 76 and below.

**Finding 1: at 1 to 5 minutes the fade is a coin flip; what edge there is shows at 10 to 15 minutes.**
Binance, 34,985 alerts, hand entry, "in profit / average per trade":

| hold | short the up-spike | buy the down-spike | worst 10% went against (short / buy) |
|---|---|---|---|
| 1 min | 52% / -0.003% | 56% / -0.005% | 0.82% / 0.97% |
| 2 min | 53% / -0.007% | 57% / -0.028% | 1.08% / 1.35% |
| 3 min | 55% / -0.004% | 58% / +0.048% | 1.25% / 1.57% |
| 5 min | 55% / +0.002% | 59% / +0.045% | 1.53% / 1.99% |
| 10 min | 59% / +0.043% | 60% / +0.098% | 1.95% / 2.45% |
| 15 min | 58% / +0.033% | 60% / +0.097% | 2.21% / 2.75% |

Every average's 90% range includes zero except the 10 minute buy (+0.014% to +0.193%). As a book of
$1,000 per trade on every alert: shorts (16,789 trades) -$495 at 1 minute, +$274 at 5, +$7,223 at 10,
+$5,469 at 15, with a deepest dip of $3,300 to $6,200 along the way; buys (18,196 trades) -$862 at 1
minute, -$5,096 at 2, +$8,741 at 3, +$17,848 at 10, +$17,582 at 15, deepest dip $6,000 to $15,800. That
is $0.30 to $1.00 per $1,000 traded at the best holds, before any fee or spread.

The reversion is not quick on average. A short's best point (median) is 0.19% in the first minute, 0.36%
within 5 and 0.56% within 15, while the worst 10% of shorts are 0.82%, 1.53% and 2.21% against over the
same holds. The scanner alerts on the first tick over the line, which is the start of the spike more
often than its end.

Fast fill vs a minute later: no difference on shorts (the alert minute closes at the line on average,
-0.005%). On buys the fast fill is worth about 0.05% per trade: the alert minute closes back above the
line 62% of the time.

**Finding 2: no coin group stands apart; majors are the weakest.** Binance, hand entry:

| coin group | typical daily volume | alerts (up / down) | short, 5 min | short, 15 min | buy, 5 min | buy, 15 min | worst 10% against at 15 min (short / buy) |
|---|---|---|---|---|---|---|---|
| majors (BTC, ETH, SOL) | $7,544M | 323 / 347 | 52% / -0.022% | 58% / -0.024% | 53% / +0.039% | 51% / -0.005% | 1.55% / 1.83% |
| liquid alts | $143M | 1,808 / 2,146 | 54% / -0.021% | 57% / -0.006% | 59% / +0.080% | 59% / +0.099% | 2.03% / 2.61% |
| mid alts | $21M | 3,927 / 4,726 | 55% / +0.013% | 58% / +0.030% | 58% / +0.011% | 59% / +0.072% | 2.15% / 3.00% |
| thin alts | $3M | 10,728 / 10,973 | 56% / +0.002% | 58% / +0.042% | 59% / +0.052% | 61% / +0.109% | 2.27% / 2.72% |

Every 15 minute range includes zero except thin-alt buys (+0.003% to +0.216%). The in-profit rates sit
within 51% to 61% for every group. Higher-liquidity alts are not better or worse than thin ones; the tail
grows a little as liquidity falls. Coin by coin (170 coins with 50+ alerts per side): on shorts 48% to
54% of coins average above zero at 1 to 5 minutes, 64% to 68% at 10 to 15; on buys 36% to 74% at 1 to 5
minutes (the swing is the one minute below), 78% to 83% at 10 to 15. Which coin it is carries little at
scalp holds.

**Finding 3: the risk is the minute when the whole market spikes at once** (views added after the first
read). On 2026-08-22 at 05:09 UTC, 124 coins alerted down in the same minute and kept falling: a $1,000
buy on each was down $7,884 one minute later and $10,870 two minutes later (one coin -23%), then they
bounced. That single minute is the whole negative average of the 1 and 2 minute buys. Day by day, the buy
book finished up on 72% to 74% of days with a middle day of +$31 to +$61 and a worst day of -$10,309.
The short book finished up on 56% to 62% of days, middle day +$14 to +$69, worst day -$3,053 (2026-11-23,
132 coins pumping in one minute). A fader taking every alert is in all of those coins at the same time.

Coins already spiking when the alert fires (same direction, same 15 minutes), Binance:

| at the alert | short, 1 min | short, 5 min | short, 15 min | buy, 1 min | buy, 5 min | buy, 15 min |
|---|---|---|---|---|---|---|
| first coin | 55% / +0.016% | 58% / +0.029% | 60% / +0.082% | 55% / +0.064% | 58% / +0.069% | 59% / +0.098% |
| 2 to 4 coins | 53% / +0.013% | 57% / +0.011% | 59% / +0.025% | 57% / +0.053% | 60% / +0.061% | 59% / +0.076% |
| 5 or more | 48% / -0.032% | 52% / -0.032% | 56% / -0.013% | 56% / -0.032% | 59% / +0.036% | 60% / +0.099% |

Over the six months a lone coin's spike fades better than a market-wide one, and shorting into a
market-wide pump loses for the first five minutes. It is not stable: month by month the first-coin short
averages above the 5-or-more short in June, July and November and below it in December (-0.194% vs
+0.122% at 5 minutes), with August to October mixed. December is also Hyperliquid's whole window, and
there the split points the same December way on both venues.

**Finding 4: size reads differently once the entry is after the big minute.** The table further up
("6x and more: 35% to 42% in profit at 1 hour") is for a fill at the line. By the close of a 6x alert
minute price is on average 1.8% (up) and 1.4% (down) beyond the line, so the line fill starts that far
under water. Entered at that minute's close instead (Binance): shorts of 6x up-spikes are in profit 57%
to 61% of the time at every hold but average -0.15% to -0.08% through 10 minutes (worst 10% at 15
minutes: 5.35% against): many small wins, a few large losers. Buys of 6x down-spikes average +0.06% at
1 minute, +0.34% at 5, +0.60% at 10 (72% in profit) and +0.48% at 15 (range +0.132% to +0.921%), on 683
alerts over 145 days. At 1 hour from the same entry: shorts 61% / -0.01%, buys 66% / +0.58%.
Hyperliquid's four days show the opposite on the buys (37 alerts, 5% to 27% in profit), so this is one
venue's six months.

**Hyperliquid check (short history, read as a spot check).** 1m bars exist for the last 3.5 days only
(1,296 alerts); 5m bars for the two weeks before (4,068 alerts; there the hand entry is the 5m bar's
close, up to five minutes late).
- Three quarters of Hyperliquid's alerts are in coins trading about $0.1M a day there. A minute after
  the entry 37% (shorts) and 45% (buys) of positions were unchanged because nothing traded, which is
  why "in profit" reads 29% to 41% at 1 to 5 minutes with a median of exactly zero. On those coins a
  fill at the line is not available either: the alert minute closes 0.18% beyond the line on average.
- 1m bars, shorts: -0.04% to -0.09% average at 1 to 5 minutes, 54% / +0.060% at 10, 60% / +0.172% at 15
  (range +0.094% to +0.267%). Buys: +0.04% at 1 to 3 minutes, +0.10% to +0.13% at 5 to 15, 58% in
  profit at 15. Same shape as Binance: nothing at 1 to 5 minutes, something at 10 to 15.
- 5m bars, shorts: 50% / +0.090% at 5 minutes (range +0.025% to +0.147%), 54% at 10 and 15. Buys: 63%
  / +0.667% at 5 minutes, but two bars of one flush-and-bounce (2026-12-04 22:45 and 23:05 UTC) are 975
  of the 1,421 percentage points of that total; without them 58% / +0.21%. In the same flush the first
  wave of buy alerts (22:40 to 22:47) lost 3% to 9% in the next minutes on both venues and the second
  wave (23:05 to 23:09) gained.
- Groups on Hyperliquid's two weeks: liquid and mid alts sit above thin alts in both directions (shorts
  at 15 minutes: liquid 62% / +0.204%, mid 55% / +0.173%, thin 53% / +0.045%), which Binance's six
  months do not show. It rests on that one December flush.

Tables: `results/tvb49_spike_fade_scalp_binance.md`, `results/tvb49_spike_fade_scalp_hyperliquid.md`.

## Deployment check: the fade on MyFundedPerps, after costs (added 2026-12-18)

The owner's question: is there enough edge left to trade, on his MyFundedPerps (MFP) account with the
Reduced Fees add-on. This section takes the scalp view's numbers, keeps only what MFP lists, and takes
MFP's looked-up costs off. Definitions and sources were committed (9a43a51) before the spread sample
was measured or any net number was read; three views were added after the first read and are marked.
It describes what the data shows; it is not a recommendation.

### What was looked up

- **MFP commission** (MFP docs, commissions and fees, pulled 2026-12-14; the owner's account screen):
  crypto 0.03% per fill standard, **0.01% per fill with Reduced Fees**, so 0.02% a round trip against
  0.06%. Limit orders pay the same rate; there is no maker discount and no post-only order.
- **MFP holding cost**: a swap fee of 0.015% a day with Reduced Fees, charged hourly. A 15 minute hold
  meets at most one hourly charge (0.0006%). Ignored.
- **MFP fills come from Binance.** Every crypto perp on MFP is priced and filled off the Binance order
  book, so the Binance leg of this study is the right data. A market order walks the Binance book from
  the best price and never fills better than the midpoint. A resting limit fills its whole size at
  exactly its price "once the market reaches that price on two consecutive order book checks", with no
  queue; "a brief touch does not guarantee a fill". MFP does not publish how often it checks.
- **MFP's list** (market catalog, 2026-12-18): 34 crypto perps: BTC, ETH, SOL, AVAX, DOGE, SUI, LINK,
  XRP, AAVE, WLD, UNI, ADA, NEAR, ONDO, TAO, ENA, HYPE, PUMP, ZEC, LIT, XMR, PEPE, ARB, ASTER, BCH, BNB,
  FIL, LTC, PENGU, TRUMP, TRX, XLM, ETC, SHIB. Leverage is capped at 2x on most alts.
- **Hyperliquid fees** (Hyperliquid docs, pulled 2026-12-18): base tier taker 0.045%, maker 0.015% per
  fill: 0.09% a round trip with market orders, 0.06% with a resting entry and a market exit.

### Finding 1: MFP lists 34 of the 173 coins, and they carry 18% of the alerts

6,275 of the 34,985 Binance alerts (2,846 up-spikes, 3,429 down-spikes, 194 days): about 32 alerts a
day across the 34 coins. By the scalp view's groups: 670 in the majors, 3,718 in liquid alts, 1,887 in
mid alts, none in thin alts. Before any cost, the listed coins fade worse than the full set on the
short side (10 minute hold: +0.008% a trade against +0.043%) and about the same on the buy side
(+0.084% against +0.098%).

### Finding 2: what a round trip costs there

- Commission 0.020%.
- Spread. One price tick is 0.012% of price at the middle alert (0.004% to 0.018% for the middle
  half). In calm conditions the spread is one tick: six live MFP quotes all showed exactly one tick,
  and the trade-tape estimate reads 1.02 to 1.05 ticks half an hour before an alert, which is the check
  that the estimate works. At the close of the alert minute the spread averages 1.6 ticks on up-spikes
  and 1.95 on down-spikes (the middle alert is still one tick; one in ten is near three). It is back
  to about 1.1 to 1.2 ticks five minutes later. Measured on 119 alerts in 80 sampled coin-days.
- Total for a market entry and a market exit: about 0.04% to 0.05% of the trade ($0.40 to $0.50 per
  $1,000). At the standard commission it would be 0.08% to 0.09%.

### Finding 3: after costs, fading up-spikes loses at every hold

Market entry at the close of the alert minute, market exit, $1,000 a trade, 2,846 trades:

| hold | before costs | spread | commission | after costs | in profit after costs | total |
|---|---|---|---|---|---|---|
| 1 min | -0.011% | -0.022% | -0.020% | -0.053% | 46% | -$1,504 |
| 2 min | -0.024% | -0.022% | -0.020% | -0.065% | 48% | -$1,862 |
| 3 min | -0.030% | -0.021% | -0.020% | -0.071% | 49% | -$2,032 |
| 5 min | -0.024% | -0.021% | -0.020% | -0.064% | 51% | -$1,832 |
| 10 min | +0.008% | -0.020% | -0.020% | -0.032% | 57% | -$907 |
| 15 min | -0.020% | -0.020% | -0.020% | -0.061% | 55% | -$1,727 |

There was nothing to pay costs out of: on these coins the short fade was flat before costs. The 3 and
5 minute ranges sit wholly below zero (-0.137% to -0.016%, -0.121% to -0.015%). A resting limit at
the line is less bad and still negative at every hold (-0.010% at 10 minutes is its best).

### Finding 4: after costs, buying down-spikes keeps a thin positive from 3 minutes on

Same terms, 3,429 trades:

| hold | before costs | spread | commission | after costs | in profit after costs | total |
|---|---|---|---|---|---|---|
| 1 min | -0.014% | -0.027% | -0.020% | -0.062% | 51% | -$2,116 |
| 2 min | -0.021% | -0.026% | -0.020% | -0.067% | 52% | -$2,288 |
| 3 min | +0.054% | -0.024% | -0.020% | +0.010% | 55% | +$338 |
| 5 min | +0.050% | -0.024% | -0.020% | +0.006% | 55% | +$214 |
| 10 min | +0.084% | -0.024% | -0.020% | +0.039% | 56% | +$1,351 |
| 15 min | +0.078% | -0.024% | -0.020% | +0.034% | 57% | +$1,182 |

That is $0.06 to $0.39 a trade on $1,000. Costs take half to nine tenths of the gross. The Reduced
Fees add-on is the whole of it: at the standard 0.06% round trip the same trades come to -0.030%,
-0.034%, -0.001% and -0.006% at 3, 5, 10 and 15 minutes.

Day to day (added after the first read), 10 minute hold: the average is +0.039% with a range of
-0.050% to +0.136% from resampling whole days, so it cannot be told from zero. The book is up on 62%
of days, the middle day makes $7, the worst day lost $1,063 and the best made $938. Without the five
best days of 194 the average is -0.031%. Five of the seven months are positive.

### Finding 5: a resting limit at the line looks better, and all of that is the wicks

A limit resting at the alert line before the spike pays no spread going in (MFP fills it at exactly
its price). On paper the buy side then nets +0.058%, +0.054%, +0.087% and +0.082% at 3, 5, 10 and 15
minutes (total +$1,860 to +$2,996; 10 minute range -0.004% to +0.179%; up on 72% of days; +0.035%
without the five best days; six of seven months positive).

Where that comes from (added after the first read; 10 minute hold, before costs):

| side | the alert minute | share | limit at the line | market at the close |
|---|---|---|---|---|
| buy the down-spike | closed beyond the line | 38% | 46% in profit, -0.234% | 62%, +0.165% |
| buy the down-spike | closed back inside (a wick) | 62% | 72% in profit, +0.335% | 57%, +0.033% |
| short the up-spike | closed beyond the line | 45% | 47% in profit, -0.243% | 58%, +0.005% |
| short the up-spike | closed back inside (a wick) | 55% | 73% in profit, +0.235% | 60%, +0.011% |

When price keeps going, the limit is the worse fill: it is filled early and price runs past it. When
price snaps back inside the minute, the limit is the far better fill. So the limit's edge is entirely
the wick cases, and those are the cases where the fill is least certain. On the sampled tapes a wick
sat past the line for a middle of 6 seconds on down-spikes and 12 seconds on up-spikes; 46% and 38%
of them lasted under 5 seconds, 26% and 16% under 2 seconds. MFP needs two consecutive book checks at
an unpublished cadence, so the limit numbers are an upper bound, not an expectation. The cases that
are certain to fill (the minute closes beyond the line) lose on a limit.

### Hyperliquid, for contrast

Not netted here: the Hyperliquid leg is 3.5 days of 1m bars, three quarters of its alerts are in
coins trading about $0.1M a day, and 37% to 45% of them had not traded a minute later, so the spread
there is wide and unmeasured. The fee alone is 0.09% a round trip with market orders, four and a half
times MFP's reduced rate, against a gross 10 to 15 minute edge of +0.06% to +0.17%.

### What this does not cover

- The spread is estimated from trades, on 119 sampled alerts, BTC and ETH left out (taken at one
  tick). A real quote history would replace it.
- Latency. The market entry is taken at the close of the alert minute; a hand entry is later.
- Size. A $1,000 to $10,000 order is assumed to fit the best price level. MFP's slippage caps for a
  market order up to $10,000 run from 0.015% of price on the largest coins to 0.2% on the smallest by
  open interest; an order past the top of the book pays toward that cap.
- Whether a resting limit is filled on a wick (above). A week of the sandbox account with limits
  resting at the line would measure it; nothing in the published rules can.
- One period, June to December 2026, and the same alerts as the scalp view: overlapping, clustered in
  broad moves.

Tables: `results/tvb49_spike_fade_costs.md`.

## Sandbox experiment: does MFP fill a limit resting at the line on a wick? (started 2026-12-18)

The deployment check left one question no published rule answers: the resting-limit entry only beats
a market entry on wicks that snap back within seconds, and MFP fills a resting limit only once its
book reaches the price "on two consecutive order book checks", at a cadence it does not publish. So
the owner's sandbox account now holds real limit orders at the line and records what MFP's own book
showed beside what its engine did. This measures the venue, not the fade: a week of trades is far too
few to say anything about edge.

What it does (`spike_fade_sandbox.py`; every rule in its docstring was fixed before any fill):

- Account "API Sandbox 2" only (simulated money; the same engine, order types and live Binance books as
  a challenge account, per MFP). It stops if it finds an order or position it did not create.
- Ten coins, the MFP-listed ones with the most alerts in the study: ETH, BCH, DOGE, ETC, AVAX, FIL,
  1000PEPE, SOL, 1000SHIB, LINK. Ten because the account allows 20 resting orders.
- At each 15-minute bar open: the scanner's lines, from the study's own `scanner_lines()` on MFP's
  Binance 15m bars; a buy limit at the lower line and a sell limit at the upper line, $500 each, 1x,
  good till 2 seconds before the bar ends.
- On a fill: the coin's other order is cancelled, and the position is closed at market 10 minutes
  later (so the exit's real spread is measured too). No stop, no target.
- Recorded: MFP's best bid and ask whenever a coin is within 0.3% of a line or holds a position,
  every order, fill and close, and the bid and ask when each close was sent.

The read: `spike_fade_sandbox_report.py` (definitions written after the one-bar trial, which reached
no line, and before any fill) groups every order whose line was reached by how long the touch lasted
on MFP's book (under 0.5 s, 0.5 to 2, 2 to 5, 5 to 15, 15 to 60, over 60 s) and counts how many filled.

One-bar trial (22:30 ET bar, 2026-12-18): all 20 orders accepted and resting, none refused; no coin
came within 0.3% of a line, so no fill could be tested. Placing 20 orders took 18 seconds (MFP wants half
a second between orders, and each answer takes about 0.3 s), so a spike in the first 9 to 18 seconds
of a bar is not covered for the later coins in the list.

Week run (started 22:45 ET 2026-12-18, seven days, ends about 2026-12-25). First night, to 06:30
ET on 2026-12-19: 640 orders accepted over 32 bars, none refused, no line reached, so there is
still no fill to read. The sockets dropped four times (twice each); each was back within two
seconds, and the account's state on return matched (20 orders, no positions). The computer's
clock, 1.95 s behind MFP at the start, was corrected by Windows overnight; the runner re-measures
it only when the market socket reconnects (first at 01:47 ET), so log times before that ran about
1.9 s ahead of MFP's. No line was reached in that stretch, and orders were not affected (lines
come only from bars MFP marks final; order expiry is an absolute time).

Known gaps: a touch shorter than about 150 ms may not be in the log (MFP sends at most one book a
market every 150 ms) though MFP's engine saw it; such fills are counted on their own line. Unfilled
touches are not valued from the sandbox log; Binance's daily archive can value them afterwards.

## Line check on history, then three more sandbox arms (TVB-50, started 2026-12-19)

Two questions from the owner on 2026-12-19. First: the scanner's line is 3x the recent range, so how
far away it sits wanders with how busy the coin just was (on ETH from the 0.75% floor to 7% in this
window); would a line fixed per coin read differently? Second: he trades the alert with a market
order, not a resting limit; what does that route cost against the limit on the same touch?

### Desk check: the scanner line against two fixed lines

`spike_fade_lines.py`. Exploratory: one period, survivor coins, no prereg. Its definitions were fixed
in its docstring before any outcome was read, and it first reproduces this receipt's own count with
the rolling rule (6,275 touches on the 34 MFP coins: 2,846 up, 3,429 down).

Three lines, each measured from the last 15m close:

- ROLLING: the scanner rule as it runs.
- FIXED-15: one "stress 15m bar", the mean of the top 10% of the coin's 15m true ranges over the
  completed days before (up to 365).
- FIXED-D: a quarter of one "stress day", the mean of the top 10% of the coin's daily true ranges over
  the 365 completed days before. The fixed per-coin stress yardstick is the owner's idea.

The same trade on all three: fade the first touch in the 15m bar, out 10 minutes later, before
costs. Bars from 2026-07-01 on which all three lines exist (170 days), all 34 MFP coins. Each cell:
trades, share in profit, average per trade, and the 90% range from resampling whole days.

| Line | Away (middle) | Touches a coin a day | Short the up touch, entry at the line | Buy the down touch, entry at the line | A minute late (short, buy) |
| - | - | - | - | - | - |
| ROLLING | 1.45% | 0.41 + 0.51 | 2,372: 60%, -0.007% (-0.092% to +0.074%) | 2,943: 62%, +0.117% (+0.036% to +0.201%) | -0.016%, +0.082% |
| FIXED-15 | 1.56% | 1.00 + 1.03 | 5,760: 55%, -0.024% (-0.077% to +0.027%) | 5,959: 61%, +0.090% (-0.011% to +0.185%) | -0.032%, +0.046% |
| FIXED-D | 3.6% | 0.07 + 0.09 | 396: 62%, +0.238% (+0.025% to +0.434%) | 540: 66%, +0.237% (-0.028% to +0.567%) | +0.125%, +0.206% |

- **The near fixed line is the same trade with twice the touches.** It sits about as far away as the
  rolling line in the middle case and reads the same or slightly worse. It does not cut the alert
  count, it doubles it, because it does not step back when the coin gets busy.
- **The far line is a different trade.** About one touch a coin every six days. Both sides read
  positive at 10 minutes, about +0.24% a trade before costs, and both lean on few days: the five
  busiest days hold 35% of the shorts and 44% of the buys, and without the five best days the
  averages fall to +0.047% and +0.017%. The short side is positive only around the 10-minute hold
  (+0.013% at 5 minutes, +0.055% at 15). The worst 5% of trades average -4.8% (shorts) and -6.0%
  (buys), so one bad trade outweighs many average ones.
- **On the ten sandbox coins** the far line had 118 short and 189 buy touches in 170 days, under two
  a day: shorts 61% in profit, +0.066% (-0.186% to +0.306%); buys 71%, +0.249% (-0.077% to +0.639%).
  On $500 that is about $0.33 and $1.25 a trade before costs, neither distinguishable from zero.
- **A minute late costs about half the short's paper result and little of the buy's** at the far
  line (+0.125% and +0.206% against +0.238% and +0.237%). A bot's market order is about a second
  late, not a minute; where it lands between those two is what the sandbox pair measures.
- **Quiet against busy hours (post-hoc; split by which line is closer when the bar opens):** at the
  rolling line, quiet hours read shorts -0.026% and buys +0.089%, busy hours shorts +0.020% and buys
  +0.159% with a larger tail (worst 5% -3.3% and -4.1% against -2.5% and -2.0%). At the far line the
  quiet group has 43 and 68 touches, too few to read; its 93% in profit on buys is an extreme number
  on a tiny count, a question and not a finding.

A trap removed: the script's pre-named cut (touches reached by both lines, or by one only) sorts a
touch by what price did later in the bar, so its best-looking group is simply the touches where the
move stopped. It is flagged in the script and not reported here.

The first run of this check had daily bars from 2026-01-01 only and gave 393 and 537 far-line touches
at +0.247% and +0.255%; the numbers above are from the re-run with daily bars from 2025-12-01, so
the far line has its full year from the start of the window.

### The three arms

`spike_fade_arms.py`; every rule, and what the report will count, is in its docstring, written before
any order. One process beside the TVB-49 runner, one sandbox account an arm, the same ten coins,
$500, 1x, and the same market close 10 minutes after the fill:

| Arm | Account | Line | Entry |
| - | - | - | - |
| far_limit | API Sandbox 3 | far (a quarter stress day) | a resting buy and sell at each 15m open, as the TVB-49 arm rests them |
| far_market | API Sandbox 4 | far (a quarter stress day) | one market order when the mid of MFP's book reaches the line |
| near_market | API Sandbox 5 | the scanner's | one market order at the alert: the twin of the TVB-49 arm |

The far line is fixed in `spike_fade_far_yardstick.json` (365 days to 2026-12-18) and held for the
run: ETH 2.92%, LINK 3.03%, SOL 3.04%, ETC 3.20%, 1000SHIB 3.27%, AVAX 3.29%, DOGE 3.38%, BCH 3.63%,
FIL 4.49%, 1000PEPE 4.74%.

A market arm trades the first touch of a line in a bar and no other: at most one order a coin, side
and bar, none while the coin holds a position, sent once and never retried. Its size is $500 at the
line, the size the paired limit order has.

What the pairs read, touch by touch: the market fill against the line and how long it took; whether
the resting limit on the same bar, coin and side filled; and what each made over the same 10
minutes. Under 20 pairs every pair is listed and no average is given. The far pair runs 14 days;
near_market stops with the TVB-49 week (2026-12-25, 22:45 ET). This reads fills and costs. It
cannot say whether the fade has an edge: the history above rests on a few days.

### Probe, code review and the first bar (2026-12-19)

- **Probe (10:20 ET, "API Sandbox 5"):** one $500 market buy of ETH through the arm's own code,
  closed 60 seconds later. MFP accepted it and answered it as already filled: 0.319 ETH at 1562.94
  with the book at 1562.93 bid, 1562.94 ask, so the ask, half a tick above the middle. MFP settled it
  0.18 s after the request left; the answer was back in 0.45 s. The close sold at 1563.89, the bid.
  Fees were $0.1496 on $498.58 each way, 0.030% a fill: the sandbox charges MFP's standard rate, not
  the owner's 0.01%.
- **Code review against MFP's docs before the run's first order** (a read-only check): the order,
  the fill handling and the stream handling were confirmed. It found three paths that could leave a
  position without its timed close, all needing a dropped connection or a spent read budget at the
  wrong moment; each is fixed and tested: a fills read MFP will not answer is asked again instead of
  stopping the arm; an arm that fails is flattened at once while the others run on; a position
  message replayed after a reconnect no longer changes what an arm holds. The first start (10:21 ET)
  was stopped at 10:25 with no order placed, which also ran the stop path on three flat accounts,
  and restarted at 10:28. The fixes sit in the shared runner file too; the TVB-49 process loaded
  the old copy and gets them only if it is restarted.
- **First bar (10:30 ET):** the resting arm had 20 of 20 orders accepted, the last one 17.9 s after
  the open; the two far arms carry the same lines (ETH: buy 1519.60, sell 1611.10 from a 1565.35
  close); the near twin's lines equal the TVB-49 arm's on all ten coins; the TVB-49 arm placed its
  own 20 of 20 beside it.
- **Ends:** the far pair on 2027-01-02 at 10:21 ET (14 days from the first start); the near twin
  with the TVB-49 week on 2026-12-25 at 22:45 ET.
- **Reading it:** `spike_fade_arms_report.py` lists every touch as a pair. Its readings were written
  while every log still held no touch.
- **Stopping it:** Ctrl-C in the "TVB-50 sandbox arms" tab cancels and flattens all three accounts.
  A stop reads MFP 9 to 42 times against a budget of 30 a minute and 60 an hour shared by every
  script on the key, so stop the two runners at least a minute apart, and if a stop says it could not
  read an account, run `spike_fade_arms flatten` again a minute later.

### Venue facts found on the way (MFP docs, read 2026-12-19)

- **A resting limit needs the mark as well as the book.** The trading guide: a resting limit fills
  "once both the opposing top of book and the mark reference reach it". The TVB-49 report's
  definition of a reach reads the book only; the mark is logged and has to be read beside it. A mark
  that lags a wick would skip the shortest wicks by rule, which is the question that arm asks.
- **A market order's cost on MFP is mostly delay, not depth.** It fills off the book from the mid,
  never better than the mid, with slippage capped by rule (under $10,000: 1.5 to 20 basis points by
  the coin's open interest) and is "never left partly filled or rejected for lack of depth". That is
  MFP's rule, not Hyperliquid's.
- **Limits are per account, ids are per user.** Orders (30 a minute, 250 an hour, 20 resting, half a
  second apart) are counted per account; reads are counted per user; a client order id is unique per
  user across accounts, so each arm has its own tag.
- **The sandbox's fee rate is not documented; the probe was charged 0.030% a fill.** Results are
  stated before fees, with the fees charged, and at the owner's 0.01% a fill.
- **"Cross-account coordination" is on MFP's list of prohibited automated trading,** with no
  definition in the pages read. These arms trade one signal on several SANDBOX accounts (simulated
  money, no payout), which is what sandbox accounts are for. The same layout on challenge accounts
  is the owner's to check against the Trading Rules first; two accounts can also end up long and
  short the same coin for a few minutes when one route filled and the other did not.

## First trades, the exit question and a walk-forward what-if (TVB-51, 2026-12-20)

Exploratory, no prereg. Two scripts, each with its rules written in its docstring: the exit rules
after the first 32 trades had been read with that same list, the walk-forward rules before any of
its outcomes were read.

### The first 27 hours on the sandbox (both reports, 12:52 ET 2026-12-20)

Coins spike together: the 33 market-order trades came from 5 moments (a moment = one 15-minute
bar and side), so the count that matters is 5.

- Scanner line by market order (near_market): 32 trades (22 buys, 10 sells), 18 in profit,
  +0.143% a trade before fees ($0.72 on $500); buys +0.222%, sells -0.029%.
- Scanner line by resting limit (the TVB-49 arm): 28 trades, 12 in profit, +0.004% ($0.02). On the
  28 trades both routes took, the limit made $0.61 less: in the fast spikes the market order filled
  2 to 6 seconds late, after price had run further through the line.
- Four resting buys were refused at 14:00 UTC (`marketable-limit-confirmation-required`): price was
  already through the line when the order was sent. The market route traded all four.
- Far line: one touch (ETH buy), +$6.46 by market and +$6.36 by limit before fees.
- The wick-fill account is $15.58 down after the sandbox's 0.03% a fill.
  *Corrected 2026-12-23 (TVB-61): that figure was the report's total, which added per-$1,000
  results for $500 trades. In dollars traded it was about half, $7.79. See the close-out section.*

### Best and worst point inside the hold (`spike_fade_exit_replay.py`)

From the book the runners log on every change while a position is open; a buy valued at the bid, a
sell at the ask. near_market, 32 trades: best point +0.465% on average at about 170 s, worst
-0.707% at about 10 s, 0.322% given back between the best point and the timed exit (buys 0.253%,
sells 0.472%). The worst point came before the best on 25 of 32. The best point reached +0.2% on
23, +0.3% on 20, +0.5% on 12.

Exit rules added to the timed exit (a rule's exit is a market order at the first logged price at or
through its level). On these 32 trades none beat the 10-minute exit alone (+0.143%): a stop at
+0.2% once +0.3% is reached, +0.047%; a 0.15% trail from +0.3%, +0.106%; a target at +0.3%,
+0.086%; a stop-loss at -0.75%, -0.063%. On the 10 sells, one moment, every lock, trail or target
from +0.3% read 0.00% to +0.09% against -0.029%. Five moments carry no weight either way; the
report lists each rule's change moment by moment and is re-read at each close-out.

### Walk-forward what-if on history (`spike_fade_walkforward.py`)

The owner's question: would a rule that learns as alerts arrive have traded differently, with no
future data leaking in. 34,985 replayed alerts (Binance 1m, 173 coins, June to mid-December), the
sandbox's trade (fade at the line, out after 10 minutes), a 0.032% cost a trade, $500 a trade.
Every method is frozen at 00:00 UTC and may learn only from alerts whose holds had closed before
then; nothing was tuned; the first 45 days only teach. A test changes every outcome after a date
and checks that no earlier decision moves. Scored on 26,323 alerts, 155 days.

| Method | Traded | Avg a trade after cost | Total after cost | Against taking every alert (90% range, whole days resampled) |
| - | - | - | - | - |
| Every alert, 10-minute exit | 26,323 | +0.028% | +$3,745 | |
| Trade a side only if it paid over the last 14 days | 16,479 | +0.026% | +$2,134 | -$1,611 (-$6,212 to +$3,531) |
| Online straight-line model | 20,571 | +0.034% | +$3,511 | -$234 (-$3,027 to +$2,599) |
| Tree model rebuilt weekly on all history | 19,300 | +0.071% | +$6,835 | +$3,090 (-$1,203 to +$7,895) |
| Tree model rebuilt weekly on the last 45 days | 17,995 | +0.086% | +$7,702 | +$3,957 (-$254 to +$8,859) |
| Pick the hold that has been working, per side | 19,957 | -0.007% | -$649 | -$4,394 (-$9,138 to +$214) |

- The two tree models' forecasts sorted alerts they had not seen: lowest fifth of forecast -0.04%
  and -0.09% before costs, highest fifth +0.23% and +0.24%, rising in between. The straight-line
  model's did not. Every range against "every alert" includes zero.
- The two plain "follow what has been working" rules (by side, by hold) did worse than not
  adapting. The hold chooser moved from 15 minutes in July to 1 and 10 minutes by October and
  stood aside on all shorts in October and December.
- On the 34 MFP coins alone: every alert +$323, the tree models +$982 and +$956, ranges through
  zero.
- Not counted: fills (1m bars, a perfect fill at the line), the wider spread in fast moves, coins
  that died. One period. No setting was searched; searching them now on these results would be
  the overfit. Nothing here changes what the sandbox arms do.

## The model arms: built, watched live, then started on a server (TVB-51, 2026-12-20)

The owner asked for the 45-day tree model as a sandbox arm sized like his $10,000 MyFundedPerps
account, aggressive first ("the edge of the boundary" and "maybe the full out" version), because a
slow pass is easy to simulate and a fast one gathers data. Built: `spike_fade_model.py` (the model
and its inputs), `spike_fade_model_arm.py` (the two arms and a no-account watch) and
`spike_fade_model_arm_report.py`. **Started 2026-12-20 18:01 ET on the owner's go, running until
2027-01-17 18:01 ET**: model_edge on "API Sandbox 6", model_full on "API Sandbox 7", as a service
on the owner's server (see "Where it runs" below). No alert had fired at the close of the session.

**What an arm does.** All 34 MFP coins. The scanner line, a market order when the mid touches it,
out at market 10 minutes after the fill: the near_market arm's trade. Before sending, the model
rates the alert; it is traded only when the forecast is above the 0.032% cost. Every alert is
logged with its forecast, traded or not, and its book is recorded for 16 minutes, so a skipped
alert can be read for what it would have made. The arm keeps its own book as a $10,000 account:
fails when equity with open trades touches $9,500, passes when closed trades reach $11,000, then
starts again at $10,000 and counts attempts. Trade size is a multiple of the room above $9,500,
read at each alert. Fees in that book are the owner's (0.01% a fill); the sandbox itself charges
0.03% a fill, logged beside each trade.

| Arm | Size | Open at once | First trade |
| - | - | - | - |
| model_edge | 2 x room | 3 | $1,000 |
| model_full | 4 x room | 3 | $2,000 |

**The model had to be rebuilt on what a live runner can see.** Live Binance futures data is
refused from this computer (HTTP 451), so the arm sees only MFP's feed: 34 coins, not 173. Same
tree settings, same 45-day window, walk-forward as before, MFP coins, after cost, $500 a trade:

| Taught on | MFP alerts traded | Avg after cost | Total | Actual result by fifth of forecast, lowest to highest |
| - | - | - | - | - |
| Every alert, no model | 4,800 of 4,800 | +0.012% | +$294 | |
| The walk-forward's full list (173-coin counts, funding, prior levels) | 2,913 | +0.070% | +$1,027 | -0.04 -0.06 +0.01 +0.08 +0.23 |
| Live inputs, first draft (MFP-coin counts, no prior levels) | 2,789 | +0.030% | +$414 | +0.06 -0.01 -0.06 +0.05 +0.19 |
| Live inputs as built (MFP-coin counts + prior day / week / month levels) | 2,864 | +0.073% | +$1,038 | -0.05 -0.04 +0.01 +0.11 +0.20 |

- The first draft lost most of the sorting. Adding back either the 173-coin counts (+$1,056) or the
  line against the prior day / week / month extreme (+$990) restored it; funding did not help
  (-$36). The levels can be had live from MFP's daily bars, so they are in. This was one look at
  five variants on the same 155 days: the choice of the levels is partly fitted to this period.
- How often to rebuild (full list, all coins): weekly +$7,702, every two weeks +$5,080, every four
  +$5,606, built once in July and never again +$6,535. No order in it; read as noise. A model
  taught today on the last 45 days and a model that has been rebuilding all along are the same
  model on the day they are built; the arm rebuilds by a command run by hand.

**The two sizes as a $10,000 account, on the history** (the live-input model, MFP coins, 155
days; an open trade counted at its worst point in the 10 minutes; "random days" = 300 accounts on
whole days drawn at random, up to 3 years each; "as it happened" = one account started on each of
the 155 days and run forward). Coins spike together in the same minute, and the replay cannot
know which three fill the slots, so both extremes are shown.

| Arm | Same-minute alerts taken | Random days: pass / fail / neither | Days to pass / to fail (middle) | As it happened: pass / fail / still running |
| - | - | - | - | - |
| 2 x room, 3 open | in the order they came | 98% / 0% / 2% | 120 / - | 23 / 0 / 132 (77 days) |
| 2 x room, 3 open | worst coins first | 58% / 0% / 42% | 195 / - | 0 / 0 / 155 |
| 4 x room, 3 open | in the order they came | 92% / 0% / 8% | 53 / - | 52 / 0 / 103 (43 days) |
| 4 x room, 3 open | worst coins first | 23% / 76% / 1% | 33 / 28 | 4 / 138 / 13 |
| Every alert, 2 x room, 3 open | in the order they came | 36% / 0% / 64% | 104 / - | 1 / 0 / 154 |
| Every alert, 2 x room, 3 open | worst coins first | 3% / 72% / 25% | 67 / 78 | 0 / 38 / 117 |
| Every alert, 4 x room, 3 open | in the order they came | 36% / 41% / 23% | 32 / 48 | 15 / 38 / 102 |
| Every alert, 4 x room, 3 open | worst coins first | 11% / 71% / 18% | 17 / 25 | 4 / 84 / 67 |

- 2 x room never touched the floor in either ordering; the price is time (4 to 6 months, and four
  in ten still undecided after 3 years in the unkind ordering). 4 x room is the fast one (about 7
  weeks) and its outcome turns almost entirely on which coins of a broad move it happens to hold.
- With no model, the same sizes failed far more often: the alerts the model leaves out include
  the ones that hurt (2 x room, worst first: 72% failed against 0%).
- The failures sit on very few days of the history (2026-12-04 above all). One period, 155 days.

**Watched live, no account, no order (2026-12-20).** The watch command ran the feed and the model
on all 34 coins. It found two venue limits the ten-coin arms never met: a market subscription takes
at most 32 symbols, and one connection carries 32 coins' bars and books (the program now holds two
market connections; the key allows five, four are in use until the TVB-49 week ends). MFP serves
daily bars for all 34 coins, so the prior levels are live. The shared runner used to reconnect once
a second after a refused subscription; it now waits a minute.

**What the live watch and the first check showed about the model.** During the watch (Sunday,
about 20:00 to 21:00 UTC) every coin's forecast was negative (-0.2% to -0.5%): the arm would have
skipped any alert. The inputs were checked and are right; the model leans on the hour and the
weekend. The same lone alert on a quiet coin reads about -0.5% to -0.7% at 20:00 to 21:00 UTC on a
Sunday, about +0.05% at 09:00 UTC, and +0.1% to +0.2% on a Tuesday morning. In its 45 days, alerts
at 21:00 and 22:00 UTC averaged -0.46% and -1.00% and those at 23:00 +1.50%: the shape of the
2026-12-04 liquidation (22:47 UTC), so part of its "bad hours" is one day remembered. On the whole
history lone weekend alerts were rated 61% of the time. The model was not changed for this. The
watch also showed the prior day / week / month levels all "unknown" live (the lookup needed a
finished bar for a day still open); fixed, and the check on the server showed real readings for
all 34 coins. An hour and a half later the forecasts ranged -0.2% to +0.17%, about a third of
the coins above the cost.

**Where it runs.** The owner's server (Ubuntu, Ashburn), user `mfp`, as the service in
`deploy/spike-fade-model-arm.service`: it starts at boot, restarts 5 minutes after a crash (at
most 4 times an hour, because every start and stop spends MFP reads), and a stop or reboot
closes the arms' trades first. The model file is taught on the owner's computer (the Binance
archive) and copied over; forecasts for 16 fixed alerts matched to six decimals on both machines.
The two earlier programs stay on the owner's computer until they end. Logs are on the server
under `analysis/momentum/data/spike_fade/sandbox_model/`; the report is run there or on a copy.
If the computer or server stops uncleanly, a trade open at that moment stays open until the
program runs again (MFP has no timed exit); it is then closed at once, and a trade that closed
with no fill seen is settled at the book and marked estimated.

**Open risk, not measured.** MFP caps how much of one coin a user may hold across accounts of the
same product and size. Whether the seven sandbox accounts share one cap is not in the API docs;
a refused order is logged with its reason and frees the coin.

**Not counted.** Fills and the spread in fast moves (the sandbox measures them); the replay sizes a
trade from closed balance, as the arm does, and assumes every taken alert fills. Swap. The model's
edge over taking every alert had a range through zero on all coins and rests on one period.

## The model arms' trades as an account: return against drawdown (TVB-53, 2026-12-22)

EXPLORATORY, on the same 155 days and the same walk-forward forecasts as the model-arm section above, so
it is a wider reading of old data and not new evidence. `spike_fade_accounts.py`, results in
`results/tvb53_spike_fade_accounts.json`. $10,000, three trades open at most, 34 MFP coins. Fill at the
alert line with 0.045% a round trip (a market order both ways, what the arms send) unless a row says
otherwise. Drawdown counts open trades at their worst point. Middle of 300 draws of the order inside a
minute.

| Trade size | Rated: return | Rated: drawdown | Every alert: return | Every alert: drawdown |
|---|---|---|---|---|
| 10% of the account | +5.6% | 5.7% | -3.5% | 11.6% |
| 20% | +11.0% | 11.2% | -7.5% | 22.1% |
| 40% | +22.3% | 21.6% | -15.5% | 40.0% |

- Rated alerts returned about as much as their deepest drawdown at every size; size moved both together.
- The average rated trade is +0.060% (90% range -0.015% to +0.144%); every alert -0.001%; skipped ones
  -0.090%. All three ranges include zero.
- **The fill.** Filled at the CLOSE of the alert minute, the 10% account goes from +5.6% to -8.8%. The
  rated set still averages +0.016% there; trades that found a free slot average -0.059% and those that came
  with the slots full +0.103%. Without December 4: -0.029%, -0.064% and +0.013%.
- **A few days.** With every rated alert taken at $500 and 0.032%, December 4 is +$429 of +$1,038. The
  three-slot 10% account made only $33 that day. Without the best five days the average trade is +0.013%
  (0.000% at 0.045%).
- **Days redrawn at random** (10% a trade): -4.0% to +14.1%, drawdown 3.1% to 9.1%, 15% of redraws lost.
- **The arms' own sizing with no target:** 2 x room +4.3% with an 8.9% drawdown and the floor never
  touched; 4 x room -1.0%, with the floor touched in 67% of runs.

### Correction to the TVB-51 pass and fail table

"In the order they came" there is ALPHABETICAL BY COIN inside a minute: one-minute bars do not say which
coin came first. The numbers reproduce; the label was wrong, and it read as the realistic case. A random
order inside the minute is the neutral one:

| Rated alerts, random order | Passed | Failed | Open after three years |
|---|---|---|---|
| 2 x room (`model_edge`), 0.045% | 96% | 0% | 4% |
| 4 x room (`model_full`), 0.045% | 56% | 43% | 2% |
| 4 x room, TVB-51's own 0.032% | 62% | 37% | 1% |

The 4 x room arm was described at launch as 92% passed and none failed in its better case.

## Stress tests of the tree model (TVB-54, 2026-12-22)

EXPLORATORY, same 155 days, so not new evidence. `spike_fade_model_stress.py`, results in
`results/tvb54_model_stress.json`. The list of rows was written before the first run and all are shown;
the split by side was ADDED AFTER it, because "buys only" matched the model. 34 MFP coins, line fill,
0.045% a round trip.

| What | Rated | Average trade | Without Dec 4 |
|---|---|---|---|
| Deployed model | 2,864 | +0.060% | +0.030% |
| Placebo: results slid along the teaching alerts, 60 runs, 5% / middle / 95% | | -0.053 / -0.005 / +0.039% | -0.050 / -0.016 / +0.024% |
| Other seeds, 20 runs, 5% / middle / 95% | | +0.040 / +0.053 / +0.066% | +0.011 / +0.026 / +0.039% |
| Without the clock (hour, weekend, US open) | 2,937 | +0.071% | +0.046% |
| Without the counts of other coins | 2,837 | +0.060% | +0.044% |
| Without the prior day / week / month levels | 2,789 | +0.017% | -0.011% |
| Without coin and line size | 3,308 | +0.014% | -0.002% |
| Clock only | 3,245 | +0.005% | -0.011% |
| Taught on 30 days / 60 days / all history | | +0.067 / +0.060 / +0.039% | +0.020 / +0.041 / +0.023% |
| No model: buy every down alert | 2,742 | +0.059% | +0.041% |
| No model: another MFP coin already alerting | 2,348 | -0.029% | -0.040% |

- The model beat 59 of 60 placebos on the average trade (57 of 60 without December 4).
- **Buying every down alert with no model made the same average as the model.** Inside the buys the model
  still sorted: rated +0.115% (+0.005% to +0.235%), skipped -0.044%; 1 of 60 placebos did as well. Inside
  the shorts it separated bad (-0.032%) from worse (-0.135%); 9 of 60 placebos did as well.
- Shorts are not steady: after cost they made +0.101% in June, +0.073% in July, then -0.061%, -0.194%,
  -0.075%, -0.216% from August to November and +0.251% in December. "Never short" may be this period.
- 10% of the account a trade, three slots, middle run: deployed +5.5% with a 5.7% drawdown; every buy, no
  model +10.6% / 4.9%; rated buys +11.4% / 3.4%. Filled at the minute's close: -8.8%, -2.3%, -0.4%.
- Prop test, random order: every buy 2 x room 83% passed / 17% failed, 4 x room 74 / 26; rated buys 100 / 0
  and 80 / 20. Picked after a look back, so expect less.
- Ten slots of 3% halved both return and drawdown. A forecast cut of 0.2% gave +8.9% / 4.1%.
- Correlation of forecast and result: 0.61 on the alerts taught on, 0.07 on the week after (middle of 23
  rebuilds; above zero in 17).
- The arms trade above a forecast of 0.032%, a resting order's cost, but send market orders (about 0.045%).

## One run on a year not seen before (TVB-55, 2026-12-22)

Rules and reading: `SPIKE_FADE_UNSEEN_PREREG.md`, pushed (09af3ff) before the download. Binance 1m bars,
2025-06-01 to 2026-05-31; 8,774 alerts on the 34 MyFundedPerps coins over 320 scored days. All files
passed their checksums; 33 coins have all 12 months, ASTER has 9. The table builder first rebuilt the known
table exactly, every column except funding, which it does not build. Run once.

### The reading fixed in advance

Average trade after 0.045%, with the 90% range from redrawing whole days:

| Rule | Trades | Average % | 90% range | Reading |
|---|---|---|---|---|
| Every spike | 8,774 | -0.192 | -0.597 to +0.067 | did not hold |
| Buys only, no model | 4,547 | -0.274 | -0.967 to +0.169 | did not hold |
| The model (Sandbox 6 and 7) | 5,214 | -0.329 | -0.986 to +0.077 | did not hold |
| The model, buys only | 2,990 | -0.479 | -1.488 to +0.156 | did not hold |

- **Never short stays a candidate:** shorts averaged -0.105% (-0.211 to -0.010).
- **The model does not sort:** 48 of 60 scrambled copies matched or beat its average, and 45 of 60 its
  rated-less-skipped gap inside the buys (3 or fewer were needed).
- **The model does not beat the plain rule:** model less buys only -0.055% (-0.130 to +0.023); model on
  buys less buys only -0.206% (-0.516 to +0.022).

| $10,000, 10% a trade, three slots | Return | Drawdown | 2 x room pass / fail | 4 x room pass / fail |
|---|---|---|---|---|
| Every spike | -0.4% | 15.5% | 44 / 56 | 49 / 51 |
| Buys only, no model | +11.9% | 15.1% | 75 / 25 | 70 / 30 |
| The model | +3.6% | 18.4% | 63 / 37 | 53 / 47 |
| The model, buys only | +9.6% | 15.1% | 71 / 29 | 65 / 35 |

Accounts rise while the average trade falls because three slots took only a few of the crash's alerts.
Filled at the minute's close, all four accounts lose: -20.9%, -5.5%, -13.2%, -3.2%.

### What drove it: 2025-10-10

The market-wide liquidation. 184 alerts that day averaged -10.4%; the 25 buys at 21:13 UTC averaged -31.7%.
Checked in the raw bars: WLD went from about 1.02 at 21:13 to a low of 0.2625 at 21:19. There is no stop.
The model rated every one of those buys, with some of its highest forecasts.

### Looked at after the result (explains it, does not replace it)

Without that one day in the scoring (the model was still taught on it):

| Rule | Average % | 90% range |
|---|---|---|
| Every spike | +0.026 | -0.034 to +0.086 |
| Buys only, no model | +0.107 | +0.022 to +0.194 |
| The model | +0.033 | -0.030 to +0.096 |
| The model, buys only | +0.090 | -0.001 to +0.183 |
| Shorts only | -0.061 | -0.137 to +0.014 |

The model still does not sort: 10 of 60 scrambled copies matched its average, 22 of 60 its gap inside the buys.

(Too kind, corrected under TVB-56.) A stop, filled 1 point worse than its price, buys only, 10% a trade, three slots (return / drawdown):

| Stop | Unseen year | Known period |
|---|---|---|
| None | +11.9% / 15.1% | +10.6% / 4.9% |
| 3% | -1.4% / 6.5% | -2.3% / 8.8% |
| 5% | +8.2% / 5.3% | +5.7% / 5.7% |
| 10% | +16.2% / 5.4% | +7.7% / 5.7% |

With the 10% stop the average trade is still below zero in both periods (-0.098% and -0.012%); the account
numbers are better because of the slots. A crash fill can be far worse than 1 point. Three widths were tried
after the fact, so the 10% is a lead, not a finding.

## Buy the drops with a kill switch, on the last closed year (TVB-56, 2026-12-22)

Rules and reading: `SPIKE_FADE_SWITCH_PREREG.md`, pushed (a1b1ea9) before the download. Binance 1m bars,
2024-06-01 to 2025-05-31, all checksums passed; 29 of the 34 MyFundedPerps coins have all 12 months, ASTER
none, and HYPE, PUMP, PENGU and TRUMP part. 3,087 drops over 320 scored days. A new account replay steps
minute by minute through every open trade; with no switch it gives the older replay's balance to the cent.

### The reading fixed in advance

10% a trade, three slots, 0.045%:

| Buy every drop | Return | Drawdown | Return / drawdown | Average trade % (90% range) | Reading |
|---|---|---|---|---|---|
| No switch | +41.5% | 3.8% | 11.0 | +0.244 (+0.169 to +0.322) | held up |
| Stop 10% | +33.6% | 3.6% | 9.4 | +0.203 (+0.131 to +0.279) | held up |
| Loss switch (lead): 3% loss, 24h off | +23.6% | 3.0% | 7.9 | +0.158 (+0.093 to +0.222) | held up |
| Crowd switch: 10 coins, 24h off | +10.9% | 3.9% | 2.8 | +0.107 (+0.031 to +0.184) | held up |

- **The trade held up in all four versions.**
- **No switch earned its place on this year.** Its liquidation days paid the buyer: 2024-08-05 +1.26% a
  trade, 2024-12-09 +0.68%, 2025-02-03 +3.42%, 2025-04-07 -0.39% (7 trades). Only the switches' cost shows.
- **Never short stays:** all shorts -0.078% (-0.179 to +0.013).
- **Starting again after a crash (four events, 4 x room, no switch):** accounts opened 1, 2 and 3 days
  after passed 97%, 100% and 100%; 5 and 7 days after 94% and 97%. No sign that waiting helps.

### Beside it (not used for the readings)

| | Return / drawdown | Average trade % (90% range) |
|---|---|---|
| The model | +26.0% / 5.8% | +0.103 (+0.037 to +0.169) |
| The model, drops only | +28.1% / 3.8% | +0.248 (+0.161 to +0.339) |
| Sides switched on by their own last 45 days | +27.4% / 6.2% | +0.125 (+0.041 to +0.207) |
| Every spike | +36.0% / 7.1% | +0.088 (+0.032 to +0.141) |
| Buy every drop, standard fees 0.085% | +33.8% / 3.8% | +0.204 (+0.132 to +0.281) |

Elite test opened on every day, pass / fail (the rest still open):

| Buy every drop | This year, 2 x room | This year, 4 x | The 520 seen days, 2 x | Seen, 4 x |
|---|---|---|---|---|
| No switch | 100 / 0 | 84 / 16 | 69 / 23 | 66 / 27 |
| Stop 10% | 94 / 0 | 86 / 14 | 75 / 15 | 64 / 29 |
| Loss switch | 99 / 0 | 90 / 10 | 79 / 11 | 67 / 26 |
| Crowd switch | 66 / 0 | 66 / 33 | 49 / 0 | 85 / 1 |

### What the switches did on the days already seen (hindsight, 2025-07-16 to 2026-12-17)

- No switch +30.3% / 14.4%; stop 10% +28.8% / 9.6%; loss switch +32.0% / 6.1%; crowd switch +17.5% / 3.2%.
- 2025-10-10 at $1,000 a trade: -$900, -$841, -$312, $0. The first wave (20:53 to 20:56 UTC) closed 3% to 4%
  down before the collapse at 21:12, which is what trips the loss switch. On 2026-12-04 the same first loss
  came before a bounce of +4%, so there it costs a little.
- The loss switch is touchy: at 5% it misses 2025-10-10 (-$902). The crowd switch works at 5, 10 and 15 coins
  for 6 or 24 hours; at 72 hours it gives up nearly all the return.
- **Correction to TVB-55:** its 10% stop looked better (drawdown 15.1% to 5.4%) because every stop was filled 1
  point past the stop and the freed slot was not refilled. Minute by minute the drawdown goes from 14.4% to
  9.6% and 2025-10-10 is hardly helped.
- The +$669 quoted for 2026-12-04 in an earlier session was 347 trades on all 173 coins with no slot limit,
  after being $2,613 down. Three slots on the 34 coins end that day near zero.
- Accounts opened 1 to 3 days after the seven liquidation days passed 57% (no switch, 4 x room), 5 to 7 days
  after 71%. The gap is one event, 2026-08-19, followed by a second drop on 08-22.
- Sides switched on by their own last 45 days: +10.2% / 15.1%, behind buying drops only.

### Looked at after the result

| Buy every drop, all alerts | Average % (90% range) | Without the best 5 days | Account, filled at the line | Account, filled at the minute's close |
|---|---|---|---|---|
| Jul 2024 to May 2025 | +0.261 (+0.116 to +0.411) | +0.126 | +41.7% / 3.7% | +22.1% / 4.0% |
| Jul 2025 to May 2026 | -0.274 (-0.967 to +0.169) | -0.363 | +13.4% / 14.2% | -4.2% / 14.9% |
| Jun to Dec 2026 | +0.072 (-0.020 to +0.163) | +0.019 | +16.6% / 5.0% | -0.5% / 7.4% |

- **Speed of the fill decides the account.** Late fills halve the first year and leave nothing in the other two.
- The newest period pays the least. That may be chance or a shrinking edge; these data cannot say.
- Eleven liquidation days in all: buying drops made money on seven, lost on four, and one of the four
  averaged -12.6% a trade.
- Checked in the raw bars: the best (TRUMP 2025-01-19, +30%) and the worst trade are real prices.

### The Ascent account (MyFundedPerps docs, read 2026-12-22)

Five levels of $5,000, floor $4,750 that never moves, targets +$250 / 400 / 500 / 750 / 950, 30 days a level, a
new balance each level, 90% of $125 / 375 / 1,500 / 7,250 from level 2 on; failing loses the held prize.
Standard fees (0.03% a fill), no add-ons, one run at a time. An account with no edge and no costs is worth
about $22 whichever level it stops at. Buying every drop, no switch, a ladder opened on every day:

| Size | Seen days: pass level 1 / 2 / 3 | Worth, cash out at 2 / 3 / 4 | This year: pass level 1 / 2 / 3 | Worth |
|---|---|---|---|---|
| 4 x room | 37 / 1 / 0% | $2 / 0 / 0 | 44 / 7 / 0% | $7 / 0 / 0 |
| 8 x room | 57 / 13 / 0% | $14 / 1 / 0 | 55 / 17 / 1% | $19 / 2 / 0 |
| 16 x room | 53 / 22 / 6% | $25 / 21 / 9 | 46 / 26 / 10% | $29 / 34 / 12 |

The sandbox arms' sizes are too slow for the 30-day limit. Neighbouring starts share their trades, so these
are rough. Whether the API reaches an Ascent account was not found in the docs.

## The two proposed arms as they would run (TVB-57, 2026-12-22)

EXPLORATORY, no new prices. `spike_fade_deploy_check.py`, results in `results/tvb57_deploy_check.json`. Written for
`SPIKE_FADE_REVIEW_PACKET.md`, which holds the full tables. A second account replay, written apart from TVB-56's,
gives the same balance to the cent when one coin may hold two slots. After 0.045%.

- **All three periods in one number:** every drop, 11,063 of them, -0.018% a trade (-0.328 to +0.182); without
  2025-10-10 +0.139% (+0.076 to +0.200); taken by three slots +0.129% (+0.081 to +0.172), with the loss switch
  +0.102% (+0.067 to +0.137). The account result rests on the slots keeping most of the crash out.
- **TVB-55 and TVB-56 judged different things:** every alert, and the trades the slots took. On three slots July
  2025 to May 2026 reads +0.062% (-0.043 to +0.141), "leaning". The reading fixed in advance stays as written.
- **One trade a coin**, as the live program has it, takes the account from +41.6% to +40.6% and from +32.1% to
  +28.6% (no switch).
- **28 days under the live rules**, started on 786 days: no switch +$228 in the middle (-$191 to +$866), 15% of
  months lose; loss switch +$173 (-$156 to +$547), 18% lose. The switch is ahead in 22% of months.
- **Holds:** the average drop at 1 to 15 minutes is best at 10 on two periods and negative at all of them on
  July 2025 to May 2026.
- **Sandbox 5 to 2026-12-22:** 45 market buys from 10 quarter-hours filled 0.72 s after the touch in the middle
  case, 0.07% better than the line on average, +0.21% a trade before fees; 20 shorts -0.08%.

## The new loss switch and the model rebuild, checked (TVB-58, 2026-12-23)

EXPLORATORY and hindsight, no new prices. `spike_fade_amended_switch.py`, results in `results/tvb58_*.json`, full
tables in `SPIKE_FADE_REVIEW_PACKET.md` section 13. The switch reads every drop alert, bought or skipped. True order
of touches on the eleven liquidation days, one trade a coin, after 0.045%.

- **Return / drawdown at 10% a trade:** no switch +39.3% / 4.3% and +32.9% / 12.2%; first switch +22.2% / 2.8% and
  +27.4% / 12.7%; new switch +20.7% / 3.2% and +28.3% / 5.9%.
- **TVB-56's 6.1% drawdown for the first switch came from the random order of coins.** In the true order it did
  not trip on 2025-10-10 (found by the review).
- **Margin of the new one that day:** 13 bad readings in hand before the collapse, the first 8 minutes 41 seconds
  ahead. At 5% none, although one-minute bars say it works.
- **Prop account at 2 x room, July 2025 to December 2026:** 90% passed and none failed, against 73% / 18% with no
  switch. At 4 x room no difference.
- **28 days:** +$159 in the middle (-$163 to +$533), 20% lose; behind no switch in 73% of months.
- **The review's model rebuild agrees with TVB-56's saved forecasts** on 88% to 91% of alerts and to about 0.02 of a
  point on picked drops.

## The program for Sandbox 8 and 9, run on real crash trades (TVB-59, 2026-12-23)

Built, not started. `spike_fade_drop_arm.py` is a separate program that reuses the running arms' code without
changing it. Before it is trusted with an account, the program itself (its bar clock, readings, switch, orders
and timed closes, not a copy of the rules) was run on the real Binance trades of four liquidation days. Only the
clock, the price feed and the venue were stood in for: fills are at once and at the traded bid or ask, so the
dollars are kinder than a crash would be. Hours are UTC; $10,000 simulated account, live size and slots.

| Day and hours | Alerts | No switch: trades, result | With the switch: trades, result | Switch on at |
|---|---|---|---|---|
| 2025-10-10, 14:00 to 23:45 | 131 | 17, -$564, account failed 21:17 | 12, -$112 | 21:03:57 |
| 2025-02-03, 00:15 to 03:00 | 56 | 7, +$221 | 4, -$20 | 02:04:16 |
| 2024-12-09, 20:30 to 23:45 | 38 | 9, +$169 | 6, -$8 | 21:03:11 |
| 2026-12-04, 22:15 to 23:45 | 66 | 6, +$36 | 3, -$54 | 22:56:58 |

- **The program does what was tested.** All 291 alerts it raised are alerts TVB-58 measured on the same trades
  outside the program; 3 more were seen only outside. Every one of the 93 bad readings is bad in both and none in
  one only. No errors, no trade left open.
- **The switch cost money on three of the four days** and saved the account on the fourth. That is what it is for.
- The first buy it refused on 2025-10-10 came at 21:12:38, the first second of the collapse.
- Days already seen. This checks the program, it adds no evidence for the strategy.

## After the Codex review: the program changed, the evidence restated (TVB-60, 2026-12-23)

The Codex review of TVB-59 came back BLOCK (`docs/reviews/tvb59-codex-audit.md`). Everything it found before
a start was confirmed in the code and changed; the owner ruled on the three points that were his (packet
section 2). Still built, not started. Full account: `docs/reviews/tvb60-claude-review.md`.

### The program, after the changes, on the same real trades

| Day and hours (UTC) | Alerts | No switch: trades, result | With the switch: trades, result | Switch on at |
|---|---|---|---|---|
| 2025-10-10, 14:00 to 23:45 | 131 | 17, -$564, account failed 21:17 | 12, -$112 | 21:03:57 |
| 2025-02-03, 00:15 to 03:00 | 56 | 7, +$221 | 4, -$20 | 02:04:16 |
| 2024-12-09, 20:30 to 23:45 | 38 | 9, +$169 | 6, -$8 | 21:03:11 |
| 2026-12-04, 22:15 to 23:45 | 66 | 6, +$36 | 3, -$54 | 22:56:58 |
| **2026-08-22, 04:30 to 06:30 (new)** | 38 | 4, -$185 | 4, -$185 | 05:19:18 |

- **The four days come out to the cent as before the changes**: same alerts, trades, results, failed account
  and switch times. The floor ruling (fees counted, checked at a close) moved none of them.
- **One change is visible in the readings.** Each is now taken from the book held when its ten minutes are
  up; before, from the one held at the program's next look, up to a quarter second later. No trade, result
  or bad-reading count moved on any of the five days. The middle gap between the program's reading and the
  outside measure shrank: 0.051 to 0.028 points on 2025-10-10, 0.058 to 0.038 on 2024-12-09, 0.047 to 0.043
  on 2026-12-04, 0.054 to 0.050 on 2026-08-22 (2025-02-03 unchanged at 0.046). The largest single gap is
  unchanged on four days (4.76 points on 2025-10-10) and went from 1.99 to 2.36 on 2026-08-22.
- **A fault in the test stand-in was found on the way, not in the program.** The stand-in venue made up a new
  position id at each sale. The changed program checks that a "closed" event names the position it holds, so
  it ignored those and held its slots a few seconds too long (one trade fewer on 2025-10-10 until fixed). In
  the live logs a position keeps one id from open to close in 163 of 163; the stand-in now does too.
- **2026-08-22 is the morning the slot-order test below fails on.** 34 of the 38 alerts came inside two
  minutes (22 at 05:09, 12 at 05:10). The program bought the first three its feed showed: NEAR, SUI and
  1000SHIB, $989 each. Sold ten minutes later at -$73, -$67 and -$40. **Lowest equity $9,564: $64 above the
  floor.** The account did not fail.
- **The switch did nothing for that account that morning.** The first bad reading came at 05:19:18, ten
  minutes after the first alert, and by then every alert had passed. A wave that is over inside ten minutes
  is carried by the three-trade cap and the size, not by the switch.
- Against the measure outside the program, which now reads the touch at the crossing trade itself (see
  below): all 329 alerts on the five days are alerts both saw, 3 more only outside. 108 bad readings are bad
  in both; 1 (2024-12-09) is bad only outside, because the program reads the book it is sent, at most one
  every 150 ms, and not the single trade that crossed.

### Two more readers of the changed program

- **MyFundedPerps' documents**, by a read-only agent: every request and field confirmed; six points that
  would change behaviour, five fixed and one left (about ten seconds after MFP's "reconnect" notice).
- **A second reader, asked for orderings of events that go wrong**: seven defects on rare paths, each real
  (nine of its ten proofs failed on the program, all pass now), plus one found while checking them: a
  buy whose answer was lost and whose fill came only as a replayed event had no sell. All fixed, each
  with a test. About 5,000 random trades through the program with lost answers, refusals, stream drops
  and a late feed: never more than three open, every trade booked once, the latest sell 224 seconds late.
- How rare these paths are: the six arms run so far opened the account stream 125 times, 71 after a drop,
  and MFP gave a new stream with a snapshot every time; none of 328 fills was a replayed one.
- Random trades again on the fixed program, about 15,000 over 385 runs with stops, crashes, failed
  arms and position reads up to 9 seconds old added: never more than three open, no stop that said
  "flat" with something open, and counts that match the program before the fixes. Two small cases
  turned up and were closed (a replayed fill counts only for the buy it names; a late "closed"
  event still gives back the slot of a trade already sold).
- A limit it showed in 25 more runs (956 trades), the same before and after: if MFP's list of open
  positions leaves out a position that is open, the program believes it. A trade was booked twice
  in 10 of the 25 and once a fourth trade was open. Not built against; MFP's documents describe no
  such answer.
- The five windows above were run again on the final program: the result files did not change.
- Detail: `docs/reviews/tvb60-claude-review.md`, sections 7 and 8.

### Which three coins get the slots (Codex C1)

`spike_fade_amended_switch orders`, results in `results/tvb60_slot_order.json`. The $10,000 account at 2 x
room, opened on every day with at least 60 days to run, under EIGHT orderings of the alerts that share a
minute (TVB-58 used two). Bar replay, as TVB-58.

| With the switch, July 2025 to December 2026, 459 start days | Passed | Failed | Still open |
|---|---|---|---|
| Orderings 0, 1 (the published two) | 417, 408 | 0, 0 | 42, 51 |
| Orderings 2, 4, 5, 6, 7 | 406 to 415 | 0 | 44 to 53 |
| **Ordering 3** | **308** | **101** | 50 |
| All eight, with 2026-08-22 in its measured order | 386 to 417 | **0** | 42 to 73 |

- **All 101 failures are one moment: 2026-08-22 05:11 UTC.** Codex's numbers reproduce exactly.
- Without the switch each ordering fails 82 to 85 starts, all on 2025-10-10 at 21:17; ordering 3 fails 85
  more on 2026-08-22. July 2024 to May 2025: no failure in any ordering, with or without.
- **"90% passed and none failed" (TVB-58, packet 13.3) holds for the two orderings it used and for seven of
  eight. It is not a property of the rule.** No failure odds follow from eight draws on one morning.
- That morning's trades were fetched and its alerts put in the order the tape shows (first trade through
  each line). In that order the bar replay does not fail it in any of the eight.

`spike_fade_amended_switch triples`, results in `results/tvb60_triples.json`. The same morning on its real
trades, not on bars: a fresh $10,000 account, $1,000 in each of three coins at their own touch, ten minutes,
marked at the stand-in bid along the way.

| 2026-08-22 05:09 UTC, 22 coins alerting, every set of three (1,540) | |
|---|---|
| Equity touches $9,500, marked at the last trade of each 150 ms | 132 sets (8.6%) |
| Equity touches $9,500, marked at the lowest trade of each 150 ms | 169 sets (11.0%) |
| Lowest equity, middle of all sets (5% to 95%) | $9,641 ($9,481 to $9,763) |
| The three touched first on the tape (NEAR, SUI, 1000SHIB) | lowest $9,562; $9,815 after the sales |
| The bar replay's failing draw (DOGE, WLD, XLM) | lowest $9,528 ($9,511 at the worst trade): no failure |

- **About one set of three in ten takes the account out on the real prices.** The bar replay says 276 of
  1,540 (Codex's count): it adds each coin's worst print of the minute at the same instant, which did not happen.
- WLD is in 80 of the 132 failing sets and ONDO in 72. They were touched 8th and 6th.
- **Read both ways.** The account survived the order the tape shows, and the failing draw of the bar replay
  survives too on real prices. It did so with $62 and $28 to spare out of $500. Which three coins a live feed
  shows first inside one second is not something a replay can settle.
- Not in this table: slippage on a market buy in a crash, the 0.6 seconds the program leaves between two
  orders, and any morning other than this one.

### The touch price (Codex C2)

The reading "as the program will take it" used the last trade of the touch's millisecond, not the trade that
crossed. 275 of 578 touches had a later trade in the same millisecond and 46 of those were already back above
the line. Largest change in one reading: 1.77 points. Corrected in `tape`; both counts are in the result.

| Switch at | Bad by the book, corrected (as first published) | Bad by both, corrected (as first published) |
|---|---|---|
| 2% | 143 (144) | 142 (143) |
| 3% | 101 (100) | 99 (98) |
| 3.5% | 86 (84) | 83 (82) |
| 6% | 57 (56) | 57 (56) |

- 2.5%, 4% and 5% do not change. On 2025-10-10 the 13 bad readings in hand before the collapse at 3%, and
  none at 5%, are unchanged.
- "Live will switch off slightly less often than the replay" (packet 13.2) does not follow from these
  counts: a second bad reading while the switch is on only moves its end.

### Corrections to earlier sections, from the review (not rerun here unless said)

- **TVB-58, "the coins in the slots no longer matter".** True for WHEN the switch trips, since it reads every
  drop. Not true for what the account loses before it trips: the tables above.
- **TVB-53, pass and fail of the prop account** (Codex C3, its numbers): the older simulation drew the tie
  order again from day one each time a run was extended, so a run could fail inside a stretch it had already
  been through. Keeping the first draw moves one case (4 x room, market costs) from 167 / 128 / 5 passed /
  failed / open to 172 / 120 / 8. TVB-54 and TVB-55 use the same helper; TVB-58 and later do not. It also
  checks the floor only at entries and leaves costs out of the worst move: a stress approximation.
- **The tree model's liquidity rank** (Codex C4, its numbers): a missing rank was filled with the largest
  rank in the whole table, which is a later row. A running maximum changes 157 of 6,128 decisions and the
  picked-drop average from +0.371% to +0.353%. A future-dependent input, not shown to inflate the result.
  The drops-only program has no model.
- **"Unopened" year (TVB-55):** its minute data starts June 2025, but its daily warm-up bars include April
  and May. No sign that outcomes informed the rules.
- **"Opened on every day" (TVB-56):** the prop table covered 259 of 320 start days for the Elite account and
  169 of 320 for Ascent. And "the newest period pays the least" is true against the oldest only; the middle
  period is below the newest.
- **TVB-56's crowd rule** counted ten alerts, not ten coins as written. With distinct coins the reserve year
  goes from +10.874% / 3.933% to +10.840% / 3.938% (Codex's numbers). Not in the new program.
- **The drop arms' report** called an alert "traded" when its buy was sent. It now says traded only when the
  buy filled, and lists "sent, no fill seen" apart.

## The wick-fill week and the three arms, ended early (TVB-61, 2026-12-23)

Both programs on the owner's PC were ended on his word, as the first step of the rollout of the drops-only
program: the key allows 5 price connections and these held 4. The wick-fill program stopped at 23:52 UTC
and the three-arm program at 23:54 UTC on 2026-12-23, each by Ctrl-C, so each ran its own closing step.
No trade was open on any of the four accounts. Sandbox 2 and Sandbox 3 each cancelled the 20 orders
resting for that bar. MyFundedPerps then showed no position and no working order on Sandbox 2, 3, 4 and 5.

What was given up: the wick-fill week and its market twin were to run to 2026-12-25 22:45 ET and ran 4 days
20 hours of 7 (464 bars). The far pair was to run to 2027-01-02 10:21 ET and ran 4 days 8 hours of 14.

Reports: `results/tvb49_sandbox_fills.md`, `results/spike_fade_arms_pairs.md` (and `.json`).

### The question the week was built for: does MFP fill a limit resting at the line on a wick?

On the sandbox it did, down to touches of a fraction of a second.

| Longest touch on MFP's book | Orders | Filled |
| - | - | - |
| under 0.5 s | 36 | 35 |
| 0.5 to 2 s | 23 | 23 |
| 2 to 5 s | 1 | 1 |

- 9,196 orders accepted, 4 refused (all four at the 14:00 UTC bar on 2026-12-20: price was already
  through the line when the order was sent).
- The one reach that did not fill lasted 98 ms and went 1.4 bps through the line (a 1000SHIB buy).
- One order filled with no reach in the log (an AVAX buy): a touch shorter than the 150 ms between
  the books MFP sends. Counted, as the definitions say.
- From the reach to the fill: 0.72 s in the middle. Every fill was at the limit price exactly.
- No touch lasted longer than 5 seconds, so the longer groups are empty.

What it does not show: the 60 reaches came from 14 moments (a moment = one 15-minute bar and side),
and this is the sandbox. MFP says a challenge account uses the same engine; that was not tested.

### What the trades made, both routes (14 moments: this reads fills and costs, not edge)

66 touches of the scanner's line: 10 moments on the buy side, 4 on the sell side. $500 a trade, out at
market 10 minutes after the fill.

| Route | Trades | In profit | A trade, before fees | Total before fees | After 0.03% a fill (charged) | At 0.01% a fill |
| - | - | - | - | - | - | - |
| Market order at the touch (Sandbox 5) | 66 | 39 | +0.124% | +$40.84 | +$21.02 | +$34.24 |
| ...buys | 45 | 29 | +0.213% | +$47.90 | +$34.38 | +$43.40 |
| ...sells | 21 | 10 | -0.067% | -$7.06 | -$13.36 | -$9.16 |
| Resting limit at the line (Sandbox 2) | 60 | 31 | +0.026% | +$7.80 | -$10.22 | +$1.80 |
| ...buys | 39 | 24 | +0.148% | +$28.86 | +$17.15 | +$24.96 |
| ...sells | 21 | 7 | -0.201% | -$21.06 | -$27.37 | -$23.16 |

- On the 60 touches both routes traded, the limit made $0.39 less a trade on average.
- The market order filled 1.35 s after the touch in the middle, and on average 0.090% better than the
  line (0.027% in the middle): in a fast spike price had run further through the line by then, which
  for a fade is a better entry.
- The limit did not trade 6 touches: the 4 refused orders, and 2 that were resting and did not fill.
  The market route averaged +$1.57 on those six before fees.
- Both directions, the same on both routes: the buys were positive and the sells negative. Ten buy
  moments and four sell moments.
- The accounts themselves: Sandbox 5 up $20.86, Sandbox 2 down $10.43.

### The far line

One touch in 4 days 8 hours on ten coins: an ETH buy at 14:00 UTC on 2026-12-20, +$6.46 by market order
and +$6.36 by resting limit before fees. One trade says nothing about the line. Sandbox 3 closed up
$6.05, Sandbox 4 up $6.15.

### A correction found at the close-out: the wick-fill report's total was doubled

The report's "total after fees" added up the per-$1,000 results. The trades were $500, so the line showed
twice the dollars: -$20.43 where the trades made -$10.26. The account, which moved -$10.43, is how it was
seen. Fixed in `spike_fade_sandbox_report.py` (the total is now in dollars at the size traded) with a test
(`tests/test_spike_fade_sandbox_report.py`). The $0.17 between the report and the account was not traced.
Every percentage, every per-$1,000 average and the whole pair report were right; the one earlier line
that carried the doubled total is marked in the TVB-51 section above.

## Not counted

- Costs and fills are now counted for MyFundedPerps (the deployment check above), with an estimated
  spread. The fill of a resting limit on a wick is being measured in the sandbox (above), not yet
  modelled. Hyperliquid is not netted.
- Survivorship: the Binance leg is coins listed today; on Hyperliquid only one delisted coin has bars in
  the 52-day window. The study cannot see coins that died after a spike.
- The scanner compares the venue MID; the replay uses trade highs and lows (about half a spread off).
- Overlapping alerts are not independent (60% of scanner alerts come in broad moves); ranges resample
  whole days for that reason.
- Three periods (June 2024 to December 2026) with one crash that did not bounce; how often such a day comes
  is not known.

## Re-run

    uv run python -m analysis.momentum.spike_fade_fetch                     # HL snapshot (every ~3 days grows 1m history)
    uv run python -m analysis.binance_archive --hl-main-dex --interval 1m --start 2026-06-01 --end 2026-12-17
    uv run python -m analysis.binance_archive --hl-main-dex --interval 1d --start 2026-01-01 --end 2026-12-17 --no-funding
    uv run python -m analysis.momentum.spike_fade_study detect --venue binance        # also: hyperliquid, binance_smd
    uv run python -m analysis.momentum.spike_fade_report --venue binance              # also: hyperliquid, compare
    uv run python -m analysis.momentum.spike_fade_scalp build --venue binance         # also: hyperliquid
    uv run python -m analysis.momentum.spike_fade_scalp report --venue binance        # also: hyperliquid
    uv run python -m analysis.momentum.spike_fade_costs sample                        # ~0.4 GB of Binance trade tapes
    uv run python -m analysis.momentum.spike_fade_costs report
    uv run python -m analysis.momentum.spike_fade_sandbox check                     # reads only; needs the owner's sandbox key file
    uv run python -m analysis.momentum.spike_fade_sandbox_report                    # the wick-fill read of the sandbox logs
    uv run python -m analysis.binance_archive --symbols ETHUSDT BCHUSDT DOGEUSDT ETCUSDT AVAXUSDT FILUSDT 1000PEPEUSDT SOLUSDT 1000SHIBUSDT LINKUSDT --interval 1d --start 2025-12-01 --end 2026-12-18 --no-funding
    uv run python -m analysis.momentum.spike_fade_lines                             # TVB-50 line check: rolling against two fixed lines
    uv run python -m analysis.momentum.spike_fade_arms check                        # reads only; the three TVB-50 accounts and their lines
    uv run python -m analysis.momentum.spike_fade_arms_report                       # the TVB-50 pairs, touch by touch
    uv run python -m analysis.momentum.spike_fade_exit_replay                       # TVB-51 best and worst point, exit rules on the logged book, drift by moment
    uv run python -m analysis.momentum.spike_fade_walkforward --write               # TVB-51 walk-forward what-if on the replayed alerts
    uv run python -m analysis.momentum.spike_fade_model check                       # TVB-51 the live inputs against the full list, on history
    uv run python -m analysis.momentum.spike_fade_model fit                         # teach on the last 45 days of the alert table, save the model
    uv run python -m analysis.momentum.spike_fade_accounts --write                  # TVB-53 the model arms as an account: return, drawdown, prop test
    uv run python -m analysis.momentum.spike_fade_model_stress --write              # TVB-54 placebos, seeds, inputs left out, plain rules
    uv run python -m analysis.momentum.spike_fade_unseen fetch --period unseen      # TVB-55 the unseen year, ~3 GB in its own folder
    uv run python -m analysis.momentum.spike_fade_unseen build --period unseen
    uv run python -m analysis.momentum.spike_fade_unseen run --period unseen --write   # the reading fixed in advance
    uv run python -m analysis.momentum.spike_fade_unseen after --write              # looked at after the result: the crash day, stops
    uv run python -m analysis.momentum.spike_fade_switch --write                       # TVB-56 kill switches, restarts, prop tickets on the seen days
    uv run python -m analysis.momentum.spike_fade_unseen fetch --period reserve        # 2024-06 to 2025-05, ~2 GB in its own folder
    uv run python -m analysis.momentum.spike_fade_unseen build --period reserve
    uv run python -m analysis.momentum.spike_fade_switch --period reserve --write      # the reading fixed in advance
    uv run python -m analysis.momentum.spike_fade_switch --checks --write              # looked at after the result
    uv run python -m analysis.momentum.spike_fade_deploy_check --write                 # TVB-57 the exact live rules, pooled numbers, 28-day ranges
    uv run python -m analysis.momentum.spike_fade_drop_arm_replay 2025-10-10 14:00 23:45  # TVB-59 the program itself on a real crash day
    uv run python -m analysis.momentum.review.rb_fetch trades 2026-08-22 2026-08-22 <the 34 coins>   # TVB-60 that morning's trades
    uv run python -m analysis.momentum.review.rb_first_touch build added             # ...and its alerts in tape order, in their own file
    uv run python -m analysis.momentum.spike_fade_drop_arm_replay 2026-08-22 04:30 06:30  # TVB-60 the program on that morning
    uv run python -m analysis.momentum.spike_fade_amended_switch orders              # TVB-60 eight orderings of same-minute alerts (several minutes)
    uv run python -m analysis.momentum.spike_fade_amended_switch triples             # TVB-60 every set of three coins on that morning's real trades
    uv run python -m analysis.momentum.spike_fade_amended_switch tape                # TVB-58 the reading on real trades; TVB-60 at the crossing trade
    uv run python -m analysis.momentum.spike_fade_drop_arm check                    # reads only; Sandbox 8 and 9 (needs 2 free price connections)
    uv run python -m analysis.momentum.spike_fade_drop_arm_report                   # the drop arms' accounts, readings and switch
    uv run python -m analysis.momentum.spike_fade_model_arm watch                   # no account, no order: rate live alerts on 34 coins
    uv run python -m analysis.momentum.spike_fade_model_arm_report                  # the model arms' accounts and the model's sorting (--watch for the watch log)
