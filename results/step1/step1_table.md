| Condition | pulses/s | zp signed bias | zp SD | zp within 45 | zp within 90 | c4096 signed bias | c4096 SD | c4096 within 45 | own-ref signed (old) | own-ref SD (old) |
|---|---|---|---|---|---|---|---|---|---|---|
| 4096 Hz, shipped trigger | 20.5 | +92.7 | 104.5 | 24.0% | 50.3% | +0.4 | 22.9 | 94.1% | +0.4 | 22.9 |
| 4096 Hz, nearest-sample | 21.6 | +94.0 | 104.6 | 23.8% | 49.9% | +0.5 | 23.3 | 93.9% | +0.5 | 23.3 |
| 4096 Hz, nearest, no artifact | 21.6 | +94.4 | 104.7 | 23.6% | 49.9% | +0.5 | 23.6 | 93.8% | +0.5 | 23.6 |
| 250 Hz, shipped trigger (+/-0.02 rad) | 1.5 | +149.3 | 107.6 | 17.7% | 38.7% | +62.8 | 20.1 | 7.7% | +31.4 | 18.0 |
| 250 Hz, nearest-sample | 21.1 | +144.7 | 116.9 | 19.3% | 43.6% | +50.8 | 51.2 | 38.8% | +19.2 | 50.7 |
| 250 Hz, nearest, no artifact | 21.3 | +154.1 | 107.1 | 17.4% | 39.7% | +61.6 | 24.4 | 16.7% | +30.0 | 23.6 |
| 250 Hz, predict (1-sample lead) | 20.4 | +113.7 | 113.9 | 22.1% | 46.4% | +18.6 | 49.2 | 67.2% | -12.8 | 49.0 |
| 250 Hz, predict, no artifact | 20.6 | +120.4 | 105.6 | 20.3% | 43.5% | +29.7 | 23.4 | 81.0% | -1.8 | 23.0 |
| 250 Hz, nearest, "zero-phase" anti-alias | 21.1 | +141.0 | 122.7 | 21.0% | 44.9% | +46.1 | 70.9 | 40.0% | +18.0 | 70.7 |

All estimators (pooled over 8 targets):

| Condition | Estimator | zp signed | zp SD | zp within 45 | c4096 signed | c4096 SD | c4096 within 45 |
|---|---|---|---|---|---|---|---|
| 4096 Hz, shipped trigger | arHT | +79.6 | 107.8 | 26.4% | -7.9 | 27.0 | 91.0% |
| 4096 Hz, shipped trigger | NRO | +92.7 | 104.5 | 24.0% | +0.4 | 22.9 | 94.1% |
| 4096 Hz, shipped trigger | ZC | +86.5 | 109.3 | 24.9% | +0.2 | 29.1 | 90.1% |
| 4096 Hz, nearest-sample | NRO | +94.0 | 104.6 | 23.8% | +0.5 | 23.3 | 93.9% |
| 4096 Hz, nearest-sample | arHT | +82.7 | 108.7 | 25.7% | -7.9 | 27.6 | 90.2% |
| 4096 Hz, nearest-sample | ZC | +87.7 | 109.8 | 24.4% | -0.3 | 30.4 | 89.3% |
| 4096 Hz, nearest, no artifact | NRO | +94.4 | 104.7 | 23.6% | +0.5 | 23.6 | 93.8% |
| 250 Hz, shipped trigger (+/-0.02 rad) | NRO | +149.3 | 107.6 | 17.7% | +62.8 | 20.1 | 7.7% |
| 250 Hz, nearest-sample | NRO | +144.7 | 116.9 | 19.3% | +50.8 | 51.2 | 38.8% |
| 250 Hz, nearest-sample | arHT | +141.7 | 122.0 | 20.6% | +53.0 | 57.5 | 38.1% |
| 250 Hz, nearest-sample | ZC | +162.2 | 119.3 | 19.8% | +64.8 | 58.0 | 28.4% |
| 250 Hz, nearest, no artifact | NRO | +154.1 | 107.1 | 17.4% | +61.6 | 24.4 | 16.7% |
| 250 Hz, predict (1-sample lead) | NRO | +113.7 | 113.9 | 22.1% | +18.6 | 49.2 | 67.2% |
| 250 Hz, predict, no artifact | NRO | +120.4 | 105.6 | 20.3% | +29.7 | 23.4 | 81.0% |
| 250 Hz, nearest, "zero-phase" anti-alias | NRO | +141.0 | 122.7 | 21.0% | +46.1 | 70.9 | 40.0% |
