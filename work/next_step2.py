"""Next steps, step 2 (Q1 cost): a realistic artifact path, the same at both rates.

  templates : elliot (as recorded, net area -25..-36% of the absolute area) and charge-balanced versions
              with a passive-recharge exponential of time constant 1, 4 or 10 ms (nextlib.balanced_templates)
  front end : percept (two 1st-order 100 Hz low-passes) and percept_hp (+ two 1st-order 1 Hz high-passes =
              the full Percept-style front end), the SAME one at 4096 Hz and at 250 Hz
  devices   : ref4096 = Elliot's 4096 Hz design (nearest trigger) on the same front end; sync250 = predict
              trigger, pulse on the flag sample; sched250 = scheduled trigger (sub-sample pulse time)
  handling  : F12 F16 F20 F28 = window counted from the flag (the model); S8P S12P S16P S20P = mean-template
              subtraction, then a window counted from the pulse (next step 1). Each device gets the handling
              with the lowest FIRST-half SD (no second-half data), per scenario, front end and template.
  no artifact references per device and front end: the model's 12 ms window, and nothing bridged.
  Elliot's design as built (4096 Hz, no front end, F12) is run for reference.
Every run of a (scenario, device) uses the same seeds (paired across front end, template and handling).
Usage: python -I next_step2.py <scenario>   (dataset1 | patient2 | patient2L), then next_step2_report.py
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
OUT = NL.RES / 'next' / 'step2'
OUT.mkdir(parents=True, exist_ok=True)
SCN = sys.argv[1]
SCENARIOS = ['dataset1', 'patient2', 'patient2L']
DEVICES = {'ref4096': (S.FS0, 'nearest'), 'sync250': (250, 'predict'), 'sched250': (250, 'scheduled')}
HANDLING = {'F12': ('flag', 12, None), 'F16': ('flag', 16, None), 'F20': ('flag', 20, None), 'F28': ('flag', 28, None),
            'S8P': ('pulse', 8, 'mean'), 'S12P': ('pulse', 12, 'mean'), 'S16P': ('pulse', 16, 'mean'), 'S20P': ('pulse', 20, 'mean')}
TMPL = ['elliot', 'bal1', 'bal4', 'bal10']
FE = ['percept', 'percept_hp']


def cfg_for(dev, fe, art, hname=None, tmpl='elliot', width=None):
    fs, trig = DEVICES[dev]
    c = dict(scenario=SCN, fs=fs, bp='lo4', trigger=trig, fe=fe, art=art, offset='flag', k=1, gate=None, label=dev, tmpl=tmpl)
    if hname is not None:
        bref, w, sub = HANDLING[hname]
        c.update(width_ms=w, blank_ref=bref, sub=sub, handling=hname)
    else:
        c.update(width_ms=width, blank_ref='flag', sub=None, handling=f'noart_w{width}')
    return c


rows = []
t0 = time.time()


def run(cfg, seed0):
    t1 = time.time()
    row = NL.run_config(dict(cfg), seed0, 'fast')
    row['seed0'] = seed0
    rows.append(row)
    print(f"{SCN} {row['label']} fe {row['fe']} tmpl {row['tmpl']} art {row['art']} {row['handling']}: "
          f"{row['all_acc45']:.1f}% (first-half SD {row['firsthalf_sd']:.1f}, {row['pulses_per_s']:.1f}/s) ({time.time() - t1:.1f} s)", flush=True)
    return row


si = SCENARIOS.index(SCN)
for di, dev in enumerate(DEVICES):
    seed = 700000 + 10000 * si + 1000 * di
    for fe in FE:
        for w in (12, 0):
            run(cfg_for(dev, fe, 'off', width=w), seed)
        for tmpl in TMPL:
            for h in HANDLING:
                run(cfg_for(dev, fe, 'cont', h, tmpl), seed)
    # Elliot's 4096 Hz design as built: no front end, 12 ms from the flag
    if dev == 'ref4096':
        run(cfg_for(dev, 'none', 'off', width=12), seed)
        for tmpl in TMPL:
            run(cfg_for(dev, 'none', 'cont', 'F12', tmpl), seed)

# ------------------------------------------------------------------ reproductions of step-5 rows (own seeds)
repro = []


def find(exp, **kv):
    E = S.experiments(exp)
    hits = [i for i, c in enumerate(E) if all(c.get(k) == v for k, v in kv.items())]
    assert len(hits) == 1, (exp, kv, hits)
    return hits[0], E[hits[0]]


def check(exp, idx, c, row):
    old = pd.read_csv(S.OUT / f'{exp}.csv')
    if exp == 'E3_gating':
        m = old[(old.label == c['label']) & (old.art == c['art']) & (old.gate.isna() if c.get('gate') is None else old.gate == c['gate'])]
        o = m.iloc[0]
    else:
        o = old.iloc[idx]
    keys = [k for k in ('all_acc45', 'all_sd', 'all_signed', 'firsthalf_sd', 'offset_first_half', 'oracle_acc45', 'pulses_per_s')]
    d = max(abs(float(row[k]) - float(o[k])) for k in keys)
    repro.append(dict(what=f'{exp} row {idx + 1}', max_abs_diff=d, ok=bool(d < 1e-9)))


if SCN == 'dataset1':
    i, c = find('E2_artifact', trigger='predict', fe='percept_hp', offset='flag', k=1, width_ms=12)
    check('E2_artifact', i, c, NL.run_config(dict(c), 1000 * (i + 1), 'fast'))
    for art in ('off', 'cont'):
        i, c = find('E3_gating', label='ref4096', art=art, gate=None)
        check('E3_gating', i, c, NL.run_config(dict(c), 1000 * (i + 1), 'fast'))
if SCN == 'patient2':
    for art in ('off', 'cont'):
        i, c = find('E5c_patient2_4096fe', scenario='patient2', art=art, gate=None)
        check('E5c_patient2_4096fe', i, c, NL.run_config(dict(c), 1000 * (i + 1), 'fast'))

# ------------------------------------------------------------------ audit: same artifact and input at both rates
audit = dict(repro=repro)
sc = S.scenario(SCN)
for fe in FE:
    u4 = S.get_input(sc, fe, S.FS0)
    u2 = S.get_input(sc, fe, 250)
    n = np.arange(1, len(u2))
    ref = np.interp(n / 250, np.arange(1, len(u4)) / S.FS0, u4[1:])      # rows k <-> (k+1)/4096 s, u4[0] = extrapolated
    audit[f'input_250_is_4096_sampled_{fe}'] = float(np.max(np.abs(ref - u2[1:])))
    for tmpl in TMPL:
        b4, b2 = NL.bank_for(fe, S.FS0, tmpl), NL.bank_for(fe, 250, tmpl)
        audit[f'bank_same_{fe}_{tmpl}'] = bool(np.array_equal(b4.Y, b2.Y)) and b4.r == 1.0 and b2.r == S.FS0 / 250
for tmpl in TMPL:
    T = NL.TEMPLATES[tmpl]
    audit[f'net_over_abs_{tmpl}'] = float(np.max(np.abs(T.sum(0) / np.abs(T).sum(0))))
    audit[f'rows_before_recharge_unchanged_{tmpl}'] = bool(np.array_equal(T[:NL.T0_ONSET_END], S.T0[:NL.T0_ONSET_END]))
df = pd.DataFrame(rows)
df.to_csv(OUT / f'step2_rows_{SCN}.csv', index=False)
(OUT / f'step2_audit_{SCN}.json').write_text(json.dumps(audit, indent=1))
print('AUDIT', json.dumps(audit))
print(f'done in {time.time() - t0:.0f} s')
