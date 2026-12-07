"""Next step 6: the cost of every configuration already run, and accuracy against power on the cohort.

Inputs (nothing is re-run here):
  review step 5 (pilot scenarios)      results/step5/E*.csv (current versions, not *_v1)
  next steps 1-2 (pilot scenarios)     results/next/step1/step1_rows.csv, results/next/step2/step2_rows_*.csv
  next step 3 (cohort, 3 devices)      results/next/step3/hemi/*_rows.csv
  next step 5 (gating curves)          results/next/step5/items/*_rows.csv
  next step 6 runs (every k-th cycle)  results/next/step6/k_items/*_k_rows.csv
Each row's configuration -> the blocks it runs (next_step6_cost.features) -> power at the low / central / high
assumptions -> energy per on-target pulse = power / (pulses/s x share within +/-45 deg).
Cohort figures use the 34 step-3 hemispheres only (pilots apart), the same hemispheres in every configuration.
Outputs: results/next/step6/{costed_configs.csv, cohort_configs.csv, block_table.csv, STEP6_NEXT.md, step6_summary.json,
step6_audit.json, figure/chart6_rows.csv}
"""
import glob
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nextlib as NL  # noqa: E402
import next_step6_cost as C  # noqa: E402

RES = NL.RES
OUT = RES / 'next' / 'step6'
FIG = OUT / 'figure'
FIG.mkdir(parents=True, exist_ok=True)
R3 = RES / 'next' / 'step3'
H = [h for h in json.loads((R3 / 'cohort_hemis.json').read_text())['hemis'] if h['included']]
HID = [h['id'] for h in H]
SUB = {h['id']: h['sub'] for h in H}
PILOTS = ['dataset1', 'patient2', 'patient2L']
TRIG = {'ref4096': 'nearest', 'sync250': 'predict', 'sched250': 'scheduled'}
_TL = {}


def tmpl_len_s(fe, tmpl, fs):
    key = (fe, tmpl)
    if key not in _TL:
        b = NL.bank_for(fe, int(fs), tmpl)
        _TL[key] = b.maxlen / int(fs)
    return _TL[key]


def nz(v, default=None):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return default
    return v


def feat_row(r):
    """features of a results row (any source): fs, bp, trigger, fe, width, subtraction, template, gate/curve, k"""
    fs = int(r['fs'])
    fe = nz(r.get('fe'), 'percept_hp')
    tmpl = nz(r.get('tmpl'), 'elliot')
    sub = nz(r.get('sub'))
    width = nz(r.get('width_ms'))
    if width is None and isinstance(nz(r.get('handling')), str) and r['handling'].startswith('S'):
        width = float(r['handling'][1:-1])                 # step 5/6 rows: S8P .. S20P
    curve = nz(r.get('curve'))
    gate = nz(r.get('gate'))
    # the subtraction's per-pulse cost is set below from the template bank actually used (any front end and template)
    f = C.features(fs, nz(r.get('bp'), 'lo4'), nz(r.get('trigger'), 'predict'), fe, nz(r.get('art'), 'cont'), width,
                   None if sub == 'mean' else sub, tmpl,
                   gate=gate, curve=None if curve in (None, 'none') else ('fixed/nro' if curve == 'oracle' else curve),
                   k=int(nz(r.get('k'), 1)))
    if sub == 'mean':
        L = tmpl_len_s(fe, tmpl, fs) * fs
        f['per_pulse_cycles'] = C.CYC['pulse'] + L * (C.CYC['flop'] if nz(r.get('trigger'), 'predict') != 'scheduled' else 3 * C.CYC['flop'])
    return f


def cost_cols(f, pps, acc):
    out = {}
    for a in ('low', 'central', 'high'):
        p = C.power(f, pps, a)
        on = pps * acc / 100.0
        out.update({f'{a}_compute_uW': 1e6 * p['compute'], f'{a}_sensing_uW': 1e6 * p['sensing'], f'{a}_stim_uW': 1e6 * p['stim'],
                    f'{a}_total_uW': 1e6 * p['total'], f'{a}_E_on_uJ': (1e6 * p['total'] / on) if on > 0 else np.nan})
    out['cycles_per_s'] = C.power(f, 0.0)['cycles_per_s']
    out['per_pulse_cycles'] = f['per_pulse_cycles']
    out['adc_fs'] = f['adc_fs']
    return out


# ---------------------------------------------------------------- 1. every configuration already run
src = []
for f in sorted(glob.glob(str(RES / 'step5' / 'E*.csv'))):
    if f.endswith('_v1.csv'):
        continue
    d = pd.read_csv(f)
    d['source'] = 'review step 5 / ' + Path(f).stem
    d['tmpl'] = d.get('tmpl', 'elliot')
    src.append(d)
d = pd.read_csv(RES / 'next' / 'step1' / 'step1_rows.csv')
d['source'] = 'next step 1'
src.append(d)
for f in sorted(glob.glob(str(RES / 'next' / 'step2' / 'step2_rows_*.csv'))):
    d = pd.read_csv(f)
    d['source'] = 'next step 2'
    src.append(d)
for hid in HID:
    d = pd.read_csv(R3 / 'hemi' / f'{hid}_rows.csv')
    d['source'] = 'next step 3'
    d['item'] = hid
    src.append(d)
for iid in PILOTS + HID:
    d = pd.read_csv(RES / 'next' / 'step5' / 'items' / f'{iid}_rows.csv')
    d['source'] = 'next step 5'
    d['trigger'] = d.dev.map(TRIG)
    d['bp'], d['fe'], d['art'], d['sub'], d['tmpl'], d['k'] = 'lo4', 'percept_hp', 'cont', 'mean', 'bal4', 1
    src.append(d)
for iid in PILOTS + HID:
    d = pd.read_csv(RES / 'next' / 'step6' / 'k_items' / f'{iid}_k_rows.csv')
    d['source'] = 'next step 6 (k runs)'
    d['trigger'] = d.dev.map(TRIG)
    d['bp'], d['fe'], d['art'], d['sub'], d['tmpl'] = 'lo4', 'percept_hp', 'cont', 'mean', 'bal4'
    src.append(d)
A = pd.concat(src, ignore_index=True)
recs = []
for _, r in A.iterrows():
    f = feat_row(r)
    recs.append(cost_cols(f, float(r['pulses_per_s']), float(r['all_acc45'])))
A = pd.concat([A, pd.DataFrame(recs)], axis=1)
keep = ['source', 'scenario', 'item', 'label', 'dev', 'fs', 'bp', 'trigger', 'fe', 'art', 'offset', 'k', 'gate', 'curve', 'q', 'width_ms',
        'blank_ref', 'sub', 'tmpl', 'handling', 'pulses_per_s', 'all_acc45', 'burst_coverage', 'adc_fs', 'cycles_per_s', 'per_pulse_cycles'] + \
       [c for c in A.columns if c.endswith('_uW') or c.endswith('_uJ')]
A = A[[c for c in keep if c in A.columns]]
A.to_csv(OUT / 'costed_configs.csv', index=False)

# ---------------------------------------------------------------- 2. block table
bt = []
for fs in (4096, 250):
    for name, v in C.block_table(fs).items():
        bt.append(dict(fs=fs, block=name, ops=v['ops'], special=json.dumps(v['special']), cycles_per_sample=v['cycles'],
                       uW_central=1e6 * v['cycles'] * fs * C.ASSUME['central']['E_cycle']))
BT = pd.DataFrame(bt)
BT.to_csv(OUT / 'block_table.csv', index=False)

# ---------------------------------------------------------------- 3. cohort configurations (34 hemispheres)
coh = A[(A.source.isin(['next step 5', 'next step 6 (k runs)'])) & (A['item'].isin(HID))].copy()
coh['k'] = coh['k'].fillna(1).astype(int)
coh.loc[coh.source == 'next step 5', 'k'] = 1
coh = coh.drop_duplicates(subset=['item', 'dev', 'curve', 'q', 'k'])       # k = 1 rows of the k runs equal step 5's (checked)
coh['on_pps'] = coh.pulses_per_s * coh.all_acc45 / 100.0
g = coh.groupby(['dev', 'curve', 'q', 'k'])
CC = g.agg(n=('item', 'nunique'), acc=('all_acc45', 'mean'), pps=('pulses_per_s', 'mean'), cov=('burst_coverage', 'mean'),
           on=('on_pps', 'mean'), **{f'{a}_{c}': (f'{a}_{c}_uW', 'mean') for a in ('low', 'central', 'high')
                                     for c in ('compute', 'sensing', 'stim', 'total')}).reset_index()
for a in ('low', 'central', 'high'):
    CC[f'{a}_E_on'] = CC[f'{a}_total'] / CC['on']
CC['causal'] = CC.curve != 'oracle'
CC.to_csv(OUT / 'cohort_configs.csv', index=False)


def front(df, acc='acc', cost='central_total', cov='cov'):
    """3-objective non-dominated set: accuracy up, coverage up, power down"""
    v = df[[acc, cov, cost]].values
    keepf = []
    for i in range(len(v)):
        dom = (v[:, 0] >= v[i, 0]) & (v[:, 1] >= v[i, 1]) & (v[:, 2] <= v[i, 2]) & \
              ((v[:, 0] > v[i, 0]) | (v[:, 1] > v[i, 1]) | (v[:, 2] < v[i, 2]))
        keepf.append(not dom.any())
    return np.array(keepf)


summary, audit = {}, {}
cz = CC[CC.causal].reset_index(drop=True)
for a in ('low', 'central', 'high'):
    fr = front(cz, cost=f'{a}_total')
    summary[f'front3_{a}'] = cz[fr][['dev', 'curve', 'q', 'k', 'acc', 'cov', 'pps', f'{a}_total', f'{a}_E_on']].round(3).to_dict('records')
# best (max accuracy, then min power) at each coverage floor
floors = {}
for floor in (0.6, 0.7, 0.8, 0.9, 0.95):
    s = cz[cz['cov'] >= floor]
    best = s.sort_values(['acc', 'central_total'], ascending=[False, True]).iloc[0]
    cheapest = s.sort_values('central_total').iloc[0]
    floors[str(floor)] = dict(best=best[['dev', 'curve', 'q', 'k', 'acc', 'cov', 'pps', 'central_total', 'central_E_on']].to_dict(),
                              cheapest=cheapest[['dev', 'curve', 'q', 'k', 'acc', 'cov', 'pps', 'central_total', 'central_E_on']].to_dict())
summary['by_coverage_floor'] = floors


def pick(dev, curve, q, k=1):
    s = CC[(CC.dev == dev) & (CC.curve == curve) & (CC.q == q) & (CC.k == k)]
    assert len(s) == 1, (dev, curve, q, k)
    return s.iloc[0]


KEY = [('sync250', 'none', 100.0, 1), ('sync250', 'none', 100.0, 2), ('sync250', 'none', 100.0, 3),
       ('sync250', 'fixed/nro', 75.0, 1), ('sync250', 'fixed/nro', 75.0, 3), ('sync250', 'rise/nro', 75.0, 1),
       ('sync250', 'rise/nro', 50.0, 1), ('sync250', 'run30/nro', 75.0, 1), ('sync250', 'fixed/hil', 75.0, 1),
       ('ref4096', 'none', 100.0, 1), ('ref4096', 'none', 100.0, 3), ('ref4096', 'fixed/nro', 75.0, 1)]
summary['key'] = {f'{dv}|{cv}|{q:g}|k{k}': {c: (round(float(v), 4) if isinstance(v, (float, np.floating)) else v)
                                              for c, v in pick(dv, cv, q, k).to_dict().items()} for dv, cv, q, k in KEY}
# shares of the central power
for kk, v in summary['key'].items():
    v['stim_share'] = v['central_stim'] / v['central_total']
    v['compute_share'] = v['central_compute'] / v['central_total']

# sensitivity: does the 250 Hz stimulation share / 4096 penalty / best E_on change with the assumptions?
mixed = {'compute_high_stim_low': dict(C.ASSUME['high'], E_pulse=C.ASSUME['low']['E_pulse']),
         'compute_low_stim_high': dict(C.ASSUME['low'], E_pulse=C.ASSUME['high']['E_pulse'])}
sens = {}
for name, assume in list({a: a for a in ('low', 'central', 'high')}.items()) + list(mixed.items()):
    out = {}
    for dv, cv, q, k in KEY:
        sel = coh[(coh.dev == dv) & (coh.curve == cv) & (coh.q == q) & (coh.k == k)]
        P = []
        for _, r in sel.iterrows():
            P.append(C.power(feat_row(r), float(r['pulses_per_s']), assume))
        tot = np.mean([p['total'] for p in P])
        out[f'{dv}|{cv}|{q:g}|k{k}'] = dict(total_uW=1e6 * tot, stim_share=np.mean([p['stim'] for p in P]) / tot,
                                            compute_share=np.mean([p['compute'] for p in P]) / tot,
                                            E_on_uJ=1e6 * tot / sel.on_pps.mean())
    sens[name] = out
summary['sensitivity'] = sens

# ---------------------------------------------------------------- 4. pilot-only levers from the review (costed, not pooled)
rv = A[A.source.str.startswith('review step 5')]
lev = {}
for (fs, bp, fe), s in rv.groupby(['fs', 'bp', 'fe']):
    lev[f'{fs}|{bp}|{fe}'] = dict(n=len(s), cycles_per_s=float(s.cycles_per_s.median()), adc_fs=int(s.adc_fs.iloc[0]),
                                  compute_uW_at_0pps=float(s.cycles_per_s.median() * C.ASSUME['central']['E_cycle'] * 1e6))
summary['review_chains'] = lev

# ---------------------------------------------------------------- checks
audit['forms_reproduce_loop'] = C.verify_forms()
kchk = {}
for iid in PILOTS + HID:
    m = json.loads((RES / 'next' / 'step6' / 'k_items' / f'{iid}_k_meta.json').read_text())
    for kk, v in m['check'].items():
        for c, x in v.items():
            kchk[f'{kk}|{c}'] = max(kchk.get(f'{kk}|{c}', 0.0), abs(x))
audit['k1_minus_step5_max_abs'] = kchk
audit['cohort_n_per_config'] = sorted(CC.n.unique().tolist())
audit['cohort_items_are_step3_hemis'] = sorted(coh['item'].unique().tolist()) == sorted(HID)
audit['pilots_in_cohort'] = bool(coh['item'].isin(PILOTS).any())
audit['n_costed_rows'] = {s: int(n) for s, n in A.source.value_counts().items()}
audit['power_linear_in_pps'] = 'mean power over hemispheres = power at the mean pulse rate (power is affine in pulses/s per configuration)'
# the review numbers quoted in the next-steps text
e2 = pd.read_csv(RES / 'step5' / 'E2_artifact.csv')
e3 = pd.read_csv(RES / 'step5' / 'E3_gating.csv')
audit['review_quotes'] = dict(
    k3_acc=e2[(e2.k == 3) & (e2.width_ms == 28) & (e2.offset == 'flag')][['fe', 'trigger', 'all_acc45', 'pulses_per_s']].round(2).to_dict('records'),
    causal_gate=e3[e3.gate == 'causal'][['label', 'art', 'all_acc45', 'pulses_per_s']].round(2).to_dict('records'))
(OUT / 'step6_audit.json').write_text(json.dumps(audit, indent=1, default=float))
(OUT / 'step6_summary.json').write_text(json.dumps(summary, indent=1, default=float))

# ---------------------------------------------------------------- report
L = ['# Next step 6: the cost model and accuracy against power', '',
     'Assumptions (low / central / high): ' + '; '.join(f"{k} {', '.join(f'{C.ASSUME[a][k]:.3g}' for a in ('low', 'central', 'high'))}"
                                                       for k in C.ASSUME['central']), '',
     f"Cycle costs: {json.dumps(C.CYC)}", '', '## Cycles per sample of each block', '',
     '| Block | ops | special | cycles/sample | uW at 4096 Hz | uW at 250 Hz |', '|---|---|---|---|---|---|']
for name in BT.block.unique():
    a4 = BT[(BT.block == name) & (BT.fs == 4096)].iloc[0]
    a2 = BT[(BT.block == name) & (BT.fs == 250)].iloc[0]
    cyc = f'{a4.cycles_per_sample:.0f}' if abs(a4.cycles_per_sample - a2.cycles_per_sample) < 1e-9 else f'{a4.cycles_per_sample:.1f} / {a2.cycles_per_sample:.1f}'
    L.append(f'| {name} | {a4.ops} | {a4.special} | {cyc} | {a4.uW_central:.2f} | {a2.uW_central:.2f} |')
L += ['', '## Key cohort configurations (34 hemispheres; central assumptions, uW)', '',
      '| Configuration | Accuracy | Pulses/s | Coverage | Compute | Sensing | Stimulation | Total | uJ per on-target pulse | low / high E_on |',
      '|---|---|---|---|---|---|---|---|---|---|']
for kk, v in summary['key'].items():
    L.append(f"| {kk} | {v['acc']:.1f} | {v['pps']:.2f} | {100 * v['cov']:.0f}% | {v['central_compute']:.2f} | {v['central_sensing']:.2f} | "
             f"{v['central_stim']:.2f} | {v['central_total']:.2f} | {v['central_E_on']:.2f} | {v['low_E_on']:.2f} / {v['high_E_on']:.2f} |")
L += ['', '## Best configuration at each burst-coverage floor (central)', '']
for fl_, v in floors.items():
    b, c = v['best'], v['cheapest']
    L.append(f"- coverage >= {float(fl_):.0%}: most accurate {b['dev']} {b['curve']} Q{b['q']:g} k{b['k']} {b['acc']:.1f}% at {b['central_total']:.1f} uW "
             f"(cov {100 * b['cov']:.0f}%); cheapest {c['dev']} {c['curve']} Q{c['q']:g} k{c['k']} {c['acc']:.1f}% at {c['central_total']:.1f} uW")
L += ['', '## Three-objective front (accuracy up, coverage up, power down; central)', '']
for r in summary['front3_central']:
    L.append(f"- {r['dev']} {r['curve']} Q{r['q']:g} k{r['k']}: {r['acc']:.1f}%, cov {100 * r['cov']:.0f}%, {r['pps']:.2f}/s, {r['central_total']:.2f} uW")
L += ['', '## Sensitivity', '']
for name, out in sens.items():
    L.append(f'- {name}: ' + '; '.join(f"{k} {v['total_uW']:.1f} uW (stim {100 * v['stim_share']:.0f}%, compute {100 * v['compute_share']:.0f}%, "
                                        f"{v['E_on_uJ']:.2f} uJ/on-target)" for k, v in out.items()))
L += ['', '## Review chains (pilot rows; compute at zero pulses, central)', '']
for k, v in lev.items():
    L.append(f"- {k}: {v['cycles_per_s'] / 1e3:.0f} k cycles/s, ADC {v['adc_fs']} Hz, {v['compute_uW_at_0pps']:.2f} uW")
L += ['', '## Checks', '', '```', json.dumps(audit, indent=1, default=float), '```']
(OUT / 'STEP6_NEXT.md').write_text('\n'.join(L), encoding='utf-8')
print('\n'.join(L[:120]))
