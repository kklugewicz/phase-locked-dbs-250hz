# Step 2: signed bias, one offset calibrated on the first half, scored on the second half

Window 2-60 s, split at 31 s. Calibration = pulses before 31 s, test = pulses from 31 s on. The
offset is the circular mean of the first-half errors, one number per condition (all 8 targets).
The gate threshold (pilot's top quartile) is the 75th percentile of the truth envelope over 2-31 s.
Nothing from the second half is used to fit anything.

Two ways of applying the offset:
* **post hoc**: subtract it from the second-half errors of the uncalibrated step-1 runs;
* **closed loop**: re-run the model aiming at (target - offset) and score only that run's second half.
  Re-aiming moves the pulses, the artifact and the blanking to other parts of the cycle, so this
  is the real test. The two agree within 1-2 points everywhere.

## Against the zero-phase truth (headline), NRO

| Condition | first-half offset | second-half offset (reported only) | closed loop: signed bias | SD | within ±45: uncalibrated → calibrated | + top-quartile gate (truth) | + top-quartile gate (causal NRO amplitude) |
|---|---|---|---|---|---|---|---|
| 4096 Hz, nearest | +97.8 | +90.6 | -6.3 | 102.9 | 24.2% → 35.0% | 37.5% | 43.9% |
| 4096 Hz, nearest, no artifact | +97.8 | +91.3 | -6.1 | 102.9 | 24.1% → 35.0% | 37.0% | 44.0% |
| 250 Hz, nearest | +151.4 | +137.3 | -7.9 | 114.6 | 21.4% → 30.9% | 32.6% | 35.5% |
| 250 Hz, nearest, no artifact | +156.7 | +151.9 | -3.2 | 103.8 | 18.1% → 34.7% | 35.3% | 41.7% |
| 250 Hz, predict | +118.5 | +109.3 | -7.2 | 110.1 | 23.7% → 31.5% | 36.3% | 35.8% |
| 250 Hz, predict, no artifact | +123.8 | +117.5 | -4.2 | 103.6 | 21.5% → 34.6% | 35.4% | 40.2% |

The offset carries over to the second half only to within 5-14 deg, and calibration cannot touch
the ~103 deg spread, which comes from the bandpass (step 3). After calibration every condition sits at
31-35% within ±45 deg (chance is 25%); gating adds a few points.

## Against the 4096 Hz chain (what calibration does to the rate effect alone), 250 Hz re-aimed with the c4096 offset

| Condition | first-half offset | closed loop: signed bias | SD | within ±45 (post hoc) | within ±45 (closed loop) |
|---|---|---|---|---|---|
| 4096 Hz, nearest (reference, second half, uncalibrated) | +0.5 | +0.4 | 24.6 | 93.2% | n/a |
| 250 Hz, nearest | +51.4 | -0.4 | 52.9 | 66.1% | 67.7% |
| 250 Hz, nearest, no artifact | +61.8 | -0.5 | 25.2 | 93.2% | 93.0% |
| 250 Hz, predict | +18.0 | +0.9 | 52.9 | 68.0% | 67.6% |
| 250 Hz, predict, no artifact | +29.6 | -0.3 | 23.7 | 94.1% | 94.2% |

Without the artifact, one first-half offset makes 250 Hz as good as 4096 Hz on the shared chain (the
250 Hz lag is a constant: anti-alias + one-sample delay, transfer error under 1.5 deg). With the
artifact, 250 Hz stays at ~68%: step 3 shows that is the 28 ms Kalman blanking, not the artifact.

## Audit

* Split leak checks pass: every offset used only pulses before 31 s (latest 30.996 s); the closed-loop
  runs aimed at exactly target - offset (checked per run) and only their second half was scored.
* Same zp and c4096 arrays as step 1 (fingerprints checked by the rescoring), and the rescoring
  reproduced each run's own eval_phase output to 1e-6 deg.
* The Python replica of the loop, run through the same protocol, reproduces the Simulink closed-loop
  numbers to 4 decimals in every artifact-free condition (offset, pulse count, bias, SD, accuracy);
  with the artifact (different random template draws) it agrees within 2 points.

Files: `step2_calibration.csv` (post hoc, all estimators), `step2_closed_loop.csv`,
`step2_closed_loop_c4096.csv`, `closed_loop_offsets*.csv`, `step2_per_target_offsets.csv`.
