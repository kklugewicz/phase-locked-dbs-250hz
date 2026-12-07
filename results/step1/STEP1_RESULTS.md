# Step 1: Elliot's runs re-scored against references shared by every rate

All 140 of Elliot's runs were re-simulated from his repo (commit 39d252e, unmodified models; only the
Buffer blocks swapped for an exact Tapped Delay equivalent because the DSP System Toolbox is missing)
and scored three ways:

* **zp** (headline): zero-phase truth from the original 4096 Hz recording, Butterworth 20-25 Hz
  (beta peak 22.5 Hz +/- 2.5) with filtfilt + Hilbert, interpolated to each pulse time.
* **c4096**: the 4096 Hz causal chain (the model's own bandpass on the clean 4096 Hz input, one run's
  simout + Hilbert), interpolated to each pulse time. Same array for every rate.
* **own** (old, not a headline): Elliot's per-rate reference, Hilbert of that run's own simout.

Pulses after the first 2 s, all 8 targets pooled, circular statistics. Signed bias > 0 means the pulse
lands later in the cycle than intended.

## NRO estimator (Elliot's main method)

| Condition | pulses/s | zp signed bias | zp SD | zp within 45 | c4096 signed bias | c4096 SD | c4096 within 45 | own signed (old) |
|---|---|---|---|---|---|---|---|---|
| 4096 Hz, shipped trigger | 20.5 | +92.7 | 104.5 | 24.0% | +0.4 | 22.9 | 94.1% | +0.4 |
| 4096 Hz, nearest-sample | 21.6 | +94.0 | 104.6 | 23.8% | +0.5 | 23.3 | 93.9% | +0.5 |
| 4096 Hz, nearest, no artifact | 21.6 | +94.4 | 104.7 | 23.6% | +0.5 | 23.6 | 93.8% | +0.5 |
| 250 Hz, shipped trigger (+/-0.02 rad) | 1.5 | +149.3 | 107.6 | 17.7% | +62.8 | 20.1 | 7.7% | +31.4 |
| 250 Hz, nearest-sample | 21.1 | +144.7 | 116.9 | 19.3% | +50.8 | 51.2 | 38.8% | +19.2 |
| 250 Hz, nearest, no artifact | 21.3 | +154.1 | 107.1 | 17.4% | +61.6 | 24.4 | 16.7% | +30.0 |
| 250 Hz, predict (1-sample lead) | 20.4 | +113.7 | 113.9 | 22.1% | +18.6 | 49.2 | 67.2% | -12.8 |
| 250 Hz, predict, no artifact | 20.6 | +120.4 | 105.6 | 20.3% | +29.7 | 23.4 | 81.0% | -1.8 |
| 250 Hz, nearest, "zero-phase" anti-alias | 21.1 | +141.0 | 122.7 | 21.0% | +46.1 | 70.9 | 40.0% | +18.0 |

Uniformly random pulses would score 25% within +/-45 deg. arHT and ZC: see `step1_table.md`.

## What it shows

1. Against the shared zero-phase truth every condition, including 4096 Hz, is near chance: the
   bandpass itself adds about +92 deg of lag and a ~105 deg spread relative to the truth, identical at
   every rate (zp minus c4096 at 4096 Hz). The per-rate reference shares that filter, so it hid it.
2. On the shared 4096 Hz chain, 250 Hz carries ~31 deg more lag than Elliot's per-rate numbers
   showed (nearest: +51 vs +19; no artifact: +62 vs +30). That is the anti-alias + 250 Hz filter lag,
   which a per-rate reference cancels by construction.
3. The "zero-phase anti-alias" condition removes only ~5 deg of that lag (+46 vs +51); checked in step 3.

## Audit

* One zp array and one c4096 array (fingerprints zp 14026.585457, c4096 8071.806091) scored every run.
* For every one of the 140 runs, my own-ref and zp errors equal Elliot's `eval_phase` output for that
  run (max difference < 1e-6 deg), and each condition's simout is identical across its runs.
* An independent Python/scipy re-implementation re-scored 50 runs (every third run of every
  condition): max difference 1.5e-5 deg (zp), 5e-7 deg (c4096).
* All 149 entries of Elliot's own logs match the re-runs (same pulse count, own-ref signed bias within
  log rounding; zp too, except his 4096 Hz sweep log, which used an older eval_phase time mapping; those
  runs' zp numbers match his gate log instead).

Files: `runs.csv` (per run, per reference), `pulses.csv` (per pulse), `step1_table.csv/.md`,
`validation_vs_elliot_logs.csv`, `refs_info.mat`.
