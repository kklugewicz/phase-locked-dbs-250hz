"""Next step 4, follow-up: where the trigger term's excess over dphi / sqrt(12) comes from (sync250, no artifact, gate none,
second half, 8 targets aimed directly at the target; the term's spread does not depend on the aim).

trigger = ph[n+1] - aim
        = (ph[n] + dphi_n - aim)        window: the firing rule bounds it by +/- dphi_n / 2
        + (ph[n+1] - ph[n] - dphi_n)    step change: the phase step one sample later minus the one the device used
dphi_n  = ph[n] - ph[n-1], the device's own step (with its fallback to 2 pi f0 / fs when the step is <= 0 or > 90 deg).
Usage: python -I next_step4_trigger_check.py
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nextlib as NL  # noqa: E402
import next_step3 as N3  # noqa: E402
import next_step3_prep as P  # noqa: E402
import next_step4 as N4  # noqa: E402

S = NL.S
OUT = NL.RES / 'next' / 'step4' / 'extra'


def wr(x):
    return (x + np.pi) % (2 * np.pi) - np.pi


def decomp(sc, cfg, seed):
    fs = cfg['fs']
    f0 = 22.0 * sc['c']
    T_, W_, D_, DP = [], [], [], []
    nfb = 0
    for i, T in enumerate(np.radians(np.arange(0, 360, 45))):
        _, _, res = NL.run_one(sc, NL.prep(dict(cfg)), T, T, None, seed + 200 + i, 'fast', keep=True)
        tp, flg, ph = res['tp'], res['flags'], res['phase']
        m = (tp >= sc['split'] * fs) & (tp <= sc['T_end'] * fs)
        n = flg[m] - 1
        dp = wr(ph[n] - ph[n - 1])
        fb = (dp <= 0) | (dp > math.pi / 2)
        nfb += int(fb.sum())
        dp = np.where(fb, 2 * math.pi * f0 / fs, dp)
        win = wr(ph[n] + dp - T)
        assert np.all(np.abs(win) <= dp / 2 + 1e-9)
        T_.append(np.degrees(wr(ph[n + 1] - T)))
        W_.append(np.degrees(win))
        D_.append(np.degrees(wr(ph[n + 1] - ph[n] - dp)))
        DP.append(np.degrees(dp))
    T_, W_, D_, DP = (np.concatenate(v) for v in (T_, W_, D_, DP))
    assert np.allclose(S.wrapd(W_ + D_ - T_), 0, atol=1e-9)
    nom = 360.0 * sc['fc'] / fs
    return dict(n=len(T_), trigger_sd=N4.cstat(T_)[1], window_sd=N4.cstat(W_)[1], step_change_sd=N4.cstat(D_)[1],
                window_pred_sd=nom / math.sqrt(12), step_used_mean=float(DP.mean()), step_used_sd=float(DP.std()), step_nominal=nom,
                fallback_frac=nfb / len(T_), corr_window_step=float(np.corrcoef(W_, D_)[0, 1]))


if __name__ == '__main__':
    H = [h for h in json.loads((N4.R3 / 'cohort_hemis.json').read_text())['hemis'] if h['included']]
    B = pd.read_csv(NL.RES / 'next' / 'step4' / 'step4_budget_all.csv')
    TX = pd.read_csv(OUT / 'terms_extra.csv').set_index('item')
    recs = []
    for h in H:
        x = P.load_pair(h['npz'], h['pair'])
        sc = N3.build(h['id'], x, h['T_end'], h['split'])
        seed = 900000 + 10000 * h['index'] + 1000 * 1          # step 3's seed for sync250
        d = decomp(sc, N3.cfg_for(sc, 'sync250', 'off', None, None), seed)
        d.update(item=h['id'], fc=sc['fc'], trigger_sd_budget=float(TX.loc[h['id'], 'trigger_sd|sync250__off']))
        recs.append(d)
        print(h['id'], {k: round(v, 2) for k, v in d.items() if isinstance(v, float)}, flush=True)
    D = pd.DataFrame(recs)
    D.to_csv(OUT / 'trigger_decomp.csv', index=False)
    for name, g in (('all', D), ('fc<=16', D[D.fc <= 16]), ('fc>=25', D[D.fc >= 25])):
        print(name, len(g), 'trigger', round(g.trigger_sd.mean(), 2), '(budget run', round(g.trigger_sd_budget.mean(), 2), ') window',
              round(g.window_sd.mean(), 2), 'pred', round(g.window_pred_sd.mean(), 2), 'step change', round(g.step_change_sd.mean(), 2),
              'step used', round(g.step_used_mean.mean(), 2), '+/-', round(g.step_used_sd.mean(), 2), 'nominal', round(g.step_nominal.mean(), 2),
              'fallback', round(g.fallback_frac.mean(), 4), 'corr', round(g.corr_window_step.mean(), 2))
    print('r(step_change_sd, trigger_sd)', round(float(np.corrcoef(D.step_change_sd, D.trigger_sd)[0, 1]), 3))
