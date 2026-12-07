"""Build the step-5 chart module (one line) from results/next/step5/figure/chart5_rows.csv, step5_matched.csv and
edge/edge_summary.json. Prints the module to chart5_code.txt beside this script."""
import json
import sys
from pathlib import Path

import pandas as pd

R = Path(sys.argv[1])
rows = pd.read_csv(R / 'figure' / 'chart5_rows.csv')
rows = rows[(rows.dev == 'sync250') & rows.curve.isin(['none', 'fixed/nro', 'rise/nro', 'oracle', 'fixed/hil', 'fixed/rlp', 'fixed/snr'])]
m = pd.read_csv(R / 'step5_matched.csv')
mr = m[(m.x == 'cov') & (m.level == 0.8) & (m.dev == 'sync250') & (m.curve == 'rise/nro')].iloc[0]
mf = m[(m.x == 'cov') & (m.level == 0.8) & (m.dev == 'sync250') & (m.curve == 'fixed/nro')].iloc[0]
edge = json.loads((R / 'edge' / 'edge_summary.json').read_text())
summ = json.loads((R / 'step5_summary.json').read_text()) if (R / 'step5_summary.json').exists() else {}


def js_row(d):
    out = []
    for k, v in d.items():
        if isinstance(v, str):
            out.append(f"{k}:'{v}'")
        else:
            out.append(f"{k}:{v:g}" if isinstance(v, float) else f"{k}:{v}")
    return '{' + ', '.join(out) + '}'


R1 = [js_row(dict(curve=r.curve, q=int(r.q), acc=round(r.acc, 2), lo=round(r.lo, 2), hi=round(r.hi, 2), pps=round(r.pps, 2),
                  cov=round(r.cov, 2))) for r in rows.itertuples()]
SER = [dict(key='rise/nro', name='Rising NRO amplitude', role='accent', slug='rise'),
       dict(key='fixed/nro', name='Fixed NRO amplitude (step 3’s gate at P75)', role='base', slug='fixed'),
       dict(key='oracle', name='Truth envelope, not causal', role='ref', slug='oracle'),
       dict(key='fixed/hil', name='Hilbert envelope', role='other', slug='hilbert'),
       dict(key='fixed/rlp', name='Rectified and low-passed', role='other', slug='rlp'),
       dict(key='fixed/snr', name='Narrowband SNR', role='other', slug='snr'),
       dict(key='none', name='No gate', role='none', slug='none')]
S1 = [js_row(s) for s in SER]
MAT = js_row(dict(cov=80, d=round(mr.d_fixed, 2), lo=round(mr.d_lo, 2), hi=round(mr.d_hi, 2), n=int(mr.n_paired),
                  rise=round(mr.acc, 2), fixed=round(mf.acc, 2)))
EDGE_ORDER = [('none', 'No gate'), ('fixed/nro', 'Fixed NRO amplitude'), ('rise/nro', 'Rising NRO amplitude'), ('oracle', 'Truth envelope')]
E1 = [js_row(dict(curve=k, name=nm, rise=round(edge[k]['acc_rise'], 2), fall=round(edge[k]['acc_fall'], 2),
                  share=round(100 * edge[k]['share_fall_of_inburst'], 1), d=round(edge[k]['rise_minus_fall'], 2),
                  lo=round(edge[k]['ci'][0], 2), hi=round(edge[k]['ci'][1], 2), n=edge[k]['n_hemis'],
                  better=edge[k]['hemis_rise_better'])) for k, nm in EDGE_ORDER if k in edge]
META = js_row(dict(hemis=34, patients=19))

code = (
    "export default () => <claude.Visualize data-claude-component='step5-gates-coverage' sources={{"
    f"rows:{{kind:'data', data:[{', '.join(R1)}]}}, "
    f"series:{{kind:'data', data:[{', '.join(S1)}]}}, "
    f"matched:{{kind:'data', data:[{MAT}]}}, "
    f"edge:{{kind:'data', data:[{', '.join(E1)}]}}, "
    f"meta:{{kind:'data', data:[{META}]}}"
    "}}>{({rows, series, matched, edge, meta, datum}) => { "
    "const X0 = 80, X1 = 690, Y0 = 122, Y1 = 400; "
    "const px = c => X0 + (c - 20) / 80 * (X1 - X0); "
    "const py = a => Y1 - (a - 45) / 45 * (Y1 - Y0); "
    "const of = k => rows.filter(r => r.curve === k).sort((p, q) => q.q - p.q); "
    "const sr = k => series.find(s => s.key === k); "
    "const pts = k => of(k).map(r => `${px(r.cov)},${py(r.acc)}`).join(' '); "
    "const stroke = s => s.role === 'accent' ? 'var(--cds-chart-categorical-1)' : s.role === 'ref' ? 'var(--cds-chart-reference)' : 'var(--cds-chart-muted)'; "
    "const op = s => s.role === 'other' ? 0.45 : 1; "
    "const tip = (s, r) => `${s.name}, P${r.q}: ${r.acc.toFixed(1)}% within ±45° [${r.lo.toFixed(1)}, ${r.hi.toFixed(1)}], ${r.cov.toFixed(0)}% of bursts, ${r.pps.toFixed(1)} pulses/s`; "
    "const lines = series.filter(s => s.role !== 'none'); "
    "const order = ['other', 'ref', 'base', 'accent']; "
    "const drawn = [...lines].sort((p, q) => order.indexOf(p.role) - order.indexOf(q.role)); "
    "const M = matched.at(0), K = meta.at(0); "
    "const nr = of('none').at(0), sN = sr('none'), sR = sr('rise/nro'), sF = sr('fixed/nro'), sO = sr('oracle'); "
    "const rR = of('rise/nro').find(r => r.q === 95), rF = of('fixed/nro').find(r => r.q === 85), rO = of('oracle').find(r => r.q === 50); "
    "const others = series.filter(s => s.role === 'other').map(s => s.name).join(' · '); "
    "const EX0 = 215, EX1 = 515, EY0 = 514; "
    "const ex = a => EX0 + (a - 40) / 60 * (EX1 - EX0); "
    "const ey = r => EY0 + edge.indexOf(r) * 24; "
    "const sg = v => (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(v).toFixed(1); "
    "return <svg viewBox='0 0 760 625' role='img' aria-label='Gating on a rising amplitude adds 6 points at the same burst coverage' fontSize='12'> "
    "<text data-claude-text-id='title' x='20' y='26' fontSize='16' fill='var(--cds-text-primary)'>Gating on a rising amplitude adds 6 points at the same burst coverage</text> "
    "<text x='20' y='47' fill='var(--cds-text-secondary)'>{`${K.hemis} hemispheres from ${K.patients} patients · 250 Hz with the artifact · one dot per threshold, first-half P25 to P95; ringed: P75`}</text> "
    "<g data-claude-anchor='legend' fontSize='11'> "
    "<line x1='20' x2='38' y1='68' y2='68' stroke='var(--cds-chart-categorical-1)' strokeWidth='2'/><circle cx='29' cy='68' r='3.5' fill='var(--cds-chart-categorical-1)'/><text x='44' y='72' fill='var(--cds-text-secondary)'>{sR.name}</text> "
    "<line x1='180' x2='198' y1='68' y2='68' stroke='var(--cds-chart-muted)' strokeWidth='2'/><circle cx='189' cy='68' r='3.5' fill='var(--cds-chart-muted)'/><text x='204' y='72' fill='var(--cds-text-secondary)'>{sF.name}</text> "
    "<line x1='20' x2='38' y1='88' y2='88' stroke='var(--cds-chart-reference)' strokeWidth='2' strokeDasharray='4 3'/><text x='44' y='92' fill='var(--cds-text-secondary)'>{sO.name}</text> "
    "<line x1='215' x2='233' y1='88' y2='88' stroke='var(--cds-chart-muted)' strokeOpacity='0.45' strokeWidth='2'/><text x='239' y='92' fill='var(--cds-text-secondary)'>{others}</text> "
    "<circle cx='614' cy='88' r='4' fill='none' stroke='var(--cds-chart-muted)' strokeWidth='1.5'/><text x='624' y='92' fill='var(--cds-text-secondary)'>{sN.name}</text> "
    "</g> "
    "<g data-claude-anchor='y-axis' fontSize='11'>{[50, 60, 70, 80, 90].map(v => <g key={`y${v}`}><line x1={X0} x2={X1} y1={py(v)} y2={py(v)} stroke='var(--cds-chart-grid)'/><text x={X0 - 8} y={py(v) + 4} textAnchor='end' fill='var(--cds-text-secondary)'>{`${v}%`}</text></g>)}"
    "<text data-claude-text-id='y-title' x='20' y='112' fill='var(--cds-text-secondary)'>Pulses within ±45° of the target</text></g> "
    "<g data-claude-anchor='x-axis' fontSize='11'><line x1={X0} x2={X1} y1={Y1} y2={Y1} stroke='var(--cds-chart-axis)'/>{[20, 40, 60, 80, 100].map(v => <text key={`x${v}`} x={px(v)} y={Y1 + 16} textAnchor='middle' fill='var(--cds-text-secondary)'>{`${v}%`}</text>)}"
    "<text data-claude-text-id='x-title' x={(X0 + X1) / 2} y={Y1 + 34} textAnchor='middle' fill='var(--cds-text-secondary)'>Truth bursts that get at least one pulse (second half)</text></g> "
    "<g data-claude-anchor='matched-80'><line x1={px(M.cov)} x2={px(M.cov)} y1={Y0} y2={Y1} stroke='var(--cds-chart-reference)' strokeDasharray='2 3'/>"
    "<text x={px(M.cov) + 6} y={Y0 + 12} fontSize='11' fill='var(--cds-text-primary)' {...datum(M, 'd')}>{`${sg(M.d)} points [${sg(M.lo)}, ${sg(M.hi)}]`}<title>{`${sR.name} minus ${sF.name.split(' (').at(0)} at ${M.cov}% coverage, paired over ${M.n} hemispheres: ${M.rise.toFixed(1)}% against ${M.fixed.toFixed(1)}%`}</title></text><text x={px(M.cov) + 6} y={Y0 + 26} fontSize='11' fill='var(--cds-text-secondary)'>{`at ${M.cov}% coverage`}</text></g> "
    "{drawn.map(s => <g key={s.key} data-claude-anchor={`series-${s.slug}`}><polyline points={pts(s.key)} fill='none' stroke={stroke(s)} strokeOpacity={op(s)} strokeWidth={s.role === 'other' ? 1.5 : 2} strokeDasharray={s.role === 'ref' ? '5 4' : 'none'}/>"
    "{of(s.key).map(r => <circle key={`${s.slug}${r.q}`} cx={px(r.cov)} cy={py(r.acc)} r={r.q === 75 ? 5 : 3.5} fill={s.role === 'ref' ? 'var(--cds-chart-reference)' : stroke(s)} fillOpacity={op(s)} stroke={r.q === 75 ? 'var(--cds-text-primary)' : 'none'} strokeWidth='1' {...datum(r, 'acc')}><title>{tip(s, r)}</title></circle>)}</g>)} "
    "<g data-claude-anchor='series-none'><circle cx={px(nr.cov)} cy={py(nr.acc)} r='4.5' fill='none' stroke='var(--cds-chart-muted)' strokeWidth='1.5' {...datum(nr, 'acc')}><title>{`${sN.name}: ${nr.acc.toFixed(1)}% within ±45° [${nr.lo.toFixed(1)}, ${nr.hi.toFixed(1)}], ${nr.cov.toFixed(0)}% of bursts, ${nr.pps.toFixed(1)} pulses/s`}</title></circle>"
    "<text x={px(nr.cov) - 9} y={py(nr.acc) + 4} textAnchor='end' fontSize='11' fill='var(--cds-text-secondary)'>{sN.name}</text></g> "
    "<g data-claude-anchor='direct-labels' fontSize='11'>"
    "<text x={px(rR.cov) + 10} y={py(rR.acc) - 8} fill='var(--cds-text-primary)'>{sR.name}</text>"
    "<text x={px(rF.cov) - 8} y={py(rF.acc) + 18} textAnchor='end' fill='var(--cds-text-secondary)'>{sF.name.split(' (').at(0)}</text>"
    "<text x={px(rO.cov) + 8} y={py(rO.acc)} fill='var(--cds-text-secondary)'>{sO.name.split(',').at(0).split(' ').map((w, j) => <tspan key={w} x={px(rO.cov) + 8} dy={j === 0 ? 0 : 13}>{w}</tspan>)}</text></g> "
    "<g data-claude-anchor='edge-panel'>"
    "<text data-claude-text-id='edge-title' x='20' y='458' fontSize='13' fill='var(--cds-text-primary)'>Why: pulses late in a burst are accurate, early ones are not</text>"
    "<text data-claude-text-id='edge-sub' x='20' y='475' fontSize='11' fill='var(--cds-text-secondary)'>In-burst pulses within ±45°, split by whether the truth envelope is rising (hollow) or falling (filled) at the pulse; gates at P75</text>""<text data-claude-text-id='edge-col-d' x='535' y='497' fontSize='11' fill='var(--cds-text-secondary)'>Falling minus rising</text>""<text data-claude-text-id='edge-col-share' x='665' y='497' fontSize='11' fill='var(--cds-text-secondary)'>On falling half</text>"
    "{[40, 60, 80, 100].map(v => <g key={`e${v}`}><line x1={ex(v)} x2={ex(v)} y1={EY0 - 8} y2={EY0 + 24 * edge.length - 16} stroke='var(--cds-chart-grid)'/><text x={ex(v)} y={EY0 + 24 * edge.length} textAnchor='middle' fontSize='11' fill='var(--cds-text-secondary)'>{`${v}%`}</text></g>)}"
    "{edge.map(r => <g key={r.curve} data-claude-anchor={`edge-${series.find(s => s.key === r.curve).slug}`}>"
    "<text x={EX0 - 12} y={ey(r) + 4} textAnchor='end' fontSize='11' fill='var(--cds-text-secondary)'>{r.name}</text>"
    "<line x1={ex(r.rise)} x2={ex(r.fall)} y1={ey(r)} y2={ey(r)} stroke={r.curve === 'rise/nro' ? 'var(--cds-chart-categorical-1)' : 'var(--cds-chart-muted)'} strokeWidth='2'/>"
    "<circle cx={ex(r.rise)} cy={ey(r)} r='4.5' fill='none' stroke={r.curve === 'rise/nro' ? 'var(--cds-chart-categorical-1)' : 'var(--cds-chart-muted)'} strokeWidth='1.5' {...datum(r, 'rise')}><title>{`${r.name}: ${r.rise.toFixed(1)}% within ±45° on the rising half`}</title></circle>"
    "<circle cx={ex(r.fall)} cy={ey(r)} r='4.5' fill={r.curve === 'rise/nro' ? 'var(--cds-chart-categorical-1)' : 'var(--cds-chart-muted)'} {...datum(r, 'fall')}><title>{`${r.name}: ${r.fall.toFixed(1)}% within ±45° on the falling half; ${r.share.toFixed(0)}% of its in-burst pulses fall there`}</title></circle>"
    "<text x='535' y={ey(r) + 4} fontSize='11' fill='var(--cds-text-primary)' {...datum(r, 'd')}>{`${sg(-r.d)} points`}<title>{`${r.name}: falling minus rising half ${sg(-r.d)} points [${sg(-r.hi)}, ${sg(-r.lo)}]; the falling half is better in ${r.n - r.better} of ${r.n} hemispheres`}</title></text>""<text x='665' y={ey(r) + 4} fontSize='11' fill='var(--cds-text-secondary)' {...datum(r, 'share')}>{`${r.share.toFixed(0)}%`}</text>"
    "</g>)}</g> "
    "</svg>; }}</claude.Visualize>;"
)
out = Path(__file__).with_name('chart5_code.txt')
out.write_text(code, encoding='utf-8')
print(len(code), 'chars')
print(code[:300])
