# Next step 7: cheaper estimators in the closed loop, and a wake-up gate

34 hemispheres from 19 patients (step 3), 250 Hz with the artifact; pilots apart. Second-half accuracy
(% within +/-45 deg), cohort means with 95% two-stage bootstrap intervals; power at the central assumptions (low / high).

## Estimators

| Estimator | Gate | Accuracy | Pulses/s | Coverage | Cycles/sample | Compute uW | Total uW (low / high) | uJ per on-target |
|---|---|---|---|---|---|---|---|---|
| NRO | none | 49.0 [47.2, 50.8] | 20.67 | 99% | 320 | 2.70 | 25.40 (8.10 / 76.27) | 2.53 |
| NRO | own75 | 69.1 [67.1, 71.1] | 5.77 | 87% | 398 | 3.07 | 10.87 (3.76 / 32.81) | 2.76 |
| zero crossing | none | 41.8 [40.0, 43.6] | 20.53 | 99% | 196 | 1.77 | 24.33 (7.75 / 72.75) | 2.81 |
| zero crossing | own75 | 52.8 [50.0, 55.6] | 5.83 | 75% | 222 | 1.75 | 9.60 (3.33 / 28.56) | 3.09 |
| SOGI | none | 55.0 [52.1, 58.0] | 15.16 | 98% | 268 | 2.23 | 19.41 (6.29 / 58.16) | 2.31 |
| SOGI | own75 | 74.0 [69.7, 78.0] | 3.83 | 78% | 290 | 2.23 | 8.08 (2.89 / 24.17) | 2.79 |
| OscillTrack | none | 53.4 [50.5, 56.5] | 14.70 | 98% | 276 | 2.28 | 19.01 (6.17 / 56.97) | 2.40 |
| OscillTrack | own75 | 72.0 [67.8, 76.0] | 3.66 | 75% | 298 | 2.29 | 7.97 (2.86 / 23.86) | 2.95 |
| ecHT | none | 51.7 [49.4, 54.0] | 20.67 | 100% | 752 | 5.94 | 28.64 (9.19 / 87.08) | 2.70 |
| ecHT | own75 | 72.7 [70.1, 75.3] | 5.78 | 90% | 774 | 5.89 | 13.69 (4.70 / 42.22) | 3.28 |

## Accuracy minus the NRO at the same coverage and the same pulse rate (paired)

| Estimator | Gate | at matched coverage | at matched pulse rate |
|---|---|---|---|
| NRO | none | +0.0 [+0.0, +0.0] (n 34, 0 better) | +0.0 [+0.0, +0.0] (n 34, 0 better) |
| NRO | own75 | +0.0 [+0.0, +0.0] (n 34, 0 better) | +0.0 [+0.0, +0.0] (n 34, 0 better) |
| zero crossing | none | -11.6 [-12.6, -10.5] (n 27, 0 better) | -6.3 [-7.3, -5.5] (n 26, 0 better) |
| zero crossing | own75 | -19.5 [-22.2, -17.2] (n 34, 0 better) | -16.1 [-18.5, -14.0] (n 34, 0 better) |
| SOGI | none | -1.1 [-4.5, +2.2] (n 31, 15 better) | -0.6 [-3.4, +2.0] (n 34, 16 better) |
| SOGI | own75 | +2.6 [-1.8, +6.3] (n 34, 24 better) | +1.9 [-1.4, +4.7] (n 33, 21 better) |
| OscillTrack | none | -4.0 [-7.2, -0.9] (n 32, 11 better) | -2.8 [-5.5, -0.3] (n 34, 13 better) |
| OscillTrack | own75 | -0.2 [-4.6, +3.5] (n 34, 21 better) | -0.6 [-4.0, +2.4] (n 33, 17 better) |
| ecHT | none | +2.4 [+1.2, +3.6] (n 16, 15 better) | +1.7 [+0.5, +2.8] (n 20, 17 better) |
| ecHT | own75 | +6.0 [+4.5, +7.2] (n 34, 32 better) | +3.8 [+2.3, +5.0] (n 34, 32 better) |

## Wake gate (rlp envelope wakes the NRO) against the always-on NRO with the same gate (step 5 fixed/rlp)

| Q | Settle (cycles) | Restart | Accuracy | minus always-on | at matched coverage | Pulses/s | Coverage | Awake | Compute uW (always-on) | Total uW (always-on) |
|---|---|---|---|---|---|---|---|---|---|---|
| 50 | 0 | kept | 41.5 [39.5, 43.3] | -13.1 [-15.8, -10.9] (34 lower) | -14.5 [-17.1, -12.3] (n 34) | 9.75 (11.60) | 85% (90%) | 54% (55%) | 2.12 (2.76) | 13.89 (16.39) |
| 50 | 0 | forced | 54.2 [52.2, 56.3] | -0.4 [-0.8, -0.0] (26 lower) | -1.1 [-1.5, -0.7] (n 34) | 10.57 (11.60) | 88% (90%) | 55% (55%) | 2.14 (2.76) | 14.73 (16.39) |
| 50 | 1 | kept | 42.4 [40.3, 44.4] | -12.2 [-14.9, -9.8] (34 lower) | -16.6 [-19.5, -14.0] (n 34) | 8.00 (11.60) | 73% (90%) | 53% (55%) | 2.08 (2.76) | 12.10 (16.39) |
| 50 | 1 | forced | 54.0 [52.1, 56.1] | -0.6 [-1.2, -0.0] (23 lower) | -4.5 [-5.4, -3.7] (n 34) | 8.66 (11.60) | 75% (90%) | 54% (55%) | 2.09 (2.76) | 12.78 (16.39) |
| 50 | 2 | kept | 43.9 [41.7, 45.8] | -10.8 [-13.4, -8.5] (33 lower) | -17.5 [-20.8, -14.7] (n 34) | 6.47 (11.60) | 61% (90%) | 52% (55%) | 2.04 (2.76) | 10.54 (16.39) |
| 50 | 2 | forced | 54.6 [52.7, 56.7] | -0.0 [-0.8, +0.7] (17 lower) | -6.6 [-7.8, -5.5] (n 34) | 6.95 (11.60) | 62% (90%) | 52% (55%) | 2.05 (2.76) | 11.03 (16.39) |
| 50 | 4 | kept | 46.6 [44.3, 48.6] | -8.0 [-10.5, -5.8] (33 lower) | -16.5 [-19.5, -13.8] (n 30) | 4.31 (11.60) | 43% (90%) | 51% (55%) | 1.99 (2.76) | 8.33 (16.39) |
| 50 | 4 | forced | 55.1 [53.1, 57.1] | +0.4 [-0.7, +1.3] (12 lower) | -8.6 [-10.4, -7.0] (n 30) | 4.61 (11.60) | 43% (90%) | 51% (55%) | 2.00 (2.76) | 8.64 (16.39) |
| 75 | 0 | kept | 40.3 [38.1, 42.2] | -19.6 [-22.5, -17.1] (34 lower) | -20.9 [-23.6, -18.5] (n 34) | 4.74 (5.83) | 63% (69%) | 27% (28%) | 1.68 (2.68) | 8.45 (10.54) |
| 75 | 0 | forced | 58.7 [56.7, 60.9] | -1.2 [-1.7, -0.7] (30 lower) | -1.9 [-2.4, -1.4] (n 34) | 5.15 (5.83) | 65% (69%) | 27% (28%) | 1.69 (2.68) | 8.86 (10.54) |
| 75 | 1 | kept | 40.9 [38.3, 43.1] | -19.0 [-22.1, -16.4] (34 lower) | -23.2 [-26.6, -20.3] (n 34) | 3.51 (5.83) | 47% (69%) | 27% (28%) | 1.66 (2.68) | 7.19 (10.54) |
| 75 | 1 | forced | 57.7 [55.6, 60.1] | -2.2 [-3.1, -1.3] (30 lower) | -6.0 [-7.1, -5.0] (n 34) | 3.79 (5.83) | 49% (69%) | 27% (28%) | 1.66 (2.68) | 7.47 (10.54) |
| 75 | 2 | kept | 42.2 [39.4, 44.5] | -17.7 [-21.0, -15.0] (34 lower) | -21.1 [-24.4, -18.3] (n 27) | 2.50 (5.83) | 35% (69%) | 26% (28%) | 1.64 (2.68) | 6.16 (10.54) |
| 75 | 2 | forced | 57.8 [55.4, 60.4] | -2.1 [-3.5, -0.7] (26 lower) | -7.4 [-9.5, -5.8] (n 28) | 2.69 (5.83) | 36% (69%) | 26% (28%) | 1.64 (2.68) | 6.35 (10.54) |
| 75 | 4 | kept | 45.1 [41.3, 48.0] | -14.8 [-19.0, -11.6] (34 lower) | -13.2 [-18.6, -5.5] (n 4) | 1.33 (5.83) | 19% (69%) | 26% (28%) | 1.61 (2.68) | 4.97 (10.54) |
| 75 | 4 | forced | 58.6 [54.8, 61.5] | -1.4 [-4.6, +0.9] (17 lower) | -8.2 [-12.1, -2.7] (n 6) | 1.43 (5.83) | 20% (69%) | 26% (28%) | 1.61 (2.68) | 5.07 (10.54) |

## Best configuration at each burst-coverage floor (step 6 and step 7 configurations, central)

- coverage >= 0%: most accurate sync250 rise/nro Q95 k1 85.2% at 5.8 uW (cov 36%); cheapest sync250 nro wake Q75 S4 kept 45.1% at 5.0 uW (cov 19%)
- coverage >= 50%: most accurate sync250 rise/nro Q90 k1 82.7% at 6.5 uW (cov 55%); cheapest sync250 rise/nro Q90 k1 82.7% at 6.5 uW (cov 55%)
- coverage >= 60%: most accurate sync250 rise/nro Q85 k1 80.4% at 7.2 uW (cov 68%); cheapest sync250 fixed/nro Q75 k3 73.4% at 6.9 uW (cov 63%)
- coverage >= 70%: most accurate sync250 rise/nro Q75 k1 76.9% at 8.5 uW (cov 84%); cheapest sync250 fixed/nro Q75 k2 71.8% at 7.8 uW (cov 74%)
- coverage >= 80%: most accurate sync250 rise/nro Q75 k1 76.9% at 8.5 uW (cov 84%); cheapest sync250 rise/nro Q75 k1 76.9% at 8.5 uW (cov 84%)
- coverage >= 90%: most accurate sync250 rise/nro Q65 k1 74.0% at 9.7 uW (cov 91%); cheapest sync250 rise/nro Q65 k1 74.0% at 9.7 uW (cov 91%)
- coverage >= 95%: most accurate ref4096 fixed/nro Q65 k1 66.8% at 61.5 uW (cov 95%); cheapest sync250 rise/nro Q25 k1 64.7% at 14.0 uW (cov 96%)

## Step 7 configurations on the three-objective front (accuracy, coverage, power)

- sync250 zc none Q100: 41.8%, cov 99%, 20.53/s, 24.33 uW
- sync250 sogi none Q100: 55.0%, cov 98%, 15.16/s, 19.41 uW
- sync250 ot none Q100: 53.4%, cov 98%, 14.70/s, 19.01 uW
- sync250 echt none Q100: 51.7%, cov 100%, 20.67/s, 28.64 uW
- sync250 sogi own75 Q75: 74.0%, cov 78%, 3.83/s, 8.08 uW
- sync250 ot own75 Q75: 72.0%, cov 75%, 3.66/s, 7.97 uW
- sync250 nro wake Q75 S4 kept: 45.1%, cov 19%, 1.33/s, 4.97 uW
- sync250 nro wake Q75 S4 forced: 58.6%, cov 20%, 1.43/s, 5.07 uW

## Pilots (each its own recording; not pooled)

- dataset1: nro none 58.4% 20.1/s cov 100%; nro own75 89.5% 3.0/s cov 73%; zc none 48.3% 20.0/s cov 100%; zc own75 72.5% 2.7/s cov 62%; sogi none 62.0% 15.2/s cov 99%; sogi own75 84.9% 2.9/s cov 81%; ot none 59.5% 15.1/s cov 99%; ot own75 84.0% 2.8/s cov 78%; echt none 58.6% 20.4/s cov 100%; echt own75 91.0% 3.0/s cov 85%
- dataset1 wake Q75: S0 kept 42.3% 2.3/s; S0 forced 74.8% 2.4/s; S4 kept 51.6% 0.3/s; S4 forced 75.7% 0.3/s (always-on fixed/rlp 79.4% 2.8/s)
- patient2: nro none 50.5% 20.0/s cov 100%; nro own75 65.9% 9.5/s cov 90%; zc none 40.6% 18.9/s cov 100%; zc own75 47.1% 9.5/s cov 88%; sogi none 48.2% 10.7/s cov 96%; sogi own75 62.5% 3.6/s cov 70%; ot none 46.8% 10.4/s cov 95%; ot own75 59.2% 3.4/s cov 69%; echt none 51.0% 18.7/s cov 100%; echt own75 65.7% 8.2/s cov 94%
- patient2 wake Q75: S0 kept 42.8% 8.3/s; S0 forced 56.7% 8.9/s; S4 kept 50.8% 3.5/s; S4 forced 61.8% 4.0/s (always-on fixed/rlp 59.2% 9.9/s)
- patient2L: nro none 56.1% 12.9/s cov 99%; nro own75 74.9% 5.3/s cov 94%; zc none 40.1% 14.4/s cov 99%; zc own75 49.9% 5.2/s cov 86%; sogi none 50.0% 8.0/s cov 96%; sogi own75 68.1% 2.2/s cov 66%; ot none 49.5% 7.5/s cov 94%; ot own75 67.7% 2.0/s cov 65%; echt none 55.4% 13.5/s cov 100%; echt own75 73.3% 5.4/s cov 93%
- patient2L wake Q75: S0 kept 35.6% 5.0/s; S0 forced 67.2% 5.1/s; S4 kept 51.2% 1.3/s; S4 forced 78.7% 1.3/s (always-on fixed/rlp 69.3% 5.3/s)

## Checks

```
{
 "nro_rows_minus_step5_max_abs": 7.105427357601002e-15,
 "nro_rows_compared": 74,
 "kernel_check": {
  "nro_vs_fastloop|sync250|gate False": {
   "same_pulses": true,
   "n_pulses": 6526,
   "max_phase_diff": 0.0,
   "max_amp_diff": 0.0
  },
  "nro_vs_fastloop|sync250|gate True": {
   "same_pulses": true,
   "n_pulses": 1822,
   "max_phase_diff": 0.0,
   "max_amp_diff": 0.0
  },
  "nro_vs_fastloop|ref4096|gate False": {
   "same_pulses": true,
   "n_pulses": 7335,
   "max_phase_diff": 0.0,
   "max_amp_diff": 0.0
  },
  "nro_vs_fastloop|ref4096|gate True": {
   "same_pulses": true,
   "n_pulses": 1911,
   "max_phase_diff": 0.0,
   "max_amp_diff": 0.0
  },
  "zc_vs_pilot": {
   "max_abs_rad": 1.343791744545797e-11,
   "n": 74251
  },
  "sogi_vs_pilot": {
   "max_abs_rad": 7.738254481637341e-14,
   "n": 74251
  },
  "ot_vs_pilot": {
   "max_abs_rad": 1.021405182655144e-14,
   "n": 74251
  },
  "echt_vs_pilot": {
   "max_abs_rad": 8.820721930646869e-14,
   "n": 74251
  }
 },
 "counted_forms_vs_kernel": {
  "sogi_max_abs_rad": 1.3322676295501878e-15,
  "ot_max_abs_rad": 8.104406035158718e-12,
  "zc_max_abs_rad": 2.220446049250313e-15
 },
 "same_items_seeds_handling_as_step5": true,
 "same_block_bootstrap_blocks_as_step5": true,
 "nro_P75_threshold_equals_step5": true,
 "wake_thresholds_minus_step5_rlp_max_rel": 2.220446049250313e-16,
 "every_config_has_all_hemis": true,
 "n_hemis": 34,
 "n_patients": 19,
 "pilots_in_cohort": false,
 "own_gate_sensing_open_2nd_half": {
  "min": 0.07323529411764707,
  "max": 0.4912,
  "median": 0.25577142857142854
 },
 "cost_chain_equals_step6": {
  "none": 80000.0,
  "fixed_nro": 99500.0,
  "fixed_rlp": 86500.0,
  "per_pulse_cycles": 487.3779296875
 },
 "est_cycles_per_sample_at_22Hz": {
  "nro": {
   "ungated": 320.0,
   "gated": 398.0
  },
  "zc": {
   "ungated": 195.872,
   "gated": 221.872
  },
  "sogi": {
   "ungated": 268.0,
   "gated": 290.0
  },
  "ot": {
   "ungated": 276.0,
   "gated": 298.0
  },
  "echt": {
   "ungated": 752.0,
   "gated": 774.0
  }
 },
 "scored_second_half_only": "asserted per run in next_step5.score (test.t.min() >= split)",
 "wake_awake_minus_alwayson_open_max": 0.10743818348327322,
 "wake_awake_minus_alwayson_open_mean": {
  "Q50 S0 kept": -0.01090144453510078,
  "Q50 S0 forced": -0.005801244697481445,
  "Q50 S1 kept": -0.020424696261489017,
  "Q50 S1 forced": -0.01672234750687729,
  "Q50 S2 kept": -0.030195398663103612,
  "Q50 S2 forced": -0.028311334850307124,
  "Q50 S4 kept": -0.04305826853057937,
  "Q50 S4 forced": -0.04228769966911472,
  "Q75 S0 kept": -0.004783213969003386,
  "Q75 S0 forced": -0.002486685699473523,
  "Q75 S1 kept": -0.009776304783067069,
  "Q75 S1 forced": -0.008231807732358543,
  "Q75 S2 kept": -0.014258634265675585,
  "Q75 S2 forced": -0.013610237134608127,
  "Q75 S4 kept": -0.01914301842070454,
  "Q75 S4 forced": -0.018995072841780036
 }
}
```