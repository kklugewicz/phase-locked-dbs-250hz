"""Next step 3, hemisphere choice (first half only).

For every patient's LFP rest stretch (cohort_fetch.py) and every bipolar pair: resample 2000 -> 4096 Hz (as for
patient 2), session = 2 s .. T_end = whole seconds of the stretch minus 1, split in halves at (2 + T_end) / 2.
On the FIRST half only: the pilot's 1/f-corrected beta peak (step5_variants.beta_peak_ap: Welch 2 s, straight
line through log PSD over 3-45 Hz outside 12-32 Hz, peak = largest PSD / aperiodic ratio in 12-32 Hz).
Per hemisphere the pair with the largest first-half peak ratio is used. A hemisphere has a beta peak if that
ratio is at least 1.5 and the peak is not on the band edge (12 or 32 Hz). Nothing from the second half is read.
Writes results/next/step3/cohort_hemis.json.
Usage: python -I next_step3_prep.py <lfp dir>
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import scipy.signal as sg

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nextlib as NL  # noqa: E402

S = NL.S
FS0 = S.FS0
RATIO_MIN = 1.5
OUT = NL.RES / 'next' / 'step3'
OUT.mkdir(parents=True, exist_ok=True)


def session(n4096):
    T_end = math.floor(n4096 / FS0) - 1
    return float(T_end), (2.0 + T_end) / 2.0


def peak_ap(x, t0, t1):
    """S.beta_peak_ap, also returning the peak's PSD / aperiodic ratio"""
    seg = x[int(t0 * FS0) - 1:int(t1 * FS0)]
    f, P = sg.welch(seg - seg.mean(), fs=FS0, nperseg=2 * FS0)
    m = (f >= 3) & (f <= 45) & ~((f >= 12) & (f <= 32))
    p = np.polyfit(np.log10(f[m]), np.log10(P[m]), 1)
    b = (f >= 12) & (f <= 32)
    r = P[b] / 10 ** np.polyval(p, np.log10(f[b]))
    k = int(np.argmax(r))
    return float(f[b][k]), float(r[k])


def load_pair(npz, pair):
    z = np.load(npz)
    xr = z[pair].astype(float)
    assert float(z['fs']) == 2000.0
    return sg.resample_poly(xr - xr.mean(), 256, 125)


if __name__ == '__main__':
    LFP = Path(sys.argv[1])
    hemis = []
    for npz in sorted(LFP.glob('sub-*.npz')):
        z = np.load(npz)
        meta = json.loads(str(z['meta']))
        for side in ('R', 'L'):
            pairs = [p for p in meta['pairs'] if p.startswith(side)]
            cand = []
            for pair in pairs:
                x = load_pair(npz, pair)
                T_end, split = session(len(x))
                f1, r1 = peak_ap(x, 2, split)
                assert f1 == S.beta_peak_ap(x[:int(split * FS0)], 2, split)        # same recipe as patient 2
                cand.append(dict(pair=pair, f1=f1, ratio1=r1))
            if not cand:
                hemis.append(dict(sub=meta['sub'], hemi=side, included=False, reason='no usable pair'))
                continue
            best = max(cand, key=lambda c: c['ratio1'])
            ok = best['ratio1'] >= RATIO_MIN and 12.0 < best['f1'] < 32.0
            reason = 'beta peak' if ok else ('peak on the band edge' if best['ratio1'] >= RATIO_MIN else f"first-half ratio {best['ratio1']:.2f} < {RATIO_MIN}")
            hemis.append(dict(sub=meta['sub'], hemi=side, npz=str(npz), pair=best['pair'], f1=best['f1'], ratio1=best['ratio1'],
                              T_end=T_end, split=split, stretch_s=meta['stretch'][1] - meta['stretch'][0], task=meta['task'],
                              included=bool(ok), reason=reason, candidates=cand))
            print(f"{meta['sub']} {side}: {best['pair']} first-half peak {best['f1']:.1f} Hz ratio {best['ratio1']:.2f} "
                  f"(T_end {T_end:.0f} s, split {split:.1f} s) -> {'IN' if ok else 'out'} ({reason}); others "
                  + ', '.join(f"{c['pair']} {c['f1']:.1f} Hz {c['ratio1']:.2f}" for c in cand if c is not best), flush=True)
    inc = [h for h in hemis if h['included']]
    for i, h in enumerate(inc):
        h['index'] = i
        h['id'] = f"{h['sub']}_{h['hemi']}"
    (OUT / 'cohort_hemis.json').write_text(json.dumps(dict(ratio_min=RATIO_MIN, hemis=hemis), indent=1))
    print(f'{len(inc)} of {len(hemis)} hemispheres with a first-half beta peak, from {len({h["sub"] for h in inc})} patients')
