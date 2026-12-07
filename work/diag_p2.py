"""Diagnostic for step 5, second patient: on ds004998 the 250 Hz devices beat Elliot's 4096 Hz design
(pilot band, no artifact: 59% vs 43% within +/-45), although on dataset1 they tie (65% vs 65%).

Hypothesis: Elliot's 4096 Hz design has no front-end low-pass. Its Kalman bridges each blanking window
(12 ms after every pulse) with an AR(2) seeded by the last raw samples, so broadband content up to
1 kHz sets the bridged oscillation. dataset1 has little power above 100 Hz; the second patient's
recording has much more. The 250 Hz devices see the signal through the Percept-style 100 Hz low-pass.

Checks (same protocol as step5_variants.run_config, second half scored, first-half offset):
  1. power above 100 Hz relative to the beta band, dataset1 vs the second patient (amplitude-matched)
  2. 4096 Hz nearest, no artifact, with the Percept-style 100 Hz front end
  3. 4096 Hz nearest, no artifact, no blanking (window of 1 sample = nothing blanked)
Usage: python -I -X utf8 diag_p2.py <work dir> <results dir>
"""
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.signal as sg

sys.argv = sys.argv[:3]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import step5_variants as v  # noqa: E402

FS0 = v.FS0
out = []


def hf_ratio(x, fpk, t0, t1):
    seg = x[int(t0 * FS0) - 1:int(t1 * FS0)]
    f, P = sg.welch(seg - seg.mean(), fs=FS0, nperseg=2 * FS0)
    df = f[1] - f[0]
    beta = P[(f >= fpk - 2.5) & (f <= fpk + 2.5)].sum() * df
    hf = P[(f >= 100) & (f <= 1000)].sum() * df
    return beta, hf, hf / beta


for name in ('dataset1', 'patient2_16', 'patient2', 'patient2L'):
    sc = v.scenario(name)
    beta, hf, r = hf_ratio(sc['x'], sc['fpk'], 2, sc['split'])
    print(f'{name}: first half, beta-band power {beta:.3g}, 100-1000 Hz power {hf:.3g}, ratio {r:.3f}', flush=True)
    out.append(dict(check='hf_power', scenario=name, beta_power=beta, hf_power=hf, hf_over_beta=r))

cfgs = [
    ('4096 Hz nearest, Percept-style front end', dict(v.base(scenario='patient2_16', fs=FS0, trigger='nearest', fe='percept', art='off'), label='ref4096_percept')),
    ('4096 Hz nearest, no blanking', dict(v.base(scenario='patient2_16', fs=FS0, trigger='nearest', fe='none', art='off', width_ms=0.3), label='ref4096_noblank')),
    ('4096 Hz nearest, Percept-style front end (R1-2 22 Hz band)', dict(v.base(scenario='patient2', fs=FS0, trigger='nearest', fe='percept', art='off'), label='ref4096_percept')),
]
for i, (desc, cfg) in enumerate(cfgs):
    t1 = time.time()
    row = v.run_config(cfg, seed0=77000 + 1000 * i)
    row['check'] = desc
    out.append(row)
    print(f"{desc} [{row['scenario']}]: width {row['width_ms']} ms, b1 {row['offset_first_half']:+.1f}, test "
          f"{row['all_signed']:+.1f}/{row['all_sd']:.1f} w45 {row['all_acc45']:.1f}% | oracle {row['oracle_acc45']:.1f}% | "
          f"{row['pulses_per_s']:.1f}/s ({time.time() - t1:.0f} s)", flush=True)
    pd.DataFrame(out).to_csv(v.OUT / 'diag_patient2_4096.csv', index=False)
print('done')
