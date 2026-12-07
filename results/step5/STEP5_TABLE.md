Cells: % of pulses within ±45° of the target, second half, closed loop with the first-half offset; in brackets the same with the pilot's top-quartile gate (truth envelope). Python replica of Elliot's loop (validated pulse for pulse against Simulink), dataset1 unless stated. Without the artifact every model uses its default 12 ms window.

## E1: trigger timing (Elliot's model front end; physical artifact generator, 28 ms window at 250 Hz)

| Bandpass | Artifact | 4096 Hz nearest | 250 Hz nearest | 250 Hz predict (one-sample lead) | 250 Hz scheduled (sub-sample) |
|---|---|---|---|---|---|
| cheby10 | none | 35.0% (37.0%) | 34.7% (35.3%) | 34.6% (35.4%) | 34.9% (36.7%) |
| cheby10 | on | 35.0% (37.7%) | 31.9% (34.8%) | 31.7% (33.1%) | 31.4% (35.5%) |
| lo4 | none | 65.4% (90.8%) | 62.6% (86.6%) | 63.4% (87.7%) | 64.6% (89.6%) |
| lo4 | on | 65.2% (90.5%) | 47.4% (70.0%) | 48.6% (72.6%) | 49.8% (71.5%) |

## E1b: low-order filter centred on the first-half peak (21.0 Hz) vs the whole-recording peak (22.5 Hz)

| Rate, trigger | Artifact | 21.0 Hz (first half, used everywhere) | 22.5 Hz (uses second-half data) |
|---|---|---|---|
| 4096 Hz nearest | none | 65.4% (90.8%) | 62.1% (88.9%) |
| 4096 Hz nearest | on | 65.2% (90.7%) | 62.5% (89.1%) |
| 250 Hz predict | none | 63.4% (87.7%) | 61.9% (86.1%) |
| 250 Hz predict | on | 48.8% (71.7%) | 46.9% (68.2%) |
| 250 Hz scheduled | none | 64.6% (89.6%) | 62.6% (89.3%) |
| 250 Hz scheduled | on | 50.4% (76.8%) | 46.3% (68.2%) |

## E2: artifact path at 250 Hz (low-order filter, physical artifact through the front end)

k = stimulate every k-th detected cycle (about 20, 10 and 6.7 pulses/s). Window = Kalman blanking after each pulse, counted in samples from the sample the pulse is flagged on. 16 and 20 ms windows: E2b, run after E2.

| Front end | Pulse timing | Window | k = 1 | k = 2 | k = 3 | first-half SD, k = 1 |
|---|---|---|---|---|---|---|
| Elliot's (4th-order Butterworth 100 Hz) | sample-locked (predict) | 12 ms | 27.5% (29.6%) | 29.4% (32.8%) | 37.1% (50.2%) | 141.5 |
| Elliot's (4th-order Butterworth 100 Hz) | sample-locked (predict) | 28 ms | 49.1% (73.0%) | 55.7% (81.7%) | 63.9% (89.4%) | 69.4 |
| Elliot's (4th-order Butterworth 100 Hz) | random sub-sample offset (predict) | 12 ms | 30.5% (34.2%) | 35.3% (48.0%) | 44.9% (64.4%) | 117.8 |
| Elliot's (4th-order Butterworth 100 Hz) | random sub-sample offset (predict) | 28 ms | 48.1% (71.8%) | 55.5% (81.4%) | 62.0% (87.3%) | 69.9 |
| Elliot's (4th-order Butterworth 100 Hz) | scheduled sub-sample | 12 ms | 29.4% (36.0%) | 34.2% (46.1%) | 47.2% (62.8%) | 120.9 |
| Elliot's (4th-order Butterworth 100 Hz) | scheduled sub-sample | 28 ms | 50.4% (73.2%) | 56.9% (82.2%) | 62.8% (88.9%) | 68.5 |
| Percept-style (two 1st-order 100 Hz LP) | sample-locked (predict) | 12 ms | 58.6% (82.1%) | 64.9% (89.2%) | 65.3% (88.5%) | 60.6 |
| Percept-style (two 1st-order 100 Hz LP) | sample-locked (predict) | 16 ms | 60.0% (84.8%) | 63.3% (88.2%) | 65.5% (90.0%) | 58.4 |
| Percept-style (two 1st-order 100 Hz LP) | sample-locked (predict) | 20 ms | 55.7% (83.8%) | 61.8% (85.7%) | 64.4% (89.2%) | 62.3 |
| Percept-style (two 1st-order 100 Hz LP) | sample-locked (predict) | 28 ms | 50.8% (73.1%) | 56.0% (82.4%) | 62.2% (90.0%) | 66.7 |
| Percept-style (two 1st-order 100 Hz LP) | random sub-sample offset (predict) | 12 ms | 36.8% (47.5%) | 49.1% (65.3%) | 57.4% (78.4%) | 94.9 |
| Percept-style (two 1st-order 100 Hz LP) | random sub-sample offset (predict) | 16 ms | 58.0% (83.8%) | 61.6% (87.5%) | 63.3% (89.9%) | 61.0 |
| Percept-style (two 1st-order 100 Hz LP) | random sub-sample offset (predict) | 20 ms | 54.9% (79.8%) | 60.6% (85.4%) | 63.6% (88.3%) | 63.4 |
| Percept-style (two 1st-order 100 Hz LP) | random sub-sample offset (predict) | 28 ms | 48.0% (73.8%) | 56.3% (79.3%) | 62.5% (85.3%) | 68.2 |
| Percept-style (two 1st-order 100 Hz LP) | scheduled sub-sample | 12 ms | 36.4% (47.3%) | 48.5% (65.2%) | 59.9% (85.8%) | 92.2 |
| Percept-style (two 1st-order 100 Hz LP) | scheduled sub-sample | 16 ms | 60.4% (85.9%) | 64.6% (87.7%) | 65.6% (89.8%) | 58.9 |
| Percept-style (two 1st-order 100 Hz LP) | scheduled sub-sample | 20 ms | 56.3% (84.8%) | 62.6% (88.1%) | 63.7% (88.7%) | 61.6 |
| Percept-style (two 1st-order 100 Hz LP) | scheduled sub-sample | 28 ms | 50.2% (75.0%) | 58.6% (85.0%) | 63.3% (89.6%) | 67.0 |
| Percept-style + two 1st-order 1 Hz HP | sample-locked (predict) | 12 ms | 27.9% (25.6%) | 35.3% (46.3%) | 52.6% (74.9%) | 129.4 |
| Percept-style + two 1st-order 1 Hz HP | sample-locked (predict) | 28 ms | 26.5% (24.6%) | 31.5% (33.3%) | 41.2% (64.2%) | 157.4 |
| Percept-style + two 1st-order 1 Hz HP | random sub-sample offset (predict) | 12 ms | 26.4% (29.4%) | 34.4% (38.7%) | 46.8% (65.7%) | 125.5 |
| Percept-style + two 1st-order 1 Hz HP | random sub-sample offset (predict) | 28 ms | 26.0% (25.4%) | 30.5% (32.3%) | 43.0% (58.0%) | 146.9 |
| Percept-style + two 1st-order 1 Hz HP | scheduled sub-sample | 12 ms | 26.2% (29.7%) | 32.7% (39.8%) | 49.4% (73.8%) | 143.1 |
| Percept-style + two 1st-order 1 Hz HP | scheduled sub-sample | 28 ms | 26.4% (30.3%) | 30.1% (35.4%) | 42.7% (58.9%) | 148.0 |

Without the artifact the same 250 Hz loop gives 63-65% (87-90%), E1.

## 250 Hz configurations carried into E3-E5 (lowest first-half SD at k = 1, no second-half data)

| Class | chosen from E2 only (first pass) | chosen from E2 + E2b (used below) |
|---|---|---|
| sync | predict, percept, offset flag, 12 ms | predict, percept, offset flag, 16 ms |
| async | scheduled, percept, offset flag, 28 ms | scheduled, percept, offset flag, 16 ms |

## E3: causal amplitude gating in the loop

Gate: stimulate only when the causal NRO amplitude at the decision sample exceeds the 75th percentile of its first half in a sensing-only run (no pulses). The offset is re-estimated on the gated first half.

| Device | Artifact | ungated: ±45 (oracle-gated) / pulses/s | causal gate: ±45 / SD / pulses/s |
|---|---|---|---|
| 4096 Hz, Elliot's design (nearest, no front end) | none | 65.4% (90.8%) / 21.8 | 95.4% / 23.0° / 2.9 |
| 4096 Hz, Elliot's design (nearest, no front end) | on | 65.2% (90.7%) / 21.7 | 95.2% / 23.1° / 2.9 |
| 250 Hz, sample-locked pulses (predict, Percept-style, 16 ms window with artifact) | none | 65.0% (88.2%) / 20.3 | 92.3% / 25.7° / 2.8 |
| 250 Hz, sample-locked pulses (predict, Percept-style, 16 ms window with artifact) | on | 60.4% (85.6%) / 20.1 | 90.0% / 27.9° / 2.8 |
| 250 Hz, sub-sample pulses (scheduled, Percept-style, 16 ms window with artifact) | none | 65.4% (90.4%) / 19.6 | 92.5% / 26.1° / 2.9 |
| 250 Hz, sub-sample pulses (scheduled, Percept-style, 16 ms window with artifact) | on | 59.6% (85.9%) / 19.7 | 90.7% / 27.5° / 2.9 |

## E4: high beta (dataset1 time-scaled, every model time constant scaled with it; artifact and windows stay in ms)

| Beta peak (truth / device) | Device | no artifact | artifact |
|---|---|---|---|
| 22.5 / 21.0 Hz | 4096 Hz, Elliot's design (nearest, no front end) | 65.4% (90.8%) | 65.3% (90.2%) |
| 22.5 / 21.0 Hz | 250 Hz, sample-locked pulses (predict, Percept-style, 16 ms window with artifact) | 65.0% (88.2%) | 60.2% (85.1%) |
| 22.5 / 21.0 Hz | 250 Hz, sub-sample pulses (scheduled, Percept-style, 16 ms window with artifact) | 65.4% (90.4%) | 59.8% (85.4%) |
| 25.0 / 25.0 Hz | 4096 Hz, Elliot's design (nearest, no front end) | 58.0% (87.8%) | 58.1% (87.3%) |
| 25.0 / 25.0 Hz | 250 Hz, sample-locked pulses (predict, Percept-style, 16 ms window with artifact) | 58.3% (85.8%) | 53.0% (81.2%) |
| 25.0 / 25.0 Hz | 250 Hz, sub-sample pulses (scheduled, Percept-style, 16 ms window with artifact) | 59.3% (88.1%) | 52.6% (81.0%) |
| 29.0 / 30.0 Hz | 4096 Hz, Elliot's design (nearest, no front end) | 54.4% (78.8%) | 54.5% (79.0%) |
| 29.0 / 30.0 Hz | 250 Hz, sample-locked pulses (predict, Percept-style, 16 ms window with artifact) | 55.6% (81.7%) | 48.7% (73.2%) |
| 29.0 / 30.0 Hz | 250 Hz, sub-sample pulses (scheduled, Percept-style, 16 ms window with artifact) | 56.2% (80.8%) | 49.7% (72.5%) |

## E5: second patient (ds004998 sub-6m9kB5, med off, rest; 122 s to the end of the recording, 164 s, split at 83 s)

Device band = beta peak of the first half (1/f-corrected); truth band = device band. R1-2 (16 Hz) uses the pilot's band, chosen from the whole recording, so it is not leakage-free.

| Channel (band) | Device | Artifact | ungated: ±45 (oracle-gated) / pulses/s | causal gate: ±45 / pulses/s |
|---|---|---|---|---|
| R1-2 (22.0 Hz) | 4096 Hz, Elliot's design (nearest, no front end) | none | 37.2% (44.3%) / 21.9 | 45.5% / 14.0 |
| R1-2 (22.0 Hz) | 4096 Hz, Elliot's design (nearest, no front end) | on | 36.9% (44.5%) / 21.9 | 44.5% / 14.3 |
| R1-2 (22.0 Hz) | 4096 Hz, Elliot's design + Percept-style front end | none | 43.4% (53.7%) / 22.1 | 55.1% / 11.6 |
| R1-2 (22.0 Hz) | 4096 Hz, Elliot's design + Percept-style front end | on | 42.6% (52.1%) / 22.1 | 55.1% / 11.5 |
| R1-2 (22.0 Hz) | 250 Hz, sample-locked pulses (predict, Percept-style, 16 ms window with artifact) | none | 44.9% (55.6%) / 20.2 | 56.1% / 10.7 |
| R1-2 (22.0 Hz) | 250 Hz, sample-locked pulses (predict, Percept-style, 16 ms window with artifact) | on | 37.5% (43.8%) / 20.5 | 43.6% / 12.9 |
| R1-2 (22.0 Hz) | 250 Hz, sub-sample pulses (scheduled, Percept-style, 16 ms window with artifact) | none | 45.8% (55.5%) / 19.5 | 56.2% / 10.5 |
| R1-2 (22.0 Hz) | 250 Hz, sub-sample pulses (scheduled, Percept-style, 16 ms window with artifact) | on | 37.1% (44.5%) / 19.8 | 43.9% / 12.5 |
| R1-2 (16.0 Hz) | 4096 Hz, Elliot's design (nearest, no front end) | none | 43.4% (55.5%) / 16.3 | not run |
| R1-2 (16.0 Hz) | 4096 Hz, Elliot's design (nearest, no front end) | on | 44.1% (56.4%) / 16.3 | not run |
| R1-2 (16.0 Hz) | 4096 Hz, Elliot's design + Percept-style front end | none | 56.3% (71.6%) / 16.1 | not run |
| R1-2 (16.0 Hz) | 4096 Hz, Elliot's design + Percept-style front end | on | 55.5% (70.8%) / 16.2 | not run |
| R1-2 (16.0 Hz) | 250 Hz, sample-locked pulses (predict, Percept-style, 16 ms window with artifact) | none | 59.2% (73.1%) / 13.4 | not run |
| R1-2 (16.0 Hz) | 250 Hz, sample-locked pulses (predict, Percept-style, 16 ms window with artifact) | on | 52.5% (66.5%) / 13.5 | not run |
| R1-2 (16.0 Hz) | 250 Hz, sub-sample pulses (scheduled, Percept-style, 16 ms window with artifact) | none | 59.0% (72.6%) / 12.8 | not run |
| R1-2 (16.0 Hz) | 250 Hz, sub-sample pulses (scheduled, Percept-style, 16 ms window with artifact) | on | 52.4% (65.3%) / 12.9 | not run |
| L2-3 (15.5 Hz) | 4096 Hz, Elliot's design (nearest, no front end) | none | 46.9% (62.8%) / 15.8 | not run |
| L2-3 (15.5 Hz) | 4096 Hz, Elliot's design (nearest, no front end) | on | 47.3% (63.0%) / 15.8 | not run |
| L2-3 (15.5 Hz) | 4096 Hz, Elliot's design + Percept-style front end | none | 55.9% (74.7%) / 15.5 | not run |
| L2-3 (15.5 Hz) | 4096 Hz, Elliot's design + Percept-style front end | on | 54.9% (73.9%) / 15.6 | not run |
| L2-3 (15.5 Hz) | 250 Hz, sample-locked pulses (predict, Percept-style, 16 ms window with artifact) | none | 58.4% (75.4%) / 12.7 | not run |
| L2-3 (15.5 Hz) | 250 Hz, sample-locked pulses (predict, Percept-style, 16 ms window with artifact) | on | 53.5% (70.1%) / 12.9 | not run |
| L2-3 (15.5 Hz) | 250 Hz, sub-sample pulses (scheduled, Percept-style, 16 ms window with artifact) | none | 58.7% (75.7%) / 12.1 | not run |
| L2-3 (15.5 Hz) | 250 Hz, sub-sample pulses (scheduled, Percept-style, 16 ms window with artifact) | on | 52.0% (68.6%) / 12.3 | not run |

## E5d: blanking window on the second patient (artifact on, ungated, Percept-style), chosen per channel by first-half SD

| Channel (band) | Device | 12 ms | 16 ms | 20 ms | 28 ms | chosen (first-half SD) |
|---|---|---|---|---|---|---|
| R1-2 (22.0 Hz) | 250 Hz sample-locked (predict) | 43.2% (53.2%) | 37.9% (44.2%) | 33.0% (37.8%) | 30.9% (34.1%) | 12 ms (81.8) |
| R1-2 (22.0 Hz) | 250 Hz sub-sample (scheduled) | 36.6% (43.4%) | 36.7% (44.1%) | 34.4% (39.3%) | 31.1% (34.8%) | 16 ms (94.0) |
| R1-2 (16.0 Hz) | 250 Hz sample-locked (predict) | 56.5% (70.9%) | 52.4% (66.8%) | 46.8% (59.8%) | 38.1% (47.2%) | 12 ms (65.0) |
| R1-2 (16.0 Hz) | 250 Hz sub-sample (scheduled) | 45.0% (56.8%) | 52.0% (65.7%) | 47.1% (59.6%) | 38.8% (47.4%) | 16 ms (72.1) |
| L2-3 (15.5 Hz) | 250 Hz sample-locked (predict) | 55.6% (72.3%) | 52.9% (69.1%) | 46.7% (60.6%) | 39.0% (49.1%) | 12 ms (63.1) |
| L2-3 (15.5 Hz) | 250 Hz sub-sample (scheduled) | 42.8% (54.5%) | 52.4% (68.1%) | 46.9% (60.3%) | 39.5% (49.4%) | 16 ms (66.0) |

## High beta with no blanking at all (diag_highbeta.py; no artifact, window of 1 sample)

| Device | Beta peak (truth) | ±45 (oracle-gated) |
|---|---|---|
| sync250_noblank | 22.5 Hz | 66.9% (89.2%) |
| sync250_noblank | 25.0 Hz | 62.0% (91.0%) |
| sync250_noblank | 29.0 Hz | 61.7% (86.9%) |
| ref4096_noblank | 22.5 Hz | 69.2% (93.8%) |
| ref4096_noblank | 29.0 Hz | 62.3% (88.9%) |

## Why Elliot's 4096 Hz design does worse on the second patient (diag_p2.py)

| Recording (first half) | beta-band power | 100-1000 Hz power | ratio |
|---|---|---|---|
| dataset1 | 7.97 | 2.76e-05 | 0.000 |
| patient2_16 | 7.19 | 5.24 | 0.729 |
| patient2 | 7.35 | 8.3 | 1.130 |
| patient2L | 7.12 | 1.45 | 0.204 |

| 4096 Hz, nearest, no artifact | Channel (band) | ±45 (oracle-gated) / pulses/s |
|---|---|---|
| 4096 Hz nearest, Percept-style front end | patient2_16 (16.0 Hz) | 56.3% (71.6%) / 16.1 |
| 4096 Hz nearest, no blanking | patient2_16 (16.0 Hz) | 62.8% (76.4%) / 15.6 |
| 4096 Hz nearest, Percept-style front end (R1-2 22 Hz band) | patient2 (22.0 Hz) | 43.4% (53.7%) / 22.1 |
