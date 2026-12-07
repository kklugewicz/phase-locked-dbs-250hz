"""Step 2: signed bias, then a single offset fitted on the FIRST half, scored on the SECOND half.

Reads results/step1/pulses.csv (one row per delivered pulse, every re-run of Elliot's sweeps,
errors against zp = zero-phase truth and c4096 = 4096 Hz causal chain, both shared by every rate).
Split: analysis window is 2-60 s (eval_phase skips the first 2 s); calibration = pulses with
t < 31 s, test = pulses with t >= 31 s. Every number fitted (offset, gate threshold) uses the
calibration half only; the test half is touched once, to score.
Gate: 75th percentile of the zp envelope over 2-31 s (refs_info.mat thr_first_half), applied to
the zp envelope at each test pulse (oracle gate, as in the pilot).
Writes step2_calibration.csv, step2_per_target_offsets.csv and closed_loop_offsets.csv (the NRO
first-half zp offset per condition, used to re-aim the model for the closed-loop check), plus
closed_loop_offsets_c4096.csv (the same against the 4096 Hz chain, 250 Hz conditions only).
Usage: python -I step2_calibrate.py <results dir>
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.io as sio

T_SPLIT = 31.0
LABEL = {
    'ship4096': '4096 Hz, shipped trigger',
    'port_4096n': '4096 Hz, nearest-sample',
    'port_4096n_noart': '4096 Hz, nearest, no artifact',
    'port_250orig': '250 Hz, shipped trigger (1.5 pulses/s)',
    'port_250n': '250 Hz, nearest-sample',
    'port_250n_noart': '250 Hz, nearest, no artifact',
    'port_250p': '250 Hz, predict (1-sample lead)',
    'port_250p_noart': '250 Hz, predict, no artifact',
    'port_250n_ideal': '250 Hz, nearest, "zero-phase" anti-alias',
}
NAMES = {1: 'arHT', 2: 'NRO', 3: 'ZC'}
CLOSED_LOOP = ['port_4096n', 'port_4096n_noart', 'port_250n', 'port_250n_noart', 'port_250p', 'port_250p_noart']


def wrapd(x):
    return (np.asarray(x, float) + 180.0) % 360.0 - 180.0


def cmean(e):
    z = np.mean(np.exp(1j * np.radians(e)))
    return float(np.degrees(np.angle(z))), float(abs(z))


def stats(e):
    e = np.asarray(e, float)
    if len(e) < 5:
        return dict(n=len(e), signed=np.nan, R=np.nan, sd=np.nan, acc30=np.nan, acc45=np.nan, acc90=np.nan)
    b, R = cmean(e)
    a = np.abs(e)
    return dict(n=len(e), signed=b, R=R, sd=float(np.degrees(np.sqrt(-2 * np.log(R)))),
                acc30=float(np.mean(a < 30) * 100), acc45=float(np.mean(a < 45) * 100), acc90=float(np.mean(a < 90) * 100))


def main():
    res = Path(sys.argv[1])
    out = res / 'step2'
    out.mkdir(exist_ok=True)
    P = pd.read_csv(res / 'step1' / 'pulses.csv')
    P = P[P.kind == 'phase'].copy()
    gate = float(sio.loadmat(res / 'step1' / 'refs_info.mat', squeeze_me=True)['thr_first_half'])
    rows, per_target, cl, cl_c = [], [], [], []
    for (tag, method), G in P.groupby(['tag', 'method'], sort=False):
        cal, test = G[G.t_s < T_SPLIT], G[G.t_s >= T_SPLIT]
        assert cal.t_s.max() < T_SPLIT <= test.t_s.min(), 'split leak'
        for ref in ('zp', 'c4096'):
            col = f'e_{ref}_deg'
            b1, R1 = cmean(cal[col])                       # ONE offset per condition, first half
            b2, _ = cmean(test[col])                       # only reported, never used to correct
            un = stats(test[col])
            cp = stats(wrapd(test[col] - b1))
            corr = []
            for tg, T in test.groupby('tgt_paper_deg'):     # per-target offsets, sensitivity only
                bt, _ = cmean(cal[cal.tgt_paper_deg == tg][col])
                corr.append(wrapd(T[col] - bt))
                per_target.append(dict(tag=tag, method=NAMES[method], ref=ref, tgt_paper=tg,
                                       b1_target=bt, n_cal=int((cal.tgt_paper_deg == tg).sum()), n_test=len(T)))
            ct = stats(np.concatenate(corr)) if corr else stats([])
            gt = test[test.amp_zp > gate]
            gu, gc = stats(gt[col]), stats(wrapd(gt[col] - b1))
            rows.append(dict(tag=tag, condition=LABEL.get(tag, tag), method=NAMES[method], ref=ref,
                             n_cal=len(cal), n_test=len(test), offset_first_half=b1, R_first_half=R1,
                             offset_second_half_reported_only=b2, offset_transfer_error=float(wrapd(b2 - b1)),
                             full_signed=stats(G[col])['signed'],
                             test_uncal_signed=un['signed'], test_uncal_sd=un['sd'], test_uncal_acc45=un['acc45'],
                             test_uncal_acc90=un['acc90'],
                             test_cal_signed=cp['signed'], test_cal_sd=cp['sd'], test_cal_acc30=cp['acc30'],
                             test_cal_acc45=cp['acc45'], test_cal_acc90=cp['acc90'],
                             test_cal_pertarget_acc45=ct['acc45'], test_cal_pertarget_acc90=ct['acc90'],
                             gate_thr=gate, gated_n_test=len(gt), gated_uncal_acc45=gu['acc45'],
                             gated_cal_signed=gc['signed'], gated_cal_sd=gc['sd'], gated_cal_acc45=gc['acc45'],
                             gated_cal_acc90=gc['acc90']))
            if ref == 'zp' and method == 2 and tag in CLOSED_LOOP:
                cl.append(dict(tag=tag, offset_deg=b1, n_cal=len(cal), t_max_used=float(cal.t_s.max())))
            if ref == 'c4096' and method == 2 and tag in CLOSED_LOOP and tag.startswith('port_250'):
                cl_c.append(dict(tag=tag, offset_deg=b1, n_cal=len(cal), t_max_used=float(cal.t_s.max())))
    T = pd.DataFrame(rows)
    T.to_csv(out / 'step2_calibration.csv', index=False)
    pd.DataFrame(per_target).to_csv(out / 'step2_per_target_offsets.csv', index=False)
    pd.DataFrame(cl).to_csv(out / 'closed_loop_offsets.csv', index=False)
    pd.DataFrame(cl_c).to_csv(out / 'closed_loop_offsets_c4096.csv', index=False)
    pd.set_option('display.width', 250)
    for ref in ('zp', 'c4096'):
        print(f'===== ref {ref} (gate thr {gate:.4g})')
        print(T[T.ref == ref][['condition', 'method', 'n_cal', 'n_test', 'full_signed', 'offset_first_half',
                               'offset_transfer_error', 'test_uncal_sd', 'test_uncal_acc45', 'test_cal_signed',
                               'test_cal_sd', 'test_cal_acc45', 'test_cal_acc90', 'gated_n_test', 'gated_cal_acc45']]
              .round(1).to_string(index=False))
    print(pd.DataFrame(cl).round(3).to_string(index=False))
    print(pd.DataFrame(cl_c).round(3).to_string(index=False))


if __name__ == '__main__':
    main()
