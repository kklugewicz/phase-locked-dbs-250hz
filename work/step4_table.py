"""Step 4 tables (markdown) from the CSVs written by step4_lowband.py and step2_closedloop.py.
Usage: python -I -X utf8 step4_table.py <results dir>
"""
import sys
from pathlib import Path

import pandas as pd

res = Path(sys.argv[1])
d4 = res / 'step4'
S2 = pd.read_csv(res / 'step2' / 'step2_closed_loop.csv').set_index('condition')
B = pd.read_csv(d4 / 'step4_closed_loop.csv')
A = pd.read_csv(d4 / 'step4_open_loop.csv')
Pr = pd.read_csv(d4 / 'step4_bandpass_prediction.csv')
Me = pd.read_csv(d4 / 'step4_bandpass_measured.csv')
LAB = {'port_4096n': '4096 Hz, nearest', 'port_4096n_noart': '4096 Hz, nearest, no artifact',
       'port_250n': '250 Hz, nearest', 'port_250n_noart': '250 Hz, nearest, no artifact',
       'port_250p': '250 Hz, predict', 'port_250p_noart': '250 Hz, predict, no artifact'}


def f1(x):
    return f'{x:.1f}'


md = ['## Closed loop, second half: cheby10 (step 2) vs low-order bandpass (step 4)\n',
      'Both re-aimed with their own first-half offset; only pulses from 31 s on are scored, against the '
      'same zero-phase truth. "gated" = only pulses whose truth envelope is in the first-half top quartile '
      '(the pilot\'s gate); "causal gate" = only pulses whose causal NRO amplitude at the decision sample is '
      'in that run\'s first-half top quartile (post hoc on the same pulses).\n',
      '| Condition | SD cheby10 → low-order | within ±45: cheby10 → low-order | within ±90: cheby10 → low-order | '
      'gated ±45: cheby10 → low-order | causal gate ±45: cheby10 → low-order | bias (low-order) |',
      '|---|---|---|---|---|---|---|']
for r in B.itertuples():
    base = r.tag.replace('cal_lo_', '')
    s = S2.loc[base]
    md.append(f'| {LAB[base]} | {f1(s.closed_sd)} → **{f1(r.cal_sd)}** | {f1(s.closed_acc45)}% → **{f1(r.cal_acc45)}%** | '
              f'{f1(s.closed_acc90)}% → {f1(r.cal_acc90)}% | {f1(s.oracle_gated_acc45)}% → **{f1(r.oracle_gate_cal_acc45)}%** | '
              f'{f1(s.causal_gated_acc45)}% → {f1(r.causal_gate_cal_acc45)}% | {r.cal_signed:+.1f} |')
md += ['', '## Filter term: predicted (formula, no pulse data) vs measured (every pulse, all 8 targets)\n',
       '| Model | fs | filter term predicted | measured (artifact run) | measured (no artifact) | group delay at 22.5 Hz |',
       '|---|---|---|---|---|---|']
seen = set()
for r in Pr.itertuples():
    key = (r.fs, 'nearest' if 'nearest' in r.model else 'predict')
    if key in seen:
        continue
    seen.add(key)
    trig = key[1]
    tag = f'lo_port_{4096 if r.fs == 4096 else 250}{"n" if trig == "nearest" else "p"}'
    m_art = Me[Me.tag == tag].iloc[0]
    m_no = Me[Me.tag == tag + '_noart'].iloc[0]
    md.append(f'| {"4096 Hz" if r.fs == 4096 else "250 Hz, " + trig} | {r.fs} | {r.filter_term_pred_mean:+.1f} ± {r.filter_term_pred_sd:.1f} | '
              f'{m_art.filter_term_measured_mean:+.1f} ± {m_art.filter_term_measured_sd:.1f} | '
              f'{m_no.filter_term_measured_mean:+.1f} ± {m_no.filter_term_measured_sd:.1f} | {r.group_delay_ms:.0f} ms |')
md += ['', 'At 250 Hz the filter term includes the causal anti-alias filter (both in the formula and in the data). '
       'For comparison, cheby10\'s term was +86.2 ± 106.0 predicted, +89 to +91 ± 103 measured, group delay 265 ms.', '',
       '## Open loop (aim offset 0), calibrated post hoc with the first-half offset\n',
       '| Condition | first-half offset | uncalibrated: bias / SD / ±45 | calibrated: bias / SD / ±45 / ±90 | gated ±45 | causal gate ±45 | pulses/s |',
       '|---|---|---|---|---|---|---|']
for r in A.itertuples():
    md.append(f'| {r.condition} | {r.offset_first_half:+.1f} | {r.raw_signed:+.1f} / {f1(r.raw_sd)} / {f1(r.raw_acc45)}% | '
              f'{r.cal_signed:+.1f} / {f1(r.cal_sd)} / {f1(r.cal_acc45)}% / {f1(r.cal_acc90)}% | {f1(r.oracle_gate_cal_acc45)}% | '
              f'{f1(r.causal_gate_cal_acc45)}% | {f1(r.pulses_per_s_test)} |')
txt = '\n'.join(md) + '\n'
(d4 / 'STEP4_TABLE.md').write_text(txt, encoding='utf-8')
print(txt)
