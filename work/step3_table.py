"""Step 3 table: one row per error term, predicted vs measured (signed mean +/- circular SD, deg), and
the fix. Reads the outputs of step3_budget.py (results/step3). Measured columns are the step-1 NRO
runs (all 8 targets pooled, pulses after 2 s, error against the zero-phase truth, decomposed
pulse by pulse); the estimator split uses the step-3 re-runs that also saved the estimator input.
Usage: python -I step3_table.py <results dir>
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd


def fmt(m, s=None):
    if m is None or (isinstance(m, float) and np.isnan(m)):
        return 'n/a'
    if s is None or (isinstance(s, float) and np.isnan(s)):
        return f'{m:+.1f}'
    return f'{m:+.1f} ± {s:.1f}'


def main():
    res = Path(sys.argv[1])
    d = res / 'step3'
    T = pd.read_csv(d / 'step3_terms_by_condition.csv')
    J = json.loads((d / 'step3_predictions.json').read_text())
    S = pd.read_csv(d / 'step3_estimator_split.csv') if (d / 'step3_estimator_split.csv').exists() else None
    pr = J['predictions']

    def meas(tag, term):
        r = T[(T.tag == tag) & (T.term == term)]
        return fmt(float(r.measured_mean.iloc[0]), float(r.measured_sd.iloc[0])) if len(r) else 'n/a'

    def pred(tag, term):
        r = T[(T.tag == tag) & (T.term == term)]
        return float(r.predicted_mean.iloc[0]), float(r.predicted_sd.iloc[0])

    def split(tag, k):
        if S is None or not (S.tag == tag).any():
            return 'n/a'
        r = S[S.tag == tag].iloc[0]
        return fmt(float(r[k + '_mean']), float(r[k + '_sd']))

    f = J['fpk']
    q4, q2 = pred('port_4096n', 'quant'), pred('port_250n', 'quant')
    qp = pred('port_250p', 'quant')
    d4, d2 = pred('port_4096n', 'delay'), pred('port_250n', 'delay')
    fbar = float(T[T.tag == 'port_250n'].median_IF_Hz.iloc[0])
    rows = [
        ('Trigger quantization (estimate at the decision sample minus target)',
         f'nearest: {fmt(q2[0], q2[1])} at 250 Hz, {fmt(q4[0], q4[1])} at 4096 Hz (SD = 360·f/(fs·√12)); '
         f'predict rule: {fmt(qp[0], qp[1])}. The review\'s mean 180·f/fs = {180 * fbar / 250:.1f}° holds for a '
         f'first-sample-past-target rule; the model\'s rules pick the nearest sample, mean 0',
         meas('port_4096n', 'quant'), meas('port_250n', 'quant'), meas('port_250p', 'quant'),
         'Sub-sample scheduling (step 5) removes it; negligible at 4096 Hz'),
        ('Decision-to-stim delay (model fires one sample after deciding)',
         f'+360·f/fs: {fmt(d2[0])} at 250 Hz, {fmt(d4[0])} at 4096 Hz',
         meas('port_4096n', 'delay'), meas('port_250n', 'delay'), meas('port_250p', 'delay'),
         'Predict rule aims one sample early and cancels the mean (quant + delay = 0); or schedule the pulse'),
        ('Anti-alias lag (4th-order Butterworth 100 Hz, causal, 250 Hz only)',
         f'{fmt(pr["AA"][0], pr["AA"][1])} spectrum-weighted; {-pr["at_fpk"]["aa_phase"]:.1f}° at {f:.1f} Hz (review: ~34°)',
         '0 (no anti-alias)', meas('port_250n', 'AA'), meas('port_250p', 'AA'),
         'Nearly constant (SD ~5°): first-half calibration removes it (step 2)'),
        ('250 Hz bandpass vs the same design at 4096 Hz',
         fmt(pr['BP250'][0], pr['BP250'][1]),
         '0', meas('port_250n', 'BP250'), meas('port_250p', 'BP250'), 'None needed'),
        ('Bandpass phase: cheby10 18-24 Hz vs zero-phase truth (20-25 Hz)',
         f'{fmt(pr["bandpass"][0], pr["bandpass"][1])} spectrum-weighted (filter phase {pr["at_fpk"]["bp4096_phase"]:.0f}° '
         f'at {f:.1f} Hz, group delay {pr["at_fpk"]["bp4096_group_delay_ms"]:.0f} ms, so ~{2 * np.pi * pr["at_fpk"]["bp4096_group_delay_ms"] * 1e-3 * 180 / np.pi:.0f}° per Hz of beta drift)',
         meas('port_4096n', 'bandpass'), meas('port_250n', 'bandpass'), meas('port_250p', 'bandpass'),
         'Low-order bandpass (step 4); the largest term at every rate'),
        ('Estimator noise: NRO vs analytic phase of its own input (no artifact, no blanking)',
         'Same at both rates (the NRO is an exact discretization)',
         split('s3_port_4096n_noart_w1', 'NRO'), split('s3_port_250n_noart_w1', 'NRO'), split('s3_port_250p_noart_w1', 'NRO'),
         'Inherent to the NRO; amplitude gating (step 5) keeps the cleaner cycles'),
        ('Kalman blanking alone (no artifact): model window, 12 ms',
         f'No closed form. Scale: while blanked the Kalman free-runs its AR(2) model (resonance '
         f'{J["kalman_AR2_resonance_Hz"]["250"]:.1f} Hz vs beta {f:.1f} Hz), drifting ~{J["blanking_drift_pred_deg"]["4096Hz_12ms"]:.0f}° (4096) / '
         f'~{J["blanking_drift_pred_deg"]["250Hz_12ms"]:.0f}° (250) per stretch; one stretch per pulse, so 12 ms blanks ~27% of every beta cycle',
         split('s3_port_4096n_noart', 'art_blank'), split('s3_port_250n_noart', 'art_blank'), split('s3_port_250p_noart', 'art_blank'),
         'Shorter blanking, or none if the front end keeps the artifact small; fewer pulses (step 5)'),
        ('Kalman blanking alone at 28 ms (the 250 Hz artifact window)',
         f'Scale: ~{J["blanking_drift_pred_deg"]["250Hz_28ms"]:.0f}° drift per stretch; 28 ms blanks ~60% of every cycle',
         'n/a', split('s3_port_250n_noart_w28', 'art_blank'), split('s3_port_250p_noart_w28', 'art_blank'),
         'as above'),
        ('Artifact + blanking (the model\'s artifact runs: 12 ms at 4096, 28 ms at 250 Hz)',
         'No closed form (template residue after blanking)',
         split('s3_port_4096n', 'art_blank'), split('s3_port_250n', 'art_blank'), split('s3_port_250p', 'art_blank'),
         'Percept-style front end, random sub-sample pulse offsets, fewer pulses (step 5)'),
        ('Total against the zero-phase truth',
         f'sum of predicted means, estimator/blanking excluded: {fmt(pred("port_4096n", "TOTAL")[0])} (4096), '
         f'{fmt(pred("port_250n", "TOTAL")[0])} (250 nearest), {fmt(pred("port_250p", "TOTAL")[0])} (250 predict)',
         meas('port_4096n', 'TOTAL'), meas('port_250n', 'TOTAL'), meas('port_250p', 'TOTAL'), ''),
    ]
    head = ('| Term | Predicted (deg) | Measured 4096 Hz, nearest | Measured 250 Hz, nearest | Measured 250 Hz, predict | Fix |\n'
            '|---|---|---|---|---|---|\n')
    md = head + ''.join(f'| {a} | {b} | {c} | {e} | {g} | {h} |\n' for a, b, c, e, g, h in rows)
    it = J['ideal_data_timing']
    md += (f'\nMeasured = signed mean ± circular SD over all pulses (8 targets pooled, artifact runs unless noted). '
           f'Terms add up exactly to the zero-phase error of every pulse (max telescoping error '
           f'{J["telescoping_max_err_deg"]:.1e}°).\n\n'
           f'Elliot\'s "zero-phase anti-alias" data: samples are labelled {-it["best_shift_ms"]:.3f} ms late '
           f'(expected {-it["expected_shift_ms"]:.3f} ms from resample\'s time base), a {it["lag_deg_at_fpk"]:.1f}° lag at {f:.1f} Hz, '
           f'so that run kept a {fmt(pr["chain_ideal"][0], pr["chain_ideal"][1])} chain term (measured '
           f'{meas("port_250n_ideal", "chain")}) instead of the {fmt(pr["chain_ideal_if_labels_were_right"][0])} a correct label gives.\n')
    fx = d / 'step3_idealfix.csv'
    if fx.exists():
        F = pd.read_csv(fx)
        md += ('\n| 250 Hz nearest, artifact, NRO | chain term predicted | chain term measured | total vs zero-phase truth | '
               'total vs 4096 Hz chain |\n|---|---|---|---|---|\n')
        for r in F.itertuples():
            md += (f'| {r.condition} | {r.chain_predicted:+.1f} | {fmt(r.chain_mean, r.chain_sd)} | {fmt(r.zp_total_mean, r.zp_total_sd)} | '
                   f'{fmt(r.c4096_total_mean, r.c4096_total_sd)} |\n')
    (d / 'STEP3_TABLE.md').write_text(md, encoding='utf-8')
    print(md)


if __name__ == '__main__':
    main()
