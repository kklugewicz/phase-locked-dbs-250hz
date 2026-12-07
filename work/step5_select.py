"""Step 5: choose the 250 Hz configurations carried into the gating / high-beta / second-patient runs.

Selection uses ONLY first-half data: the circular SD of the first-half errors (pass A, before any
re-aiming; SD does not depend on the offset). The second half (the reported test numbers) plays no part.
Two timing classes, because they need different blanking windows and the device's real behaviour is
not known:
  sync  : the pulse lands exactly on the sample after the decision (stimulator clocked with the ADC)
  async : sub-sample pulse times (scheduled at the predicted crossing, or a random offset within the
          sample period: stimulator not locked to the ADC)
Only every-cycle stimulation (k = 1) is eligible, so pulse rates stay comparable with Elliot's runs.
Candidates: E2 (12 and 28 ms windows) plus E2b (16 and 20 ms), all first-half SD at k = 1.
The first selection (E2 only) is kept in best_250_v1.json.
Usage: python -I step5_select.py <results dir>
"""
import json
import sys
from pathlib import Path

import pandas as pd

res = Path(sys.argv[1])
D = pd.read_csv(res / 'step5' / 'E2_artifact.csv')
if (res / 'step5' / 'E2b_window.csv').exists():          # 16 and 20 ms windows (added after E2)
    D = pd.concat([D, pd.read_csv(res / 'step5' / 'E2b_window.csv')], ignore_index=True)
D['timing'] = ['sync' if (t == 'predict' and o == 'flag') else 'async' for t, o in zip(D.trigger, D.offset)]
out = {'criterion': 'lowest first-half circular SD (pass A, 2-31 s), k = 1, within each timing class; '
                    'no second-half data used'}
for cls in ('sync', 'async'):
    C = D[(D.timing == cls) & (D.k == 1)].sort_values('firsthalf_sd')
    b = C.iloc[0]
    out[cls] = dict(trigger=b.trigger, fe=b.fe, offset=b.offset, k=int(b.k), width_ms=float(b.width_ms))
    print(cls, out[cls], f'first-half SD {b.firsthalf_sd:.1f} (next: {C.iloc[1].firsthalf_sd:.1f}, '
                         f'{C.iloc[1].trigger}/{C.iloc[1].fe}/{C.iloc[1].offset}/{C.iloc[1].width_ms:g} ms)')
(res / 'step5' / 'best_250.json').write_text(json.dumps(out, indent=1))
