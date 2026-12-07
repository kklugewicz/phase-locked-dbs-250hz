"""Audit of the numba engine (fastloop.py) against the Simulink-validated Python replica.

Part 1: single runs, Python replica vs numba, on step-5 configurations covering every code path used
        (cheby10 / lo4 bandpass, 250 / 4096 Hz, shipped-free triggers nearest / predict / scheduled,
        model and continuous artifact generators, flag / random pulse offsets, every-k, causal gate,
        sensing-only run, front ends none / model / percept / percept_hp, time-scaled and second-patient
        scenarios). Pulse flags, pulse times and decisions must be identical; recorded signals are
        compared sample by sample.
Part 2: whole configurations on the numba engine, with the seeds of the original step-5 runs, against the
        rows stored in results/step5/*.csv: every statistic must be reproduced.
Usage: python -I check_fastloop.py [--quick]
"""
import json
import math
import sys
import time

from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nextlib as NL  # noqa: E402

S = NL.S
quick = '--quick' in sys.argv
out = {'part1': [], 'part2': []}


def single(label, exp, idx, targets=(0, 3), gate=None):
    cfg = NL.prep(dict(S.experiments(exp)[idx]))
    sc = S.scenario(cfg['scenario'])
    seed0 = 1000 * (idx + 1)
    for ti in targets:
        T = math.radians(S.TARGETS_DEG[ti])
        t0 = time.time()
        _, _, rpy = NL.run_one(sc, cfg, T, T, gate, seed0 + 200 + ti, 'python', keep=True)
        t1 = time.time()
        _, _, rnb = NL.run_one(sc, cfg, T, T, gate, seed0 + 200 + ti, 'fast', keep=True)
        t2 = time.time()
        same_flags = np.array_equal(rpy['flags'], rnb['flags'])
        same_tp = np.array_equal(rpy['tp'], rnb['tp'])
        same_dec = rpy['decisions'] == rnb['decisions']
        d = {k: float(np.max(np.abs(rpy[k] - rnb[k]))) for k in ('phase', 'amp', 'kal', 'kalBP', 'art')}
        rec = dict(label=label, exp=exp, idx=idx, target=S.TARGETS_DEG[ti], gate=None if gate is None else float(gate),
                   n_pulses=len(rpy['flags']), same_flags=bool(same_flags), same_tp=bool(same_tp), same_decisions=bool(same_dec),
                   maxdiff=d, t_python=round(t1 - t0, 2), t_fast=round(t2 - t1, 3))
        out['part1'].append(rec)
        print(f"[1] {label:34s} T={S.TARGETS_DEG[ti]:5d} pulses {len(rpy['flags']):5d} flags {same_flags} tp {same_tp} "
              f"dec {same_dec} max|d| phase {d['phase']:.1e} amp {d['amp']:.1e} bp {d['kalBP']:.1e} "
              f"({t1 - t0:.1f} s vs {t2 - t1:.2f} s)", flush=True)


def whole(label, exp, idx):
    cfg = dict(S.experiments(exp)[idx])
    t0 = time.time()
    row = NL.run_config(cfg, 1000 * (idx + 1), 'fast')
    dt = time.time() - t0
    old = pd.read_csv(S.OUT / f'{exp}.csv')
    o = old.iloc[idx] if 'label' not in old or (exp not in ('E3_gating', 'E4_highbeta', 'E5_patient2', 'E5b_patient2_pilotband')) else None
    if o is None:
        # these files were partly re-run with --only (rows re-ordered): match on the configuration keys
        keys = ['label', 'scenario', 'fs', 'art', 'gate']
        m = old
        for k in keys:
            v = row.get(k)
            m = m[m[k].isna()] if v is None else m[m[k] == v]
        assert len(m) == 1, (label, len(m))
        o = m.iloc[0]
    num = [k for k, v in row.items() if isinstance(v, (int, float, np.floating, np.integer)) and k in o.index and k not in ('fs', 'k')]
    worst = 0.0
    bad = []
    for k in num:
        a, b = float(row[k]), float(o[k])
        if np.isnan(a) and np.isnan(b):
            continue
        dlt = abs(a - b)
        worst = max(worst, dlt)
        if not dlt <= 1e-9 * max(1.0, abs(b)):
            bad.append((k, a, b))
    rec = dict(label=label, exp=exp, idx=idx, n_compared=len(num), max_abs_diff=worst, mismatches=bad, seconds=round(dt, 1),
               acc45=float(row['all_acc45']))
    out['part2'].append(rec)
    print(f"[2] {label:34s} {len(num)} statistics, max |diff| {worst:.2e}, mismatches {bad} ({dt:.1f} s)", flush=True)


# ---------------------------------------------------------------- part 1
single('E0 cheby10 nearest 250 noart', 'E0_protocol', 0)
single('E0 cheby10 predict 250 model art', 'E0_protocol', 3)
single('E0 cheby10 nearest 4096 noart', 'E0_protocol', 4, targets=(0,))
single('E1 cheby10 4096 nearest cont', 'E1_scheduling', 4, targets=(0,))
single('E1 cheby10 250 scheduled cont', 'E1_scheduling', 7)
single('E1 lo4 4096 nearest cont', 'E1_scheduling', 12, targets=(0,))
single('E1 lo4 250 scheduled cont', 'E1_scheduling', 15)
single('E2 predict model random k2 w12', 'E2_artifact', 9)
single('E2 predict percept random k2 w12', 'E2_artifact', 21)
single('E2 predict model random k1 w28', 'E2_artifact', 6)
single('E2 scheduled percept_hp k3 w28', 'E2_artifact', 52)
single('E2b predict percept flag k1 w16', 'E2b_window', 0)
single('E3 sync250 cont gated (thr 1.0)', 'E3_gating', 7, gate=1.0)
single('E3 sync250 sensing-only (thr inf)', 'E3_gating', 7, targets=(0,), gate=np.inf)
single('E4 scaled30 async250 cont', 'E4_highbeta', 17)
if not quick:
    single('E5 patient2 ref4096 cont', 'E5_patient2', 2, targets=(0,))
    single('E5c patient2 ref4096 percept cont', 'E5c_patient2_4096fe', 2, targets=(0,))
    single('E5d patient2L async w16', 'E5d_patient2_window', 13)

# ---------------------------------------------------------------- part 2
whole('E2b sync w16 k1', 'E2b_window', 0)
whole('E2b random w16 k1', 'E2b_window', 6)
whole('E2 scheduled percept_hp k3 w12', 'E2_artifact', 53)
whole('E3 sync250 cont causal gate', 'E3_gating', 7)
whole('E3 ref4096 cont causal gate', 'E3_gating', 3)
whole('E1 cheby10 4096 noart', 'E1_scheduling', 0)
if not quick:
    whole('E5d patient2 sync w12', 'E5d_patient2_window', 0)
    whole('E5d patient2 async w16', 'E5d_patient2_window', 5)
    whole('E5c patient2 ref4096p cont', 'E5c_patient2_4096fe', 2)

ok1 = all(r['same_flags'] and r['same_tp'] and r['same_decisions'] for r in out['part1'])
ok2 = all(not r['mismatches'] for r in out['part2'])
out['summary'] = dict(part1_identical_pulses=ok1, part2_reproduced=ok2)
print('SUMMARY', out['summary'])
(NL.RES / 'next' / 'check_fastloop.json').parent.mkdir(parents=True, exist_ok=True)
(NL.RES / 'next' / 'check_fastloop.json').write_text(json.dumps(out, indent=1, default=float))
