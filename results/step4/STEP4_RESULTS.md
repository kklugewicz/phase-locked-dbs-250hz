# Step 4: low-order bandpass in Elliot's model

**Change, and only this change:** the two 5-biquad cheby10 18-24 Hz FilterWizard blocks on the NRO path
(the estimator's input filter inside the Kalman subsystem and the root reference `Filter`) are replaced
by a 4th-order Chebyshev I bandpass like the pilot's: `cheby1(2, 0.5 dB, [fc-2.5, fc+2.5])`, designed at
the model's own rate. **fc = 21.0 Hz = the beta peak of the first half (2-31 s) only**, found with
Elliot's eval_phase recipe; the whole-recording peak (22.5 Hz) is not used. Everything else (data,
Kalman, NRO, trigger, artifact, blanking windows) is the step-1 model, copied from the step-1 builds.
Scoring is unchanged: the same zero-phase truth, first-half offset, second half scored.

## Result

* **The bandpass is what limits phase locking.** With the low-order filter, closed loop, second half,
  within ±45°: 4096 Hz goes from 35% to **65%**, and 250 Hz without the artifact from 35% to **63%**.
  With the pilot's top-quartile gate: **91%** at 4096 Hz and **87-88%** at 250 Hz (was 35-38%).
  The circular SD halves (103° to 54-56°).
* **The review's "~80% within ±45° gated" holds** at 4096 Hz and at 250 Hz without the artifact. It does
  not hold for the 250 Hz artifact model as built (gated 70-72%, ungated 46-49%), because that model
  blanks the Kalman for 28 ms after every pulse (step 3). Step 5 looks at the artifact path.
* **The sampling-rate penalty is small once the filter is fixed:** without the artifact, 250 Hz is 2-3
  points behind 4096 Hz ungated (63% vs 65%) and 3-4 points gated (87-88% vs 91%).
* The 250 Hz offset is large (+60 to +104°, anti-alias + delay + filter delay) but constant enough that
  one first-half number carries over: the closed-loop bias is -7 to -9° in every condition.

## Closed loop, second half: cheby10 (step 2) vs low-order bandpass (step 4)

Both re-aimed with their own first-half offset; only pulses from 31 s on are scored, against the same zero-phase truth. "gated" = only pulses whose truth envelope is in the first-half top quartile (the pilot's gate); "causal gate" = only pulses whose causal NRO amplitude at the decision sample is in that run's first-half top quartile (post hoc on the same pulses).

| Condition | SD cheby10 → low-order | within ±45: cheby10 → low-order | within ±90: cheby10 → low-order | gated ±45: cheby10 → low-order | causal gate ±45: cheby10 → low-order | bias (low-order) |
|---|---|---|---|---|---|---|
| 4096 Hz, nearest | 102.9 → **54.1** | 35.0% → **65.0%** | 62.6% → 87.9% | 37.5% → **90.8%** | 43.9% → 91.0% | -7.2 |
| 4096 Hz, nearest, no artifact | 102.9 → **53.9** | 35.0% → **65.4%** | 62.8% → 87.8% | 37.0% → **90.8%** | 44.0% → 91.1% | -7.6 |
| 250 Hz, nearest | 114.6 → **78.4** | 30.9% → **46.2%** | 58.8% → 74.6% | 32.6% → **69.6%** | 35.5% → 61.8% | -8.4 |
| 250 Hz, nearest, no artifact | 103.8 → **55.9** | 34.7% → **62.6%** | 62.5% → 87.0% | 35.3% → **86.6%** | 41.7% → 87.8% | -8.4 |
| 250 Hz, predict | 110.1 → **73.6** | 31.5% → **49.0%** | 60.5% → 76.9% | 36.3% → **72.4%** | 35.8% → 65.9% | -9.0 |
| 250 Hz, predict, no artifact | 103.6 → **54.7** | 34.6% → **63.4%** | 62.6% → 88.0% | 35.4% → **87.7%** | 40.2% → 88.6% | -7.5 |

## Filter term: predicted (formula, no pulse data) vs measured (every pulse, all 8 targets)

| Model | fs | filter term predicted | measured (artifact run) | measured (no artifact) | group delay at 22.5 Hz |
|---|---|---|---|---|---|
| 4096 Hz | 4096 | +30.6 ± 51.6 | +33.9 ± 51.1 | +34.0 ± 51.0 | 79 ms |
| 250 Hz, nearest | 250 | +63.4 ± 53.4 | +65.6 ± 53.2 | +66.9 ± 52.5 | 79 ms |
| 250 Hz, predict | 250 | +63.4 ± 53.4 | +65.5 ± 53.1 | +66.9 ± 52.2 | 79 ms |

At 250 Hz the filter term includes the causal anti-alias filter (both in the formula and in the data). For comparison, cheby10's term was +86.2 ± 106.0 predicted, +89 to +91 ± 103 measured, group delay 265 ms.

## Open loop (aim offset 0), calibrated post hoc with the first-half offset

| Condition | first-half offset | uncalibrated: bias / SD / ±45 | calibrated: bias / SD / ±45 / ±90 | gated ±45 | causal gate ±45 | pulses/s |
|---|---|---|---|---|---|---|
| 4096 Hz, nearest | +39.9 | +32.4 / 53.9 / 54.4% | -7.5 / 53.9 / 65.8% / 87.9% | 90.9% | 91.0% | 21.7 |
| 4096 Hz, nearest, no artifact | +39.8 | +32.3 / 53.8 / 54.5% | -7.5 / 53.8 / 65.8% / 88.1% | 91.3% | 91.1% | 21.7 |
| 250 Hz, nearest | +92.4 | +85.1 / 77.5 / 22.8% | -7.2 / 77.5 / 46.0% / 75.0% | 69.1% | 60.7% | 21.2 |
| 250 Hz, nearest, no artifact | +103.5 | +95.8 / 56.6 / 14.6% | -7.6 / 56.6 / 61.8% / 87.0% | 86.1% | 87.2% | 21.2 |
| 250 Hz, predict | +59.7 | +52.6 / 73.6 / 35.5% | -7.1 / 73.6 / 49.3% / 76.8% | 72.6% | 62.3% | 20.1 |
| 250 Hz, predict, no artifact | +70.2 | +63.2 / 54.9 / 30.7% | -6.9 / 54.9 / 63.3% / 88.1% | 88.0% | 87.2% | 20.0 |

## Checks

* **Prediction:** the filter term's formula (spectrum-weighted cross-response of the truth filter and
  the low-order filter, no pulse data) gives +30.6 ± 51.6° at 4096 Hz and +63.4 ± 53.4° at 250 Hz;
  measured +33.9 ± 51.1° and +65.5 to +66.9 ± 52-53°. Group delay at 22.5 Hz: 79 ms (cheby10: 265 ms).
* **Filter centre (sensitivity, Python replica):** centring the filter on the whole-recording peak
  (22.5 Hz, which uses second-half data) is not better: 62.1% vs 65.4% at 4096 Hz, 61.9% vs 63.4% at
  250 Hz predict (no artifact). The leakage-free choice costs nothing.
* **Replica:** the Python replica run through the same protocol gives exactly the Simulink closed-loop
  numbers in every no-artifact condition (65.4%, 62.6%, 63.4%; gated 90.8%, 86.6%, 87.7%), and on the
  open-loop runs it fires the identical pulses as Simulink in all 40 runs checked (250 Hz nearest and
  predict with and without the artifact, 4096 Hz without; phase differences below 1e-10 rad), so step 5
  can use it.

## Audit

* Simulink filter blocks match the offline SOS to 1e-13 (all six models); only the two NRO-path
  FilterWizards were replaced (the three in the other estimators' cascade are untouched; the build
  asserts exactly which two blocks it edits).
* Same zero-phase truth and 4096 Hz chain as steps 1-3 (fingerprints checked before scoring).
* Offsets use first-half pulses only (latest pulse used: 30.996 s); every closed-loop run aimed at
  exactly target - offset (checked per run); only pulses from 31 s on are scored.
* Open-loop and closed-loop numbers agree within 1 point in every condition.

Files: `STEP4_TABLE.md`, `step4_closed_loop.csv`, `step4_open_loop.csv`, `step4_bandpass_prediction.csv`,
`step4_bandpass_measured.csv`, `closed_loop_offsets_lo.csv`; models `*_lo4.slx`, filter `lo4_info.mat`.
