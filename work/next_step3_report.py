"""Tables for next step 3 from results/next/step3 -> STEP3_NEXT.md, step3_hemis.csv, step3_summary.json

Per hemisphere: the chosen run of each device, gate and artifact condition (no artifact: nothing bridged; artifact:
the subtraction window with the lowest first-half SD), its second-half % within +/-45 deg, and 250 - 4096 Hz
differences with 95% block-bootstrap intervals (4 s blocks, paired in time).
Cohort: means over hemispheres, with a two-stage bootstrap (patients drawn with replacement, then each drawn
hemisphere's own block-bootstrap draw), so the two hemispheres of one patient are not counted as independent.
Second-half beta peaks are computed HERE, for the report only (no run used them).
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats as st

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nextlib as NL  # noqa: E402
import next_step3_prep as P  # noqa: E402

R = NL.RES / 'next' / 'step3'
H = [h for h in json.loads((R / 'cohort_hemis.json').read_text())['hemis']]
INC = [h for h in H if h['included']]
DEV = ['ref4096', 'sync250', 'sched250']
CONDS = [(g, a) for g in ('none', 'causal') for a in ('off', 'cont')]
rng = np.random.default_rng(2026)

per, boots = [], {}
for h in INC:
    d = pd.read_csv(R / 'hemi' / f"{h['id']}_rows.csv")
    d['gate'] = d.gate.fillna('none')
    B = np.load(R / 'hemi' / f"{h['id']}_boot.npy")
    m = json.loads((R / 'hemi' / f"{h['id']}_meta.json").read_text())
    x = P.load_pair(h['npz'], h['pair'])
    f2, r2 = P.peak_ap(x, h['split'], h['T_end'])            # second half: report only
    rec = dict(id=h['id'], sub=h['sub'], hemi=h['hemi'], pair=h['pair'], f1=h['f1'], ratio1=h['ratio1'], f2=f2, ratio2=r2,
               T_end=h['T_end'], split=h['split'], gain=m['gain'], minutes=m['minutes'])
    for g, a in CONDS:
        for dv in DEV:
            sel = d[(d.label == dv) & (d.gate == g) & (d.art == a) & (d.chosen)]
            assert len(sel) == 1, (h['id'], dv, g, a, len(sel))
            i = int(sel.index[0])
            rec[f'{dv}|{g}|{a}'] = float(sel.all_acc45.iloc[0])
            rec[f'{dv}|{g}|{a}|handling'] = sel.handling.iloc[0]
            rec[f'{dv}|{g}|{a}|pps'] = float(sel.pulses_per_s.iloc[0])
            rec[f'{dv}|{g}|{a}|sd'] = float(sel.all_sd.iloc[0])
            boots[(h['id'], dv, g, a)] = B[:, i]
        for dv in DEV[1:]:
            dd = boots[(h['id'], dv, g, a)] - boots[(h['id'], 'ref4096', g, a)]
            rec[f'{dv}-ref|{g}|{a}'] = rec[f'{dv}|{g}|{a}'] - rec[f'ref4096|{g}|{a}']
            rec[f'{dv}-ref|{g}|{a}|lo'], rec[f'{dv}-ref|{g}|{a}|hi'] = np.percentile(dd, [2.5, 97.5])
    per.append(rec)
df = pd.DataFrame(per)
df.to_csv(R / 'step3_hemis.csv', index=False)

subs = sorted(df['sub'].unique())
by_sub = {s: [i for i in range(len(df)) if df['sub'][i] == s] for s in subs}
NR = 2000
nb = len(next(iter(boots.values())))


def cohort_boot(fun):
    """two-stage bootstrap of a cohort statistic fun(values per hemisphere for draw r) -> scalar"""
    out = np.empty(NR)
    for r in range(NR):
        pick = rng.choice(len(subs), size=len(subs))
        idx = [i for s in pick for i in by_sub[subs[s]]]
        out[r] = fun(idx, int(rng.integers(nb)))
    return out


def bvals(key, j):
    hid, dv, g, a = key
    return boots[(hid, dv, g, a)][j]


summary = {'n_hemis': len(df), 'n_patients': len(subs), 'n_candidates': len(H)}
lines = ['# Next step 3: the frozen pipeline on every ds004998 hemisphere with a first-half beta peak', '',
         f"{len(df)} of {len(H)} hemispheres ({len(subs)} patients) have a first-half beta peak (1/f-corrected ratio >= "
         f"{json.loads((R / 'cohort_hemis.json').read_text())['ratio_min']}, not on the 12/32 Hz edge).", '',
         '## Cohort means (% of second-half pulses within +/-45 deg; 95% two-stage bootstrap intervals)', '',
         '| Gate | Artifact | 4096 Hz | 250 Hz on flag | 250 Hz scheduled | 250 on flag - 4096 | 250 scheduled - 4096 | hemispheres with 250 on flag worse / level / better |',
         '|---|---|---|---|---|---|---|---|']
for g, a in CONDS:
    cells = []
    for dv in DEV:
        v = df[f'{dv}|{g}|{a}']
        bb = cohort_boot(lambda idx, j: np.mean([bvals((df.id[i], dv, g, a), j) for i in idx]))
        cells.append(f'{v.mean():.1f} [{np.percentile(bb, 2.5):.1f}, {np.percentile(bb, 97.5):.1f}]')
        summary[f'{dv}|{g}|{a}'] = dict(mean=float(v.mean()), median=float(v.median()), lo=float(np.percentile(bb, 2.5)), hi=float(np.percentile(bb, 97.5)))
    for dv in DEV[1:]:
        v = df[f'{dv}-ref|{g}|{a}']
        bb = cohort_boot(lambda idx, j: np.mean([bvals((df.id[i], dv, g, a), j) - bvals((df.id[i], 'ref4096', g, a), j) for i in idx]))
        lo, hi = np.percentile(bb, [2.5, 97.5])
        cells.append(f'{v.mean():+.1f} [{lo:+.1f}, {hi:+.1f}]')
        worse = int((df[f'{dv}-ref|{g}|{a}|hi'] < 0).sum())
        better = int((df[f'{dv}-ref|{g}|{a}|lo'] > 0).sum())
        summary[f'{dv}-ref|{g}|{a}'] = dict(mean=float(v.mean()), lo=float(lo), hi=float(hi), worse=worse, better=better,
                                           level=len(df) - worse - better, min=float(v.min()), max=float(v.max()))
    s1 = summary[f'sync250-ref|{g}|{a}']
    lines.append(f"| {g} | {'none' if a == 'off' else 'balanced, 4 ms'} | " + ' | '.join(cells) + f" | {s1['worse']} / {s1['level']} / {s1['better']} |")

lines += ['', '## Artifact cost and gate effect (cohort mean, points)', '']
for dv in DEV:
    for g in ('none', 'causal'):
        v = df[f'{dv}|{g}|off'] - df[f'{dv}|{g}|cont']
        bb = cohort_boot(lambda idx, j: np.mean([bvals((df.id[i], dv, g, 'off'), j) - bvals((df.id[i], dv, g, 'cont'), j) for i in idx]))
        summary[f'artcost|{dv}|{g}'] = dict(mean=float(v.mean()), lo=float(np.percentile(bb, 2.5)), hi=float(np.percentile(bb, 97.5)))
        lines.append(f"- {dv}, gate {g}: artifact costs {v.mean():.1f} [{np.percentile(bb, 2.5):.1f}, {np.percentile(bb, 97.5):.1f}] "
                     f"(range {v.min():.1f} to {v.max():.1f})")
    for a in ('off', 'cont'):
        v = df[f'{dv}|causal|{a}'] - df[f'{dv}|none|{a}']
        bb = cohort_boot(lambda idx, j: np.mean([bvals((df.id[i], dv, 'causal', a), j) - bvals((df.id[i], dv, 'none', a), j) for i in idx]))
        summary[f'gate|{dv}|{a}'] = dict(mean=float(v.mean()), lo=float(np.percentile(bb, 2.5)), hi=float(np.percentile(bb, 97.5)),
                                         pps_none=float(df[f'{dv}|none|{a}|pps'].mean()), pps_causal=float(df[f'{dv}|causal|{a}|pps'].mean()))
        lines.append(f"- {dv}, artifact {a}: causal gate {v.mean():+.1f} [{np.percentile(bb, 2.5):+.1f}, {np.percentile(bb, 97.5):+.1f}] "
                     f"points, pulses/s {df[f'{dv}|none|{a}|pps'].mean():.1f} -> {df[f'{dv}|causal|{a}|pps'].mean():.1f}")

lines += ['', '## Accuracy vs beta frequency (first-half peak)', '']
for g, a in CONDS:
    for dv in DEV:
        rho, p = st.spearmanr(df.f1, df[f'{dv}|{g}|{a}'])
        summary[f'freq|{dv}|{g}|{a}'] = dict(rho=float(rho), p=float(p))
        lines.append(f"- gate {g}, artifact {a}, {dv}: Spearman rho {rho:+.2f} (p {p:.3f})")
    for dv in DEV[1:]:
        y = df[f'{dv}-ref|{g}|{a}']
        sl = np.polyfit(df.f1, y, 1)[0]
        bb = cohort_boot(lambda idx, j: np.polyfit(df.f1.values[idx], [bvals((df.id[i], dv, g, a), j) - bvals((df.id[i], 'ref4096', g, a), j) for i in idx], 1)[0])
        rho, p = st.spearmanr(df.f1, y)
        summary[f'freqdiff|{dv}|{g}|{a}'] = dict(slope=float(sl), lo=float(np.percentile(bb, 2.5)), hi=float(np.percentile(bb, 97.5)), rho=float(rho), p=float(p))
        lines.append(f"- gate {g}, artifact {a}, {dv} - 4096: slope {sl:+.2f} points/Hz [{np.percentile(bb, 2.5):+.2f}, {np.percentile(bb, 97.5):+.2f}], rho {rho:+.2f} (p {p:.3f})")

lines += ['', '## First-half vs second-half beta peak (chosen pair)', '']
dfp = (df.f2 - df.f1).abs()
summary['peak_stability'] = {k: int((dfp <= v + 1e-9).sum()) for k, v in (('same_bin', 0.0), ('within_0.5', 0.5), ('within_1', 1.0), ('within_2.5', 2.5))}
summary['peak_stability']['n'] = len(df)
lines.append(f"- identical: {summary['peak_stability']['same_bin']} of {len(df)}; within 0.5 Hz: {summary['peak_stability']['within_0.5']}; "
             f"within 1 Hz: {summary['peak_stability']['within_1']}; within the device band (2.5 Hz): {summary['peak_stability']['within_2.5']}")
lines.append(f"- first-half peaks {df.f1.min():.1f}-{df.f1.max():.1f} Hz (median {df.f1.median():.1f}); ratio {df.ratio1.min():.2f}-{df.ratio1.max():.2f}")

lines += ['', '## Per hemisphere (gate none)', '',
          '| Hemisphere | Pair | Peak 1st / 2nd half (Hz) | Ratio | No artifact 4096 / 250 flag / 250 sched | Artifact 4096 / 250 flag / 250 sched | 250 flag - 4096 with artifact [95% CI] |',
          '|---|---|---|---|---|---|---|']
for _, r in df.sort_values('f1').iterrows():
    lines.append(f"| {r['id']} | {r['pair']} | {r['f1']:.1f} / {r['f2']:.1f} | {r['ratio1']:.2f} | "
                 f"{r['ref4096|none|off']:.1f} / {r['sync250|none|off']:.1f} / {r['sched250|none|off']:.1f} | "
                 f"{r['ref4096|none|cont']:.1f} ({r['ref4096|none|cont|handling']}) / {r['sync250|none|cont']:.1f} ({r['sync250|none|cont|handling']}) / "
                 f"{r['sched250|none|cont']:.1f} ({r['sched250|none|cont|handling']}) | "
                 f"{r['sync250-ref|none|cont']:+.1f} [{r['sync250-ref|none|cont|lo']:+.1f}, {r['sync250-ref|none|cont|hi']:+.1f}] |")
lines += ['', '## Excluded hemispheres', '']
for h in H:
    if not h['included']:
        lines.append(f"- {h['sub']} {h['hemi']}: {h['reason']}" + (f" (best pair {h['pair']} at {h['f1']:.1f} Hz)" if 'pair' in h else ''))
(R / 'STEP3_NEXT.md').write_text('\n'.join(lines), encoding='utf-8')
(R / 'step3_summary.json').write_text(json.dumps(summary, indent=1))
print('\n'.join(lines))
