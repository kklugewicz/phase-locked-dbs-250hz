"""Tables for next step 1 from results/next/step1/step1_rows.csv and step1_audit.json -> STEP1_NEXT.md"""
import json
import sys
from pathlib import Path

import pandas as pd

R = Path(__file__).resolve().parent.parent / 'results' / 'next' / 'step1'
d = pd.read_csv(R / 'step1_rows.csv')
a = json.loads((R / 'step1_audit.json').read_text())
ART = ['F12', 'F16', 'P12', 'P16', 'S0', 'S4P', 'S8P', 'S12P']
NAMES = {'noart_none': 'No artifact, nothing bridged', 'noart_F12': "No artifact, the model's 12 ms bridging",
         'F12': 'Artifact, 12 ms from the flag (the model)', 'F16': 'Artifact, 16 ms from the flag',
         'P12': 'Artifact, 12 ms from the pulse', 'P16': 'Artifact, 16 ms from the pulse',
         'S0': 'Template subtracted, nothing bridged', 'S4P': 'Template subtracted + 4 ms from the pulse',
         'S8P': 'Template subtracted + 8 ms from the pulse', 'S12P': 'Template subtracted + 12 ms from the pulse'}
STEP5 = {('dataset1', 'sync'): 'F16', ('dataset1', 'sched'): 'F16', ('dataset1', 'random'): 'F16',
         ('patient2', 'sync'): 'F12', ('patient2', 'sched'): 'F16', ('patient2', 'random'): 'F12',
         ('patient2L', 'sync'): 'F12', ('patient2L', 'sched'): 'F16', ('patient2L', 'random'): 'F12',
         ('patient2_16', 'sync'): 'F12', ('patient2_16', 'sched'): 'F16', ('patient2_16', 'random'): 'F12'}
k1 = d[(d.k == 1)]
cols = [(s, t) for s in ('dataset1', 'patient2', 'patient2L', 'patient2_16') for t in ('sync', 'sched', 'random')]
tab, chosen = {}, {}
for s, t in cols:
    g = k1[(k1.scenario == s) & (k1.timing == t)].set_index('variant')
    tab[(s, t)] = g.all_acc45
    ga = g.loc[ART]
    chosen[(s, t)] = ga.firsthalf_sd.idxmin()
lines = ['# Next step 1: blanking counted from the pulse, and template subtraction', '',
         '% of second-half pulses within +/-45 deg, 250 Hz, Percept-style front end, k = 1 (sub-sample = scheduled trigger).', '',
         '| | ' + ' | '.join(f'{s} {t}' for s, t in cols) + ' |', '|' + '---|' * (len(cols) + 1)]
for v in ['noart_none', 'noart_F12'] + ART:
    lines.append(f'| {NAMES[v]} | ' + ' | '.join(f'{tab[c][v]:.1f}' for c in cols) + ' |')
lines.append('| Chosen on the first half (lowest first-half SD) | ' + ' | '.join(f'{tab[c][chosen[c]]:.1f} ({chosen[c]})' for c in cols) + ' |')
lines.append("| Step 5's choice | " + ' | '.join(f'{tab[c][STEP5[c]]:.1f} ({STEP5[c]})' for c in cols) + ' |')
lines += ['', '## Gains and costs', '']
for c in cols:
    ch, s5 = chosen[c], STEP5[c]
    lines.append(f'- {c[0]} {c[1]}: chosen {ch} {tab[c][ch]:.1f} vs step 5 {tab[c][s5]:.1f} ({tab[c][ch] - tab[c][s5]:+.1f}); '
                 f'artifact cost vs no artifact with the model bridging: {tab[c]["noart_F12"] - tab[c][s5]:.1f} -> {tab[c]["noart_F12"] - tab[c][ch]:.1f}; '
                 f'bridging cost without artifact: {tab[c]["noart_none"] - tab[c]["noart_F12"]:.1f}')
lines += ['', '## dataset1, k = 2 and 3', '']
for k in (2, 3):
    g = d[(d.scenario == 'dataset1') & (d.k == k)]
    for t in ('sync', 'sched', 'random'):
        gg = g[g.timing == t].set_index('variant')
        ch = gg.loc[ART].firsthalf_sd.idxmin()
        lines.append(f'- k={k} {t}: ' + ', '.join(f'{v} {gg.all_acc45[v]:.1f}' for v in ['noart_F12'] + ART) + f' | chosen {ch}')
lines += ['', '## Checks', '', f"- reproductions of step-5 rows: {sum(not r['mismatches'] for r in a['repro'])} of {len(a['repro'])} exact "
          f"(largest difference {max(r['max_abs_diff'] for r in a['repro']):.1e})",
          f"- sample-locked identities P12 == F12 and P16 == F16: {sum(r['identical'] for r in a['sync_identity'])} of {len(a['sync_identity'])}",
          f"- blanking geometry: {json.dumps(a['blanking'])}",
          f"- subtraction: {json.dumps(a['subtraction'])}",
          f"- scenario parameters per scenario: {json.dumps(a['scenario_params'])}"]
(R / 'STEP1_NEXT.md').write_text('\n'.join(lines), encoding='utf-8')
print('\n'.join(lines))
