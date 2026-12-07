"""Step 5 tables (markdown) from results/step5/E*.csv (written by step5_variants.py and diag_p2.py).
Every number is the SECOND half of a closed-loop run aimed with its own first-half offset, against
the zero-phase truth; "gated" = the pilot's oracle gate (truth envelope in the first-half top quartile).
Usage: python -I -X utf8 step5_tables.py <results dir>
"""
import json
import sys
from pathlib import Path

import pandas as pd

res = Path(sys.argv[1])
d = res / 'step5'


def load(name):
    f = d / f'{name}.csv'
    return pd.read_csv(f) if f.exists() else None


def cell(r):
    return f"{r.all_acc45:.1f}% ({r.oracle_acc45:.1f}%)" if r is not None else 'pending'


def one(G):
    return G.iloc[0] if len(G) else None


def art_word(a):
    return 'none' if a == 'off' else 'on'


md = ['Cells: % of pulses within ±45° of the target, second half, closed loop with the first-half offset; '
      'in brackets the same with the pilot\'s top-quartile gate (truth envelope). Python replica of Elliot\'s '
      'loop (validated pulse for pulse against Simulink), dataset1 unless stated. Without the artifact every '
      'model uses its default 12 ms window.', '']

E1 = load('E1_scheduling')
if E1 is not None:
    md += ['## E1: trigger timing (Elliot\'s model front end; physical artifact generator, 28 ms window at 250 Hz)', '',
           '| Bandpass | Artifact | 4096 Hz nearest | 250 Hz nearest | 250 Hz predict (one-sample lead) | 250 Hz scheduled (sub-sample) |',
           '|---|---|---|---|---|---|']
    for bp in ('cheby10', 'lo4'):
        for art in ('off', 'cont'):
            G = E1[(E1.bp == bp) & (E1.art == art)]
            c4 = G[G.fs == 4096].iloc[0]
            cs = [G[(G.fs == 250) & (G.trigger == t)].iloc[0] for t in ('nearest', 'predict', 'scheduled')]
            md.append(f"| {bp} | {art_word(art)} | {cell(c4)} | " + ' | '.join(cell(c) for c in cs) + ' |')
    md.append('')

E1b = load('E1b_lo4_centre')
if E1b is not None:
    md += ['## E1b: low-order filter centred on the first-half peak (21.0 Hz) vs the whole-recording peak (22.5 Hz)', '',
           '| Rate, trigger | Artifact | 21.0 Hz (first half, used everywhere) | 22.5 Hz (uses second-half data) |', '|---|---|---|---|']
    for (fs, trig) in ((4096, 'nearest'), (250, 'predict'), (250, 'scheduled')):
        for art in ('off', 'cont'):
            G = E1b[(E1b.fs == fs) & (E1b.trigger == trig) & (E1b.art == art)]
            a, b = G[G.bp == 'lo4'].iloc[0], G[G.bp == 'lo4@22.5'].iloc[0]
            md.append(f"| {fs} Hz {trig} | {art_word(art)} | {cell(a)} | {cell(b)} |")
    md.append('')

E2 = load('E2_artifact')
E2b = load('E2b_window')
if E2 is not None:
    E2 = pd.concat([E2, E2b], ignore_index=True) if E2b is not None else E2.copy()
    E2['timing'] = ['sample-locked (predict)' if (t == 'predict' and o == 'flag') else
                    ('random sub-sample offset (predict)' if t == 'predict' else 'scheduled sub-sample') for t, o in zip(E2.trigger, E2.offset)]
    FE = {'model': "Elliot's (4th-order Butterworth 100 Hz)", 'percept': 'Percept-style (two 1st-order 100 Hz LP)',
          'percept_hp': 'Percept-style + two 1st-order 1 Hz HP'}
    md += ['## E2: artifact path at 250 Hz (low-order filter, physical artifact through the front end)', '',
           'k = stimulate every k-th detected cycle (about 20, 10 and 6.7 pulses/s). Window = Kalman blanking after each '
           'pulse, counted in samples from the sample the pulse is flagged on. 16 and 20 ms windows: E2b, run after E2.', '',
           '| Front end | Pulse timing | Window | k = 1 | k = 2 | k = 3 | first-half SD, k = 1 |', '|---|---|---|---|---|---|---|']
    for fe in ('model', 'percept', 'percept_hp'):
        for tm in ('sample-locked (predict)', 'random sub-sample offset (predict)', 'scheduled sub-sample'):
            for w in (12, 16, 20, 28):
                G = E2[(E2.fe == fe) & (E2.timing == tm) & (E2.width_ms == w)]
                if not len(G):
                    continue
                cs = [one(G[G.k == k]) for k in (1, 2, 3)]
                md.append(f"| {FE[fe]} | {tm} | {w} ms | " + ' | '.join(cell(c) for c in cs) + f" | {cs[0].firsthalf_sd:.1f} |")
    md += ['', 'Without the artifact the same 250 Hz loop gives 63-65% (87-90%), E1.', '']

B1 = json.loads((d / 'best_250_v1.json').read_text()) if (d / 'best_250_v1.json').exists() else None
B2 = json.loads((d / 'best_250.json').read_text())
md += ['## 250 Hz configurations carried into E3-E5 (lowest first-half SD at k = 1, no second-half data)', '',
       '| Class | chosen from E2 only (first pass) | chosen from E2 + E2b (used below) |', '|---|---|---|']
for cls in ('sync', 'async'):
    def desc(b):
        return f"{b['trigger']}, {b['fe']}, offset {b['offset']}, {b['width_ms']:g} ms" if b else '-'
    md.append(f"| {cls} | {desc(B1[cls]) if B1 else '-'} | {desc(B2[cls])} |")
md.append('')


def dev_name(lab, r=None):
    if lab == 'ref4096':
        return "4096 Hz, Elliot's design (nearest, no front end)"
    if lab == 'ref4096p':
        return '4096 Hz, Elliot\'s design + Percept-style front end'
    b = B2['sync' if lab == 'sync250' else 'async']
    kind = 'sample-locked pulses' if lab == 'sync250' else 'sub-sample pulses'
    return f"250 Hz, {kind} ({b['trigger']}, Percept-style, {b['width_ms']:g} ms window with artifact)"


E3 = load('E3_gating')
if E3 is not None:
    md += ['## E3: causal amplitude gating in the loop', '',
           'Gate: stimulate only when the causal NRO amplitude at the decision sample exceeds the 75th percentile '
           'of its first half in a sensing-only run (no pulses). The offset is re-estimated on the gated first half.', '',
           '| Device | Artifact | ungated: ±45 (oracle-gated) / pulses/s | causal gate: ±45 / SD / pulses/s |', '|---|---|---|---|']
    for lab in ('ref4096', 'sync250', 'async250'):
        for art in ('off', 'cont'):
            G = E3[(E3.label == lab) & (E3.art == art)]
            u = one(G[G.gate.isna()])
            g = one(G[G.gate == 'causal'])
            if u is None:
                continue
            gs = f"{g.all_acc45:.1f}% / {g.all_sd:.1f}° / {g.pulses_per_s:.1f}" if g is not None else 'pending'
            md.append(f"| {dev_name(lab)} | {art_word(art)} | {cell(u)} / {u.pulses_per_s:.1f} | {gs} |")
    md.append('')

E4 = load('E4_highbeta')
if E4 is not None:
    md += ['## E4: high beta (dataset1 time-scaled, every model time constant scaled with it; artifact and windows stay in ms)', '',
           '| Beta peak (truth / device) | Device | no artifact | artifact |', '|---|---|---|---|']
    for scn in ('dataset1', 'scaled25', 'scaled30'):
        for lab in ('ref4096', 'sync250', 'async250'):
            G = E4[(E4.scenario == scn) & (E4.label == lab)]
            if not len(G):
                continue
            a, b = one(G[G.art == 'off']), one(G[G.art == 'cont'])
            r0 = a if a is not None else b
            md.append(f"| {r0.fpk:.1f} / {r0.fc_device:.1f} Hz | {dev_name(lab)} | {cell(a)} | {cell(b)} |")
    md.append('')

E5 = load('E5_patient2')
E5b = load('E5b_patient2_pilotband')
E5c = load('E5c_patient2_4096fe')
P = pd.concat([x for x in (E5, E5b, E5c) if x is not None], ignore_index=True) if E5 is not None else None
if P is not None:
    md += ['## E5: second patient (ds004998 sub-6m9kB5, med off, rest; 122 s to the end of the recording, 164 s, split at 83 s)', '',
           'Device band = beta peak of the first half (1/f-corrected); truth band = device band. R1-2 (16 Hz) uses the pilot\'s '
           'band, chosen from the whole recording, so it is not leakage-free.', '',
           '| Channel (band) | Device | Artifact | ungated: ±45 (oracle-gated) / pulses/s | causal gate: ±45 / pulses/s |', '|---|---|---|---|---|']
    for scn, chn in (('patient2', 'R1-2'), ('patient2_16', 'R1-2'), ('patient2L', 'L2-3')):
        for lab in ('ref4096', 'ref4096p', 'sync250', 'async250'):
            for art in ('off', 'cont'):
                G = P[(P.scenario == scn) & (P.label == lab) & (P.art == art)]
                u = one(G[G.gate.isna()])
                if u is None:
                    continue
                g = one(G[G.gate == 'causal'])
                gs = f"{g.all_acc45:.1f}% / {g.pulses_per_s:.1f}" if g is not None else 'not run'
                md.append(f"| {chn} ({u.fc_device:.1f} Hz) | {dev_name(lab)} | {art_word(art)} | {cell(u)} / {u.pulses_per_s:.1f} | {gs} |")
    md.append('')

SHORT = {'sync250': '250 Hz sample-locked (predict)', 'async250': '250 Hz sub-sample (scheduled)'}
E5d = load('E5d_patient2_window')
if E5d is not None:
    md += ['## E5d: blanking window on the second patient (artifact on, ungated, Percept-style), chosen per channel by first-half SD', '',
           '| Channel (band) | Device | 12 ms | 16 ms | 20 ms | 28 ms | chosen (first-half SD) |', '|---|---|---|---|---|---|---|']
    for scn, chn in (('patient2', 'R1-2'), ('patient2_16', 'R1-2'), ('patient2L', 'L2-3')):
        for lab in ('sync250', 'async250'):
            G = E5d[(E5d.scenario == scn) & (E5d.label == lab)]
            if not len(G):
                continue
            cs = [one(G[G.width_ms == w]) for w in (12, 16, 20, 28)]
            b = G.sort_values('firsthalf_sd').iloc[0]
            md.append(f"| {chn} ({b.fc_device:.1f} Hz) | {SHORT[lab]} | " + ' | '.join(cell(c) for c in cs) +
                      f" | {b.width_ms:g} ms ({b.firsthalf_sd:.1f}) |")
    md.append('')

H = load('diag_highbeta_noblank')
if H is not None:
    md += ['## High beta with no blanking at all (diag_highbeta.py; no artifact, window of 1 sample)', '',
           '| Device | Beta peak (truth) | ±45 (oracle-gated) |', '|---|---|---|']
    for r in H.itertuples():
        md.append(f"| {r.label} | {r.fpk:.1f} Hz | {r.all_acc45:.1f}% ({r.oracle_acc45:.1f}%) |")
    md.append('')

D = load('diag_patient2_4096')
if D is not None:
    md += ['## Why Elliot\'s 4096 Hz design does worse on the second patient (diag_p2.py)', '',
           '| Recording (first half) | beta-band power | 100-1000 Hz power | ratio |', '|---|---|---|---|']
    for r in D[D.check == 'hf_power'].itertuples():
        md.append(f"| {r.scenario} | {r.beta_power:.3g} | {r.hf_power:.3g} | {r.hf_over_beta:.3f} |")
    md += ['', '| 4096 Hz, nearest, no artifact | Channel (band) | ±45 (oracle-gated) / pulses/s |', '|---|---|---|']
    for r in D[D.check != 'hf_power'].itertuples():
        md.append(f"| {r.check} | {r.scenario} ({r.fc_device:.1f} Hz) | {r.all_acc45:.1f}% ({r.oracle_acc45:.1f}%) / {r.pulses_per_s:.1f} |")
    md.append('')

txt = '\n'.join(md)
(d / 'STEP5_TABLE.md').write_text(txt, encoding='utf-8')
print(txt)
