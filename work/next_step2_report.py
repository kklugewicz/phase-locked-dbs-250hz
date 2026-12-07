"""Tables for next step 2 from results/next/step2 (step2_rows_*, step2_audit_*, step2_ci_runs_*, step2_boot_*)
-> STEP2_NEXT.md and step2_summary.json"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

R = Path(__file__).resolve().parent.parent / 'results' / 'next' / 'step2'
SCN = ['dataset1', 'patient2', 'patient2L']
DEV = ['ref4096', 'sync250', 'sched250']
TMPL = ['elliot', 'bal1', 'bal4', 'bal10']
TNAME = {'elliot': "Elliot's recorded templates (not charge-balanced)", 'bal1': 'charge-balanced, recharge tau 1 ms',
         'bal4': 'charge-balanced, recharge tau 4 ms', 'bal10': 'charge-balanced, recharge tau 10 ms'}
FLAG = ['F12', 'F16', 'F20', 'F28']
SUB = ['S8P', 'S12P', 'S16P', 'S20P']
rows = {s: pd.read_csv(R / f'step2_rows_{s}.csv') for s in SCN}
audit = {s: json.loads((R / f'step2_audit_{s}.json').read_text()) for s in SCN}
runs = {s: pd.read_csv(R / f'step2_ci_runs_{s}.csv') for s in SCN}
boot = {s: np.load(R / f'step2_boot_{s}.npy') for s in SCN}
meta = {s: json.loads((R / f'step2_ci_meta_{s}.json').read_text()) for s in SCN}


def idx(s, fe, label, tmpl, handling=None, art='cont'):
    r = runs[s]
    m = (r.fe == fe) & (r.label == label) & (r.art == art)
    if art == 'cont':
        m &= r.tmpl == tmpl
    if handling is not None:
        m &= r.handling == handling
    i = np.nonzero(m.values)[0]
    assert len(i) == 1, (s, fe, label, tmpl, handling, art, i)
    return int(i[0])


def ci(s, i, j):
    dd = boot[s][:, i] - boot[s][:, j]
    return float(runs[s].all_acc45[i] - runs[s].all_acc45[j]), float(np.percentile(dd, 2.5)), float(np.percentile(dd, 97.5))


def fmt_ci(t):
    return f'{t[0]:+.1f} [{t[1]:+.1f}, {t[2]:+.1f}]'


summary = {}
lines = ['# Next step 2: a realistic artifact path, the same at both rates', '',
         '% of second-half pulses within +/-45 deg of the target. Each device uses the artifact handling with the lowest',
         'FIRST-half SD (F = window counted from the flag, the model; S...P = mean-template subtraction, then a window',
         'counted from the pulse). Differences: 250 Hz minus 4096 Hz, with 95% block-bootstrap intervals (4 s blocks,',
         'same draws for every run of a scenario).', '']
for fe in ('percept_hp', 'percept'):
    lines += [f'## Front end: {fe} ' + ('(two 1 Hz high-passes + two 100 Hz low-passes = full Percept-style)' if fe == 'percept_hp'
                                         else '(two 100 Hz low-passes only)'), '']
    for s in SCN:
        d = rows[s]
        lines += [f'### {s}', '', '| | Elliot rate (4096 Hz) | 250 Hz, pulse on flag | 250 Hz, scheduled | 250 flag - 4096 | 250 scheduled - 4096 |',
                  '|---|---|---|---|---|---|']
        for h, name in (('noart_w0', 'No artifact, nothing bridged'), ('noart_w12', "No artifact, the model's 12 ms bridged")):
            ii = [idx(s, fe, dv, None, h, 'off') for dv in DEV]
            v = [runs[s].all_acc45[i] for i in ii]
            lines.append(f'| {name} | {v[0]:.1f} | {v[1]:.1f} | {v[2]:.1f} | {fmt_ci(ci(s, ii[1], ii[0]))} | {fmt_ci(ci(s, ii[2], ii[0]))} |')
        for tm in TMPL:
            ii = [idx(s, fe, dv, tm) for dv in DEV]
            hs = [runs[s].handling[i] for i in ii]
            v = [runs[s].all_acc45[i] for i in ii]
            c1, c2 = ci(s, ii[1], ii[0]), ci(s, ii[2], ii[0])
            lines.append(f'| Artifact, {TNAME[tm]} | {v[0]:.1f} ({hs[0]}) | {v[1]:.1f} ({hs[1]}) | {v[2]:.1f} ({hs[2]}) | {fmt_ci(c1)} | {fmt_ci(c2)} |')
            summary[f'{fe}|{s}|{tm}'] = dict(acc=dict(zip(DEV, v)), handling=dict(zip(DEV, hs)), sync_minus_ref=c1, sched_minus_ref=c2,
                                            cost_vs_noart_w0={dv: ci(s, idx(s, fe, dv, None, 'noart_w0', 'off'), i) for dv, i in zip(DEV, ii)})
        lines.append('')
        # flag windows vs subtraction, and the regret of the first-half choice
        lines.append('Best flag window vs best subtraction (second-half %, any of the four widths; for orientation only):')
        for tm in TMPL:
            parts = []
            for dv in DEV:
                g = d[(d.fe == fe) & (d.label == dv) & (d.tmpl == tm) & (d.art == 'cont')].set_index('handling')
                ch = g.firsthalf_sd.idxmin()
                parts.append(f'{dv} flag {g.all_acc45[FLAG].max():.1f} / subtraction {g.all_acc45[SUB].max():.1f} / chosen {ch} '
                             f'{g.all_acc45[ch]:.1f} (best {g.all_acc45.idxmax()} {g.all_acc45.max():.1f})')
            lines.append(f'- {tm}: ' + '; '.join(parts))
        lines.append('')
lines += ["## Elliot's 4096 Hz design as built (no front end, 12 ms from the flag)", '',
          '| | ' + ' | '.join(SCN) + ' |', '|---|---|---|---|']
for h, name in [('noart', 'No artifact (12 ms bridged)')] + [(t, f'Artifact, {TNAME[t]}') for t in TMPL]:
    vals = []
    for s in SCN:
        g = rows[s][rows[s].fe == 'none']
        v = g[g.art == 'off'].all_acc45.iloc[0] if h == 'noart' else g[(g.art == 'cont') & (g.tmpl == h)].all_acc45.iloc[0]
        vals.append(v)
        summary[f'asbuilt|{s}|{h}'] = float(v)
    lines.append(f'| {name} | ' + ' | '.join(f'{v:.1f}' for v in vals) + ' |')
lines += ['', '## Checks', '']
for s in SCN:
    a = audit[s]
    rr = runs[s]
    lines.append(f"- {s}: reproductions of step-5 rows {sum(r['ok'] for r in a['repro'])} of {len(a['repro'])} exact; "
                 f"250 Hz input = 4096 Hz input sampled at 250 Hz (largest difference {max(a[k] for k in a if k.startswith('input_')):.1e}); "
                 f"same artifact bank at both rates {all(a[k] for k in a if k.startswith('bank_same'))}; "
                 f"net area / absolute area: elliot {a['net_over_abs_elliot']:.2f}, balanced <= {max(a['net_over_abs_' + t] for t in TMPL[1:]):.1e}; "
                 f"rows before the recharge unchanged {all(a[k] for k in a if k.startswith('rows_before'))}; "
                 f"re-runs for the intervals reproduce their rows to {rr.max_abs_diff_vs_csv.max():.1e} ({len(rr)} runs, "
                 f"{meta[s]['n_blocks']} blocks of 4 s, {meta[s]['R']} draws)")
(R / 'STEP2_NEXT.md').write_text('\n'.join(lines), encoding='utf-8')
(R / 'step2_summary.json').write_text(json.dumps(summary, indent=1))
print('\n'.join(lines))
