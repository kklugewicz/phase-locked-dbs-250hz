# Next step 4: the error budget on the cohort, across beta frequency

Items: 34 cohort hemispheres (step 3's scenarios, seeds and first-half choices) and dataset1 with its time-scaled copies on one centre. Per-pulse error of every second-half pulse split into terms that add up exactly; predictions from formulas, filter responses and the FIRST-half spectrum only.

## Budget, no artifact (cohort means of each hemisphere's circular mean / SD, degrees)

| Term | 4096 Hz mean | 4096 Hz SD | 250 Hz mean | 250 Hz SD | 250 Hz predicted mean | 250 Hz predicted SD | 250 Hz mean vs beta (deg/Hz), measured / predicted | 250 Hz SD vs beta (deg/Hz), measured / predicted | largest |measured - predicted| SD, 250 Hz |
|---|---|---|---|---|---|---|---|---|---|
| trigger quantization (one decision per sample) | -0.0 | 1.1 | -36.2 | 12.7 | -32.8 | 9.5 | -1.19 / -1.44 | +0.02 / +0.42 | 10.6 |
| one-sample decision-to-pulse delay | +2.6 | 2.7 | +34.3 | 9.0 | +32.8 | 0.0 | +1.37 / +1.44 | -0.38 / +0.00 | 16.4 |
| NRO estimate vs its input | -0.8 | 12.9 | -0.9 | 9.3 |  |  | +0.18 / - | -0.59 / - |  |
| artifact handling (subtraction + bridging) | +0.0 | 0.0 | -0.0 | 0.0 |  |  | +0.00 / - | -0.00 / - |  |
| front end: anti-alias low-passes + 1 Hz high-passes | +20.7 | 7.7 | +20.5 | 6.6 | +19.8 | 6.5 | +1.39 / +1.39 | -0.19 / -0.15 | 1.2 |
| bandpass redesigned at 250 Hz | +0.0 | 0.2 | -0.0 | 6.7 | -0.1 | 1.2 | -0.00 / -0.01 | +0.21 / +0.04 | 11.4 |
| causal bandpass vs zero-phase truth (drift-to-spread) | +3.2 | 62.6 | +2.5 | 61.7 | -1.3 | 59.6 | +0.25 / -0.11 | -0.08 / -0.04 | 10.1 |
| total error | +27.8 | 65.2 | +22.4 | 65.1 |  |  | +1.72 / - | -0.15 / - |  |

## Budget, with the artifact (subtraction + the first-half window) (cohort means of each hemisphere's circular mean / SD, degrees)

| Term | 4096 Hz mean | 4096 Hz SD | 250 Hz mean | 250 Hz SD | 250 Hz predicted mean | 250 Hz predicted SD | 250 Hz mean vs beta (deg/Hz), measured / predicted | 250 Hz SD vs beta (deg/Hz), measured / predicted | largest |measured - predicted| SD, 250 Hz |
|---|---|---|---|---|---|---|---|---|---|
| trigger quantization (one decision per sample) | -0.0 | 1.3 | -36.6 | 13.1 | -32.8 | 9.5 | -1.14 / -1.44 | -0.01 / +0.42 | 10.8 |
| one-sample decision-to-pulse delay | +2.8 | 3.3 | +34.3 | 9.1 | +32.8 | 0.0 | +1.38 / +1.44 | -0.47 / +0.00 | 16.8 |
| NRO estimate vs its input | -1.5 | 14.6 | -1.0 | 9.6 |  |  | +0.20 / - | -0.65 / - |  |
| artifact handling (subtraction + bridging) | -1.2 | 47.5 | -1.4 | 43.7 |  |  | -0.09 / - | +1.42 / - |  |
| front end: anti-alias low-passes + 1 Hz high-passes | +20.2 | 6.9 | +20.2 | 6.6 | +19.8 | 6.5 | +1.39 / +1.39 | -0.17 / -0.15 | 1.2 |
| bandpass redesigned at 250 Hz | +0.0 | 0.2 | -0.0 | 6.8 | -0.1 | 1.2 | -0.01 / -0.01 | +0.24 / +0.04 | 12.0 |
| causal bandpass vs zero-phase truth (drift-to-spread) | +1.7 | 62.4 | +1.6 | 61.9 | -1.3 | 59.6 | +0.23 / -0.11 | -0.06 / -0.04 | 11.0 |
| total error | +26.0 | 77.2 | +20.9 | 75.6 |  |  | +1.61 / - | +0.50 / - |  |

- Total error SD at 250 Hz without the artifact vs beta peak: slope -0.15 deg/Hz, Spearman -0.20 (p 0.27); bandpass term slope -0.08 deg/Hz.
- Artifact term SD vs beta peak: slope +1.42 deg/Hz, Spearman +0.68 (p 0.000).

## Does the bridged fraction explain the cost? (sync250, k = 1, 2, 3)

cost = accuracy with nothing bridged and no artifact (same k) minus accuracy of the row; bridged fraction = pulses/s x bridged samples per pulse / 250. Linear fits over all items, k and windows; intervals from a bootstrap over items.

| Rows | Model | R^2 | RMS residual (points) | coefficients [95%] |
|---|---|---|---|---|
| bridging only (no artifact, window from the flag) (510 rows) | cost ~ bridged_fraction | 0.67 | 3.39 | intercept -0.63 [-1.06, -0.04], bridged_fraction +36.46 [+32.18, +40.64] |
| bridging only (no artifact, window from the flag) (510 rows) | cost ~ bridged_fraction + fc | 0.70 | 3.26 | intercept -4.63 [-8.06, -1.32], bridged_fraction +34.21 [+31.10, +37.21], fc +0.19 [+0.03, +0.36] |
| bridging only (no artifact, window from the flag) (510 rows) | cost ~ bridged_fraction + fc + k | 0.70 | 3.26 | intercept -5.12 [-8.82, -1.51], bridged_fraction +35.14 [+31.88, +38.31], fc +0.18 [+0.01, +0.35], k +0.25 [+0.12, +0.39] |
| artifact: subtraction + window from the pulse (408 rows) | cost ~ bridged_fraction | 0.50 | 3.41 | intercept +1.34 [+0.79, +1.94], bridged_fraction +36.10 [+29.63, +42.33] |
| artifact: subtraction + window from the pulse (408 rows) | cost ~ bridged_fraction + fc | 0.58 | 3.12 | intercept -4.55 [-7.76, -1.78], bridged_fraction +30.82 [+25.87, +35.69], fc +0.29 [+0.16, +0.43] |
| artifact: subtraction + window from the pulse (408 rows) | cost ~ bridged_fraction + fc + k | 0.67 | 2.79 | intercept -0.40 [-3.90, +2.73], bridged_fraction +18.08 [+11.29, +25.14], fc +0.37 [+0.26, +0.49], k -2.19 [-2.53, -1.79] |

- The artifact rows cost +1.9 points [+1.1, +2.8] more than bridging alone at the same bridged fraction (cohort mean of each hemisphere's mean residual).

- dataset1_1c, k = 1: noart_F0 66.9% at 0% bridged, noart_F8 66.8% at 8% bridged, noart_F12 64.4% at 16% bridged, noart_F16 60.2% at 24% bridged, noart_F20 56.7% at 32% bridged, noart_F28 49.6% at 49% bridged, S8P 53.4% at 8% bridged, S12P 56.7% at 16% bridged, S16P 58.7% at 24% bridged, S20P 55.6% at 32% bridged

## Truth band: +/-1.5 and +/-4 Hz next to step 3's +/-2.5 Hz (gate none, cohort means)

| Truth band | Artifact | 4096 Hz | 250 Hz on flag | 250 Hz scheduled | 250 on flag - 4096 [95%] | accuracy vs beta at 250 on flag (pts/Hz) [95%] |
|---|---|---|---|---|---|---|
| +/-1.5 Hz | none | 58.0 | 57.7 | 58.2 | -0.3 [-0.5, -0.1] | -0.01 [-0.20, +0.17] |
| +/-1.5 Hz | balanced, 4 ms | 49.3 | 50.1 | 48.4 | +0.8 [+0.4, +1.1] | -0.44 [-0.70, -0.20] |
| +/-2.5 Hz | none | 56.6 | 56.4 | 56.8 | -0.2 [-0.4, -0.0] | +0.13 [-0.05, +0.31] |
| +/-2.5 Hz | balanced, 4 ms | 48.1 | 48.9 | 47.2 | +0.8 [+0.5, +1.1] | -0.31 [-0.54, -0.08] |
| +/-4.0 Hz | none | 46.8 | 46.8 | 46.9 | -0.0 [-0.2, +0.1] | +0.26 [+0.05, +0.45] |
| +/-4.0 Hz | balanced, 4 ms | 41.3 | 41.8 | 40.6 | +0.6 [+0.3, +0.8] | -0.06 [-0.28, +0.16] |

## Time-scaled copies of dataset1 on one centre (truth and device at the first-half peak, both bands scaled with the copy)

| Copy | first-half peak (Hz) | 4096 Hz no artifact | 250 Hz on flag no artifact | 4096 Hz artifact | 250 Hz on flag artifact | 250 scheduled artifact | step 5 (two centres, fixed bands): 4096 / 250 on flag, no artifact |
|---|---|---|---|---|---|---|---|
| dataset1_1c | 21.0 | 67.7 | 66.9 | 58.6 (S16P) | 58.2 (S16P) | 57.5 (S12P) | 65.4 / 65.0 |
| scaled25_1c | 25.0 | 62.0 | 61.6 | 51.9 (S12P) | 51.7 (S16P) | 50.8 (S12P) | 58.0 / 58.3 |
| scaled30_1c | 30.0 | 62.5 | 62.9 | 48.7 (S16P) | 47.3 (S12P) | 46.2 (S12P) | 54.4 / 55.6 |

Budget of the copies at 250 Hz, no artifact (SD, deg): dataset1_1c: quant 10.8 (pred 8.7), bandpass 49.3 (pred 52.7), total 52.5; scaled25_1c: quant 12.5 (pred 10.4), bandpass 54.8 (pred 52.2), total 58.3; scaled30_1c: quant 14.4 (pred 12.5), bandpass 53.2 (pred 51.6), total 57.4

## Checks

- 37 items complete; budget accuracies equal step 3's rows (largest difference 0.0e+00); Kalman transparent with nothing bridged (largest |kalBP - own| 5.4e-12); every budget's terms add up to the total error within 1e-6 deg and the total equals the scored error (asserted per pulse); handling and centre per hemisphere = step 3.

## Follow-up 1: the 250 Hz bandpass term is aliasing

Measured SD 6.7 deg (cohort mean) against 1.2 predicted from the filters alone; folding the whole first-half spectrum at 250 Hz through the front end predicts 6.2 (r = 0.96 across hemispheres, largest miss 2.5 deg). Aliased power reaches 1.8% of the in-band power (content at 220-280 Hz through two first-order 100 Hz poles); dataset1 has none.

## Follow-up 2: the trigger term (quantization + one-sample delay)

Phase of the estimate at the pulse sample minus the aim: SD 14.3 deg measured against dphi/sqrt(12) = 9.5 (r = -0.34); at beta peaks <= 16 Hz 19.4 against 5.9, at >= 25 Hz 14.3 against 11.5; 4096 Hz: 2.9.

The term splits exactly (next_step4_trigger_check.py) into the firing window, ph[n] + dphi_n - aim, which the rule bounds by half the step the device measured (10.3 deg, prediction 9.5), and the change in the NRO's phase step from the decision sample to the pulse sample (9.6 deg); the two are uncorrelated (r = +0.00). At peaks <= 16 Hz the step change is 17.7 deg against a window of 8.6: the measured step averages 27.5 deg +/- 12.1 against 20.6 nominal. Across hemispheres the step change tracks the trigger SD (r = 0.92). The fallback step was used on 0.7% of pulses.

## Follow-up 3: the time-scaled copies built one way (same samples in each half, one centre, bands scaled)

| Copy | centre (Hz) | 4096 Hz no artifact | 250 Hz on flag no artifact | 250 scheduled no artifact | 4096 Hz artifact | 250 Hz on flag artifact | 250 scheduled artifact |
|---|---|---|---|---|---|---|---|
| copy22.5 | 21.0 | 67.7 | 66.9 | 67.5 | 58.5 (S16P) | 58.5 (S16P) | 56.4 (S16P) |
| copy25.0 | 23.5 | 67.8 | 66.2 | 67.8 | 56.6 (S16P) | 56.7 (S16P) | 54.6 (S12P) |
| copy30.0 | 28.0 | 67.6 | 65.8 | 67.7 | 53.1 (S12P) | 49.7 (S12P) | 50.3 (S12P) |

Budget of these copies at 250 Hz, no artifact (SD, deg): copy22.5: trigger 11.6, bandpass 49.3 (pred 52.7), total 52.5; copy25.0: trigger 12.6, bandpass 48.8 (pred 51.5), total 52.4; copy30.0: trigger 15.0, bandpass 49.1 (pred 52.7), total 53.1

- Check: the c = 1 copy is the same scenario as part D's dataset1_1c: without the artifact (no randomness) the rows agree to 0.0e+00; with the artifact the two use different seeds (990000 vs 950000), and the rows differ by 0.9 points on average (largest 2.3), which is the seed-to-seed spread of an artifact row.