"""Write the step-8 figure module (chart8_code.txt) and its rows (results/next/step8/figure/chart8_rows_*.csv) from
results/next/step8/figure/chart8_closed.csv, chart8_coef.csv and chart8_state.csv.
Usage: python chart8_gen.py <results/next dir> <out dir> <title>"""
import math
import sys
from pathlib import Path

import pandas as pd

RN = Path(sys.argv[1])
OUT = Path(sys.argv[2])
TITLE = sys.argv[3]
F = RN / 'step8' / 'figure'
cl = pd.read_csv(F / 'chart8_closed.csv')
co = pd.read_csv(F / 'chart8_coef.csv')
stt = pd.read_csv(F / 'chart8_state.csv')
ORDER = ['float', 'w16', 'w14', 'w12', 'w8']
LAB = {'float': 'floating point', 'w16': '16 bits', 'w14': '14 bits', 'w12': '12 bits', 'w8': '8 bits'}
NAME = {'sync250': '250 Hz, low-order bandpass', 'ref4096': '4096 Hz, low-order bandpass',
        'elliot4096': '4096 Hz, Elliot’s 10th-order bandpass'}


def js(v):
    if isinstance(v, str):
        assert '"' not in v and "'" not in v, v
        return f"'{v}'"
    if isinstance(v, bool):
        return 'true' if v else 'false'
    return repr(round(float(v), 3))


def rows_js(recs):
    return '[' + ', '.join('{' + ', '.join(f'{k}:{js(v)}' for k, v in r.items()) + '}' for r in recs) + ']'


def num(v):
    return float(v) if v is not None and math.isfinite(v) else 0.0


CL = []
for c in NAME:
    for k, m in enumerate(ORDER):
        g = cl[(cl.chain == c) & (cl['mode'] == m) & (cl.gate == 'q75')].iloc[0]
        u = cl[(cl.chain == c) & (cl['mode'] == m) & (cl.gate == 'none')].iloc[0]
        ok = bool(math.isfinite(g.acc) and g.n_froze <= 17)
        CL.append(dict(slug=f'{c}-{m}', chain=c, name=NAME[c], mode=m, label=LAB[m], pos=k, ok=ok, acc=num(g.acc), lo=num(g.acc_lo),
                       hi=num(g.acc_hi), d=num(g.d_float), froze=int(g.n_froze), accu=num(u.acc), du=num(u.d_float),
                       frozeu=int(u.n_froze)))
CO = []
for (fs, blk), key, nm in (((250, 'lo4'), 'sync250', NAME['sync250']), ((4096, 'lo4'), 'ref4096', NAME['ref4096']),
                           ((4096, 'cheby10'), 'elliot4096', NAME['elliot4096'])):
    g = co[(co.fs == fs) & (co.block == blk)].sort_values('wc')
    for r in g.itertuples():
        CO.append(dict(slug=f'{key}-c{int(r.wc)}', chain=key, name=nm, wc=int(r.wc), ph=float(r.dphase_fc_max), med=float(r.dphase_fc_med),
                       unst=int(r.n_unstable)))
ST = []
for c in NAME:
    g = stt[stt.chain == c].sort_values('ws')
    for r in g.itertuples():
        ST.append(dict(slug=f'{c}-s{int(r.ws)}', chain=c, name=NAME[c], ws=int(r.ws), mean=100 * float(r.frozen_mean),
                       mx=100 * float(r.frozen_max), nhalf=int(r.n_half_frozen)))
pd.DataFrame(CL).to_csv(F / 'chart8_rows_closed.csv', index=False)
pd.DataFrame(CO).to_csv(F / 'chart8_rows_coef.csv', index=False)
pd.DataFrame(ST).to_csv(F / 'chart8_rows_state.csv', index=False)

code = (
    "export default () => <claude.Visualize data-claude-component='step8-fixed-point' sources={{closed:{kind:'data', data:__CL__}, "
    "coef:{kind:'data', data:__CO__}, state:{kind:'data', data:__ST__}}}>{({closed, coef, state, datum}) => { "
    "const chains = ['sync250', 'ref4096', 'elliot4096']; "
    "const stroke = c => c === 'sync250' ? 'var(--cds-chart-categorical-1)' : 'var(--cds-chart-muted)'; "
    "const dash = c => c === 'elliot4096' ? '5 4' : 'none'; "
    "const sgn = v => `${v >= 0 ? '+' : '−'}${Math.abs(v).toFixed(1)}`; "
    "const XC = k => 250 + k * 95; const YA = a => 290 - (a - 20) / 55 * 170; "
    "const live = c => closed.filter(r => r.chain === c && r.ok).sort((p, q) => p.pos - q.pos); "
    "const tipC = r => r.ok ? `${r.name}, ${r.label}, with the gate: ${r.acc.toFixed(1)}% within ±45° (${r.lo.toFixed(1)} to ${r.hi.toFixed(1)}), ${r.mode === 'float' ? 'the reference' : `${sgn(r.d)} points against floating point`}; froze in ${r.froze} of 34 hemispheres. No gate: ${r.frozeu >= 34 ? 'froze in all 34' : `${r.accu.toFixed(1)}%${r.mode === 'float' ? '' : ` (${sgn(r.du)})`}, froze in ${r.frozeu}`}` : `${r.name}, ${r.label}: froze in ${r.froze} of 34 hemispheres with the gate (${r.frozeu} without)${r.froze < 34 ? `; the other ${34 - r.froze} average ${r.acc.toFixed(1)}% within ±45°` : ``}`; "
    "const CX = w => 70 + (w - 6) / 18 * 270; const LY = v => 620 - (Math.log10(Math.max(v, 0.01)) + 2) / (Math.log10(200) + 2) * 160; "
    "const cline = c => coef.filter(r => r.chain === c).sort((p, q) => p.wc - q.wc); "
    "const tipK = r => `${r.name}, ${r.wc}-bit coefficients: phase at the beta peak moves up to ${r.ph.toFixed(r.ph < 1 ? 2 : 1)}° (median ${r.med.toFixed(r.med < 1 ? 2 : 1)}°)${r.unst > 0 ? `; a pole on or outside the unit circle in ${r.unst} of 34 hemispheres` : ''}`; "
    "const SX = w => 450 + (w - 8) / 8 * 250; const SY = v => 620 - v / 100 * 160; "
    "const sline = c => state.filter(r => r.chain === c).sort((p, q) => p.ws - q.ws); "
    "const tipS = r => `${r.name}, ${r.ws}-bit stored values in the bandpass: its output stood still ${r.mean.toFixed(1)}% of the first half on average (up to ${r.mx.toFixed(0)}%), more than half the time in ${r.nhalf} of 34 hemispheres`; "
    "return <svg viewBox='0 0 760 700' role='img' aria-label='__TITLE__' fontSize='12'> "
    "<text data-claude-text-id='title' x='20' y='26' fontSize='16' fill='var(--cds-text-primary)'>__TITLE__</text> "
    "<text data-claude-text-id='subtitle' x='20' y='47' fill='var(--cds-text-secondary)'>34 hemispheres, closed loop with the artifact · fixed gate at P75 · 95% intervals</text> "
    "<text data-claude-text-id='p1-title' x='20' y='80' fontSize='13' fill='var(--cds-text-primary)'>Closed loop: coefficients and stored values both rounded to the word length</text> "
    "<g data-claude-anchor='p1-legend' fontSize='11'>{chains.map((c, k) => <g key={`lg${c}`}><line x1={20 + k * 210} x2={44 + k * 210} y1='96' y2='96' stroke={stroke(c)} strokeWidth='2.5' strokeDasharray={dash(c)}/>"
    "<text x={50 + k * 210} y='100' fill='var(--cds-text-secondary)'>{closed.find(r => r.chain === c).name}</text></g>)}</g> "
    "<g data-claude-anchor='p1-y-axis' fontSize='11'>{[30, 40, 50, 60, 70].map(v => <g key={`ya${v}`}><line x1='230' x2='650' y1={YA(v)} y2={YA(v)} stroke='var(--cds-chart-grid)'/>"
    "<text x='220' y={YA(v) + 4} textAnchor='end' fill='var(--cds-text-secondary)'>{`${v}%`}</text></g>)}"
    "<text data-claude-text-id='p1-y-title' x='20' y='190' fill='var(--cds-text-secondary)'>Within ±45°</text></g> "
    "<g data-claude-anchor='chance'><line x1='230' x2='650' y1={YA(25)} y2={YA(25)} stroke='var(--cds-chart-reference)' strokeWidth='1.5' strokeDasharray='5 4'/>"
    "<text data-claude-text-id='chance-label' x='646' y='289' textAnchor='end' fontSize='11' fill='var(--cds-text-secondary)'>chance, 25%</text></g> "
    "<g data-claude-anchor='p1-x-axis' fontSize='11'>{live('sync250').map(r => <text key={`xa${r.mode}`} x={XC(r.pos)} y='308' textAnchor='middle' fill='var(--cds-text-secondary)'>{r.label}</text>)}</g> "
    "{chains.map(c => <g key={`cl${c}`} data-claude-anchor={`closed-${c}`}><polyline points={live(c).map(r => `${XC(r.pos)},${YA(r.acc)}`).join(' ')} fill='none' stroke={stroke(c)} strokeWidth='2.5' strokeDasharray={dash(c)}/>"
    "{live(c).map(r => <g key={r.slug}><line x1={XC(r.pos)} x2={XC(r.pos)} y1={YA(r.lo)} y2={YA(r.hi)} stroke={stroke(c)} strokeWidth='1.5'/>"
    "<circle cx={XC(r.pos)} cy={YA(r.acc)} r='5' fill={stroke(c)} {...datum(r, 'acc')}><title>{tipC(r)}</title></circle></g>)}</g>)} "
    "<g data-claude-anchor='froze-rows' fontSize='11'><text data-claude-text-id='froze-title' x='20' y='334' fill='var(--cds-text-primary)'>Hemispheres that froze, of 34</text>"
    "{chains.map((c, k) => <g key={`fr${c}`}><line x1='20' x2='40' y1={350 + k * 16} y2={350 + k * 16} stroke={stroke(c)} strokeWidth='2.5' strokeDasharray={dash(c)}/>"
    "<text x='48' y={354 + k * 16} fill='var(--cds-text-secondary)'>{c === 'sync250' ? '250 Hz' : (c === 'ref4096' ? '4096 Hz' : '4096 Hz, Elliot’s')}</text>"
    "{closed.filter(r => r.chain === c).map(r => <text key={`fz${r.slug}`} x={XC(r.pos)} y={354 + k * 16} textAnchor='middle' fill={r.froze > 0 ? 'var(--cds-text-primary)' : 'var(--cds-text-secondary)'} {...datum(r, 'froze')}><title>{tipC(r)}</title>{`${r.froze}`}</text>)}</g>)}</g> "
    "<text data-claude-text-id='p2-title' x='20' y='414' fontSize='13' fill='var(--cds-text-primary)'>Coefficients: phase change at the beta peak</text> "
    "<text data-claude-text-id='p2-note' x='20' y='432' fontSize='11' fill='var(--cds-text-secondary)'>Worst hemisphere · hollow: a pole on or outside the unit circle</text> "
    "<g data-claude-anchor='p2-y-axis' fontSize='11'>{[0.01, 0.1, 1, 10, 100].map(v => <g key={`ly${v}`}><line x1='70' x2='340' y1={LY(v)} y2={LY(v)} stroke={v === 1 ? 'var(--cds-chart-reference)' : 'var(--cds-chart-grid)'} strokeDasharray={v === 1 ? '5 4' : 'none'}/>"
    "<text x='62' y={LY(v) + 4} textAnchor='end' fill='var(--cds-text-secondary)'>{`${v}°`}</text></g>)}</g> "
    "<g data-claude-anchor='p2-x-axis' fontSize='11'>{[8, 12, 16, 20, 24].map(w => <text key={`cx${w}`} x={CX(w)} y='638' textAnchor='middle' fill='var(--cds-text-secondary)'>{`${w}`}</text>)}"
    "<text data-claude-text-id='p2-x-title' x='205' y='656' textAnchor='middle' fill='var(--cds-text-secondary)'>Coefficient bits</text></g> "
    "{chains.map(c => <g key={`co${c}`} data-claude-anchor={`coef-${c}`}><polyline points={cline(c).map(r => `${CX(r.wc)},${LY(r.ph)}`).join(' ')} fill='none' stroke={stroke(c)} strokeWidth='2' strokeDasharray={dash(c)}/>"
    "{cline(c).map(r => <circle key={r.slug} cx={CX(r.wc)} cy={LY(r.ph)} r='3.5' fill={r.unst > 0 ? 'none' : stroke(c)} stroke={stroke(c)} strokeWidth='1.5' {...datum(r, 'ph')}><title>{tipK(r)}</title></circle>)}</g>)} "
    "<text data-claude-text-id='p3-title' x='400' y='414' fontSize='13' fill='var(--cds-text-primary)'>Stored values: time the bandpass stood still</text> "
    "<text data-claude-text-id='p3-note' x='400' y='432' fontSize='11' fill='var(--cds-text-secondary)'>Only the bandpass rounded · mean over hemispheres, first half</text> "
    "<g data-claude-anchor='p3-y-axis' fontSize='11'>{[0, 25, 50, 75, 100].map(v => <g key={`sy${v}`}><line x1='450' x2='700' y1={SY(v)} y2={SY(v)} stroke={v === 0 ? 'var(--cds-chart-axis)' : 'var(--cds-chart-grid)'}/>"
    "<text x='442' y={SY(v) + 4} textAnchor='end' fill='var(--cds-text-secondary)'>{`${v}%`}</text></g>)}</g> "
    "<g data-claude-anchor='p3-x-axis' fontSize='11'>{[8, 10, 12, 14, 16].map(w => <text key={`sx${w}`} x={SX(w)} y='638' textAnchor='middle' fill='var(--cds-text-secondary)'>{`${w}`}</text>)}"
    "<text data-claude-text-id='p3-x-title' x='575' y='656' textAnchor='middle' fill='var(--cds-text-secondary)'>Stored-value bits</text></g> "
    "{chains.map(c => <g key={`st${c}`} data-claude-anchor={`state-${c}`}><polyline points={sline(c).map(r => `${SX(r.ws)},${SY(r.mean)}`).join(' ')} fill='none' stroke={stroke(c)} strokeWidth='2' strokeDasharray={dash(c)}/>"
    "{sline(c).map(r => <circle key={r.slug} cx={SX(r.ws)} cy={SY(r.mean)} r='4' fill={stroke(c)} {...datum(r, 'mean')}><title>{tipS(r)}</title></circle>)}</g>)} "
    "<text data-claude-text-id='footnote' x='20' y='688' fontSize='11' fill='var(--cds-text-secondary)'>__FOOT__</text> "
    "</svg>; }}</claude.Visualize>;"
)
FOOT = sys.argv[4] if len(sys.argv) > 4 else ''
code = (code.replace('__CL__', rows_js(CL)).replace('__CO__', rows_js(CO)).replace('__ST__', rows_js(ST))
        .replace('__TITLE__', TITLE).replace('__FOOT__', FOOT))
assert '"' not in code
(OUT / 'chart8_code.txt').write_text(code, encoding='utf-8')
print(len(code))
