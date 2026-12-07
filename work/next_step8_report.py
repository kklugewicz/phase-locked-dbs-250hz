"""Tables for next step 8 from results/next/step8/items -> STEP8_NEXT.md, step8_configs.csv, step8_per_hemisphere.csv,
step8_openloop.csv, step8_poles.csv, step8_freeze.csv, step8_bits.csv, step8_summary.json, step8_audit.json and the
figure's rows (figure/chart8_*.csv).

Cohort = step 3's 34 hemispheres (the pilots dataset1, patient2, patient2L are reported apart, never pooled). Chains, all
in the closed loop with the charge-balanced artifact exactly as next step 5 ran it (same items, handling, seeds, passes,
second-half scoring):
  sync250     250 Hz, the low-order bandpass (lo4), the NRO pair, the predictive trigger (step 5's sync250)
  ref4096     4096 Hz, lo4, the NRO pair, the nearest trigger (step 5's ref4096)
  elliot4096  ref4096 with Elliot's 10th-order bandpass (FilterWizard cheby10 at c = 1, else cheby1(5) 18c-24c Hz)
Word lengths: float (the reference), w40 (a 40-bit check), w16, w14, w12, w8 (coefficients and stored values both at W
bits), c12, c8 (coefficients only), s12, s8 (stored values only); float and w16 .. w8 also gated (fixed/nro above the
first-half P75 of the chain's own sensing-only run).
1. Closed loop: cohort means with two-stage bootstrap intervals (patients, then each hemisphere's 4 s block-bootstrap
   draw; the same draws as steps 5 to 7), the number of hemispheres where the chain froze (fewer than 5 scored pulses
   over the 8 targets' second halves), and accuracy minus floating point, paired within hemisphere and in time.
2. Open loop (no simulation): the wc-bit bandpass's poles, and its gain and phase change at the beta peak and across
   fc +- hb_dev; the NRO's phase change on a sine at the peak. The float poles are rebuilt here and checked against the
   runs' own pole radii.
3. Freezing: one run per state word length rounding the bandpass's stored values only, the NRO's only, or both; the
   share of first-half samples whose phase did not move. The bandpass's input headroom: bits between the range of its
   first section's stored values and its (gain-scaled) input, from the float maxima that set the scales.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fastloop_fx as fx  # noqa: E402
import nextlib as NL  # noqa: E402
import replica as rp  # noqa: E402

S = NL.S
RES = NL.RES
R8 = RES / 'next' / 'step8'
IT8 = R8 / 'items'
FIG = R8 / 'figure'
FIG.mkdir(parents=True, exist_ok=True)
R5 = RES / 'next' / 'step5'
IT5 = R5 / 'items'
R3 = RES / 'next' / 'step3'
NR = 2000
CHAINS = ['sync250', 'ref4096', 'elliot4096']
DEV = {'sync250': 'sync250', 'ref4096': 'ref4096', 'elliot4096': 'ref4096'}
BPN = {'sync250': 'lo4', 'ref4096': 'lo4', 'elliot4096': 'cheby10'}
NAME = {'sync250': '250 Hz, low-order bandpass', 'ref4096': '4096 Hz, low-order bandpass',
        'elliot4096': "4096 Hz, Elliot's 10th-order bandpass"}
MODES = ['float', 'w40', 'w16', 'w14', 'w12', 'w8', 'c12', 'c8', 's12', 's8']
GATED = ['float', 'w16', 'w14', 'w12', 'w8']
WTEST = ['w16', 'w14', 'w12', 'w8']
CFG = [(c, m, 'none') for c in CHAINS for m in MODES] + [(c, m, 'q75') for c in CHAINS for m in GATED]
LOSS_OK = -1.0                                   # points: a word length holds if its mean loss is smaller and none froze
rng = np.random.default_rng(2026)

H = [h for h in json.loads((R3 / 'cohort_hemis.json').read_text())['hemis'] if h['included']]
HID = [h['id'] for h in H]
SUB = {h['id']: h['sub'] for h in H}
PILOTS = ['dataset1', 'patient2', 'patient2L']
assert len(HID) == 34 and not set(PILOTS) & set(HID)

rows8, boots8, metas8, rows5, boots5, metas5 = {}, {}, {}, {}, {}, {}
for iid in PILOTS + HID:
    d = pd.read_csv(IT8 / f'{iid}_rows.csv', float_precision='round_trip')
    B = np.load(IT8 / f'{iid}_boot.npy').astype(float)
    assert B.shape == (NR, len(d)), (iid, B.shape, len(d))
    rows8[iid], boots8[iid] = d, B
    metas8[iid] = json.loads((IT8 / f'{iid}_meta.json').read_text())
    d5 = pd.read_csv(IT5 / f'{iid}_rows.csv', float_precision='round_trip')
    B5 = np.load(IT5 / f'{iid}_boot.npy').astype(float)
    assert B5.shape == (NR, len(d5))
    rows5[iid], boots5[iid] = d5, B5
    metas5[iid] = json.loads((IT5 / f'{iid}_meta.json').read_text())


def i8(iid, chain, mode, gate):
    """row index, or None when the gated run was skipped because the ungated chain froze"""
    d = rows8[iid]
    i = d.index[(d.chain == chain) & (d['mode'] == mode) & (d.gate == gate)]
    assert len(i) <= 1, (iid, chain, mode, gate)
    if len(i) == 0:
        assert gate == 'q75' and mode in metas8[iid]['chains'][chain].get('gated_skipped_frozen', []), (iid, chain, mode)
        return None
    return int(i[0])


def i5(iid, dev, curve, q):
    d = rows5[iid]
    i = d.index[(d.dev == dev) & (d.curve == curve) & (d.q == q)]
    assert len(i) == 1, (iid, dev, curve, q)
    return int(i[0])


def cell(iid, chain, mode, gate):
    """one hemisphere's run: accuracy (NaN if it froze), its block-bootstrap draws, pulse rate, coverage, saturations"""
    i = i8(iid, chain, mode, gate)
    if i is None:
        return dict(acc=np.nan, B=np.full(NR, np.nan), pps=0.0, cov=0.0, sat=np.nan, n=0, froze=True, skipped=True)
    r = rows8[iid].iloc[i]
    n = int(r.all_n) if np.isfinite(r.all_n) else 0
    froze = not np.isfinite(r.all_acc45)
    assert froze == (n < 5), (iid, chain, mode, gate, n, r.all_acc45)
    B = np.full(NR, np.nan) if froze else boots8[iid][:, i]
    return dict(acc=float(r.all_acc45), B=B, pps=float(r.pulses_per_s), cov=float(r.burst_coverage), sat=float(r.sat_per_s),
                n=n, froze=froze, skipped=False)


subs = sorted(set(SUB.values()))
by_sub = {s: [i for i, h in enumerate(HID) if SUB[h] == s] for s in subs}
PICK = [np.array([i for s in rng.choice(len(subs), size=len(subs)) for i in by_sub[subs[s]]]) for _ in range(NR)]
JDRAW = rng.integers(NR, size=NR)


def cohort(vals, valsB):
    """mean over hemispheres (NaN dropped) and its two-stage bootstrap interval; vals (H,), valsB (H, NR)"""
    vals = np.asarray(vals, float)
    if np.all(np.isnan(vals)):
        return np.nan, np.nan, np.nan
    m = float(np.nanmean(vals))
    with np.errstate(all='ignore'):
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter('ignore', RuntimeWarning)
            bb = np.array([np.nanmean(valsB[PICK[r], JDRAW[r]]) for r in range(NR)])
    return m, float(np.nanpercentile(bb, 2.5)), float(np.nanpercentile(bb, 97.5))


# ---------------------------------------------------------------- 1. closed loop
CELLS = {(iid, c, m, g): cell(iid, c, m, g) for iid in PILOTS + HID for (c, m, g) in CFG}
conf, perh = [], []
for (c, m, g) in CFG:
    cs = [CELLS[(h, c, m, g)] for h in HID]
    acc = np.array([x['acc'] for x in cs])
    AB = np.array([x['B'] for x in cs])
    f0 = [CELLS[(h, c, 'float', g)] for h in HID]
    dacc = np.array([x['acc'] - y['acc'] for x, y in zip(cs, f0)])
    dB = np.array([x['B'] - y['B'] for x, y in zip(cs, f0)])
    w40 = [CELLS[(h, c, 'w40', 'none')] for h in HID] if g == 'none' else None
    m_, lo, hi = cohort(acc, AB)
    dm, dlo, dhi = cohort(dacc, dB) if m != 'float' else (0.0, 0.0, 0.0)
    ok = ~np.isnan(dacc)
    row = dict(chain=c, mode=m, gate=g, wc=0 if m == 'float' else int(rows8[HID[0]].loc[rows8[HID[0]]['mode'] == m, 'wc'].iloc[0]),
               ws=0 if m == 'float' else int(rows8[HID[0]].loc[rows8[HID[0]]['mode'] == m, 'ws'].iloc[0]),
               n_hemis=len(HID), n_froze=int(sum(x['froze'] for x in cs)), n_skipped=int(sum(x['skipped'] for x in cs)),
               acc=m_, acc_lo=lo, acc_hi=hi, d_float=dm, d_lo=dlo, d_hi=dhi, n_paired=int(ok.sum()),
               n_worse=int((dacc[ok] < 0).sum()), n_better=int((dacc[ok] > 0).sum()),
               pps=float(np.mean([x['pps'] for x in cs])), pps_float=float(np.mean([x['pps'] for x in f0])),
               cov=float(np.mean([x['cov'] for x in cs])), cov_float=float(np.mean([x['cov'] for x in f0])),
               sat_per_s=float(np.nanmean([x['sat'] for x in cs])) if not all(np.isnan(x['sat']) for x in cs) else np.nan,
               max_pps_frozen=float(max([x['pps'] for x in cs if x['froze']], default=0.0)),
               min_n_scored=int(min([x['n'] for x in cs if not x['froze']], default=0)))
    if w40 is not None and m != 'float':
        dw = np.array([x['acc'] - y['acc'] for x, y in zip(cs, w40)])
        dwB = np.array([x['B'] - y['B'] for x, y in zip(cs, w40)])
        row.update(zip(('d_w40', 'd_w40_lo', 'd_w40_hi'), cohort(dw, dwB)))
    conf.append(row)
    for h, x, y in zip(HID, cs, f0):
        perh.append(dict(item=h, sub=SUB[h], chain=c, mode=m, gate=g, acc=x['acc'], d_float=x['acc'] - y['acc'], pps=x['pps'],
                         cov=x['cov'], sat_per_s=x['sat'], n_scored=x['n'], froze=x['froze'], gated_skipped=x['skipped']))
conf = pd.DataFrame(conf)
perh = pd.DataFrame(perh)
conf.to_csv(R8 / 'step8_configs.csv', index=False)
perh.to_csv(R8 / 'step8_per_hemisphere.csv', index=False)


def C(c, m, g):
    r = conf[(conf.chain == c) & (conf['mode'] == m) & (conf.gate == g)]
    assert len(r) == 1
    return r.iloc[0]


def holds(c, g, m):
    r = C(c, m, g)
    return r.n_froze == 0 and r.d_float > LOSS_OK


# smallest closed-loop word length that holds, given every longer tested word length holds too
bits_closed = {}
for c in CHAINS:
    for g in ('none', 'q75'):
        best = None
        for m in WTEST:                                  # 16, 14, 12, 8
            if holds(c, g, m):
                best = m
            else:
                break
        bits_closed[(c, g)] = best

# ---------------------------------------------------------------- 2. open loop
ol = pd.concat([pd.read_csv(IT8 / f'{h}_openloop.csv') for h in HID])
assert ol.item.nunique() == 34
olc = []
for (fs, blk, wc), g in ol.groupby(['fs', 'block', 'wc']):
    r = dict(fs=int(fs), block=blk, wc=int(wc), n=len(g),
             dphase_fc_med=float(np.median(np.abs(g.dphase_fc_deg))), dphase_fc_max=float(np.max(np.abs(g.dphase_fc_deg))),
             dgain_fc_max=float(np.max(np.abs(g.dgain_fc_db))))
    if blk != 'nro':
        r.update(n_unstable=int((~g.stable.astype(bool)).sum()), rmax_max=float(g.rmax.max()),
                 dphase_band_max=float(g.dphase_band_max_deg.max()), dgain_band_max=float(g.dgain_band_max_db.max()))
    olc.append(r)
olc = pd.DataFrame(olc)
olc.to_csv(R8 / 'step8_openloop.csv', index=False)


def bits_open(fs, blk, crit):
    """smallest coefficient word length from which every longer one (to 24) meets crit in every hemisphere"""
    g = olc[(olc.fs == fs) & (olc.block == blk) & (olc.wc > 0)].sort_values('wc', ascending=False)
    best = None
    for _, r in g.iterrows():
        if crit(r):
            best = int(r.wc)
        else:
            break
    return best


BITS_OPEN = {}
for fs in (250, 4096):
    for blk in ('lo4', 'cheby10'):
        BITS_OPEN[(fs, blk, 'stable')] = bits_open(fs, blk, lambda r: r.n_unstable == 0)
        BITS_OPEN[(fs, blk, 'phase1')] = bits_open(fs, blk, lambda r: r.n_unstable == 0 and r.dphase_fc_max < 1.0)
        BITS_OPEN[(fs, blk, 'band5')] = bits_open(fs, blk, lambda r: r.n_unstable == 0 and r.dphase_band_max < 5.0)
    BITS_OPEN[(fs, 'nro', 'phase1')] = bits_open(fs, 'nro', lambda r: r.dphase_fc_max < 1.0)

# float poles, rebuilt from the design and checked against the runs' own pole radii
poles = []
for h in HID:
    m8 = metas8[h]
    sc = dict(name=h, c=m8['c'], fc=m8['fc'], hb_dev=2.5)                # next_step3: hb_dev = 2.5 Hz for the cohort
    for fs in (250, 4096):
        for blk in ('lo4', 'cheby10'):
            bp = S.bandpass_factory(blk, fs, sc)()
            assert isinstance(bp, rp.DF2TCascade)
            p = np.concatenate([np.roots([1.0, a1, a2]) for a1, a2 in np.array(bp.sos, float)[:, 4:6]])
            r_run = ol[(ol.item == h) & (ol.fs == fs) & (ol.block == blk) & (ol.wc == 0)].rmax_float.iloc[0]
            poles.append(dict(item=h, fs=fs, block=blk, fc=m8['fc'], rmax=float(np.max(np.abs(p))), rmax_run=float(r_run),
                              dist_z1_min=float(np.min(np.abs(1 - p))), angle_min=float(np.min(np.abs(np.angle(p)))),
                              angle_max=float(np.max(np.abs(np.angle(p)))), one_minus_r_min=float(1 - np.max(np.abs(p)))))
poles = pd.DataFrame(poles)
poles.to_csv(R8 / 'step8_poles.csv', index=False)

# ---------------------------------------------------------------- 3. freezing and input headroom
fz = pd.concat([pd.read_csv(IT8 / f'{h}_freeze.csv') for h in HID])
assert fz.item.nunique() == 34
fzc = fz.groupby(['chain', 'part', 'ws']).agg(frozen_mean=('frozen_share', 'mean'), frozen_max=('frozen_share', 'max'),
                                              n_half_frozen=('frozen_share', lambda v: int((v > 0.5).sum())),
                                              n_no_pulse=('pulses_per_s', lambda v: int((v == 0).sum())),
                                              pps=('pulses_per_s', 'mean')).reset_index()
fzc.to_csv(R8 / 'step8_freeze.csv', index=False)


def headroom(h, chain):
    """bits between the first bandpass section's stored values and its input (DF2T: the gain-scaled input)"""
    mx = np.array(metas8[h]['chains'][chain]['maxima'])
    return float(np.log2(np.max(mx[2:5]) / mx[1]))


HEAD = pd.DataFrame([dict(item=h, chain=c, bits=headroom(h, c)) for h in HID for c in CHAINS])
HEAD.to_csv(R8 / 'step8_headroom.csv', index=False)
head = HEAD.groupby('chain').bits.agg(['median', 'min', 'max'])

# ---------------------------------------------------------------- audit
aud = {}
for c in ('sync250', 'ref4096'):
    dmax, bmax = 0.0, 0.0
    for h in PILOTS + HID:
        for g, (curve, q) in (('none', ('none', 100.0)), ('q75', ('fixed/nro', 75.0))):
            a = rows8[h].iloc[i8(h, c, 'float', g)]
            j = i5(h, DEV[c], curve, q)
            b = rows5[h].iloc[j]
            for k in ('all_acc45', 'pulses_per_s', 'offset_first_half', 'burst_coverage', 'all_n'):
                dmax = max(dmax, abs(float(a[k]) - float(b[k])))
            bmax = max(bmax, float(np.max(np.abs(boots8[h][:, i8(h, c, 'float', g)] - boots5[h][:, j]))))
    aud[f'{c}_float_rows_minus_step5_max'] = dmax
    aud[f'{c}_float_boot_minus_step5_max'] = bmax
same_pulses, phase_diff, thr_eq, hand_eq, nblk_eq = True, 0.0, True, True, True
for h in PILOTS + HID:
    m8, m5 = metas8[h], metas5[h]
    nblk_eq &= m8['n_blocks'] == m5['n_blocks']
    for c in CHAINS:
        cm = m8['chains'][c]
        same_pulses &= bool(cm['check']['counted_float_same_pulses'])
        phase_diff = max(phase_diff, float(cm['check']['counted_float_max_phase_diff']))
        hand_eq &= cm['handling'] == m5[DEV[c]]['handling'] and int(cm['seed0']) == int(m5[DEV[c]]['seed0'])
        if c != 'elliot4096':
            thr_eq &= float(cm['thr']['float']) == float(m5[DEV[c]]['thr']['nro']['75'])
aud.update(counted_float_same_pulses_all=same_pulses, counted_float_max_phase_diff_rad=phase_diff,
           float_thresholds_equal_step5=thr_eq, handling_and_seeds_equal_step5=hand_eq, n_blocks_equal_step5=nblk_eq)
w40 = perh[(perh['mode'] == 'w40')].merge(perh[(perh['mode'] == 'float') & (perh.gate == 'none')][['item', 'chain', 'acc']],
                                          on=['item', 'chain'], suffixes=('', '_float'))
aud['w40_minus_float_abs_max_by_chain'] = {c: float(np.max(np.abs(g.acc - g.acc_float))) for c, g in w40.groupby('chain')}
aud['w40_minus_float_cohort'] = {c: [float(C(c, 'w40', 'none')[k]) for k in ('d_float', 'd_lo', 'd_hi')] for c in CHAINS}
aud['w40_identical_to_float_hemis'] = {c: int((g.acc == g.acc_float).sum()) for c, g in w40.groupby('chain')}
aud['sat_per_s_w40_vs_w16'] = {c: [float(C(c, 'w40', 'none').sat_per_s), float(C(c, 'w16', 'none').sat_per_s)] for c in CHAINS}
aud['sat_per_s_coefficient_only'] = {c: float(max(C(c, 'c12', 'none').sat_per_s, C(c, 'c8', 'none').sat_per_s)) for c in CHAINS}
aud['every_config_34_hemis'] = bool((conf.n_hemis == 34).all())
aud['frozen_rows_max_pulses_per_s'] = float(conf.max_pps_frozen.max())
aud['scored_rows_min_pulses'] = int(conf[conf.min_n_scored > 0].min_n_scored.min())
aud['poles_rebuilt_minus_run_max'] = float(np.max(np.abs(poles.rmax - poles.rmax_run)))
aud['pilots_in_cohort'] = bool(set(PILOTS) & set(HID))
aud['scales_from'] = 'first half (2 s to split) of the float run with seed0 and the first target; thresholds of gated fixed-point runs from the first half of their own sensing-only run'
(R8 / 'step8_audit.json').write_text(json.dumps(aud, indent=1, default=float))

# ---------------------------------------------------------------- pilots
pil = []
for p in PILOTS:
    for c in CHAINS:
        for m in GATED:
            for g in ('none', 'q75'):
                x = CELLS[(p, c, m, g)]
                pil.append(dict(item=p, chain=c, mode=m, gate=g, acc=x['acc'], pps=x['pps'], froze=x['froze']))
pil = pd.DataFrame(pil)
pil.to_csv(R8 / 'step8_pilots.csv', index=False)

# ---------------------------------------------------------------- summary, figure rows, markdown
BITS = []
for c in CHAINS:
    fs = 250 if c == 'sync250' else 4096
    BITS.append(dict(chain=c, closed_none=bits_closed[(c, 'none')], closed_q75=bits_closed[(c, 'q75')],
                     coef_stable=BITS_OPEN[(fs, BPN[c], 'stable')], coef_phase1=BITS_OPEN[(fs, BPN[c], 'phase1')],
                     coef_band5=BITS_OPEN[(fs, BPN[c], 'band5')], nro_phase1=BITS_OPEN[(fs, 'nro', 'phase1')],
                     headroom_median=float(head.loc[c, 'median']), headroom_min=float(head.loc[c, 'min']),
                     headroom_max=float(head.loc[c, 'max'])))
BITS = pd.DataFrame(BITS)
BITS.to_csv(R8 / 'step8_bits.csv', index=False)

summ = dict(configs=conf.to_dict('records'), bits=BITS.to_dict('records'),
            poles=poles.groupby(['fs', 'block']).agg(dist_min=('dist_z1_min', 'min'), dist_med=('dist_z1_min', 'median'),
                                                     dist_max=('dist_z1_min', 'max'), r_max=('rmax', 'max'),
                                                     ang_min=('angle_min', 'min'), ang_max=('angle_max', 'max')).reset_index().to_dict('records'),
            headroom=head.reset_index().to_dict('records'))
(R8 / 'step8_summary.json').write_text(json.dumps(summ, indent=1, default=float))

fig1 = conf[conf['mode'].isin(GATED + ['w40'])][['chain', 'mode', 'gate', 'acc', 'acc_lo', 'acc_hi', 'd_float', 'd_lo', 'd_hi',
                                                  'n_froze', 'pps', 'cov']]
fig1.to_csv(FIG / 'chart8_closed.csv', index=False)
fig2 = olc[(olc.block != 'nro') & (olc.wc > 0)][['fs', 'block', 'wc', 'dphase_fc_max', 'dphase_fc_med', 'n_unstable']]
fig2.to_csv(FIG / 'chart8_coef.csv', index=False)
fig3 = fzc[fzc.part == 'bp'][['chain', 'ws', 'frozen_mean', 'frozen_max', 'n_half_frozen']]
fig3.to_csv(FIG / 'chart8_state.csv', index=False)


def f1(v, sign=False):
    if v is None or not np.isfinite(v):
        return 'n/a'
    s = f'{v:+.1f}' if sign else f'{v:.1f}'
    return s.replace('-', '−')


def md(df, index=False):
    """a markdown table without the optional tabulate package"""
    d = df.reset_index() if index else df
    fmt = lambda v: (f'{v:.4g}' if isinstance(v, float) else str(v))
    out = ['| ' + ' | '.join(str(c) for c in d.columns) + ' |', '|' + '---|' * len(d.columns)]
    out += ['| ' + ' | '.join(fmt(v) for v in r) + ' |' for r in d.itertuples(index=False)]
    return chr(10).join(out)


L = ['# Next step 8: fixed point', '',
     'Cohort: 34 hemispheres; accuracy = % of second-half pulses within +/-45 deg; froze = fewer than 5 scored pulses.', '']
for g, gname in (('none', 'no gate'), ('q75', 'fixed gate at P75')):
    L += [f'## Closed loop, {gname}', '', '| Chain | Word length | Within +/-45 | Minus float | Froze | Pulses/s | Coverage | Saturations/s |',
          '|---|---|---|---|---|---|---|---|']
    for c in CHAINS:
        for m in (MODES if g == 'none' else GATED):
            r = C(c, m, g)
            L.append(f"| {c} | {m} | {f1(r.acc)} [{f1(r.acc_lo)}, {f1(r.acc_hi)}] | {f1(r.d_float, True)} [{f1(r.d_lo, True)}, "
                     f"{f1(r.d_hi, True)}] ({r.n_worse} worse of {r.n_paired}) | {r.n_froze} | {r.pps:.1f} | {100 * r['cov']:.0f}% | "
                     f"{r.sat_per_s:.2g} |")
    L.append('')
L += ['## Bits', '', md(BITS), '', '## Open loop (cohort, coefficient bits)', '',
      md(olc[olc.wc.isin([8, 10, 12, 14, 16, 18, 20])]), '', '## Float poles', '',
      md(pd.DataFrame(summ['poles'])), '', '## Freezing (bandpass, NRO or all stored values rounded)', '',
      md(fzc), '', '## Input headroom of the first bandpass section (bits)', '', md(head, index=True), '',
      '## Pilots', '', md(pil.pivot_table(index=['item', 'chain', 'gate'], columns='mode', values='acc').round(1), index=True), '',
      '## Audit', '', '```', json.dumps(aud, indent=1, default=float), '```']
(R8 / 'STEP8_NEXT.md').write_text('\n'.join(L), encoding='utf-8')
print('\n'.join(L[:80]))
print(json.dumps(aud, indent=1, default=float))
print(BITS.to_string())
