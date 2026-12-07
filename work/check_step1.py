"""Independent re-implementation (scipy, not MATLAB) of the step-1 scoring, as an audit.

1. Rebuild the zero-phase truth from dataset1.mat the way eval_phase.m describes it.
2. For a sample of saved runs, recompute every pulse's zp and c4096 error from the run file
   (pulse onsets, fs) and compare with results/step1/pulses.csv.
3. Compare every re-run with Elliot's own logged numbers (pulse count, own-ref signed bias,
   zp signed bias, std), run by run, in run order.
Usage: python -I check_step1.py <work dir> <results/step1 dir>
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.io as sio
import scipy.signal as sg

FS0 = 4096


def wrapd(x):
    return (np.asarray(x) + 180.0) % 360.0 - 180.0


def zp_truth(raw):
    x0 = raw[:, 1].astype(float)
    b, a = sg.butter(2, 2 / (FS0 / 2), 'high')
    x0 = sg.filtfilt(b, a, x0, padlen=3 * (max(len(a), len(b)) - 1))
    seg = x0[2 * FS0 - 1:min(len(x0), 62 * FS0)]          # MATLAB x0(2*FS0:62*FS0), 1-based
    f, P = sg.welch(seg, fs=FS0, window='hamming', nperseg=2 * FS0, noverlap=FS0, nfft=2 * FS0,
                    detrend=False, scaling='density')
    sel = (f >= 13) & (f <= 30)
    fpk = f[sel][np.argmax(P[sel])]
    b, a = sg.butter(2, [(fpk - 2.5) / (FS0 / 2), (fpk + 2.5) / (FS0 / 2)], 'bandpass')
    an0 = sg.hilbert(sg.filtfilt(b, a, x0, padlen=3 * (max(len(a), len(b)) - 1)))
    return an0, fpk


def interp_c(arr, pos1):
    """MATLAB interp1((1:N)', arr, pos1, 'linear') for complex arr, 1-based positions."""
    x = np.arange(1, len(arr) + 1, dtype=float)
    return np.interp(pos1, x, arr.real) + 1j * np.interp(pos1, x, arr.imag)


def main():
    work, out = Path(sys.argv[1]), Path(sys.argv[2])
    raw = sio.loadmat(work / 'pldbs_run/SimulnkModel/dataset1.mat')['rawNot']
    an0, fpk = zp_truth(raw)
    print(f'python zp: fpk {fpk:.2f} Hz, band {fpk - 2.5:.1f}-{fpk + 2.5:.1f}')
    pulses = pd.read_csv(out / 'pulses.csv')
    runs = pd.read_csv(out / 'runs.csv')
    # c4096 source: first NRO phase run of ship4096 (same as make_refs.m)
    idx = sio.loadmat(work / 'runs/ship4096/index.mat', squeeze_me=True, struct_as_record=False)['idx']
    src = [r for r in idx if r.method == 2 and r.kind == 'phase'][0].file
    simout = sio.loadmat(src, squeeze_me=True)['simout'].astype(float)
    anc = sg.hilbert(simout)
    worst = {'zp': 0.0, 'c4096': 0.0}
    checked = 0
    for tag in pulses.tag.unique():
        sub = pulses[pulses.tag == tag]
        I = sio.loadmat(work / f'runs/{tag}/index.mat', squeeze_me=True, struct_as_record=False)['idx']
        I = np.atleast_1d(I)
        for run in sorted(sub.run.unique())[::3]:          # every third run of every condition
            R = sio.loadmat(I[run - 1].file, squeeze_me=True)
            fs = int(R['fs'])
            on = np.atleast_1d(R['onAll']).astype(float)
            on = on[on > round(2 * fs)]
            t = (on - 1) / fs
            tgt = np.degrees(np.angle(np.exp(1j * float(R['target']))))
            ezp = wrapd(np.degrees(np.angle(interp_c(an0, t * FS0))) - tgt)
            ec = wrapd(np.degrees(np.angle(interp_c(anc, t * FS0 + 1))) - tgt)
            s = sub[sub.run == run]
            assert len(s) == len(on), (tag, run, len(s), len(on))
            dz = np.max(np.abs(wrapd(ezp - s.e_zp_deg.values))) if len(on) else 0.0
            dc = np.max(np.abs(wrapd(ec - s.e_c4096_deg.values))) if len(on) else 0.0
            worst['zp'] = max(worst['zp'], dz)
            worst['c4096'] = max(worst['c4096'], dc)
            checked += 1
    print(f'independent rescoring of {checked} runs: worst |python - matlab| zp {worst["zp"]:.2e} deg, '
          f'c4096 {worst["c4096"]:.2e} deg')
    # run-by-run comparison with Elliot's logs
    # ship4096 (sweep_log): Elliot's sweep was scored with an older eval_phase time mapping for the
    # zero-phase reference, so only the pulse count and the own-ref numbers are comparable there; the
    # zp numbers of the same NRO runs are checked against the gate log (current eval_phase).
    logs = json.loads((work / 'elliot_logs.json').read_text())
    rows = []
    for tag, recs in logs.items():
        mt = 'ship4096' if tag in ('ship4096', 'gate_fs4096') else tag
        mine = runs[(runs.tag == mt)]
        if tag == 'gate_fs4096':     # gate = NRO phase runs + one 12 ms width run of the rebuilt shipped model
            mine = mine[(mine.method == 2)]
        own = mine[mine.ref == 'own']
        zp = mine[mine.ref == 'zp'].set_index('run')
        used = set()
        for r in recs:
            # match by method, target (model conv.) and the Kalman window (samples)
            m = own[(own.method == r['method']) & (np.abs(wrapd(own.tgt_model_deg - r['tgt_model'])) < 1e-3)]
            if 'win_samples' in r:
                ws = r['win_samples']
                m = m[np.floor(m.width_ms.fillna(12) * 1e-3 * m.fs + 1e-9) == ws]
            ok = [i for i in m.index if m.loc[i, 'run'] not in used and m.loc[i, 'nPulses'] == r['n'] and
                  (r['n'] == 0 or abs(m.loc[i, 'signed_deg'] - r['ref']['signed']) < 0.06)]
            if not ok:
                rows.append(dict(tag=tag, method=r['method'], tgt=r['tgt_model'], n_elliot=r['n'],
                                 n_mine=str(list(m.nPulses)), own_elliot=r.get('ref', {}).get('signed'),
                                 own_mine=str(list(np.round(m.signed_deg, 2))), n_own_match=False, zp_check='n/a', match=False))
                continue
            i = ok[0]
            run = int(m.loc[i, 'run'])
            used.add(run)
            z = zp.loc[run]
            if tag == 'ship4096':
                zcheck, zmatch = 'not comparable (older eval_phase mapping in sweep log)', True
            elif r['n'] == 0:
                zcheck, zmatch = 'no pulses', True
            else:
                zmatch = abs(z.signed_deg - r['zp']['signed']) < 0.06 and abs(z.sd_deg - r['zp']['std']) < 0.006
                zcheck = 'match' if zmatch else 'MISMATCH'
            rows.append(dict(tag=tag, method=r['method'], tgt=r['tgt_model'], run=run, n_elliot=r['n'], n_mine=int(m.loc[i, 'nPulses']),
                             own_elliot=r.get('ref', {}).get('signed'), own_mine=round(m.loc[i, 'signed_deg'], 2),
                             zp_elliot=r.get('zp', {}).get('signed'), zp_mine=round(z.signed_deg, 2),
                             n_own_match=True, zp_check=zcheck, match=bool(zmatch)))
    df = pd.DataFrame(rows)
    df.to_csv(out / 'validation_vs_elliot_logs.csv', index=False)
    print(df.groupby('tag').agg(n_and_own_match=('n_own_match', 'sum'), zp_ok=('match', 'sum'), runs=('match', 'count')).to_string())
    bad = df[~df.match]
    if len(bad):
        print('MISMATCHES:')
        print(bad.to_string())


if __name__ == '__main__':
    main()
