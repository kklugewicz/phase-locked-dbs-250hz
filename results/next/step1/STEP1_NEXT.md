# Next step 1: blanking counted from the pulse, and template subtraction

% of second-half pulses within +/-45 deg, 250 Hz, Percept-style front end, k = 1 (sub-sample = scheduled trigger).

| | dataset1 sync | dataset1 sched | dataset1 random | patient2 sync | patient2 sched | patient2 random | patient2L sync | patient2L sched | patient2L random | patient2_16 sync | patient2_16 sched | patient2_16 random |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| No artifact, nothing bridged | 66.9 | 67.6 | 65.6 | 58.9 | 59.3 | 56.9 | 62.7 | 63.2 | 62.5 | 62.4 | 62.5 | 61.6 |
| No artifact, the model's 12 ms bridging | 65.0 | 65.4 | 62.5 | 44.9 | 45.8 | 44.1 | 58.4 | 58.7 | 58.0 | 59.2 | 59.0 | 58.1 |
| Artifact, 12 ms from the flag (the model) | 58.6 | 36.4 | 36.8 | 43.2 | 36.6 | 36.6 | 55.6 | 42.8 | 43.1 | 56.5 | 45.0 | 46.0 |
| Artifact, 16 ms from the flag | 60.7 | 59.8 | 57.8 | 37.5 | 36.8 | 36.7 | 53.0 | 52.0 | 52.1 | 52.7 | 52.0 | 51.4 |
| Artifact, 12 ms from the pulse | 58.6 | 59.8 | 57.8 | 43.2 | 36.8 | 36.7 | 55.6 | 52.0 | 52.1 | 56.5 | 52.0 | 51.4 |
| Artifact, 16 ms from the pulse | 60.7 | 56.8 | 55.4 | 37.5 | 33.2 | 32.6 | 53.0 | 46.7 | 45.3 | 52.7 | 47.5 | 45.9 |
| Template subtracted, nothing bridged | 41.7 | 40.9 | 40.1 | 40.2 | 41.8 | 40.0 | 42.4 | 41.7 | 43.9 | 46.5 | 44.9 | 46.4 |
| Template subtracted + 4 ms from the pulse | 41.7 | 45.0 | 43.6 | 40.2 | 44.6 | 42.9 | 42.4 | 45.9 | 46.5 | 46.5 | 49.1 | 49.6 |
| Template subtracted + 8 ms from the pulse | 51.0 | 58.5 | 57.0 | 47.7 | 44.4 | 43.3 | 52.3 | 53.5 | 53.6 | 55.0 | 55.6 | 55.4 |
| Template subtracted + 12 ms from the pulse | 63.7 | 61.1 | 58.7 | 44.5 | 37.8 | 36.4 | 57.4 | 52.9 | 51.6 | 58.2 | 52.4 | 52.6 |
| Chosen on the first half (lowest first-half SD) | 63.7 (S12P) | 61.1 (S12P) | 58.7 (S12P) | 47.7 (S8P) | 44.4 (S8P) | 43.3 (S8P) | 57.4 (S12P) | 52.9 (S12P) | 51.6 (S12P) | 58.2 (S12P) | 55.6 (S8P) | 55.4 (S8P) |
| Step 5's choice | 60.7 (F16) | 59.8 (F16) | 57.8 (F16) | 43.2 (F12) | 36.8 (F16) | 36.6 (F12) | 55.6 (F12) | 52.0 (F16) | 43.1 (F12) | 56.5 (F12) | 52.0 (F16) | 46.0 (F12) |

## Gains and costs

- dataset1 sync: chosen S12P 63.7 vs step 5 60.7 (+3.0); artifact cost vs no artifact with the model bridging: 4.3 -> 1.4; bridging cost without artifact: 1.8
- dataset1 sched: chosen S12P 61.1 vs step 5 59.8 (+1.3); artifact cost vs no artifact with the model bridging: 5.6 -> 4.3; bridging cost without artifact: 2.2
- dataset1 random: chosen S12P 58.7 vs step 5 57.8 (+0.9); artifact cost vs no artifact with the model bridging: 4.7 -> 3.8; bridging cost without artifact: 3.1
- patient2 sync: chosen S8P 47.7 vs step 5 43.2 (+4.6); artifact cost vs no artifact with the model bridging: 1.7 -> -2.8; bridging cost without artifact: 14.0
- patient2 sched: chosen S8P 44.4 vs step 5 36.8 (+7.6); artifact cost vs no artifact with the model bridging: 8.9 -> 1.4; bridging cost without artifact: 13.5
- patient2 random: chosen S8P 43.3 vs step 5 36.6 (+6.7); artifact cost vs no artifact with the model bridging: 7.5 -> 0.8; bridging cost without artifact: 12.8
- patient2L sync: chosen S12P 57.4 vs step 5 55.6 (+1.8); artifact cost vs no artifact with the model bridging: 2.7 -> 0.9; bridging cost without artifact: 4.4
- patient2L sched: chosen S12P 52.9 vs step 5 52.0 (+0.9); artifact cost vs no artifact with the model bridging: 6.6 -> 5.7; bridging cost without artifact: 4.6
- patient2L random: chosen S12P 51.6 vs step 5 43.1 (+8.5); artifact cost vs no artifact with the model bridging: 14.9 -> 6.4; bridging cost without artifact: 4.5
- patient2_16 sync: chosen S12P 58.2 vs step 5 56.5 (+1.7); artifact cost vs no artifact with the model bridging: 2.7 -> 1.0; bridging cost without artifact: 3.2
- patient2_16 sched: chosen S8P 55.6 vs step 5 52.0 (+3.7); artifact cost vs no artifact with the model bridging: 7.0 -> 3.3; bridging cost without artifact: 3.6
- patient2_16 random: chosen S8P 55.4 vs step 5 46.0 (+9.4); artifact cost vs no artifact with the model bridging: 12.1 -> 2.7; bridging cost without artifact: 3.5

## dataset1, k = 2 and 3

- k=2 sync: noart_F12 66.2, F12 64.9, F16 62.5, P12 64.9, P16 62.5, S0 49.4, S4P 49.4, S8P 58.8, S12P 64.9 | chosen S12P
- k=2 sched: noart_F12 67.2, F12 48.5, F16 65.0, P12 65.0, P16 62.5, S0 50.4, S4P 54.6, S8P 62.4, S12P 65.2 | chosen S12P
- k=2 random: noart_F12 65.4, F12 49.1, F16 61.7, P12 61.7, P16 60.5, S0 48.3, S4P 52.0, S8P 59.8, S12P 62.5 | chosen F16
- k=3 sync: noart_F12 66.1, F12 65.3, F16 65.8, P12 65.3, P16 65.8, S0 57.1, S4P 57.1, S8P 64.2, S12P 66.6 | chosen S12P
- k=3 sched: noart_F12 67.2, F12 59.9, F16 67.2, P12 67.2, P16 63.4, S0 58.6, S4P 60.6, S8P 67.0, S12P 66.4 | chosen S12P
- k=3 random: noart_F12 65.2, F12 57.4, F16 64.6, P12 64.6, P16 64.6, S0 56.5, S4P 58.9, S8P 63.2, S12P 64.1 | chosen S8P

## Checks

- reproductions of step-5 rows: 36 of 36 exact (largest difference 1.4e-14)
- sample-locked identities P12 == F12 and P16 == F16: 12 of 12
- blanking geometry: {"F12": {"pulses": 1240, "first_unbridged_ms_min": 8.00377409217981, "first_unbridged_ms_max": 11.995713555988914, "bridged_per_pulse": {"2": 1240}, "matches_definition": null}, "P12": {"pulses": 1195, "first_unbridged_ms_min": 12.001118133503041, "first_unbridged_ms_max": 15.996200078254333, "bridged_per_pulse": {"3": 1195}, "matches_definition": true}}
- subtraction: {"sub_matches_mean_template_max_abs_diff": 0.0, "by_elapsed": {"0-4 ms": {"art_rms": 588.4920193201773, "resid_rms": 42.22663128215221}, "4-8 ms": {"art_rms": 527.8709989497679, "resid_rms": 51.16031462077723}, "8-12 ms": {"art_rms": 60.21825223423793, "resid_rms": 18.491742239663786}, "12-16 ms": {"art_rms": 5.555094756816834, "resid_rms": 3.2999422234907096}, "16-20 ms": {"art_rms": 0.5396414588577378, "resid_rms": 0.41307578368273284}, "20-24 ms": {"art_rms": 0.052506382267870626, "resid_rms": 0.04506246820114454}}, "beta_rms_first_half": 3.5549879042987342}
- scenario parameters per scenario: {"dataset1": {"fpk": [22.5], "fc_device": [21.0], "c": [1.0]}, "patient2": {"fpk": [22.0], "fc_device": [22.0], "c": [0.977777777778]}, "patient2L": {"fpk": [15.5], "fc_device": [15.5], "c": [0.688888888889]}, "patient2_16": {"fpk": [16.0], "fc_device": [16.0], "c": [0.711111111111]}}