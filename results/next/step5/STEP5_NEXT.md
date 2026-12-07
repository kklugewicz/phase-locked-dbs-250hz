# Next step 5: gating, accuracy against coverage

34 hemispheres from 19 patients (step 3); pilots apart. Second-half accuracy (% within +/-45 deg),
cohort means with 95% two-stage bootstrap intervals.

## Per gate at Q75 (and the ungated run)

| Device | Gate | Accuracy | Pulses/s | Burst coverage | In-burst pulses | Gate open (2nd half) |
|---|---|---|---|---|---|---|
| sync250 | none | 49.0 [47.2, 50.8] | 20.7 | 99% | 25% | 100% |
| sync250 | fixed/nro | 69.1 [67.1, 71.1] | 5.8 | 87% | 49% | 27% |
| sync250 | run10/nro | 68.7 [66.3, 71.1] | 5.5 | 83% | 47% | 25% |
| sync250 | run30/nro | 69.2 [66.7, 71.7] | 5.4 | 84% | 49% | 25% |
| sync250 | hyst/nro | 64.2 [62.2, 66.3] | 7.4 | 89% | 43% | 35% |
| sync250 | minlen/nro | 69.6 [67.0, 72.4] | 2.0 | 37% | 52% | 9% |
| sync250 | rise/nro | 76.9 [75.2, 78.7] | 3.4 | 84% | 56% | 16% |
| sync250 | fixed/hil | 59.1 [57.0, 61.2] | 5.8 | 69% | 39% | 27% |
| sync250 | fixed/rlp | 59.9 [58.0, 62.1] | 5.8 | 69% | 40% | 28% |
| sync250 | fixed/snr | 61.2 [59.2, 63.5] | 5.1 | 64% | 42% | 24% |
| sync250 | oracle | 70.9 [68.9, 72.9] | 5.2 | 99% | 98% | 25% |
| ref4096 | none | 48.1 [46.3, 49.9] | 22.8 | 100% | 25% | 100% |
| ref4096 | fixed/nro | 70.9 [68.8, 73.2] | 6.1 | 89% | 49% | 27% |
| ref4096 | run30/nro | 70.9 [68.5, 73.3] | 5.7 | 86% | 49% | 25% |
| ref4096 | hyst/nro | 65.4 [63.4, 67.5] | 7.9 | 92% | 43% | 35% |
| ref4096 | oracle | 70.0 [67.8, 72.2] | 5.6 | 100% | 100% | 25% |

## Accuracy at matched burst coverage (gate minus fixed/nro, paired)

| Device | Gate | cov 60% | cov 70% | cov 80% | cov 90% |
|---|---|---|---|---|---|
| sync250 | fixed/nro | 76.2 (n 33) | 73.8 (n 34) | 71.0 (n 34) | 67.0 (n 34) |
| sync250 | run10/nro | 75.0, -1.1 [-2.4, -0.0] (n 33) | 72.5, -1.3 [-2.4, -0.2] (n 34) | 69.5, -1.5 [-2.6, -0.7] (n 34) | 65.3, -1.8 [-2.9, -0.8] (n 34) |
| sync250 | run30/nro | 75.3, -0.7 [-1.7, +0.1] (n 33) | 73.0, -0.8 [-1.6, -0.1] (n 34) | 70.3, -0.7 [-1.4, -0.0] (n 34) | 66.2, -0.8 [-1.7, -0.1] (n 34) |
| sync250 | hyst/nro | 69.9, -6.1 [-7.0, -5.2] (n 31) | 68.1, -5.6 [-6.4, -4.9] (n 34) | 66.2, -4.8 [-5.4, -4.2] (n 34) | 63.1, -3.9 [-4.4, -3.4] (n 34) |
| sync250 | minlen/nro | 62.9, -13.1 [-14.9, -11.7] (n 33) | 61.0, -13.2 [-14.7, -11.8] (n 30) | 59.3, -13.0 [-14.4, -11.7] (n 22) | 57.4, -11.5 [-13.6, -8.4] (n 7) |
| sync250 | rise/nro | 81.6, +5.5 [+4.7, +6.4] (n 33) | 79.7, +5.9 [+5.1, +6.7] (n 34) | 77.3, +6.3 [+5.2, +7.2] (n 34) | 75.5, +7.5 [+6.8, +8.2] (n 30) |
| sync250 | fixed/hil | 60.8, -15.4 [-16.9, -14.1] (n 33) | 58.9, -14.9 [-16.1, -13.6] (n 34) | 56.9, -14.1 [-15.3, -12.9] (n 34) | 55.1, -13.0 [-14.0, -11.9] (n 30) |
| sync250 | fixed/rlp | 61.7, -14.4 [-15.9, -13.2] (n 33) | 59.6, -14.2 [-15.5, -13.0] (n 34) | 57.5, -13.5 [-14.7, -12.3] (n 34) | 55.3, -11.9 [-13.2, -10.7] (n 33) |
| sync250 | fixed/snr | 61.9, -14.2 [-15.8, -13.0] (n 33) | 59.8, -14.0 [-15.3, -12.8] (n 34) | 57.8, -13.2 [-14.5, -12.1] (n 34) | 55.6, -12.0 [-13.2, -10.9] (n 30) |
| sync250 | oracle | 78.4, +2.5 [+0.8, +4.2] (n 33) | 77.1, +3.3 [+1.7, +4.8] (n 34) | 75.6, +4.6 [+3.2, +6.1] (n 34) | 73.3, +6.3 [+4.8, +8.2] (n 34) |
| ref4096 | fixed/nro | 79.2 (n 32) | 76.9 (n 34) | 74.2 (n 34) | 70.4 (n 34) |
| ref4096 | run30/nro | 78.3, -0.7 [-1.7, +0.1] (n 32) | 76.0, -0.9 [-1.8, -0.1] (n 34) | 73.1, -1.1 [-1.9, -0.4] (n 34) | 69.3, -1.1 [-1.8, -0.4] (n 34) |
| ref4096 | hyst/nro | 72.4, -6.7 [-7.5, -5.8] (n 31) | 70.6, -6.2 [-6.9, -5.5] (n 34) | 68.6, -5.6 [-6.1, -5.1] (n 34) | 65.8, -4.6 [-5.1, -4.1] (n 34) |
| ref4096 | oracle | 78.4, -0.5 [-2.4, +1.4] (n 32) | 76.8, -0.0 [-1.8, +1.7] (n 34) | 75.2, +1.0 [-0.6, +2.5] (n 34) | 72.8, +2.5 [+1.0, +4.0] (n 34) |

## Accuracy at matched pulse rate (gate minus fixed/nro, paired)

| Device | Gate | 2/s | 4/s | 6/s | 8/s |
|---|---|---|---|---|---|
| sync250 | fixed/nro | 76.8 (n 29) | 72.1 (n 34) | 67.9 (n 34) | 64.9 (n 32) |
| sync250 | run10/nro | 76.6, -0.5 [-1.6, +0.5] (n 29) | 71.2, -0.9 [-1.9, -0.0] (n 34) | 67.2, -0.7 [-1.5, -0.0] (n 34) | 64.0, -0.7 [-1.3, -0.1] (n 32) |
| sync250 | run30/nro | 76.7, -0.6 [-1.5, +0.2] (n 29) | 71.6, -0.5 [-1.1, +0.1] (n 34) | 67.8, -0.2 [-0.8, +0.3] (n 34) | 64.4, -0.2 [-0.8, +0.3] (n 32) |
| sync250 | hyst/nro | 70.9, -4.3 [-5.6, -3.0] (n 16) | 68.3, -3.6 [-4.3, -2.9] (n 31) | 65.2, -2.8 [-3.3, -2.2] (n 34) | 62.4, -2.2 [-2.6, -1.9] (n 32) |
| sync250 | minlen/nro | 68.4, -8.7 [-10.3, -7.5] (n 29) | 63.9, -8.3 [-9.2, -7.4] (n 33) | 61.0, -7.8 [-8.5, -7.1] (n 30) | 59.6, -7.2 [-8.1, -6.5] (n 23) |
| sync250 | rise/nro | 80.2, +3.0 [+1.8, +4.1] (n 29) | 74.6, +2.5 [+1.4, +3.5] (n 34) | 71.4, +2.5 [+1.3, +3.4] (n 28) | 68.6, +2.4 [+1.5, +3.2] (n 21) |
| sync250 | fixed/hil | 63.9, -13.0 [-14.4, -11.7] (n 29) | 60.8, -11.3 [-12.2, -10.4] (n 34) | 58.5, -9.4 [-10.3, -8.7] (n 34) | 56.7, -8.1 [-8.9, -7.4] (n 32) |
| sync250 | fixed/rlp | 65.2, -11.7 [-13.1, -10.5] (n 29) | 62.0, -10.1 [-11.0, -9.2] (n 34) | 59.3, -8.6 [-9.4, -7.9] (n 34) | 57.4, -7.5 [-8.2, -6.7] (n 32) |
| sync250 | fixed/snr | 65.6, -11.4 [-12.9, -10.0] (n 29) | 62.1, -9.9 [-11.0, -9.0] (n 34) | 59.6, -8.3 [-9.1, -7.6] (n 34) | 57.6, -7.3 [-8.0, -6.5] (n 32) |
| sync250 | oracle | 78.9, +1.6 [+0.0, +3.2] (n 29) | 72.9, +0.8 [-0.3, +1.8] (n 34) | 68.3, +0.4 [-0.5, +1.2] (n 34) | 65.1, +0.2 [-0.5, +0.9] (n 32) |
| ref4096 | fixed/nro | 79.5 (n 29) | 74.6 (n 34) | 70.7 (n 34) | 67.1 (n 34) |
| ref4096 | run30/nro | 79.6, -0.4 [-1.2, +0.4] (n 29) | 74.1, -0.4 [-1.1, +0.2] (n 34) | 70.1, -0.5 [-1.1, -0.0] (n 34) | 66.8, -0.3 [-0.8, +0.1] (n 34) |
| ref4096 | hyst/nro | 72.6, -4.5 [-5.8, -3.2] (n 15) | 70.7, -3.9 [-4.5, -3.3] (n 31) | 67.4, -3.3 [-3.8, -2.8] (n 34) | 64.6, -2.5 [-2.9, -2.0] (n 34) |
| ref4096 | oracle | 79.3, -0.8 [-2.8, +1.1] (n 29) | 73.0, -1.5 [-2.8, -0.2] (n 34) | 68.5, -2.1 [-3.1, -1.2] (n 34) | 64.8, -2.3 [-3.0, -1.6] (n 34) |

## Oracle minus each causal gate at matched coverage (sync250)

- fixed/nro: cov 60% +2.5 [+0.8, +4.2] (n 33); cov 70% +3.3 [+1.7, +4.8] (n 34); cov 80% +4.6 [+3.2, +6.1] (n 34); cov 90% +6.3 [+4.8, +8.2] (n 34)
- run10/nro: cov 60% +3.5 [+1.5, +5.4] (n 34); cov 70% +4.5 [+2.8, +6.3] (n 34); cov 80% +6.1 [+4.6, +7.7] (n 34); cov 90% +8.1 [+6.4, +9.9] (n 34)
- run30/nro: cov 60% +3.1 [+1.3, +4.9] (n 34); cov 70% +4.1 [+2.5, +5.7] (n 34); cov 80% +5.3 [+3.8, +6.7] (n 34); cov 90% +7.1 [+5.5, +9.0] (n 34)
- hyst/nro: cov 60% +8.7 [+6.8, +10.7] (n 31); cov 70% +8.9 [+7.4, +10.6] (n 34); cov 80% +9.4 [+8.0, +10.8] (n 34); cov 90% +10.2 [+8.7, +11.9] (n 34)
- minlen/nro: cov 60% +15.5 [+13.5, +17.7] (n 34); cov 70% +16.4 [+14.5, +18.3] (n 30); cov 80% +16.6 [+14.5, +18.7] (n 22); cov 90% +14.9 [+10.2, +18.1] (n 7)
- rise/nro: cov 60% -3.2 [-5.2, -1.3] (n 34); cov 70% -2.7 [-4.5, -0.7] (n 34); cov 80% -1.7 [-3.6, +0.4] (n 34); cov 90% -2.3 [-3.6, -0.8] (n 30)
- fixed/hil: cov 60% +17.6 [+15.6, +19.8] (n 34); cov 70% +18.1 [+16.2, +20.3] (n 34); cov 80% +18.6 [+16.8, +20.8] (n 34); cov 90% +18.2 [+16.3, +20.3] (n 30)
- fixed/rlp: cov 60% +16.7 [+14.7, +18.8] (n 34); cov 70% +17.5 [+15.6, +19.5] (n 34); cov 80% +18.0 [+16.2, +20.0] (n 34); cov 90% +18.0 [+16.2, +19.9] (n 33)
- fixed/snr: cov 60% +16.6 [+14.6, +18.6] (n 34); cov 70% +17.2 [+15.4, +19.3] (n 34); cov 80% +17.8 [+16.0, +19.8] (n 34); cov 90% +17.6 [+15.8, +19.6] (n 30)

## 4096 Hz minus 250 Hz at matched coverage

- fixed/nro: cov 60% +3.0 [+2.4, +3.6] (n 32); cov 70% +3.1 [+2.6, +3.6] (n 34); cov 80% +3.2 [+2.7, +3.6] (n 34); cov 90% +3.3 [+2.8, +4.0] (n 34)
- run30/nro: cov 60% +3.0 [+2.4, +3.6] (n 34); cov 70% +3.0 [+2.4, +3.6] (n 34); cov 80% +2.8 [+2.3, +3.3] (n 34); cov 90% +3.1 [+2.7, +3.7] (n 34)
- hyst/nro: cov 60% +2.5 [+1.8, +3.1] (n 31); cov 70% +2.5 [+2.0, +2.9] (n 34); cov 80% +2.4 [+2.0, +2.9] (n 34); cov 90% +2.7 [+2.2, +3.2] (n 34)
- oracle: cov 60% -0.0 [-0.6, +0.6] (n 34); cov 70% -0.3 [-0.8, +0.3] (n 34); cov 80% -0.4 [-1.0, +0.1] (n 34); cov 90% -0.5 [-1.1, +0.1] (n 34)

## Gate open in the second half at Q75 (25% expected if the first half carries over)

- dataset1: fixed 14%, running 10 s 23%, running 30 s 18% (sensing only, fixed: 14%)
- patient2: fixed 46%, running 10 s 27%, running 30 s 26% (sensing only, fixed: 43%)
- patient2L: fixed 39%, running 10 s 25%, running 30 s 25% (sensing only, fixed: 38%)
- cohort sync250|fixed/nro: median 27%, range 9-52%, mean |open - 25%| 5.8 points, outside 15-35%: 6 of 34
- cohort sync250|run10/nro: median 25%, range 24-28%, mean |open - 25%| 0.7 points, outside 15-35%: 0 of 34
- cohort sync250|run30/nro: median 25%, range 23-28%, mean |open - 25%| 0.9 points, outside 15-35%: 0 of 34
- cohort sync250|sense_fixed_2nd: median 25%, range 7-46%, mean |open - 25%| 5.4 points, outside 15-35%: 6 of 34

## Pilots (each its own recording; not pooled)

- dataset1 sync250 (Q75): none 58.4% 20.1/s cov 100%; fixed/nro 89.5% 3.0/s cov 73%; run10/nro 83.3% 4.7/s cov 88%; run30/nro 85.2% 3.9/s cov 81%; hyst/nro 82.3% 3.9/s cov 77%; minlen/nro 88.0% 0.8/s cov 36%; rise/nro 94.1% 1.7/s cov 73%; fixed/hil 78.6% 3.0/s cov 61%; fixed/rlp 79.4% 2.8/s cov 58%; fixed/snr 77.4% 3.3/s cov 62%; oracle 88.4% 2.8/s cov 100%
- dataset1 ref4096 (Q75): none 58.6% 21.6/s cov 100%; fixed/nro 92.6% 2.9/s cov 75%; run30/nro 89.8% 4.0/s cov 81%; hyst/nro 87.7% 4.0/s cov 80%; oracle 90.6% 2.9/s cov 100%
- patient2 sync250 (Q75): none 50.5% 20.0/s cov 100%; fixed/nro 65.9% 9.5/s cov 90%; run10/nro 68.7% 5.6/s cov 71%; run30/nro 72.3% 5.3/s cov 68%; hyst/nro 62.2% 10.8/s cov 92%; minlen/nro 67.7% 3.7/s cov 49%; rise/nro 78.2% 5.0/s cov 88%; fixed/hil 57.9% 9.6/s cov 85%; fixed/rlp 59.2% 9.9/s cov 86%; fixed/snr 59.9% 5.8/s cov 64%; oracle 65.0% 9.0/s cov 100%
- patient2 ref4096 (Q75): none 48.3% 21.9/s cov 100%; fixed/nro 65.9% 10.0/s cov 92%; run30/nro 72.7% 5.6/s cov 70%; hyst/nro 61.5% 11.5/s cov 93%; oracle 62.2% 9.8/s cov 100%
- patient2L sync250 (Q75): none 56.1% 12.9/s cov 99%; fixed/nro 74.9% 5.3/s cov 94%; run10/nro 77.0% 3.4/s cov 75%; run30/nro 78.4% 3.4/s cov 79%; hyst/nro 69.7% 6.6/s cov 95%; minlen/nro 78.6% 2.3/s cov 53%; rise/nro 79.2% 2.9/s cov 89%; fixed/hil 68.2% 5.4/s cov 87%; fixed/rlp 69.3% 5.3/s cov 87%; fixed/snr 71.9% 4.2/s cov 79%; oracle 75.1% 4.9/s cov 99%
- patient2L ref4096 (Q75): none 56.7% 15.4/s cov 100%; fixed/nro 77.3% 6.0/s cov 95%; run30/nro 81.0% 3.8/s cov 83%; hyst/nro 71.7% 7.4/s cov 97%; oracle 76.5% 5.6/s cov 100%

## Checks

```
{
 "vs_step3_max_abs_diff_hemis": {
  "sync250": {
   "fixed75_minus_step3_causal_acc": 0.0,
   "fixed75_minus_step3_causal_pps": 1.7763568394002505e-15,
   "fixed75_minus_step3_causal_b1": 7.105427357601002e-15,
   "none_minus_step3_none_acc": 7.105427357601002e-15,
   "none_minus_step3_none_pps": 7.105427357601002e-15
  },
  "ref4096": {
   "fixed75_minus_step3_causal_acc": 0.0,
   "fixed75_minus_step3_causal_pps": 1.7763568394002505e-15,
   "fixed75_minus_step3_causal_b1": 7.105427357601002e-15,
   "none_minus_step3_none_acc": 7.105427357601002e-15,
   "none_minus_step3_none_pps": 7.105427357601002e-15
  }
 },
 "pilot_handling_chosen_here": {
  "dataset1": {
   "sync250": "S16P",
   "ref4096": "S16P"
  },
  "patient2": {
   "sync250": "S8P",
   "ref4096": "S12P"
  },
  "patient2L": {
   "sync250": "S16P",
   "ref4096": "S12P"
  }
 },
 "seeds": true,
 "first_half_open_frac_nro_Q75": {
  "min": 0.249993265993266,
  "max": 0.2500689655172414
 },
 "every_curve_has_all_hemis": true,
 "n_hemis": 34,
 "n_patients": 19,
 "oracle_coverage_q_le_75_min": 0.9222972972972974,
 "scored_second_half_only": "asserted per run in next_step5.score (test.t.min() >= split)",
 "n_bursts_min_max": [
  37,
  175
 ],
 "n_blocks_min_max": [
  12,
  38
 ],
 "minutes_total": 142.80496165355046
}
```