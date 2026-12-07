# Next step 2: a realistic artifact path, the same at both rates

% of second-half pulses within +/-45 deg of the target. Each device uses the artifact handling with the lowest
FIRST-half SD (F = window counted from the flag, the model; S...P = mean-template subtraction, then a window
counted from the pulse). Differences: 250 Hz minus 4096 Hz, with 95% block-bootstrap intervals (4 s blocks,
same draws for every run of a scenario).

## Front end: percept_hp (two 1 Hz high-passes + two 100 Hz low-passes = full Percept-style)

### dataset1

| | Elliot rate (4096 Hz) | 250 Hz, pulse on flag | 250 Hz, scheduled | 250 flag - 4096 | 250 scheduled - 4096 |
|---|---|---|---|---|---|
| No artifact, nothing bridged | 67.6 | 66.7 | 67.4 | -0.9 [-2.4, +0.5] | -0.2 [-1.3, +0.9] |
| No artifact, the model's 12 ms bridged | 65.1 | 64.6 | 65.0 | -0.5 [-1.7, +0.7] | -0.2 [-1.1, +0.7] |
| Artifact, Elliot's recorded templates (not charge-balanced) | 61.3 (S12P) | 61.3 (S12P) | 58.0 (S12P) | +0.0 [-1.9, +1.6] | -3.3 [-4.4, -2.3] |
| Artifact, charge-balanced, recharge tau 1 ms | 65.5 (S8P) | 65.0 (S12P) | 63.8 (S8P) | -0.5 [-2.1, +1.2] | -1.7 [-2.7, -0.7] |
| Artifact, charge-balanced, recharge tau 4 ms | 59.4 (S16P) | 58.0 (S16P) | 57.5 (S12P) | -1.4 [-3.8, +0.5] | -1.9 [-3.4, -0.5] |
| Artifact, charge-balanced, recharge tau 10 ms | 51.9 (S20P) | 52.9 (S16P) | 52.5 (S16P) | +1.0 [-1.2, +3.4] | +0.6 [-0.9, +2.2] |

Best flag window vs best subtraction (second-half %, any of the four widths; for orientation only):
- elliot: ref4096 flag 27.6 / subtraction 61.3 / chosen S12P 61.3 (best S12P 61.3); sync250 flag 26.4 / subtraction 61.3 / chosen S12P 61.3 (best S12P 61.3); sched250 flag 28.0 / subtraction 58.0 / chosen S12P 58.0 (best S12P 58.0)
- bal1: ref4096 flag 58.4 / subtraction 65.5 / chosen S8P 65.5 (best S8P 65.5); sync250 flag 56.1 / subtraction 65.0 / chosen S12P 65.0 (best S12P 65.0); sched250 flag 54.0 / subtraction 63.8 / chosen S8P 63.8 (best S8P 63.8)
- bal4: ref4096 flag 39.5 / subtraction 60.5 / chosen S16P 59.4 (best S12P 60.5); sync250 flag 41.1 / subtraction 58.0 / chosen S16P 58.0 (best S16P 58.0); sched250 flag 41.8 / subtraction 57.5 / chosen S12P 57.5 (best S12P 57.5)
- bal10: ref4096 flag 30.8 / subtraction 52.0 / chosen S20P 51.9 (best S16P 52.0); sync250 flag 29.8 / subtraction 52.9 / chosen S16P 52.9 (best S16P 52.9); sched250 flag 28.4 / subtraction 52.5 / chosen S16P 52.5 (best S16P 52.5)

### patient2

| | Elliot rate (4096 Hz) | 250 Hz, pulse on flag | 250 Hz, scheduled | 250 flag - 4096 | 250 scheduled - 4096 |
|---|---|---|---|---|---|
| No artifact, nothing bridged | 58.9 | 58.4 | 58.9 | -0.5 [-1.3, +0.2] | +0.0 [-0.5, +0.5] |
| No artifact, the model's 12 ms bridged | 49.8 | 51.5 | 52.1 | +1.7 [+1.0, +2.5] | +2.2 [+1.3, +3.2] |
| Artifact, Elliot's recorded templates (not charge-balanced) | 53.0 (S8P) | 50.7 (S12P) | 50.4 (S8P) | -2.3 [-3.4, -1.0] | -2.6 [-3.8, -1.3] |
| Artifact, charge-balanced, recharge tau 1 ms | 55.8 (S8P) | 55.6 (S8P) | 51.6 (S8P) | -0.2 [-1.2, +0.9] | -4.2 [-5.4, -3.0] |
| Artifact, charge-balanced, recharge tau 4 ms | 48.0 (S12P) | 50.5 (S8P) | 48.9 (S8P) | +2.5 [+1.1, +3.9] | +0.9 [-0.2, +1.9] |
| Artifact, charge-balanced, recharge tau 10 ms | 49.6 (S8P) | 50.1 (S8P) | 46.9 (S8P) | +0.5 [-0.4, +1.5] | -2.6 [-3.8, -1.4] |

Best flag window vs best subtraction (second-half %, any of the four widths; for orientation only):
- elliot: ref4096 flag 28.3 / subtraction 53.0 / chosen S8P 53.0 (best S8P 53.0); sync250 flag 29.3 / subtraction 50.7 / chosen S12P 50.7 (best S12P 50.7); sched250 flag 28.3 / subtraction 50.4 / chosen S8P 50.4 (best S8P 50.4)
- bal1: ref4096 flag 42.3 / subtraction 55.8 / chosen S8P 55.8 (best S8P 55.8); sync250 flag 43.3 / subtraction 55.6 / chosen S8P 55.6 (best S8P 55.6); sched250 flag 40.1 / subtraction 51.6 / chosen S8P 51.6 (best S8P 51.6)
- bal4: ref4096 flag 34.8 / subtraction 50.2 / chosen S12P 48.0 (best S8P 50.2); sync250 flag 34.6 / subtraction 50.5 / chosen S8P 50.5 (best S8P 50.5); sched250 flag 35.2 / subtraction 48.9 / chosen S8P 48.9 (best S8P 48.9)
- bal10: ref4096 flag 29.5 / subtraction 49.6 / chosen S8P 49.6 (best S8P 49.6); sync250 flag 28.9 / subtraction 50.1 / chosen S8P 50.1 (best S8P 50.1); sched250 flag 29.3 / subtraction 46.9 / chosen S8P 46.9 (best S8P 46.9)

### patient2L

| | Elliot rate (4096 Hz) | 250 Hz, pulse on flag | 250 Hz, scheduled | 250 flag - 4096 | 250 scheduled - 4096 |
|---|---|---|---|---|---|
| No artifact, nothing bridged | 63.2 | 62.2 | 62.5 | -1.0 [-1.7, -0.4] | -0.7 [-1.3, -0.0] |
| No artifact, the model's 12 ms bridged | 60.4 | 61.0 | 60.8 | +0.6 [-0.5, +1.6] | +0.4 [-0.6, +1.4] |
| Artifact, Elliot's recorded templates (not charge-balanced) | 58.9 (S12P) | 59.7 (S12P) | 56.1 (S12P) | +0.7 [-0.4, +1.9] | -2.8 [-3.7, -2.0] |
| Artifact, charge-balanced, recharge tau 1 ms | 60.3 (S12P) | 60.8 (S12P) | 59.0 (S8P) | +0.6 [-0.4, +1.5] | -1.3 [-2.3, -0.3] |
| Artifact, charge-balanced, recharge tau 4 ms | 57.5 (S12P) | 56.2 (S16P) | 54.9 (S12P) | -1.4 [-2.3, -0.4] | -2.6 [-3.7, -1.7] |
| Artifact, charge-balanced, recharge tau 10 ms | 51.4 (S16P) | 52.2 (S16P) | 51.7 (S8P) | +0.7 [-0.6, +1.8] | +0.2 [-1.0, +1.5] |

Best flag window vs best subtraction (second-half %, any of the four widths; for orientation only):
- elliot: ref4096 flag 28.6 / subtraction 58.9 / chosen S12P 58.9 (best S12P 58.9); sync250 flag 33.3 / subtraction 59.7 / chosen S12P 59.7 (best S12P 59.7); sched250 flag 33.0 / subtraction 56.1 / chosen S12P 56.1 (best S12P 56.1)
- bal1: ref4096 flag 55.7 / subtraction 61.2 / chosen S12P 60.3 (best S8P 61.2); sync250 flag 55.8 / subtraction 60.8 / chosen S12P 60.8 (best S12P 60.8); sched250 flag 53.2 / subtraction 59.0 / chosen S8P 59.0 (best S8P 59.0)
- bal4: ref4096 flag 41.5 / subtraction 57.5 / chosen S12P 57.5 (best S12P 57.5); sync250 flag 44.5 / subtraction 56.2 / chosen S16P 56.2 (best S16P 56.2); sched250 flag 43.6 / subtraction 54.9 / chosen S12P 54.9 (best S12P 54.9)
- bal10: ref4096 flag 30.7 / subtraction 52.2 / chosen S16P 51.4 (best S12P 52.2); sync250 flag 32.6 / subtraction 53.2 / chosen S16P 52.2 (best S12P 53.2); sched250 flag 31.5 / subtraction 51.7 / chosen S8P 51.7 (best S8P 51.7)

## Front end: percept (two 100 Hz low-passes only)

### dataset1

| | Elliot rate (4096 Hz) | 250 Hz, pulse on flag | 250 Hz, scheduled | 250 flag - 4096 | 250 scheduled - 4096 |
|---|---|---|---|---|---|
| No artifact, nothing bridged | 67.9 | 66.9 | 67.6 | -1.0 [-2.5, +0.3] | -0.3 [-1.4, +0.9] |
| No artifact, the model's 12 ms bridged | 65.2 | 65.0 | 65.4 | -0.1 [-1.3, +1.0] | +0.2 [-0.7, +1.3] |
| Artifact, Elliot's recorded templates (not charge-balanced) | 64.5 (S12P) | 63.7 (S12P) | 60.9 (S12P) | -0.8 [-2.3, +0.6] | -3.6 [-5.4, -2.1] |
| Artifact, charge-balanced, recharge tau 1 ms | 65.6 (S8P) | 64.3 (S12P) | 64.4 (S8P) | -1.4 [-2.4, -0.2] | -1.2 [-2.2, -0.2] |
| Artifact, charge-balanced, recharge tau 4 ms | 59.3 (S12P) | 58.7 (S16P) | 58.3 (S12P) | -0.6 [-2.2, +0.7] | -1.0 [-2.9, +0.7] |
| Artifact, charge-balanced, recharge tau 10 ms | 54.4 (S16P) | 53.0 (S16P) | 51.0 (S16P) | -1.3 [-3.6, +0.7] | -3.4 [-4.5, -2.5] |

Best flag window vs best subtraction (second-half %, any of the four widths; for orientation only):
- elliot: ref4096 flag 63.2 / subtraction 64.5 / chosen S12P 64.5 (best S12P 64.5); sync250 flag 60.3 / subtraction 63.7 / chosen S12P 63.7 (best S12P 63.7); sched250 flag 59.5 / subtraction 60.9 / chosen S12P 60.9 (best S12P 60.9)
- bal1: ref4096 flag 60.1 / subtraction 65.6 / chosen S8P 65.6 (best S8P 65.6); sync250 flag 57.5 / subtraction 64.3 / chosen S12P 64.3 (best S12P 64.3); sched250 flag 56.3 / subtraction 64.4 / chosen S8P 64.4 (best S8P 64.4)
- bal4: ref4096 flag 47.7 / subtraction 59.3 / chosen S12P 59.3 (best S12P 59.3); sync250 flag 48.8 / subtraction 58.7 / chosen S16P 58.7 (best S16P 58.7); sched250 flag 46.4 / subtraction 58.3 / chosen S12P 58.3 (best S12P 58.3)
- bal10: ref4096 flag 29.2 / subtraction 54.9 / chosen S16P 54.4 (best S12P 54.9); sync250 flag 28.4 / subtraction 53.4 / chosen S16P 53.0 (best S20P 53.4); sched250 flag 28.2 / subtraction 54.3 / chosen S16P 51.0 (best S8P 54.3)

### patient2

| | Elliot rate (4096 Hz) | 250 Hz, pulse on flag | 250 Hz, scheduled | 250 flag - 4096 | 250 scheduled - 4096 |
|---|---|---|---|---|---|
| No artifact, nothing bridged | 59.1 | 58.9 | 59.3 | -0.2 [-0.9, +0.5] | +0.2 [-0.4, +0.7] |
| No artifact, the model's 12 ms bridged | 43.4 | 44.9 | 45.8 | +1.5 [+0.7, +2.3] | +2.4 [+1.5, +3.4] |
| Artifact, Elliot's recorded templates (not charge-balanced) | 49.7 (S8P) | 47.8 (S8P) | 44.8 (S8P) | -1.9 [-3.0, -0.9] | -4.9 [-6.2, -3.3] |
| Artifact, charge-balanced, recharge tau 1 ms | 52.5 (S8P) | 53.2 (S8P) | 45.4 (S8P) | +0.7 [-0.3, +1.5] | -7.1 [-8.4, -5.8] |
| Artifact, charge-balanced, recharge tau 4 ms | 49.2 (S8P) | 49.8 (S8P) | 43.3 (S8P) | +0.6 [-0.6, +1.8] | -5.9 [-7.6, -4.2] |
| Artifact, charge-balanced, recharge tau 10 ms | 48.2 (S8P) | 49.7 (S8P) | 43.7 (S8P) | +1.5 [+0.4, +2.5] | -4.5 [-5.8, -3.2] |

Best flag window vs best subtraction (second-half %, any of the four widths; for orientation only):
- elliot: ref4096 flag 42.8 / subtraction 49.7 / chosen S8P 49.7 (best S8P 49.7); sync250 flag 43.4 / subtraction 47.8 / chosen S8P 47.8 (best S8P 47.8); sched250 flag 37.2 / subtraction 44.8 / chosen S8P 44.8 (best S8P 44.8)
- bal1: ref4096 flag 40.6 / subtraction 52.5 / chosen S8P 52.5 (best S8P 52.5); sync250 flag 37.6 / subtraction 53.2 / chosen S8P 53.2 (best S8P 53.2); sched250 flag 36.9 / subtraction 45.4 / chosen S8P 45.4 (best S8P 45.4)
- bal4: ref4096 flag 32.1 / subtraction 49.2 / chosen S8P 49.2 (best S8P 49.2); sync250 flag 31.5 / subtraction 49.8 / chosen S8P 49.8 (best S8P 49.8); sched250 flag 30.8 / subtraction 43.3 / chosen S8P 43.3 (best S8P 43.3)
- bal10: ref4096 flag 28.5 / subtraction 48.2 / chosen S8P 48.2 (best S8P 48.2); sync250 flag 27.7 / subtraction 49.7 / chosen S8P 49.7 (best S8P 49.7); sched250 flag 27.9 / subtraction 43.7 / chosen S8P 43.7 (best S8P 43.7)

### patient2L

| | Elliot rate (4096 Hz) | 250 Hz, pulse on flag | 250 Hz, scheduled | 250 flag - 4096 | 250 scheduled - 4096 |
|---|---|---|---|---|---|
| No artifact, nothing bridged | 63.8 | 62.7 | 63.2 | -1.1 [-1.7, -0.5] | -0.6 [-1.5, +0.2] |
| No artifact, the model's 12 ms bridged | 55.9 | 58.4 | 58.7 | +2.4 [+1.3, +3.4] | +2.7 [+1.3, +4.0] |
| Artifact, Elliot's recorded templates (not charge-balanced) | 55.5 (S12P) | 57.6 (S12P) | 53.0 (S12P) | +2.1 [+0.9, +3.4] | -2.6 [-3.7, -1.5] |
| Artifact, charge-balanced, recharge tau 1 ms | 60.4 (S8P) | 57.8 (S12P) | 56.7 (S8P) | -2.6 [-3.7, -1.5] | -3.7 [-4.9, -2.5] |
| Artifact, charge-balanced, recharge tau 4 ms | 53.2 (S12P) | 54.7 (S12P) | 53.7 (S8P) | +1.5 [+0.1, +2.9] | +0.5 [-0.6, +1.6] |
| Artifact, charge-balanced, recharge tau 10 ms | 52.8 (S8P) | 53.8 (S8P) | 52.0 (S8P) | +1.0 [-0.3, +2.4] | -0.8 [-1.9, +0.2] |

Best flag window vs best subtraction (second-half %, any of the four widths; for orientation only):
- elliot: ref4096 flag 55.5 / subtraction 55.5 / chosen S12P 55.5 (best F12 55.5); sync250 flag 55.7 / subtraction 57.6 / chosen S12P 57.6 (best S12P 57.6); sched250 flag 52.4 / subtraction 53.4 / chosen S12P 53.0 (best S8P 53.4)
- bal1: ref4096 flag 49.7 / subtraction 60.4 / chosen S8P 60.4 (best S8P 60.4); sync250 flag 51.4 / subtraction 60.4 / chosen S12P 57.8 (best S8P 60.4); sched250 flag 47.5 / subtraction 56.7 / chosen S8P 56.7 (best S8P 56.7)
- bal4: ref4096 flag 39.2 / subtraction 54.2 / chosen S12P 53.2 (best S8P 54.2); sync250 flag 39.7 / subtraction 55.0 / chosen S12P 54.7 (best S8P 55.0); sched250 flag 38.3 / subtraction 53.7 / chosen S8P 53.7 (best S8P 53.7)
- bal10: ref4096 flag 31.0 / subtraction 52.8 / chosen S8P 52.8 (best S8P 52.8); sync250 flag 31.6 / subtraction 53.8 / chosen S8P 53.8 (best S8P 53.8); sched250 flag 31.6 / subtraction 52.0 / chosen S8P 52.0 (best S8P 52.0)

## Elliot's 4096 Hz design as built (no front end, 12 ms from the flag)

| | dataset1 | patient2 | patient2L |
|---|---|---|---|
| No artifact (12 ms bridged) | 65.4 | 37.2 | 46.9 |
| Artifact, Elliot's recorded templates (not charge-balanced) | 65.3 | 37.3 | 48.1 |
| Artifact, charge-balanced, recharge tau 1 ms | 65.3 | 37.7 | 46.7 |
| Artifact, charge-balanced, recharge tau 4 ms | 31.4 | 31.9 | 34.0 |
| Artifact, charge-balanced, recharge tau 10 ms | 26.4 | 28.0 | 27.5 |

## Checks

- dataset1: reproductions of step-5 rows 3 of 3 exact; 250 Hz input = 4096 Hz input sampled at 250 Hz (largest difference 0.0e+00); same artifact bank at both rates True; net area / absolute area: elliot 0.36, balanced <= 2.3e-16; rows before the recharge unchanged True; re-runs for the intervals reproduce their rows to 1.4e-14 (41 runs, 8 blocks of 4 s, 2000 draws)
- patient2: reproductions of step-5 rows 2 of 2 exact; 250 Hz input = 4096 Hz input sampled at 250 Hz (largest difference 0.0e+00); same artifact bank at both rates True; net area / absolute area: elliot 0.36, balanced <= 2.3e-16; rows before the recharge unchanged True; re-runs for the intervals reproduce their rows to 1.4e-14 (41 runs, 21 blocks of 4 s, 2000 draws)
- patient2L: reproductions of step-5 rows 0 of 0 exact; 250 Hz input = 4096 Hz input sampled at 250 Hz (largest difference 0.0e+00); same artifact bank at both rates True; net area / absolute area: elliot 0.36, balanced <= 2.3e-16; rows before the recharge unchanged True; re-runs for the intervals reproduce their rows to 7.1e-15 (41 runs, 21 blocks of 4 s, 2000 draws)