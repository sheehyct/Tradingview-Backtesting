# TVB-49 deployment check: the spike fade on MyFundedPerps, after costs

6275 alerts on the 34 crypto perps MFP lists (all filled off Binance), Binance 1m bars, June to December 2026. Definitions and sources: the docstring of spike_fade_costs.py. Not modeled: latency, the two-check limit rule, size past the top of book.

## The spread at a spike, in price ticks (estimated from the trade tape)

119 alerts in 80 sampled coin-days, 30 coins. 1.0 = the calm one-tick spread MFP quotes.

| moment | side | measured | middle | average | 3 in 4 at or under | 9 in 10 at or under |
|---|---|---|---|---|---|---|
| calm, 30 min before | up | 61 | 1.00 | 1.05 | 1.00 | 1.00 |
| calm, 30 min before | down | 53 | 1.00 | 1.02 | 1.00 | 1.00 |
| the close of the alert minute | up | 62 | 1.00 | 1.60 | 1.00 | 2.90 |
| the close of the alert minute | down | 57 | 1.00 | 1.95 | 1.00 | 2.85 |
| 1 min after entry | up | 62 | 1.00 | 1.38 | 1.00 | 1.50 |
| 1 min after entry | down | 57 | 1.00 | 1.58 | 1.00 | 1.85 |
| 2 min after entry | up | 62 | 1.00 | 1.34 | 1.00 | 1.73 |
| 2 min after entry | down | 56 | 1.00 | 1.43 | 1.00 | 2.00 |
| 3 min after entry | up | 62 | 1.00 | 1.23 | 1.00 | 1.72 |
| 3 min after entry | down | 56 | 1.00 | 1.17 | 1.00 | 1.00 |
| 5 min after entry | up | 62 | 1.00 | 1.17 | 1.00 | 1.00 |
| 5 min after entry | down | 57 | 1.00 | 1.10 | 1.00 | 1.00 |
| 10 min after entry | up | 62 | 1.00 | 1.13 | 1.00 | 1.00 |
| 10 min after entry | down | 56 | 1.00 | 1.18 | 1.00 | 1.00 |
| 15 min after entry | up | 62 | 1.00 | 1.13 | 1.00 | 1.50 |
| 15 min after entry | down | 56 | 1.00 | 1.15 | 1.00 | 1.00 |

One tick is 0.012% of price at the middle alert (0.004% to 0.018% for the middle half).

## All 34 listed coins: MFP Reduced Fees, measured spread

### fade UP-spikes (short)

| hold | alerts | market entry: gross | spread | commission | NET avg / trade | in profit after costs | net $1,000/trade total | limit at the line: gross | spread | NET avg | in profit after costs |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 min | 2846 | -0.011% | -0.022% | -0.020% | -0.053% | 46% | $-1,504 | -0.001% | -0.010% | -0.031% | 51% |
| 2 min | 2846 | -0.024% | -0.022% | -0.020% | -0.065% | 48% | $-1,862 | -0.014% | -0.010% | -0.044% | 53% |
| 3 min | 2846 | -0.030% | -0.021% | -0.020% | -0.071% | 49% | $-2,032 | -0.021% | -0.009% | -0.050% | 55% |
| 5 min | 2846 | -0.024% | -0.021% | -0.020% | -0.064% | 51% | $-1,832 | -0.014% | -0.009% | -0.043% | 55% |
| 10 min | 2846 | +0.008% | -0.020% | -0.020% | -0.032% | 57% | $-907 | +0.018% | -0.008% | -0.010% | 59% |
| 15 min | 2846 | -0.020% | -0.020% | -0.020% | -0.061% | 55% | $-1,727 | -0.011% | -0.008% | -0.039% | 57% |

### fade DOWN-spikes (buy)

| hold | alerts | market entry: gross | spread | commission | NET avg / trade | in profit after costs | net $1,000/trade total | limit at the line: gross | spread | NET avg | in profit after costs |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 min | 3429 | -0.014% | -0.027% | -0.020% | -0.062% | 51% | $-2,116 | +0.021% | -0.012% | -0.012% | 61% |
| 2 min | 3429 | -0.021% | -0.026% | -0.020% | -0.067% | 52% | $-2,288 | +0.014% | -0.011% | -0.017% | 60% |
| 3 min | 3429 | +0.054% | -0.024% | -0.020% | +0.010% | 55% | $+338 | +0.087% | -0.009% | +0.058% | 60% |
| 5 min | 3429 | +0.050% | -0.024% | -0.020% | +0.006% | 55% | $+214 | +0.083% | -0.008% | +0.054% | 60% |
| 10 min | 3429 | +0.084% | -0.024% | -0.020% | +0.039% | 56% | $+1,351 | +0.117% | -0.009% | +0.087% | 61% |
| 15 min | 3429 | +0.078% | -0.024% | -0.020% | +0.034% | 57% | $+1,182 | +0.111% | -0.009% | +0.082% | 61% |

## All 34 listed coins: MFP Reduced Fees, one-tick spread floor

### fade UP-spikes (short)

| hold | alerts | market entry: gross | spread | commission | NET avg / trade | in profit after costs | net $1,000/trade total | limit at the line: gross | spread | NET avg | in profit after costs |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 min | 2846 | -0.011% | -0.015% | -0.020% | -0.046% | 47% | $-1,297 | -0.001% | -0.007% | -0.028% | 51% |
| 2 min | 2846 | -0.024% | -0.015% | -0.020% | -0.058% | 49% | $-1,664 | -0.014% | -0.007% | -0.041% | 53% |
| 3 min | 2846 | -0.030% | -0.015% | -0.020% | -0.065% | 50% | $-1,857 | -0.021% | -0.007% | -0.048% | 55% |
| 5 min | 2846 | -0.024% | -0.015% | -0.020% | -0.059% | 52% | $-1,669 | -0.014% | -0.007% | -0.042% | 55% |
| 10 min | 2846 | +0.008% | -0.015% | -0.020% | -0.026% | 57% | $-753 | +0.018% | -0.007% | -0.009% | 59% |
| 15 min | 2846 | -0.020% | -0.015% | -0.020% | -0.055% | 55% | $-1,573 | -0.011% | -0.007% | -0.038% | 58% |

### fade DOWN-spikes (buy)

| hold | alerts | market entry: gross | spread | commission | NET avg / trade | in profit after costs | net $1,000/trade total | limit at the line: gross | spread | NET avg | in profit after costs |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 min | 3429 | -0.014% | -0.015% | -0.020% | -0.050% | 53% | $-1,710 | +0.021% | -0.008% | -0.007% | 61% |
| 2 min | 3429 | -0.021% | -0.015% | -0.020% | -0.056% | 53% | $-1,921 | +0.014% | -0.008% | -0.014% | 61% |
| 3 min | 3429 | +0.054% | -0.015% | -0.020% | +0.019% | 55% | $+636 | +0.087% | -0.008% | +0.060% | 60% |
| 5 min | 3429 | +0.050% | -0.015% | -0.020% | +0.014% | 55% | $+491 | +0.083% | -0.008% | +0.055% | 60% |
| 10 min | 3429 | +0.084% | -0.015% | -0.020% | +0.048% | 57% | $+1,650 | +0.117% | -0.008% | +0.089% | 61% |
| 15 min | 3429 | +0.078% | -0.015% | -0.020% | +0.043% | 57% | $+1,474 | +0.111% | -0.008% | +0.083% | 61% |

## All 34 listed coins: MFP standard, measured spread

### fade UP-spikes (short)

| hold | alerts | market entry: gross | spread | commission | NET avg / trade | in profit after costs | net $1,000/trade total | limit at the line: gross | spread | NET avg | in profit after costs |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 min | 2846 | -0.011% | -0.022% | -0.060% | -0.093% | 39% | $-2,642 | -0.001% | -0.010% | -0.071% | 46% |
| 2 min | 2846 | -0.024% | -0.022% | -0.060% | -0.105% | 42% | $-3,001 | -0.014% | -0.010% | -0.084% | 48% |
| 3 min | 2846 | -0.030% | -0.021% | -0.060% | -0.111% | 44% | $-3,170 | -0.021% | -0.009% | -0.090% | 50% |
| 5 min | 2846 | -0.024% | -0.021% | -0.060% | -0.104% | 48% | $-2,971 | -0.014% | -0.009% | -0.083% | 52% |
| 10 min | 2846 | +0.008% | -0.020% | -0.060% | -0.072% | 54% | $-2,045 | +0.018% | -0.008% | -0.050% | 56% |
| 15 min | 2846 | -0.020% | -0.020% | -0.060% | -0.101% | 52% | $-2,865 | -0.011% | -0.008% | -0.079% | 55% |

### fade DOWN-spikes (buy)

| hold | alerts | market entry: gross | spread | commission | NET avg / trade | in profit after costs | net $1,000/trade total | limit at the line: gross | spread | NET avg | in profit after costs |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 min | 3429 | -0.014% | -0.027% | -0.060% | -0.102% | 44% | $-3,488 | +0.021% | -0.012% | -0.052% | 56% |
| 2 min | 3429 | -0.021% | -0.026% | -0.060% | -0.107% | 47% | $-3,659 | +0.014% | -0.011% | -0.057% | 57% |
| 3 min | 3429 | +0.054% | -0.024% | -0.060% | -0.030% | 50% | $-1,034 | +0.087% | -0.009% | +0.018% | 57% |
| 5 min | 3429 | +0.050% | -0.024% | -0.060% | -0.034% | 52% | $-1,158 | +0.083% | -0.008% | +0.014% | 57% |
| 10 min | 3429 | +0.084% | -0.024% | -0.060% | -0.001% | 53% | $-21 | +0.117% | -0.009% | +0.047% | 58% |
| 15 min | 3429 | +0.078% | -0.024% | -0.060% | -0.006% | 54% | $-189 | +0.111% | -0.009% | +0.042% | 59% |

## Listed alts (without BTC, ETH, SOL): MFP Reduced Fees, measured spread

### fade UP-spikes (short)

| hold | alerts | market entry: gross | spread | commission | NET avg / trade | in profit after costs | net $1,000/trade total | limit at the line: gross | spread | NET avg | in profit after costs |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 min | 2523 | -0.005% | -0.024% | -0.020% | -0.050% | 45% | $-1,254 | +0.004% | -0.011% | -0.028% | 51% |
| 2 min | 2523 | -0.019% | -0.024% | -0.020% | -0.063% | 48% | $-1,591 | -0.010% | -0.011% | -0.041% | 53% |
| 3 min | 2523 | -0.027% | -0.023% | -0.020% | -0.070% | 49% | $-1,777 | -0.018% | -0.010% | -0.048% | 55% |
| 5 min | 2523 | -0.024% | -0.023% | -0.020% | -0.067% | 52% | $-1,681 | -0.015% | -0.010% | -0.045% | 55% |
| 10 min | 2523 | +0.008% | -0.022% | -0.020% | -0.034% | 57% | $-860 | +0.017% | -0.009% | -0.012% | 59% |
| 15 min | 2523 | -0.020% | -0.022% | -0.020% | -0.062% | 55% | $-1,571 | -0.011% | -0.009% | -0.040% | 57% |

### fade DOWN-spikes (buy)

| hold | alerts | market entry: gross | spread | commission | NET avg / trade | in profit after costs | net $1,000/trade total | limit at the line: gross | spread | NET avg | in profit after costs |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 min | 3082 | -0.018% | -0.030% | -0.020% | -0.068% | 50% | $-2,090 | +0.017% | -0.013% | -0.017% | 60% |
| 2 min | 3082 | -0.025% | -0.028% | -0.020% | -0.074% | 52% | $-2,277 | +0.009% | -0.012% | -0.023% | 61% |
| 3 min | 3082 | +0.052% | -0.026% | -0.020% | +0.006% | 55% | $+182 | +0.085% | -0.010% | +0.056% | 61% |
| 5 min | 3082 | +0.051% | -0.026% | -0.020% | +0.005% | 55% | $+164 | +0.084% | -0.009% | +0.054% | 61% |
| 10 min | 3082 | +0.087% | -0.026% | -0.020% | +0.041% | 57% | $+1,265 | +0.120% | -0.010% | +0.090% | 61% |
| 15 min | 3082 | +0.088% | -0.026% | -0.020% | +0.042% | 57% | $+1,286 | +0.120% | -0.010% | +0.090% | 61% |

## Listed alts (without BTC, ETH, SOL): MFP Reduced Fees, one-tick spread floor

### fade UP-spikes (short)

| hold | alerts | market entry: gross | spread | commission | NET avg / trade | in profit after costs | net $1,000/trade total | limit at the line: gross | spread | NET avg | in profit after costs |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 min | 2523 | -0.005% | -0.016% | -0.020% | -0.042% | 47% | $-1,052 | +0.004% | -0.008% | -0.025% | 52% |
| 2 min | 2523 | -0.019% | -0.016% | -0.020% | -0.055% | 48% | $-1,398 | -0.010% | -0.008% | -0.038% | 53% |
| 3 min | 2523 | -0.027% | -0.016% | -0.020% | -0.064% | 49% | $-1,607 | -0.018% | -0.008% | -0.047% | 55% |
| 5 min | 2523 | -0.024% | -0.016% | -0.020% | -0.060% | 52% | $-1,521 | -0.015% | -0.008% | -0.043% | 55% |
| 10 min | 2523 | +0.008% | -0.016% | -0.020% | -0.028% | 57% | $-710 | +0.017% | -0.008% | -0.011% | 59% |
| 15 min | 2523 | -0.020% | -0.016% | -0.020% | -0.056% | 55% | $-1,421 | -0.011% | -0.008% | -0.039% | 57% |

### fade DOWN-spikes (buy)

| hold | alerts | market entry: gross | spread | commission | NET avg / trade | in profit after costs | net $1,000/trade total | limit at the line: gross | spread | NET avg | in profit after costs |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 min | 3082 | -0.018% | -0.017% | -0.020% | -0.055% | 53% | $-1,692 | +0.017% | -0.008% | -0.012% | 61% |
| 2 min | 3082 | -0.025% | -0.017% | -0.020% | -0.062% | 53% | $-1,919 | +0.009% | -0.008% | -0.020% | 61% |
| 3 min | 3082 | +0.052% | -0.017% | -0.020% | +0.015% | 56% | $+474 | +0.085% | -0.008% | +0.057% | 61% |
| 5 min | 3082 | +0.051% | -0.017% | -0.020% | +0.014% | 56% | $+435 | +0.084% | -0.008% | +0.055% | 61% |
| 10 min | 3082 | +0.087% | -0.017% | -0.020% | +0.051% | 57% | $+1,557 | +0.120% | -0.008% | +0.092% | 61% |
| 15 min | 3082 | +0.088% | -0.017% | -0.020% | +0.051% | 58% | $+1,571 | +0.120% | -0.008% | +0.092% | 61% |

## Listed alts (without BTC, ETH, SOL): MFP standard, measured spread

### fade UP-spikes (short)

| hold | alerts | market entry: gross | spread | commission | NET avg / trade | in profit after costs | net $1,000/trade total | limit at the line: gross | spread | NET avg | in profit after costs |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 min | 2523 | -0.005% | -0.024% | -0.060% | -0.090% | 39% | $-2,263 | +0.004% | -0.011% | -0.068% | 46% |
| 2 min | 2523 | -0.019% | -0.024% | -0.060% | -0.103% | 42% | $-2,600 | -0.010% | -0.011% | -0.081% | 47% |
| 3 min | 2523 | -0.027% | -0.023% | -0.060% | -0.110% | 44% | $-2,786 | -0.018% | -0.010% | -0.088% | 50% |
| 5 min | 2523 | -0.024% | -0.023% | -0.060% | -0.107% | 48% | $-2,690 | -0.015% | -0.010% | -0.085% | 52% |
| 10 min | 2523 | +0.008% | -0.022% | -0.060% | -0.074% | 53% | $-1,869 | +0.017% | -0.009% | -0.052% | 56% |
| 15 min | 2523 | -0.020% | -0.022% | -0.060% | -0.102% | 52% | $-2,580 | -0.011% | -0.009% | -0.080% | 55% |

### fade DOWN-spikes (buy)

| hold | alerts | market entry: gross | spread | commission | NET avg / trade | in profit after costs | net $1,000/trade total | limit at the line: gross | spread | NET avg | in profit after costs |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 min | 3082 | -0.018% | -0.030% | -0.060% | -0.108% | 44% | $-3,323 | +0.017% | -0.013% | -0.057% | 56% |
| 2 min | 3082 | -0.025% | -0.028% | -0.060% | -0.114% | 47% | $-3,510 | +0.009% | -0.012% | -0.063% | 58% |
| 3 min | 3082 | +0.052% | -0.026% | -0.060% | -0.034% | 51% | $-1,050 | +0.085% | -0.010% | +0.016% | 58% |
| 5 min | 3082 | +0.051% | -0.026% | -0.060% | -0.035% | 52% | $-1,069 | +0.084% | -0.009% | +0.014% | 58% |
| 10 min | 3082 | +0.087% | -0.026% | -0.060% | +0.001% | 54% | $+32 | +0.120% | -0.010% | +0.050% | 59% |
| 15 min | 3082 | +0.088% | -0.026% | -0.060% | +0.002% | 55% | $+53 | +0.120% | -0.010% | +0.050% | 59% |

## Added after the first read: day to day (MFP Reduced Fees, measured spread, $1,000 a trade)

| side | entry | hold | NET avg / trade | 90% range (whole days resampled) | days | days up | middle day | worst day | best day | avg without the 5 best days | months up |
|---|---|---|---|---|---|---|---|---|---|---|---|
| fade UP-spikes (short) | market | 3 min | -0.071% | -0.137% to -0.016% | 194 | 50% | $-0 | $-906 | $+100 | -0.090% | 2 of 7 |
| fade UP-spikes (short) | market | 5 min | -0.064% | -0.121% to -0.015% | 194 | 52% | $+1 | $-585 | $+100 | -0.084% | 2 of 7 |
| fade UP-spikes (short) | market | 10 min | -0.032% | -0.090% to +0.030% | 194 | 54% | $+3 | $-534 | $+200 | -0.063% | 3 of 7 |
| fade UP-spikes (short) | market | 15 min | -0.061% | -0.137% to +0.012% | 194 | 54% | $+2 | $-775 | $+233 | -0.091% | 3 of 7 |
| fade UP-spikes (short) | limit | 3 min | -0.050% | -0.134% to +0.023% | 194 | 56% | $+4 | $-1,138 | $+142 | -0.074% | 2 of 7 |
| fade UP-spikes (short) | limit | 5 min | -0.043% | -0.105% to +0.021% | 194 | 58% | $+4 | $-814 | $+181 | -0.066% | 3 of 7 |
| fade UP-spikes (short) | limit | 10 min | -0.010% | -0.092% to +0.062% | 194 | 59% | $+7 | $-763 | $+250 | -0.049% | 3 of 7 |
| fade UP-spikes (short) | limit | 15 min | -0.039% | -0.127% to +0.048% | 194 | 58% | $+6 | $-1,006 | $+321 | -0.077% | 3 of 7 |
| fade DOWN-spikes (buy) | market | 3 min | +0.010% | -0.050% to +0.071% | 194 | 57% | $+2 | $-608 | $+433 | -0.027% | 5 of 7 |
| fade DOWN-spikes (buy) | market | 5 min | +0.006% | -0.083% to +0.093% | 194 | 60% | $+5 | $-816 | $+639 | -0.050% | 5 of 7 |
| fade DOWN-spikes (buy) | market | 10 min | +0.039% | -0.050% to +0.136% | 194 | 62% | $+7 | $-1,063 | $+938 | -0.031% | 5 of 7 |
| fade DOWN-spikes (buy) | market | 15 min | +0.034% | -0.100% to +0.160% | 194 | 66% | $+8 | $-1,240 | $+1,384 | -0.057% | 5 of 7 |
| fade DOWN-spikes (buy) | limit | 3 min | +0.058% | -0.029% to +0.135% | 194 | 74% | $+13 | $-993 | $+375 | +0.018% | 4 of 7 |
| fade DOWN-spikes (buy) | limit | 5 min | +0.054% | -0.035% to +0.137% | 194 | 75% | $+14 | $-813 | $+322 | +0.012% | 6 of 7 |
| fade DOWN-spikes (buy) | limit | 10 min | +0.087% | -0.004% to +0.179% | 194 | 72% | $+13 | $-1,045 | $+532 | +0.035% | 6 of 7 |
| fade DOWN-spikes (buy) | limit | 15 min | +0.082% | -0.032% to +0.208% | 194 | 72% | $+17 | $-1,222 | $+973 | +0.006% | 5 of 7 |

## Added after the first read: where the limit entry's advantage sits (10 minute hold, before costs)

A resting limit at the line is certain to be filled when the alert minute closes beyond the line. When the minute closes back inside it, the move was a wick and MFP's two-check rule decides the fill.

| side | the alert minute | alerts | share | traded past the line by (middle, ticks) | limit at the line: in profit | avg | market at the close: in profit | avg |
|---|---|---|---|---|---|---|---|---|
| fade UP-spikes (short) | closed beyond the line | 1292 | 45% | 29 | 47% | -0.243% | 58% | +0.005% |
| fade UP-spikes (short) | closed back inside (a wick) | 1554 | 55% | 9 | 73% | +0.235% | 60% | +0.011% |
| fade DOWN-spikes (buy) | closed beyond the line | 1315 | 38% | 52 | 46% | -0.234% | 62% | +0.165% |
| fade DOWN-spikes (buy) | closed back inside (a wick) | 2114 | 62% | 13 | 72% | +0.335% | 57% | +0.033% |

## Added after the first read: how long price sat past the line (sampled tapes)

Separate seconds, in the two minutes from the start of the alert minute, with a trade strictly past the line. MFP fills a resting limit after two consecutive book checks; it does not publish how often it checks.

| side | the alert minute | alerts | middle (seconds) | under 2 s | under 5 s | under 10 s | 30 s or more |
|---|---|---|---|---|---|---|---|
| fade UP-spikes (short) | closed beyond the line | 25 | 78 | 0% | 0% | 0% | 84% |
| fade UP-spikes (short) | closed back inside (a wick) | 37 | 12 | 16% | 38% | 46% | 41% |
| fade DOWN-spikes (buy) | closed beyond the line | 18 | 86 | 0% | 6% | 6% | 78% |
| fade DOWN-spikes (buy) | closed back inside (a wick) | 39 | 6 | 26% | 46% | 56% | 26% |

