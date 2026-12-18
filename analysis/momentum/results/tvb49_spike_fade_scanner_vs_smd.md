## Scanner rule vs SMD v5.1 (strong and above), same Binance 1m bars, entry at the alert minute's close

| | scanner rule | SMD v5.1 |
|---|---|---|
| alerts | 34985 | 133889 |
| alerts per coin per day | 1.01 | 3.87 |
| share in the US open hour (1/24 = 4.2% if flat) | 12.8% | 4.5% |
| busiest hour of the day | 14:00 UTC 11.1% | 21:00 UTC 7.1% |
| share on weekends (2/7 = 28.6% if flat) | 28.7% | 23.2% |
| share that repeat the previous 15m bar | 6.6% | 4.8% |
| share in a broad move (5+ coins same bar) | 59.8% | 66.1% |

Same coin, same direction, same 15m bar: 72% of scanner alerts are also SMD alerts; 23% of SMD alerts are also scanner alerts.

### fade UP-spikes (short), entry one minute after the alert

| spikes | events | coins | in profit after 1h (90% range) | median 1h | worst 10% went against by (1h) | in profit after 4h | median 4h | worst 10% (4h) |
|---|---|---|---|---|---|---|---|---|
| scanner rule, all | 16788 | 173 | 59% (56%-61%) | +0.27% | +3.55% | 59% | +0.41% | +5.37% |
| SMD v5.1, all | 67563 | 173 | 54% (52%-55%) | +0.10% | +2.99% | 54% | +0.18% | +5.00% |
| both flagged it (scanner row) | 11642 | 173 | 59% (56%-62%) | +0.28% | +3.95% | 59% | +0.42% | +5.74% |
| scanner only | 5146 | 173 | 59% (55%-62%) | +0.25% | +2.70% | 59% | +0.39% | +4.53% |
| SMD only | 53551 | 173 | 54% (52%-56%) | +0.10% | +2.50% | 54% | +0.17% | +4.56% |
| SMD strong | 48069 | 173 | 53% (52%-55%) | +0.08% | +2.69% | 53% | +0.14% | +4.63% |
| SMD extreme | 19494 | 173 | 55% (53%-57%) | +0.15% | +3.74% | 56% | +0.29% | +5.99% |

### fade DOWN-spikes (buy), entry one minute after the alert

| spikes | events | coins | in profit after 1h (90% range) | median 1h | worst 10% went against by (1h) | in profit after 4h | median 4h | worst 10% (4h) |
|---|---|---|---|---|---|---|---|---|
| scanner rule, all | 18129 | 173 | 59% (55%-62%) | +0.25% | +3.72% | 56% | +0.30% | +4.93% |
| SMD v5.1, all | 66143 | 173 | 55% (53%-56%) | +0.12% | +3.12% | 52% | +0.12% | +4.84% |
| both flagged it (scanner row) | 13421 | 173 | 58% (55%-62%) | +0.24% | +3.82% | 56% | +0.29% | +5.15% |
| scanner only | 4708 | 173 | 59% (54%-65%) | +0.26% | +3.31% | 56% | +0.32% | +4.38% |
| SMD only | 48858 | 173 | 56% (54%-58%) | +0.14% | +2.42% | 53% | +0.12% | +4.31% |
| SMD strong | 44690 | 173 | 54% (52%-55%) | +0.09% | +2.78% | 53% | +0.12% | +4.42% |
| SMD extreme | 21453 | 173 | 57% (54%-60%) | +0.21% | +3.86% | 52% | +0.11% | +5.77% |
