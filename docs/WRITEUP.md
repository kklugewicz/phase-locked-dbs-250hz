# Re-testing Elliot's PLDBS phase-locked DBS model: the five review steps

Dec 5, 2026 · @Kyle Klugewicz

## Bottom line

Neither of Elliot's loops phase-locks as built: against one shared zero-phase truth, every condition is at chance (17-24% within ±45°). The sampling rate is not what limits it. With a low-order bandpass, a Percept-style front end with a 16 ms blanking window, and a causal amplitude gate, 90-92% of pulses land within ±45° at 250 Hz, against 95% at 4096 Hz, on Elliot's recording. Across 34 hemispheres of 19 patients with a realistic artifact, 250 Hz stays 2-3 points behind 4096 Hz with the same gate, at about a fifth of the power, and runs on 12-bit numbers where 4096 Hz needs about 20.

![Figure 1](figures/figure1.png)

*Figure 1 data: Simulink runs (steps 1-4) and the validated Python replica (step 5) · dataset1, second half (31-60 s), 8 targets · 250 Hz uses sample-locked pulses (predict trigger); with the artifact the window is 28 ms until step 5, then 16 ms · gate = causal NRO amplitude in its first-half top quartile, about 3 pulses/s*

- **The bandpass was the limit.** cheby10's 265 ms group delay turns the patient's beta-frequency drift into a \~103° spread at every rate. A 4th-order bandpass halves it and lifts closed-loop accuracy from 35% to 63-65% (step 4).
- **The review's main claim holds:** with the low-order bandpass and the pilot's gate, 91% at 4096 Hz and 87-88% at 250 Hz without the artifact, above the expected \~80% (step 4).
- **The 250 Hz lag is constant and calibrates out.** The anti-alias lag (+32°) and the one-sample delay (+32°) match their formulas within 1°, and one first-half offset removes them (steps 2-3).
- **The artifact costs what the blanking window costs.** A front end that rings briefly and a 16 ms window (at least 12 ms after every pulse) cut the 250 Hz artifact penalty from 14-16 points to about 5; stimulating every third cycle removes it (step 5).
- **Template subtraction wins back 1-8 points at 250 Hz.** It needs 8-12 ms still bridged after it, and counting the window from the pulse adds nothing. On patient 2 the bigger loss is the bridging itself (13-14 points on R1-2's 22 Hz band with no artifact at all), so a better gap filler is the next lever there (next step 1).
- **A realistic artifact needs subtraction at either rate.** With a charge-balanced artifact (4-10 ms recharge) or the Percept's 1 Hz high-passes, every window counted from the flag fails at 4096 Hz as at 250 Hz (26-45% within ±45°, chance 25%). Subtraction plus 8-20 ms of bridging brings both back, and 250 Hz then sits within 2.5 points of 4096 Hz (next step 2).
- **Across 34 real hemispheres, 250 Hz on the flag matches 4096 Hz.** With the artifact it is 0.8 points ahead, with the causal gate 1.8 points behind, at every beta frequency from 12.5 to 30 Hz; accuracy falls at high beta only through the artifact (next step 3).
- **The error budget closes across beta.** The bandpass's drift-to-spread is nearly the whole error at both rates; every 250 Hz term matches its prediction once aliasing and the NRO's step jitter are counted; only the artifact's cost grows with beta, and the copies' high-beta drop came from how they were built (next step 4).
- **Where in a burst a pulse lands matters more than where the threshold sits.** A causal device is about 29 points less accurate before a burst's peak than after it, and a gate that fires only while the NRO amplitude rises is the best causal gate: at the same 80% burst coverage it is 6.3 points more accurate than the fixed threshold (77.3% against 71.0%), and it beats even the oracle gate. A running percentile keeps the gate open a quarter of the time on every hemisphere, where the fixed threshold drifts to 9-52% (next step 5).
- **The rate is the largest lever on power, and at 250 Hz the gate is the next.** At the central cost assumptions the 250 Hz device with the fixed gate draws 10.9 µW and the same gate at 4096 Hz 58.5 µW, 5.4 times as much (1.9-10.3 times across the assumption sets), for 1.8 points more accuracy. At 4096 Hz the cost is compute; at 250 Hz it is stimulation until a gate is on, and the rising gate is the front from 50 to 90% burst coverage (next step 6).
- **The estimator matters more than the rate, but no cheaper one beats the NRO.** At the same coverage ecHT is 6.0 points more accurate for twice the compute, SOGI and OscillTrack are level for a quarter less, and zero crossing is 19.5 points worse. Waking the NRO only while a 5 Hz envelope is up saves 37% of the compute for 1.2 points, if it restarts on its forced response (next step 7).
- **250 Hz runs on 12-bit numbers; 4096 Hz needs about 20.** At 12 bits the 250 Hz chain is as accurate as in floating point (−0.2 points with the gate), where the same chain at 4096 Hz loses 2.8 points at 16 bits and freezes in 25 of 34 hemispheres at 12; Elliot's freezes in 3 at 16. Both causes come from the rate: the 4096 Hz bandpass's poles sit 16 times closer to z = 1, and its stored values span 8 more bits above its input. No Cortex-M board is connected, so cycle counts stay modelled (next step 8).
- **A second patient agrees on the rate, not on the ceiling.** With the same 100 Hz front end at both rates, 250 Hz is level with 4096 Hz or ahead (56-59% within ±45° on L2-3 and the 16 Hz band without the artifact; sample-locked pulses stay level with it). But its best is 58-59% against dataset1's 63-65%, the blanking window has to be chosen per patient, and a first-half gate threshold stops working when beta grows (step 5).
- **Three problems in Elliot's code:** the "zero-phase anti-alias" data is labelled 3.76 ms late; the 4096 Hz design has no front-end low-pass, which costs it 6-13 points on the second patient's broadband recording (dataset1 has almost no power above 100 Hz); and the artifact templates are not charge-balanced.

## Next steps

These eight steps were set after review steps 1-5, which answered question 1 on two patients, tested one gate and put no cost on anything. All eight have now run, in order, each checked before the next. The results are under Next steps: results, and the table says where each question stands after them.

| Question | Where it stands after the eight next steps | What is left |
| --- | --- | --- |
| 1. How much phase accuracy does a 250 Hz implant cost, where does the loss come from, and how much can DSP win back? | **Cost:** on 34 hemispheres of 19 patients with a charge-balanced artifact, 250 Hz is level with 4096 Hz without a gate (0.8 points ahead) and 1.8 points behind with the same causal gate, 3.0-3.3 at the same burst coverage; that gap comes from which samples the gate lets through, not from the phase at them (next steps 3 and 5). **Sources:** the bandpass's drift-to-spread is nearly the whole error at both rates; every 250 Hz term matches its prediction across beta, and only the artifact's cost grows with it (next step 4). **Win-back:** template subtraction with 8-12 ms still bridged (next steps 1-2), then the rising gate, +6.3 points at the same coverage (next step 5), and ecHT, +6.0 for twice the compute (next step 7). | A better gap filler than the Kalman bridge (on patient 2 the bridging alone cost 13-14 points with no artifact). ecHT or SOGI behind the rising gate, which no step ran. |
| 2. Gating | Nine causal gates and the oracle as accuracy-against-coverage curves on the cohort: a gate that fires only while the NRO amplitude rises is the best causal gate at every coverage, 6.3 points above the fixed threshold at 80%. It even beats the oracle, which opens at the true onset, because pulses before a burst's peak are 29 points less accurate. A running percentile keeps the open share at 23-28% on every hemisphere for under 2 points. A 5 Hz envelope can wake the NRO and save 37% of its compute for 1.2 points (next steps 5 and 7). | The envelope waking the NRO at a low threshold with the rising gate choosing the pulses (not run); the rising gate at 4096 Hz. |
| 3. Phase error per unit energy | At the central cost assumptions the gated 250 Hz device draws 10.9 µW and 4096 Hz with the same gate 58.5 µW (1.9-10.3 times as much across the assumption sets), for 1.8 points more accuracy. At 250 Hz the gate is the main lever, and the rising gate is the front from 50 to 90% burst coverage (next step 6). SOGI and OscillTrack match the NRO for a quarter less compute, ecHT gains 6 points for twice the compute (next step 7), and 250 Hz runs on 12-bit numbers where 4096 Hz needs about 20 (next step 8). | Cycles measured on a Cortex-M board in place of step 6's model (none is connected to this PC), and a measured energy per pulse in place of the assumed one. |

1. **Count the blanking window from the pulse (question 1, win-back).** It now starts at the flag sample, so a sub-sample pulse gets only 8-12 ms of a 12 ms window and needs 16 ms instead. Blank through 12 ms after each pulse's own time, re-run E2's sub-sample rows and patient 2, and also try subtracting an average artifact template instead of bridging. Expected: sub-sample pulses reach the sample-locked level, cutting their artifact cost on patient 2 from 6-9 points toward 2-3.
2. **Make the artifact path realistic and the same at both rates (question 1, cost).** Elliot's pulse templates are not charge-balanced (net area about -25% of the absolute area), which is why the 1 Hz high-passes rang for \~160 ms. Build charge-balanced biphasic templates, run the full Percept front end (two 1 Hz high-passes and two 100 Hz low-passes), and give the 4096 Hz reference the same front end. On dataset1 the 4096 Hz design saw the artifact with no front end, so its 5-point lead mixes rate and front end; on patient 2, with one front end at both rates, the artifact cost 4096 Hz about 1 point and sample-locked 250 Hz 2-3.
3. **Freeze the pipeline and run every ds004998 patient (question 1, cost and high beta).** Put the first-half rules in one config (band from the first-half peak, window from first-half SD, one offset, gate threshold from a sensing-only run), then run 4096 vs 250 Hz, with and without the artifact, on every hemisphere with a beta peak (20 patients; rest, off medication first). Report the 250 − 4096 Hz difference per hemisphere with a bootstrap confidence interval, accuracy against each hemisphere's beta frequency (real high beta in place of time-scaling), and how often the first-half peak is still the second-half peak. Size: the files carry MEG (0.8-2 GB each), so extract the LFP once; roughly 500 runs of 1-3 min, an overnight batch on this PC.
4. **Redo the error budget on the cohort, across beta frequency (question 1, sources).** Plot each term's prediction against its measurement versus beta peak: anti-alias lag, one-sample delay, quantization jitter, and the bandpass's drift-to-spread term. Add a blanking term: test whether the bridged fraction of samples (pulses/s × window) explains the artifact cost across k, window and beta frequency (dataset1: 65% at 8% bridged, 51% at 56%). Score twice more with ±1.5 and ±4 Hz truth bands, and re-run the time-scaled copies with the bands scaled too and truth and device on one centre, to trace the rest of the high-beta drop.
5. **Gating as accuracy-vs-coverage curves (question 2).** Sweep each gate's threshold and plot % within ±45° against coverage, as the share of truth beta bursts that get a pulse and as pulses/s. Gates: today's fixed first-half percentile, a running percentile over the last 10-30 s (patient 2 is the test: the fixed threshold passed 38-45% of its second half), hysteresis, a minimum burst length, rising envelope only, and narrowband SNR; envelopes: NRO amplitude, causal Hilbert, rectify and low-pass. The oracle gate on the truth envelope gives the upper curve, so the gap is what a causal gate gives up. Run at 250 Hz with the artifact and at 4096 Hz for reference.
6. **Put a cost on every configuration already run (question 3).** Count operations per sample for each block (anti-alias filter, Kalman bridge, 10th- vs 4th-order bandpass, NRO, scheduler, gate) at 4096 and 250 Hz, and add sensing (samples/s) and stimulation (pulses/s × energy per pulse from the template), with the per-operation and per-pulse figures stated as assumptions. Score each configuration by energy per on-target pulse and plot accuracy against power with its Pareto front. Step 5 already has the levers: every third cycle keeps 62-66% at a third of the pulses, and the causal gate keeps 90-92% at a seventh. Expect stimulation to dominate at 250 Hz, which would make the gate and k the main levers.
7. **Add cheaper estimators, then run them only when needed (question 3, and question 1's win-back).** Put zero-crossing, a fixed SOGI, OscillTrack and ecHT from the pilot's estimators.py into the closed loop at 250 Hz with the artifact, scored the same way. That gives the Pareto front more than one estimator and tests in closed loop the pilot's finding that the estimator matters more than the rate. Then let a cheap envelope gate wake the phase estimator, and weigh the cycles it needs to settle against the energy saved.
8. **Fixed point (question 3).** Quantize coefficients and states to 16 and 8 bits for the 250 Hz chain and for Elliot's 4096 Hz chain. At 4096 Hz a beta bandpass has its poles within about 0.03 rad of z = 1, where coefficient rounding moves the passband most, so 250 Hz should need fewer bits as well as fewer operations. With an STM32 or other Cortex-M board, time the chain with its cycle counter to replace operation counts with measured cycles.

Steps 3-8 each ended in a figure for the report, all in the results below: accuracy against beta frequency (3), the error budget (4), gating curves (5), accuracy against power (6), the estimators and the wake gate against the NRO (7), and accuracy against word length (8).

## Setup

Every number comes from Elliot's own Simulink loop and recording, scored against one zero-phase truth. The models are from [his repository](https://github.com/elliotjerng/PLDBS) (commit 39d252e), run on Kyle's PC; the recording is his dataset1 (4096 Hz, beta peak 22.5 Hz). The only edit to his models: Buffer blocks swapped for an exact Tapped Delay equivalent, because the DSP System Toolbox is not installed.

**The loop, each sample:** optional stimulation artifact added to the input, then a Kalman AR(2) filter that bridges a blanking window after each pulse (12 ms at 4096 Hz, 28 ms at 250 Hz), the cheby10 18-24 Hz bandpass, the NRO phase and amplitude estimator, a trigger rule, and the pulse one sample later. At 250 Hz the recording first goes through a causal anti-alias low-pass.

**Trigger rules:** *shipped* fires when the phase is within ±0.02 rad of the target; *nearest* fires on the sample nearest the target crossing; *predict* fires one sample early to cancel the decision-to-pulse delay; *scheduled* (step 5 only) puts the pulse at the predicted sub-sample crossing.

**Scoring, the same in every step:**

- **Truth (zp):** the 4096 Hz recording, 2 Hz high-pass, Butterworth 20-25 Hz run forward and backward (zero phase), Hilbert phase at each pulse time. One array scores every run at every rate.
- **4096 Hz chain (c4096):** the model's own bandpass on the clean 4096 Hz input. It isolates what the sampling rate adds.
- **Error** = truth phase at the pulse minus the target, positive = late. Reported as signed bias (circular mean), circular SD and % of pulses within ±45° (chance is 25%), 8 targets pooled, pulses after 2 s.
- **Split:** from step 2 on, 2-60 s is split at 31 s. The first half sets one offset per condition and every threshold; only the second half is reported. *Closed loop* means re-running the model aimed at target minus that offset.
- **Gates:** the *oracle gate* is the pilot's gate, keeping pulses whose truth envelope is in its first-half top quartile (a device cannot see this). The *causal gate* uses the NRO's own amplitude at the decision sample, above its first-half 75th percentile.

**Python replica:** step 5 runs on `replica.py`, a sample-by-sample port of the loop. It fires the same pulses as Simulink in all 40 runs compared (phase differences below 1e-10 rad) and reproduces the step 2 and step 4 closed-loop numbers exactly.

## Step 1: one shared reference for every rate

Against the shared zero-phase truth, all of Elliot's conditions sit near chance: 17-24% of pulses within ±45° (chance is 25%), at 4096 Hz as much as at 250 Hz. His per-rate reference hid this, because it shares the model's own bandpass.

| Condition (NRO estimator) | pulses/s | vs truth: bias / SD / ±45 | vs 4096 Hz chain: bias / SD / ±45 | Elliot's reference: bias |
| --- | --- | --- | --- | --- |
| 4096 Hz, shipped trigger | 20.5 | +92.7 / 104.5 / 24.0% | +0.4 / 22.9 / 94.1% | +0.4 |
| 4096 Hz, nearest | 21.6 | +94.0 / 104.6 / 23.8% | +0.5 / 23.3 / 93.9% | +0.5 |
| 4096 Hz, nearest, no artifact | 21.6 | +94.4 / 104.7 / 23.6% | +0.5 / 23.6 / 93.8% | +0.5 |
| 250 Hz, shipped (±0.02 rad) | 1.5 | +149.3 / 107.6 / 17.7% | +62.8 / 20.1 / 7.7% | +31.4 |
| 250 Hz, nearest | 21.1 | +144.7 / 116.9 / 19.3% | +50.8 / 51.2 / 38.8% | +19.2 |
| 250 Hz, nearest, no artifact | 21.3 | +154.1 / 107.1 / 17.4% | +61.6 / 24.4 / 16.7% | +30.0 |
| 250 Hz, predict | 20.4 | +113.7 / 113.9 / 22.1% | +18.6 / 49.2 / 67.2% | -12.8 |
| 250 Hz, predict, no artifact | 20.6 | +120.4 / 105.6 / 20.3% | +29.7 / 23.4 / 81.0% | -1.8 |
| 250 Hz, nearest, "zero-phase" anti-alias | 21.1 | +141.0 / 122.7 / 21.0% | +46.1 / 70.9 / 40.0% | +18.0 |

Bias and SD in degrees. All 140 of Elliot's runs, 8 targets pooled, pulses after 2 s.

- **The bandpass is the gap to the truth.** It adds about +92° of lag and a \~105° spread at every rate (truth minus 4096 Hz chain at 4096 Hz).
- **The 250 Hz lag was under-reported by \~31°.** On the shared chain, 250 Hz nearest lags +51° (Elliot's reference: +19°) and +62° without the artifact (his: +30°). That is the anti-alias and 250 Hz filter lag, which a per-rate reference cancels by construction.
- **The "zero-phase" anti-alias condition removes only \~5°** (+46° vs +51°). Step 3 traces this to a timing bug in how that data was made.
- The arHT and zero-crossing estimators do no better against the truth: 20-26% within ±45°.

## Step 2: calibrate on the first half, score the second

One first-half offset per condition carries to the second half within 5-14°, but calibrating lifts Elliot's runs only from 18-24% to 31-35% within ±45°. An offset cannot remove the \~103° spread, which comes from the bandpass (step 3).

| Condition (NRO, vs truth) | offset: first half → second half | closed loop: bias / SD | ±45: uncalibrated → calibrated | + oracle gate | + causal gate |
| --- | --- | --- | --- | --- | --- |
| 4096 Hz, nearest | +97.8 → +90.6 | -6.3 / 102.9 | 24.2% → 35.0% | 37.5% | 43.9% |
| 4096 Hz, nearest, no artifact | +97.8 → +91.3 | -6.1 / 102.9 | 24.1% → 35.0% | 37.0% | 44.0% |
| 250 Hz, nearest | +151.4 → +137.3 | -7.9 / 114.6 | 21.4% → 30.9% | 32.6% | 35.5% |
| 250 Hz, nearest, no artifact | +156.7 → +151.9 | -3.2 / 103.8 | 18.1% → 34.7% | 35.3% | 41.7% |
| 250 Hz, predict | +118.5 → +109.3 | -7.2 / 110.1 | 23.7% → 31.5% | 36.3% | 35.8% |
| 250 Hz, predict, no artifact | +123.8 → +117.5 | -4.2 / 103.6 | 21.5% → 34.6% | 35.4% | 40.2% |

The second-half offset is shown only to measure the carry-over; nothing is fitted to it. The closed loop re-runs each model aimed at target minus the first-half offset and scores only its second half. Subtracting the offset post hoc from the step 1 runs gives the same accuracy within 1-2 points.

**The rate effect alone, against the 4096 Hz chain:** without the artifact, one first-half offset makes 250 Hz as good as 4096 Hz, 93.0% (nearest) and 94.2% (predict) within ±45° against 93.2% at 4096 Hz. With the artifact, 250 Hz stays at 68%; step 3 shows that is the 28 ms blanking window, not the artifact itself.

## Step 3: error budget, predicted vs measured

Every term that has a formula lands within about 3° of it, in mean and in spread. The bandpass is by far the largest term at both rates (+89 ± 103° at 250 Hz, +91 ± 103° at 4096 Hz), and the 250 Hz "artifact penalty" is really the 28 ms blanking window.

Each pulse's error against the truth splits exactly into these terms (largest residual 1.7e-13°). Predictions use only the filter designs and the recording's spectrum, never pulse data.

```latex
e_{\mathrm{zp}} = e_{\mathrm{quant}} + e_{\mathrm{delay}} + \underbrace{e_{\mathrm{NRO}} + e_{\mathrm{blank+art}}}_{\text{estimator}} + \underbrace{e_{\mathrm{AA}} + e_{\mathrm{BP250}}}_{\text{chain}} + e_{\mathrm{bandpass}}
```

| Term | Predicted (°) | Measured, 250 Hz nearest (°) | Fix |
| --- | --- | --- | --- |
| Trigger quantization | 0 ± 9.2 (SD = 360·f / (fs·√12)) | -0.3 ± 9.2 | Sub-sample scheduling (step 5); small at 250 Hz |
| Decision-to-pulse delay | +32.0 (one sample, 360·f / fs) | +31.6 ± 4.8 | One-sample lead (predict), or the first-half offset |
| Anti-alias lag | +32.4 ± 4.5 (33.9 at 22.5 Hz) | +32.5 ± 5.3 | Nearly constant, so the first-half offset removes it |
| 250 Hz vs 4096 Hz bandpass | -1.3 ± 1.1 | -1.2 ± 1.5 | None needed |
| **Bandpass, cheby10 18-24 Hz vs truth** | **+86.2 ± 106.0** | **+89.3 ± 103.4** | **Low-order bandpass (step 4)** |
| NRO estimator noise | none | +0.2 ± 5.1 | None needed |
| Blanking alone, 12 ms | no closed form | -1.6 ± 21.5 | Keep the window short |
| Blanking alone, 28 ms | no closed form | -12.5 ± 47.3 | A front end whose artifact allows 12 ms (step 5) |
| Artifact + 28 ms blanking | no closed form | -12.3 ± 49.8 | The artifact itself adds only 2-3° of spread |
| Total vs truth |  | +144.7 ± 116.9 | 4096 Hz: +94.0 ± 104.6; 250 Hz predict: +113.7 ± 113.9 |

- **Why the bandpass dominates:** cheby10 has a 265 ms group delay at 22.5 Hz, so each 1 Hz of beta drift moves the phase by \~95°. This patient's instantaneous beta frequency wanders between 19.8 and 24.8 Hz (5th-95th percentile), which gives the predicted ±106°.
- **Quantization has mean 0** because both of the model's rules pick the nearest sample. The review's 180·f/fs mean applies to a first-sample-past-target rule.
- **The delay is as predicted:** one sample adds +32° at 250 Hz, and the predict rule removes it on average (quantization -32.1°, delay +31.7°).

**The "zero-phase anti-alias" data had a timing bug.** `build_model.m` makes it with `resample`, whose first output sample sits at 1/4096 s, but labels sample m as m/250 s. Every sample is labelled 3.756 ms late (30.5° at 22.5 Hz), so that run kept a +27.9° chain term. Re-run with correct labels, the lag disappears as predicted:

| 250 Hz nearest, with artifact | Chain term predicted | Chain term measured | Total vs 4096 Hz chain |
| --- | --- | --- | --- |
| Causal anti-alias (step 1) | +31.1 | +31.3 ± 5.5 | +50.8 ± 51.2 |
| Elliot's "zero-phase" data, labels 3.76 ms late | +27.8 | +27.9 ± 3.9 | +46.1 ± 70.9 |
| Same data, correct labels | -1.3 | -1.2 ± 1.3 | +19.2 ± 69.8 |

Both "zero-phase" runs also have a larger artifact and blanking term than the causal run (±69° vs ±50°). That difference is not traced yet; it does not affect the chain term.

## Step 4: low-order bandpass

The low-order bandpass is what makes phase locking work, so the main claim holds. Closed loop, second half, within ±45°: 35% → 65% at 4096 Hz and 35% → 63% at 250 Hz without the artifact; with the pilot's top-quartile gate, 91% and 87-88%.

**Change, and only this change:** both cheby10 18-24 Hz blocks on the NRO path become a 4th-order Chebyshev I bandpass like the pilot's, cheby1(2, 0.5 dB, fc ± 2.5 Hz), designed at the model's own rate. fc = 21.0 Hz, the beta peak of the first half only.

| Condition (closed loop, second half) | circular SD: cheby10 → low-order | ±45: cheby10 → low-order | oracle-gated ±45: cheby10 → low-order | bias, low-order |
| --- | --- | --- | --- | --- |
| 4096 Hz, nearest | 102.9 → **54.1** | 35.0% → **65.0%** | 37.5% → **90.8%** | -7.2 |
| 4096 Hz, nearest, no artifact | 102.9 → **53.9** | 35.0% → **65.4%** | 37.0% → **90.8%** | -7.6 |
| 250 Hz, nearest | 114.6 → **78.4** | 30.9% → **46.2%** | 32.6% → **69.6%** | -8.4 |
| 250 Hz, nearest, no artifact | 103.8 → **55.9** | 34.7% → **62.6%** | 35.3% → **86.6%** | -8.4 |
| 250 Hz, predict | 110.1 → **73.6** | 31.5% → **49.0%** | 36.3% → **72.4%** | -9.0 |
| 250 Hz, predict, no artifact | 103.6 → **54.7** | 34.6% → **63.4%** | 35.4% → **87.7%** | -7.5 |

- **The review's "\~80% within ±45° gated" holds** at 4096 Hz and at 250 Hz without the artifact. With Elliot's 250 Hz artifact model it reaches only 70-72%, because that model blanks 28 ms after every pulse (step 3). Step 5 takes this up.
- **Once the filter is fixed, the sampling-rate penalty is small:** without the artifact, 250 Hz is 2-3 points behind 4096 Hz ungated and 3-4 points gated.
- **The prediction holds:** the formula gives a filter term of +30.6 ± 51.6° at 4096 Hz and +63.4 ± 53.4° at 250 Hz (anti-alias included); measured +33.9 ± 51.1° and +65.5 to +66.9 ± 52-53°. Group delay at 22.5 Hz drops from 265 ms to 79 ms.
- **The leakage-free centre costs nothing:** centring on the whole-recording peak (22.5 Hz, which uses second-half data) gives 62.1% instead of 65.4% at 4096 Hz.
- **The 250 Hz offset is large but stable:** +60° to +104° (anti-alias, delay and filter delay), and the closed-loop bias is -7° to -9° in every condition.
- Open-loop runs calibrated post hoc agree with the closed loop within 1 point in every condition.

## Step 5: scheduling, artifact path, gating, high beta, second patient

With a Percept-style front end and a 16 ms blanking window, 250 Hz with the artifact reaches 60% within ±45° on dataset1 (85-86% with the pilot's gate), and 90-91% with a causal amplitude gate a device can run. The 4096 Hz design gets 65% and 95%. Sub-sample scheduling is worth about 1 point; the front end, the window and the gate decide the rest. A second patient agrees on the rate, with a lower ceiling.

Step 5 runs on the Python replica. Every cell is the second half of a closed-loop run aimed with its own first-half offset; in brackets, the same pulses under the pilot's top-quartile (oracle) gate. Full tables: `results\step5\STEP5_TABLE.md`.

### Sub-sample scheduling vs one-sample lead

Without the artifact, scheduling each pulse at the predicted sub-sample crossing closes the last point of the rate gap. With Elliot's artifact model the 28 ms window dominates, and the trigger rule makes no difference.

| Low-order filter | 4096 Hz nearest | 250 Hz nearest | 250 Hz predict (one-sample lead) | 250 Hz scheduled (sub-sample) |
| --- | --- | --- | --- | --- |
| No artifact | 65.4% (90.8%) | 62.6% (86.6%) | 63.4% (87.7%) | 64.6% (89.6%) |
| Elliot's artifact model, 28 ms window | 65.2% (90.5%) | 47.4% (70.0%) | 48.6% (72.6%) | 49.8% (71.5%) |

With the cheby10 filter every rule sits at 31-35%.

### Artifact path at 250 Hz

The front end decides how long the artifact rings, and the blanking window has to cover it from the pulse, not from the sample. k = stimulate every k-th detected cycle (about 20, 10 and 6.7 pulses/s); physical artifact passed through each front end.

| Front end | Pulse timing | Window | k = 1 | k = 2 | k = 3 |
| --- | --- | --- | --- | --- | --- |
| Elliot's (4th-order Butterworth, 100 Hz) | sample-locked | 12 ms | 27.5% (29.6%) | 29.4% (32.8%) | 37.1% (50.2%) |
| Elliot's (4th-order Butterworth, 100 Hz) | sample-locked | 28 ms | 49.1% (73.0%) | 55.7% (81.7%) | 63.9% (89.4%) |
| Percept-style (two 1st-order 100 Hz low-passes) | sample-locked | 12 ms | 58.6% (82.1%) | 64.9% (89.2%) | 65.3% (88.5%) |
| Percept-style | sample-locked | 16 ms | 60.0% (84.8%) | 63.3% (88.2%) | 65.5% (90.0%) |
| Percept-style | random sub-sample offset | 12 ms | 36.8% (47.5%) | 49.1% (65.3%) | 57.4% (78.4%) |
| Percept-style | random sub-sample offset | 16 ms | 58.0% (83.8%) | 61.6% (87.5%) | 63.3% (89.9%) |
| Percept-style | scheduled sub-sample | 12 ms | 36.4% (47.3%) | 48.5% (65.2%) | 59.9% (85.8%) |
| Percept-style | scheduled sub-sample | 16 ms | 60.4% (85.9%) | 64.6% (87.7%) | 65.6% (89.8%) |
| Percept-style + two 1st-order 1 Hz high-passes | sample-locked | 12 ms | 27.9% (25.6%) | 35.3% (46.3%) | 52.6% (74.9%) |

- **Front end:** through Elliot's 4th-order Butterworth the artifact needs 28 ms of blanking; through two first-order 100 Hz low-passes, 12-16 ms is enough. That recovers about 10 points (49% → 59-60%).
- **Window from the pulse, not the sample:** the model counts the window in samples from the sample the pulse is flagged on. A pulse that lands up to one sample later (random offset, scheduled) gets only 8-12 ms of a 12 ms window, hence 36-37%. A 16 ms window, at least 12 ms after every pulse, restores 58-60%; longer windows cost accuracy again (20 ms: 55-56%, 28 ms: 48-51%).
- **Every 2nd or 3rd cycle:** at k = 3 every configuration with a long enough window is at 62-66% (85-90% gated), about the no-artifact level, with a third of the pulses.
- **High-passes:** adding the pilot's two 1 Hz high-passes drops k = 1 to 26-28%. Elliot's artifact templates are not charge-balanced (net area about -25% of the absolute area), so the high-pass turns each pulse into a \~160 ms tail inside the beta band. Whether recorded artifacts carry such a DC component needs device recordings.

### Configurations carried forward

Two 250 Hz devices were chosen by the lowest first-half SD at k = 1, with no second-half data: **sample-locked** (predict, Percept-style, 16 ms) and **sub-sample** (scheduled, Percept-style, 16 ms). The first pass, before the 16 and 20 ms windows were added, had picked 12 ms and 28 ms; everything below was re-run with the final choice. Without the artifact every model keeps its 12 ms default window.

### Amplitude gating

A causal gate a device can run, stimulating only when its own NRO amplitude is in the top quartile, gives 95% at 4096 Hz and 90-91% at 250 Hz with the artifact, at about 3 pulses/s instead of 20.

| Device | Artifact | Ungated: ±45 (oracle gate) / pulses/s | Causal gate: ±45 / SD / pulses/s |
| --- | --- | --- | --- |
| 4096 Hz, Elliot's design | none | 65.4% (90.8%) / 21.8 | 95.4% / 23.0° / 2.9 |
| 4096 Hz, Elliot's design | on | 65.2% (90.7%) / 21.7 | 95.2% / 23.1° / 2.9 |
| 250 Hz, sample-locked | none | 65.0% (88.2%) / 20.3 | 92.3% / 25.7° / 2.8 |
| 250 Hz, sample-locked | on | 60.4% (85.6%) / 20.1 | 90.0% / 27.9° / 2.8 |
| 250 Hz, sub-sample | none | 65.4% (90.4%) / 19.6 | 92.5% / 26.1° / 2.9 |
| 250 Hz, sub-sample | on | 59.6% (85.9%) / 19.7 | 90.7% / 27.5° / 2.9 |

The gate threshold is the 75th percentile of the causal amplitude over the first half of a sensing-only run (no pulses), and the offset is re-estimated on the gated first half.

### High beta

Without the artifact, 250 Hz keeps up with 4096 Hz at 25 and 30 Hz too; with the artifact it stays about 5 points behind at every frequency.

| Beta peak (truth / device band) | 4096 Hz, no artifact | 4096 Hz, artifact | 250 Hz sample-locked, no artifact | 250 Hz sample-locked, artifact | 250 Hz sub-sample, no artifact | 250 Hz sub-sample, artifact |
| --- | --- | --- | --- | --- | --- | --- |
| 22.5 / 21.0 Hz | 65.4% (90.8%) | 65.3% (90.2%) | 65.0% (88.2%) | 60.2% (85.1%) | 65.4% (90.4%) | 59.8% (85.4%) |
| 25.0 / 25.0 Hz | 58.0% (87.8%) | 58.1% (87.3%) | 58.3% (85.8%) | 53.0% (81.2%) | 59.3% (88.1%) | 52.6% (81.0%) |
| 29.0 / 30.0 Hz | 54.4% (78.8%) | 54.5% (79.0%) | 55.6% (81.7%) | 48.7% (73.2%) | 56.2% (80.8%) | 49.7% (72.5%) |

- dataset1 is time-scaled so that its beta peak moves to 25 and 30 Hz, with every model time constant scaled with it; the artifact and the windows stay in ms.
- Every device loses ground as beta gets faster (4096 Hz: 65% → 54%). Roughly 40% of that is the blanking window, which stays 12 ms while the cycle shortens: with no blanking at all, the drop is 69% → 62% at 4096 Hz and 67% → 62% at 250 Hz.
- The rest of the drop is not traced. The peak finder also places the truth and device bands differently on each scaled copy (29.0 vs 30.0 Hz at the top), which affects every device equally.

### Second patient

On a second patient, 250 Hz again keeps up with 4096 Hz once both see the same front end. Without the artifact, 56-59% of pulses land within ±45° on L2-3 and on R1-2's 16 Hz band; with it, sample-locked pulses stay level with 4096 Hz when the window is chosen on this patient's own first half. The ceiling is lower than on dataset1, and R1-2's first-half peak is a poor target.

- **Data:** [OpenNeuro ds004998](https://openneuro.org/datasets/ds004998), sub-6m9kB5 (the pilot's patient), off medication, at rest: bipolar STN LFP at 2000 Hz, resampled to 4096 Hz, one channel per hemisphere fixed before any run. The first \~2 min have almost no beta peak, so the run uses the 164 s from 122 s to the end, split at 83 s.
- **Bands:** device band = the 1/f-corrected beta peak of the first half (R1-2 22.0 Hz, L2-3 15.5 Hz), truth band = device band, amplitude matched to dataset1 on first halves only. R1-2 on the pilot's 16 Hz band is shown too, flagged: that band was picked from the whole recording.

| Channel (band) | Artifact | 4096 Hz, Elliot's design | 4096 Hz + Percept-style front end | 250 Hz, sample-locked | 250 Hz, sub-sample |
| --- | --- | --- | --- | --- | --- |
| L2-3 (15.5 Hz) | none | 46.9% (62.8%) | 55.9% (74.7%) | 58.4% (75.4%) | 58.7% (75.7%) |
| L2-3 (15.5 Hz) | on | 47.3% (63.0%) | 54.9% (73.9%) | 55.6% (72.3%) | 52.4% (68.1%) |
| R1-2 (22.0 Hz) | none | 37.2% (44.3%) | 43.4% (53.7%) | 44.9% (55.6%) | 45.8% (55.5%) |
| R1-2 (22.0 Hz) | on | 36.9% (44.5%) | 42.6% (52.1%) | 43.2% (53.2%) | 36.7% (44.1%) |
| R1-2 (22.0 Hz), causal gate | none | 45.5% at 14.0/s | 55.1% at 11.6/s | 56.1% at 10.7/s | 56.2% at 10.5/s |
| R1-2 (16.0 Hz, pilot band, not leakage-free) | none | 43.4% (55.5%) | 56.3% (71.6%) | 59.2% (73.1%) | 59.0% (72.6%) |
| R1-2 (16.0 Hz, pilot band, not leakage-free) | on | 44.1% (56.4%) | 55.5% (70.8%) | 56.5% (70.9%) | 52.0% (65.7%) |

Cells: % within ±45° on the second half, oracle-gated in brackets; the causal-gate row gives pulses per second instead. With the artifact, the 250 Hz devices use the window chosen on this patient's first half (12 ms sample-locked, 16 ms sub-sample); both 4096 Hz designs keep 12 ms.

- **Elliot's 4096 Hz design needs a front end on this recording.** dataset1 has almost no power above 100 Hz (3.5e-6 of its beta-band power); this recording has 0.20-1.13. With no low-pass, the Kalman bridges each blanking window from broadband samples. The same Percept-style front end lifts it 6-13 points; with no blanking at all, the 16 Hz band reaches 62.8%.
- **With the same front end, 250 Hz is level with 4096 Hz or ahead.** Without the artifact it is 1.5-3 points ahead on every channel. With the artifact, sample-locked pulses stay 0.6-1.0 points ahead, and sub-sample pulses fall 2.5-6 points behind.
- **The window has to be chosen per patient.** This patient's first half picks 12 ms for sample-locked pulses (16 ms on dataset1) and 16 ms for sub-sample pulses. The artifact then costs 2-3 points with sample-locked pulses and 6-9 with sub-sample pulses; dataset1's 16 ms window would have cost sample-locked pulses 5-7.
- **The ceiling is lower than on dataset1:** at best 58-59% (72-76% gated) on L2-3 and the 16 Hz band, against 63-65% (88-91%).
- **R1-2's first-half peak is a poor target.** Its two beta peaks swap order between the halves (22.0 > 15.5 Hz in the first, 16.0 > 21.5 Hz in the second), so every device stays at 37-46% on the 22 Hz band, and at most 56% with the causal gate.
- **A first-half gate threshold does not carry over here.** Beta-band amplitude rose 28-42% from the first half to the second (on dataset1 it fell about 20%), so the first-half top-quartile threshold passes 38-45% of the second half (dataset1: 13-14%) and the causal gate fires 10-14 pulses/s instead of about 3.

## Next steps: results

The eight next steps above, run in order, each checked before the next. They run on a compiled copy of the replica loop (fastloop.py, numba) that fires the same pulses as replica.py: pulse times, decisions and recorded signals are identical in 30 runs covering every code path, and 9 whole step-5 configurations reproduce every stored statistic (largest difference 1e-14). A 4096 Hz run of patient 2 takes 0.1 s instead of 6.

### Next step 1: blanking counted from the pulse, and template subtraction

Counting the window from the pulse adds nothing at 250 Hz: it gives the same pulses as the 16 ms window step 5 already chose for sub-sample timing. What wins points back is subtracting the average artifact template and then bridging only 8-12 ms after the pulse: +1 to +3 points on dataset1 and +1 to +8 on patient 2, chosen on first-half data. Sub-sample pulses still trail sample-locked ones by 2.6-4.5 points, because a pulse between samples always needs one more bridged sample. On patient 2 the bridging itself is the larger loss: with no artifact at all, the model's 12 ms bridging costs R1-2's 22 Hz band 14 points.

| Blanking and artifact handling | dataset1, sample-locked | dataset1, sub-sample | R1-2 (22 Hz), sample-locked | R1-2 (22 Hz), sub-sample | L2-3 (15.5 Hz), sample-locked | L2-3 (15.5 Hz), sub-sample |
| --- | --- | --- | --- | --- | --- | --- |
| No artifact, nothing bridged | 66.9% | 67.6% | 58.9% | 59.3% | 62.7% | 63.2% |
| No artifact, the model's 12 ms bridging | 65.0% | 65.4% | 44.9% | 45.8% | 58.4% | 58.7% |
| Artifact, 12 ms from the flag (the model) | 58.6% | 36.4% | 43.2% | 36.6% | 55.6% | 42.8% |
| Artifact, 16 ms from the flag | 60.7% | 59.8% | 37.5% | 36.8% | 53.0% | 52.0% |
| Artifact, 12 ms from the pulse | 58.6% | 59.8% | 43.2% | 36.8% | 55.6% | 52.0% |
| Template subtracted, nothing bridged | 41.7% | 40.9% | 40.2% | 41.8% | 42.4% | 41.7% |
| Template subtracted, then 8 ms from the pulse | 51.0% | 58.5% | **47.7%** | **44.4%** | 52.3% | 53.5% |
| Template subtracted, then 12 ms from the pulse | **63.7%** | **61.1%** | 44.5% | 37.8% | **57.4%** | **52.9%** |
| Step 5's choice | 60.7% (16 ms) | 59.8% (16 ms) | 43.2% (12 ms) | 36.8% (16 ms) | 55.6% (12 ms) | 52.0% (16 ms) |

Cells: % of second-half pulses within ±45° (8 targets pooled), 250 Hz, Percept-style front end, every cycle (k = 1); sub-sample means the scheduled trigger. All rows of a column use the same random draws. Bold: the artifact row with the lowest first-half SD, chosen with no second-half data.

- **Counting from the pulse is the per-timing window again.** The window can only end on a sample. For a pulse u samples after the flag (0 < u < 1), 12 ms after the pulse ends at u + 3 samples, so samples 1-3 after the flag are bridged and the first sample used comes 12-16 ms after the pulse: the 16 ms flag window, pulse for pulse, in every sub-sample row. Sample-locked pulses keep the 12 ms window and bridge two samples. Sub-sample pulses therefore always bridge one sample more, and that costs more than their half-point edge without the artifact.
- **Subtraction needs a short bridge after it.** The 25 recorded artifacts differ in shape, not only in size: after subtracting their mean, 42-51 units remain in the first 8 ms and 18 in the next 4 ms, against a beta amplitude of 3.6 (RMS). Scaling the template to each pulse's first sample removes little of it (23 left at 8 ms instead of 32). So subtraction with nothing bridged is the worst row (40-47%), and subtraction followed by 8-12 ms of bridging is the best.
- **Bridging is the bigger loss on patient 2.** With no artifact at all, bridging two samples after each of \~20 pulses/s costs dataset1 about 2 points, L2-3 and the 16 Hz band 3-4.5, and R1-2's 22 Hz band 13-14. Subtraction helps most where it shortens the bridge: R1-2's sub-sample pulses go from three bridged samples to two and gain 7.6 points. On a broadband recording the 250 Hz loss is mostly gap-filling, so the next lever there is a better gap filler than the AR(2) Kalman, or fewer pulses (every k-th cycle, gating).
- **The patient-2 expectation holds on R1-2 only.** Against no artifact with the same bridging, the sub-sample artifact cost falls from 8.9 to 1.4 points on R1-2 and from 7.0 to 3.3 on the 16 Hz band, but only from 6.6 to 5.7 on L2-3. Random pulse offsets (a stimulator not synchronised to the ADC) behave like scheduled pulses: dataset1 57.8% to 58.7%, R1-2 36.7% to 43.3%. At every third cycle (k = 3) the chosen rows reach 63-67% on dataset1, within 2 points of no artifact.
- **Checks.** The model's rows reproduce step 5 exactly (36 of 36 rows of E2, E2b, E5d, E5 and E5b). For sample-locked pulses the pulse-counted windows equal the flag-counted ones in every statistic (12 of 12). In a check run the bridged samples match the definition for all 1,195 pulses: the first sample used comes 12.0-16.0 ms after the pulse, against 8.0-12.0 ms with the model's window. The subtracted signal is exactly the mean template at each pulse's own time. Rows of a column share seeds, the choice uses first-half SD only, only the second half is scored, and each scenario keeps one band, peak and scaling in every row. Files: results\\next\\step1\\ (STEP1\_NEXT.md, step1\_rows.csv, step1\_audit.json).

### Next step 2: a realistic artifact path, the same at both rates

A realistic artifact defeats every blanking window counted from the flag, at 4096 Hz as much as at 250 Hz, and mean-template subtraction followed by 8-20 ms of bridging repairs it at both rates. With that handling chosen on the first half, 250 Hz with the pulse on the flag sample lands within 2.5 points of 4096 Hz in all 12 artifact cases below. The scheduled sub-sample pulse lands between 4.2 points behind and 0.9 ahead.

The artifact is Elliot's 25 recorded templates, either as recorded (net area up to 36% of the absolute area) or charge-balanced: a passive-recharge phase from 2.4 ms after the pulse, with time constant 1, 4 or 10 ms, cancels each template's net area. I found no published recharge time for the Percept, so the three values bracket it. Both rates see the same Percept-style front end (two 1 Hz high-passes, two 100 Hz low-passes) and the same filtered artifact; the 4096 Hz device is Elliot's design with its nearest trigger. Each device picks one of eight handlings by the lowest first-half SD: 12, 16, 20 or 28 ms from the flag, or subtraction plus 8, 12, 16 or 20 ms from the pulse.

| Recording | Artifact | 4096 Hz | 250 Hz, pulse on flag | 250 Hz, scheduled | 250 on flag minus 4096 | 250 scheduled minus 4096 | Best flag window |
| --- | --- | --- | --- | --- | --- | --- | --- |
| dataset1 | None, nothing bridged | 67.6 | 66.7 | 67.4 | -0.9 \[-2.4, +0.5\] | -0.2 \[-1.3, +0.9\] |  |
| dataset1 | Elliot's, as recorded | 61.3 | 61.3 | 58.0 | 0.0 \[-1.9, +1.6\] | -3.3 \[-4.4, -2.3\] | 28.0 |
| dataset1 | Balanced, 1 ms recharge | 65.5 | 65.0 | 63.8 | -0.5 \[-2.1, +1.2\] | -1.7 \[-2.7, -0.7\] | 58.4 |
| dataset1 | Balanced, 4 ms recharge | 59.4 | 58.0 | 57.5 | -1.4 \[-3.8, +0.5\] | -1.9 \[-3.4, -0.5\] | 41.8 |
| dataset1 | Balanced, 10 ms recharge | 51.9 | 52.9 | 52.5 | +1.0 \[-1.2, +3.4\] | +0.6 \[-0.9, +2.2\] | 30.8 |
| Patient 2, R1-2 | None, nothing bridged | 58.9 | 58.4 | 58.9 | -0.5 \[-1.3, +0.2\] | 0.0 \[-0.5, +0.5\] |  |
| Patient 2, R1-2 | Elliot's, as recorded | 53.0 | 50.7 | 50.4 | -2.3 \[-3.4, -1.0\] | -2.6 \[-3.8, -1.3\] | 29.3 |
| Patient 2, R1-2 | Balanced, 1 ms recharge | 55.8 | 55.6 | 51.6 | -0.2 \[-1.2, +0.9\] | -4.2 \[-5.4, -3.0\] | 43.3 |
| Patient 2, R1-2 | Balanced, 4 ms recharge | 48.0 | 50.5 | 48.9 | +2.5 \[+1.1, +3.9\] | +0.9 \[-0.2, +1.9\] | 35.2 |
| Patient 2, R1-2 | Balanced, 10 ms recharge | 49.6 | 50.1 | 46.9 | +0.5 \[-0.4, +1.5\] | -2.6 \[-3.8, -1.4\] | 29.5 |
| Patient 2, L2-3 | None, nothing bridged | 63.2 | 62.2 | 62.5 | -1.0 \[-1.7, -0.4\] | -0.7 \[-1.3, 0.0\] |  |
| Patient 2, L2-3 | Elliot's, as recorded | 58.9 | 59.7 | 56.1 | +0.7 \[-0.4, +1.9\] | -2.8 \[-3.7, -2.0\] | 33.3 |
| Patient 2, L2-3 | Balanced, 1 ms recharge | 60.3 | 60.8 | 59.0 | +0.6 \[-0.4, +1.5\] | -1.3 \[-2.3, -0.3\] | 55.8 |
| Patient 2, L2-3 | Balanced, 4 ms recharge | 57.5 | 56.2 | 54.9 | -1.4 \[-2.3, -0.4\] | -2.6 \[-3.7, -1.7\] | 44.5 |
| Patient 2, L2-3 | Balanced, 10 ms recharge | 51.4 | 52.2 | 51.7 | +0.7 \[-0.6, +1.8\] | +0.2 \[-1.0, +1.5\] | 32.6 |

% of second-half pulses within ±45° of the target (chance 25%). Every device chose subtraction plus 8-20 ms from the pulse. Brackets are 95% block-bootstrap intervals (4 s blocks, paired in time). Last column: the best of the four flag windows at any of the three timings, for comparison.

- **The high-passes, not the rate, stretch Elliot's recorded artifact.** Its net charge leaves the two 1 Hz high-passes as a tail that decays with their 159 ms time constant, so every flag window scores 26-33% at both rates. With the low-passes only, the same templates leave flag windows at 59-63% on dataset1.
- **Charge balancing moves the tail into the recharge.** A 1 ms recharge ends inside the longer windows (flag windows 40-58%); 4 and 10 ms recharges outlast all of them (28-45%). Elliot's 4096 Hz design as built (no front end, 12 ms from the flag) keeps 65.3% on dataset1 with his own templates, equal to no artifact, but falls to 31.4% with a 4 ms recharge and 26.4% with 10 ms (R1-2: 31.9% and 28.0%; L2-3: 34.0% and 27.5%). The higher rate gives no protection by itself.
- **With subtraction, the artifact costs the same at both rates.** Against no artifact with nothing bridged, it costs 1.3-3.1 points with a 1 ms recharge, 2.5-7.7 with Elliot's templates, 5.7-11.0 with 4 ms and 8.3-15.7 with 10 ms, for the 4096 Hz device and the 250 Hz flag device alike. The first-half choice was a subtraction variant in all 72 device, template and front-end cases, the best second-half option in 58 of them, and never more than 3.4 points below the best.
- **The sub-sample pulse still pays for its extra bridged sample.** A window counted from a pulse between samples bridges one sample more than from a pulse on the flag sample (step 1), so the scheduled device trails by up to 4.2 points with the full front end and up to 7.1 with the low-passes only (R1-2).
- **Checks.** The re-used step-5 rows reproduce exactly (3 on dataset1, 2 on patient 2). The 250 Hz input is the 4096 Hz input sampled at 250 Hz (largest difference 0), and both rates read the same filtered artifact bank. Balanced templates have zero net area (at most 2e-16 of the absolute area) and equal Elliot's up to 2.4 ms after the pulse. Re-running the 123 runs behind the table for the intervals reproduces every row (largest difference 1e-14). Handling is chosen on first-half SD only, only the second half is scored, and runs of one device share seeds across front end, template and handling. Files: results\\next\\step2\\ (STEP2\_NEXT.md, step2\_rows\_\*.csv, step2\_audit\_\*.json, step2\_summary.json).

### Next step 3: the frozen pipeline on 34 real hemispheres

On real recordings across the whole beta range, the 250 Hz device with the pulse on the flag sample matches 4096 Hz: 48.9% against 48.1% of pulses within ±45° with the artifact (+0.8 points, 95% interval +0.3 to +1.3), and about 2 points behind once the causal gate is on (69.1% against 70.9%). Accuracy does not fall at high beta; only the artifact's cost rises with it.

Every MedOff rest recording in ds004998 (19 of its 21 patients have one) was cut to its longest clean rest stretch, at most 300 s, and resampled to 4096 Hz. The first half alone chose each hemisphere's bipolar pair (the largest 1/f-corrected beta peak) and its centre frequency; 34 of 40 hemispheres have a clear peak (ratio at least 1.5, not on the 12 or 32 Hz edge), at 12.5 to 30 Hz (median 24.5). Nothing was tuned on the cohort: the band is the first-half peak ± 2.5 Hz, every time constant is scaled to the peak as in step 5, the front end is the full Percept chain, the artifact is the charge-balanced template with a 4 ms recharge, and the subtraction window (8, 12, 16 or 20 ms) is the one with the lowest first-half SD, per device, gate and hemisphere. Each recording is scaled so that its first-half beta power equals dataset1's, so the artifact has the same relative size everywhere. Only the second half is scored; intervals are a two-stage bootstrap (hemispheres, then 4 s blocks within each).

| Gate | Artifact | 4096 Hz | 250 Hz, pulse on flag | 250 Hz, scheduled | 250 on flag − 4096 | 250 scheduled − 4096 | 250 on flag worse / level / better |
| --- | --- | --- | --- | --- | --- | --- | --- |
| None | None | 56.6 | 56.4 | 56.8 | −0.2 \[−0.5, +0.0\] | +0.2 \[−0.2, +0.5\] | 6 / 24 / 4 |
| None | Balanced, 4 ms | 48.1 | 48.9 | 47.2 | +0.8 \[+0.3, +1.3\] | −0.9 \[−1.6, −0.2\] | 2 / 17 / 15 |
| Causal | None | 76.7 | 74.4 | 75.0 | −2.3 \[−2.7, −1.9\] | −1.7 \[−2.1, −1.4\] | 32 / 2 / 0 |
| Causal | Balanced, 4 ms | 70.9 | 69.1 | 67.1 | −1.8 \[−2.4, −1.3\] | −3.9 \[−4.8, −3.1\] | 24 / 10 / 0 |

Cohort means of the % of second-half pulses within ±45°, 34 hemispheres. Worse / level / better counts the hemispheres whose own 95% block-bootstrap interval lies below, across or above zero.

![Figure 2](figures/figure2.png)

*Figure 2 data: results/next/step3/step3\_hemis.csv · 34 hemispheres, ds004998 MedOff rest · 250 Hz with the pulse on the flag sample, no gate*

- **250 Hz on the flag holds across the beta range.** Per hemisphere, the difference with the artifact runs from −1.3 to +3.2 points and does not trend with beta frequency (−0.09 points per Hz, −0.18 to +0.00). Without the artifact the trend is −0.05 points per Hz (−0.11 to +0.01), as expected from the trigger's one-sample quantization, which grows from 5° SD at 12.5 Hz to 12.5° at 30 Hz.
- **With the gate on, 250 Hz pays about 2 points everywhere.** The causal gate adds 18 to 23 points at about a quarter of the pulses (20.7 to 5.8 per second at 250 Hz). At that accuracy the 250 Hz quantization shows: without the artifact, 32 of 34 hemispheres are worse, by 2.3 points on average. Step 4 sets this against the predicted quantization term.
- **Real high beta does not lose accuracy; the artifact does.** Without the artifact, accuracy is the same below 20 Hz (55.8%) as at 25 Hz and above (57.0%; Spearman ρ +0.18, p 0.31). With it, the cost grows by 0.44 points per Hz (ρ 0.74), because a pulse every cycle adds one pulse per second per Hz, so more of every second is subtracted and bridged. The high-beta drop of the time-scaled copies therefore needs another explanation; step 4 traces it.
- **The scheduled pulse falls behind at high beta with the artifact:** −0.18 points per Hz (−0.27 to −0.09) without the gate and −0.24 with it, down to −13.6 points in one hemisphere. Pulsing on the flag sample stays the better 250 Hz design.
- **The first-half peak often moves.** The second-half peak is in the same 0.5 Hz bin in 8 of 34 hemispheres, within 1 Hz in 19 and inside the ±2.5 Hz device band in 26; in the other 8 it left the band (patient 2's right side went from 27.5 to 16 Hz). The score is unaffected because truth uses the first-half band too, but a device would need to re-check its band.
- **Subtraction window chosen on the first half:** at 250 Hz, 8 ms in 15 hemispheres, 16 ms in 12, 12 ms in 6 and 20 ms in 1; at 4096 Hz, 8 ms in 18, 12 ms in 12 and 16 ms in 4.
- **Excluded:** 6 hemispheres had no clear first-half peak (ratio 0.86 to 1.43), and 2 patients have no MedOff rest recording.
- **Checks.** Each hemisphere has its 30 runs: per device and gate, one with no artifact and nothing bridged and four subtraction candidates, the chosen one being the lowest first-half SD. The 102 seeds are all different, and the scenario builder reproduces step 5's patient-2 scenarios exactly. Nine sampled configurations, re-run on the current engine after the step-5 gate code was added, reproduce their rows to 7e-15, and the engine's check against the Simulink-validated replica still passes. One fix: when the rows were saved, the subtraction column was overwritten by the subject id; it was restored from the configuration, which the re-runs confirm. Files: results/next/step3/STEP3\_NEXT.md, step3\_hemis.csv, step3\_summary.json and step3\_audit.json; work/cohort\_fetch.py, next\_step3\_prep.py, next\_step3.py, next\_step3\_report.py and next\_step3\_audit.py.

### Next step 4: the error budget across beta frequency

The budget closes on all 34 hemispheres and explains the 250 Hz device term by term. The causal bandpass's drift-to-spread is nearly the whole error at both rates (61.7° of the 65.1° SD at 250 Hz); the lags grow 1.4° per Hz with beta peak exactly as predicted, and the first-half offset removes them; the two 250 Hz terms that missed their formulas are explained, one by aliasing and the other by the NRO's sample-to-sample step jitter. Without the artifact the total error does not grow with beta. The artifact's term is the only one that does, and the time-scaled copies lose nothing at high beta once they are built consistently.

Every second-half pulse's error (the truth's phase at the pulse minus the aim) was split, pulse by pulse, into terms that add up to it exactly: the trigger (one decision per sample, then a one-sample delay to the pulse), the NRO's estimate against its own input, the artifact handling, the front end, the bandpass redesigned at 250 Hz, and the causal bandpass against the zero-phase truth (drift-to-spread). The runs are step 3's, with the same seeds, centres and subtraction windows, so the budget reproduces step 3's accuracies exactly. Predictions use formulas, the filters' responses and each hemisphere's first-half spectrum, nothing from the pulses. For the blanking term the 250 Hz device was run again pulsing every cycle, every 2nd and every 3rd: with fixed blanking windows and no artifact (bridging only), and with the artifact and each subtraction window.

| Term | 4096 Hz | 250 Hz | 250 Hz predicted | 250 Hz against beta peak, measured / predicted (° per Hz) |
| --- | --- | --- | --- | --- |
| Trigger: one decision per sample, then a one-sample delay | 2.9 | 14.3 | 9.5 | −0.18 / +0.42 |
| NRO estimate against its input | 12.9 | 9.3 |  | −0.59 |
| Front end: anti-alias low-passes and 1 Hz high-passes | 7.7 | 6.6 | 6.5 | −0.19 / −0.15 |
| Bandpass redesigned at 250 Hz | 0.2 | 6.7 | 1.2 from the filters, 6.2 with aliasing | +0.21 / +0.17 with aliasing |
| Causal bandpass against the zero-phase truth (drift-to-spread) | 62.6 | 61.7 | 59.6 | −0.08 / −0.04 |
| Artifact handling (with the artifact) | 47.5 | 43.7 |  | +1.42 |
| Total error, no artifact | 65.2 | 65.1 |  | −0.15 |
| Total error, with the artifact | 77.2 | 75.6 |  | +0.50 |

Cohort means of each hemisphere's circular SD of the term over its second-half pulses, in degrees; 250 Hz = pulse on the flag sample, no gate.

![Figure 3](figures/figure3.png)

*Figure 3 data: results/next/step4/figure/chart4\_rows.csv and chart4\_blank.csv (from step4\_budget\_all.csv, extra/terms\_extra.csv, extra/trigger\_decomp.csv and step4\_blank\_all.csv) · 34 hemispheres, ds004998 MedOff rest · 250 Hz, pulse on the flag sample, no gate*

- **The drift-to-spread term is nearly the whole error.** The causal bandpass against the zero-phase truth makes up 61.7° of the 65.1° total SD at 250 Hz (62.6° of 65.2° at 4096 Hz) and does not change with beta peak. Every term the sampling rate touches is under 15°.
- **The lags are exactly as predicted.** The front end delays the phase by 20.5° on average at 250 Hz (predicted 19.8°, largest miss 1.2°) and the one-sample delay adds 34.3° (predicted 32.8°); both grow with beta peak as predicted. At a given beta peak each is a fixed offset, which the offset learned on the first half removes.
- **The 250 Hz bandpass term is aliasing.** It measures 6.7° against 1.2° from the filters alone. Folding each hemisphere's first-half spectrum at 250 Hz through the front end predicts 6.2° (r = 0.96 across hemispheres, largest miss 2.5°): the recordings carry content at 220 to 280 Hz, up to 1.8% of the in-band power, that the two first-order 100 Hz anti-alias filters let through. dataset1 has none. It costs little: without the artifact, 250 Hz on the flag is 0.2 points behind 4096 Hz (step 3).
- **The trigger jitter is quantization plus the NRO's step jitter.** At 250 Hz it is 14.3° against 9.5° for one-sample quantization. It splits exactly into the firing window, which the rule bounds by half the phase step the NRO just made (10.3°, near its 9.5° prediction), and the change in that step between the decision sample and the pulse (9.6°, uncorrelated with the window). The step jitter is largest at low beta (17.7° at peaks of 16 Hz or less, where quantization alone is 5.9°), so the jitter falls slightly with beta peak where quantization alone would make it rise. At 4096 Hz the whole term is 2.9°. It is the largest term that differs between the two rates, so it is the likely source of 250 Hz's 2-point gap with the gate on (step 3); a budget of the gated runs would confirm it.
- **The artifact's term is the only one that grows with beta:** 43.7° at 250 Hz and 47.5° at 4096 Hz, rising 1.42° per Hz (Spearman ρ 0.68), so with the artifact the total rises 0.50° per Hz while without it the total is flat (−0.15° per Hz, p 0.27).
- **The bridged fraction explains most of the blanking cost.** Without the artifact, bridging costs 3.6 points of accuracy per 10% of samples bridged (R² 0.67 over 510 runs; beta peak and pulsing every 2nd or 3rd cycle raise it only to 0.70). With the artifact it explains half the cost (R² 0.50; 0.67 with beta peak and k). Short subtraction windows cost more than their bridging (8 ms, every cycle: 8.5 points against 1.2 for bridging alone), because artifact is left after them; from 16 ms on, the artifact runs sit on the bridging line (20 ms: 11.9 against 11.6).
- **The time-scaled copies lose nothing at high beta when built consistently.** Step 5's copies fell from 65.4% to 58.0% and 54.4% at 4096 Hz without the artifact, with truth and device on two centres and unscaled bands. On one centre with both bands scaled the drop shrank (67.7, 62.0 and 62.5%); with the 31 s split scaled too, so that each half holds the same original samples, it is gone: 67.7, 67.8 and 67.6% for peaks at 21, 23.5 and 28 Hz (66.9, 66.2 and 65.8% at 250 Hz on the flag). With the artifact the copies still fall, to 58.5, 56.6 and 53.1% at 4096 Hz and 58.5, 56.7 and 49.7% at 250 Hz, as the cohort's artifact cost does.
- **The truth band does not change the comparison.** With ±1.5 or ±4 Hz instead of ±2.5 Hz, 250 Hz on the flag stays within 0.3 points of 4096 Hz without the artifact and 0.6 to 0.8 points ahead with it. A wider truth band lowers every accuracy (at 4096 Hz without the artifact: 58.0% at ±1.5 Hz, 56.6% at ±2.5 Hz, 46.8% at ±4 Hz), since the truth then holds content outside the device's ±2.5 Hz band. Against beta peak, accuracy without the artifact stays flat at ±1.5 and ±2.5 Hz and rises slightly at ±4 Hz (+0.26 points per Hz); with the artifact it falls by 0.44, 0.31 and 0.06 points per Hz.
- **Checks.** All 37 items are complete (34 hemispheres, dataset1 and its two copies). The budget's accuracies equal step 3's rows exactly; with nothing bridged the Kalman bridge passes the signal unchanged (to 5e-12); pulse by pulse the terms add up to the total within 1e-6° and the total equals the scored error; each hemisphere's subtraction window and centre are step 3's. The trigger split was checked per pulse (the window within half a step, the parts summing to the term) and gives the budget's trigger SD (14.34° against 14.32°). The c = 1 copy reproduces dataset1 exactly without the artifact; with it, the two runs use different seeds and differ by 0.9 points on average (largest 2.3), the seed-to-seed spread of an artifact run. Predictions use the first half only. Files: results/next/step4/STEP4\_NEXT.md, step4\_summary.json, step4\_budget\_all.csv, step4\_blank\_all.csv, step4\_truth\_all.csv, extra/ and figure/; work/next\_step4.py, next\_step4\_report.py, next\_step4\_extra.py and next\_step4\_trigger\_check.py.

### Next step 5: gating as accuracy against coverage

Where in a burst a pulse lands matters more than where the threshold sits. The best causal gate fires only while the NRO amplitude is above its threshold and still rising: at the same 80% burst coverage it is 6.3 points more accurate than step 3's fixed threshold (77.3% against 71.0% within ±45°), and 2.4 to 3.0 points more at the same pulse rate. It beats even the oracle gate on the true envelope, because within a burst a causal device is about 29 points less accurate before the burst's peak than after it (51.6% against 80.6% without a gate, lower before the peak in all 34 hemispheres), and the oracle opens at the true onset. A running percentile keeps the gate open 23-28% of the time on every hemisphere, where the fixed first-half threshold drifts to 9-52%, for under 2 points. Hysteresis, a minimum burst length and the three other envelopes all lose.

Each gate was swept over thresholds from the 25th to the 95th percentile of its envelope in the first half (from a sensing-only run, as in step 3) on step 3's 34 hemispheres at 250 Hz with the artifact (charge-balanced template, mean-template subtraction and step 3's window), with step 3's seeds and two-pass protocol, and scored on the second half. Coverage is the share of truth beta bursts (second-half stretches of at least 100 ms with the zero-phase envelope above its first-half 75th percentile) that get at least one pulse. The gates: a fixed threshold on the NRO amplitude (P75 is step 3's causal gate); a running percentile of the last 10 or 30 s; hysteresis (closing 20 percentiles lower); a minimum of 100 ms above threshold before opening; a rising amplitude (above threshold and higher than 25 ms earlier); and the fixed threshold on three other envelopes, a causal Hilbert envelope (50 ms FIR), the bandpass output rectified and low-passed at 5 Hz, and narrowband SNR. The oracle thresholds the zero-phase truth envelope. Matched comparisons interpolate each hemisphere's curve to a coverage or a pulse rate, pair the gates within the hemisphere, and bootstrap patients, then hemispheres. 4096 Hz ran the fixed, running 30 s, hysteresis and oracle gates for reference. A follow-up repeated the ungated, fixed, rising and oracle runs at P75 exactly and split each in-burst pulse by whether the truth envelope was rising or falling at it (its value 10 ms after the pulse against 10 ms before).

| Gate at 250 Hz | Within ±45° at P75 | Pulses/s | Bursts covered | Gate open, second half | At 80% coverage, minus fixed |
| --- | --- | --- | --- | --- | --- |
| No gate | 49.0 \[47.2, 50.8\] | 20.7 | 99% | 100% |  |
| Fixed NRO amplitude (step 3's gate) | 69.1 \[67.1, 71.1\] | 5.8 | 87% | 27% | 71.0 |
| Running P75, last 10 s | 68.7 \[66.3, 71.1\] | 5.5 | 83% | 25% | −1.5 \[−2.6, −0.7\] |
| Running P75, last 30 s | 69.2 \[66.7, 71.7\] | 5.4 | 84% | 25% | −0.7 \[−1.4, −0.0\] |
| Hysteresis | 64.2 \[62.2, 66.3\] | 7.4 | 89% | 35% | −4.8 \[−5.4, −4.2\] |
| 100 ms minimum | 69.6 \[67.0, 72.4\] | 2.0 | 37% | 9% | −13.0 \[−14.4, −11.7\], 22 hemispheres |
| Rising NRO amplitude | 76.9 \[75.2, 78.7\] | 3.4 | 84% | 16% | +6.3 \[+5.2, +7.2\] |
| Hilbert envelope | 59.1 \[57.0, 61.2\] | 5.8 | 69% | 27% | −14.1 \[−15.3, −12.9\] |
| Rectified, 5 Hz low-pass | 59.9 \[58.0, 62.1\] | 5.8 | 69% | 28% | −13.5 \[−14.7, −12.3\] |
| Narrowband SNR | 61.2 \[59.2, 63.5\] | 5.1 | 64% | 24% | −13.2 \[−14.5, −12.1\] |
| Oracle (truth envelope) | 70.9 \[68.9, 72.9\] | 5.2 | 99% | 25% | +4.6 \[+3.2, +6.1\] |

Cells: cohort means over 34 hemispheres with 95% two-stage bootstrap intervals, % of second-half pulses within ±45°; the last column is the paired difference from the fixed gate where each hemisphere's curve reaches 80% coverage (for the fixed gate, its own accuracy there), over all 34 hemispheres unless stated. 250 Hz, pulse on the flag sample, with the artifact.

![Figure 4](figures/figure4.png)

*Figure 4 data: results/next/step5/figure/chart5\_rows.csv (from step5\_curves.csv), step5\_matched.csv and edge/edge\_summary.json · 34 hemispheres, ds004998 MedOff rest · 250 Hz, pulse on the flag sample, artifact with step 3's handling*

- **The rising-amplitude gate is the best causal gate at every threshold.** It is 5.5, 5.9, 6.3 and 7.5 points more accurate than the fixed threshold at 60, 70, 80 and 90% coverage, and 2.4 to 3.0 points more at 2 to 8 pulses/s. At P75 it gives 76.9% at 3.4 pulses/s on 84% of bursts, against 69.1% at 5.8 pulses/s on 87%. The rule adds one comparison per sample.
- **Pulses before a burst's peak are the inaccurate ones.** Without a gate, in-burst pulses that land while the truth envelope rises are 51.6% within ±45°, and those that land while it falls 80.6% (28.9 points \[26.1, 31.6\] apart; lower before the peak in all 34 hemispheres, under every gate). A causal device needs part of the burst before its phase locks on. The causal gates open late, so 73% (fixed) and 76% (rising) of their in-burst pulses come after the peak; the oracle opens at the true onset and puts 48% before it. That is why the oracle is no upper bound: the rising gate beats it by 1.7 to 3.2 points at matched coverage (at 80% the interval reaches zero). The rising gate is also the more accurate within each part, 66.2% before the peak, 90.3% after it and 66.9% outside bursts, against 57.8, 87.5 and 59.1% for the fixed threshold, so the pulses it skips, where the device's own envelope is falling, were less accurate than the ones it keeps.
- **Gates that keep pulsing as the envelope decays lose.** Hysteresis, which closes 20 percentiles lower, is 3.9 to 6.1 points below the fixed threshold at matched coverage. The other three envelopes respond more slowly than the NRO amplitude (a 50 ms FIR delay, a 5 Hz low-pass), so fewer of their pulses land inside bursts (39-42% at P75, against 49%), and they are 12 to 15 points below it at matched coverage and 7 to 13 at matched pulse rate. A 100 ms minimum gives up coverage without gaining accuracy: at P75 it reaches 37% of bursts at 69.6%, and only 22 hemispheres reach 80% coverage at any threshold.
- **A running percentile keeps the gate open a quarter of the time on every hemisphere.** With the fixed first-half threshold the gate is open 9 to 52% of the second half (median 27%; 6 of 34 hemispheres outside 15-35%); a running P75 of the last 10 or 30 s holds it at 23-28% on all 34. On the cohort that costs 0.7 to 1.8 points at matched coverage (30 s: 0.7 to 0.8). On patient 2, where the fixed threshold passed 46% of the second half, the running 30 s threshold passes 26% and lifts accuracy from 65.9% to 72.3%, at 5.3 instead of 9.5 pulses/s and on 68% instead of 90% of bursts.
- **4096 Hz is 3 points ahead with every causal gate, and level with the oracle.** At matched coverage 4096 Hz leads 250 Hz by 3.0 to 3.3 points with the fixed threshold (2.4 to 3.1 with hysteresis and the running percentile) but by −0.5 to 0.0 with the oracle, and without a gate 250 Hz is 0.9 points ahead (49.0% against 48.1%). So 250 Hz's gap with a gate comes from which samples its NRO amplitude lets through, not from the phase at those samples: under the oracle gate the trigger's step jitter is still there and costs under a point. This corrects step 4's guess that the gap came from the trigger.
- **The pilots agree.** On dataset1 the rising gate gives 94.1% at 1.7 pulses/s against 89.5% at 3.0 pulses/s for the fixed threshold, at the same 73% coverage. On patient 2 it gives 78.2% against 65.9% on R1-2 (5.0 against 9.5 pulses/s; 88% against 90% of bursts) and 79.2% against 74.9% on L2-3.
- **Checks.** At P75 the fixed gate reproduces step 3's causal-gate runs (accuracy, pulses/s and first-half offset within 7e-15) and the ungated runs reproduce step 3's; every threshold comes from the first half of a sensing-only run (at P75 the gate is open 24.999-25.007% of the first half on every hemisphere), and every scored pulse is in the second half. Seeds are step 3's per hemisphere and rate, so every gate on a hemisphere sees the same artifact draws. The pilots chose their artifact handling by first-half SD, as step 3 did. Truth bursts per hemisphere: 37 to 175; the oracle reaches at least 92% of them at every threshold up to P75. The follow-up's P75 runs equal step 5's exactly before they are split. Files: results/next/step5/STEP5\_NEXT.md, step5\_curves.csv, step5\_matched.csv, step5\_open\_fraction.csv, step5\_summary.json, step5\_audit.json, edge/ and figure/; work/next\_step5.py, next\_step5\_report.py and next\_step5\_edge.py.

### Next step 6: a cost for every configuration, and accuracy against power

The sampling rate is the largest lever on power, and at 250 Hz the gate is the next. At the central assumptions the 250 Hz device with step 3's fixed gate draws 10.9 µW and the same gate at 4096 Hz 58.5 µW, 5.4 times as much (1.9 to 10.3 times across the assumption sets), for 1.8 points more accuracy. As expected, stimulation dominates the ungated 250 Hz device (20.7 of 25.4 µW, 81%), so the gate is the main lever there: the fixed gate cuts the total by 57% and adds 20 points of accuracy, where every third cycle cuts 55% and adds 5.5. With a gate on, stimulation falls to 40 to 53% of the total and about 5 µW of sensing and compute remains. Step 5's rising gate is the front from 50 to 90% burst coverage (76.9% at 8.5 µW on 84% of bursts at P75); 4096 Hz reaches the front only where 95% of bursts must be covered, and there it buys 2.1 points for 4.4 times the power.

Each block was counted in operations per sample from the code the loop runs, and the counted forms were checked against the loop's own outputs. Operations become cycles at Cortex-M4F costs: 2 per floating-point operation or comparison, 14 per divide or square root, 100 per atan2, 30 per sample for the interrupt and 50 to fire a pulse, plus 2 per template sample for the mean-template subtraction at each pulse. Mean power is compute (cycles a second × energy per cycle) plus sensing (one front-end channel plus energy per conversion × the converter's rate) plus stimulation (pulses a second × energy per pulse), at the low, central and high values below, and at two crossed sets (cheap compute with costly pulses, and the reverse) that bound the split. Every configuration already run was costed from its rows. The skip-cycle settings (every second and third cycle) were new runs on the 34 hemispheres and the three pilots, for the ungated device at both rates and for step 3's fixed gate at P75 at 250 Hz, with step 5's seeds, artifact and handling. The front is read from the cohort's causal configurations (step 5's gates and the skip-cycle runs). The step asked for the pulse energy from the template, but the template is the artifact as the sensing contacts record it, after the tissue and the front end, so it cannot give the energy the stimulator delivers; the energy per pulse is an assumption like the others.

| Assumption | Low | Central | High | Basis |
| --- | --- | --- | --- | --- |
| Energy per CPU cycle | 10 pJ | 30 pJ | 100 pJ | Cortex-M4 microcontrollers draw 3 to 28 µA/MHz (Ambiq Apollo4 to STM32L4), about 5 to 90 pJ a cycle at 1.8 to 3.3 V |
| Energy per ADC conversion | 0.01 nJ | 0.1 nJ | 1 nJ | low-power SAR converters; even 1 nJ is 0.25 µW at 250 Hz |
| Analog front end, one channel | 1 µW | 2 µW | 5 µW | 1.08 µW a channel in a published neural recording front end (PMC6508959) |
| Energy per stimulation pulse | 0.3 µJ | 1 µJ | 3 µJ | total electrical energy delivered at clinical DBS settings (Koss et al. 2005, doi 10.1002/ana.20525); 1 µJ at 130 Hz is 130 µW |

| Block | Cycles per sample | µW at 4096 Hz | µW at 250 Hz |
| --- | --- | --- | --- |
| Sample interrupt | 30 | 3.7 | 0.23 |
| Digital anti-alias filter (a 250 Hz loop sampled at 4096 Hz) | 36 | 4.4 | 0.27 |
| Kalman bridge, AR(2), every sample | 84 | 10.3 | 0.63 |
| Bandpass, 4th-order / 10th-order Chebyshev | 26 / 60 | 3.2 / 7.4 | 0.20 / 0.45 |
| NRO phase, with an atan2 | 154 | 18.9 | 1.16 |
| NRO amplitude, with a square root (gated devices) | 76 | 9.3 | 0.57 |
| Trigger: nearest sample / predicted / scheduled | 24 / 26 / 36 | 3.0 / 3.2 / 4.4 | 0.18 / 0.20 / 0.27 |
| Gate on the amplitude: fixed, hysteresis, minimum length or rising | 2 to 6 | 0.2 to 0.7 | 0.01 to 0.04 |
| Running percentile, 10 s / 30 s, updated every 40 ms | 5 / 12 at 4096 Hz, 56 / 157 at 250 Hz | 0.7 / 1.4 | 0.42 / 1.18 |
| Other envelopes: 5 Hz low-pass / narrowband SNR / Hilbert, 50 ms FIR | 24 / 80 / 1,250 at 4096 Hz and 92 at 250 Hz | 3.0 / 9.8 / 153.6 | 0.18 / 0.60 / 0.69 |
| Mean-template subtraction, at each pulse | 2 per template sample (0.87 s): about 7,200 a pulse at 4096 Hz, 440 at 250 Hz | 0.22 per pulse/s | 0.013 per pulse/s |

| Configuration | Within ±45° | Pulses/s | Bursts covered | Total power, µW (low to high) | Compute / sensing / stimulation, µW | µJ per on-target pulse |
| --- | --- | --- | --- | --- | --- | --- |
| 250 Hz, no gate | 49.0% | 20.7 | 99% | 25.4 (8.1 to 76.3) | 2.7 / 2.0 / 20.7 | 2.5 |
| 250 Hz, no gate, every third cycle | 54.4% | 6.9 | 92% | 11.4 (3.9 to 34.2) | 2.5 / 2.0 / 6.9 | 3.1 |
| 250 Hz, fixed gate at P75 (step 3's) | 69.1% | 5.8 | 87% | 10.9 (3.8 to 32.8) | 3.1 / 2.0 / 5.8 | 2.8 |
| 250 Hz, fixed gate at P75, every third cycle | 73.4% | 1.8 | 63% | 6.9 (2.6 to 20.8) | 3.0 / 2.0 / 1.8 | 5.2 |
| 250 Hz, rising gate at P75 | 76.9% | 3.4 | 84% | 8.5 (3.0 to 25.6) | 3.1 / 2.0 / 3.4 | 3.3 |
| 250 Hz, rising gate at P50 | 70.0% | 6.3 | 95% | 11.4 (3.9 to 34.5) | 3.1 / 2.0 / 6.3 | 2.6 |
| 4096 Hz, no gate | 48.1% | 22.8 | 100% | 69.3 (22.6 to 224.4) | 44.0 / 2.4 / 22.8 | 6.3 |
| 4096 Hz, no gate, every third cycle | 54.4% | 7.6 | 95% | 50.7 (16.9 to 167.6) | 40.7 / 2.4 / 7.6 | 12.3 |
| 4096 Hz, fixed gate at P75 | 70.9% | 6.1 | 89% | 58.5 (19.5 to 194.1) | 50.0 / 2.4 / 6.1 | 13.6 |

Cells: cohort means over step 3's 34 hemispheres with the artifact; % of second-half pulses within ±45° (intervals for the P75 gates are in step 5's table); power at the central assumptions with the low and high sets in brackets; sensing is the front end plus the converter at the device's rate; energy per on-target pulse is the total power over the cohort's mean rate of pulses within ±45°, at the central assumptions.

![Figure 5](figures/figure5.png)

*Figure 5 data: results/next/step6/figure/chart6\_rows.csv and chart6\_split.csv (from cohort\_configs.csv) · 34 hemispheres, ds004998 MedOff rest · with the artifact, mean power at the central assumptions*

- **The rate is the largest lever, and at 4096 Hz the cost is compute.** With the same fixed gate, 4096 Hz costs 5.4 times as much as 250 Hz at the central assumptions, 5.1 and 5.9 times at the low and high sets, and 1.9 to 10.3 times with compute and pulses priced at opposite ends. Compute is 85% of the gated 4096 Hz device (50.0 µW): the same chain of about 320 cycles a sample (interrupt, Kalman bridge, bandpass, NRO, trigger) runs 16 times as often, 1.3 million cycles a second against 80 thousand. At 250 Hz the NRO's phase and amplitude are 230 of the gated device's 398 cycles a sample (the atan2 alone is 100), which makes a cheaper phase estimator the next saving there (step 7).
- **Stimulation dominates at 250 Hz only until a gate is on.** Without a gate it is 81% of the 250 Hz device's power at the central assumptions, 77 to 81% at the low and high sets, 30% if compute is dear and pulses cheap and 97% the other way round. The gate is the main lever, as expected: step 3's fixed gate cuts the total by 57% and adds 20 points, the rising gate cuts 67% and adds 28, while every third cycle cuts 55% and adds 5.5, because it drops pulses wherever they land. With a gate on, stimulation is 40 to 53% of the total and the 5 µW of sensing and compute that remain set a floor: the cheapest configurations on the front draw 5.3 to 5.8 µW at 0.2 to 1.2 pulses a second.
- **The rising gate is the front from 50 to 90% coverage.** It is the most accurate configuration at every coverage floor in that range: 82.7% at 6.5 µW for at least half of the bursts (P90), 80.4% at 7.2 µW for 60% (P85), 76.9% at 8.5 µW for 70 and 80% (P75) and 74.0% at 9.7 µW for 90% (P65). Skipping cycles behind the fixed gate gives the cheapest points at 60 and 70% coverage (6.9 µW for 73.4% at every third cycle, 7.8 µW for 71.8% at every second), 7 and 5 points below the rising gate. Where 95% of bursts must be covered, the most accurate configuration is 4096 Hz with the fixed gate at P65 (66.8%, 61.5 µW), 2.1 points above the rising gate at P25 (64.7%, 14.0 µW) for 4.4 times the power.
- **Energy per on-target pulse separates the rates, not the gates.** It is 2.5 to 3.3 µJ at 250 Hz for no gate and the fixed and rising gates at P75, and 6.3 to 13.6 µJ at 4096 Hz. Within a rate it favours the ungated device, because the floor of sensing and compute is shared over more pulses: the rising gate sends a sixth as many pulses, 28 points more accurate, and scores 3.3 µJ against 2.5. It is the right score when the dose of on-target pulses per second is fixed; when fewer pulses will do, accuracy against total power (the chart) is the right one.
- **Sampling at 4096 Hz for a 250 Hz loop costs about 8 µW.** The review's 250 Hz chain sampled at 4096 Hz and filtered down: at zero pulses its compute is 343 to 351 thousand cycles a second (10.3 to 10.5 µW) against 80 thousand (2.4 µW) with a 250 Hz converter, because the interrupt and the anti-alias filter run at 4096 Hz. That is more than the whole compute of the gated 250 Hz device (3.1 µW), so the decimation belongs in the front end or in hardware.
- **The pilot's levers shrink on the cohort.** The step's 62 to 66% at every third cycle and 90 to 92% with the causal gate were the pilot recording's (dataset1, review step 5). On the 34 hemispheres with the artifact, every third cycle without a gate gives 54.4% and step 3's fixed gate 69.1%, at 33% and 28% of the ungated pulse rate. The order of the levers holds; their size does not.
- **Checks.** The counted forms reproduce the loop: the NRO's outputs to 1.2e-15 at 250 Hz and 5.4e-15 at 4096 Hz (relative), the 4th-order bandpass exactly. The skip-cycle runs' k = 1 rows equal step 5's to 7e-15 in accuracy, pulse rate, offset and coverage. Every cohort configuration has the same 34 step-3 hemispheres and no pilot (the pilots are costed apart). Power is affine in the pulse rate within a configuration, so the cohort's mean power is the power at its mean pulse rate. 6,072 rows were costed: 3,700 from step 5, 1,020 from step 3, 627 from step 2, 333 skip-cycle rows, 201 from step 1 and 191 from review step 5. The energy per pulse could not come from the template and is an assumption, and the cycle counts are modelled, not measured (step 8). Files: work/next\_step6\_cost.py (counts and power model), work/next\_step6\_runs.py (skip-cycle runs), work/next\_step6\_report.py; results/next/step6/block\_table.csv, costed\_configs.csv, cohort\_configs.csv, step6\_summary.json, step6\_audit.json, STEP6\_NEXT.md and figure/.

### Next step 7: cheaper estimators in the closed loop, and a gate that wakes the estimator

In closed loop with the artifact the estimator matters more than the rate, as the pilot found, but no cheaper estimator beats the NRO. At the same burst coverage ecHT is 6.0 points more accurate than the NRO, each behind its own gate (better in 32 of 34 hemispheres), nearly twice what 4096 Hz gains over 250 Hz, but its 64-tap complex filter needs twice the NRO's compute (5.9 against 3.1 µW). SOGI and OscillTrack look 3 to 5 points better at P75 only because they pulse less; at the same coverage they are level with the NRO (+2.6 and −0.2 points, both intervals across zero), for a quarter less compute. Zero crossing is 19.5 points worse. Waking the NRO with the 5 Hz envelope only while it is needed works if the NRO restarts on its forced response: it needs no settling, gives up 1.2 points against the NRO always on behind the same gate, and saves 1.0 µW, 37% of the compute. Restarting from the state kept in memory costs 20 points, and settling for up to 4 cycles wins back 5 while coverage falls from 63% to 19%.

Zero crossing, SOGI with its frequency-locked loop off, OscillTrack and ecHT were ported from the pilot's estimators.py with its constants at each hemisphere's band centre, and put in step 5's 250 Hz loop in place of the bandpass and NRO: same recordings, artifact draws, mean-template subtraction, Kalman bridge, trigger, seeds and two-pass protocol, scored on the second half. Each ran without a gate and gated on its own amplitude above the first-half 75th percentile of a sensing-only run, as step 3's causal gate. As the estimators pulse at different rates, each is compared with the NRO where the NRO's step-5 fixed-gate curve (its ungated run, then P25 to P95) reaches the same burst coverage, and the same pulse rate, paired within hemisphere and in time. Costs use step 6's model with each estimator counted as a device would run it: SOGI 14 flops and an atan2, OscillTrack 18 flops with its sine and cosine from a rotation recurrence, ecHT 64 complex taps, zero crossing its own 4th-order bandpass and a phase ramp with two divides at each crossing. For the wake gate, step 5's rectified 5 Hz envelope of the bandpass output runs on every sample and wakes the NRO's phase oscillator and the trigger while it is above step 5's threshold (P50 or P75); asleep they do not run and no pulse goes out. After each wake the NRO restarts from the state it kept or from its forced response to the bandpass output, and holds pulses for 0, 1, 2 or 4 beta cycles. Each wake setting is compared with step 5's always-on NRO behind the same envelope gate.

| Estimator at 250 Hz | Within ±45° | Pulses/s | Bursts covered | Minus the NRO at the same coverage | Cycles per sample | Compute, µW | Total, µW |
| --- | --- | --- | --- | --- | --- | --- | --- |
| NRO, own gate at P75 (step 3's) | 69.1 \[67.1, 71.1\] | 5.8 | 87% | reference | 398 | 3.1 | 10.9 |
| ecHT, own gate | 72.7 \[70.1, 75.3\] | 5.8 | 90% | +6.0 \[+4.5, +7.2\] | 774 | 5.9 | 13.7 |
| SOGI, own gate | 74.0 \[69.7, 78.0\] | 3.8 | 78% | +2.6 \[−1.8, +6.3\] | 290 | 2.2 | 8.1 |
| OscillTrack, own gate | 72.0 \[67.8, 76.0\] | 3.7 | 75% | −0.2 \[−4.6, +3.5\] | 298 | 2.3 | 8.0 |
| Zero crossing, own gate | 52.8 \[50.0, 55.6\] | 5.8 | 75% | −19.5 \[−22.2, −17.2\] | 222 | 1.8 | 9.6 |
| NRO, no gate | 49.0 \[47.2, 50.8\] | 20.7 | 99% | reference | 320 | 2.7 | 25.4 |
| ecHT, no gate | 51.7 \[49.4, 54.0\] | 20.7 | 100% | +2.4 \[+1.2, +3.6\], 16 hemispheres | 752 | 5.9 | 28.6 |
| SOGI, no gate | 55.0 \[52.1, 58.0\] | 15.2 | 98% | −1.1 \[−4.5, +2.2\], 31 | 268 | 2.2 | 19.4 |
| OscillTrack, no gate | 53.4 \[50.5, 56.5\] | 14.7 | 98% | −4.0 \[−7.2, −0.9\], 32 | 276 | 2.3 | 19.0 |
| Zero crossing, no gate | 41.8 \[40.0, 43.6\] | 20.5 | 99% | −11.6 \[−12.6, −10.5\], 27 | 196 | 1.8 | 24.3 |

Cells: cohort means over step 3's 34 hemispheres with 95% two-stage bootstrap intervals, % of second-half pulses within ±45°; the difference from the NRO is paired within the hemispheres where the NRO's curve reaches the estimator's coverage (all 34 unless a count is given); cycles per sample and power at the central assumptions from step 6's model, total = compute + sensing (2.0 µW) + stimulation.

| Wake gate at P75 | Within ±45° | Minus always on | Pulses/s | Bursts covered | Awake | Compute, µW | Total, µW |
| --- | --- | --- | --- | --- | --- | --- | --- |
| NRO always on, same gate (step 5) | 59.9 |  | 5.8 | 69% | 28% (gate open) | 2.7 | 10.5 |
| Forced restart, no settling | 58.7 \[56.7, 60.9\] | −1.2 \[−1.7, −0.7\] | 5.2 | 65% | 27% | 1.7 | 8.9 |
| Forced restart, settle 1 / 2 / 4 cycles | 57.7 / 57.8 / 58.6 | −2.2 / −2.1 / −1.4 | 3.8 / 2.7 / 1.4 | 49 / 36 / 20% | 27 / 26 / 26% | 1.7 / 1.6 / 1.6 | 7.5 / 6.4 / 5.1 |
| Kept state, no settling | 40.3 \[38.1, 42.2\] | −19.6 \[−22.5, −17.1\] | 4.7 | 63% | 27% | 1.7 | 8.4 |
| Kept state, settle 1 / 2 / 4 cycles | 40.9 / 42.2 / 45.1 | −19.0 / −17.7 / −14.8 | 3.5 / 2.5 / 1.3 | 47 / 35 / 19% | 27 / 26 / 26% | 1.7 / 1.6 / 1.6 | 7.2 / 6.2 / 5.0 |

Cells: as above, at P75 of the envelope; the difference is from step 5's always-on NRO behind the same gate and threshold, paired within hemispheres; awake is the share of the second half with the NRO running (for the always-on device, the gate's open share).

![Figure 6](figures/figure6.png)

*Figure 6 data: results/next/step7/figure/chart7\_rows\_est.csv and chart7\_rows\_wake.csv (from step7\_configs.csv, step7\_matched.csv and step7\_wake.csv), with step 5's 4096 minus 250 Hz difference from step5\_summary.json · 34 hemispheres, ds004998 MedOff rest · 250 Hz with the artifact*

- **The estimator matters more than the rate.** With their own gates the five estimators span 25 points at the same coverage (zero crossing −19.5 to ecHT +6.0), where 4096 Hz gains 3.2 over 250 Hz with the fixed gate (step 5, at 80% coverage); among the four oscillator-type estimators the spread is still 6 points. The gate rule matters as much as the best estimator and costs far less: step 5's rising gate gains 6.3 points at the same coverage for 4 more cycles a sample, ecHT 6.0 for 376 more.
- **SOGI and OscillTrack are level with the NRO, and cheaper.** Behind the same kind of gate they pulse less than the NRO (3.8 and 3.7 against 5.8 pulses/s; 15 against 21 without a gate), which lifts their raw accuracy; at the same coverage SOGI is +2.6 \[−1.8, +6.3\] and OscillTrack −0.2 \[−4.6, +3.5\] points, and at the same pulse rate +1.9 and −0.6. They take 290 and 298 cycles a sample against the NRO's 398 (2.2 and 2.3 µW against 3.1), mainly because they need no separate bandpass and get the amplitude from one square root. With their own fixed gate they join the front at 75 to 78% coverage and 8.0 µW, but only in the gap between two thresholds of the rising gate: interpolated between its P75 and P85, the rising gate gives about 78% at that coverage and power, 4 and 7 points above them.
- **ecHT is the one estimator that beats the NRO, at a price not worth paying here.** +6.0 \[+4.5, +7.2\] at the same coverage and +3.8 \[+2.3, +5.0\] at the same pulse rate, better in 32 of 34 hemispheres. Its 256 ms window is 64 complex taps at 250 Hz, 774 cycles a sample, so with its gate it draws 13.7 µW, where the NRO's rising gate at P65 covers as many bursts (91%) with 74.0% at 9.7 µW. ecHT or SOGI behind the rising gate is untested.
- **Zero crossing is the cheapest and the worst.** 222 cycles a sample (1.8 µW), but 19.5 points below the NRO at the same coverage with its gate and 11.6 without, worse in every hemisphere compared.
- **The wake gate saves over a third of the compute if the NRO restarts on its forced response.** At P75 the NRO sleeps 73% of the second half and the compute falls from 2.7 to 1.7 µW (the total from 10.5 to 8.9 µW, 0.7 of it from 0.7 fewer pulses a second), for −1.2 \[−1.7, −0.7\] points; at P50 it sleeps 45% of the time and saves 0.6 µW for −0.4 \[−0.8, −0.0\]. The forced restart puts the oscillator straight onto its steady response to the current bandpass output, so it needs no settling: holding pulses for 1 to 4 cycles after each wake gains nothing (−2.2 to −1.4 points) and cuts coverage from 65% to 49, 36 and 20%. From the kept state the device starts each burst on a stale phase: −19.6 points, and −14.8 after 4 cycles of settling.
- **The envelope is the weak part of the wake gate.** Always on behind the 5 Hz envelope the NRO is 59.9% accurate, where its own amplitude gives 69.1% with the fixed rule and 76.9% with the rising rule (step 5), so the NRO's own gates dominate the wake gate at no settling; its only points on the front are the cheapest ones, at 20% coverage. The design this points to is the envelope waking the NRO's phase and amplitude at a low threshold, with the rising gate choosing the pulses; this step did not run it.
- **Pilots.** With their own gates: dataset1 ecHT 91.0%, NRO 89.5%, SOGI 84.9%, OscillTrack 84.0%, zero crossing 72.5%; patient2 NRO 65.9%, ecHT 65.7%, SOGI 62.5%, OscillTrack 59.2%, zero crossing 47.1%; patient2L NRO 74.9%, ecHT 73.3%, SOGI 68.1%, OscillTrack 67.7%, zero crossing 49.9%. The wake gate at P75 with the forced restart gives 74.8, 56.7 and 67.2% against 79.4, 59.2 and 69.3% always on.
- **Checks.** The NRO path of the estimator kernel equals step 5's loop exactly (same pulses; phase and amplitude differences 0 at both rates, gated and not), and its rows equal step 5's to 7e-15 on all 37 recordings. Each ported estimator matches the pilot's function open loop, to 1.3e-11 rad for zero crossing and under 1e-13 for SOGI, OscillTrack and ecHT, and the counted forms reproduce the kernel's phases to 2e-15 rad (SOGI, zero crossing) and 8e-12 (OscillTrack's recurrence over 300 s). Items, seeds, artifact handling and the block-bootstrap blocks are step 5's, so every comparison with the NRO is paired in hemisphere and in time; the NRO's P75 thresholds and the wake gate's envelope thresholds are step 5's to the last bit; every configuration has all 34 hemispheres, pilots apart; scoring is on the second half only. The own gates' second-half open share in the sensing-only runs is 7 to 49% (median 26%), the same drift as step 5's fixed gate. The awake share is within 0.6 points of the always-on gate's open share without settling, and up to 4.3 points lower with 4 cycles, since fewer pulses leave less artifact in the envelope. Cycle counts are modelled, not measured (step 8). Files: work/fastloop\_est.py, work/next\_step7.py, work/next\_step7\_report.py; results/next/step7/ (items/, step7\_configs.csv, step7\_matched.csv, step7\_wake.csv, step7\_front.csv, step7\_per\_hemisphere.csv, step7\_summary.json, step7\_audit.json, step7\_kernel\_check.json, STEP7\_NEXT.md, figure/).

### Next step 8: fixed point at 250 and 4096 Hz

250 Hz needs fewer bits as well as fewer operations, by more than 4 bits. With coefficients and stored values both at 12 bits the 250 Hz chain is as accurate as in floating point (−0.2 points with the gate, \[−0.9, +0.3\]; −0.1 without), so 16-bit storage leaves it 4 bits to spare; at 8 bits it loses 14.0 points with the gate, nearly all of it from the stored values. The same chain at 4096 Hz already loses 2.8 points at 16 bits and 15.8 at 14, and freezes in 25 of 34 hemispheres at 12. Elliot's chain at 4096 Hz freezes in 3 hemispheres at 16 bits and in 28 at 14. Both causes scale with the rate. The 4096 Hz bandpass's poles sit 0.034 rad from z = 1, 16 times closer than at 250 Hz, so its coefficients need 8 more bits for the same passband: 20 against 12 to keep the phase at the beta peak within 1°. And its stored values span 11.8 bits above its input, against 3.9 at 250 Hz, so at 12 bits the input rounds away and the filter stops. No STM32 or other Cortex-M board is connected to this PC, so the cycle counts stay step 6's model.

The bandpass and the NRO pair ran in fixed point inside step 5's closed loop with the charge-balanced artifact (same recordings, artifact handling, seeds, passes and second-half scoring), for three chains: step 5's 250 Hz device, its 4096 Hz device with the same low-order bandpass, and the 4096 Hz device with Elliot's 10th-order bandpass in its place. The bandpass's feedback coefficients are stored in Q2.(W−2), as a 16-bit DSP stores them, and every other constant on the power-of-two scale just above it. Every stored value (the chain's input, the gain-scaled input, each section's output and states, the NRO's states, the phase and the amplitude) is rounded to nearest at W bits on a power-of-two scale with one bit of headroom over its largest magnitude in the first half of a floating-point run, and saturates at its ends; products and sums are exact until they are stored (a wide accumulator), and the Kalman bridge stays in floating point. W is 16, 14, 12 and 8 for coefficients and stored values together, 12 and 8 for each alone, and 40 as a check; floating point and W = 16 to 8 also ran behind step 3's fixed gate at P75 of each chain's own sensing-only first half. A chain froze when it gave fewer than 5 scored pulses over the eight targets' second halves. Without simulation, the rounded bandpass's poles and its phase and gain at the beta peak were computed for 6 to 24 coefficient bits, and one run per stored-value word length rounded only the bandpass's stored values, only the NRO's, or both, counting the first-half samples whose phase did not move.

| Closed loop | Floating point, within ±45° | 16 bits | 14 bits | 12 bits | 8 bits |
| --- | --- | --- | --- | --- | --- |
| 250 Hz, low-order bandpass, gated | 69.1 \[67.1, 71.1\] | −0.1 \[−0.5, +0.3\] | −0.1 \[−0.4, +0.3\] | −0.2 \[−0.9, +0.3\] | −14.0 \[−17.0, −11.5\] |
| 4096 Hz, low-order bandpass, gated | 70.9 \[68.8, 73.2\] | −2.8 \[−5.3, −1.2\] | −15.8 \[−20.1, −12.2\] | froze in 25 | froze in 34 |
| 4096 Hz, Elliot's bandpass, gated | 29.6 \[27.7, 31.6\] | −0.7 \[−1.7, +0.3\], 3 froze | froze in 28 | froze in 34 | froze in 34 |
| 250 Hz, no gate | 49.0 \[47.2, 50.8\] | −0.1 \[−0.4, +0.2\] | −0.0 \[−0.3, +0.2\] | −0.1 \[−0.5, +0.2\] | −9.4 \[−11.1, −7.8\] |
| 4096 Hz, no gate | 48.1 \[46.3, 49.9\] | −1.2 \[−2.3, −0.5\] | −8.6 \[−10.8, −6.8\] | froze in 24 | froze in 30 |
| 4096 Hz, Elliot's, no gate | 27.3 \[26.4, 28.2\] | −0.5 \[−1.1, −0.0\], 3 froze | froze in 25 | froze in 30 | froze in 30 |

Cells: first column, % of second-half pulses within ±45°, cohort mean over step 3's 34 hemispheres with its 95% two-stage bootstrap interval; other columns, points minus floating point with coefficients and stored values both at that word length, paired within hemisphere and in time over the hemispheres that still stimulate; "froze in k" where more than half of the 34 gave fewer than 5 scored pulses (step8\_configs.csv has the rest).

| No gate, points minus floating point | 12 bits | 8 bits |
| --- | --- | --- |
| 250 Hz, coefficients only | −0.0 \[−0.3, +0.2\] | −0.1 \[−0.4, +0.3\] |
| 250 Hz, stored values only | −0.1 \[−0.5, +0.2\] | −9.1 \[−10.8, −7.7\] |
| 4096 Hz, coefficients only | −6.2 \[−8.8, −3.9\] | −20.4 \[−25.8, −13.8\], 16 froze |
| 4096 Hz, stored values only | froze in 24 | froze in 30 |
| Elliot's, coefficients only | −2.0 \[−3.0, −0.8\] | froze in 34 |
| Elliot's, stored values only | froze in 30 | froze in 30 |

| What sets the word length | 250 Hz, low-order | 4096 Hz, low-order | 4096 Hz, Elliot's |
| --- | --- | --- | --- |
| Nearest pole to z = 1, rad | 0.53 (0.25 to 0.66) | 0.034 (0.015 to 0.042) | 0.030 (0.015 to 0.037) |
| Coefficient bits to keep every pole inside the unit circle | 6 or fewer | 14 | 14 |
| Coefficient bits to keep the phase at the beta peak within 1° | 12 | 20 | 23 |
| Bits the stored values span above the bandpass's input | 3.9 (3.3 to 5.4) | 11.8 (11.2 to 13.0) | 12.7 (12.0 to 14.3) |
| Time the bandpass stood still with 12 / 14 / 16-bit stored values | 0 / 0 / 0% | 83 / 6 / 0% | 100 / 85 / 13% |
| Closed loop within 1 point of floating point, none frozen | 12 bits | more than 16 | more than 16 |

Cells: median (range) over the 34 hemispheres' band centres; a bit count holds in every hemisphere at that word length and at every longer one up to 24; the span is the first section's largest stored value over its largest input in the floating-point first half; the NRO's constants need 8 bits at 250 Hz and 11 at 4096 Hz for the same 1°.

![Figure 7](figures/figure7.png)

*Figure 7 data: results/next/step8/figure/chart8\_rows\_closed.csv, chart8\_rows\_coef.csv and chart8\_rows\_state.csv (from step8\_configs.csv, step8\_openloop.csv and step8\_freeze.csv) · 34 hemispheres, ds004998 MedOff rest · closed loop with the artifact, fixed gate at P75 in the top panel*

- **250 Hz runs on 12-bit numbers.** Coefficients and stored values both at 12 bits cost −0.2 \[−0.9, +0.3\] points with the gate and −0.1 without, and no hemisphere froze. At 8 bits the chain loses 14.0 points with the gate and 9.4 without, in all 34 hemispheres, and 8-bit stored values alone cost 9.1 of those points where 8-bit coefficients alone cost 0.1. At 250 Hz the coefficients are cheap and the stored values set the word length; 16-bit words with a 32-bit accumulator, which the model assumes, have 4 bits to spare.
- **At 4096 Hz coefficient rounding moves the passband.** The bandpass's poles sit 0.015 to 0.042 rad from z = 1 (median 0.034, the step's 0.03), 16 times closer than at 250 Hz, so one rounding step moves them much further relative to that distance. The 4096 Hz bandpass needs 14 coefficient bits just to keep every pole inside the unit circle (at 12 bits 9 of 34 hemispheres had a pole on or outside it) and 20 to keep the phase at the beta peak within 1°, where the 250 Hz one needs 6 or fewer and 12. In closed loop 12-bit coefficients alone cost the 4096 Hz chain 6.2 points and the 250 Hz chain nothing.
- **Stored values freeze the 4096 Hz chain.** A narrow bandpass's states swing far above its input: 3.9 bits above at 250 Hz, 11.8 at 4096 Hz. The gap grows with the square of the rate, as both the poles' distance from the unit circle and their angle shrink with it ((4096/250)² is 2^8.1). With 12-bit stored values the 4096 Hz input falls below half a rounding step and disappears: rounding only the bandpass's stored values stops its output 83% of the time (more than half the time in 28 of 34 hemispheres), and in closed loop the chain froze in 24. At 16 bits only 1 to 2 bits of the input survive the rounding, which costs 1.2 points without the gate and 2.8 with it. Rounding only the NRO's stored values never stopped either chain (at most 17.5% of the samples, at 8 bits and 4096 Hz), and the 250 Hz bandpass never stood still at any word length from 8 to 16.
- **Elliot's chain needs more than 16 bits just to keep running.** Its 10th-order bandpass is five sections with poles as close to z = 1 (0.030 rad) and stored values 12.7 bits above its input: at 16 bits it froze in 3 hemispheres, at 14 in 28 with the gate and 25 without, and at 12 and 8 bits in every hemisphere with the gate. It was near chance already in floating point (29.6% with the gate, 27.3% without), as the first review found from its 265 ms group delay, so fixed point can only stop it.
- **What a device needs.** At 250 Hz, 12 bits; 16-bit words with a 32-bit accumulator (a Cortex-M4's DSP multiply-accumulate, or a 16-bit DSP) leave 4 to spare. At 4096 Hz both the coefficients and the stored values need about 8 bits more than at 250 Hz, near 20, so in practice 32-bit words, or decimating before the bandpass, which is the 250 Hz chain. Step 6's cycle counts assume floating point and stay a model: timing the 16-bit chain with a Cortex-M's cycle counter needs a board, and none is connected to this PC (STM32CubeIDE is installed, but no ST-LINK or other probe shows up).
- **Pilots.** With the gate, 12 bits against floating point at 250 Hz: dataset1 88.3 against 89.5%, patient2 67.1 against 65.9%, patient2L 74.4 against 74.9%; 8 bits gives 75.9, 54.1 and 49.9%. At 4096 Hz with the low-order bandpass, 16 bits gives 92.9 against 92.6, 65.6 against 65.9 and 74.4 against 77.3%; at 12 bits the chain froze on dataset1 and patient2L and fell to 24.3% on patient2. Elliot's chain froze at 12 bits on all three pilots, and at 16 bits on patient2L.
- **Checks.** The floating-point runs of the 250 and 4096 Hz chains equal step 5's exactly on all 37 recordings: accuracy, pulse rate, offset, coverage, pulse count and every bootstrap draw. The counted form the fixed-point kernel uses reproduces each floating-point run's pulses on all 37 recordings and all three chains, and its phase to 5e-11 rad. Thresholds, artifact handling, seeds and bootstrap blocks are step 5's, so every comparison is paired in hemisphere and in time; the scales and the gated runs' thresholds come from the first half only, and scoring is on the second half. The 40-bit check equals floating point on the cohort (−0.04 to +0.01 points, intervals across zero) and pulse for pulse in 28 of 34 hemispheres for both low-order chains; where it differs (up to 0.4, 0.7 and 0.9 points in one hemisphere for the three chains), a clipped value or a 40-bit rounding flipped one pulse and the loop then took another path. Clipping at the scales' one bit of headroom happens as often at 40 bits as at 16 (0.10 a second at 250 Hz, 1.6 at 4096 Hz, never with rounded coefficients alone), so it is not part of any word-length effect. Frozen runs gave at most 0.003 pulses a second, and every scored run had at least 8 pulses. The float poles rebuilt from the designs match the runs' own to 1e-16. A self-check stopped three of the five workers on the first pass, where a nearly frozen chain gave 1 to 4 pulses and so no accuracy by design; the check was corrected and those 10 recordings re-ran, and the other 27 were not touched. Files: work/fastloop\_fx.py, work/next\_step8.py, work/next\_step8\_report.py; results/next/step8/ (items/, step8\_configs.csv, step8\_per\_hemisphere.csv, step8\_openloop.csv, step8\_poles.csv, step8\_freeze.csv, step8\_headroom.csv, step8\_bits.csv, step8\_pilots.csv, step8\_summary.json, step8\_audit.json, step8\_kernel\_check\_dataset1.json, STEP8\_NEXT.md, figure/).

## Audit trail

Each step, the review's five and the eight next steps, was checked for mixed-up references, runs, parameters and patients, and for leakage from the second half, before the next one started. Every check passed; the two fixes it took are in the second table (next steps 3 and 8).

| Step | Check | Result |
| --- | --- | --- |
| All | One truth array (zp) and one 4096 Hz chain array (c4096) score every run; fingerprints checked before each rescoring | zp 14026.585457, c4096 8071.806091 throughout |
| 1 | Re-simulated runs vs Elliot's own `eval_phase` output, run by run | all 140 runs within 1e-6° |
| 1 | Independent scipy re-implementation of the scoring | 50 runs, largest difference 1.5e-5° |
| 1 | Re-runs vs Elliot's logs | all 149 entries match (one 4096 Hz sweep log used an older time mapping) |
| 2 | Offsets and thresholds from first-half pulses only | latest pulse used 30.996 s; only pulses from 31 s on scored |
| 2, 4 | Closed-loop runs aimed at exactly target minus offset | checked per run |
| 3 | Terms add up exactly, pulse by pulse | largest residual 1.7e-13° |
| 3 | Offline filter models vs the Simulink filters | cheby10: 3.4e-8 (4096 Hz), 8.0e-13 (250 Hz) relative error |
| 3 | Predictions use no pulse data | filter designs and the recording's spectrum only |
| 4 | Only the two NRO-path filter blocks replaced; Simulink coefficients vs offline design | the build asserts which blocks; match to 1e-13 |
| 4 | Filter centre from the first half only | 21.0 Hz; the whole-recording 22.5 Hz is not better |
| 5 | Python replica vs Simulink | identical pulses in 40 runs (< 1e-10 rad); step 2 and 4 closed-loop numbers reproduced exactly |
| 5 | 250 Hz configurations and patient-2 windows chosen on first-half SD only | `best_250.json`; second half never used for a choice |
| 5 | Causal gate threshold from a sensing-only first half | no pulses, no blanking in that run |
| 5 | Re-runs of the re-selected devices keep every other row and seed | no-artifact rows reproduce the first pass exactly |
| 5 | Second patient: device band from the first half; amplitude matched to dataset1 on first halves only | the pilot's 16 Hz band is reported separately, flagged as not leakage-free |

For the eight next steps:

| Next step | Check | Result |
| --- | --- | --- |
| All | Compiled loop (fastloop.py) vs replica.py | same pulses, decisions and signals in 30 runs covering every code path; 9 step-5 configurations reproduce every statistic to 1e-14 |
| All | Second half never used for a choice | thresholds, windows, offsets, scales and artifact handling all from the first half; only the second half scored |
| 1 | Rows vs review step 5; bridged samples vs the definition | 36 of 36 rows exact; all 1,195 pulses match (first sample used 12.0-16.0 ms after the pulse) |
| 2 | 250 Hz input vs the 4096 Hz input sampled at 250 Hz; balanced templates; re-run of the 123 runs behind the intervals | largest difference 0; net area at most 2e-16 of the absolute area; every row to 1e-14 |
| 3 | Runs and seeds per hemisphere; sampled re-runs | 30 runs each, 102 distinct seeds; 9 configurations to 7e-15 |
| 3 | Saved rows vs their configuration | fix: the subtraction column had been overwritten by the subject id; restored from the configuration and confirmed by the re-runs |
| 4 | Terms add up, pulse by pulse; accuracies vs step 3 | within 1e-6°; step 3's rows exactly |
| 5 | Fixed gate at P75 vs step 3's causal gate; first-half thresholds | within 7e-15; open 24.999-25.007% of every first half |
| 6 | Counted forms vs the loop; skip-cycle k = 1 rows vs step 5 | NRO to 5.4e-15 (relative), bandpass exact; rows to 7e-15 |
| 7 | Estimator kernel's NRO path vs step 5; ports vs the pilot's estimators.py | identical pulses, rows to 7e-15 on all 37 recordings; ports to 1.3e-11 rad (zero crossing) and under 1e-13 for the rest |
| 8 | Floating-point runs vs step 5; counted form vs floating point; 40-bit check | exact on all 37 recordings and every bootstrap draw; same pulses, phase to 5e-11 rad; −0.04 to +0.01 points on the cohort |
| 8 | The run's own self-check (pulses vs rows) | fix: it stopped 3 of 5 workers where a nearly frozen chain had under 5 pulses; corrected, those 10 recordings re-ran, the other 27 untouched |

**Where everything lives** (Kyle's PC, `C:\Users\kylek\Documents\DSP Project`):

- `PLDBS\`: Elliot's repository as cloned, never modified, never pushed to.
- `work\`: the scripts (`replica.py`, `step5_variants.py`, `diag_*.py`, rescoring and table builders), the edited model copies, every run and its log; for the next steps, the compiled loops (`fastloop.py`, `fastloop_est.py`, `fastloop_fx.py`), `cohort_fetch.py` and the `next_step*` scripts that run and report each step.
- `results\step1` to `results\step5`: `STEPn_RESULTS.md` (narrative), the tables and the per-run and per-pulse CSVs behind every number here.
- `results\next\step1` to `results\next\step8`: `STEPn_NEXT.md` (narrative), the tables, summaries and audit files behind every next-step number; `results\next\figure_code`: the scripts that turn those tables into the charts.
- `data\cohort\lfp`: the LFP extracted once from each ds004998 patient (451 MB; the MEG files were not kept), and `data\ds004998_sub-6m9kB5`: the second patient's recording.
- `pilot\`: the pilot's feasibility scripts, including the `estimators.py` that next step 7 ported.
