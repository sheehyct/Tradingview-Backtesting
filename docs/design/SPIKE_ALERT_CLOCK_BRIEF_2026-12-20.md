# Spike alert clock brief (2026-12-20)

From: tradingview-backtesting, session TVB-52. For: hip3-scanner (the rule and delivery) and
hip3-mobile / hip3-mobile-next (the settings screen). Design input for the owner and for those
workspaces. Nothing in the worker or the apps was changed by this work.

Every claim is labelled MEASURED (the replay named in section 2), OWNER (his ruling, 2026-12-20),
PROPOSED (a design choice that is not his ruling yet) or OPEN (needs an answer before it is built).

## 1. Why

OWNER: the [SPIKE] alerts overwhelm at the big hours (the New York open, the 04:00 premarket open,
the daily reset). HIP-3 alerts can suffer what the early Sharp Move Detector versions suffered: one
bar graded against the last few hours, so the first busy bar after a quiet stretch always fires.

ROADMAP.md (section on the "normal range" definition) already names this and says to measure before
building an hour-of-day yardstick. This brief is that measurement and what follows from it.

## 2. What was measured

MEASURED. The rule in `src/rules.js:400-429` with `src/metrics.js:122-134` (mult 3, minPct 0.75) was
replayed on Hyperliquid 15m bars for every live xyz symbol: 133 symbols, 2026-10-30 to 2026-12-21,
one alert per symbol, direction and 15m bar (the rule's own dedupe). A count of alerts. No trade
and no outcome was measured.

- Receipt: `analysis/momentum/results/tvb52_spike_xyz_clock.md` in tradingview-backtesting.
- Script, with every definition in its docstring: `analysis/momentum/spike_xyz_clock.py`.
- Re-run: `uv run python -m analysis.momentum.spike_fade_fetch --dex xyz --intervals 15m,1d,1m --live-only --no-funding`
  then `uv run python -m analysis.momentum.spike_xyz_clock --write`.

All 133 symbols together, the rule as it runs today (34 weekdays, 5 Saturdays, 5 Sundays):

| | alerts a day |
|---|---|
| weekday | 326 (middle day 332, busiest 452) |
| Saturday | 80 |
| Sunday | 247 |
| 09:30 to 09:59 New York, a weekday | 95, which is 29% of the day (a flat clock would give 7) |
| 09:30 to 10:29 New York, a weekday | 115, which is 35% of the day |
| 04:00 half hour | 15 |
| 08:30 half hour | 14 |
| 20:00 half hour | 12 |
| 00:00 to 00:29 UTC | 7 (no bump on xyz) |

By kind of symbol (alerts a symbol a weekday): US stock 2.3, US ETF 1.9, ADR 2.2, Asia stock 3.0,
index 1.2, commodity 1.1, currency 0.0. The flat 0.75% sets the line on 80% of US-stock bars on a
Saturday and 74% on a Sunday, and on 100% of currency bars at all times (their line sits about 21
times their normal 15m range, so they never alert).

Limits of the measurement:

- Bars carry trade prices. The worker compares the MID every 4 seconds. On a thin book the two
  differ, most of all on weekends. The counts here are the right size, not the exact number the
  worker would send.
- 52 days, one period. The per-symbol floor (section 6) could only be read on the last 22 days.
- Day groups are New York calendar days. Friday evening and Sunday evening carry a label that does
  not match xyz's internal-pricing hours (Friday 20:00 to Sunday 20:05 New York).
- One exchange holiday (2026-11-26) is counted as a weekday.
- 45 symbols listed after `src/underlying_map.js` was generated are grouped as "newer listing".

## 3. Rulings so far

- OWNER: the open half hour should carry about 11 alerts a weekday across the xyz list, down from
  about 95. On the measured dial (section 4) that is m = 2.
- OWNER: he plans user cooldowns or other parameters in the app so each user can set how many
  alerts they receive. Section 7 is shaped around that.

## 4. The time-of-day floor (the piece that fixes the open)

PROPOSED rule, exactly as replayed:

- slot = the half hour of the New York day a 15m bar OPENS in (48 slots, daylight saving handled).
- day group = the bar's New York calendar date: weekday (Monday to Friday), Saturday, Sunday.
- slot range, per symbol, per day, per slot = the mean true range (% of the close before it) of
  that symbol's 15m bars in the slot (two bars).
- norm, per symbol, per slot, per day group = the MEDIAN of the slot range over the last 10 days of
  the same day group BEFORE today. It needs 3 such days; until then the rule runs as it does today.
- line = max(0.75%, 3 x ntr, m x norm), with ntr and everything else unchanged. m = 2.

The norm only ever raises the line. It never lowers it. This is the "max(short window, same-hour
median)" candidate from ROADMAP.md, with the multiple on the same-hour term measured.

MEASURED, the dial (Table A's bars; "pushes" = after the cooldown and grouping of section 5):

| | today | m = 1 | m = 1.5 | m = 2 | m = 3 |
|---|---|---|---|---|---|
| weekday alerts | 326 | 279 | 227 | 187 | 137 |
| weekday pushes | 171 | 167 | 153 | 135 | 105 |
| Saturday alerts | 80 | 80 | 79 | 78 | 75 |
| Sunday alerts | 247 | 216 | 176 | 151 | 122 |
| 09:30 half hour, alerts | 95 | 56 | 25 | 11 | 3 |
| 09:30 half hour, pushes | 16 | 14 | 10 | 6 | 3 |
| 04:00 half hour, alerts | 15 | 14 | 12 | 9 | 5 |
| 08:30 half hour, alerts | 14 | 14 | 14 | 13 | 9 |
| 20:00 half hour, alerts | 12 | 11 | 8 | 6 | 4 |
| busiest half hour's share | 09:30, 29% | 09:30, 20% | 09:30, 11% | 08:30, 7% | 08:30, 7% |

What it does not do: Saturday barely moves (the weekend's own norm is tiny, so 0.75% still sets the
line), and the 08:30 data-release bump stays. Both are expected.

What it costs: the open needs a bigger move to alert. Example, xyz:NVDA 2026-12-11 09:30: today's
line 1.74%, the m = 2 line 3.64%. At m = 3 a 2.8% opening bar on 2026-12-17 would not have alerted.

Check values for an implementation (real xyz:NVDA 15m bars 2026-12-01 to 2026-12-12; the slice is
`tests/golden/tvb52_xyz_nvda_15m.txt` in tradingview-backtesting, columns t,o,h,l,c):

| bar open (New York) | t (ms) | ntr % | norm % | line today % | line at m = 2 % |
|---|---|---|---|---|---|
| Fri 2026-12-11 09:30 | 1796999400000 | 0.579658 | 1.819888 | 1.738975 | 3.639775 |
| Fri 2026-12-11 09:45 | 1797000300000 | 0.626922 | 1.819888 | 1.880767 | 3.639775 |
| Fri 2026-12-11 13:00 | 1797012000000 | 0.846626 | 0.478113 | 2.539878 | 2.539878 |
| Sat 2026-12-12 12:00 | 1797094800000 | 0.146183 | none yet | 0.750000 | 0.750000 (no norm: as today) |

The 09:30 norm is the median over 8 weekdays (Dec 1 to 4 and 7 to 10).

## 5. Cooldown and grouping (the pieces that cut pushes without moving the line)

PROPOSED, as replayed:

- Cooldown: after an alert, the same symbol and direction is quiet for 30 minutes (the next two
  15m bars). The opposite direction is never blocked. Today every new 15m bar re-arms.
- Grouping: in one 15m bar and one direction, the first 4 symbols go out singly; from the 5th on,
  ONE "broad move" push that names the count and the leaders.

MEASURED on today's rule: the cooldown alone 326 -> 281 alerts a weekday; grouping alone 326 -> 190
pushes; both 326 -> 171. At the open, grouping alone takes 95 alerts to 18 pushes.

Grouping changes how alerts are packaged, not which moves count, so it cannot silence a real move.

OPEN 5a: the Sharp Move Detector lets a same-direction alert through inside the cooldown when the
move has grown by half. That could not be replayed on a rule that re-anchors every 15m bar. Decide
whether the worker wants it (it needs a "size of the last alert" kept per symbol and direction).

OPEN 5b: what a grouped push says and whether Discord gets the singles, the group, or both.

## 6. The per-symbol floor (the piece that fixes the weekend)

PROPOSED, the owner's fixed stress yardstick in place of the flat 0.75%: one "stress 15m bar" = the
mean of the top 10% of the symbol's own 15m true ranges over its completed days (at most a year, at
least 30 days). Line = max(1 stress bar, 3 x ntr, m x norm).

MEASURED on the last 22 days (16 weekdays, 4 Saturdays, 4 Sundays, 122 symbols), with m = 2:

| | today | per-symbol floor + m = 2 | the same as pushes |
|---|---|---|---|
| weekday | 282 | 70 | 54 |
| Saturday | 55 | 18 | 17 |
| Sunday | 224 | 42 | 37 |
| 09:30 half hour | 87 | 8 | 5 |

Middle stress bar by kind: US stock 1.52%, Asia stock 1.81%, ADR 1.08%, US ETF 0.98%, commodity
0.76%, index 0.67%, currency 0.13%. So the floor rises for stocks and falls for indices and
currencies: currencies go from never alerting to about one alert a symbol a day.

What it costs, MEASURED on the full stack at m = 3 (the strictest setting; m = 2 was not split this
way): of the 236 weekday alerts a day that go quiet, 69 were on bars that went 2% or more by the
close, 31 went 3% or more, 9 went 5% or more.

OPEN 6a: the venue keeps about 52 days of 15m bars, so a year of 15m history has to be collected
and kept by the worker. Until it is, this is a 52-day yardstick, which drifts when a wild month
leaves the window. That is the weakness the owner's note describes. A yardstick from daily bars is
the alternative and was not measured as a floor.

OPEN 6b: whether one stress bar is the right floor. The multiple was not searched; 1 was the
definition used in TVB-50.

## 7. User settings (the owner's plan), and what that means for the worker

Today a phone registers `{token, favs}` (`src/push.js`), and delivery filters by favourites only.
The token store is rebuilt from the phones after a redeploy, so any per-user setting has to ride in
each registration, with the phone as the source of truth.

PROPOSED shape:

- The worker evaluates ONCE at the loosest setting it offers and stamps each alert with how far
  past each setting's line it is. Each phone's settings then filter at delivery, the same place
  favourites are matched. Rule state (dedupe, cooldown) at the loosest setting stays global; the
  per-user cooldown is applied per token at delivery.
- Three sensitivity presets taken straight from the measured dial, so each has a known size:

| preset | m | open half hour, alerts | weekday pushes, whole xyz list |
|---|---|---|---|
| More | 1.5 | 25 | 153 |
| Standard (the default, the owner's pick) | 2 | 11 | 135 |
| Fewer | 3 | 3 | 105 |

- Per-user knobs that need no new measurement: cooldown minutes (0, 30, 60), grouping on or off,
  kinds of symbol (stocks, indices, commodities, currencies), quiet hours.
- Discord and any other broadcast channel get Standard.

MEASURED context for the settings screen: the presets differ by tens of pushes across the whole
list. A user's favourites list is still the biggest dial: at today's rule a US stock alerts about
2.3 times a weekday, so ten favourite stocks are about 23 alerts a weekday before any change.

OPEN 7a: which knobs ship first. OPEN 7b: whether the register route takes the settings or a new
route does (the register key and the 500-token cap apply either way).

## 8. Build order (PROPOSED)

1. Log every alert fired (symbol, direction, time, move, line, ntr). Today there is no alert
   history, so no change can be judged on the worker's own mid-based alerts. This comes first.
2. Grouping. No line moves.
3. The time-of-day floor at m = 2, then the presets and the cooldown as user settings.
4. The per-symbol floor, once OPEN 6a is answered.

Constraints from this repo's own rules that shape the build:

- The exchange budget. The slot ranges must come from 15m bars the worker ALREADY receives, kept
  and persisted beside `rule_state.json`; no new REST demand. A cold start needs 3 same-group days
  (3 weekdays, or 3 Saturdays) before a slot has a norm. tradingview-backtesting can export a seed
  table (per symbol, slot and day group) from the bars it already holds, so the first deploy does
  not wait three weeks for weekend norms; ask for it when the format is fixed.
- The New York calendar is already in `src/cash_close.js`. OPEN 8a: use it to treat an exchange
  holiday as its own group or as a weekend day, and to group by xyz's pricing hours (Friday 20:00
  to Sunday 20:05) instead of calendar days.
- `rvol_spike` is untouched by all of this.

## 9. Things this work does NOT support

- A pace gate ("the move must arrive within 2 to 3 minutes"). MEASURED on 3.6 days of 1m bars, 748
  alerts: 44% of weekday alerts covered the whole distance inside 3 minutes and 19% were grinds
  (under half the move in the last 5 minutes); weekend alerts looked as fast as weekday ones. That
  disagrees with the worker's own note that weekend alerts are slow grinds. Trade prices on a thin
  book can make a drift look like a jump, so the worker's mid data has to settle it. Do not build a
  pace gate from these numbers.
- Any claim about which alerts are worth trading. On crypto the alerts a stricter detector adds
  faded worse, and down-spikes in the open hour faded worse than at other times (TVB-49). Fewer
  alerts is a comfort goal here, not a trading result.
- The crypto favourites universe. The floor was replayed on xyz only. On Binance and Hyperliquid
  crypto the same clock bias exists (13% of alerts in the open hour on Binance and 16% on
  Hyperliquid's main list, against 4% flat), and the
  Sharp Move Detector's time-of-day part removes it there, but this exact rule was not replayed on
  crypto. OPEN 9a: same floor for the perps universe, or xyz first.

## 10. A side effect to know about

The sandbox arms in tradingview-backtesting carry their own copy of today's rule and do not listen
to the worker. They run until 2027-01-17 and are not to be changed mid-run. After the worker's rule
changes, an alert on the phone and an arm's trigger will no longer be the same line.
