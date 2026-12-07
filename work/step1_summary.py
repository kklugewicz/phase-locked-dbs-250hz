"""Step 1 table: every condition scored against the references shared by all rates.

zp    = zero-phase truth from the original 4096 Hz recording (headline)
c4096 = the 4096 Hz causal chain (model bandpass on the clean input), interpolated to each pulse
own   = Elliot's per-rate reference (hilbert of that run's own simout), shown only for comparison
Per condition and estimator: pulses pooled over the 8 targets (circular stats on all pulses),
plus the per-target signed bias mean +/- SD (Elliot's style).
Usage: python -I step1_summary.py <results/step1 dir>
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

LABEL = {
    'ship4096': '4096 Hz, shipped trigger',
    'port_4096n': '4096 Hz, nearest-sample',
    'port_4096n_noart': '4096 Hz, nearest, no artifact',
    'port_250orig': '250 Hz, shipped trigger (+/-0.02 rad)',
    'port_250n': '250 Hz, nearest-sample',
    'port_250n_noart': '250 Hz, nearest, no artifact',
    'port_250p': '250 Hz, predict (1-sample lead)',
    'port_250p_noart': '250 Hz, predict, no artifact',
    'port_250n_ideal': '250 Hz, nearest, "zero-phase" anti-alias',
}
NAMES = {1: 'arHT', 2: 'NRO', 3: 'ZC'}


def stats(e):
    e = np.asarray(e, float)
    z = np.mean(np.exp(1j * np.radians(e)))
    a = np.abs(e)
    return dict(signed=float(np.degrees(np.angle(z))), sd=float(np.degrees(np.sqrt(-2 * np.log(abs(z))))),
                acc30=float(np.mean(a < 30) * 100), acc45=float(np.mean(a < 45) * 100), acc90=float(np.mean(a < 90) * 100))


def main():
    d = Path(sys.argv[1])
    P = pd.read_csv(d / 'pulses.csv')
    R = pd.read_csv(d / 'runs.csv')
    P = P[P.kind == 'phase']
    R = R[R.kind == 'phase']
    rows = []
    for (tag, method), G in P.groupby(['tag', 'method'], sort=False):
        runs = R[(R.tag == tag) & (R.method == method)]
        row = dict(tag=tag, condition=LABEL[tag], method=NAMES[method], n_targets=G.tgt_paper_deg.nunique(),
                   pulses=len(G), rate_Hz=float(runs[runs.ref == 'zp'].rate_Hz.mean()))
        for ref in ('zp', 'c4096', 'own'):
            s = stats(G[f'e_{ref}_deg'])
            for k, v in s.items():
                row[f'{ref}_{k}'] = v
            per = runs[runs.ref == ref].signed_deg
            row[f'{ref}_signed_per_target_mean'] = float(per.mean())
            row[f'{ref}_signed_per_target_sd'] = float(per.std(ddof=1))
        rows.append(row)
    T = pd.DataFrame(rows)
    T.to_csv(d / 'step1_table.csv', index=False)
    pd.set_option('display.width', 250)
    cols = ['condition', 'method', 'pulses', 'rate_Hz', 'zp_signed', 'zp_sd', 'zp_acc45', 'zp_acc90',
            'c4096_signed', 'c4096_sd', 'c4096_acc45', 'own_signed', 'own_sd', 'own_acc45']
    print(T[cols].round(1).to_string(index=False))
    nro = T[T.method == 'NRO']
    with open(d / 'step1_table.md', 'w', encoding='utf-8') as fh:
        fh.write('| Condition | pulses/s | zp signed bias | zp SD | zp within 45 | zp within 90 | c4096 signed bias | c4096 SD | c4096 within 45 | own-ref signed (old) | own-ref SD (old) |\n')
        fh.write('|---|---|---|---|---|---|---|---|---|---|---|\n')
        for _, r in nro.iterrows():
            fh.write(f"| {r.condition} | {r.rate_Hz:.1f} | {r.zp_signed:+.1f} | {r.zp_sd:.1f} | {r.zp_acc45:.1f}% | {r.zp_acc90:.1f}% | "
                     f"{r.c4096_signed:+.1f} | {r.c4096_sd:.1f} | {r.c4096_acc45:.1f}% | {r.own_signed:+.1f} | {r.own_sd:.1f} |\n")
        fh.write('\nAll estimators (pooled over 8 targets):\n\n')
        fh.write('| Condition | Estimator | zp signed | zp SD | zp within 45 | c4096 signed | c4096 SD | c4096 within 45 |\n|---|---|---|---|---|---|---|---|\n')
        for _, r in T.iterrows():
            fh.write(f"| {r.condition} | {r.method} | {r.zp_signed:+.1f} | {r.zp_sd:.1f} | {r.zp_acc45:.1f}% | {r.c4096_signed:+.1f} | {r.c4096_sd:.1f} | {r.c4096_acc45:.1f}% |\n")
    print('wrote', d / 'step1_table.md')


if __name__ == '__main__':
    main()
