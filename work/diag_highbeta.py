"""Diagnostic for step 5, high beta (E4): every device, 4096 Hz included, loses accuracy as dataset1 is
time-scaled from 22.5 to 25 and 30 Hz, although every model time constant is scaled with it. The one
piece that is not scaled is the Kalman blanking window after each pulse (12 ms without the artifact).
Check: the same no-artifact runs with no blanking at all (window of 1 sample = nothing blanked).
Same protocol as step5_variants.run_config (first-half offset, second half scored).
Usage: python -I -X utf8 diag_highbeta.py <work dir> <results dir>
"""
import sys
import time
from pathlib import Path

import pandas as pd

sys.argv = sys.argv[:3]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import step5_variants as v  # noqa: E402

FS0 = v.FS0
out = []
cfgs = []
for scn in ('dataset1', 'scaled25', 'scaled30'):
    # 250 Hz sample-locked device, no artifact: 4 ms -> floor(4e-3 * 250) = 1 sample = no blanking
    cfgs.append(dict(v.base(scenario=scn, fs=250, trigger='predict', fe='percept', art='off', width_ms=4), label='sync250_noblank'))
for scn in ('dataset1', 'scaled30'):
    # 4096 Hz design, no artifact: 0.3 ms -> floor(0.3e-3 * 4096) = 1 sample = no blanking
    cfgs.append(dict(v.base(scenario=scn, fs=FS0, trigger='nearest', fe='none', art='off', width_ms=0.3), label='ref4096_noblank'))
for i, cfg in enumerate(cfgs):
    t1 = time.time()
    row = v.run_config(cfg, seed0=88000 + 1000 * i)
    out.append(row)
    print(f"{row['label']} {row['scenario']}: fpk {row['fpk']:.1f}, width {row['width_ms']} ms, b1 {row['offset_first_half']:+.1f}, "
          f"test {row['all_signed']:+.1f}/{row['all_sd']:.1f} w45 {row['all_acc45']:.1f}% | oracle {row['oracle_acc45']:.1f}% | "
          f"{row['pulses_per_s']:.1f}/s ({time.time() - t1:.0f} s)", flush=True)
    pd.DataFrame(out).to_csv(v.OUT / 'diag_highbeta_noblank.csv', index=False)
print('done')
