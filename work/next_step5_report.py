"""Tables for next step 5 from results/next/step5/items -> STEP5_NEXT.md, step5_curves.csv, step5_summary.json,
step5_audit.json and the figure's rows (figure/chart5_rows.csv).

Cohort = the 34 hemispheres of step 3 (the pilots dataset1, patient2, patient2L are reported apart, never pooled).
Per gate curve (one rule on one envelope, swept over first-half percentiles Q) and device:
  cohort means of second-half accuracy (% within +/-45 deg), pulses/s, burst coverage, share of pulses inside truth
  bursts, share of the second half with the gate open;
  accuracy at MATCHED burst coverage (and at matched pulses/s): each hemisphere's curve is interpolated linearly
  between its two Q points that bracket the level (no extrapolation: a hemisphere whose curve does not reach the level
  drops out of that comparison, and the n is reported); differences between gates are paired within hemispheres.
Intervals: two-stage bootstrap (patients with replacement, then each hemisphere's own 4 s block-bootstrap draw of
accuracy; the coverage / pulse-rate positions of the Q points are held at their point values), as in step 3.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nextlib as NL  # noqa: E402

R = NL.RES / 'next' / 'step5'
IT = R / 'items'
FIG = R / 'figure'
FIG.mkdir(parents=True, exist_ok=True)
R3 = NL.RES / 'next' / 'step3'
Q = [25, 50, 65, 75, 85, 90, 95]
CURVES = {'sync250': ['fixed/nro', 'run10/nro', 'run30/nro', 'hyst/nro', 'minlen/nro', 'rise/nro', 'fixed/hil', 'fixed/rlp',
                      'fixed/snr', 'oracle'],
          'ref4096': ['fixed/nro', 'run30/nro', 'hyst/nro', 'oracle']}
COV_LEVELS = [0.6, 0.7, 0.8, 0.9]
PPS_LEVELS = [2.0, 4.0, 6.0, 8.0]
NR = 2000
rng = np.random.default_rng(2026)

H = [h for h in json.loads((R3 / 'cohort_hemis.json').read_text())['hemis'] if h['included']]
HID = [h['id'] for h in H]
SUB = {h['id']: h['sub'] for h in H}
PILOTS = ['dataset1', 'patient2', 'patient2L']

rows, boots, metas = {}, {}, {}
for iid in PILOTS + HID:
    d = pd.read_csv(IT / f'{iid}_rows.csv')
    B = np.load(IT / f'{iid}_boot.npy').astype(float)
    assert B.shape == (NR, len(d))
    rows[iid], boots[iid] = d, B
    metas[iid] = json.loads((IT / f'{iid}_meta.json').read_text())


def col(iid, dev, curve, q):
    d = rows[iid]
    i = d.index[(d.dev == dev) & (d.curve == curve) & (d.q == q)]
    assert len(i) == 1, (iid, dev, curve, q)
    return int(i[0])


def curve_arrays(iid, dev, curve):
    """point values and bootstrap draws of one curve: x positions (coverage, pps) and accuracy over Q"""
    d, B = rows[iid], boots[iid]
    idx = [col(iid, dev, curve, q) for q in Q]
    return dict(cov=d.burst_coverage.values[idx], pps=d.pulses_per_s.values[idx], acc=d.all_acc45.values[idx], accB=B[:, idx])


def at_level(x, acc, accB, level):
    """accuracy where the curve x(Q) crosses level, interpolated between the bracketing Q points (x falls with Q);
    NaN when no adjacent pair brackets the level"""
    for i in range(len(x) - 1):
        a, b = x[i], x[i + 1]
        if (a >= level >= b) and a != b:
            w = (a - level) / (a - b)
            return acc[i] + w * (acc[i + 1] - acc[i]), accB[:, i] + w * (accB[:, i + 1] - accB[:, i])
        if a == level:
            return acc[i], accB[:, i]
    if x[-1] == level:
        return acc[-1], accB[:, -1]
    return np.nan, np.full(accB.shape[0], np.nan)


subs = sorted(set(SUB.values()))
by_sub = {s: [i for i, h in enumerate(HID) if SUB[h] == s] for s in subs}
PICK = [np.array([i for s in rng.choice(len(subs), size=len(subs)) for i in by_sub[subs[s]]]) for _ in range(NR)]
JDRAW = rng.integers(NR, size=NR)


def cohort(vals, valsB):
    """mean over hemispheres (NaN dropped) and its two-stage bootstrap interval; vals (H,), valsB (H, NR)"""
    m = float(np.nanmean(vals))
    bb = np.array([np.nanmean(valsB[PICK[r], JDRAW[r]]) for r in range(NR)])
    return m, float(np.nanpercentile(bb, 2.5)), float(np.nanpercentile(bb, 97.5))


summary, lines = {}, []
# ---------------------------------------------------------------- per-Q cohort means
recs = []
for dev, curves in CURVES.items():
    for curve in ['none'] + curves:
        for q in ([100.0] if curve == 'none' else Q):
            ii = [col(h, dev, curve, q) for h in HID]
            v = np.array([rows[h].all_acc45.values[i] for h, i in zip(HID, ii)])
            vB = np.array([boots[h][:, i] for h, i in zip(HID, ii)])
            m, lo, hi = cohort(v, vB)
            g = lambda c: float(np.mean([rows[h][c].values[i] for h, i in zip(HID, ii)]))  # noqa: E731
            recs.append(dict(dev=dev, curve=curve, q=q, n=len(HID), acc=m, lo=lo, hi=hi, pps=g('pulses_per_s'),
                             cov=g('burst_coverage'), inburst=g('inburst_frac'), open=g('open_frac'), sd=g('all_sd'),
                             signed=g('all_signed')))
C = pd.DataFrame(recs)
C.to_csv(R / 'step5_curves.csv', index=False)

# ---------------------------------------------------------------- matched coverage / pulse rate
def matched(dev, curve, xname, level):
    v, vB = [], []
    for h in HID:
        a = curve_arrays(h, dev, curve)
        p, pB = at_level(a[xname], a['acc'], a['accB'], level)
        v.append(p)
        vB.append(pB)
    return np.array(v), np.array(vB)


M = []
for xname, levels in (('cov', COV_LEVELS), ('pps', PPS_LEVELS)):
    for dev, curves in CURVES.items():
        base = {lv: matched(dev, 'fixed/nro', xname, lv) for lv in levels}
        for curve in curves:
            for lv in levels:
                v, vB = matched(dev, curve, xname, lv)
                b, bB = base[lv]
                ok = ~np.isnan(v)
                m, lo, hi = cohort(v, vB) if ok.any() else (np.nan, np.nan, np.nan)
                both = ok & ~np.isnan(b)
                dv, dvB = np.where(both, v - b, np.nan), np.where(both[:, None], vB - bB, np.nan)
                dm, dlo, dhi = cohort(dv, dvB) if both.any() else (np.nan, np.nan, np.nan)
                M.append(dict(x=xname, level=lv, dev=dev, curve=curve, n=int(ok.sum()), acc=m, lo=lo, hi=hi, n_paired=int(both.sum()),
                              d_fixed=dm, d_lo=dlo, d_hi=dhi))
MM = pd.DataFrame(M)
MM.to_csv(R / 'step5_matched.csv', index=False)

# 4096 - 250 at matched coverage, per curve run on both
D4 = []
for curve in CURVES['ref4096']:
    for lv in COV_LEVELS:
        a, aB = matched('ref4096', curve, 'cov', lv)
        b, bB = matched('sync250', curve, 'cov', lv)
        both = ~np.isnan(a) & ~np.isnan(b)
        dm, dlo, dhi = cohort(np.where(both, a - b, np.nan), np.where(both[:, None], aB - bB, np.nan))
        D4.append(dict(curve=curve, level=lv, n=int(both.sum()), d=dm, lo=dlo, hi=dhi))
D4 = pd.DataFrame(D4)

# best causal gate vs the oracle at matched coverage (sync250)
OG = []
for curve in [c for c in CURVES['sync250'] if c != 'oracle']:
    for lv in COV_LEVELS:
        a, aB = matched('sync250', 'oracle', 'cov', lv)
        b, bB = matched('sync250', curve, 'cov', lv)
        both = ~np.isnan(a) & ~np.isnan(b)
        if both.sum() == 0:
            continue
        dm, dlo, dhi = cohort(np.where(both, a - b, np.nan), np.where(both[:, None], aB - bB, np.nan))
        OG.append(dict(curve=curve, level=lv, n=int(both.sum()), oracle_minus=dm, lo=dlo, hi=dhi))
OG = pd.DataFrame(OG)

# ---------------------------------------------------------------- gate open fraction in the second half (drift test)
OF = []
for iid in PILOTS + HID:
    d = rows[iid]
    rec = dict(item=iid, kind='pilot' if iid in PILOTS else 'hemi')
    for dev in ('sync250', 'ref4096'):
        for curve in ('fixed/nro', 'run10/nro', 'run30/nro'):
            if curve not in CURVES[dev]:
                continue
            rec[f'{dev}|{curve}'] = float(d.open_frac.values[col(iid, dev, curve, 75)])
        mt = metas[iid][dev]
        rec[f'{dev}|sense_fixed_2nd'] = float(mt['sense_open_frac_2nd']['nro']['75'])
        rec[f'{dev}|sense_fixed_1st'] = float(mt['sense_open_frac_1st']['nro']['75'])
    OF.append(rec)
OF = pd.DataFrame(OF)
OF.to_csv(R / 'step5_open_fraction.csv', index=False)

# ---------------------------------------------------------------- checks
audit = {}
chk = {dev: {k: max(abs(metas[h][dev]['check'][k]) for h in HID) for k in metas[HID[0]][dev]['check']} for dev in CURVES}
audit['vs_step3_max_abs_diff_hemis'] = chk
audit['pilot_handling_chosen_here'] = {p: {dev: metas[p][dev]['handling'] for dev in CURVES} for p in PILOTS}
audit['seeds'] = all(metas[h['id']][dev]['seed0'] == 900000 + 10000 * h['index'] + 1000 * {'ref4096': 0, 'sync250': 1}[dev]
                     for h in H for dev in CURVES)
audit['first_half_open_frac_nro_Q75'] = dict(min=float(OF['sync250|sense_fixed_1st'].min()), max=float(OF['sync250|sense_fixed_1st'].max()))
audit['every_curve_has_all_hemis'] = bool((C.n == len(HID)).all())
audit['n_hemis'], audit['n_patients'] = len(HID), len(subs)
audit['oracle_coverage_q_le_75_min'] = float(min(rows[h].burst_coverage.values[col(h, dev, 'oracle', q)] for h in HID for dev in CURVES
                                                 for q in (25, 50, 65, 75)))
audit['scored_second_half_only'] = 'asserted per run in next_step5.score (test.t.min() >= split)'
audit['n_bursts_min_max'] = [int(min(metas[h]['n_bursts'] for h in HID)), int(max(metas[h]['n_bursts'] for h in HID))]
audit['n_blocks_min_max'] = [int(min(metas[h]['n_blocks'] for h in HID)), int(max(metas[h]['n_blocks'] for h in HID))]
audit['minutes_total'] = float(sum(metas[h]['minutes'] for h in PILOTS + HID))
(R / 'step5_audit.json').write_text(json.dumps(audit, indent=1, default=float))

# ---------------------------------------------------------------- report
def fmt(m, lo, hi, sign=False):
    s = '+' if sign else ''
    return f'{m:{s}.1f} [{lo:{s}.1f}, {hi:{s}.1f}]'


lines = ['# Next step 5: gating, accuracy against coverage', '',
         f'{len(HID)} hemispheres from {len(subs)} patients (step 3); pilots apart. Second-half accuracy (% within +/-45 deg),',
         'cohort means with 95% two-stage bootstrap intervals.', '',
         '## Per gate at Q75 (and the ungated run)', '',
         '| Device | Gate | Accuracy | Pulses/s | Burst coverage | In-burst pulses | Gate open (2nd half) |', '|---|---|---|---|---|---|---|']
for dev, curves in CURVES.items():
    for curve in ['none'] + curves:
        r = C[(C.dev == dev) & (C.curve == curve) & (C.q == (100.0 if curve == 'none' else 75.0))].iloc[0]
        lines.append(f"| {dev} | {curve} | {fmt(r['acc'], r['lo'], r['hi'])} | {r['pps']:.1f} | {100 * r['cov']:.0f}% | {100 * r['inburst']:.0f}% | {100 * r['open']:.0f}% |")
lines += ['', '## Accuracy at matched burst coverage (gate minus fixed/nro, paired)', '',
          '| Device | Gate | ' + ' | '.join(f'cov {int(100 * lv)}%' for lv in COV_LEVELS) + ' |', '|---|---|' + '---|' * len(COV_LEVELS)]
for dev, curves in CURVES.items():
    for curve in curves:
        cells = []
        for lv in COV_LEVELS:
            r = MM[(MM.x == 'cov') & (MM.level == lv) & (MM.dev == dev) & (MM.curve == curve)].iloc[0]
            if curve == 'fixed/nro':
                cells.append(f'{r.acc:.1f} (n {r.n})' if r.n else 'n/a')
            else:
                cells.append(f'{r.acc:.1f}, {fmt(r.d_fixed, r.d_lo, r.d_hi, True)} (n {r.n_paired})' if r.n_paired else 'n/a')
        lines.append(f'| {dev} | {curve} | ' + ' | '.join(cells) + ' |')
lines += ['', '## Accuracy at matched pulse rate (gate minus fixed/nro, paired)', '',
          '| Device | Gate | ' + ' | '.join(f'{lv:.0f}/s' for lv in PPS_LEVELS) + ' |', '|---|---|' + '---|' * len(PPS_LEVELS)]
for dev, curves in CURVES.items():
    for curve in curves:
        cells = []
        for lv in PPS_LEVELS:
            r = MM[(MM.x == 'pps') & (MM.level == lv) & (MM.dev == dev) & (MM.curve == curve)].iloc[0]
            if curve == 'fixed/nro':
                cells.append(f'{r.acc:.1f} (n {r.n})' if r.n else 'n/a')
            else:
                cells.append(f'{r.acc:.1f}, {fmt(r.d_fixed, r.d_lo, r.d_hi, True)} (n {r.n_paired})' if r.n_paired else 'n/a')
        lines.append(f'| {dev} | {curve} | ' + ' | '.join(cells) + ' |')
lines += ['', '## Oracle minus each causal gate at matched coverage (sync250)', '']
for curve in OG.curve.unique():
    o = OG[OG.curve == curve]
    lines.append(f'- {curve}: ' + '; '.join(f'cov {int(100 * r.level)}% {fmt(r.oracle_minus, r.lo, r.hi, True)} (n {r.n})' for r in o.itertuples()))
lines += ['', '## 4096 Hz minus 250 Hz at matched coverage', '']
for curve in D4.curve.unique():
    o = D4[D4.curve == curve]
    lines.append(f'- {curve}: ' + '; '.join(f'cov {int(100 * r.level)}% {fmt(r.d, r.lo, r.hi, True)} (n {r.n})' for r in o.itertuples()))
lines += ['', '## Gate open in the second half at Q75 (25% expected if the first half carries over)', '']
for iid in PILOTS:
    r = OF[OF.item == iid].iloc[0]
    lines.append(f"- {iid}: fixed {100 * r['sync250|fixed/nro']:.0f}%, running 10 s {100 * r['sync250|run10/nro']:.0f}%, "
                 f"running 30 s {100 * r['sync250|run30/nro']:.0f}% (sensing only, fixed: {100 * r['sync250|sense_fixed_2nd']:.0f}%)")
hh = OF[OF.kind == 'hemi']
for c in ('sync250|fixed/nro', 'sync250|run10/nro', 'sync250|run30/nro', 'sync250|sense_fixed_2nd'):
    v = hh[c].values
    lines.append(f'- cohort {c}: median {100 * np.median(v):.0f}%, range {100 * v.min():.0f}-{100 * v.max():.0f}%, '
                 f'mean |open - 25%| {100 * np.mean(np.abs(v - 0.25)):.1f} points, outside 15-35%: {int(np.sum((v < 0.15) | (v > 0.35)))} of {len(v)}')
lines += ['', '## Pilots (each its own recording; not pooled)', '']
for iid in PILOTS:
    d = rows[iid]
    for dev in CURVES:
        parts = []
        for curve in ['none'] + CURVES[dev]:
            q = 100.0 if curve == 'none' else 75.0
            r = d.iloc[col(iid, dev, curve, q)]
            parts.append(f'{curve} {r.all_acc45:.1f}% {r.pulses_per_s:.1f}/s cov {100 * r.burst_coverage:.0f}%')
        lines.append(f'- {iid} {dev} (Q75): ' + '; '.join(parts))
lines += ['', '## Checks', '', '```', json.dumps(audit, indent=1, default=float), '```']
(R / 'STEP5_NEXT.md').write_text('\n'.join(lines), encoding='utf-8')

summary = dict(curves=C.to_dict('records'), matched=MM.to_dict('records'), d4096=D4.to_dict('records'), oracle_gap=OG.to_dict('records'),
               open_fraction=OF.to_dict('records'), audit=audit)
(R / 'step5_summary.json').write_text(json.dumps(summary, indent=1, default=float))

# figure rows: cohort means of the curves (accuracy vs coverage), with the ungated point
fr = C[['dev', 'curve', 'q', 'acc', 'lo', 'hi', 'pps', 'cov', 'inburst', 'open']].copy()
fr['cov'] = 100 * fr['cov']
fr['inburst'] = 100 * fr['inburst']
fr['open'] = 100 * fr['open']
fr.round(2).to_csv(FIG / 'chart5_rows.csv', index=False)
print('\n'.join(lines[:80]))
