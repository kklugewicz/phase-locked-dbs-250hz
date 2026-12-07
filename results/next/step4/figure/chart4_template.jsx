export default () => <claude.Visualize data-claude-component='step4-budget-vs-beta' sources={{rows:{kind:'data', data:__ROWS__}, blank:{kind:'data', data:__BLANK__}, fit:{kind:'data', data:[__FIT__]}, series:{kind:'data', data:[{key:'m', name:'Measured, one dot per hemisphere', short:'measured'},{key:'p', name:'Predicted from the first half', short:'predicted'},{key:'w', name:'Firing-window part of the jitter', short:'firing window'},{key:'f', name:'filters only', short:'filters only'},{key:'a', name:'With the artifact', short:'with the artifact'},{key:'b', name:'Bridging only', short:'bridging only'},{key:'l', name:'Bridging fit', short:'fit'}]}}}>{({rows, blank, fit, series, datum}) => {
const W = 190, X1 = 56, X2 = 306, X3 = 556;
const A = {y0: 126, y1: 256}, B = {y0: 358, y1: 488};
const fx = (x0, f) => x0 + (f - 12) / 19 * W;
const ys = (v, lo, hi, R) => R.y1 - (v - lo) / (hi - lo) * (R.y1 - R.y0);
const val = (r, col) => col === 'lagM' ? r.lagM : col === 'lagP' ? r.lagP : col === 'delM' ? r.delM : col === 'delP' ? r.delP : col === 'trgM' ? r.trgM : col === 'trgP' ? r.trgP : col === 'win' ? r.win : col === 'bpM' ? r.bpM : col === 'bpP' ? r.bpP : col === 'alM' ? r.alM : col === 'alP' ? r.alP : r.al0;
const n = rows.length;
const mean = col => rows.reduce((s, r) => s + val(r, col), 0) / n;
const mf = rows.reduce((s, r) => s + r.f, 0) / n;
const sxx = rows.reduce((s, r) => s + (r.f - mf) * (r.f - mf), 0);
const slope = col => { const mv = mean(col); return rows.reduce((s, r) => s + (r.f - mf) * (val(r, col) - mv), 0) / sxx; };
const nameOf = k => series.find(s => s.key === k).name;
const shortOf = k => series.find(s => s.key === k).short;
const sg = (v, dp) => (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(v).toFixed(dp);
const jit = (r, i) => rows.filter((q, j) => j < i && q.f === r.f).length * 0.2;
const pats = new Set(rows.map(r => r.id.split('_').at(0))).size;
const F = fit.at(0);
const bx = b => X3 + b / 0.55 * W;
const cy = c => B.y1 - c / 24 * (B.y1 - B.y0);
const bA = -F.a / F.b, bZ = 0.55;
const groups = [...new Set(blank.map(b => `${b.fam}|${b.k}`))];
const pts = g => blank.filter(b => `${b.fam}|${b.k}` === g).sort((p, q) => p.bf - q.bf).map(b => `${bx(b.bf)},${cy(b.cost)}`).join(' ');
const al0 = mean('al0');
return <svg viewBox='0 0 760 540' role='img' aria-label='Each term tracks its prediction across beta, once aliasing and step jitter count' fontSize='12'>
<text data-claude-text-id='title' x='20' y='26' fontSize='16' fill='var(--cds-text-primary)'>Each term tracks its prediction across beta, once aliasing and step jitter count</text>
<text x='20' y='47' fill='var(--cds-text-secondary)'>{`${n} hemispheres, ${pats} patients · 250 Hz, pulse on the flag sample, no gate · no artifact except in the blanking costs`}</text>
<g data-claude-anchor='legend'>
<circle cx='25' cy='68' r='4' fill='var(--cds-chart-categorical-1)'/><text x='34' y='72' fill='var(--cds-text-secondary)'>{nameOf('m')}</text>
<circle cx='255' cy='68' r='4' fill='none' stroke='var(--cds-chart-muted)' strokeWidth='1.5'/><text x='264' y='72' fill='var(--cds-text-secondary)'>{nameOf('p')}</text>
<circle cx='468' cy='68' r='4' fill='var(--cds-chart-categorical-1)' fillOpacity='0.35'/><text x='477' y='72' fill='var(--cds-text-secondary)'>{nameOf('w')}</text>
</g>
<g data-claude-anchor='headings'>
<text data-claude-text-id='h-lag' x={X1} y='100' fontSize='13' fill='var(--cds-text-primary)'>Front-end lag (°)</text>
<text data-claude-text-id='h-delay' x={X2} y='100' fontSize='13' fill='var(--cds-text-primary)'>One-sample delay (°)</text>
<text data-claude-text-id='h-trigger' x={X3} y='100' fontSize='13' fill='var(--cds-text-primary)'>Trigger jitter, SD (°)</text>
<text data-claude-text-id='h-drift' x={X1} y='320' fontSize='13' fill='var(--cds-text-primary)'>Drift-to-spread, SD (°)</text>
<text data-claude-text-id='h-alias' x={X2} y='320' fontSize='13' fill='var(--cds-text-primary)'>250 Hz bandpass, SD (°)</text>
<text data-claude-text-id='h-blank' x={X3} y='320' fontSize='13' fill='var(--cds-text-primary)'>Blanking cost (points)</text>
</g>
<g data-claude-anchor='notes' fontSize='11' fill='var(--cds-text-secondary)'>
<text x={X1} y='116'>{`${sg(slope('lagM'), 2)} vs ${sg(slope('lagP'), 2)} °/Hz`}</text>
<text x={X2} y='116'>{`${sg(slope('delM'), 2)} vs ${sg(slope('delP'), 2)} °/Hz`}</text>
<text x={X3} y='116'>{`mean ${mean('trgM').toFixed(1)} vs ${mean('trgP').toFixed(1)}; window ${mean('win').toFixed(1)}`}</text>
<text x={X1} y='335'>{`mean ${mean('bpM').toFixed(1)} vs ${mean('bpP').toFixed(1)}`}</text>
<text x={X1} y='349'>{`${sg(slope('bpM'), 2)} vs ${sg(slope('bpP'), 2)} °/Hz`}</text>
<text x={X2} y='335'>{`mean ${mean('alM').toFixed(1)} vs ${mean('alP').toFixed(1)} with aliasing`}</text>
<text x={X2} y='349'>{`dashed: ${nameOf('f')}, ${al0.toFixed(1)}`}</text>
<text x={X3} y='335'>{`${(F.b / 10).toFixed(1)} points per 10% bridged`}</text>
<text x={X3} y='349'>{`fit R² ${F.r2.toFixed(2)}, ${F.n} rows`}</text>
</g>
<g data-claude-anchor='axes-row1' fontSize='11'>
{[0, 10, 20, 30].map(v => <g key={`a${v}`}><line x1={X1} x2={X1 + W} y1={ys(v, 0, 32, A)} y2={ys(v, 0, 32, A)} stroke='var(--cds-chart-grid)'/><text x={X1 - 6} y={ys(v, 0, 32, A) + 4} textAnchor='end' fill='var(--cds-text-secondary)'>{v}</text></g>)}
{[20, 30, 40].map(v => <g key={`b${v}`}><line x1={X2} x2={X2 + W} y1={ys(v, 15, 45, A)} y2={ys(v, 15, 45, A)} stroke='var(--cds-chart-grid)'/><text x={X2 - 6} y={ys(v, 15, 45, A) + 4} textAnchor='end' fill='var(--cds-text-secondary)'>{v}</text></g>)}
{[0, 10, 20].map(v => <g key={`c${v}`}><line x1={X3} x2={X3 + W} y1={ys(v, 0, 24, A)} y2={ys(v, 0, 24, A)} stroke='var(--cds-chart-grid)'/><text x={X3 - 6} y={ys(v, 0, 24, A) + 4} textAnchor='end' fill='var(--cds-text-secondary)'>{v}</text></g>)}
<line x1={X1} x2={X1 + W} y1={A.y1} y2={A.y1} stroke='var(--cds-chart-axis)'/>
<line x1={X2} x2={X2 + W} y1={A.y1} y2={A.y1} stroke='var(--cds-chart-axis)'/>
<line x1={X3} x2={X3 + W} y1={A.y1} y2={A.y1} stroke='var(--cds-chart-axis)'/>
{[15, 20, 25, 30].map(v => <g key={`x${v}`}><text x={fx(X1, v)} y={A.y1 + 16} textAnchor='middle' fill='var(--cds-text-secondary)'>{v}</text><text x={fx(X2, v)} y={A.y1 + 16} textAnchor='middle' fill='var(--cds-text-secondary)'>{v}</text><text x={fx(X3, v)} y={A.y1 + 16} textAnchor='middle' fill='var(--cds-text-secondary)'>{v}</text></g>)}
<text data-claude-text-id='x-beta-1' x='401' y={A.y1 + 34} textAnchor='middle' fontSize='12' fill='var(--cds-text-secondary)'>First-half beta peak (Hz)</text>
</g>
<g data-claude-anchor='axes-row2' fontSize='11'>
{[50, 60, 70].map(v => <g key={`d${v}`}><line x1={X1} x2={X1 + W} y1={ys(v, 48, 72, B)} y2={ys(v, 48, 72, B)} stroke='var(--cds-chart-grid)'/><text x={X1 - 6} y={ys(v, 48, 72, B) + 4} textAnchor='end' fill='var(--cds-text-secondary)'>{v}</text></g>)}
{[0, 5, 10, 15].map(v => <g key={`e${v}`}><line x1={X2} x2={X2 + W} y1={ys(v, 0, 15, B)} y2={ys(v, 0, 15, B)} stroke='var(--cds-chart-grid)'/><text x={X2 - 6} y={ys(v, 0, 15, B) + 4} textAnchor='end' fill='var(--cds-text-secondary)'>{v}</text></g>)}
{[0, 10, 20].map(v => <g key={`f${v}`}><line x1={X3} x2={X3 + W} y1={cy(v)} y2={cy(v)} stroke='var(--cds-chart-grid)'/><text x={X3 - 6} y={cy(v) + 4} textAnchor='end' fill='var(--cds-text-secondary)'>{v}</text></g>)}
<line x1={X1} x2={X1 + W} y1={B.y1} y2={B.y1} stroke='var(--cds-chart-axis)'/>
<line x1={X2} x2={X2 + W} y1={B.y1} y2={B.y1} stroke='var(--cds-chart-axis)'/>
<line x1={X3} x2={X3 + W} y1={B.y1} y2={B.y1} stroke='var(--cds-chart-axis)'/>
{[15, 20, 25, 30].map(v => <g key={`y${v}`}><text x={fx(X1, v)} y={B.y1 + 16} textAnchor='middle' fill='var(--cds-text-secondary)'>{v}</text><text x={fx(X2, v)} y={B.y1 + 16} textAnchor='middle' fill='var(--cds-text-secondary)'>{v}</text></g>)}
{[0, 0.2, 0.4].map(v => <text key={`z${v}`} x={bx(v)} y={B.y1 + 16} textAnchor='middle' fill='var(--cds-text-secondary)'>{`${Math.round(100 * v)}%`}</text>)}
<text data-claude-text-id='x-beta-2' x={(X1 + X2 + W) / 2} y={B.y1 + 34} textAnchor='middle' fontSize='12' fill='var(--cds-text-secondary)'>First-half beta peak (Hz)</text>
<text data-claude-text-id='x-bridged' x={X3 + W / 2} y={B.y1 + 34} textAnchor='middle' fontSize='12' fill='var(--cds-text-secondary)'>Share of samples bridged</text>
</g>
<g data-claude-anchor='lag-predicted'>{rows.map((r, i) => <circle key={r.id} cx={fx(X1, r.f + jit(r, i))} cy={ys(r.lagP, 0, 32, A)} r='4' fill='none' stroke='var(--cds-chart-muted)' strokeWidth='1.5' {...datum(r, 'lagP')}><title>{`${r.id}, ${r.f} Hz: ${shortOf('p')} lag ${r.lagP.toFixed(1)}°`}</title></circle>)}</g>
<g data-claude-anchor='lag-measured'>{rows.map((r, i) => <circle key={r.id} cx={fx(X1, r.f + jit(r, i))} cy={ys(r.lagM, 0, 32, A)} r='3.5' fill='var(--cds-chart-categorical-1)' {...datum(r, 'lagM')}><title>{`${r.id}, ${r.f} Hz: ${shortOf('m')} lag ${r.lagM.toFixed(1)}°`}</title></circle>)}</g>
<g data-claude-anchor='delay-predicted'>{rows.map((r, i) => <circle key={r.id} cx={fx(X2, r.f + jit(r, i))} cy={ys(r.delP, 15, 45, A)} r='4' fill='none' stroke='var(--cds-chart-muted)' strokeWidth='1.5' {...datum(r, 'delP')}><title>{`${r.id}, ${r.f} Hz: ${shortOf('p')} delay ${r.delP.toFixed(1)}°`}</title></circle>)}</g>
<g data-claude-anchor='delay-measured'>{rows.map((r, i) => <circle key={r.id} cx={fx(X2, r.f + jit(r, i))} cy={ys(r.delM, 15, 45, A)} r='3.5' fill='var(--cds-chart-categorical-1)' {...datum(r, 'delM')}><title>{`${r.id}, ${r.f} Hz: ${shortOf('m')} delay ${r.delM.toFixed(1)}°`}</title></circle>)}</g>
<g data-claude-anchor='trigger-predicted'>{rows.map((r, i) => <circle key={r.id} cx={fx(X3, r.f + jit(r, i))} cy={ys(r.trgP, 0, 24, A)} r='4' fill='none' stroke='var(--cds-chart-muted)' strokeWidth='1.5' {...datum(r, 'trgP')}><title>{`${r.id}, ${r.f} Hz: ${shortOf('p')} jitter ${r.trgP.toFixed(1)}°`}</title></circle>)}</g>
<g data-claude-anchor='trigger-window'>{rows.map((r, i) => <circle key={r.id} cx={fx(X3, r.f + jit(r, i))} cy={ys(r.win, 0, 24, A)} r='3.5' fill='var(--cds-chart-categorical-1)' fillOpacity='0.35' {...datum(r, 'win')}><title>{`${r.id}, ${r.f} Hz: ${shortOf('w')} ${r.win.toFixed(1)}°`}</title></circle>)}</g>
<g data-claude-anchor='trigger-measured'>{rows.map((r, i) => <circle key={r.id} cx={fx(X3, r.f + jit(r, i))} cy={ys(r.trgM, 0, 24, A)} r='3.5' fill='var(--cds-chart-categorical-1)' {...datum(r, 'trgM')}><title>{`${r.id}, ${r.f} Hz: ${shortOf('m')} jitter ${r.trgM.toFixed(1)}°`}</title></circle>)}</g>
<g data-claude-anchor='drift-predicted'>{rows.map((r, i) => <circle key={r.id} cx={fx(X1, r.f + jit(r, i))} cy={ys(r.bpP, 48, 72, B)} r='4' fill='none' stroke='var(--cds-chart-muted)' strokeWidth='1.5' {...datum(r, 'bpP')}><title>{`${r.id}, ${r.f} Hz: ${shortOf('p')} ${r.bpP.toFixed(1)}°`}</title></circle>)}</g>
<g data-claude-anchor='drift-measured'>{rows.map((r, i) => <circle key={r.id} cx={fx(X1, r.f + jit(r, i))} cy={ys(r.bpM, 48, 72, B)} r='3.5' fill='var(--cds-chart-categorical-1)' {...datum(r, 'bpM')}><title>{`${r.id}, ${r.f} Hz: ${shortOf('m')} ${r.bpM.toFixed(1)}°`}</title></circle>)}</g>
<g data-claude-anchor='alias-filters-only'><line x1={X2} x2={X2 + W} y1={ys(al0, 0, 15, B)} y2={ys(al0, 0, 15, B)} stroke='var(--cds-chart-reference)' strokeDasharray='4 3'/></g>
<g data-claude-anchor='alias-predicted'>{rows.map((r, i) => <circle key={r.id} cx={fx(X2, r.f + jit(r, i))} cy={ys(r.alP, 0, 15, B)} r='4' fill='none' stroke='var(--cds-chart-muted)' strokeWidth='1.5' {...datum(r, 'alP')}><title>{`${r.id}, ${r.f} Hz: ${shortOf('p')} with aliasing ${r.alP.toFixed(1)}° (${shortOf('f')} ${r.al0.toFixed(1)}°)`}</title></circle>)}</g>
<g data-claude-anchor='alias-measured'>{rows.map((r, i) => <circle key={r.id} cx={fx(X2, r.f + jit(r, i))} cy={ys(r.alM, 0, 15, B)} r='3.5' fill='var(--cds-chart-categorical-1)' {...datum(r, 'alM')}><title>{`${r.id}, ${r.f} Hz: ${shortOf('m')} ${r.alM.toFixed(1)}°`}</title></circle>)}</g>
<g data-claude-anchor='blank-fit'><line x1={bx(bA)} x2={bx(bZ)} y1={cy(0)} y2={cy(F.a + F.b * bZ)} stroke='var(--cds-chart-reference)' strokeDasharray='4 3'/></g>
{groups.map(g => <g key={g} data-claude-anchor={`series-${g.replace('|', '-k')}`}><polyline points={pts(g)} fill='none' stroke={g.startsWith('art') ? 'var(--cds-chart-categorical-1)' : 'var(--cds-chart-muted)'} strokeWidth='1.5' strokeOpacity='0.6'/></g>)}
<g data-claude-anchor='blank-points'>{blank.map(b => <circle key={`${b.fam}${b.k}${b.w}`} cx={bx(b.bf)} cy={cy(b.cost)} r='4' fill={b.fam === 'art' ? 'var(--cds-chart-categorical-1)' : 'var(--cds-chart-muted)'} {...datum(b, 'cost')}><title>{`${b.fam === 'art' ? nameOf('a') : nameOf('b')}, every ${b.k === 1 ? '' : `${b.k}th `}cycle, ${b.w} ms window: ${b.cost.toFixed(1)} points at ${(100 * b.bf).toFixed(0)}% bridged`}</title></circle>)}</g>
<g data-claude-anchor='blank-legend' fontSize='11'>
<circle cx={X3 + 12} cy={B.y0 + 6} r='4' fill='var(--cds-chart-categorical-1)'/><text x={X3 + 21} y={B.y0 + 10} fill='var(--cds-text-secondary)'>{nameOf('a')}</text>
<circle cx={X3 + 12} cy={B.y0 + 20} r='4' fill='var(--cds-chart-muted)'/><text x={X3 + 21} y={B.y0 + 24} fill='var(--cds-text-secondary)'>{nameOf('b')}</text>
<line x1={X3 + 6} x2={X3 + 18} y1={B.y0 + 34} y2={B.y0 + 34} stroke='var(--cds-chart-reference)' strokeDasharray='4 3'/><text x={X3 + 21} y={B.y0 + 38} fill='var(--cds-text-secondary)'>{nameOf('l')}</text>
</g>
</svg>; }}</claude.Visualize>;
