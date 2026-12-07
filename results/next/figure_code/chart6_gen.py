"""Step-6 chart: rows -> results/next/step6/figure/chart6_rows.csv and chart6_split.csv, module -> chart6_code.txt"""
import sys
from pathlib import Path

import pandas as pd

R = Path(sys.argv[1])
C = pd.read_csv(R / 'cohort_configs.csv')


def lab(r):
    return 'sweep' if r.curve in ('fixed/nro', 'rise/nro') and r.k == 1 else 'point'


rows = []
for r in C.itertuples():
    keep = (r.k == 1 and r.curve in ('rise/nro', 'fixed/nro') and (r.dev == 'sync250' or r.curve == 'fixed/nro')) \
        or (r.curve == 'none') or (r.dev == 'sync250' and r.curve == 'fixed/nro' and r.q == 75)
    if r.dev == 'ref4096' and r.curve == 'rise/nro':
        keep = False
    if not keep:
        continue
    series = {('sync250', 'rise/nro'): 'r250', ('sync250', 'fixed/nro'): 'f250', ('ref4096', 'fixed/nro'): 'f4096',
              ('sync250', 'none'): 'n250', ('ref4096', 'none'): 'n4096'}[(r.dev, r.curve)]
    if series == 'f250' and r.k > 1:
        series = 'fk250'
    rows.append(dict(series=series, dev=r.dev, curve=r.curve, q=int(r.q), k=int(r.k), acc=round(r.acc, 2), cov=round(100 * r.cov, 1),
                     pps=round(r.pps, 2), total=round(r.central_total, 2), lo=round(r.low_total, 2), hi=round(r.high_total, 2),
                     eon=round(r.central_E_on, 2)))
D = pd.DataFrame(rows).sort_values(['series', 'k', 'q'])
(R / 'figure').mkdir(exist_ok=True)
D.to_csv(R / 'figure' / 'chart6_rows.csv', index=False)
KEYS = [('sync250', 'none', 100, 1, '250 Hz, no gate'), ('sync250', 'fixed/nro', 75, 1, '250 Hz, fixed gate'),
        ('sync250', 'rise/nro', 75, 1, '250 Hz, rising gate'), ('ref4096', 'none', 100, 1, '4096 Hz, no gate'),
        ('ref4096', 'fixed/nro', 75, 1, '4096 Hz, fixed gate')]
sp = []
for dev, curve, q, k, name in KEYS:
    r = C[(C.dev == dev) & (C.curve == curve) & (C.q == q) & (C.k == k)].iloc[0]
    sp.append(dict(name=name, dev=dev, curve=curve, q=q, k=k, compute=round(r.central_compute, 2), sensing=round(r.central_sensing, 2),
                   stim=round(r.central_stim, 2), total=round(r.central_total, 2), lo=round(r.low_total, 2), hi=round(r.high_total, 2),
                   acc=round(r.acc, 2)))
S = pd.DataFrame(sp)
S.to_csv(R / 'figure' / 'chart6_split.csv', index=False)


def js(d):
    out = []
    for k, v in d.items():
        if isinstance(v, str):
            out.append(f"{k}:'{v}'")
        elif isinstance(v, float):
            out.append(f"{k}:{v:g}")
        else:
            out.append(f"{k}:{v}")
    return '{' + ', '.join(out) + '}'


R1 = ', '.join(js(dict(series=r.series, q=int(r.q), k=int(r.k), acc=float(r.acc), cov=float(r.cov), pps=float(r.pps), total=float(r.total),
                       lo=float(r.lo), hi=float(r.hi), eon=float(r.eon))) for r in D.itertuples())
S1 = ', '.join(js(dict(name=r.name, slug=f"{r.dev}-{r.curve.replace('/', '-')}", compute=float(r.compute), sensing=float(r.sensing),
                       stim=float(r.stim), total=float(r.total), lo=float(r.lo), hi=float(r.hi))) for r in S.itertuples())
SER = [dict(key='r250', name='250 Hz, rising gate', role='accent'), dict(key='f250', name='250 Hz, fixed gate', role='base'),
       dict(key='f4096', name='4096 Hz, fixed gate', role='base2'), dict(key='fk250', name='250 Hz, fixed gate, every 2nd or 3rd cycle', role='k'),
       dict(key='n250', name='250 Hz, no gate, every 1st to 3rd cycle', role='none'), dict(key='n4096', name='4096 Hz, no gate, every 1st to 3rd cycle', role='none2')]
SE = ', '.join(js(s) for s in SER)
PARTS = [dict(key='stim', name='Stimulation', op=1.0), dict(key='compute', name='Compute', op=0.55), dict(key='sensing', name='Sensing', op=0.25)]
PA = ', '.join(js(p) for p in PARTS)

code = (
    "export default () => <claude.Visualize data-claude-component='step6-accuracy-power' sources={{"
    f"rows:{{kind:'data', data:[{R1}]}}, split:{{kind:'data', data:[{S1}]}}, series:{{kind:'data', data:[{SE}]}}, parts:{{kind:'data', data:[{PA}]}}"
    "}}>{({rows, split, series, parts, datum}) => { "
    "const X0 = 80, X1 = 690, Y0 = 118, Y1 = 380; "
    "const lx = v => Math.log10(v); "
    "const px = p => X0 + (lx(p) - lx(4)) / (lx(100) - lx(4)) * (X1 - X0); "
    "const py = a => Y1 - (a - 45) / 45 * (Y1 - Y0); "
    "const of = k => rows.filter(r => r.series === k).sort((p, q) => p.total - q.total); "
    "const sr = k => series.find(s => s.key === k); "
    "const pts = k => of(k).map(r => `${px(r.total)},${py(r.acc)}`).join(' '); "
    "const col = s => s.role === 'accent' ? 'var(--cds-chart-categorical-1)' : 'var(--cds-chart-muted)'; "
    "const dash = s => s.role === 'base2' || s.role === 'none2' ? '5 4' : 'none'; "
    "const tip = (s, r) => `${s.name}${r.q < 100 ? `, P${r.q}` : ''}${r.k > 1 ? `, every ${r.k === 2 ? '2nd' : '3rd'} cycle` : ''}: ${r.acc.toFixed(1)}% within ±45°, ${r.cov.toFixed(0)}% of bursts, ${r.pps.toFixed(1)} pulses/s, ${r.total.toFixed(1)} µW (${r.lo.toFixed(1)} to ${r.hi.toFixed(1)}), ${r.eon.toFixed(1)} µJ per on-target pulse`; "
    "const at = (k, q) => of(k).find(r => r.q === q && r.k === 1); "
    "const F2 = at('f250', 75), F4 = at('f4096', 75), R2 = at('r250', 75); "
    "const SX0 = 190, SX1 = 640, SY0 = 470; "
    "const sx = v => SX0 + v / 75 * (SX1 - SX0); "
    "const sy = r => SY0 + split.indexOf(r) * 24; "
    "const part = (r, key) => key === 'stim' ? r.stim : key === 'compute' ? r.compute : r.sensing; "
    "const before = (r, key) => key === 'stim' ? 0 : key === 'compute' ? r.stim : r.stim + r.compute; "
    "return <svg viewBox='0 0 760 620' role='img' aria-label='At the same gate 250 Hz needs a fifth of the power of 4096 Hz' fontSize='12'> "
    "<text data-claude-text-id='title' x='20' y='26' fontSize='16' fill='var(--cds-text-primary)'>At the same gate 250 Hz needs a fifth of the power of 4096 Hz</text> "
    "<text data-claude-text-id='subtitle' x='20' y='47' fill='var(--cds-text-secondary)'>34 hemispheres, with the artifact · mean power at the central assumptions (hover: low to high) · gates swept P25 to P95; ringed: P75</text> "
    "<g data-claude-anchor='legend' fontSize='11'>"
    "<line x1='20' x2='38' y1='68' y2='68' stroke='var(--cds-chart-categorical-1)' strokeWidth='2'/><text x='44' y='72' fill='var(--cds-text-secondary)'>{sr('r250').name}</text>"
    "<line x1='190' x2='208' y1='68' y2='68' stroke='var(--cds-chart-muted)' strokeWidth='2'/><text x='214' y='72' fill='var(--cds-text-secondary)'>{sr('f250').name}</text>"
    "<line x1='350' x2='368' y1='68' y2='68' stroke='var(--cds-chart-muted)' strokeWidth='2' strokeDasharray='5 4'/><text x='374' y='72' fill='var(--cds-text-secondary)'>{sr('f4096').name}</text>"
    "<rect x='25' y='84' width='8' height='8' fill='var(--cds-chart-muted)'/><text x='44' y='92' fill='var(--cds-text-secondary)'>{sr('fk250').name}</text>"
    "<circle cx='379' cy='88' r='4' fill='none' stroke='var(--cds-chart-muted)' strokeWidth='1.5'/><text data-claude-text-id='legend-nogate' x='390' y='92' fill='var(--cds-text-secondary)'>No gate, every 1st to 3rd cycle (k1 to k3; dashed: 4096 Hz)</text>"
    "</g> "
    "<g data-claude-anchor='y-axis' fontSize='11'>{[50, 60, 70, 80, 90].map(v => <g key={`y${v}`}><line x1={X0} x2={X1} y1={py(v)} y2={py(v)} stroke='var(--cds-chart-grid)'/><text x={X0 - 8} y={py(v) + 4} textAnchor='end' fill='var(--cds-text-secondary)'>{`${v}%`}</text></g>)}"
    "<text data-claude-text-id='y-title' x='20' y='110' fill='var(--cds-text-secondary)'>Pulses within ±45° of the target</text></g> "
    "<g data-claude-anchor='x-axis' fontSize='11'><line x1={X0} x2={X1} y1={Y1} y2={Y1} stroke='var(--cds-chart-axis)'/>{[5, 10, 20, 50, 100].map(v => <text key={`x${v}`} x={px(v)} y={Y1 + 16} textAnchor='middle' fill='var(--cds-text-secondary)'>{`${v}`}</text>)}"
    "<text data-claude-text-id='x-title' x={(X0 + X1) / 2} y={Y1 + 34} textAnchor='middle' fill='var(--cds-text-secondary)'>Mean power, µW (log scale): compute + sensing + stimulation</text></g> "
    "{['f4096', 'f250', 'r250'].map(k => <g key={k} data-claude-anchor={`series-${k}`}><polyline points={pts(k)} fill='none' stroke={col(sr(k))} strokeWidth='2' strokeDasharray={dash(sr(k))}/>"
    "{of(k).map(r => <circle key={`${k}${r.q}`} cx={px(r.total)} cy={py(r.acc)} r={r.q === 75 ? 5 : 3.5} fill={col(sr(k))} stroke={r.q === 75 ? 'var(--cds-text-primary)' : 'none'} strokeWidth='1' {...datum(r, 'acc')}><title>{tip(sr(k), r)}</title></circle>)}</g>)} "
    "{['n250', 'n4096'].map(k => <g key={k} data-claude-anchor={`series-${k}`}><polyline points={pts(k)} fill='none' stroke='var(--cds-chart-muted)' strokeWidth='1' strokeDasharray={dash(sr(k))}/>"
    "{of(k).map(r => <g key={`${k}${r.k}`}><circle cx={px(r.total)} cy={py(r.acc)} r='4.5' fill='none' stroke='var(--cds-chart-muted)' strokeWidth='1.5' {...datum(r, 'acc')}><title>{tip(sr(k), r)}</title></circle>"
    "<text x={px(r.total)} y={py(r.acc) - 9} textAnchor='middle' fontSize='10' fill='var(--cds-text-secondary)'>{`k${r.k}`}</text></g>)}</g>)} "
    "<g data-claude-anchor='series-fk250'>{of('fk250').map(r => <g key={`fk${r.k}`}><rect x={px(r.total) - 4} y={py(r.acc) - 4} width='8' height='8' fill='var(--cds-chart-muted)' {...datum(r, 'acc')}><title>{tip(sr('fk250'), r)}</title></rect>"
    "<text x={px(r.total) - 8} y={py(r.acc) + 4} textAnchor='end' fontSize='10' fill='var(--cds-text-secondary)'>{`k${r.k}`}</text></g>)}</g> "
    "<g data-claude-anchor='p75-notes' fontSize='11'>"
    "<text x={px(R2.total) + 9} y={py(R2.acc) - 8} fill='var(--cds-text-primary)' {...datum(R2, 'total')}>{`${R2.total.toFixed(1)} µW, ${R2.acc.toFixed(1)}%, ${R2.cov.toFixed(0)}% of bursts`}</text>"
    "<text x={px(F4.total) - 9} y={py(F4.acc) + 4} textAnchor='end' fill='var(--cds-text-primary)' {...datum(F4, 'total')}>{`${F4.total.toFixed(1)} µW, ×${(F4.total / F2.total).toFixed(1)} the 250 Hz fixed gate`}<title>{`Fixed gate at P75: ${F4.total.toFixed(1)} µW at 4096 Hz (${F4.acc.toFixed(1)}%, ${F4.cov.toFixed(0)}% of bursts) against ${F2.total.toFixed(1)} µW at 250 Hz (${F2.acc.toFixed(1)}%, ${F2.cov.toFixed(0)}% of bursts)`}</title></text></g> "
    "<g data-claude-anchor='split-panel'>"
    "<text data-claude-text-id='split-title' x='20' y='440' fontSize='13' fill='var(--cds-text-primary)'>Where the power goes: stimulation without a gate at 250 Hz, compute at 4096 Hz</text>"
    "{parts.map(p => <g key={p.key}><rect x={SX0 + parts.indexOf(p) * 110} y='450' width='10' height='10' fill='var(--cds-chart-muted)' fillOpacity={p.op}/><text x={SX0 + 14 + parts.indexOf(p) * 110} y='459' fontSize='11' fill='var(--cds-text-secondary)'>{p.name}</text></g>)}"
    "{[0, 25, 50, 75].map(v => <g key={`s${v}`}><line x1={sx(v)} x2={sx(v)} y1={SY0 + 8} y2={SY0 + 24 * split.length + 2} stroke='var(--cds-chart-grid)'/><text x={sx(v)} y={SY0 + 24 * split.length + 16} textAnchor='middle' fontSize='11' fill='var(--cds-text-secondary)'>{`${v} µW`}</text></g>)}"
    "{split.map(r => <g key={r.slug} data-claude-anchor={`split-${r.slug}`}><text x={SX0 - 10} y={sy(r) + 24} textAnchor='end' fontSize='11' fill='var(--cds-text-secondary)'>{r.name}</text>"
    "{parts.map(p => <rect key={p.key} x={sx(before(r, p.key)) + 1} y={sy(r) + 13} width={Math.max(sx(part(r, p.key)) - SX0 - 2, 1)} height='15' fill='var(--cds-chart-muted)' fillOpacity={p.op} {...datum(r, p.key)}><title>{`${r.name}: ${p.name.toLowerCase()} ${part(r, p.key).toFixed(1)} µW of ${r.total.toFixed(1)} (${(100 * part(r, p.key) / r.total).toFixed(0)}%)`}</title></rect>)}"
    "<text x={sx(r.total) + 8} y={sy(r) + 24} fontSize='11' fill='var(--cds-text-primary)' {...datum(r, 'total')}>{`${r.total.toFixed(1)} µW, stimulation ${(100 * r.stim / r.total).toFixed(0)}%`}<title>{`${r.name}: ${r.total.toFixed(1)} µW at the central assumptions, ${r.lo.toFixed(1)} to ${r.hi.toFixed(1)} at the low and high ones`}</title></text></g>)}</g> "
    "</svg>; }}</claude.Visualize>;"
)
Path(__file__).with_name('chart6_code.txt').write_text(code, encoding='utf-8')
print(len(code))
print(D.to_string())
print(S.to_string())
