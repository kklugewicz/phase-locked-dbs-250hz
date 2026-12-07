"""Audit of next step 3 (results/next/step3): structure of the runs, the first-half choice, seeds, the
bootstrap columns, and a re-run of sampled configurations on the current engine (must equal the CSV rows).
Writes results/next/step3/step3_audit.json."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nextlib as NL  # noqa: E402
import next_step3 as N3  # noqa: E402
import next_step3_prep as P  # noqa: E402

OUT = NL.RES / 'next' / 'step3'
H = [h for h in json.loads((OUT / 'cohort_hemis.json').read_text())['hemis'] if h['included']]
audit = dict(n_hemis=len(H), problems=[])
seeds = {}
for h in H:
    r = pd.read_csv(N3.HOUT / f"{h['id']}_rows.csv")
    B = np.load(N3.HOUT / f"{h['id']}_boot.npy")
    meta = json.loads((N3.HOUT / f"{h['id']}_meta.json").read_text())
    if len(r) != 30 or B.shape != (2000, 30):
        audit['problems'].append(f"{h['id']}: {len(r)} rows, boot {B.shape}")
    if abs(meta['fc'] - h['f1']) > 0 or meta['split'] != h['split'] or meta['T_end'] != h['T_end']:
        audit['problems'].append(f"{h['id']}: scenario differs from the first-half choice")
    if not (r.fc_device == h['f1']).all():
        audit['problems'].append(f"{h['id']}: device centre != first-half peak")
    for (dev, gate), g in r.groupby(['label', r.gate.fillna('none')]):
        off, cont = g[g.art == 'off'], g[g.art == 'cont']
        if len(off) != 1 or off.handling.iloc[0] != 'noart_w0' or off.width_ms.iloc[0] != 0 or not off.chosen.iloc[0]:
            audit['problems'].append(f"{h['id']} {dev} {gate}: no-artifact row wrong")
        if len(cont) != 4 or cont.chosen.sum() != 1 or cont.loc[cont.chosen, 'firsthalf_sd'].iloc[0] != cont.firsthalf_sd.min():
            audit['problems'].append(f"{h['id']} {dev} {gate}: chosen handling is not the lowest first-half SD")
        if set(cont.handling) != set(N3.CANDS) or not (cont['sub'] == 'mean').all() or not (cont.blank_ref == 'pulse').all() or not (cont.tmpl == N3.TMPL).all():
            audit['problems'].append(f"{h['id']} {dev} {gate}: candidate set wrong")
        if not (g.fe == N3.FE).all():
            audit['problems'].append(f"{h['id']} {dev} {gate}: front end wrong")
    for dev, g in r.groupby('label'):
        s0 = set(g.seed0)
        if len(s0) != 1:
            audit['problems'].append(f"{h['id']} {dev}: several seeds")
        s = s0.pop()
        if s in seeds:
            audit['problems'].append(f"seed {s} reused by {h['id']} {dev} and {seeds[s]}")
        seeds[s] = f"{h['id']} {dev}"
    dev_ = np.abs(B.mean(axis=0) - r.all_acc45.values).max()
    audit.setdefault('boot_mean_vs_row_max', 0.0)
    audit['boot_mean_vs_row_max'] = max(audit['boot_mean_vs_row_max'], float(dev_))
# re-run sampled configurations on the current engine (the step-5 gate code added to fastloop must not change them)
rng = np.random.default_rng(7)
rerun = []
for h in [H[i] for i in sorted(rng.choice(len(H), 3, replace=False))]:
    r = pd.read_csv(N3.HOUT / f"{h['id']}_rows.csv")
    x = P.load_pair(h['npz'], h['pair'])
    sc = N3.build(h['id'], x, h['T_end'], h['split'])
    for i in sorted(rng.choice(len(r), 3, replace=False)):
        row = r.iloc[i]
        cfg = NL.cfg_from_row(row.to_dict())
        new = NL.run_config(dict(cfg), int(row.seed0), 'fast', sc=sc)
        d = max(abs(new[k] - row[k]) for k in ('all_acc45', 'offset_first_half', 'pulses_per_s', 'firsthalf_sd', 'all_sd'))
        rerun.append(dict(id=h['id'], row=int(i), label=row.label, gate=str(row.gate), handling=row.handling, max_abs_diff=float(d)))
        print(rerun[-1], flush=True)
audit['rerun'] = rerun
audit['rerun_max_abs_diff'] = max(x['max_abs_diff'] for x in rerun)
audit['n_seeds'] = len(seeds)
print(json.dumps({k: v for k, v in audit.items() if k != 'rerun'}, indent=1))
(OUT / 'step3_audit.json').write_text(json.dumps(audit, indent=1))
