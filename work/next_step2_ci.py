"""Next step 2, confidence intervals: re-run the rows the step-2 tables rest on (each device's handling with
the lowest FIRST-half SD, and each device's no-artifact run with nothing bridged), with their recorded
seeds and configurations, check that every re-run reproduces its step2_rows_<scenario>.csv row exactly,
and keep the scored second-half pulses for a block bootstrap (4 s blocks, 2000 draws, the same draws for
every run of a scenario, so 250-4096 differences are paired in time).
Usage: python -I next_step2_ci.py <scenario>
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nextlib as NL  # noqa: E402

S = NL.S
R = NL.RES / 'next' / 'step2'
SCN = sys.argv[1]
d = pd.read_csv(R / f'step2_rows_{SCN}.csv')
sc = S.scenario(SCN)
DEV = ['ref4096', 'sync250', 'sched250']
RES_KEYS = ['all_acc45', 'all_sd', 'all_signed', 'firsthalf_sd', 'offset_first_half', 'pulses_per_s', 'oracle_acc45']

picked = []
for fe in ('percept', 'percept_hp'):
    for dev in DEV:
        g = d[(d.fe == fe) & (d.label == dev)]
        picked.append(g[g.handling == 'noart_w0'].iloc[0])
        picked.append(g[g.handling == 'noart_w12'].iloc[0])
        for tmpl in NL.TEMPLATES:
            gg = g[(g.tmpl == tmpl) & (g.art == 'cont')]
            picked.append(gg.loc[gg.firsthalf_sd.idxmin()])
g = d[(d.fe == 'none')]
picked += [g.iloc[i] for i in range(len(g))]

tests, out, t0 = [], [], time.time()
for row in picked:
    cfg = NL.cfg_from_row(row)
    new, test = NL.run_config(dict(cfg), int(row['seed0']), 'fast', keep_test=True, sc=sc)
    diff = max(abs(float(new[k]) - float(row[k])) for k in RES_KEYS)
    tests.append(test)
    out.append(dict(scenario=SCN, fe=cfg['fe'], label=cfg['label'], tmpl=cfg['tmpl'], art=cfg['art'], handling=cfg['handling'],
                    all_acc45=float(row['all_acc45']), max_abs_diff_vs_csv=diff, n_test=len(test)))
    print(f"{SCN} {cfg['fe']} {cfg['label']} {cfg['tmpl']} {cfg['handling']}: {row['all_acc45']:.1f}% re-run diff {diff:.1e}", flush=True)
B, edges = NL.block_boot(tests, sc['split'], sc['T_end'])
np.save(R / f'step2_boot_{SCN}.npy', B)
pd.DataFrame(out).to_csv(R / f'step2_ci_runs_{SCN}.csv', index=False)
(R / f'step2_ci_meta_{SCN}.json').write_text(json.dumps(dict(split=sc['split'], T_end=sc['T_end'], block_s=4.0, R=int(B.shape[0]),
                                                             n_blocks=len(edges) - 1, max_rerun_diff=max(o['max_abs_diff_vs_csv'] for o in out)), indent=1))
print(f'done in {time.time() - t0:.0f} s; largest re-run difference {max(o["max_abs_diff_vs_csv"] for o in out):.1e}')
