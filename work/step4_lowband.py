"""Step 4: Elliot's model with the low-order bandpass (pilot-style 4th-order Chebyshev, fc +/- 2.5 Hz,
fc = first-half beta peak) in place of the 5-biquad cheby10 18-24 Hz, scored against the SAME
zero-phase truth as steps 1-3.

Per condition (NRO, 8 targets pooled, pulses after 2 s):
  raw        : signed bias / SD / accuracy over the second half (t >= 31 s), no correction
  calibrated : one offset = circular mean of the FIRST-half errors (t < 31 s), applied to the second half
  oracle gate: + only pulses whose truth envelope exceeds the first-half 75th percentile (pilot's gate)
  causal gate: + only pulses whose causal NRO amplitude at the decision sample exceeds the 75th
               percentile of that run's own NRO amplitude over 2-31 s
  closed loop: the model re-run aiming at (target - first-half offset), second half scored
               (only if results/step4/cal_lo_rescored exists)
Predicted bandpass term (formula, no pulse data): spectrum-weighted cross-response of the zero-phase
truth filter and the low-order filter, as in step 3.
Usage: python -I step4_lowband.py <work dir> <results dir>
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.io as sio
import scipy.signal as sg
from scipy.special import hyp2f1

T_SPLIT = 31.0
FS0 = 4096
LABEL = {'port_4096n': '4096 Hz, nearest', 'port_4096n_noart': '4096 Hz, nearest, no artifact',
         'port_250n': '250 Hz, nearest', 'port_250n_noart': '250 Hz, nearest, no artifact',
         'port_250p': '250 Hz, predict', 'port_250p_noart': '250 Hz, predict, no artifact'}


def wrapd(x):
    return (np.asarray(x, float) + 180.0) % 360.0 - 180.0


def cmean(e):
    z = np.mean(np.exp(1j * np.radians(np.asarray(e, float))))
    return float(np.degrees(np.angle(z))), float(abs(z))


def stats(e):
    e = np.asarray(e, float)
    if len(e) < 5:
        return dict(n=len(e), signed=np.nan, sd=np.nan, acc30=np.nan, acc45=np.nan, acc90=np.nan)
    b, R = cmean(e)
    a = np.abs(e)
    return dict(n=len(e), signed=b, sd=float(np.degrees(np.sqrt(-2 * np.log(R)))),
                acc30=float(np.mean(a < 30) * 100), acc45=float(np.mean(a < 45) * 100), acc90=float(np.mean(a < 90) * 100))


def causal_thr(runs_dir, tag):
    I = np.atleast_1d(sio.loadmat(runs_dir / tag / 'index.mat', squeeze_me=True, struct_as_record=False)['idx'])
    thr = {}
    for r in I:
        R = sio.loadmat(r.file, squeeze_me=True, variable_names=['ampNRO', 'fs'])
        fs = int(R['fs'])
        amp = np.asarray(R['ampNRO'], float)
        thr[round(float(r.tgt_paper), 4)] = float(np.percentile(amp[2 * fs:int(T_SPLIT * fs)], 75))
    return thr


def score(P, runs_dir, gate, closed=False, offsets=None):
    rows = []
    for tag, G in P.groupby('tag', sort=False):
        base = tag.replace('cal_', '').replace('lo_', '')
        cal, test = G[G.t_s < T_SPLIT], G[G.t_s >= T_SPLIT]
        assert len(test) and test.t_s.min() >= T_SPLIT
        if closed:
            b1 = 0.0                                     # already aimed with the first-half offset
            assert np.allclose(G.offset_deg, offsets[base], atol=1e-3), tag
        else:
            assert cal.t_s.max() < T_SPLIT
            b1, _ = cmean(cal.e_zp_deg)
        thr = causal_thr(runs_dir, tag)
        tp = test.tgt_paper_deg.round(4).map(thr)
        assert not tp.isna().any(), 'causal threshold missing for a target'
        d = dict(condition=LABEL[base], tag=tag, offset_first_half=(offsets[base] if closed else b1))
        for name, sub in (('raw', test), ('cal', test), ('oracle_gate_cal', test[test.amp_zp > gate]),
                          ('causal_gate_cal', test[test.amp_nro_at_on_minus1 > tp])):
            e = sub.e_zp_deg if (name == 'raw' and not closed) else wrapd(sub.e_zp_deg - b1)
            if name == 'raw' and closed:
                continue
            s = stats(e)
            for k, v in s.items():
                d[f'{name}_{k}'] = v
        d['pulses_per_s_test'] = len(test) / G.run.nunique() / (60 - T_SPLIT)
        rows.append(d)
    return pd.DataFrame(rows)


def R_from_g(g):
    g = min(abs(g), 1 - 1e-12)
    return np.pi / 4 * g * hyp2f1(0.5, 0.5, 2.0, g * g)


def main():
    work, res = Path(sys.argv[1]), Path(sys.argv[2])
    out = res / 'step4'
    out.mkdir(exist_ok=True)
    refs = sio.loadmat(res / 'step1' / 'refs_info.mat', squeeze_me=True)
    gate = float(refs['thr_first_half'])
    fpk = float(refs['fpk'])
    lo = sio.loadmat(work / 'lo4_info.mat', squeeze_me=True, struct_as_record=False)
    info = np.atleast_1d(lo['info'])
    fc = float(lo['fc'])
    # ---- prediction of the bandpass term (truth filter vs low-order filter), as in step 3 ----
    raw = sio.loadmat(work / 'pldbs_run' / 'SimulnkModel' / 'dataset1.mat')['rawNot'][:, 1].astype(float)
    b, a = sg.butter(2, 2, 'high', fs=FS0)
    x0 = sg.filtfilt(b, a, raw, padlen=3 * (max(len(a), len(b)) - 1))
    f, S = sg.welch(x0[2 * FS0:62 * FS0], fs=FS0, window='hann', nperseg=8 * FS0, noverlap=4 * FS0, detrend=False)
    m = (f > 3) & (f < 100)
    f, S = f[m], S[m]
    bz, az = sg.butter(2, [fpk - 2.5, fpk + 2.5], 'bandpass', fs=FS0)
    Hzp = np.abs(sg.freqz(bz, az, worN=f, fs=FS0)[1]) ** 2
    Haa = sg.sosfreqz(sg.butter(4, 100, fs=FS0, output='sos'), worN=f, fs=FS0)[1]   # build_model causal anti-alias
    pred = []
    for it in info:
        sos = np.atleast_2d(it.sos)
        H = sg.sosfreqz(sos, worN=f, fs=int(it.fs))[1] * float(it.g)
        if int(it.fs) == 250:
            H = H * Haa                                  # the 250 Hz chain = causal anti-alias + filter
        c = np.sum(Hzp * np.conj(H) * S)
        g = c / np.sqrt(np.sum(Hzp ** 2 * S) * np.sum(np.abs(H) ** 2 * S))
        ph = np.unwrap(np.angle(sg.sosfreqz(sos, worN=[fpk - 0.05, fpk + 0.05], fs=int(it.fs))[1]))
        pred.append(dict(model=it.model, fs=int(it.fs), fc=fc, filter_term_pred_mean=float(np.degrees(np.angle(c))),
                         filter_term_pred_sd=float(np.degrees(np.sqrt(-2 * np.log(R_from_g(g))))),
                         group_delay_ms=float(-(ph[1] - ph[0]) / (2 * np.pi * 0.1) * 1000),
                         check_rel_err=float(it.check_rel_err)))
    Pr = pd.DataFrame(pred)
    Pr.to_csv(out / 'step4_bandpass_prediction.csv', index=False)
    print(Pr.round(3).to_string(index=False))
    # ---- measured: open-loop runs, post-hoc calibration ----
    P = pd.read_csv(out / 'lo_rescored' / 'pulses.csv')
    P = P[(P.kind == 'phase') & (P.method == 2)]
    A = score(P, work / 'runs_lo', gate)
    # filter term measured: phi_zp - phi_own (own = Hilbert of the run's own reference filter output,
    # i.e. the low-order filter, plus the anti-alias at 250 Hz); c4096 is the cheby10 chain, not used here
    bp = []
    for tag, G in P.groupby('tag', sort=False):
        mm, R = cmean(wrapd(G.e_zp_deg - G.e_own_deg))
        bp.append(dict(tag=tag, fs=int(G.fs.iloc[0]), filter_term_measured_mean=mm,
                       filter_term_measured_sd=float(np.degrees(np.sqrt(-2 * np.log(R))))))
    print(pd.DataFrame(bp).round(2).to_string(index=False))
    pd.DataFrame(bp).to_csv(out / 'step4_bandpass_measured.csv', index=False)
    A.to_csv(out / 'step4_open_loop.csv', index=False)
    pd.set_option('display.width', 250)
    cols = ['condition', 'offset_first_half', 'raw_signed', 'raw_sd', 'raw_acc45', 'cal_signed', 'cal_sd', 'cal_acc45',
            'cal_acc90', 'oracle_gate_cal_n', 'oracle_gate_cal_acc45', 'causal_gate_cal_n', 'causal_gate_cal_acc45']
    print('=== low-order bandpass, open loop, post-hoc first-half calibration, second half scored')
    print(A[cols].round(1).to_string(index=False))
    # offsets for the closed-loop re-run (keyed by base tag, as run_conds expects)
    off = pd.DataFrame([dict(tag=r.tag.replace('lo_', ''), offset_deg=r.offset_first_half,
                             n_cal=int((P[(P.tag == r.tag)].t_s < T_SPLIT).sum()),
                             t_max_used=float(P[(P.tag == r.tag) & (P.t_s < T_SPLIT)].t_s.max())) for r in A.itertuples()])
    off.to_csv(out / 'closed_loop_offsets_lo.csv', index=False)
    # ---- closed loop ----
    cl = out / 'cal_lo_rescored' / 'pulses.csv'
    if cl.exists():
        Q = pd.read_csv(cl)
        Q = Q[(Q.kind == 'phase') & (Q.method == 2)]
        offs = dict(zip(off.tag, off.offset_deg))
        B = score(Q, work / 'runs_cal_lo', gate, closed=True, offsets=offs)
        B.to_csv(out / 'step4_closed_loop.csv', index=False)
        print('=== low-order bandpass, closed loop aimed with the first-half offset, second half scored')
        print(B[[c for c in cols if not c.startswith('raw')]].round(1).to_string(index=False))


if __name__ == '__main__':
    main()
