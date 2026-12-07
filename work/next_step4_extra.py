"""Next step 4, follow-ups on two terms that missed their predictions and on the time-scaled copies.

part E, copies : dataset1 and its time-scaled copies built ONE way: copy c = 1, 25/22.5, 30/22.5 (c = 1 is dataset1
                 itself), the session scaled with the copy (split 31/c, end 60/c s, so each half holds the same
                 original samples), truth and device on the copy's first-half peak (expected 22.5 c), both bands
                 2.5 c, generic lo4 at both rates. Only what does not scale is left: the sample rates, the front end
                 (1 Hz HP, 100 Hz LP), the artifact's duration. Protocol as step 3 (3 devices, artifact off / on with
                 the first-half subtraction window, gate none) + the step-4 budget.
part F, terms  : (1) the 250 Hz bandpass term with aliasing: prediction redone with the whole 4096 Hz spectrum folded
                 at 250 Hz through the front end (first half only); (2) the trigger term quant + delay (phase of the
                 estimate at the pulse sample minus the aim), predicted SD dphi / sqrt(12), mean 0.
Usage: python -I next_step4_extra.py
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.io as sio
import scipy.signal as sg

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nextlib as NL  # noqa: E402
import next_step3 as N3  # noqa: E402
import next_step3_prep as P  # noqa: E402
import next_step4 as N4  # noqa: E402

S = NL.S
FS0 = S.FS0
OUT = NL.RES / 'next' / 'step4' / 'extra'
OUT.mkdir(parents=True, exist_ok=True)


def copy_scenario(c, up, down):
    x1 = sio.loadmat(S.SM / 'dataset1.mat')['rawNot'][:, 1].astype(float)
    x = x1 if c == 1.0 else sg.resample_poly(x1, up, down)
    T_end, split = 60.0 / c, 31.0 / c
    assert len(x) / FS0 > T_end
    fc = S.beta_peak(x[:int(split * FS0)], 2, split, 13 * c, 30 * c)
    a_zp = S.truth(x, fc, 2.5 * c)
    gate = float(np.percentile(np.abs(a_zp[2 * FS0 - 1:int(split * FS0)]), 75))
    return dict(name=f'copy{22.5 * c:.1f}', x=x, c=c, T_end=T_end, split=split, fpk=fc, hb=2.5 * c, fc=fc, hb_dev=2.5 * c,
                a_zp=a_zp, gate=gate, inputs={})


def part_e():
    rows, buds = [], []
    for m, (c, up, down) in enumerate(((1.0, 1, 1), (25.0 / 22.5, 9, 10), (30.0 / 22.5, 3, 4))):
        sc = copy_scenario(c, up, down)
        print(sc['name'], 'first-half peak', sc['fc'], 'expected', 22.5 * c, 'split', sc['split'], 'end', sc['T_end'], flush=True)
        for di, dev in enumerate(N3.DEV):
            seed = 990000 + 10000 * m + 1000 * di
            grp = []
            for art, hn in [('off', None)] + [('cont', k) for k in N3.CANDS]:
                row = NL.run_config(N3.cfg_for(sc, dev, art, None, hn), seed, 'fast', sc=sc)
                row.update(copy=sc['name'], c=c, seed0=seed, split=sc['split'], T_end=sc['T_end'])
                rows.append(row)
                if art == 'cont':
                    grp.append(len(rows) - 1)
            best = min(grp, key=lambda i: rows[i]['firsthalf_sd'])
            for i in grp:
                rows[i]['chosen'] = i == best
            rows[grp[0] - 1]['chosen'] = True
            print(sc['name'], dev, ', '.join(f"{rows[i]['handling']} {rows[i]['all_acc45']:.1f}" for i in [grp[0] - 1] + grp), flush=True)
            if dev in ('ref4096', 'sync250'):
                pred = N4.predictions(sc)
                for art in ('off', 'cont'):
                    hn = rows[best]['handling'] if art == 'cont' else None
                    cfg = N3.cfg_for(sc, dev, art, None, hn)
                    r_, P_, _ = N4.budget(sc, dev, cfg, seed)
                    fs = cfg['fs']
                    b = dict(copy=sc['name'], c=c, fc=sc['fc'], dev=dev, art=art, handling=cfg['handling'], acc45=r_['all_acc45'])
                    P_['trigger'] = S.wrapd(P_.quant + P_.delay)
                    for t in ('quant', 'delay', 'trigger', 'NRO', 'art_blank', 'FE', 'BP250', 'bandpass', 'total'):
                        b[f'{t}_mean'], b[f'{t}_sd'] = N4.cstat(P_[t])
                    b['quant_pred_sd'] = pred[f'quant_{fs}'][1]
                    b['bandpass_pred_sd'] = pred['bandpass'][1]
                    b['FE_pred_sd'] = pred['FE'][1]
                    buds.append(b)
    pd.DataFrame(rows).to_csv(OUT / 'copies_rows.csv', index=False)
    pd.DataFrame(buds).to_csv(OUT / 'copies_budget.csv', index=False)


def alias_prediction(sc):
    """BP250 prediction with the 250 Hz sampling folding the whole first-half spectrum (through the front end)"""
    b, a = sg.butter(2, 2 / (FS0 / 2), 'high')
    x0 = S.mfiltfilt(b, a, sc['x'])
    seg = x0[2 * FS0:int(sc['split'] * FS0)]
    f, Sx = sg.welch(seg, fs=FS0, window='hann', nperseg=8 * FS0, noverlap=4 * FS0, detrend=False)
    df = f[1] - f[0]
    s4, g4 = N4.bp_sos(sc, FS0)
    s2, g2 = N4.bp_sos(sc, 250)
    m = (f > 3) & (f < 100)
    fm = f[m]
    H4 = g4 * sg.sosfreqz(s4, worN=fm, fs=FS0)[1]
    H2 = g2 * sg.sosfreqz(s2, worN=fm, fs=250)[1]
    Hfe = N4.fe_response(fm)
    S_in = Sx[m]
    # aliased power at each in-band frequency: content at 250 k +/- f (k >= 1), through the front end
    Sal = np.zeros_like(fm)
    for k in range(1, 9):
        for sgn in (-1, 1):
            fa = 250 * k + sgn * fm
            ok = (fa > 0) & (fa < FS0 / 2 - df)
            Sal[ok] += np.interp(fa[ok], f, Sx) * np.abs(N4.fe_response(fa[ok])) ** 2
    A = H4 * Hfe
    Bh = H2 * Hfe
    c = np.sum(A * np.conj(Bh) * S_in)
    g_noalias = c / np.sqrt(np.sum(np.abs(A) ** 2 * S_in) * np.sum(np.abs(Bh) ** 2 * S_in))
    g_alias = c / np.sqrt(np.sum(np.abs(A) ** 2 * S_in) * np.sum(np.abs(H2) ** 2 * (np.abs(Hfe) ** 2 * S_in + Sal)))
    inband = np.sum(np.abs(H2) ** 2 * np.abs(Hfe) ** 2 * S_in)
    return dict(pred_sd_noalias=N4.sd_from_g(g_noalias), pred_sd_alias=N4.sd_from_g(g_alias),
                aliased_over_inband=float(np.sum(np.abs(H2) ** 2 * Sal) / inband))


def part_f():
    H = [h for h in json.loads((N4.R3 / 'cohort_hemis.json').read_text())['hemis'] if h['included']]
    B = pd.read_csv(NL.RES / 'next' / 'step4' / 'step4_budget_all.csv')
    recs = []
    for h in H:
        x = P.load_pair(h['npz'], h['pair'])
        sc = N3.build(h['id'], x, h['T_end'], h['split'])
        ap = alias_prediction(sc)
        z = np.load(N4.IOUT / f"{h['id']}_terms.npz")
        rec = dict(item=h['id'], fc=sc['fc'], **ap)
        for key in ('sync250__off', 'sync250__cont', 'ref4096__off'):
            d = pd.DataFrame(z[key])
            m_, s_ = N4.cstat(S.wrapd(d.quant + d.delay))
            rec[f'trigger_mean|{key}'], rec[f'trigger_sd|{key}'] = m_, s_
        b = B[(B.item == h['id']) & (B.dev == 'sync250') & (B.art == 'off')].iloc[0]
        rec.update(BP250_sd=float(b.BP250_sd), BP250_pred_sd_step4=float(b.BP250_pred_sd), quant_sd=float(b.quant_sd), delay_sd=float(b.delay_sd),
                   trigger_pred_sd=360.0 * sc['fc'] / 250 / math.sqrt(12))
        recs.append(rec)
        print(h['id'], {k: round(v, 3) if isinstance(v, float) else v for k, v in rec.items() if k != 'item'}, flush=True)
    d = pd.DataFrame(recs)
    d.to_csv(OUT / 'terms_extra.csv', index=False)
    # the same prediction on dataset1 for comparison
    print('dataset1', alias_prediction(S.scenario('dataset1')))


if __name__ == '__main__':
    part_f()
    part_e()
    print('extra done', flush=True)
