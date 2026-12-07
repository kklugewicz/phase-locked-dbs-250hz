"""Next steps, step 1 (Q1 win-back): count the Kalman blanking window from each pulse's own time, and try
subtracting the average artifact template instead of (or before) bridging.

Variants (Percept-style 100 Hz front end, 250 Hz, lo4 band, continuous artifact = step 5's E2 setup):
  F12, F16   window counted from the flag sample, 12 / 16 ms (the model; = E2 / E2b rows)
  P12, P16   window counted from the pulse's own time: samples m with 0 < m - tp < W are bridged, W = 12 / 16 ms
  S0         mean-template subtraction at each own pulse, no bridging
  S4P..S12P  subtraction, then a pulse-referenced window of 4 / 8 / 12 ms
Timing classes: sync = predict trigger, pulse on the flag sample; random = predict, pulse at flag + U[0,1)
sample (stimulator asynchronous to the ADC); sched = scheduled trigger, pulse at the predicted crossing.
Scenarios: dataset1 (k = 1, 2, 3) and the second patient (patient2 = R1-2, patient2L = L2-3, patient2_16
= R1-2 in the pilot's band; k = 1). Every variant of a (scenario, timing, k) group uses the seeds of
that group's F12 row in step 5 (paired comparison: identical random draws).
Selection (first half only): per scenario and timing class (k = 1), the variant with the lowest
first-half SD, like step5_select.py.
Usage: python -I next_step1.py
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
OUT = NL.RES / 'next' / 'step1'
OUT.mkdir(parents=True, exist_ok=True)

VARIANTS = [('F12', 'flag', 12, None), ('F16', 'flag', 16, None), ('P12', 'pulse', 12, None), ('P16', 'pulse', 16, None),
            ('S0', 'pulse', 0, 'mean'), ('S4P', 'pulse', 4, 'mean'), ('S8P', 'pulse', 8, 'mean'), ('S12P', 'pulse', 12, 'mean')]
TIMING = {'sync': ('predict', 'flag'), 'random': ('predict', 'random'), 'sched': ('scheduled', 'flag')}


def find(exp, **kv):
    """index (and seed0) of the step-5 configuration with these keys"""
    E = S.experiments(exp)
    hits = [i for i, c in enumerate(E) if all(c.get(k) == v for k, v in kv.items())]
    assert len(hits) == 1, (exp, kv, hits)
    return hits[0], 1000 * (hits[0] + 1)


def old_row(exp, idx, cfg):
    old = pd.read_csv(S.OUT / f'{exp}.csv')
    if exp in ('E3_gating', 'E5_patient2', 'E5b_patient2_pilotband'):
        m = old
        for k in ('label', 'scenario', 'fs', 'art', 'gate'):
            v = cfg.get(k)
            m = m[m[k].isna()] if v is None else m[m[k] == v]
        assert len(m) == 1
        return m.iloc[0]
    return old.iloc[idx]


def compare(row, o):
    bad, worst = [], 0.0
    for k, v in row.items():
        if k in o.index and isinstance(v, (int, float, np.floating, np.integer)) and k not in ('fs', 'k', 'width_ms'):
            a, b = float(v), float(o[k])
            if np.isnan(a) and np.isnan(b):
                continue
            worst = max(worst, abs(a - b))
            if not abs(a - b) <= 1e-9 * max(1.0, abs(b)):
                bad.append(k)
    return worst, bad


rows, audit = [], {'repro': [], 'sync_identity': [], 'blanking': {}, 'subtraction': {}, 'scenario_params': {}}
t0 = time.time()


def run(cfg, seed0, tag):
    t1 = time.time()
    row = NL.run_config(dict(cfg), seed0, 'fast')
    row.update(tag)
    row['seed0'] = seed0
    rows.append(row)
    print(f"{tag.get('group', '')} {tag.get('variant', '')}: test {row['all_signed']:+.1f}/{row['all_sd']:.1f} "
          f"w45 {row['all_acc45']:.1f}% | first-half SD {row['firsthalf_sd']:.1f} | {row['pulses_per_s']:.1f}/s ({time.time() - t1:.1f} s)", flush=True)
    return row


# ------------------------------------------------------------------ dataset1
for tname, (trig, off) in TIMING.items():
    for k in (1, 2, 3):
        i12, seed = find('E2_artifact', trigger=trig, fe='percept', offset=off, k=k, width_ms=12)
        grp = f'dataset1/{tname}/k{k}'
        for vname, bref, w, sub in VARIANTS:
            cfg = S.base(trigger=trig, fe='percept', offset=off, k=k, width_ms=w, art='cont')
            cfg.update(blank_ref=bref, sub=sub)
            r = run(cfg, seed, dict(group=grp, timing=tname, variant=vname))
            if vname == 'F12':
                worst, bad = compare(r, old_row('E2_artifact', i12, cfg))
                audit['repro'].append(dict(what=f'{grp} F12 = E2 row {i12 + 1}', max_abs_diff=worst, mismatches=bad))
        # F16 with its own step-5 seed must reproduce E2b
        i16, seed16 = find('E2b_window', trigger=trig, offset=off, k=k, width_ms=16)
        cfg = S.base(trigger=trig, fe='percept', offset=off, k=k, width_ms=16, art='cont')
        r = run(cfg, seed16, dict(group=grp, timing=tname, variant='F16_e2bseed'))
        worst, bad = compare(r, old_row('E2b_window', i16, cfg))
        audit['repro'].append(dict(what=f'{grp} F16 = E2b row {i16 + 1}', max_abs_diff=worst, mismatches=bad))
        # no-artifact references: the model's 12 ms window (as E3) and no blanking at all (ceiling)
        for vname, w in (('noart_F12', 12), ('noart_none', 0)):
            cfg = S.base(trigger=trig, fe='percept', offset=off, k=k, width_ms=w, art='off')
            run(cfg, seed, dict(group=grp, timing=tname, variant=vname))

# ------------------------------------------------------------------ second patient
for scn in ('patient2', 'patient2L', 'patient2_16'):
    for tname, (trig, off) in TIMING.items():
        cls = 'async250' if tname == 'sched' else 'sync250'
        i12, seed = find('E5d_patient2_window', scenario=scn, label=cls, width_ms=12)
        grp = f'{scn}/{tname}/k1'
        for vname, bref, w, sub in VARIANTS:
            cfg = dict(S.base(scenario=scn, trigger=trig, fe='percept', offset=off, k=1, width_ms=w, art='cont'), label=cls)
            cfg.update(blank_ref=bref, sub=sub)
            r = run(cfg, seed, dict(group=grp, timing=tname, variant=vname))
            if vname in ('F12', 'F16') and tname != 'random':
                ii, ss = find('E5d_patient2_window', scenario=scn, label=cls, width_ms=w)
                if ss == seed:
                    worst, bad = compare(r, old_row('E5d_patient2_window', ii, cfg))
                    audit['repro'].append(dict(what=f'{grp} {vname} = E5d row {ii + 1}', max_abs_diff=worst, mismatches=bad))
        if tname != 'random':
            i16, seed16 = find('E5d_patient2_window', scenario=scn, label=cls, width_ms=16)
            cfg = dict(S.base(scenario=scn, trigger=trig, fe='percept', offset=off, k=1, width_ms=16, art='cont'), label=cls)
            r = run(cfg, seed16, dict(group=grp, timing=tname, variant='F16_e5dseed'))
            worst, bad = compare(r, old_row('E5d_patient2_window', i16, cfg))
            audit['repro'].append(dict(what=f'{grp} F16 = E5d row {i16 + 1}', max_abs_diff=worst, mismatches=bad))
        for vname, w in (('noart_F12', 12), ('noart_none', 0)):
            cfg = dict(S.base(scenario=scn, trigger=trig, fe='percept', offset=off, k=1, width_ms=w, art='off'), label=cls)
            run(cfg, seed, dict(group=grp, timing=tname, variant=vname))
        if tname != 'random':
            # the step-5 no-artifact row (E5 / E5b, own seed) must be reproduced
            exp = 'E5b_patient2_pilotband' if scn == 'patient2_16' else 'E5_patient2'
            B = {'sync250': dict(trigger='predict'), 'async250': dict(trigger='scheduled')}[cls]
            hits = [(i, c) for i, c in enumerate(S.experiments(exp)) if c.get('label') == cls and c['scenario'] == scn
                    and c['art'] == 'off' and c.get('gate') is None]
            assert len(hits) == 1
            ii, c = hits[0]
            r = run(dict(c), 1000 * (ii + 1), dict(group=grp, timing=tname, variant='noart_step5seed'))
            worst, bad = compare(r, old_row(exp, ii, c))
            audit['repro'].append(dict(what=f'{grp} no-artifact = {exp} row {ii + 1}', max_abs_diff=worst, mismatches=bad))

df = pd.DataFrame(rows)
df.to_csv(OUT / 'step1_rows.csv', index=False)

# ------------------------------------------------------------------ audit: sync identities, scenario params
for grp, g in df[df.timing == 'sync'].groupby('group'):
    for a, b in (('P12', 'F12'), ('P16', 'F16')):
        ra, rb = g[g.variant == a].iloc[0], g[g.variant == b].iloc[0]
        cols = [c for c in df.columns if c.startswith(('all_', 'oracle_', 'firsthalf_', 'causalposthoc_')) or c in ('offset_first_half', 'pulses_per_s')]
        same = all((np.isnan(ra[c]) and np.isnan(rb[c])) or ra[c] == rb[c] for c in cols)
        audit['sync_identity'].append(dict(group=grp, pair=f'{a}=={b}', identical=bool(same)))
for scn, g in df.groupby('scenario'):
    audit['scenario_params'][scn] = dict(fpk=sorted(set(np.round(g.fpk, 9))), fc_device=sorted(set(np.round(g.fc_device, 9))),
                                         c=sorted(set(np.round(g.c, 12))))

# ------------------------------------------------------------------ audit: blanking geometry and subtraction, one run each
sc = S.scenario('dataset1')
for vname, bref, w in (('F12', 'flag', 12), ('P12', 'pulse', 12)):
    cfg = NL.prep(dict(S.base(trigger='scheduled', fe='percept', offset='flag', k=1, width_ms=w, art='cont'), blank_ref=bref))
    _, _, res = NL.run_one(sc, cfg, 0.0, 0.0, None, 12345, 'fast', keep=True)
    tp, bl = res['tp'], res['blank'].astype(bool)
    first_free, nblank, expect_ok = [], [], True
    for j, t in enumerate(tp):
        nxt = tp[j + 1] if j + 1 < len(tp) else len(bl)
        m = np.arange(int(np.floor(t)) + 1, min(int(np.floor(t)) + 8, len(bl)))
        m = m[m < nxt]
        b = bl[m]
        if len(m) == 0:
            continue
        free = m[~b]
        if len(free):
            first_free.append((free[0] - t) / 250 * 1000)
        nblank.append(int(b.sum()))
        if bref == 'pulse':
            expect = (m - t > 0) & (m - t < 3 - 1e-9)
            expect_ok &= bool(np.array_equal(b, expect))
    audit['blanking'][vname] = dict(pulses=len(tp), first_unbridged_ms_min=float(np.min(first_free)), first_unbridged_ms_max=float(np.max(first_free)),
                                    bridged_per_pulse={int(k): int(v) for k, v in pd.Series(nblank).value_counts().sort_index().items()},
                                    matches_definition=expect_ok if bref == 'pulse' else None)
cfg = NL.prep(dict(S.base(trigger='scheduled', fe='percept', offset='flag', k=1, width_ms=0, art='cont'), blank_ref='pulse', sub='mean'))
_, _, res = NL.run_one(sc, cfg, 0.0, 0.0, None, 12345, 'fast', keep=True)
bank = cfg['_bank']
n = np.arange(len(res['sub']))
expect = np.zeros(len(n))
for t in res['tp']:
    e = n - t
    ok = (e >= 0) & (e < bank.maxlen)
    pos = e[ok] * bank.r
    i = pos.astype(int)
    expect[ok] += bank.mean[i] + (pos - i) * (bank.mean[i + 1] - bank.mean[i])
resid = res['art'] - res['sub']
el = np.full(len(n), np.nan)
for t in res['tp']:
    e = n - t
    ok = (e > 0) & (e < 6)
    el[ok] = e[ok]
bins = {}
for lo in range(0, 6):
    s = (el > lo) & (el <= lo + 1)
    bins[f'{lo * 4}-{lo * 4 + 4} ms'] = dict(art_rms=float(np.sqrt(np.mean(res['art'][s] ** 2))), resid_rms=float(np.sqrt(np.mean(resid[s] ** 2))))
audit['subtraction'] = dict(sub_matches_mean_template_max_abs_diff=float(np.max(np.abs(expect - res['sub']))), by_elapsed=bins,
                            beta_rms_first_half=float(np.sqrt(np.mean(np.abs(sc['a_zp'][2 * 4096:31 * 4096]) ** 2))))

audit['all_repro_ok'] = all(not a['mismatches'] for a in audit['repro'])
audit['all_sync_identities'] = all(a['identical'] for a in audit['sync_identity'])
(OUT / 'step1_audit.json').write_text(json.dumps(audit, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o)))
print('AUDIT repro ok:', audit['all_repro_ok'], '| sync identities:', audit['all_sync_identities'])
print('blanking:', json.dumps(audit['blanking'], default=str))
print('subtraction:', json.dumps(audit['subtraction'], default=str))
print(f'done in {time.time() - t0:.0f} s')
