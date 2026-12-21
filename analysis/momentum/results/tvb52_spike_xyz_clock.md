## TVB-52 alert clock on xyz perps: the scanner's [SPIKE] rule, replayed on 15m bars

133 live symbols, bars with a line 2026-10-30 to 2026-12-21 02:00 UTC. A count of alerts, not a trade study. Exchange holidays inside the window (counted as weekdays): 2026-11-26. Bars that follow a gap in the data: 0.0% of all bars (0 symbols with more than 5%).

### Table A: alerts a day, all xyz symbols together

Days counted: 34 weekdays, 5 Saturdays, 5 Sundays; 133 symbols. All symbols together.

| | current rule | time-of-day floor | cooldown 30m | grouping (pushes) | floor + cooldown | floor + cooldown + grouping (pushes) |
|---|---|---|---|---|---|---|
| a weekday: mean a day | 325.7 | 136.8 | 281.0 | 190.0 | 124.8 | 104.9 |
| a Saturday: mean a day | 80.0 | 74.6 | 73.4 | 67.0 | 68.4 | 57.0 |
| a Sunday: mean a day | 247.0 | 122.4 | 219.2 | 147.4 | 114.6 | 86.0 |
| weekday: middle day / busy day (p90) / busiest | 332/390/452 | 125/190/298 | 287/331/414 | 196/217/244 | 115/172/277 | 104/130/169 |
| 04:00-04:29 NY: a weekday, and share (flat 2.1%) | 14.6 (4.5%) | 4.6 (3.4%) | 13.4 (4.8%) | 9.4 (5.0%) | 4.2 (3.4%) | 3.9 (3.7%) |
| 08:30-08:59 NY: a weekday, and share (flat 2.1%) | 14.1 (4.3%) | 9.0 (6.6%) | 13.5 (4.8%) | 5.6 (3.0%) | 8.7 (7.0%) | 3.7 (3.5%) |
| 09:30-09:59 NY: a weekday, and share (flat 2.1%) | 94.7 (29.1%) | 3.3 (2.4%) | 80.9 (28.8%) | 17.5 (9.2%) | 3.1 (2.5%) | 2.8 (2.6%) |
| 09:30-10:29 NY: a weekday, and share (flat 4.2%) | 114.7 (35.2%) | 5.6 (4.1%) | 93.6 (33.3%) | 27.8 (14.6%) | 5.2 (4.2%) | 4.7 (4.5%) |
| 16:00-16:29 NY: a weekday, and share (flat 2.1%) | 7.3 (2.2%) | 6.4 (4.7%) | 6.3 (2.3%) | 5.3 (2.8%) | 5.8 (4.6%) | 4.1 (3.9%) |
| 18:00-18:29 NY: a weekday, and share (flat 2.1%) | 5.5 (1.7%) | 3.6 (2.6%) | 4.9 (1.8%) | 3.9 (2.0%) | 3.2 (2.5%) | 2.5 (2.4%) |
| 20:00-20:29 NY: a weekday, and share (flat 2.1%) | 12.1 (3.7%) | 3.5 (2.5%) | 10.4 (3.7%) | 8.6 (4.5%) | 3.1 (2.5%) | 2.9 (2.7%) |
| 00:00-00:29 UTC: a weekday, and share (flat 2.1%) | 7.4 (2.3%) | 2.6 (1.9%) | 6.5 (2.3%) | 6.2 (3.3%) | 2.4 (1.9%) | 2.4 (2.3%) |
| busiest weekday half hour | 09:30 NY 29.1% | 08:30 NY 6.6% | 09:30 NY 28.8% | 09:30 NY 9.2% | 08:30 NY 7.0% | 09:00 NY 4.0% |

### Table B: with the per-symbol floor (shorter window)

Days counted: 16 weekdays, 4 Saturdays, 4 Sundays; 122 symbols. All symbols together.

| | current rule | time-of-day floor | cooldown 30m | grouping (pushes) | per-symbol floor | stack (alerts) | stack (pushes) |
|---|---|---|---|---|---|---|---|
| a weekday: mean a day | 282.2 | 108.2 | 245.4 | 167.6 | 146.0 | 49.6 | 41.8 |
| a Saturday: mean a day | 54.5 | 50.8 | 50.2 | 46.8 | 17.5 | 16.8 | 16.5 |
| a Sunday: mean a day | 224.0 | 113.8 | 200.5 | 140.0 | 66.5 | 30.8 | 30.8 |
| weekday: middle day / busy day (p90) / busiest | 291/326/403 | 98/156/259 | 253/288/373 | 176/194/228 | 150/179/260 | 39/80/160 | 38/68/83 |
| 04:00-04:29 NY: a weekday, and share (flat 2.1%) | 8.6 (3.0%) | 2.4 (2.2%) | 8.0 (3.3%) | 7.1 (4.2%) | 1.4 (0.9%) | 1.2 (2.4%) | 1.2 (2.8%) |
| 08:30-08:59 NY: a weekday, and share (flat 2.1%) | 10.4 (3.7%) | 5.4 (5.0%) | 9.8 (4.0%) | 5.3 (3.2%) | 4.5 (3.1%) | 3.0 (6.1%) | 1.8 (4.2%) |
| 09:30-09:59 NY: a weekday, and share (flat 2.1%) | 86.7 (30.7%) | 2.3 (2.1%) | 73.4 (29.9%) | 17.4 (10.4%) | 64.6 (44.3%) | 1.8 (3.5%) | 1.8 (4.2%) |
| 09:30-10:29 NY: a weekday, and share (flat 4.2%) | 107.7 (38.2%) | 4.4 (4.0%) | 87.5 (35.7%) | 27.6 (16.4%) | 78.6 (53.9%) | 3.1 (6.3%) | 3.1 (7.5%) |
| 16:00-16:29 NY: a weekday, and share (flat 2.1%) | 6.1 (2.1%) | 5.2 (4.9%) | 5.1 (2.1%) | 3.9 (2.3%) | 3.4 (2.4%) | 3.0 (6.1%) | 2.1 (4.9%) |
| 18:00-18:29 NY: a weekday, and share (flat 2.1%) | 3.8 (1.4%) | 2.2 (2.1%) | 3.2 (1.3%) | 2.2 (1.3%) | 1.6 (1.1%) | 0.9 (1.8%) | 0.7 (1.6%) |
| 20:00-20:29 NY: a weekday, and share (flat 2.1%) | 8.2 (2.9%) | 1.8 (1.6%) | 7.2 (3.0%) | 7.2 (4.3%) | 3.3 (2.3%) | 1.3 (2.6%) | 1.3 (3.1%) |
| 00:00-00:29 UTC: a weekday, and share (flat 2.1%) | 8.2 (2.9%) | 2.1 (2.0%) | 7.1 (2.9%) | 6.5 (3.9%) | 3.2 (2.2%) | 0.6 (1.3%) | 0.6 (1.5%) |
| busiest weekday half hour | 09:30 NY 30.7% | 07:30 NY 5.5% | 09:30 NY 29.9% | 09:30 NY 10.4% | 09:30 NY 44.3% | 15:30 NY 7.3% | 15:30 NY 6.6% |

### By kind of symbol (current rule, the same bars as Table A)

Alerts a symbol a day by day group, and how often the flat 0.75% sets the line instead of the symbol's own range. The last column is how far the line sits in multiples of the symbol's normal 15m range on weekdays (3.0 = the range sets it).

| kind | symbols | weekday | Saturday | Sunday | floor-bound: weekday / Saturday / Sunday | line in ranges, weekday middle |
|---|---|---|---|---|---|---|
| US stock | 50 | 2.30 | 0.51 | 1.45 | 26%/80%/74% | 3.0x |
| US ETF | 8 | 1.92 | 0.20 | 1.43 | 44%/89%/83% | 3.0x |
| ADR | 6 | 2.21 | 0.20 | 1.87 | 19%/89%/77% | 3.0x |
| Asia stock | 9 | 2.95 | 0.93 | 4.49 | 9%/61%/43% | 3.0x |
| index | 4 | 1.21 | 0.15 | 0.55 | 55%/95%/81% | 3.2x |
| commodity | 8 | 1.05 | 0.05 | 1.02 | 38%/99%/88% | 3.0x |
| currency | 3 | 0.00 | 0.20 | 0.00 | 100%/100%/100% | 21.1x |
| newer listing | 45 | 3.98 | 1.27 | 3.06 | 38%/79%/71% | 3.0x |

### Alerts a weekday by New York half hour (Table A's bars)

| half hour | current rule | floor + cooldown | floor + cooldown, grouped pushes |
|---|---|---|---|
| 00:00 | 2.41 | 1.79 | 1.76 |
| 00:30 | 2.79 | 1.82 | 1.79 |
| 01:00 | 2.24 | 1.85 | 1.76 |
| 01:30 | 1.56 | 1.21 | 1.21 |
| 02:00 | 2.29 | 1.91 | 1.82 |
| 02:30 | 2.82 | 2.0 | 2.0 |
| 03:00 | 4.68 | 2.74 | 2.59 |
| 03:30 | 3.71 | 2.65 | 2.5 |
| 04:00 | 14.65 | 4.21 | 3.85 |
| 04:30 | 4.44 | 2.85 | 2.65 |
| 05:00 | 4.71 | 2.94 | 2.47 |
| 05:30 | 2.53 | 2.15 | 2.15 |
| 06:00 | 3.82 | 3.06 | 2.88 |
| 06:30 | 4.53 | 3.59 | 3.03 |
| 07:00 | 7.53 | 4.41 | 3.59 |
| 07:30 | 6.32 | 4.5 | 2.85 |
| 08:00 | 4.65 | 2.88 | 2.59 |
| 08:30 | 14.09 | 8.71 | 3.68 |
| 09:00 | 12.82 | 4.29 | 4.15 |
| 09:30 | 94.68 | 3.12 | 2.76 |
| 10:00 | 20.03 | 2.12 | 1.97 |
| 10:30 | 7.26 | 2.38 | 1.65 |
| 11:00 | 2.12 | 1.41 | 1.41 |
| 11:30 | 1.94 | 1.5 | 1.09 |
| 12:00 | 1.91 | 1.53 | 1.47 |
| 12:30 | 1.21 | 1.12 | 1.12 |
| 13:00 | 0.91 | 0.82 | 0.82 |
| 13:30 | 0.94 | 0.82 | 0.68 |
| 14:00 | 1.82 | 1.59 | 1.12 |
| 14:30 | 1.62 | 1.41 | 1.21 |
| 15:00 | 2.65 | 2.38 | 1.65 |
| 15:30 | 5.88 | 3.53 | 2.71 |
| 16:00 | 7.29 | 5.76 | 4.09 |
| 16:30 | 2.59 | 2.24 | 1.82 |
| 17:00 | 2.47 | 2.06 | 1.62 |
| 17:30 | 2.85 | 2.32 | 2.12 |
| 18:00 | 5.5 | 3.18 | 2.47 |
| 18:30 | 2.79 | 2.06 | 2.06 |
| 19:00 | 7.44 | 2.38 | 2.38 |
| 19:30 | 3.35 | 2.03 | 2.03 |
| 20:00 | 12.09 | 3.15 | 2.88 |
| 20:30 | 11.47 | 2.5 | 2.44 |
| 21:00 | 6.68 | 3.09 | 3.06 |
| 21:30 | 5.12 | 2.68 | 2.24 |
| 22:00 | 3.26 | 2.32 | 2.24 |
| 22:30 | 4.32 | 3.32 | 2.12 |
| 23:00 | 1.59 | 1.32 | 1.32 |
| 23:30 | 1.32 | 1.06 | 1.06 |

### POST-HOC 1a: the time-of-day dial (Table A's bars)

Line = max(0.75%, 3 x recent range, m x this half hour's norm). 'Pushes' = after the 30-minute cooldown and the grouping. The first column is the rule as it runs today.

| | current rule | m = 1 | m = 1.5 | m = 2 | m = 3 |
|---|---|---|---|---|---|
| a weekday: alerts a day | 325.7 | 279.2 | 226.7 | 186.9 | 136.8 |
| a weekday: pushes a day | 171.1 | 166.6 | 153.0 | 135.4 | 104.9 |
| a Saturday: alerts a day | 80.0 | 79.8 | 79.0 | 78.2 | 74.6 |
| a Saturday: pushes a day | 61.6 | 61.6 | 60.8 | 60.0 | 57.0 |
| a Sunday: alerts a day | 247.0 | 215.8 | 175.8 | 150.6 | 122.4 |
| a Sunday: pushes a day | 133.0 | 125.4 | 112.6 | 102.4 | 86.0 |
| weekday pushes: middle day / busy day (p90) / busiest | 174/199/216 | 167/196/215 | 152/184/206 | 134/164/194 | 104/130/169 |
| 04:00-04:29 NY: alerts / pushes a weekday | 14.6 / 8.6 | 14.1 / 8.5 | 12.1 / 7.5 | 9.3 / 6.2 | 4.6 / 3.9 |
| 08:30-08:59 NY: alerts / pushes a weekday | 14.1 / 5.3 | 14.1 / 5.3 | 13.9 / 5.2 | 12.9 / 4.9 | 9.0 / 3.7 |
| 09:30-09:59 NY: alerts / pushes a weekday | 94.7 / 16.1 | 56.3 / 13.8 | 24.6 / 10.2 | 10.6 / 6.2 | 3.3 / 2.8 |
| 20:00-20:29 NY: alerts / pushes a weekday | 12.1 / 7.6 | 10.7 / 6.8 | 8.1 / 5.4 | 5.8 / 4.4 | 3.5 / 2.9 |
| busiest weekday half hour (alerts) | 09:30 NY 29.1% | 09:30 NY 20.2% | 09:30 NY 10.8% | 08:30 NY 6.9% | 08:30 NY 6.6% |

### POST-HOC 1b: the time-of-day dial (with the per-symbol floor, Table B's bars)

Line = max(1 stress bar, 3 x recent range, m x this half hour's norm). 'Pushes' = after the 30-minute cooldown and the grouping. The first column is the rule as it runs today.

| | current rule | m = 1 | m = 1.5 | m = 2 | m = 3 |
|---|---|---|---|---|---|
| a weekday: alerts a day | 282.2 | 125.8 | 90.7 | 70.0 | 52.4 |
| a weekday: pushes a day | 151.4 | 72.4 | 63.9 | 54.1 | 41.8 |
| a Saturday: alerts a day | 54.5 | 17.5 | 17.5 | 17.5 | 17.2 |
| a Saturday: pushes a day | 43.2 | 16.5 | 16.5 | 16.5 | 16.5 |
| a Sunday: alerts a day | 224.0 | 61.2 | 52.0 | 41.8 | 32.0 |
| a Sunday: pushes a day | 127.2 | 47.8 | 42.2 | 36.5 | 30.8 |
| weekday pushes: middle day / busy day (p90) / busiest | 162/174/204 | 72/94/121 | 62/88/110 | 54/79/98 | 38/68/83 |
| 04:00-04:29 NY: alerts / pushes a weekday | 8.6 / 6.5 | 1.4 / 1.4 | 1.4 / 1.4 | 1.2 / 1.2 | 1.2 / 1.2 |
| 08:30-08:59 NY: alerts / pushes a weekday | 10.4 / 5.1 | 4.5 / 2.5 | 4.4 / 2.4 | 4.1 / 2.2 | 3.1 / 1.8 |
| 09:30-09:59 NY: alerts / pushes a weekday | 86.7 / 15.8 | 45.6 / 13.2 | 17.9 / 8.9 | 7.7 / 5.2 | 1.9 / 1.8 |
| 20:00-20:29 NY: alerts / pushes a weekday | 8.2 / 6.4 | 3.3 / 3.0 | 3.1 / 2.8 | 2.4 / 2.3 | 1.4 / 1.3 |
| busiest weekday half hour (alerts) | 09:30 NY 30.7% | 09:30 NY 36.3% | 09:30 NY 19.8% | 09:30 NY 11.0% | 15:30 NY 7.2% |

### POST-HOC 2: what goes quiet under the stack's line (Table B's bars, before the cooldown)

The current rule's alerts, split by whether the stack's line alerts on the same symbol, direction and bar. 'Bar went' = the furthest the 15m bar got from prevC in the alert's direction (hindsight).

| day group | | alerts a day | bar went, middle | went 2% or more, a day | went 3% or more, a day | went 5% or more, a day |
|---|---|---|---|---|---|---|
| weekday | still alerts | 46.4 | 1.95% | 22.6 | 13.6 | 5.5 |
| weekday | goes quiet | 235.9 | 1.41% | 69.1 | 31.2 | 8.8 |
| Saturday | still alerts | 13.0 | 1.66% | 5.5 | 2.5 | 0.0 |
| Saturday | goes quiet | 41.5 | 1.01% | 1.5 | 0.2 | 0.0 |
| Sunday | still alerts | 25.5 | 1.97% | 12.5 | 6.2 | 1.5 |
| Sunday | goes quiet | 198.5 | 1.14% | 29.8 | 10.5 | 3.5 |

### POST-HOC 3: by kind of symbol, current rule against the stack with its cooldown (Table B's bars)

Alerts a symbol a day. The stack's floor in the last column is the middle symbol's stress 15m bar.

| kind | symbols | weekday: current / stack | Saturday: current / stack | Sunday: current / stack | stack's floor |
|---|---|---|---|---|---|
| US stock | 50 | 2.36 / 0.36 | 0.35 / 0.07 | 1.31 / 0.14 | 1.52% |
| US ETF | 8 | 1.84 / 0.64 | 0.16 / 0.16 | 1.16 / 0.09 | 0.98% |
| ADR | 6 | 2.19 / 0.32 | 0.04 / 0.00 | 1.54 / 0.00 | 1.08% |
| Asia stock | 9 | 2.76 / 0.31 | 0.64 / 0.08 | 4.42 / 0.33 | 1.81% |
| index | 4 | 1.05 / 0.38 | 0.06 / 0.06 | 0.25 / 0.12 | 0.67% |
| commodity | 8 | 1.12 / 0.37 | 0.00 / 0.00 | 0.91 / 0.09 | 0.76% |
| currency | 3 | 0.00 / 1.04 | 0.17 / 1.08 | 0.00 / 1.58 | 0.13% |
| newer listing | 34 | 3.62 / 0.53 | 0.89 / 0.23 | 2.85 / 0.44 | 1.67% |

### Pace: how much of the move arrived in the last minutes (1m bars, current rule)

748 alerts over 3.6 days of 1m bars. Share of the line's distance covered in the last N minutes: 1.0 or more = the whole move came inside that stretch.

| day group | alerts | on the 0.75% floor | minute of the bar, middle | last 1m, middle | last 3m, middle | last 5m, middle | whole move inside 3m | under half inside 5m |
|---|---|---|---|---|---|---|---|---|
| weekday | 489 | 38% | 8 | 0.52 | 0.85 | 0.99 | 44% | 19% |
| Saturday | 42 | 79% | 8 | 1.00 | 1.00 | 1.00 | 69% | 12% |
| Sunday | 217 | 61% | 5 | 0.59 | 1.00 | 1.00 | 52% | 15% |

