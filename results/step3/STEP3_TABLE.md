| Term | Predicted (deg) | Measured 4096 Hz, nearest | Measured 250 Hz, nearest | Measured 250 Hz, predict | Fix |
|---|---|---|---|---|---|
| Trigger quantization (estimate at the decision sample minus target) | nearest: +0.0 ± 9.2 at 250 Hz, +0.0 ± 0.6 at 4096 Hz (SD = 360·f/(fs·√12)); predict rule: -32.0 ± 9.2. The review's mean 180·f/fs = 16.0° holds for a first-sample-past-target rule; the model's rules pick the nearest sample, mean 0 | -0.0 ± 0.6 | -0.3 ± 9.2 | -32.1 ± 9.9 | Sub-sample scheduling (step 5) removes it; negligible at 4096 Hz |
| Decision-to-stim delay (model fires one sample after deciding) | +360·f/fs: +32.0 at 250 Hz, +2.0 at 4096 Hz | +2.0 ± 0.9 | +31.6 ± 4.8 | +31.7 ± 5.1 | Predict rule aims one sample early and cancels the mean (quant + delay = 0); or schedule the pulse |
| Anti-alias lag (4th-order Butterworth 100 Hz, causal, 250 Hz only) | +32.4 ± 4.5 spectrum-weighted; 33.9° at 22.5 Hz (review: ~34°) | 0 (no anti-alias) | +32.5 ± 5.3 | +32.5 ± 4.2 | Nearly constant (SD ~5°): first-half calibration removes it (step 2) |
| 250 Hz bandpass vs the same design at 4096 Hz | -1.3 ± 1.1 | 0 | -1.2 ± 1.5 | -1.2 ± 2.1 | None needed |
| Bandpass phase: cheby10 18-24 Hz vs zero-phase truth (20-25 Hz) | +86.2 ± 106.0 spectrum-weighted (filter phase -134° at 22.5 Hz, group delay 265 ms, so ~95° per Hz of beta drift) | +91.0 ± 103.3 | +89.3 ± 103.4 | +88.6 ± 103.8 | Low-order bandpass (step 4); the largest term at every rate |
| Estimator noise: NRO vs analytic phase of its own input (no artifact, no blanking) | Same at both rates (the NRO is an exact discretization) | +0.2 ± 6.2 | +0.2 ± 5.1 | +0.1 ± 5.0 | Inherent to the NRO; amplitude gating (step 5) keeps the cleaner cycles |
| Kalman blanking alone (no artifact): model window, 12 ms | No closed form. Scale: while blanked the Kalman free-runs its AR(2) model (resonance 26.5 Hz vs beta 22.5 Hz), drifting ~17° (4096) / ~12° (250) per stretch; one stretch per pulse, so 12 ms blanks ~27% of every beta cycle | -1.6 ± 23.4 | -1.6 ± 21.5 | -1.3 ± 20.9 | Shorter blanking, or none if the front end keeps the artifact small; fewer pulses (step 5) |
| Kalman blanking alone at 28 ms (the 250 Hz artifact window) | Scale: ~35° drift per stretch; 28 ms blanks ~60% of every cycle | n/a | -12.5 ± 47.3 | -11.7 ± 47.0 | as above |
| Artifact + blanking (the model's artifact runs: 12 ms at 4096, 28 ms at 250 Hz) | No closed form (template residue after blanking) | -1.6 ± 23.2 | -12.3 ± 49.8 | -12.7 ± 48.5 | Percept-style front end, random sub-sample pulse offsets, fewer pulses (step 5) |
| Total against the zero-phase truth | sum of predicted means, estimator/blanking excluded: +88.2 (4096), +149.3 (250 nearest), +117.3 (250 predict) | +94.0 ± 104.6 | +144.7 ± 116.9 | +113.7 ± 113.9 |  |

Measured = signed mean ± circular SD over all pulses (8 targets pooled, artifact runs unless noted). Terms add up exactly to the zero-phase error of every pulse (max telescoping error 1.7e-13°).

Elliot's "zero-phase anti-alias" data: samples are labelled 3.760 ms late (expected 3.756 ms from resample's time base), a 30.5° lag at 22.5 Hz, so that run kept a +27.8 ± 4.3 chain term (measured +27.9 ± 3.9) instead of the -1.3 a correct label gives.

| 250 Hz nearest, artifact, NRO | chain term predicted | chain term measured | total vs zero-phase truth | total vs 4096 Hz chain |
|---|---|---|---|---|
| port_250n (causal anti-alias, step 1) | +31.1 | +31.3 ± 5.5 | +144.7 ± 116.9 | +50.8 ± 51.2 |
| port_250n_ideal (Elliot, labels 3.76 ms late, step 1) | +27.8 | +27.9 ± 3.9 | +141.0 ± 122.7 | +46.1 ± 70.9 |
| s3_port_250n_idealfix (same model, correct labels) | -1.3 | -1.2 ± 1.3 | +120.0 ± 124.5 | +19.2 ± 69.8 |
