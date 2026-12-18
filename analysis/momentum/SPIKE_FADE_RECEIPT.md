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

## Not counted

- Costs and fills. Fees, the spread at the moment of a spike, and whether a resting order at the line
  fills on a thin book. The fade's median is a few tenths of a percent, the size of a round trip on
  thin books, so this decides everything. It is the deployment check (HL vs MyFundedPerps fees and
  fill model, looked up, not quoted from memory).
- Survivorship: the Binance leg is coins listed today; on Hyperliquid only one delisted coin has bars in
  the 52-day window. The study cannot see coins that died after a spike.
- The scanner compares the venue MID; the replay uses trade highs and lows (about half a spread off).
- Overlapping alerts are not independent (60% of scanner alerts come in broad moves); ranges resample
  whole days for that reason.
- One period (June to December 2026); the month-by-month table shows it is not stable.

## Re-run

    uv run python -m analysis.momentum.spike_fade_fetch                     # HL snapshot (every ~3 days grows 1m history)
    uv run python -m analysis.binance_archive --hl-main-dex --interval 1m --start 2026-06-01 --end 2026-12-17
    uv run python -m analysis.binance_archive --hl-main-dex --interval 1d --start 2026-01-01 --end 2026-12-17 --no-funding
    uv run python -m analysis.momentum.spike_fade_study detect --venue binance        # also: hyperliquid, binance_smd
    uv run python -m analysis.momentum.spike_fade_report --venue binance              # also: hyperliquid, compare
