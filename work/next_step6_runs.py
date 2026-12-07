"""Next step 6, runs: stimulate on every k-th cycle (k = 2, 3) on the step-5 items, so the k lever is scored on the
same recordings, artifact handling, seeds and second-half scoring as the gating curves. k = 1 is re-run as the
check: it must give step 5's rows exactly.
  sync250 : k = 1, 2, 3 x gate none / fixed/nro at the first-half P75 of the NRO amplitude (step 3's causal gate)
  ref4096 : k = 1, 2, 3 x gate none
The handling, seed0 and thresholds are read from step 5's item files (results/next/step5/items/<id>_meta.json).
Usage: python -I next_step6_runs.py <worker> <n workers>
"""
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fastloop as fl  # noqa: E402
import nextlib as NL  # noqa: E402
import next_step3 as N3  # noqa: E402
import next_step5 as N5  # noqa: E402

OUT = NL.RES / 'next' / 'step6' / 'k_items'
OUT.mkdir(parents=True, exist_ok=True)
PLAN = {'sync250': ('none', 'fixed/nro'), 'ref4096': ('none',)}
KS = (1, 2, 3)


def run_item(it):
    t0 = time.time()
    meta = json.loads((N5.IOUT / f"{it['id']}_meta.json").read_text())
    r5 = pd.read_csv(N5.IOUT / f"{it['id']}_rows.csv")
    sc = N5.scenario_for(it)
    assert abs(sc['fc'] - meta['fc']) < 1e-12 and sc['split'] == meta['split'] and sc['T_end'] == meta['T_end']
    bursts = N5.truth_bursts(sc)
    assert len(bursts[0]) == meta['n_bursts']
    rows, tests, checks = [], [], {}
    for dev, gates in PLAN.items():
        m = meta[dev]
        hn, seed0 = m['handling'], int(m['seed0'])
        cfg = NL.prep(N3.cfg_for(sc, dev, 'cont', None, hn))
        fs = cfg['fs']
        envd = fl.env_design(fs, sc['fc'], hb=sc['hb_dev'])
        thr = {e: {int(q): v for q, v in d.items()} for e, d in m['thr'].items()}
        for k in KS:
            ck = dict(cfg, k=k)
            for g in gates:
                if g == 'none':
                    row, test = N5.ungated(sc, ck, seed0, bursts)
                    q = 100.0
                else:
                    spec = N5.spec_for(g, 75, thr)
                    row, test = N5.gated(sc, ck, seed0, bursts, g, spec=spec, envd=envd)
                    q = 75.0
                row.update(item=it['id'], kind=it['kind'], dev=dev, fs=fs, handling=hn, seed0=seed0, fc=sc['fc'], k=k, q=q)
                rows.append(row)
                tests.append(test)
                if k == 1:
                    ref = r5[(r5.dev == dev) & (r5.curve == row['curve']) & (r5.q == q)]
                    assert len(ref) == 1
                    ref = ref.iloc[0]
                    checks[f'{dev}|{g}'] = {c: float(row[c] - ref[c]) for c in ('all_acc45', 'pulses_per_s', 'offset_first_half',
                                                                              'burst_coverage', 'all_sd')}
            got = [r for r in rows if r['dev'] == dev and r['k'] == k]
            print(f"{it['id']} {dev} k{k}: " + ', '.join(f"{r['curve']} {r['all_acc45']:.1f}% {r['pulses_per_s']:.1f}/s "
                                                       f"cov {100 * r['burst_coverage']:.0f}%" for r in got), flush=True)
    print(it['id'], 'k=1 minus step 5', checks, flush=True)
    Bt, edges = NL.block_boot(tests, sc['split'], sc['T_end'])
    pd.DataFrame(rows).to_csv(OUT / f"{it['id']}_k_rows.csv", index=False)
    np.save(OUT / f"{it['id']}_k_boot.npy", Bt.astype(np.float32))
    (OUT / f"{it['id']}_k_meta.json").write_text(json.dumps(dict(id=it['id'], check=checks, n_blocks=len(edges) - 1,
                                                                minutes=(time.time() - t0) / 60), indent=1))
    print(f"{it['id']} done in {(time.time() - t0) / 60:.1f} min", flush=True)


if __name__ == '__main__':
    k, n = int(sys.argv[1]), int(sys.argv[2])
    todo = [it for it in N5.items() if not (OUT / f"{it['id']}_k_rows.csv").exists() and (N5.IOUT / f"{it['id']}_meta.json").exists()]
    for j, it in enumerate(todo):
        if j % n != k:
            continue
        run_item(it)
    print('worker done', flush=True)
