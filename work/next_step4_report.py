"""Tables for next step 4 from results/next/step4/items (budget, blank, truth, scaledrun, terms, done)
-> STEP4_NEXT.md, step4_summary.json and the long tables step4_budget_all.csv, step4_blank_all.csv, step4_truth_all.csv"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.stats as st

W = Path(__file__).resolve().parent
R = W.parent / 'results' / 'next' / 'step4'
I = R / 'items'
R3 = W.parent / 'results' / 'next' / 'step3'
H = [h for h in json.loads((R3 / 'cohort_hemis.json').read_text())['hemis'] if h['included']]
HID = [h['id'] for h in H]
SC = ['dataset1_1c', 'scaled25_1c', 'scaled30_1c']
ALL = HID + SC
missing = [i for i in ALL if not (I / f'{i}_done.json').exists()]
if missing:
    sys.exit(f'missing items: {missing}')
kind = {i: ('hemi' if i in HID else 'scaled') for i in ALL}
B = pd.concat([pd.read_csv(I / f'{i}_budget.csv').assign(kind=kind[i]) for i in ALL], ignore_index=True)
BL = pd.concat([pd.read_csv(I / f'{i}_blank.csv').assign(kind=kind[i]) for i in ALL], ignore_index=True)
TR = pd.concat([pd.read_csv(I / f'{i}_truth.csv').assign(kind=kind[i]) for i in ALL], ignore_index=True)
SR = pd.concat([pd.read_csv(I / f'{i}_scaledrun.csv') for i in SC], ignore_index=True)
DONE = {i: json.loads((I / f'{i}_done.json').read_text()) for i in ALL}
S3 = {i: pd.read_csv(R3 / 'hemi' / f'{i}_rows.csv') for i in HID}
rng = np.random.default_rng(2026)
summary, lines = {}, []


def boot_mean(v, n=4000):
    v = np.asarray(v, float)
    m = v[rng.integers(len(v), size=(n, len(v)))].mean(axis=1)
    return float(v.mean()), float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


def slope(x, y):
    return float(np.polyfit(np.asarray(x, float), np.asarray(y, float), 1)[0])


def boot_slope(x, y, n=4000):
    x, y = np.asarray(x, float), np.asarray(y, float)
    idx = rng.integers(len(x), size=(n, len(x)))
    s = [np.polyfit(x[i], y[i], 1)[0] for i in idx]
    return slope(x, y), float(np.percentile(s, 2.5)), float(np.percentile(s, 97.5))


def f1(t):
    return f'{t[0]:+.2f} [{t[1]:+.2f}, {t[2]:+.2f}]'


# ------------------------------------------------------------------ audit of the item runs
aud = dict(n_items=len(ALL), kalman_transparent_max=max(v for d in DONE.values() for v in d['kalman_transparent_max_diff'].values() if v is not None),
           budget_equals_step3_max=max(d.get('budget_rows_equal_step3_max_diff', 0.0) for d in DONE.values()),
           budget_rows=int(len(B)), blank_rows=int(len(BL)), truth_rows=int(len(TR)))
for i in HID:                                   # same handling and centre as step 3
    b = B[B.item == i]
    s3 = S3[i][S3[i].gate.isna() & S3[i].chosen]
    for r in b.itertuples():
        o = s3[(s3.label == r.dev) & (s3.art == r.art)]
        assert len(o) == 1 and o.handling.iloc[0] == r.handling, (i, r.dev, r.art)
    assert abs(b.fc.iloc[0] - H[HID.index(i)]['f1']) == 0
    t = TR[TR.item == i]
    assert len(t) == 2 * 3 * 2 and set(t.truth_hb) == {1.5, 4.0}
    bl = BL[BL.item == i]
    assert len(bl) == 3 * 10 and (bl.label == 'sync250').all()
summary['audit'] = aud

# ------------------------------------------------------------------ part A: the budget against beta frequency
TERMS = ['quant', 'delay', 'NRO', 'art_blank', 'FE', 'BP250', 'bandpass', 'total']
PRED = ['quant', 'delay', 'FE', 'BP250', 'bandpass']
NAME = dict(quant='trigger quantization (one decision per sample)', delay='one-sample decision-to-pulse delay',
            NRO='NRO estimate vs its input', art_blank='artifact handling (subtraction + bridging)',
            FE='front end: anti-alias low-passes + 1 Hz high-passes', BP250='bandpass redesigned at 250 Hz',
            bandpass='causal bandpass vs zero-phase truth (drift-to-spread)', total='total error')
Bh = B[B.kind == 'hemi']
lines += ['# Next step 4: the error budget on the cohort, across beta frequency', '',
          f"Items: {len(HID)} cohort hemispheres (step 3's scenarios, seeds and first-half choices) and dataset1 with its time-scaled "
          'copies on one centre. Per-pulse error of every second-half pulse split into terms that add up exactly; predictions from '
          'formulas, filter responses and the FIRST-half spectrum only.', '']
for art in ('off', 'cont'):
    lines += [f"## Budget, {'no artifact' if art == 'off' else 'with the artifact (subtraction + the first-half window)'} "
              '(cohort means of each hemisphere\'s circular mean / SD, degrees)', '',
              '| Term | 4096 Hz mean | 4096 Hz SD | 250 Hz mean | 250 Hz SD | 250 Hz predicted mean | 250 Hz predicted SD | '
              '250 Hz mean vs beta (deg/Hz), measured / predicted | 250 Hz SD vs beta (deg/Hz), measured / predicted | largest |measured - predicted| SD, 250 Hz |',
              '|---|---|---|---|---|---|---|---|---|---|']
    for term in TERMS:
        cells = []
        for dev in ('ref4096', 'sync250'):
            d = Bh[(Bh.dev == dev) & (Bh.art == art)]
            cells += [f'{d[term + "_mean"].mean():+.1f}', f'{d[term + "_sd"].mean():.1f}']
        d = Bh[(Bh.dev == 'sync250') & (Bh.art == art)]
        if term in PRED:
            pm, ps = d[term + '_pred_mean'], d[term + '_pred_sd']
            cells += [f'{pm.mean():+.1f}', f'{ps.mean():.1f}',
                      f'{slope(d.fc, d[term + "_mean"]):+.2f} / {slope(d.fc, pm):+.2f}',
                      f'{slope(d.fc, d[term + "_sd"]):+.2f} / {slope(d.fc, ps):+.2f}',
                      f'{np.max(np.abs(d[term + "_sd"] - ps)):.1f}']
            summary[f'budget|{art}|{term}'] = dict(mean=float(d[term + '_mean'].mean()), sd=float(d[term + '_sd'].mean()),
                                                   pred_mean=float(pm.mean()), pred_sd=float(ps.mean()),
                                                   slope_mean=slope(d.fc, d[term + '_mean']), slope_pred_mean=slope(d.fc, pm),
                                                   slope_sd=slope(d.fc, d[term + '_sd']), slope_pred_sd=slope(d.fc, ps),
                                                   max_abs_sd_err=float(np.max(np.abs(d[term + '_sd'] - ps))),
                                                   max_abs_mean_err=float(np.max(np.abs(d[term + '_mean'] - pm))),
                                                   r_sd=float(np.corrcoef(d[term + '_sd'], ps)[0, 1]) if ps.std() > 0 else None)
        else:
            cells += ['', '', f'{slope(d.fc, d[term + "_mean"]):+.2f} / -', f'{slope(d.fc, d[term + "_sd"]):+.2f} / -', '']
            summary[f'budget|{art}|{term}'] = dict(mean=float(d[term + '_mean'].mean()), sd=float(d[term + '_sd'].mean()),
                                                   slope_mean=slope(d.fc, d[term + '_mean']), slope_sd=slope(d.fc, d[term + '_sd']))
        lines.append(f'| {NAME[term]} | ' + ' | '.join(cells) + ' |')
    lines.append('')
# accuracy against the term SDs: which terms move with beta frequency
d_off = Bh[(Bh.dev == 'sync250') & (Bh.art == 'off')].set_index('item')
d_on = Bh[(Bh.dev == 'sync250') & (Bh.art == 'cont')].set_index('item')
rho_tot = st.spearmanr(d_off.fc, d_off.total_sd)
summary['total_sd_vs_fc_off'] = dict(rho=float(rho_tot.statistic), p=float(rho_tot.pvalue), slope=slope(d_off.fc, d_off.total_sd))
summary['bandpass_sd_vs_fc_off'] = dict(rho=float(st.spearmanr(d_off.fc, d_off.bandpass_sd).statistic), slope=slope(d_off.fc, d_off.bandpass_sd))
summary['art_sd_vs_fc'] = dict(rho=float(st.spearmanr(d_on.fc, d_on.art_blank_sd).statistic), p=float(st.spearmanr(d_on.fc, d_on.art_blank_sd).pvalue),
                               slope=slope(d_on.fc, d_on.art_blank_sd))
# the 250 Hz penalty explained: quant + delay
q4, q2 = Bh[(Bh.dev == 'ref4096') & (Bh.art == 'off')].set_index('item'), d_off
summary['quant_sd_250_minus_4096'] = boot_mean((q2.quant_sd - q4.quant_sd).values)
lines += [f"- Total error SD at 250 Hz without the artifact vs beta peak: slope {summary['total_sd_vs_fc_off']['slope']:+.2f} deg/Hz, "
          f"Spearman {summary['total_sd_vs_fc_off']['rho']:+.2f} (p {summary['total_sd_vs_fc_off']['p']:.2f}); bandpass term slope "
          f"{summary['bandpass_sd_vs_fc_off']['slope']:+.2f} deg/Hz.",
          f"- Artifact term SD vs beta peak: slope {summary['art_sd_vs_fc']['slope']:+.2f} deg/Hz, Spearman {summary['art_sd_vs_fc']['rho']:+.2f} "
          f"(p {summary['art_sd_vs_fc']['p']:.3f}).", '']

# ------------------------------------------------------------------ part B: bridged fraction
BLh = BL.copy()
base = BLh[(BLh.art == 'off') & (BLh.width_ms == 0)].set_index(['item', 'k']).all_acc45
BLh['cost'] = [base[(r.item, r.k)] - r.all_acc45 for r in BLh.itertuples()]
BLh['family'] = np.where(BLh.art == 'off', 'bridging only (no artifact, window from the flag)', 'artifact: subtraction + window from the pulse')
BLh['fc'] = BLh.fc_device
fit_rows = []


def ols(df, cols):
    X = np.column_stack([np.ones(len(df))] + [df[c].values for c in cols])
    y = df.cost.values
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    res = y - X @ beta
    r2 = 1 - np.sum(res ** 2) / np.sum((y - y.mean()) ** 2)
    return beta, float(r2), float(np.sqrt(np.mean(res ** 2)))


def cluster_boot(df, cols, n=2000):
    items = df.item.unique()
    groups = {i: df[df.item == i] for i in items}
    out = []
    for _ in range(n):
        pick = rng.choice(items, len(items))
        out.append(ols(pd.concat([groups[i] for i in pick]), cols)[0])
    out = np.array(out)
    return np.percentile(out, 2.5, axis=0), np.percentile(out, 97.5, axis=0)


lines += ['## Does the bridged fraction explain the cost? (sync250, k = 1, 2, 3)', '',
          'cost = accuracy with nothing bridged and no artifact (same k) minus accuracy of the row; bridged fraction = pulses/s x bridged '
          'samples per pulse / 250. Linear fits over all items, k and windows; intervals from a bootstrap over items.', '',
          '| Rows | Model | R^2 | RMS residual (points) | coefficients [95%] |', '|---|---|---|---|---|']
for fam_key, fam in (('noart', BLh[(BLh.art == 'off') & (BLh.width_ms > 0)]), ('art', BLh[BLh.art == 'cont'])):
    for cols in (['bridged_fraction'], ['bridged_fraction', 'fc'], ['bridged_fraction', 'fc', 'k']):
        dd = fam[fam.kind == 'hemi']
        beta, r2, rms = ols(dd, cols)
        lo, hi = cluster_boot(dd, cols, 1000)
        names = ['intercept'] + cols
        coef = ', '.join(f'{nm} {b:+.2f} [{l:+.2f}, {h:+.2f}]' for nm, b, l, h in zip(names, beta, lo, hi))
        lines.append(f"| {fam.family.iloc[0]} ({len(dd)} rows) | cost ~ {' + '.join(cols)} | {r2:.2f} | {rms:.2f} | {coef} |")
        summary[f'blank|{fam_key}|' + '+'.join(cols)] = dict(r2=r2, rms=rms, coef=dict(zip(names, map(float, beta))),
                                                            lo=dict(zip(names, map(float, lo))), hi=dict(zip(names, map(float, hi))), n=len(dd))
lines.append('')
# the artifact's own cost beyond bridging at the same bridged fraction
noart = BLh[(BLh.art == 'off') & (BLh.width_ms > 0) & (BLh.kind == 'hemi')]
art = BLh[(BLh.art == 'cont') & (BLh.kind == 'hemi')]
b_na, _, _ = ols(noart, ['bridged_fraction'])
art_excess = art.cost - (b_na[0] + b_na[1] * art.bridged_fraction)
summary['art_excess_over_bridging'] = boot_mean(art.groupby('item').apply(lambda g: (g.cost - (b_na[0] + b_na[1] * g.bridged_fraction)).mean(), include_groups=False).values)
lines += [f"- The artifact rows cost {summary['art_excess_over_bridging'][0]:+.1f} points [{summary['art_excess_over_bridging'][1]:+.1f}, "
          f"{summary['art_excess_over_bridging'][2]:+.1f}] more than bridging alone at the same bridged fraction (cohort mean of each hemisphere's mean residual).", '']
for i in ('dataset1_1c',):
    g = BLh[(BLh.item == i) & (BLh.k == 1)]
    lines.append(f'- {i}, k = 1: ' + ', '.join(f'{r.handling} {r.all_acc45:.1f}% at {100 * r.bridged_fraction:.0f}% bridged' for r in g.itertuples()))
lines.append('')

# ------------------------------------------------------------------ part C: truth bands
lines += ['## Truth band: +/-1.5 and +/-4 Hz next to step 3\'s +/-2.5 Hz (gate none, cohort means)', '',
          '| Truth band | Artifact | 4096 Hz | 250 Hz on flag | 250 Hz scheduled | 250 on flag - 4096 [95%] | accuracy vs beta at 250 on flag (pts/Hz) [95%] |',
          '|---|---|---|---|---|---|---|']
acc = {}
for i in HID:
    s3 = S3[i][S3[i].gate.isna() & S3[i].chosen]
    for r in s3.itertuples():
        acc[(i, 2.5, r.label, r.art)] = r.all_acc45
    for r in TR[TR.item == i].itertuples():
        acc[(i, r.truth_hb, r.label, r.art)] = r.all_acc45
fcs = np.array([H[HID.index(i)]['f1'] for i in HID])
for hb in (1.5, 2.5, 4.0):
    for art_ in ('off', 'cont'):
        v = {dv: np.array([acc[(i, hb, dv, art_)] for i in HID]) for dv in ('ref4096', 'sync250', 'sched250')}
        dif = boot_mean(v['sync250'] - v['ref4096'])
        sl = boot_slope(fcs, v['sync250'])
        summary[f'truth|{hb}|{art_}'] = dict(ref4096=float(v['ref4096'].mean()), sync250=float(v['sync250'].mean()), sched250=float(v['sched250'].mean()),
                                            sync_minus_ref=dif, slope_sync=sl,
                                            rho_sync=float(st.spearmanr(fcs, v['sync250']).statistic))
        lines.append(f"| +/-{hb} Hz | {'none' if art_ == 'off' else 'balanced, 4 ms'} | {v['ref4096'].mean():.1f} | {v['sync250'].mean():.1f} | "
                     f"{v['sched250'].mean():.1f} | {dif[0]:+.1f} [{dif[1]:+.1f}, {dif[2]:+.1f}] | {f1(sl)} |")
lines.append('')

# ------------------------------------------------------------------ part D: time-scaled copies on one centre
E4 = pd.read_csv(W.parent / 'results' / 'step5' / 'E4_highbeta.csv')
lines += ['## Time-scaled copies of dataset1 on one centre (truth and device at the first-half peak, both bands scaled with the copy)', '',
          '| Copy | first-half peak (Hz) | 4096 Hz no artifact | 250 Hz on flag no artifact | 4096 Hz artifact | 250 Hz on flag artifact | 250 scheduled artifact | step 5 (two centres, fixed bands): 4096 / 250 on flag, no artifact |',
          '|---|---|---|---|---|---|---|---|']
for i, base_ in zip(SC, ('dataset1', 'scaled25', 'scaled30')):
    g = SR[(SR.item == i) & SR.chosen]
    val = {(r.label, r.art): (r.all_acc45, r.handling) for r in g.itertuples()}
    e4 = E4[(E4.scenario == base_) & (E4.art == 'off')].set_index('label').all_acc45
    summary[f'scaled|{i}'] = dict(fc=float(g.fc_device.iloc[0]), **{f'{k[0]}|{k[1]}': float(v[0]) for k, v in val.items()},
                                  step5_ref_off=float(e4['ref4096']), step5_sync_off=float(e4['sync250']))
    lines.append(f"| {i} | {g.fc_device.iloc[0]:.1f} | {val[('ref4096', 'off')][0]:.1f} | {val[('sync250', 'off')][0]:.1f} | "
                 f"{val[('ref4096', 'cont')][0]:.1f} ({val[('ref4096', 'cont')][1]}) | {val[('sync250', 'cont')][0]:.1f} ({val[('sync250', 'cont')][1]}) | "
                 f"{val[('sched250', 'cont')][0]:.1f} ({val[('sched250', 'cont')][1]}) | {e4['ref4096']:.1f} / {e4['sync250']:.1f} |")
lines.append('')
# budget of the scaled copies
bs = B[(B.kind == 'scaled') & (B.dev == 'sync250') & (B.art == 'off')].set_index('item')
lines.append('Budget of the copies at 250 Hz, no artifact (SD, deg): ' + '; '.join(
    f"{i}: quant {bs.loc[i, 'quant_sd']:.1f} (pred {bs.loc[i, 'quant_pred_sd']:.1f}), bandpass {bs.loc[i, 'bandpass_sd']:.1f} (pred {bs.loc[i, 'bandpass_pred_sd']:.1f}), "
    f"total {bs.loc[i, 'total_sd']:.1f}" for i in SC))
lines += ['', '## Checks', '',
          f"- {len(ALL)} items complete; budget accuracies equal step 3's rows (largest difference {aud['budget_equals_step3_max']:.1e}); "
          f"Kalman transparent with nothing bridged (largest |kalBP - own| {aud['kalman_transparent_max']:.1e}); every budget's terms add up to the "
          'total error within 1e-6 deg and the total equals the scored error (asserted per pulse); handling and centre per hemisphere = step 3.']
(R / 'STEP4_NEXT.md').write_text('\n'.join(lines), encoding='utf-8')
(R / 'step4_summary.json').write_text(json.dumps(summary, indent=1, default=float))
B.to_csv(R / 'step4_budget_all.csv', index=False)
BLh.to_csv(R / 'step4_blank_all.csv', index=False)
TR.to_csv(R / 'step4_truth_all.csv', index=False)
print('\n'.join(lines))

# ------------------------------------------------------------------ follow-ups (next_step4_extra.py)
X = R / 'extra'
if (X / 'terms_extra.csv').exists() and (X / 'copies_rows.csv').exists():
    tx = pd.read_csv(X / 'terms_extra.csv')
    cr = pd.read_csv(X / 'copies_rows.csv')
    cb = pd.read_csv(X / 'copies_budget.csv')
    ex = []
    r_al = float(np.corrcoef(tx.BP250_sd, tx.pred_sd_alias)[0, 1])
    summary['BP250_alias'] = dict(measured=float(tx.BP250_sd.mean()), pred_noalias=float(tx.pred_sd_noalias.mean()), pred_alias=float(tx.pred_sd_alias.mean()),
                                  r=r_al, max_abs=float((tx.BP250_sd - tx.pred_sd_alias).abs().max()),
                                  aliased_over_inband_max=float(tx.aliased_over_inband.max()))
    trg = tx['trigger_sd|sync250__off']
    summary['trigger'] = dict(measured=float(trg.mean()), pred=float(tx.trigger_pred_sd.mean()), r=float(np.corrcoef(trg, tx.trigger_pred_sd)[0, 1]),
                              low_beta_measured=float(trg[tx.fc <= 16].mean()), low_beta_pred=float(tx.trigger_pred_sd[tx.fc <= 16].mean()),
                              high_beta_measured=float(trg[tx.fc >= 25].mean()), high_beta_pred=float(tx.trigger_pred_sd[tx.fc >= 25].mean()),
                              ref4096=float(tx['trigger_sd|ref4096__off'].mean()))
    ex += ['## Follow-up 1: the 250 Hz bandpass term is aliasing', '',
           f"Measured SD {summary['BP250_alias']['measured']:.1f} deg (cohort mean) against {summary['BP250_alias']['pred_noalias']:.1f} predicted from the "
           f"filters alone; folding the whole first-half spectrum at 250 Hz through the front end predicts {summary['BP250_alias']['pred_alias']:.1f} "
           f"(r = {r_al:.2f} across hemispheres, largest miss {summary['BP250_alias']['max_abs']:.1f} deg). Aliased power reaches "
           f"{100 * summary['BP250_alias']['aliased_over_inband_max']:.1f}% of the in-band power (content at 220-280 Hz through two first-order 100 Hz poles); "
           'dataset1 has none.', '',
           '## Follow-up 2: the trigger term (quantization + one-sample delay)', '',
           f"Phase of the estimate at the pulse sample minus the aim: SD {summary['trigger']['measured']:.1f} deg measured against dphi/sqrt(12) = "
           f"{summary['trigger']['pred']:.1f} (r = {summary['trigger']['r']:+.2f}); at beta peaks <= 16 Hz {summary['trigger']['low_beta_measured']:.1f} against "
           f"{summary['trigger']['low_beta_pred']:.1f}, at >= 25 Hz {summary['trigger']['high_beta_measured']:.1f} against {summary['trigger']['high_beta_pred']:.1f}; "
           f"4096 Hz: {summary['trigger']['ref4096']:.1f}.", '']
    TD = pd.read_csv(X / 'trigger_decomp.csv')
    lo, hi = TD[TD.fc <= 16], TD[TD.fc >= 25]
    summary['trigger_decomp'] = dict(trigger=float(TD.trigger_sd.mean()), window=float(TD.window_sd.mean()), window_pred=float(TD.window_pred_sd.mean()),
                                     step_change=float(TD.step_change_sd.mean()), corr=float(TD.corr_window_step.mean()),
                                     r_stepchange_trigger=float(np.corrcoef(TD.step_change_sd, TD.trigger_sd)[0, 1]),
                                     low=dict(trigger=float(lo.trigger_sd.mean()), window=float(lo.window_sd.mean()), window_pred=float(lo.window_pred_sd.mean()),
                                              step_change=float(lo.step_change_sd.mean()), step_used=float(lo.step_used_mean.mean()),
                                              step_used_sd=float(lo.step_used_sd.mean()), step_nominal=float(lo.step_nominal.mean())),
                                     high=dict(trigger=float(hi.trigger_sd.mean()), window=float(hi.window_sd.mean()), step_change=float(hi.step_change_sd.mean())),
                                     fallback=float(TD.fallback_frac.mean()))
    td = summary['trigger_decomp']
    ex += [f"The term splits exactly (next_step4_trigger_check.py) into the firing window, ph[n] + dphi_n - aim, which the rule bounds by half the step "
           f"the device measured ({td['window']:.1f} deg, prediction {td['window_pred']:.1f}), and the change in the NRO's phase step from the decision "
           f"sample to the pulse sample ({td['step_change']:.1f} deg); the two are uncorrelated (r = {td['corr']:+.2f}). At peaks <= 16 Hz the step change is "
           f"{td['low']['step_change']:.1f} deg against a window of {td['low']['window']:.1f}: the measured step averages {td['low']['step_used']:.1f} deg "
           f"+/- {td['low']['step_used_sd']:.1f} against {td['low']['step_nominal']:.1f} nominal. Across hemispheres the step change tracks the trigger "
           f"SD (r = {td['r_stepchange_trigger']:.2f}). The fallback step was used on {100 * td['fallback']:.1f}% of pulses.", '']
    ex += ['## Follow-up 3: the time-scaled copies built one way (same samples in each half, one centre, bands scaled)', '',
           '| Copy | centre (Hz) | 4096 Hz no artifact | 250 Hz on flag no artifact | 250 scheduled no artifact | 4096 Hz artifact | 250 Hz on flag artifact | 250 scheduled artifact |',
           '|---|---|---|---|---|---|---|---|']
    for cp, g in cr.groupby('copy', sort=False):
        g = g[g.chosen]
        v = {(r.label, r.art): (r.all_acc45, r.handling) for r in g.itertuples()}
        summary[f'copy|{cp}'] = dict(fc=float(g.fc_device.iloc[0]), **{f'{k[0]}|{k[1]}': float(val[0]) for k, val in v.items()})
        ex.append(f"| {cp} | {g.fc_device.iloc[0]:.1f} | {v[('ref4096', 'off')][0]:.1f} | {v[('sync250', 'off')][0]:.1f} | {v[('sched250', 'off')][0]:.1f} | "
                  f"{v[('ref4096', 'cont')][0]:.1f} ({v[('ref4096', 'cont')][1]}) | {v[('sync250', 'cont')][0]:.1f} ({v[('sync250', 'cont')][1]}) | "
                  f"{v[('sched250', 'cont')][0]:.1f} ({v[('sched250', 'cont')][1]}) |")
    ex.append('')
    cbo = cb[(cb.dev == 'sync250') & (cb.art == 'off')]
    ex.append('Budget of these copies at 250 Hz, no artifact (SD, deg): ' + '; '.join(
        f"{r.copy}: trigger {r.trigger_sd:.1f}, bandpass {r.bandpass_sd:.1f} (pred {r.bandpass_pred_sd:.1f}), total {r.total_sd:.1f}" for r in cbo.itertuples()))
    d1 = cr[cr['copy'] == 'copy22.5']
    d1c = SR[SR['item'] == 'dataset1_1c']
    dif = {}
    for r in d1c.itertuples():
        e = d1[(d1['label'] == r.label) & (d1['handling'] == r.handling)]
        assert len(e) == 1
        dif.setdefault(r.art, []).append(abs(float(e.all_acc45.iloc[0]) - r.all_acc45))
    summary['copy22.5_vs_dataset1_1c'] = dict(off_max_diff=max(dif['off']), cont_max_diff=max(dif['cont']), cont_mean_diff=float(np.mean(dif['cont'])))
    ex += ['', f"- Check: the c = 1 copy is the same scenario as part D's dataset1_1c: without the artifact (no randomness) the rows agree to "
           f"{max(dif['off']):.1e}; with the artifact the two use different seeds (990000 vs 950000), and the rows differ by "
           f"{np.mean(dif['cont']):.1f} points on average (largest {max(dif['cont']):.1f}), which is the seed-to-seed spread of an artifact row."]
    lines += [''] + ex
    (R / 'STEP4_NEXT.md').write_text('\n'.join(lines), encoding='utf-8')
    (R / 'step4_summary.json').write_text(json.dumps(summary, indent=1, default=float))
    print('\n'.join(ex))
