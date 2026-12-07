# Next step 3: the frozen pipeline on every ds004998 hemisphere with a first-half beta peak

34 of 40 hemispheres (19 patients) have a first-half beta peak (1/f-corrected ratio >= 1.5, not on the 12/32 Hz edge).

## Cohort means (% of second-half pulses within +/-45 deg; 95% two-stage bootstrap intervals)

| Gate | Artifact | 4096 Hz | 250 Hz on flag | 250 Hz scheduled | 250 on flag - 4096 | 250 scheduled - 4096 | hemispheres with 250 on flag worse / level / better |
|---|---|---|---|---|---|---|---|
| none | none | 56.6 [55.4, 57.7] | 56.4 [55.2, 57.5] | 56.8 [55.5, 58.1] | -0.2 [-0.5, +0.0] | +0.2 [-0.2, +0.5] | 6 / 24 / 4 |
| none | balanced, 4 ms | 48.1 [46.2, 49.9] | 48.9 [47.2, 50.7] | 47.2 [45.2, 49.3] | +0.8 [+0.3, +1.3] | -0.9 [-1.6, -0.2] | 2 / 17 / 15 |
| causal | none | 76.7 [74.8, 78.6] | 74.4 [72.6, 76.2] | 75.0 [73.0, 76.9] | -2.3 [-2.7, -1.9] | -1.7 [-2.1, -1.4] | 32 / 2 / 0 |
| causal | balanced, 4 ms | 70.9 [68.8, 73.1] | 69.1 [67.2, 71.2] | 67.1 [64.5, 69.6] | -1.8 [-2.4, -1.3] | -3.9 [-4.8, -3.1] | 24 / 10 / 0 |

## Artifact cost and gate effect (cohort mean, points)

- ref4096, gate none: artifact costs 8.4 [7.1, 9.8] (range 2.9 to 16.2)
- ref4096, gate causal: artifact costs 5.8 [4.6, 7.1] (range 1.3 to 12.7)
- ref4096, artifact off: causal gate +20.1 [+18.6, +21.8] points, pulses/s 22.8 -> 5.7
- ref4096, artifact cont: causal gate +22.8 [+21.3, +24.3] points, pulses/s 22.8 -> 6.1
- sync250, gate none: artifact costs 7.4 [6.2, 8.7] (range 2.4 to 14.3)
- sync250, gate causal: artifact costs 5.3 [4.3, 6.3] (range 1.5 to 10.7)
- sync250, artifact off: causal gate +18.0 [+16.5, +19.6] points, pulses/s 20.6 -> 5.4
- sync250, artifact cont: causal gate +20.1 [+18.7, +21.7] points, pulses/s 20.7 -> 5.8
- sched250, gate none: artifact costs 9.6 [7.8, 11.2] (range 1.5 to 19.6)
- sched250, gate causal: artifact costs 7.9 [6.2, 9.8] (range 1.5 to 24.3)
- sched250, artifact off: causal gate +18.2 [+16.7, +19.8] points, pulses/s 20.0 -> 5.3
- sched250, artifact cont: causal gate +19.8 [+18.4, +21.3] points, pulses/s 20.1 -> 5.9

## Accuracy vs beta frequency (first-half peak)

- gate none, artifact off, ref4096: Spearman rho +0.25 (p 0.157)
- gate none, artifact off, sync250: Spearman rho +0.18 (p 0.305)
- gate none, artifact off, sched250: Spearman rho +0.35 (p 0.044)
- gate none, artifact off, sync250 - 4096: slope -0.05 points/Hz [-0.11, +0.01], rho -0.53 (p 0.001)
- gate none, artifact off, sched250 - 4096: slope +0.07 points/Hz [-0.02, +0.14], rho +0.17 (p 0.345)
- gate none, artifact cont, ref4096: Spearman rho -0.34 (p 0.052)
- gate none, artifact cont, sync250: Spearman rho -0.43 (p 0.011)
- gate none, artifact cont, sched250: Spearman rho -0.46 (p 0.007)
- gate none, artifact cont, sync250 - 4096: slope -0.09 points/Hz [-0.18, +0.00], rho -0.30 (p 0.081)
- gate none, artifact cont, sched250 - 4096: slope -0.18 points/Hz [-0.27, -0.09], rho -0.58 (p 0.000)
- gate causal, artifact off, ref4096: Spearman rho +0.06 (p 0.750)
- gate causal, artifact off, sync250: Spearman rho -0.04 (p 0.816)
- gate causal, artifact off, sched250: Spearman rho +0.08 (p 0.635)
- gate causal, artifact off, sync250 - 4096: slope -0.06 points/Hz [-0.14, +0.01], rho -0.46 (p 0.006)
- gate causal, artifact off, sched250 - 4096: slope +0.03 points/Hz [-0.06, +0.10], rho +0.14 (p 0.429)
- gate causal, artifact cont, ref4096: Spearman rho -0.32 (p 0.062)
- gate causal, artifact cont, sync250: Spearman rho -0.33 (p 0.053)
- gate causal, artifact cont, sched250: Spearman rho -0.38 (p 0.026)
- gate causal, artifact cont, sync250 - 4096: slope -0.06 points/Hz [-0.17, +0.05], rho -0.19 (p 0.290)
- gate causal, artifact cont, sched250 - 4096: slope -0.24 points/Hz [-0.40, -0.10], rho -0.60 (p 0.000)

## First-half vs second-half beta peak (chosen pair)

- identical: 8 of 34; within 0.5 Hz: 15; within 1 Hz: 19; within the device band (2.5 Hz): 26
- first-half peaks 12.5-30.0 Hz (median 24.5); ratio 1.53-25.52

## Per hemisphere (gate none)

| Hemisphere | Pair | Peak 1st / 2nd half (Hz) | Ratio | No artifact 4096 / 250 flag / 250 sched | Artifact 4096 / 250 flag / 250 sched | 250 flag - 4096 with artifact [95% CI] |
|---|---|---|---|---|---|---|
| sub-BYJoWR_L | L2_3 | 12.5 / 12.5 | 4.73 | 57.9 / 57.3 / 55.0 | 53.1 (S12P) / 54.5 (S16P) / 53.5 (S16P) | +1.5 [-0.3, +3.1] |
| sub-dCsWjQ_R | R0_1 | 13.5 / 21.0 | 2.07 | 50.1 / 50.1 / 48.5 | 44.4 (S8P) / 47.5 (S16P) / 45.8 (S12P) | +3.2 [+2.0, +4.3] |
| sub-gNX5yb_R | R1_2 | 14.0 / 13.0 | 1.53 | 53.8 / 53.7 / 52.8 | 47.3 (S12P) / 49.0 (S16P) / 47.3 (S12P) | +1.8 [+0.9, +2.6] |
| sub-6m9kB5_L | L1_2 | 15.5 / 21.5 | 4.21 | 58.7 / 58.4 / 58.4 | 52.8 (S12P) / 53.0 (S16P) / 50.4 (S16P) | +0.2 [-0.7, +1.1] |
| sub-BYJoWR_R | R0_1 | 16.0 / 16.0 | 1.83 | 53.4 / 53.3 / 53.1 | 46.0 (S8P) / 49.2 (S12P) / 47.2 (S12P) | +3.2 [+1.3, +4.9] |
| sub-jyC0j3_R | R1_2 | 16.5 / 14.0 | 4.94 | 53.2 / 54.0 / 54.3 | 49.4 (S16P) / 50.4 (S16P) / 49.4 (S12P) | +1.0 [+0.3, +1.7] |
| sub-jyC0j3_L | L0_1 | 16.5 / 18.5 | 3.49 | 54.6 / 55.4 / 55.4 | 49.9 (S12P) / 51.5 (S16P) / 50.7 (S12P) | +1.5 [+0.8, +2.2] |
| sub-i4oK0F_R | R1_2 | 18.0 / 18.0 | 14.37 | 60.3 / 61.0 / 61.3 | 56.0 (S12P) / 57.4 (S16P) / 56.4 (S16P) | +1.4 [+0.7, +2.0] |
| sub-i4oK0F_L | L2_3 | 18.5 / 18.0 | 20.37 | 58.5 / 59.3 / 59.8 | 55.7 (S16P) / 56.9 (S16P) / 56.7 (S16P) | +1.2 [+0.4, +2.0] |
| sub-AbzsOg_L | L1_2 | 19.5 / 19.0 | 2.75 | 55.9 / 55.7 / 56.3 | 49.2 (S12P) / 49.3 (S12P) / 48.6 (S8P) | +0.1 [-0.5, +0.8] |
| sub-PuPVlx_R | R2_3 | 20.0 / 22.5 | 1.70 | 52.6 / 52.6 / 53.0 | 44.7 (S8P) / 45.6 (S12P) / 45.5 (S8P) | +0.9 [+0.0, +1.7] |
| sub-FIyfdR_R | R1_2 | 20.0 / 12.0 | 1.86 | 56.0 / 56.1 / 56.4 | 43.7 (S8P) / 44.6 (S8P) / 44.3 (S8P) | +0.9 [-0.0, +1.9] |
| sub-8RgPiG_R | R2_3 | 20.5 / 21.5 | 4.55 | 55.5 / 55.2 / 55.1 | 45.2 (S12P) / 45.7 (S12P) / 43.3 (S12P) | +0.5 [-0.4, +1.3] |
| sub-iDpl28_L | L2_3 | 21.5 / 22.0 | 8.47 | 57.0 / 56.8 / 57.3 | 49.9 (S12P) / 51.6 (S16P) / 50.5 (S12P) | +1.7 [+0.9, +2.5] |
| sub-iDpl28_R | R2_3 | 24.0 / 23.5 | 6.95 | 59.7 / 59.4 / 60.2 | 51.6 (S12P) / 51.1 (S12P) / 49.3 (S8P) | -0.5 [-1.3, +0.3] |
| sub-VopvKx_R | R1_2 | 24.0 / 27.5 | 1.94 | 55.1 / 54.9 / 55.4 | 46.2 (S8P) / 47.3 (S8P) / 45.2 (S8P) | +1.2 [+0.4, +1.9] |
| sub-hnetKS_L | L2_3 | 24.5 / 23.5 | 3.12 | 58.4 / 57.9 / 58.9 | 48.2 (S8P) / 48.6 (S8P) / 48.1 (S8P) | +0.4 [-1.0, +1.8] |
| sub-FYbcap_R | R2_3 | 24.5 / 23.0 | 5.87 | 55.5 / 55.6 / 56.2 | 48.0 (S8P) / 47.3 (S8P) / 45.0 (S8P) | -0.7 [-1.5, +0.2] |
| sub-8RgPiG_L | L1_2 | 24.5 / 29.5 | 2.34 | 52.5 / 52.4 / 53.0 | 45.9 (S8P) / 46.5 (S8P) / 44.8 (S8P) | +0.5 [-0.1, +1.2] |
| sub-2IU8mi_L | L2_3 | 24.5 / 24.5 | 4.32 | 59.2 / 59.1 / 60.1 | 51.8 (S12P) / 51.6 (S16P) / 50.7 (S12P) | -0.2 [-1.0, +0.6] |
| sub-2IU8mi_R | R1_2 | 25.5 / 25.5 | 5.93 | 59.3 / 59.0 / 59.5 | 49.6 (S12P) / 49.7 (S8P) / 49.0 (S8P) | +0.0 [-0.9, +0.9] |
| sub-FYbcap_L | L0_1 | 26.0 / 26.0 | 4.00 | 58.7 / 58.5 / 59.2 | 49.9 (S8P) / 49.9 (S12P) / 49.1 (S8P) | -0.1 [-1.0, +0.9] |
| sub-AbzsOg_R | R2_3 | 26.0 / 23.5 | 2.34 | 56.3 / 55.8 / 56.5 | 46.9 (S8P) / 47.8 (S8P) / 45.5 (S8P) | +0.9 [-0.1, +1.9] |
| sub-VopvKx_L | L1_2 | 26.5 / 23.5 | 3.14 | 57.9 / 57.5 / 58.2 | 47.3 (S8P) / 47.9 (S8P) / 46.8 (S8P) | +0.6 [-0.4, +1.5] |
| sub-6m9kB5_R | R2_3 | 27.5 / 16.0 | 4.38 | 57.4 / 56.2 / 57.0 | 44.8 (S8P) / 46.0 (S8P) / 37.6 (S8P) | +1.2 [+0.1, +2.2] |
| sub-QZTsn6_R | R0_1 | 27.5 / 32.0 | 1.88 | 55.1 / 54.3 / 55.0 | 42.7 (S8P) / 44.3 (S8P) / 41.6 (S8P) | +1.6 [+0.9, +2.4] |
| sub-2IhVOz_R | R0_1 | 27.5 / 29.0 | 25.52 | 59.1 / 58.4 / 59.6 | 55.5 (S16P) / 54.2 (S20P) / 54.3 (S16P) | -1.3 [-1.9, -0.6] |
| sub-AB2PeX_L | L1_2 | 27.5 / 27.0 | 6.12 | 55.8 / 56.0 / 57.3 | 46.5 (S12P) / 46.0 (S16P) / 45.9 (S12P) | -0.5 [-1.2, +0.3] |
| sub-QZTsn6_L | L2_3 | 28.0 / 28.0 | 2.34 | 56.4 / 55.4 / 56.3 | 40.2 (S8P) / 41.1 (S8P) / 36.7 (S8P) | +1.0 [-0.0, +2.0] |
| sub-AB2PeX_R | R2_3 | 28.0 / 27.0 | 2.37 | 57.7 / 57.1 / 58.0 | 45.9 (S8P) / 47.9 (S8P) / 45.2 (S8P) | +2.0 [+1.1, +2.9] |
| sub-2IhVOz_L | L1_2 | 28.5 / 28.0 | 17.54 | 63.9 / 62.7 / 64.2 | 55.8 (S16P) / 54.5 (S16P) / 53.9 (S12P) | -1.3 [-2.0, -0.5] |
| sub-hnetKS_R | R1_2 | 29.0 / 29.0 | 1.85 | 55.8 / 55.6 / 56.1 | 45.2 (S8P) / 47.0 (S8P) / 44.7 (S8P) | +1.8 [+0.6, +3.0] |
| sub-oLNpHd_R | R1_2 | 29.0 / 30.5 | 4.94 | 54.8 / 54.3 / 55.6 | 43.6 (S8P) / 43.5 (S8P) / 42.8 (S8P) | -0.1 [-1.4, +1.2] |
| sub-oLNpHd_L | L0_1 | 30.0 / 29.5 | 2.96 | 57.4 / 57.1 / 57.7 | 43.5 (S8P) / 44.8 (S8P) / 39.6 (S8P) | +1.3 [+0.4, +2.2] |

## Excluded hemispheres

- sub-0cGdk9 R: first-half ratio 1.28 < 1.5 (best pair R1_2 at 17.0 Hz)
- sub-0cGdk9 L: first-half ratio 1.26 < 1.5 (best pair L1_2 at 29.0 Hz)
- sub-dCsWjQ L: first-half ratio 1.43 < 1.5 (best pair L0_1 at 12.0 Hz)
- sub-FIyfdR L: first-half ratio 0.86 < 1.5 (best pair L0_1 at 12.0 Hz)
- sub-gNX5yb L: first-half ratio 1.02 < 1.5 (best pair L2_3 at 13.5 Hz)
- sub-PuPVlx L: first-half ratio 1.23 < 1.5 (best pair L2_3 at 20.0 Hz)