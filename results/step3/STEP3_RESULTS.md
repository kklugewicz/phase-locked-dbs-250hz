# Step 3: error budget, predicted vs measured, term by term

Every NRO pulse of the step-1 runs (8 targets pooled, pulses after 2 s) has its zero-phase error split
into terms that add up exactly (largest telescoping error 1.7e-13 deg):

    e_zp = quantization + decision-to-stim delay + estimator + chain + bandpass
    estimator = NRO noise (NRO vs analytic phase of its own input) + artifact/blanking
    chain     = anti-alias (250 Hz only) + 250 Hz bandpass vs the same design at 4096 Hz

The estimator split needs the Kalman/bandpass internals, so it comes from re-runs of the same models
that also saved them (`s3_*` runs). Predictions come from formulas and the recording's spectrum only,
never from pulse data. The full table with every number is `STEP3_TABLE.md`.

## What the table shows

| Term | Predicted | Measured (250 Hz, nearest) | Verdict |
|---|---|---|---|
| Trigger quantization | 0 ± 9.2 (SD = 360·f/(fs·√12)) | -0.3 ± 9.2 | formula holds; mean is 0 because both of the model's rules pick the nearest sample (the review's 180·f/fs mean is for a first-sample-past-target rule) |
| Decision-to-stim delay | +32.0 (one sample, 360·f/fs) | +31.6 ± 4.8 | formula holds; the predict rule cancels it on average |
| Anti-alias lag | +32.4 ± 4.5 (33.9 at 22.5 Hz; review ~34) | +32.5 ± 5.3 | formula holds; nearly constant, so calibration removes it |
| 250 Hz vs 4096 Hz bandpass | -1.3 ± 1.1 | -1.2 ± 1.5 | negligible |
| **Bandpass (cheby10 18-24 Hz vs zero-phase truth)** | **+86.2 ± 106.0** | **+89.3 ± 103.4** | **the largest term at every rate (4096 Hz: +91.0 ± 103.3)** |
| NRO estimator noise | none expected | +0.2 ± 5.1 | small |
| Kalman blanking alone, 12 ms | no closed form | -1.6 ± 21.5 | second largest |
| Kalman blanking alone, 28 ms | no closed form | -12.5 ± 47.3 | this is the 250 Hz "artifact" penalty |
| Artifact + 28 ms blanking | no closed form | -12.3 ± 49.8 | the artifact itself adds only ~2-3 deg of spread |
| Total vs zero-phase truth | | +144.7 ± 116.9 | 4096 Hz: +94.0 ± 104.6; 250 Hz predict: +113.7 ± 113.9 |

1. **Every term that has a formula lands within about 3 deg of it**, mean and spread, at both rates.
2. **The ~100 deg spread is the bandpass, not the sampling rate.** The cheby10 18-24 Hz filter has
   a 265 ms group delay at 22.5 Hz, so each 1 Hz of beta drift moves the phase by ~95 deg; this
   patient's instantaneous beta frequency wanders between 19.8 and 24.8 Hz (5-95%), which is the
   predicted ±106 deg. The term is identical at 4096 and 250 Hz. This is why step 4 decides the claim.
3. **What looked like a 250 Hz artifact penalty is the Kalman blanking window.** Blanking 28 ms
   (60% of each beta cycle) with no artifact at all already gives ±47 deg; adding the artifact moves
   it to ±50 deg. At 12 ms the blanking costs ±21-23 deg at both rates.
4. **Quantization and delay are as predicted**: nearest-sample quantization has mean 0 and SD 9.2 deg
   at 250 Hz, and the one-sample decision-to-stim delay adds +32 deg, which the predict rule removes
   on average (quantization -32.1 + delay +31.7).

## Elliot's "zero-phase anti-alias" condition had a timing bug

`build_model.m` makes the 'ideal' 250 Hz data with `resample`, whose first output sample sits at
the recording's first sample time (1/4096 s), but labels sample m as m/250 s. Every sample is therefore
labelled 3.756 ms late (a 30.5 deg lag at 22.5 Hz); a shift search on the data gives 3.760 ms. So that
run was not zero-phase: it kept a +27.9 deg chain term, almost as much as the causal filter's +31.3.

I re-ran the same model on the same zero-phase data with correct time labels (`make_ideal_fixed.py`,
`s3_port_250n_idealfix`):

| 250 Hz nearest, artifact, NRO | chain term predicted | chain term measured | total vs 4096 Hz chain |
|---|---|---|---|
| causal anti-alias (step 1) | +31.1 | +31.3 ± 5.5 | +50.8 ± 51.2 |
| Elliot's ideal data (labels 3.76 ms late) | +27.8 | +27.9 ± 3.9 | +46.1 ± 70.9 |
| same model, correct labels | -1.3 | -1.2 ± 1.3 | +19.2 ± 69.8 |

With the labels fixed the anti-alias lag disappears, as predicted. Separately, both 'ideal' runs have a
larger artifact/blanking term than the causal run (±69 vs ±50 deg); I have not traced that one, and it
does not change the chain term.

## Audit

* Same zero-phase truth (zp) and 4096 Hz chain (c4096) as steps 1-2: the rescoring checks both
  fingerprints against step 1's `refs_info.mat` before scoring, and every run's own eval_phase output
  is reproduced to 1e-6 deg.
* Terms add up exactly for every pulse; the offline filter models match the Simulink filters
  (cheby10 at 4096 Hz to 3.4e-8 relative error, at 250 Hz to 8.0e-13; the 250 Hz causal data equal
  the anti-aliased 4096 Hz recording sampled at 250 Hz to 1.3e-12).
* The `s3_*` re-runs change one thing each relative to the step-1 condition they name (extra signals
  saved, Kalman window 28 ms or no blanking where the tag says `_w28`/`_w1`) and reproduce the step-1
  totals (e.g. 4096 Hz nearest: +94.0 ± 104.6 in both).
* Predictions use only the recording's spectrum and the filter designs; no pulse data.

Files: `STEP3_TABLE.md` (full table), `step3_terms_by_condition.csv`, `step3_estimator_split.csv`,
`step3_predictions.json`, `step3_idealfix.csv`, `step3_pulse_terms.csv` (every pulse, every term).
