# 250 Hz phase-locked DBS pilot (feasibility check)

Quick, unpolished scripts behind the pilot numbers in the doc "Phase-locked DBS at 250 Hz: DSP project angle".
They are a feasibility check, not a finished analysis. Check your course's policy before reusing any of this code.

## Data
OpenNeuro ds004998 (Rassoulou et al. 2024, CC0), subject sub-6m9kB5, resting, off medication, 2 kHz.
LFP is stored as EEG channels (EEG001-008 right contacts 0-7, EEG033-040 left), mapped by montage.tsv.
The raw .fif is about 0.8 GB because it includes MEG; `extract.py` saves only the 16 LFP channels to an .npz.

## Scripts, in run order
1. `extract.py`: pull the 16 STN LFP channels out of the .fif into `lfp_6m9kB5.npz`.
2. `psd.py`: level averages for the directional lead, bipolar adjacent pairs, Welch PSD plus a 1/f fit. Picks R1-2 (16.0 Hz) and L2-3 (15.5 Hz).
3. `estimators.py`: causal estimators (Chebyshev + NRO, OscillTrack, SOGI / SOGI-FLL with Euler or prewarped Tustin, ecHT, zero crossing). Phase convention: s = a*cos(phi), angle(hilbert).
4. `sanity.py`: pure-tone checks of every estimator (bias at and off the design frequency).
5. `run_pilot.py`: ground truth, the three input paths (2 kHz, clean 250 Hz, implant-like 250 Hz), snapped vs scheduled triggers, calibration, frequency-mismatch analysis. Writes `results.json`.
6. `fll_diag.py`: why the SOGI-FLL fails (clamp time, prefiltered FLL, oracle with the true instantaneous frequency).
7. `highbeta.py`: time-scales the recording so the beta peak sits near 25 and 30 Hz. Writes `highbeta.json`.
8. `w45.py`: share of pulses within +/-45 deg for 2 kHz, naive 250 Hz implant, and calibrated + scheduled. Writes `w45.json`.
9. `nro_solver.py`: shows a plain RK4 NRO going unstable at 250 Hz once beta exceeds about 22.5 Hz.

## Before running
Paths are hard-coded to the scratch folder they were written in (look for `sys.path.insert` and `np.load` lines); point them at your own folders.
Needs numpy, scipy and mne. Run Python with `-I` when reading downloaded data.
