"""Step 2, closed-loop check: the model re-run aiming at (target - first-half offset).

The post-hoc correction in step2_calibrate.py subtracts the offset from errors of the
uncorrected run. In closed loop, re-aiming moves the pulses (and, with artifact, the artifact
and the Kalman blanking) to other parts of the cycle, so the re-run is the real test.
Only the SECOND half (t >= 31 s) of each re-run is scored; the offset came from the first half
of the uncorrected step-1 run, the gate threshold from the first half of the truth envelope,
the causal-gate threshold from the first half of each re-run's own NRO amplitude.
Variant zp (default): aimed with the first-half offset against the zero-phase truth (headline).
Variant c4096: aimed with the first-half offset against the 4096 Hz chain (250 Hz only), to show
what calibration alone does to the rate effect; scored against both references.
Usage: python -I step2_closedloop.py <work dir> <results dir> [zp|c4096]
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.io as sio

T_SPLIT = 31.0


def wrapd(x):
    return (np.asarray(x, float) + 180.0) % 360.0 - 180.0


def stats(e):
    e = np.asarray(e, float)
    if len(e) < 5:
        return dict(n=len(e), signed=np.nan, sd=np.nan, acc30=np.nan, acc45=np.nan, acc90=np.nan)
    z = np.mean(np.exp(1j * np.radians(e)))
    a = np.abs(e)
    return dict(n=len(e), signed=float(np.degrees(np.angle(z))), sd=float(np.degrees(np.sqrt(-2 * np.log(abs(z))))),
                acc30=float(np.mean(a < 30) * 100), acc45=float(np.mean(a < 45) * 100), acc90=float(np.mean(a < 90) * 100))


def main():
    work, res = Path(sys.argv[1]), Path(sys.argv[2])
    var = sys.argv[3] if len(sys.argv) > 3 else 'zp'
    sfx = '' if var == 'zp' else '_' + var
    out = res / 'step2'
    P = pd.read_csv(out / ('closed_loop' + sfx) / 'pulses.csv')
    off = pd.read_csv(out / f'closed_loop_offsets{sfx}.csv').set_index('tag')
    post = pd.read_csv(out / 'step2_calibration.csv')
    post = post[(post.ref == var) & (post.method == 'NRO')].set_index('tag')
    gate = float(sio.loadmat(res / 'step1' / 'refs_info.mat', squeeze_me=True)['thr_first_half'])
    rows = []
    for tag, G in P.groupby('tag', sort=False):
        base = tag[len('cal_'):]
        # audit: every run of this condition aimed at intended - offset(base), offset from the first half
        assert np.allclose(G.offset_deg, off.loc[base, 'offset_deg'], atol=1e-3), tag
        assert off.loc[base, 't_max_used'] < T_SPLIT
        aim = wrapd(G.tgt_intended_deg - G.offset_deg)
        assert np.max(np.abs(wrapd(aim - G.tgt_aimed_deg))) < 1e-3, 'aim mismatch'
        test = G[G.t_s >= T_SPLIT]
        s = stats(test.e_zp_deg)
        sc = stats(test.e_c4096_deg)
        sv = stats(test[f'e_{var}_deg'])
        g = stats(test[test.amp_zp > gate].e_zp_deg)
        # causal gate: each run's own NRO amplitude, threshold = 75th pct over its first half
        I = sio.loadmat(work / ('runs_cal' + sfx) / tag / 'index.mat', squeeze_me=True, struct_as_record=False)['idx']
        keep = []
        for r in np.atleast_1d(I):
            R = sio.loadmat(r.file, squeeze_me=True, variable_names=['ampNRO', 'fs'])
            fs = int(R['fs'])
            amp = np.asarray(R['ampNRO'], float)
            thr = np.percentile(amp[2 * fs:int(T_SPLIT * fs)], 75)          # samples 2..31 s (0-based n <-> n/fs)
            keep.append((float(r.tgt_paper), thr))
        thr_map = dict(keep)
        thr_p = test.tgt_paper_deg.map(thr_map)
        gc = stats(test[test.amp_nro_at_on_minus1 > thr_p].e_zp_deg)
        p = post.loc[base]
        rows.append(dict(condition=base, aimed_with=var, offset_first_half=off.loc[base, 'offset_deg'],
                         closed_vsaim_signed=sv['signed'], closed_vsaim_sd=sv['sd'], closed_vsaim_acc45=sv['acc45'],
                         posthoc_cal_signed=p.test_cal_signed, posthoc_cal_sd=p.test_cal_sd, posthoc_cal_acc45=p.test_cal_acc45,
                         closed_n=s['n'], closed_signed=s['signed'], closed_sd=s['sd'], closed_acc30=s['acc30'],
                         closed_acc45=s['acc45'], closed_acc90=s['acc90'],
                         closed_c4096_signed=sc['signed'], closed_c4096_sd=sc['sd'],
                         oracle_gated_n=g['n'], oracle_gated_signed=g['signed'], oracle_gated_sd=g['sd'], oracle_gated_acc45=g['acc45'],
                         causal_gated_n=gc['n'], causal_gated_signed=gc['signed'], causal_gated_sd=gc['sd'], causal_gated_acc45=gc['acc45']))
    T = pd.DataFrame(rows)
    T.to_csv(out / f'step2_closed_loop{sfx}.csv', index=False)
    pd.set_option('display.width', 250)
    print(T.round(1).to_string(index=False))


if __name__ == '__main__':
    main()
