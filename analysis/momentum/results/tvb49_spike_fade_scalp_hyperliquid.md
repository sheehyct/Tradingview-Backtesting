# TVB-49 spike fade, scalp view: timed exits and coin groups (hyperliquid)

5364 alerts, 179 coins, 2026-12-01 to 2026-12-18. No costs. Hand entry = the close of the alert minute; fast entry = the alert line. 'in profit / average per trade' in the grids. Ranges are 90% day-block ranges. Definitions: the docstring of spike_fade_scalp.py.

## Coin groups (1m bars: the last ~3.5 days)

| coin group | alerts | coins | typical daily volume of an alerting coin | alerts per coin per day |
|---|---|---|---|---|
| majors | 18 | 3 | $884M | 1.85 |
| liquid alts | 79 | 21 | $7.0M | 1.16 |
| mid alts | 226 | 50 | $1.0M | 1.39 |
| thin alts | 973 | 105 | $0.1M | 2.85 |

## fade UP-spikes (short) (1m bars: the last ~3.5 days)

### by hold

| hold | alerts | in profit | unchanged | average / trade | median | worst 10% went against by | worst 1% | best point (median) | $1,000/trade total | deepest dip | fast entry: in profit | fast avg |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| out at the alert bar's close | 827 | | | | | | | | | | 20% | -0.176% |
| 1 min | 827 | 29% (23%-41%) | 37% | -0.040% (-0.085% to +0.083%) | +0.000% | 0.47% | 1.68% | 0.00% | $-334 | $577 | 31% | -0.222% |
| 2 min | 826 | 34% (27%-44%) | 27% | -0.093% (-0.168% to +0.097%) | +0.000% | 0.83% | 2.53% | 0.04% | $-772 | $1,087 | 32% | -0.275% |
| 3 min | 825 | 39% (29%-47%) | 22% | -0.064% (-0.162% to +0.133%) | +0.000% | 1.00% | 2.58% | 0.08% | $-532 | $953 | 36% | -0.246% |
| 5 min | 825 | 41% (33%-49%) | 17% | -0.068% (-0.186% to +0.122%) | +0.000% | 1.14% | 3.75% | 0.12% | $-561 | $1,085 | 38% | -0.248% |
| 10 min | 825 | 54% (49%-57%) | 10% | +0.060% (+0.003% to +0.197%) | +0.048% | 1.23% | 5.36% | 0.22% | $+498 | $459 | 47% | -0.122% |
| 15 min | 818 | 60% (56%-63%) | 7% | +0.172% (+0.094% to +0.267%) | +0.174% | 1.33% | 5.73% | 0.38% | $+1,409 | $365 | 56% | -0.009% |

### by coin group (hand entry)

| group | alerts | coins | 1 min | 2 min | 3 min | 5 min | 10 min | 15 min | worst 10% against (15 min) | avg range (15 min) |
|---|---|---|---|---|---|---|---|---|---|---|
| majors | 10 | 3 | 50% / -0.057% | 40% / -0.242% | 60% / -0.106% | 60% / -0.039% | 90% / +0.375% | 100% / +0.418% | 1.15% | - |
| liquid alts | 53 | 21 | 36% / -0.125% | 36% / -0.271% | 38% / -0.154% | 51% / -0.024% | 68% / +0.224% | 75% / +0.303% | 1.44% | -0.036% to +0.563% |
| mid alts | 159 | 49 | 36% / -0.049% | 41% / -0.142% | 46% / -0.047% | 47% / -0.062% | 65% / +0.164% | 66% / +0.224% | 1.58% | +0.089% to +0.444% |
| thin alts | 605 | 104 | 27% / -0.030% | 31% / -0.063% | 36% / -0.060% | 39% / -0.074% | 49% / +0.013% | 57% / +0.143% | 1.14% | +0.067% to +0.283% |

### by spike size at the alert minute (hand entry)

| size | alerts | coins | 1 min | 2 min | 3 min | 5 min | 10 min | 15 min | worst 10% against (15 min) | avg range (15 min) |
|---|---|---|---|---|---|---|---|---|---|---|
| 3-4x | 538 | 167 | 32% / -0.013% | 39% / -0.047% | 43% / -0.027% | 46% / -0.034% | 56% / +0.048% | 59% / +0.123% | 1.36% | +0.101% to +0.148% |
| 4-6x | 207 | 115 | 24% / -0.062% | 23% / -0.159% | 32% / -0.085% | 33% / -0.113% | 56% / +0.154% | 66% / +0.323% | 1.18% | +0.072% to +0.589% |
| 6x+ | 79 | 51 | 30% / -0.174% | 27% / -0.246% | 27% / -0.283% | 35% / -0.187% | 38% / -0.097% | 57% / +0.109% | 1.76% | -0.435% to +1.144% |

### by month (hand entry)

| month | alerts | coins | 1 min | 2 min | 3 min | 5 min | 10 min | 15 min | worst 10% against (15 min) | avg range (15 min) |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-12 | 827 | 174 | 29% / -0.040% | 34% / -0.093% | 39% / -0.064% | 41% / -0.068% | 54% / +0.060% | 60% / +0.172% | 1.33% | - |

### the spread across coins (hand entry; no coin is picked)

| hold | coins with 50+ alerts | coins averaging above zero | lowest coin | quarter of coins below | middle coin | quarter of coins above | highest coin |
|---|---|---|---|---|---|---|---|

### coins spiking together, whole 15m bar (added after the first read)

| breadth | alerts | coins | 1 min | 2 min | 3 min | 5 min | 10 min | 15 min | worst 10% against (15 min) | avg range (15 min) |
|---|---|---|---|---|---|---|---|---|---|---|
| lone | 70 | 45 | 34% / +0.069% | 39% / +0.093% | 46% / +0.204% | 56% / +0.360% | 57% / +0.334% | 64% / +0.490% | 1.74% | +0.285% to +0.878% |
| cluster 2-4 | 151 | 78 | 36% / +0.074% | 41% / +0.072% | 46% / +0.111% | 49% / +0.133% | 57% / +0.231% | 60% / +0.306% | 1.89% | +0.164% to +0.563% |
| broad 5+ | 606 | 165 | 27% / -0.081% | 31% / -0.156% | 36% / -0.139% | 38% / -0.168% | 53% / -0.014% | 60% / +0.101% | 1.19% | +0.009% to +0.195% |

### coins already spiking at the alert (added after the first read)

| spiking now | alerts | coins | 1 min | 2 min | 3 min | 5 min | 10 min | 15 min | worst 10% against (15 min) | avg range (15 min) |
|---|---|---|---|---|---|---|---|---|---|---|
| first coin | 135 | 76 | 33% / -0.066% | 37% / -0.048% | 44% / -0.016% | 50% / +0.086% | 52% / +0.142% | 59% / +0.254% | 2.54% | -0.046% to +0.648% |
| 2-4 coins | 136 | 78 | 31% / -0.006% | 36% / -0.017% | 39% / -0.007% | 40% / -0.054% | 55% / +0.062% | 54% / +0.252% | 1.85% | +0.023% to +0.492% |
| 5+ coins | 556 | 164 | 28% / -0.043% | 32% / -0.123% | 37% / -0.090% | 39% / -0.109% | 54% / +0.040% | 62% / +0.132% | 1.17% | +0.115% to +0.144% |

### the $1,000-per-trade book by day (added after the first read)

| hold | days | days the book finished up | middle day | worst day | best day | worst single minute (alerts) |
|---|---|---|---|---|---|---|
| 1 min | 4 | 50% | $-56 | $-326 (2026-12-17) | $+104 (2026-12-15) | $-180 (2026-12-18 14:44 UTC, 78) |
| 2 min | 4 | 50% | $-168 | $-563 (2026-12-18) | $+127 (2026-12-15) | $-486 (2026-12-18 14:44 UTC, 77) |
| 3 min | 4 | 50% | $-72 | $-561 (2026-12-18) | $+173 (2026-12-15) | $-507 (2026-12-18 14:44 UTC, 77) |
| 5 min | 4 | 50% | $-56 | $-628 (2026-12-18) | $+179 (2026-12-16) | $-565 (2026-12-18 14:44 UTC, 77) |
| 10 min | 4 | 75% | $+209 | $-182 (2026-12-17) | $+263 (2026-12-15) | $-246 (2026-12-17 02:30 UTC, 1) |
| 15 min | 4 | 100% | $+298 | $+150 (2026-12-17) | $+663 (2026-12-18) | $-237 (2026-12-17 02:30 UTC, 1) |

## fade DOWN-spikes (buy) (1m bars: the last ~3.5 days)

### by hold

| hold | alerts | in profit | unchanged | average / trade | median | worst 10% went against by | worst 1% | best point (median) | $1,000/trade total | deepest dip | fast entry: in profit | fast avg |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| out at the alert bar's close | 469 | | | | | | | | | | 29% | -0.011% |
| 1 min | 468 | 34% (18%-49%) | 45% | +0.041% (-0.018% to +0.122%) | +0.000% | 0.33% | 1.32% | 0.00% | $+194 | $102 | 41% | +0.031% |
| 2 min | 468 | 38% (22%-53%) | 35% | +0.035% (-0.078% to +0.159%) | +0.000% | 0.50% | 2.33% | 0.00% | $+166 | $146 | 41% | +0.025% |
| 3 min | 466 | 43% (29%-58%) | 29% | +0.038% (-0.099% to +0.183%) | +0.000% | 0.62% | 2.75% | 0.05% | $+179 | $172 | 45% | +0.028% |
| 5 min | 463 | 49% (36%-63%) | 23% | +0.096% (-0.093% to +0.264%) | +0.000% | 0.76% | 4.53% | 0.17% | $+445 | $167 | 50% | +0.085% |
| 10 min | 463 | 52% (35%-66%) | 15% | +0.125% (-0.064% to +0.268%) | +0.055% | 0.83% | 5.76% | 0.26% | $+580 | $139 | 54% | +0.114% |
| 15 min | 463 | 58% (47%-66%) | 11% | +0.128% (-0.052% to +0.276%) | +0.130% | 1.00% | 5.76% | 0.36% | $+595 | $176 | 57% | +0.117% |

### by coin group (hand entry)

| group | alerts | coins | 1 min | 2 min | 3 min | 5 min | 10 min | 15 min | worst 10% against (15 min) | avg range (15 min) |
|---|---|---|---|---|---|---|---|---|---|---|
| majors | 8 | 3 | 75% / +0.036% | 88% / +0.132% | 88% / +0.109% | 100% / +0.371% | 88% / +0.359% | 88% / +0.487% | 0.38% | - |
| liquid alts | 26 | 14 | 81% / +0.105% | 85% / +0.034% | 85% / +0.033% | 81% / +0.198% | 73% / +0.014% | 77% / +0.038% | 1.03% | - |
| mid alts | 67 | 40 | 60% / +0.087% | 58% / +0.116% | 60% / +0.089% | 67% / +0.269% | 72% / +0.277% | 69% / +0.272% | 1.28% | +0.173% to +0.345% |
| thin alts | 367 | 103 | 25% / +0.029% | 31% / +0.019% | 36% / +0.028% | 43% / +0.051% | 47% / +0.100% | 54% / +0.100% | 0.90% | -0.089% to +0.305% |

### by spike size at the alert minute (hand entry)

| size | alerts | coins | 1 min | 2 min | 3 min | 5 min | 10 min | 15 min | worst 10% against (15 min) | avg range (15 min) |
|---|---|---|---|---|---|---|---|---|---|---|
| 3-4x | 319 | 149 | 37% / +0.059% | 44% / +0.091% | 48% / +0.086% | 55% / +0.132% | 58% / +0.198% | 62% / +0.185% | 0.94% | +0.048% to +0.334% |
| 4-6x | 112 | 75 | 36% / +0.045% | 35% / -0.046% | 40% / -0.029% | 48% / +0.076% | 49% / -0.001% | 57% / +0.051% | 1.31% | -0.195% to +0.226% |
| 6x+ | 37 | 20 | 5% / -0.126% | 5% / -0.197% | 11% / -0.163% | 11% / -0.151% | 14% / -0.117% | 27% / -0.123% | 0.84% | -0.670% to +0.061% |

### by month (hand entry)

| month | alerts | coins | 1 min | 2 min | 3 min | 5 min | 10 min | 15 min | worst 10% against (15 min) | avg range (15 min) |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-12 | 468 | 159 | 34% / +0.041% | 38% / +0.035% | 43% / +0.038% | 49% / +0.096% | 52% / +0.125% | 58% / +0.128% | 1.00% | - |

### the spread across coins (hand entry; no coin is picked)

| hold | coins with 50+ alerts | coins averaging above zero | lowest coin | quarter of coins below | middle coin | quarter of coins above | highest coin |
|---|---|---|---|---|---|---|---|

### coins spiking together, whole 15m bar (added after the first read)

| breadth | alerts | coins | 1 min | 2 min | 3 min | 5 min | 10 min | 15 min | worst 10% against (15 min) | avg range (15 min) |
|---|---|---|---|---|---|---|---|---|---|---|
| lone | 78 | 44 | 26% / +0.043% | 29% / -0.046% | 31% / -0.053% | 44% / -0.090% | 47% / +0.066% | 49% / -0.051% | 2.17% | -0.598% to +0.196% |
| cluster 2-4 | 110 | 71 | 21% / -0.063% | 24% / -0.180% | 28% / -0.183% | 37% / -0.060% | 39% / -0.049% | 44% / -0.083% | 1.31% | -0.167% to +0.018% |
| broad 5+ | 280 | 137 | 42% / +0.082% | 47% / +0.143% | 53% / +0.152% | 56% / +0.211% | 59% / +0.212% | 66% / +0.264% | 0.69% | +0.070% to +0.512% |

### coins already spiking at the alert (added after the first read)

| spiking now | alerts | coins | 1 min | 2 min | 3 min | 5 min | 10 min | 15 min | worst 10% against (15 min) | avg range (15 min) |
|---|---|---|---|---|---|---|---|---|---|---|
| first coin | 125 | 65 | 25% / -0.003% | 29% / -0.127% | 33% / -0.127% | 39% / -0.137% | 40% / -0.056% | 43% / -0.148% | 2.08% | -0.409% to +0.022% |
| 2-4 coins | 102 | 67 | 16% / -0.046% | 19% / -0.090% | 23% / -0.096% | 36% / +0.002% | 39% / +0.024% | 43% / +0.014% | 1.05% | -0.038% to +0.105% |
| 5+ coins | 241 | 132 | 47% / +0.102% | 52% / +0.173% | 58% / +0.182% | 60% / +0.257% | 64% / +0.262% | 71% / +0.320% | 0.68% | +0.119% to +0.611% |

### the $1,000-per-trade book by day (added after the first read)

| hold | days | days the book finished up | middle day | worst day | best day | worst single minute (alerts) |
|---|---|---|---|---|---|---|
| 1 min | 4 | 50% | $-1 | $-33 (2026-12-17) | $+228 (2026-12-16) | $-51 (2026-12-17 23:38 UTC, 20) |
| 2 min | 4 | 25% | $-47 | $-85 (2026-12-18) | $+346 (2026-12-16) | $-53 (2026-12-17 11:18 UTC, 1) |
| 3 min | 4 | 25% | $-32 | $-142 (2026-12-18) | $+386 (2026-12-16) | $-64 (2026-12-18 08:28 UTC, 1) |
| 5 min | 4 | 50% | $+27 | $-159 (2026-12-18) | $+550 (2026-12-16) | $-100 (2026-12-18 00:23 UTC, 1) |
| 10 min | 4 | 75% | $+32 | $-96 (2026-12-15) | $+612 (2026-12-16) | $-62 (2026-12-18 08:28 UTC, 1) |
| 15 min | 4 | 75% | $+39 | $-94 (2026-12-15) | $+611 (2026-12-16) | $-58 (2026-12-18 08:28 UTC, 1) |

## Coin groups (5m bars: the ~2 weeks before; hand entry up to 5 minutes late)

| coin group | alerts | coins | typical daily volume of an alerting coin | alerts per coin per day |
|---|---|---|---|---|
| majors | 54 | 3 | $1,002M | 1.30 |
| liquid alts | 298 | 24 | $8.3M | 0.89 |
| mid alts | 837 | 54 | $1.0M | 1.12 |
| thin alts | 2879 | 108 | $0.1M | 1.92 |

## fade UP-spikes (short) (5m bars: the ~2 weeks before; hand entry up to 5 minutes late)

### by hold

| hold | alerts | in profit | unchanged | average / trade | median | worst 10% went against by | worst 1% | best point (median) | $1,000/trade total | deepest dip | fast entry: in profit | fast avg |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| out at the alert bar's close | 1936 | | | | | | | | | | 39% | -0.098% |
| 5 min | 1936 | 50% (47%-53%) | 16% | +0.090% (+0.025% to +0.147%) | +0.007% | 0.96% | 4.61% | 0.20% | $+1,741 | $510 | 53% | -0.004% |
| 10 min | 1936 | 54% (49%-59%) | 11% | +0.050% (-0.035% to +0.131%) | +0.082% | 1.36% | 8.04% | 0.32% | $+966 | $972 | 55% | -0.046% |
| 15 min | 1936 | 54% (49%-60%) | 9% | +0.087% (-0.027% to +0.208%) | +0.080% | 1.62% | 9.80% | 0.40% | $+1,675 | $1,226 | 55% | -0.009% |

### by coin group (hand entry)

| group | alerts | coins | 5 min | 10 min | 15 min | worst 10% against (15 min) | avg range (15 min) |
|---|---|---|---|---|---|---|---|
| majors | 22 | 3 | 59% / +0.227% | 68% / +0.285% | 86% / +0.378% | 0.84% | - |
| liquid alts | 147 | 23 | 65% / +0.168% | 65% / +0.171% | 62% / +0.204% | 1.45% | -0.037% to +0.455% |
| mid alts | 391 | 54 | 57% / +0.088% | 60% / +0.124% | 55% / +0.173% | 1.88% | +0.032% to +0.336% |
| thin alts | 1376 | 106 | 47% / +0.080% | 51% / +0.012% | 53% / +0.045% | 1.58% | -0.101% to +0.166% |

### by spike size at the alert minute (hand entry)

| size | alerts | coins | 5 min | 10 min | 15 min | worst 10% against (15 min) | avg range (15 min) |
|---|---|---|---|---|---|---|---|
| 3-4x | 1288 | 179 | 52% / +0.069% | 57% / +0.101% | 56% / +0.127% | 1.41% | -0.003% to +0.268% |
| 4-6x | 483 | 155 | 52% / +0.169% | 52% / +0.005% | 55% / +0.029% | 1.87% | -0.220% to +0.211% |
| 6x+ | 162 | 59 | 37% / +0.025% | 39% / -0.223% | 42% / -0.060% | 3.34% | -0.521% to +0.359% |

### by month (hand entry)

| month | alerts | coins | 5 min | 10 min | 15 min | worst 10% against (15 min) | avg range (15 min) |
|---|---|---|---|---|---|---|---|
| 2026-12 | 1936 | 179 | 50% / +0.090% | 54% / +0.050% | 54% / +0.087% | 1.62% | - |

### the spread across coins (hand entry; no coin is picked)

| hold | coins with 50+ alerts | coins averaging above zero | lowest coin | quarter of coins below | middle coin | quarter of coins above | highest coin |
|---|---|---|---|---|---|---|---|
| 5 min | 2 | 2 (100%) | +0.062% | +0.065% | +0.069% | +0.072% | +0.076% |
| 10 min | 2 | 2 (100%) | +0.058% | +0.072% | +0.086% | +0.101% | +0.115% |
| 15 min | 2 | 2 (100%) | +0.042% | +0.062% | +0.083% | +0.103% | +0.123% |

### coins spiking together, whole 15m bar (added after the first read)

| breadth | alerts | coins | 5 min | 10 min | 15 min | worst 10% against (15 min) | avg range (15 min) |
|---|---|---|---|---|---|---|---|
| lone | 365 | 100 | 47% / +0.025% | 48% / -0.012% | 51% / -0.044% | 2.80% | -0.315% to +0.193% |
| cluster 2-4 | 512 | 138 | 45% / +0.116% | 47% / -0.065% | 50% / -0.031% | 2.71% | -0.233% to +0.150% |
| broad 5+ | 1059 | 175 | 54% / +0.100% | 59% / +0.127% | 57% / +0.189% | 0.94% | +0.015% to +0.412% |

### coins already spiking at the alert (added after the first read)

| spiking now | alerts | coins | 5 min | 10 min | 15 min | worst 10% against (15 min) | avg range (15 min) |
|---|---|---|---|---|---|---|---|
| first coin | 500 | 115 | 45% / +0.035% | 47% / -0.016% | 49% / -0.033% | 2.76% | -0.277% to +0.189% |
| 2-4 coins | 469 | 137 | 45% / +0.073% | 46% / -0.103% | 51% / -0.033% | 2.65% | -0.290% to +0.186% |
| 5+ coins | 967 | 173 | 56% / +0.127% | 61% / +0.158% | 59% / +0.206% | 0.89% | +0.012% to +0.475% |

### the $1,000-per-trade book by day (added after the first read)

| hold | days | days the book finished up | middle day | worst day | best day | worst single minute (alerts) |
|---|---|---|---|---|---|---|
| 5 min | 15 | 73% | $+125 | $-192 (2026-12-15) | $+684 (2026-12-03) | $-209 (2026-12-12 13:50 UTC, 3) |
| 10 min | 15 | 67% | $+74 | $-373 (2026-12-15) | $+696 (2026-12-03) | $-354 (2026-12-09 01:50 UTC, 2) |
| 15 min | 15 | 53% | $+153 | $-335 (2026-12-05) | $+1,233 (2026-12-03) | $-355 (2026-12-12 13:40 UTC, 1) |

## fade DOWN-spikes (buy) (5m bars: the ~2 weeks before; hand entry up to 5 minutes late)

### by hold

| hold | alerts | in profit | unchanged | average / trade | median | worst 10% went against by | worst 1% | best point (median) | $1,000/trade total | deepest dip | fast entry: in profit | fast avg |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| out at the alert bar's close | 2132 | | | | | | | | | | 37% | -0.552% |
| 5 min | 2132 | 63% (52%-70%) | 13% | +0.667% (+0.203% to +1.128%) | +0.198% | 0.78% | 6.07% | 0.40% | $+14,212 | $1,123 | 58% | +0.098% |
| 10 min | 2132 | 63% (53%-71%) | 10% | +0.708% (+0.125% to +1.287%) | +0.216% | 1.16% | 7.40% | 0.51% | $+15,087 | $976 | 57% | +0.137% |
| 15 min | 2132 | 57% (48%-67%) | 8% | +0.721% (+0.057% to +1.511%) | +0.153% | 1.61% | 7.87% | 0.57% | $+15,368 | $1,098 | 53% | +0.149% |

### by coin group (hand entry)

| group | alerts | coins | 5 min | 10 min | 15 min | worst 10% against (15 min) | avg range (15 min) |
|---|---|---|---|---|---|---|---|
| majors | 32 | 3 | 53% / +0.353% | 56% / +0.503% | 41% / +0.393% | 1.38% | -0.332% to +1.339% |
| liquid alts | 151 | 24 | 73% / +1.132% | 72% / +1.216% | 58% / +1.227% | 1.55% | -0.154% to +2.608% |
| mid alts | 446 | 54 | 73% / +0.937% | 69% / +1.009% | 61% / +1.086% | 2.08% | +0.073% to +2.154% |
| thin alts | 1503 | 108 | 59% / +0.546% | 61% / +0.571% | 57% / +0.568% | 1.51% | +0.054% to +1.193% |

### by spike size at the alert minute (hand entry)

| size | alerts | coins | 5 min | 10 min | 15 min | worst 10% against (15 min) | avg range (15 min) |
|---|---|---|---|---|---|---|---|
| 3-4x | 1194 | 178 | 61% / +0.406% | 60% / +0.346% | 57% / +0.317% | 1.75% | +0.105% to +0.567% |
| 4-6x | 617 | 169 | 65% / +0.997% | 66% / +1.157% | 57% / +1.403% | 1.28% | -0.120% to +2.993% |
| 6x+ | 315 | 163 | 69% / +1.021% | 70% / +1.212% | 62% / +0.930% | 1.37% | -0.024% to +1.307% |

### by month (hand entry)

| month | alerts | coins | 5 min | 10 min | 15 min | worst 10% against (15 min) | avg range (15 min) |
|---|---|---|---|---|---|---|---|
| 2026-12 | 2132 | 179 | 63% / +0.667% | 63% / +0.708% | 57% / +0.721% | 1.61% | - |

### the spread across coins (hand entry; no coin is picked)

| hold | coins with 50+ alerts | coins averaging above zero | lowest coin | quarter of coins below | middle coin | quarter of coins above | highest coin |
|---|---|---|---|---|---|---|---|
| 5 min | 2 | 1 (50%) | -0.102% | -0.060% | -0.017% | +0.026% | +0.069% |
| 10 min | 2 | 1 (50%) | -0.014% | +0.028% | +0.069% | +0.110% | +0.151% |
| 15 min | 2 | 2 (100%) | +0.035% | +0.044% | +0.053% | +0.062% | +0.071% |

### coins spiking together, whole 15m bar (added after the first read)

| breadth | alerts | coins | 5 min | 10 min | 15 min | worst 10% against (15 min) | avg range (15 min) |
|---|---|---|---|---|---|---|---|
| lone | 302 | 86 | 38% / +0.032% | 40% / -0.085% | 40% / -0.140% | 1.24% | -0.402% to +0.076% |
| cluster 2-4 | 315 | 93 | 42% / +0.113% | 48% / +0.094% | 47% / +0.130% | 1.43% | -0.010% to +0.318% |
| broad 5+ | 1515 | 179 | 72% / +0.908% | 71% / +0.993% | 63% / +1.015% | 1.67% | +0.058% to +2.123% |

### coins already spiking at the alert (added after the first read)

| spiking now | alerts | coins | 5 min | 10 min | 15 min | worst 10% against (15 min) | avg range (15 min) |
|---|---|---|---|---|---|---|---|
| first coin | 391 | 97 | 37% / +0.027% | 38% / -0.093% | 39% / -0.138% | 1.52% | -0.349% to +0.044% |
| 2-4 coins | 287 | 101 | 44% / +0.066% | 52% / +0.115% | 51% / +0.177% | 1.23% | +0.021% to +0.409% |
| 5+ coins | 1454 | 179 | 74% / +0.957% | 72% / +1.040% | 64% / +1.059% | 1.65% | +0.082% to +2.140% |

### the $1,000-per-trade book by day (added after the first read)

| hold | days | days the book finished up | middle day | worst day | best day | worst single minute (alerts) |
|---|---|---|---|---|---|---|
| 5 min | 15 | 80% | $+117 | $-119 (2026-12-02) | $+8,718 (2026-12-04) | $-1,118 (2026-12-04 22:40 UTC, 13) |
| 10 min | 15 | 80% | $+148 | $-250 (2026-12-02) | $+10,999 (2026-12-04) | $-954 (2026-12-04 22:40 UTC, 13) |
| 15 min | 15 | 73% | $+117 | $-352 (2026-12-14) | $+13,139 (2026-12-04) | $-922 (2026-12-04 22:40 UTC, 13) |

