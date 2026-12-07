# Phase-locked DBS at 250 Hz

Kyle Klugewicz's DSP project: a re-test of Elliot Jerng's [PLDBS](https://github.com/elliotjerng/PLDBS) phase-locked DBS model, and three questions about a 250 Hz implant:

1. How much phase accuracy does sampling at 250 Hz cost, where does the loss come from, and how much can DSP win back?
2. Which gate (when to stimulate) works best, as accuracy against coverage of beta bursts?
3. Which design gives the lowest phase error per unit of energy?

The full write-up, with every result, check and figure, is [docs/WRITEUP.md](docs/WRITEUP.md) (also as a [PDF](docs/WRITEUP.pdf)).

## Headline results

- Neither of Elliot's loops phase-locks as built: every condition is at chance (17-24% of pulses within ±45°). With a low-order bandpass, a Percept-style front end with a 16 ms blanking window and a causal amplitude gate, 90-92% of pulses land within ±45° at 250 Hz, against 95% at 4096 Hz, on Elliot's recording.
- On 34 hemispheres of 19 patients (OpenNeuro ds004998) with a realistic stimulation artifact, 250 Hz stays 2-3 points behind 4096 Hz with the same gate, at about a fifth of the power, and runs on 12-bit fixed point where 4096 Hz needs about 20 bits.
- The best causal gate fires only while the beta amplitude is rising: 6.3 points more accurate than a fixed threshold at the same burst coverage.

## Layout

| Path | Contents |
|---|---|
| `docs/` | the write-up (Markdown and PDF) and its figures |
| `work/` | all scripts and logs: `replica.py` (Python port of the Simulink loop, identical pulses), `step5_variants.py`, the compiled loops `fastloop.py`, `fastloop_est.py` and `fastloop_fx.py`, the `next_step*.py` scripts that run and report each next step, and the Simulink model builders (`build_variant.m`, `build_lo4.m`) |
| `work/pldbs_run/` | the copy of Elliot's repository the Simulink runs used, with the generated and edited models (`SimulnkModel/Estimationdataset1_fs*.slx`) |
| `results/step1` to `results/step5` | the five review steps: narrative (`STEPn_RESULTS.md`), tables, per-run and per-pulse CSVs |
| `results/next/step1` to `results/next/step8` | the eight next steps: narrative (`STEPn_NEXT.md`), tables, summaries, audits, per-recording rows and bootstrap draws |
| `results/next/figure_code/` | the scripts that turn those tables into the charts |
| `pilot/` | the earlier 250 Hz feasibility pilot (its `estimators.py` is used in next step 7) |
| `PLDBS/` | Elliot's repository as a submodule, pinned to the commit used |

## Not in the repository

- `data/` (1.3 GB): the OpenNeuro ds004998 recordings (CC0). `work/cohort_fetch.py` downloads the cohort and extracts its LFP; the second patient is sub-6m9kB5 (`pilot/extract.py`).
- Raw Simulink run outputs (`*.mat`, about 1 GB) and next step 4's per-recording `*.npz` files (about 240 MB): the scripts in `work/` regenerate them.
- Python virtual environments and MATLAB/Simulink build caches.

## Running it

- Clone with `git clone --recurse-submodules` to get `PLDBS/`.
- Python 3.13 with `requirements.txt` for the analyses, and `requirements-extract.txt` (MNE) to extract the LFP. Run scripts from `work/`.
- MATLAB with Simulink for the review steps' Simulink runs.

## Credits

- PLDBS model and the dataset1 recording: Elliot Jerng ([elliotjerng/PLDBS](https://github.com/elliotjerng/PLDBS)). His repository has no license file and `work/pldbs_run/` holds copies of his files, so ask him before making this repository public.
- Cohort recordings: Rassoulou et al. 2024, OpenNeuro ds004998 (CC0).
