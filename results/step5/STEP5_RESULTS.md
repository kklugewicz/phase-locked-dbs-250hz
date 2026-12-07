# Step 5: scheduling, artifact path, every 2nd/3rd cycle, gating, high beta, second patient

All step-5 runs use the Python replica of Elliot's loop (`work\replica.py`), which fires the same pulses
as Simulink (40 runs compared, phase differences < 1e-10 rad) and reproduces the step 2 and step 4
closed-loop numbers exactly. Protocol for every configuration (`work\step5_variants.py`):

* pass A: aim at the target, 8 targets; first-half pulses (2-31 s on dataset1) give one offset;
* gated configurations: a sensing-only run (no pulses) gives the causal-amplitude threshold (75th
  percentile over the first half), pass A' repeats pass A gated and gives the offset;
* pass B: aim at target minus offset, fresh random draws, only the second half is scored against the
  zero-phase truth (and under the pilot's oracle gate). The code asserts no test pulse precedes the split.

Full tables: `STEP5_TABLE.md`. Cells below: % within +/-45 deg, second half; in brackets, oracle-gated.

## Results (dataset1)

* **Sub-sample scheduling** closes the last point of the rate gap without the artifact: 64.6% (89.6%)
  vs 63.4% (87.7%) with the one-sample lead, 65.4% (90.8%) at 4096 Hz. With Elliot's artifact model the
  28 ms window dominates and the rule makes no difference (48.6-49.8%).
* **Front end:** the artifact through Elliot's 4th-order Butterworth needs 28 ms of blanking (49%);
  through two first-order 100 Hz low-passes 12-16 ms is enough (58.6-60.4%).
* **The window counts from the flag sample, not the pulse.** A pulse up to one sample later (random
  offset, scheduled) gets 8-12 ms of a 12 ms window: 36-37%. A 16 ms window (>= 12 ms after every pulse)
  gives 58.0-60.4%; 20 ms 55-56%, 28 ms 48-51%.
* **Every 2nd/3rd cycle:** at k = 3 every configuration with a long enough window is at 62-66% (85-90%),
  about the no-artifact level.
* **1 Hz high-passes** (pilot implant front end): 26-28% at k = 1. Elliot's templates are not charge-balanced
  (net area about -25% of the absolute area), so the high-pass leaves ~160 ms beta-band tails.
* **Configurations carried forward** (lowest first-half SD at k = 1, no second-half data; `best_250.json`):
  sample-locked = predict, Percept-style, 16 ms; sub-sample = scheduled, Percept-style, 16 ms. The first
  pass over E2 alone had picked 12 ms and 28 ms (`best_250_v1.json`); E3-E5 were re-run for the 250 Hz
  devices with the final choice (`*_v1.csv` keep the first pass).
* **Causal amplitude gate:** 4096 Hz 95.2-95.4%; 250 Hz 92.3-92.5% without and 90.0-90.7% with the
  artifact, at 2.8-2.9 pulses/s (ungated about 20/s).
* **High beta (time-scaled dataset1):** without the artifact 250 Hz matches 4096 Hz at 25 and 30 Hz
  (58-59% and 54-56%); with it, about 5 points behind at every frequency. Every device drops as beta gets
  faster (4096 Hz 65 -> 54%); with no blanking the drop is 69 -> 62% (4096 Hz) and 67 -> 62% (250 Hz), so
  roughly 40% of it is the fixed 12 ms window. The rest is not traced (the peak finder also places the
  truth and device bands differently on each scaled copy: 29.0 vs 30.0 Hz).

## Second patient (OpenNeuro ds004998, sub-6m9kB5, med off, rest)

Bipolar LFP at 2000 Hz, resampled to 4096 Hz. The first ~2 min have almost no beta peak (R1-2 peak to
aperiodic ratio 1.1 over 2-122 s vs 4.0 later), so the session is 122 s to the end (164 s), split at
83 s. Device band = 1/f-corrected beta peak of the first half (R1-2 22.0 Hz, L2-3 15.5 Hz), truth band =
device band, amplitude matched to dataset1's first-half beta RMS (first halves only). R1-2 on the pilot's
16 Hz band (chosen from the whole recording) is reported separately because it is not leakage-free.

| Channel (band) | Artifact | 4096 Hz, Elliot's design | 4096 Hz + Percept-style front end | 250 Hz sample-locked | 250 Hz sub-sample |
|---|---|---|---|---|---|
| L2-3 (15.5 Hz) | none | 46.9% (62.8%) | 55.9% (74.7%) | 58.4% (75.4%) | 58.7% (75.7%) |
| L2-3 (15.5 Hz) | on | 47.3% (63.0%) | 54.9% (73.9%) | 55.6% (72.3%) | 52.4% (68.1%) |
| R1-2 (22.0 Hz) | none | 37.2% (44.3%) | 43.4% (53.7%) | 44.9% (55.6%) | 45.8% (55.5%) |
| R1-2 (22.0 Hz) | on | 36.9% (44.5%) | 42.6% (52.1%) | 43.2% (53.2%) | 36.7% (44.1%) |
| R1-2 (22.0 Hz), causal gate | none | 45.5% at 14.0/s | 55.1% at 11.6/s | 56.1% at 10.7/s | 56.2% at 10.5/s |
| R1-2 (16.0 Hz, pilot band, not leakage-free) | none | 43.4% (55.5%) | 56.3% (71.6%) | 59.2% (73.1%) | 59.0% (72.6%) |
| R1-2 (16.0 Hz, pilot band, not leakage-free) | on | 44.1% (56.4%) | 55.5% (70.8%) | 56.5% (70.9%) | 52.0% (65.7%) |

Cells: % within +/-45 deg on the second half, oracle-gated in brackets; the causal-gate row gives pulses/s
instead. With the artifact the 250 Hz devices use the window chosen on this patient's first half (`E5d`:
12 ms sample-locked, 16 ms sub-sample); both 4096 Hz designs keep 12 ms. 4096 Hz + front end: `E5c`.

* **Elliot's 4096 Hz design needs a front end on this recording.** dataset1 has almost no power above 100 Hz
  (100-1000 Hz / beta-band power 3.5e-6), this recording 0.20-1.13. Without a low-pass the Kalman bridges
  each blanking window from broadband samples (`diag_p2.py`). The same Percept-style front end lifts it 6-13
  points (L2-3 47 -> 56%, 16 Hz band 43 -> 56%); with no blanking at all the 16 Hz band reaches 62.8%.
* **With the same front end, 250 Hz is level with 4096 Hz or ahead.** Without the artifact it is 1.5-3 points
  ahead on every channel. With the artifact, sample-locked pulses stay 0.6-1.0 points ahead; sub-sample pulses
  fall 2.5-6 points behind.
* **The window has to be chosen per patient** (`E5d`, this patient's first-half SD): 12 ms for sample-locked
  pulses (dataset1: 16 ms) and 16 ms for sub-sample pulses. The artifact then costs 2-3 points with
  sample-locked pulses and 6-9 with sub-sample pulses; dataset1's 16 ms window would have cost sample-locked
  pulses 5-7.
* **Lower ceiling:** at best 58-59% (72-76% gated) on L2-3 and the 16 Hz band, vs 63-65% (88-91%) on dataset1.
* **R1-2's first-half peak is a poor target.** Its two beta peaks swap order between halves (first half
  22.0 > 15.5 Hz, second half 16.0 > 21.5 Hz): every device stays at 37-46% on the 22 Hz band, at most 56%
  with the causal gate.
* **A first-half gate threshold does not carry over here:** beta-band amplitude rose 28-42% from the first
  half to the second (dataset1: fell ~20%), so the first-half top-quartile threshold passes 38-45% of the
  second half (dataset1 13-14%) and the causal gate fires 10-14 pulses/s instead of ~3.

## Audit

* Configurations, windows and gate thresholds chosen on first-half data only (first-half SD; sensing-only
  threshold). The 16/20 ms windows and the per-patient window sweep were added after seeing E2 and E5;
  the choice among them still uses first-half data only, and every result row is reported.
* Re-runs with `--only` keep the other devices' rows and use the full-run seeds: the no-artifact rows of
  the re-selected devices reproduce the first pass exactly (deterministic), e.g. 65.0% (88.2%).
* Each pass has its own seed; no test pulse precedes the split (asserted); same zero-phase truth recipe
  as steps 1-4 (dataset1 truth band 22.5 +/- 2.5 Hz).
* Second patient: device band from the first half only; truth band = device band; one channel per
  hemisphere fixed before any run; the 16 Hz band run is labelled as not leakage-free.

Files: `STEP5_TABLE.md`, `E0`-`E5d` CSVs (`E5c` = 4096 Hz + front end on the second patient), `best_250.json` (`best_250_v1.json`), `diag_patient2_4096.csv`,
`diag_highbeta_noblank.csv`; scripts `work\step5_variants.py`, `step5_select.py`, `step5_tables.py`,
`diag_p2.py`, `diag_highbeta.py`; logs `work\logs\step5_*.log`, `diag_*.log`.
