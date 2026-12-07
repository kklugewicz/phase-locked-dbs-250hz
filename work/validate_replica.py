"""Validate the Python replica of the closed loop against the Simulink runs, stage by stage.

Artifact-free conditions (no randomness): full closed loop, compare the NRO phase trajectory and
the pulse onsets with the step-1 Simulink runs. Artifact conditions (step-3 runs that kept kalBP,
kal, artifact): recover the template column of every pulse from the logged artifact, then (a) each
stage open loop on Simulink's own inputs, (b) the full closed loop with the same columns.
Usage: python -I validate_replica.py <work dir> <out json> [tag ...]
"""
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import scipy.io as sio

sys.path.insert(0, str(Path(__file__).resolve().parent))
import replica as rp  # noqa: E402

W = Path(sys.argv[1])
SM = W / 'pldbs_run' / 'SimulnkModel'
MODEL = {'port_250p_noart': 'Estimationdataset1_fs250_predict_noart', 'port_250n_noart': 'Estimationdataset1_fs250_nearest_noart',
         'port_250p': 'Estimationdataset1_fs250_predict', 'port_250n': 'Estimationdataset1_fs250_nearest',
         'port_4096n_noart': 'Estimationdataset1_fs4096_nearest_noart', 'port_4096n': 'Estimationdataset1_fs4096_nearest'}
TRIG = {'250p': 'predict', '250n': 'nearest', '4096n': 'nearest'}


def model_input(fs):
    f = SM / ('dataset1.mat' if fs == 4096 else 'dataset1_fs250_causal.mat')
    d = sio.loadmat(f)['rawNot']
    x = d[:, 1].astype(float)
    # sample n (0-based) runs at n/fs and reads the row with time n/fs = row n (1-based) -> x[n-1];
    # n = 0 is before the first row: From Workspace extrapolates linearly
    return np.concatenate([[2 * x[0] - x[1]], x])


def base_tag(tag):
    t = tag.replace('s3_', '').replace('lo_', '')
    return t.split('_w')[0] if '_w' in t else t


def recover_columns(R, T):
    """template column of every pulse, from the logged artifact (rows 2..L-1 on samples on+1..)"""
    art = np.asarray(R['artifact'], float).ravel()
    on = np.atleast_1d(R['onAll']).astype(int) - 1          # 0-based flag samples
    L = T.shape[0]
    cols = []
    for i, n in enumerate(on):
        nxt = on[i + 1] if i + 1 < len(on) else len(art)
        m = min(L - 2, nxt - n - 1)
        seg = art[n + 1:n + 1 + m]
        if m <= 0:
            cols.append(0)
            continue
        err = np.abs(T[1:1 + m, :] - seg[:, None]).max(axis=0)
        cols.append(int(np.argmin(err)))
        assert err.min() < 1e-6 * max(1.0, np.abs(T).max()), f'pulse {i}: artifact matches no template ({err.min()})'
    return cols


def main():
    out_json = Path(sys.argv[2])
    tags = sys.argv[3:] or ['port_250p_noart', 'port_250n_noart']
    report = {}
    for tag in tags:
        btag = base_tag(tag)
        lo = tag.startswith('lo_')
        runs_dir = W / ('runs_s3' if tag.startswith('s3_') else 'runs_lo' if lo else 'runs') / tag
        I = np.atleast_1d(sio.loadmat(runs_dir / 'index.mat', squeeze_me=True, struct_as_record=False)['idx'])
        P = rp.read_model_params(SM / (MODEL[btag] + ('_lo4' if lo else '') + '.slx'))
        if lo:      # low-order bandpass (step 4): the SOS build_lo4 put in the model's MATLAB Function blocks
            it = [i for i in np.atleast_1d(sio.loadmat(W / 'lo4_info.mat', squeeze_me=True, struct_as_record=False)['info'])
                  if i.base == btag][0]
            lo_sos, lo_g = np.atleast_2d(it.sos), float(it.g)
        rows = []
        for r in I:
            if r.kind != 'phase' or int(r.method) != 2:
                continue
            R = sio.loadmat(r.file, squeeze_me=True)
            fs = int(R['fs'])
            x = model_input(fs)[:int(R['N'])]
            assert np.max(np.abs(x[:20] - np.asarray(R['clean_head'], float))) < 1e-9, 'input alignment differs'
            width = math.floor(float(R['width_ms']) * 10 ** -3 * fs)
            trig = next(v for k, v in TRIG.items() if k in btag)
            bpf = (lambda: rp.DF2TCascade(lo_sos, lo_g)) if lo else (lambda: rp.DF2Cascade(P['a2'], P['a3'], P['s']))
            has_art = 'artifact' in R and 'noart' not in btag
            gen, mode = None, 'off'
            if has_art:
                cols = recover_columns(R, P['templates'])
                gen, mode = rp.ModelGenerator(P['templates'], cols), 'model'
            t0 = time.time()
            res = rp.run_closed_loop(x, fs, bpf, P['kal_A'], width, float(R['target']), trigger=trig, gen=gen, gen_mode=mode)
            el = time.time() - t0
            on_sim = np.atleast_1d(R['onAll']).astype(int) - 1
            on_rep = res['flags']
            same = len(on_sim) == len(on_rep) and np.array_equal(on_sim, on_rep)
            first_diff = None
            if not same:
                k = min(len(on_sim), len(on_rep))
                d = np.nonzero(on_sim[:k] != on_rep[:k])[0]
                first_diff = int(d[0]) if len(d) else k
            ph = np.asarray(R['phase'], float)
            dph = np.abs(np.angle(np.exp(1j * (res['phase'] - ph))))
            row = dict(tgt_paper=float(r.tgt_paper), n_sim=len(on_sim), n_rep=len(on_rep), identical_pulses=bool(same),
                       first_differing_pulse=first_diff, max_phase_diff_rad=float(dph.max()),
                       median_phase_diff_rad=float(np.median(dph)), seconds=round(el, 1))
            if 'kalBP' in R:
                row['max_kalBP_rel'] = float(np.max(np.abs(res['kalBP'] - R['kalBP'])) / np.max(np.abs(R['kalBP'])))
                row['max_kal_rel'] = float(np.max(np.abs(res['kal'] - R['kal'])) / np.max(np.abs(R['kal'])))
                row['max_art_abs'] = float(np.max(np.abs(res['art'] - R['artifact'])))
            if 'ampNRO' in R:
                row['max_amp_rel'] = float(np.max(np.abs(res['amp'] - R['ampNRO'])) / np.max(np.abs(R['ampNRO'])))
            rows.append(row)
            print(tag, row, flush=True)
        report[tag] = rows
    out_json.write_text(json.dumps(report, indent=1))


if __name__ == '__main__':
    main()
