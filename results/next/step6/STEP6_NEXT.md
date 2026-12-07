# Next step 6: the cost model and accuracy against power

Assumptions (low / central / high): E_cycle 1e-11, 3e-11, 1e-10; E_conv 1e-11, 1e-10, 1e-09; P_afe 1e-06, 2e-06, 5e-06; E_pulse 3e-07, 1e-06, 3e-06

Cycle costs: {"flop": 2, "cmp": 2, "div": 14, "sqrt": 14, "atan2": 100, "isr": 30, "pulse": 50}

## Cycles per sample of each block

| Block | ops | special | cycles/sample | uW at 4096 Hz | uW at 250 Hz |
|---|---|---|---|---|---|
| aa_digital | 18.0 | {} | 36 | 4.42 | 0.27 |
| kalman | 35.0 | {"div": 1} | 84 | 10.32 | 0.63 |
| bp_cheby10 | 30.0 | {} | 60 | 7.37 | 0.45 |
| bp_lo4 | 13.0 | {} | 26 | 3.19 | 0.20 |
| nro_phase | 27.0 | {"atan2": 1} | 154 | 18.92 | 1.16 |
| nro_amp | 31.0 | {"sqrt": 1} | 76 | 9.34 | 0.57 |
| trig_nearest | 12.0 | {} | 24 | 2.95 | 0.18 |
| trig_predict | 13.0 | {} | 26 | 3.19 | 0.20 |
| trig_scheduled | 11.0 | {"div": 1} | 36 | 4.42 | 0.27 |
| gate_fixed | 1.0 | {} | 2 | 0.25 | 0.01 |
| gate_hyst | 2.0 | {} | 4 | 0.49 | 0.03 |
| gate_minlen | 3.0 | {} | 6 | 0.74 | 0.04 |
| gate_rise | 3.0 | {} | 6 | 0.74 | 0.04 |
| env_rlp | 12.0 | {} | 24 | 2.95 | 0.18 |
| env_snr | 19.0 | {"div": 2, "sqrt": 1} | 80 | 9.83 | 0.60 |
| env_hil | 618.0 | {"sqrt": 1} | 1250.0 / 92.0 | 153.60 | 0.69 |
| gate_run10 | nan | {} | 5.3 / 56.2 | 0.65 | 0.42 |
| gate_run30 | nan | {} | 11.5 / 157.0 | 1.41 | 1.18 |
| isr | nan | {} | 30 | 3.69 | 0.23 |

## Key cohort configurations (34 hemispheres; central assumptions, uW)

| Configuration | Accuracy | Pulses/s | Coverage | Compute | Sensing | Stimulation | Total | uJ per on-target pulse | low / high E_on |
|---|---|---|---|---|---|---|---|---|---|
| sync250|none|100|k1 | 49.0 | 20.67 | 99% | 2.70 | 2.02 | 20.67 | 25.40 | 2.53 | 0.81 / 7.59 |
| sync250|none|100|k2 | 52.4 | 10.33 | 97% | 2.55 | 2.02 | 10.33 | 14.90 | 2.77 | 0.92 / 8.30 |
| sync250|none|100|k3 | 54.4 | 6.87 | 92% | 2.50 | 2.02 | 6.87 | 11.40 | 3.05 | 1.04 / 9.16 |
| sync250|fixed/nro|75|k1 | 69.1 | 5.77 | 87% | 3.07 | 2.02 | 5.77 | 10.87 | 2.76 | 0.96 / 8.34 |
| sync250|fixed/nro|75|k3 | 73.4 | 1.82 | 63% | 3.01 | 2.02 | 1.82 | 6.86 | 5.18 | 1.93 / 15.67 |
| sync250|rise/nro|75|k1 | 76.9 | 3.38 | 84% | 3.06 | 2.02 | 3.38 | 8.47 | 3.28 | 1.17 / 9.90 |
| sync250|rise/nro|50|k1 | 70.0 | 6.28 | 95% | 3.11 | 2.02 | 6.28 | 11.41 | 2.61 | 0.90 / 7.86 |
| sync250|run30/nro|75|k1 | 69.2 | 5.42 | 84% | 4.23 | 2.02 | 5.42 | 11.67 | 3.13 | 1.08 / 9.54 |
| sync250|fixed/hil|75|k1 | 59.1 | 5.77 | 69% | 3.19 | 2.02 | 5.77 | 10.99 | 3.24 | 1.12 / 9.78 |
| ref4096|none|100|k1 | 48.1 | 22.84 | 100% | 44.02 | 2.41 | 22.84 | 69.27 | 6.34 | 2.07 / 20.53 |
| ref4096|none|100|k3 | 54.4 | 7.59 | 95% | 40.72 | 2.41 | 7.59 | 50.72 | 12.31 | 4.10 / 40.69 |
| ref4096|fixed/nro|75|k1 | 70.9 | 6.13 | 89% | 49.99 | 2.41 | 6.13 | 58.53 | 13.64 | 4.55 / 45.23 |

## Best configuration at each burst-coverage floor (central)

- coverage >= 60%: most accurate sync250 rise/nro Q85 k1 80.4% at 7.2 uW (cov 68%); cheapest sync250 fixed/nro Q75 k3 73.4% at 6.9 uW
- coverage >= 70%: most accurate sync250 rise/nro Q75 k1 76.9% at 8.5 uW (cov 84%); cheapest sync250 fixed/nro Q75 k2 71.8% at 7.8 uW
- coverage >= 80%: most accurate sync250 rise/nro Q75 k1 76.9% at 8.5 uW (cov 84%); cheapest sync250 rise/nro Q75 k1 76.9% at 8.5 uW
- coverage >= 90%: most accurate sync250 rise/nro Q65 k1 74.0% at 9.7 uW (cov 91%); cheapest sync250 rise/nro Q65 k1 74.0% at 9.7 uW
- coverage >= 95%: most accurate ref4096 fixed/nro Q65 k1 66.8% at 61.5 uW (cov 95%); cheapest sync250 rise/nro Q25 k1 64.7% at 14.0 uW

## Three-objective front (accuracy up, coverage up, power down; central)

- ref4096 fixed/nro Q25 k1: 54.2%, cov 100%, 18.16/s, 73.16 uW
- ref4096 fixed/nro Q50 k1: 61.5%, cov 98%, 12.20/s, 65.91 uW
- ref4096 fixed/nro Q65 k1: 66.8%, cov 96%, 8.55/s, 61.47 uW
- ref4096 fixed/nro Q95 k1: 82.7%, cov 40%, 1.28/s, 52.63 uW
- ref4096 hyst/nro Q25 k1: 50.4%, cov 100%, 20.73/s, 76.54 uW
- ref4096 hyst/nro Q50 k1: 57.5%, cov 99%, 14.49/s, 68.94 uW
- ref4096 hyst/nro Q65 k1: 62.0%, cov 96%, 10.54/s, 64.14 uW
- ref4096 none Q100 k1: 48.1%, cov 100%, 22.84/s, 69.27 uW
- ref4096 none Q100 k2: 52.0%, cov 99%, 11.40/s, 55.35 uW
- ref4096 run30/nro Q25 k1: 55.4%, cov 100%, 17.02/s, 72.94 uW
- ref4096 run30/nro Q50 k1: 62.5%, cov 98%, 11.39/s, 66.08 uW
- sync250 fixed/nro Q25 k1: 54.0%, cov 99%, 16.72/s, 21.98 uW
- sync250 fixed/nro Q50 k1: 60.5%, cov 97%, 11.39/s, 16.57 uW
- sync250 fixed/nro Q75 k2: 71.8%, cov 74%, 2.78/s, 7.83 uW
- sync250 fixed/nro Q75 k3: 73.4%, cov 63%, 1.82/s, 6.86 uW
- sync250 fixed/nro Q95 k1: 80.5%, cov 38%, 1.24/s, 6.27 uW
- sync250 fixed/rlp Q95 k1: 67.3%, cov 27%, 1.20/s, 5.84 uW
- sync250 hyst/nro Q25 k1: 50.6%, cov 99%, 18.98/s, 24.28 uW
- sync250 hyst/nro Q50 k1: 56.8%, cov 98%, 13.38/s, 18.60 uW
- sync250 minlen/nro Q90 k1: 74.6%, cov 16%, 0.57/s, 5.62 uW
- sync250 minlen/nro Q95 k1: 77.0%, cov 8%, 0.23/s, 5.28 uW
- sync250 none Q100 k1: 49.0%, cov 99%, 20.67/s, 25.40 uW
- sync250 none Q100 k2: 52.4%, cov 97%, 10.33/s, 14.90 uW
- sync250 none Q100 k3: 54.4%, cov 92%, 6.87/s, 11.40 uW
- sync250 rise/nro Q25 k1: 64.7%, cov 96%, 8.85/s, 14.02 uW
- sync250 rise/nro Q50 k1: 70.0%, cov 95%, 6.28/s, 11.41 uW
- sync250 rise/nro Q65 k1: 74.0%, cov 91%, 4.58/s, 9.69 uW
- sync250 rise/nro Q75 k1: 76.9%, cov 84%, 3.38/s, 8.47 uW
- sync250 rise/nro Q85 k1: 80.4%, cov 68%, 2.11/s, 7.18 uW
- sync250 rise/nro Q90 k1: 82.7%, cov 55%, 1.47/s, 6.53 uW
- sync250 rise/nro Q95 k1: 85.2%, cov 36%, 0.79/s, 5.84 uW
- sync250 run10/nro Q25 k1: 55.1%, cov 98%, 15.67/s, 21.32 uW
- sync250 run30/nro Q25 k1: 55.1%, cov 98%, 15.73/s, 22.13 uW

## Sensitivity

- low: sync250|none|100|k1 8.1 uW (stim 77%, compute 11%, 0.81 uJ/on-target); sync250|none|100|k2 5.0 uW (stim 63%, compute 17%, 0.92 uJ/on-target); sync250|none|100|k3 3.9 uW (stim 53%, compute 21%, 1.04 uJ/on-target); sync250|fixed/nro|75|k1 3.8 uW (stim 46%, compute 27%, 0.96 uJ/on-target); sync250|fixed/nro|75|k3 2.6 uW (stim 21%, compute 39%, 1.93 uJ/on-target); sync250|rise/nro|75|k1 3.0 uW (stim 33%, compute 34%, 1.17 uJ/on-target); sync250|rise/nro|50|k1 3.9 uW (stim 48%, compute 26%, 0.90 uJ/on-target); sync250|run30/nro|75|k1 4.0 uW (stim 40%, compute 35%, 1.08 uJ/on-target); sync250|fixed/hil|75|k1 3.8 uW (stim 46%, compute 28%, 1.12 uJ/on-target); ref4096|none|100|k1 22.6 uW (stim 30%, compute 65%, 2.07 uJ/on-target); ref4096|none|100|k3 16.9 uW (stim 13%, compute 80%, 4.10 uJ/on-target); ref4096|fixed/nro|75|k1 19.5 uW (stim 9%, compute 85%, 4.55 uJ/on-target)
- central: sync250|none|100|k1 25.4 uW (stim 81%, compute 11%, 2.53 uJ/on-target); sync250|none|100|k2 14.9 uW (stim 69%, compute 17%, 2.77 uJ/on-target); sync250|none|100|k3 11.4 uW (stim 60%, compute 22%, 3.05 uJ/on-target); sync250|fixed/nro|75|k1 10.9 uW (stim 53%, compute 28%, 2.76 uJ/on-target); sync250|fixed/nro|75|k3 6.9 uW (stim 27%, compute 44%, 5.18 uJ/on-target); sync250|rise/nro|75|k1 8.5 uW (stim 40%, compute 36%, 3.28 uJ/on-target); sync250|rise/nro|50|k1 11.4 uW (stim 55%, compute 27%, 2.61 uJ/on-target); sync250|run30/nro|75|k1 11.7 uW (stim 46%, compute 36%, 3.13 uJ/on-target); sync250|fixed/hil|75|k1 11.0 uW (stim 53%, compute 29%, 3.24 uJ/on-target); ref4096|none|100|k1 69.3 uW (stim 33%, compute 64%, 6.34 uJ/on-target); ref4096|none|100|k3 50.7 uW (stim 15%, compute 80%, 12.31 uJ/on-target); ref4096|fixed/nro|75|k1 58.5 uW (stim 10%, compute 85%, 13.64 uJ/on-target)
- high: sync250|none|100|k1 76.3 uW (stim 81%, compute 12%, 7.59 uJ/on-target); sync250|none|100|k2 44.7 uW (stim 69%, compute 19%, 8.30 uJ/on-target); sync250|none|100|k3 34.2 uW (stim 60%, compute 24%, 9.16 uJ/on-target); sync250|fixed/nro|75|k1 32.8 uW (stim 53%, compute 31%, 8.34 uJ/on-target); sync250|fixed/nro|75|k3 20.8 uW (stim 26%, compute 48%, 15.67 uJ/on-target); sync250|rise/nro|75|k1 25.6 uW (stim 40%, compute 40%, 9.90 uJ/on-target); sync250|rise/nro|50|k1 34.5 uW (stim 55%, compute 30%, 7.86 uJ/on-target); sync250|run30/nro|75|k1 35.6 uW (stim 46%, compute 40%, 9.54 uJ/on-target); sync250|fixed/hil|75|k1 33.2 uW (stim 52%, compute 32%, 9.78 uJ/on-target); ref4096|none|100|k1 224.4 uW (stim 31%, compute 65%, 20.53 uJ/on-target); ref4096|none|100|k3 167.6 uW (stim 14%, compute 81%, 40.69 uJ/on-target); ref4096|fixed/nro|75|k1 194.1 uW (stim 9%, compute 86%, 45.23 uJ/on-target)
- compute_high_stim_low: sync250|none|100|k1 20.5 uW (stim 30%, compute 44%, 2.04 uJ/on-target); sync250|none|100|k2 16.9 uW (stim 18%, compute 50%, 3.13 uJ/on-target); sync250|none|100|k3 15.6 uW (stim 13%, compute 53%, 4.19 uJ/on-target); sync250|fixed/nro|75|k1 17.2 uW (stim 10%, compute 59%, 4.38 uJ/on-target); sync250|fixed/nro|75|k3 15.8 uW (stim 3%, compute 63%, 11.95 uJ/on-target); sync250|rise/nro|75|k1 16.5 uW (stim 6%, compute 62%, 6.37 uJ/on-target); sync250|rise/nro|50|k1 17.5 uW (stim 11%, compute 59%, 3.99 uJ/on-target); sync250|run30/nro|75|k1 21.0 uW (stim 8%, compute 67%, 5.62 uJ/on-target); sync250|fixed/hil|75|k1 17.6 uW (stim 10%, compute 60%, 5.19 uJ/on-target); ref4096|none|100|k1 162.7 uW (stim 4%, compute 90%, 14.89 uJ/on-target); ref4096|none|100|k3 147.1 uW (stim 2%, compute 92%, 35.71 uJ/on-target); ref4096|fixed/nro|75|k1 177.6 uW (stim 1%, compute 94%, 41.37 uJ/on-target)
- compute_low_stim_high: sync250|none|100|k1 63.9 uW (stim 97%, compute 1%, 6.36 uJ/on-target); sync250|none|100|k2 32.8 uW (stim 94%, compute 3%, 6.09 uJ/on-target); sync250|none|100|k3 22.5 uW (stim 92%, compute 4%, 6.01 uJ/on-target); sync250|fixed/nro|75|k1 19.4 uW (stim 90%, compute 5%, 4.92 uJ/on-target); sync250|fixed/nro|75|k3 7.5 uW (stim 73%, compute 13%, 5.64 uJ/on-target); sync250|rise/nro|75|k1 12.2 uW (stim 83%, compute 8%, 4.71 uJ/on-target); sync250|rise/nro|50|k1 20.9 uW (stim 90%, compute 5%, 4.77 uJ/on-target); sync250|run30/nro|75|k1 18.7 uW (stim 87%, compute 8%, 5.00 uJ/on-target); sync250|fixed/hil|75|k1 19.4 uW (stim 89%, compute 5%, 5.71 uJ/on-target); ref4096|none|100|k1 84.2 uW (stim 81%, compute 17%, 7.71 uJ/on-target); ref4096|none|100|k3 37.4 uW (stim 61%, compute 36%, 9.08 uJ/on-target); ref4096|fixed/nro|75|k1 36.1 uW (stim 51%, compute 46%, 8.41 uJ/on-target)

## Review chains (pilot rows; compute at zero pulses, central)

- 250|cheby10|model: 351 k cycles/s, ADC 4096 Hz, 10.54 uW
- 250|lo4|model: 343 k cycles/s, ADC 4096 Hz, 10.29 uW
- 250|lo4|percept: 80 k cycles/s, ADC 250 Hz, 2.40 uW
- 250|lo4|percept_hp: 80 k cycles/s, ADC 250 Hz, 2.40 uW
- 250|lo4@22.5|model: 344 k cycles/s, ADC 4096 Hz, 10.32 uW
- 4096|cheby10|none: 1442 k cycles/s, ADC 4096 Hz, 43.25 uW
- 4096|lo4|none: 1303 k cycles/s, ADC 4096 Hz, 39.08 uW
- 4096|lo4|percept: 1303 k cycles/s, ADC 4096 Hz, 39.08 uW
- 4096|lo4@22.5|none: 1303 k cycles/s, ADC 4096 Hz, 39.08 uW

## Checks

```
{
 "forms_reproduce_loop": {
  "nro_250_max_rel_diff": 1.1855421284472963e-15,
  "nro_4096_max_rel_diff": 5.353689002669817e-15,
  "lo4_250_max_rel_diff": 0.0,
  "lo4_4096_max_rel_diff": 0.0
 },
 "k1_minus_step5_max_abs": {
  "sync250|none|all_acc45": 7.105427357601002e-15,
  "sync250|none|pulses_per_s": 3.552713678800501e-15,
  "sync250|none|offset_first_half": 3.552713678800501e-15,
  "sync250|none|burst_coverage": 1.1102230246251565e-16,
  "sync250|none|all_sd": 0.0,
  "sync250|fixed/nro|all_acc45": 0.0,
  "sync250|fixed/nro|pulses_per_s": 1.7763568394002505e-15,
  "sync250|fixed/nro|offset_first_half": 7.105427357601002e-15,
  "sync250|fixed/nro|burst_coverage": 1.1102230246251565e-16,
  "sync250|fixed/nro|all_sd": 7.105427357601002e-15,
  "ref4096|none|all_acc45": 7.105427357601002e-15,
  "ref4096|none|pulses_per_s": 3.552713678800501e-15,
  "ref4096|none|offset_first_half": 7.105427357601002e-15,
  "ref4096|none|burst_coverage": 1.1102230246251565e-16,
  "ref4096|none|all_sd": 7.105427357601002e-15
 },
 "cohort_n_per_config": [
  34
 ],
 "cohort_items_are_step3_hemis": true,
 "pilots_in_cohort": false,
 "n_costed_rows": {
  "next step 5": 3700,
  "next step 3": 1020,
  "next step 2": 627,
  "next step 6 (k runs)": 333,
  "next step 1": 201,
  "review step 5 / E2_artifact": 54,
  "review step 5 / E5d_patient2_window": 24,
  "review step 5 / E2b_window": 18,
  "review step 5 / E4_highbeta": 18,
  "review step 5 / E5_patient2": 18,
  "review step 5 / E1_scheduling": 16,
  "review step 5 / E1b_lo4_centre": 12,
  "review step 5 / E3_gating": 12,
  "review step 5 / E5c_patient2_4096fe": 8,
  "review step 5 / E5b_patient2_pilotband": 6,
  "review step 5 / E0_protocol": 5
 },
 "power_linear_in_pps": "mean power over hemispheres = power at the mean pulse rate (power is affine in pulses/s per configuration)",
 "review_quotes": {
  "k3_acc": [
   {
    "fe": "model",
    "trigger": "predict",
    "all_acc45": 63.87,
    "pulses_per_s": 6.67
   },
   {
    "fe": "percept",
    "trigger": "predict",
    "all_acc45": 62.19,
    "pulses_per_s": 6.74
   },
   {
    "fe": "percept_hp",
    "trigger": "predict",
    "all_acc45": 41.2,
    "pulses_per_s": 6.63
   },
   {
    "fe": "model",
    "trigger": "scheduled",
    "all_acc45": 62.79,
    "pulses_per_s": 6.49
   },
   {
    "fe": "percept",
    "trigger": "scheduled",
    "all_acc45": 63.28,
    "pulses_per_s": 6.53
   },
   {
    "fe": "percept_hp",
    "trigger": "scheduled",
    "all_acc45": 42.71,
    "pulses_per_s": 6.45
   }
  ],
  "causal_gate": [
   {
    "label": "ref4096",
    "art": "off",
    "all_acc45": 95.37,
    "pulses_per_s": 2.88
   },
   {
    "label": "ref4096",
    "art": "cont",
    "all_acc45": 95.22,
    "pulses_per_s": 2.89
   },
   {
    "label": "sync250",
    "art": "off",
    "all_acc45": 92.26,
    "pulses_per_s": 2.78
   },
   {
    "label": "sync250",
    "art": "cont",
    "all_acc45": 89.97,
    "pulses_per_s": 2.79
   },
   {
    "label": "async250",
    "art": "off",
    "all_acc45": 92.47,
    "pulses_per_s": 2.86
   },
   {
    "label": "async250",
    "art": "cont",
    "all_acc45": 90.67,
    "pulses_per_s": 2.91
   }
  ]
 }
}
```