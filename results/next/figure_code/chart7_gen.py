"""Write the step-7 figure module (chart7_code.txt) from results/next/step7/figure/chart7_est.csv and chart7_wake.csv
and step 5's 4096 - 250 Hz difference at 80% coverage. Usage: python chart7_gen.py <results/next dir> <out dir>"""
import json
import sys
from pathlib import Path

import pandas as pd

RN = Path(sys.argv[1])
OUT = Path(sys.argv[2])
est = pd.read_csv(RN / 'step7' / 'figure' / 'chart7_est.csv')
wake = pd.read_csv(RN / 'step7' / 'figure' / 'chart7_wake.csv')
s5 = json.loads((RN / 'step5' / 'step5_summary.json').read_text())
d4 = [r for r in s5['d4096'] if r['curve'] == 'fixed/nro' and abs(r['level'] - 0.8) < 1e-9][0]


def js(v):
    if isinstance(v, str):
        assert '"' not in v and "'" not in v, v
        return f"'{v}'"
    return repr(round(float(v), 2))


def rows_js(recs):
    return '[' + ', '.join('{' + ', '.join(f'{k}:{js(v)}' for k, v in r.items()) + '}' for r in recs) + ']'


E = []
for r in est.itertuples():
    E.append(dict(est=r.est, gate=r.gate, name=r.name, dcov=r.dcov, lo=r.dcov_lo, hi=r.dcov_hi, n=int(r.n_cov), compute=r.central_compute,
                  total=r.central_total, acc=r.acc, cov=r.cov, pps=r.pps))
W = []
for r in wake[wake.q == 75].itertuples():
    W.append(dict(slug=f'{r.init}-s{int(r.settle)}', init=r.init, label='Forced restart' if r.init == 'forced' else 'Kept state',
                  settle=int(r.settle), acc=r.acc, lo=r.lo, hi=r.hi, cov=r.cov, pps=r.pps, awake=r.awake, d=r.d_same_gate,
                  dlo=r.d_lo, dhi=r.d_hi, compute=r.compute, refc=r.ref_compute, total=r.total, reft=r.ref_total, ref=r.ref_acc))
REF = [dict(name='4096 Hz minus 250 Hz, fixed gate, 80% coverage (step 5)', d=d4['d'], lo=d4['lo'], hi=d4['hi'])]

code = (
    "export default () => <claude.Visualize data-claude-component='step7-estimators-wake' sources={{est:{kind:'data', data:__E__}, "
    "wake:{kind:'data', data:__W__}, rate:{kind:'data', data:__R__}}}>{({est, wake, rate, datum}) => { "
    "const order = ['nro', 'echt', 'sogi', 'ot', 'zc']; const X0 = 210, X1 = 560; const px = v => X0 + (v + 25) / 35 * (X1 - X0); "
    "const ry = k => 136 + order.indexOf(k) * 28; const gated = est.filter(r => r.gate === 'own75'); const ungated = est.filter(r => r.gate === 'none'); "
    "const sgn = v => `${v >= 0 ? '+' : '−'}${Math.abs(v).toFixed(1)}`; const R = rate.at(0); "
    "const tipE = r => `${r.name}, ${r.gate === 'own75' ? 'gated on its own amplitude at P75' : 'no gate'}: ${sgn(r.dcov)} points against the NRO at the same coverage (${r.lo.toFixed(1)} to ${r.hi.toFixed(1)}, ${r.n} hemispheres); ${r.acc.toFixed(1)}% within ±45°, ${r.cov.toFixed(0)}% of bursts, ${r.pps.toFixed(1)} pulses/s, compute ${r.compute.toFixed(1)} µW, total ${r.total.toFixed(1)} µW`; "
    "const col = r => r.est === 'echt' ? 'var(--cds-chart-categorical-1)' : 'var(--cds-chart-muted)'; "
    "const SX = s => 230 + s * 100; const WY = a => 520 - (a - 35) / 30 * 150; "
    "const line = k => wake.filter(r => r.init === k).sort((p, q) => p.settle - q.settle); "
    "const pts = k => line(k).map(r => `${SX(r.settle)},${WY(r.acc)}`).join(' '); const ref = wake.at(0).ref; "
    "const S0 = wake.find(r => r.init === 'forced' && r.settle === 0); "
    "const tipW = r => `${r.label}, settle ${r.settle} cycles: ${r.acc.toFixed(1)}% within ±45° (${r.lo.toFixed(1)} to ${r.hi.toFixed(1)}), ${sgn(r.d)} points against the NRO always on behind the same gate, ${r.cov.toFixed(0)}% of bursts, ${r.pps.toFixed(1)} pulses/s, awake ${r.awake.toFixed(0)}% of the time, compute ${r.compute.toFixed(2)} µW (always on ${r.refc.toFixed(2)})`; "
    "return <svg viewBox='0 0 760 610' role='img' aria-label='Only ecHT beats the NRO at the same coverage, at twice the compute' fontSize='12'> "
    "<text data-claude-text-id='title' x='20' y='26' fontSize='16' fill='var(--cds-text-primary)'>Only ecHT beats the NRO at the same coverage, at twice the compute</text> "
    "<text data-claude-text-id='subtitle' x='20' y='47' fill='var(--cds-text-secondary)'>34 hemispheres, 250 Hz with the artifact · 95% intervals · compute at the central assumptions</text> "
    "<text data-claude-text-id='p1-title' x='20' y='78' fontSize='13' fill='var(--cds-text-primary)'>Five phase estimators against the NRO at the same burst coverage</text> "
    "<text data-claude-text-id='p1-legend' x='20' y='96' fontSize='11' fill='var(--cds-text-secondary)'>Filled: gated on its own amplitude at P75 · hollow: no gate · dashed: 4096 minus 250 Hz with the fixed gate (step 5)</text> "
    "<g data-claude-anchor='p1-columns' fontSize='11'><text data-claude-text-id='col-gated' x='590' y='116' fill='var(--cds-text-secondary)'>With gate</text>"
    "<text data-claude-text-id='col-compute' x='670' y='116' fill='var(--cds-text-secondary)'>Compute</text></g> "
    "<g data-claude-anchor='p1-axis' fontSize='11'>{[-20, -10, 0, 10].map(v => <g key={`t${v}`}><line x1={px(v)} x2={px(v)} y1='122' y2='262' stroke={v === 0 ? 'var(--cds-chart-axis)' : 'var(--cds-chart-grid)'}/>"
    "<text x={px(v)} y='278' textAnchor='middle' fill='var(--cds-text-secondary)'>{v === 0 ? '0' : sgn(v).replace('.0', '')}</text></g>)}"
    "<text data-claude-text-id='p1-x-title' x={(X0 + X1) / 2} y='294' textAnchor='middle' fill='var(--cds-text-secondary)'>Accuracy minus the NRO’s at the same coverage, points within ±45°</text></g> "
    "<g data-claude-anchor='rate-reference'><line x1={px(R.d)} x2={px(R.d)} y1='122' y2='262' stroke='var(--cds-chart-reference)' strokeWidth='1.5' strokeDasharray='5 4' {...datum(R, 'd')}>"
    "<title>{`${R.name}: ${sgn(R.d)} points (${R.lo.toFixed(1)} to ${R.hi.toFixed(1)})`}</title></line></g> "
    "<g data-claude-anchor='estimators-ungated'>{ungated.map(r => <g key={`o${r.est}`}><line x1={px(r.lo)} x2={px(r.hi)} y1={ry(r.est) + 7} y2={ry(r.est) + 7} stroke='var(--cds-chart-muted)' strokeWidth='1.5'/>"
    "<circle cx={px(r.dcov)} cy={ry(r.est) + 7} r='4' fill='none' stroke='var(--cds-chart-muted)' strokeWidth='1.5' {...datum(r, 'dcov')}><title>{tipE(r)}</title></circle></g>)}</g> "
    "<g data-claude-anchor='estimators-gated'>{gated.map(r => <g key={`g${r.est}`} data-claude-anchor={`est-${r.est}`}><text x='200' y={ry(r.est) + 5} textAnchor='end' fill='var(--cds-text-primary)'>{r.name}</text>"
    "<line x1={px(r.lo)} x2={px(r.hi)} y1={ry(r.est) - 5} y2={ry(r.est) - 5} stroke={col(r)} strokeWidth='2.5'/>"
    "<circle cx={px(r.dcov)} cy={ry(r.est) - 5} r='5' fill={col(r)} {...datum(r, 'dcov')}><title>{tipE(r)}</title></circle>"
    "<text x='590' y={ry(r.est) + 5} fill='var(--cds-text-primary)' {...datum(r, 'dcov')}>{r.est === 'nro' ? 'reference' : sgn(r.dcov)}</text>"
    "<text x='670' y={ry(r.est) + 5} fill='var(--cds-text-primary)' {...datum(r, 'compute')}>{`${r.compute.toFixed(1)} µW`}</text></g>)}</g> "
    "<text data-claude-text-id='p2-title' x='20' y='334' fontSize='13' fill='var(--cds-text-primary)'>Waking the NRO with the 5 Hz envelope gate at P75: restart it on its forced response</text> "
    "<text data-claude-text-id='p2-note' x='20' y='352' fontSize='11' fill='var(--cds-text-secondary)'>No pulse for the settle time after each wake · dashed: the NRO always on behind the same gate</text> "
    "<g data-claude-anchor='p2-y-axis' fontSize='11'>{[40, 50, 60].map(v => <g key={`w${v}`}><line x1='230' x2='630' y1={WY(v)} y2={WY(v)} stroke='var(--cds-chart-grid)'/>"
    "<text x='220' y={WY(v) + 4} textAnchor='end' fill='var(--cds-text-secondary)'>{`${v}%`}</text></g>)}</g> "
    "<g data-claude-anchor='p2-x-axis' fontSize='11'><line x1='230' x2='630' y1='520' y2='520' stroke='var(--cds-chart-axis)'/>"
    "{line('forced').map(r => <text key={`x${r.settle}`} x={SX(r.settle)} y='536' textAnchor='middle' fill='var(--cds-text-secondary)'>{`${r.settle}`}</text>)}"
    "<text data-claude-text-id='p2-x-title' x='430' y='552' textAnchor='middle' fill='var(--cds-text-secondary)'>Settle time after each wake, beta cycles</text></g> "
    "<g data-claude-anchor='always-on-reference'><line x1='230' x2='630' y1={WY(ref)} y2={WY(ref)} stroke='var(--cds-chart-reference)' strokeWidth='1.5' strokeDasharray='5 4' {...datum(wake.at(0), 'ref')}>"
    "<title>{`NRO always on behind the same gate (step 5): ${ref.toFixed(1)}% within ±45°`}</title></line>"
    "<text x='234' y={WY(ref) - 7} fontSize='11' fill='var(--cds-text-secondary)' {...datum(wake.at(0), 'ref')}>{`NRO always on, same gate: ${ref.toFixed(1)}%`}</text></g> "
    "{['kept', 'forced'].map(k => <g key={k} data-claude-anchor={`wake-${k}`}><polyline points={pts(k)} fill='none' stroke='var(--cds-chart-muted)' strokeWidth={k === 'forced' ? 2.5 : 1.5} strokeDasharray={k === 'forced' ? 'none' : '4 3'}/>"
    "{line(k).map(r => <circle key={r.slug} cx={SX(r.settle)} cy={WY(r.acc)} r='4.5' fill={k === 'forced' ? 'var(--cds-chart-muted)' : 'none'} stroke='var(--cds-chart-muted)' strokeWidth='1.5' {...datum(r, 'acc')}><title>{tipW(r)}</title></circle>)}"
    "<text x='642' y={WY(line(k).at(-1).acc) + 4} fill='var(--cds-text-primary)' {...datum(line(k).at(-1), 'acc')}>{line(k).at(-1).label}</text></g>)} "
    "<g data-claude-anchor='coverage-row' fontSize='11'><text data-claude-text-id='cov-label' x='196' y='574' textAnchor='end' fill='var(--cds-text-secondary)'>Bursts covered, forced</text>"
    "{line('forced').map(r => <text key={`c${r.settle}`} x={SX(r.settle)} y='574' textAnchor='middle' fill='var(--cds-text-primary)' {...datum(r, 'cov')}>{`${r.cov.toFixed(0)}%`}</text>)}</g> "
    "<text x='20' y='598' fontSize='11' fill='var(--cds-text-secondary)' {...datum(S0, 'compute')}>{`Asleep ${(100 - S0.awake).toFixed(0)}% of the time: compute ${S0.compute.toFixed(1)} µW against ${S0.refc.toFixed(1)} µW always on, for ${sgn(S0.d)} points at no settle`}</text> "
    "</svg>; }}</claude.Visualize>;"
)
code = code.replace('__E__', rows_js(E)).replace('__W__', rows_js(W)).replace('__R__', rows_js(REF))
assert '"' not in code
(OUT / 'chart7_code.txt').write_text(code, encoding='utf-8')
pd.DataFrame(E).to_csv(RN / 'step7' / 'figure' / 'chart7_rows_est.csv', index=False)
pd.DataFrame(W).to_csv(RN / 'step7' / 'figure' / 'chart7_rows_wake.csv', index=False)
print(len(code))
