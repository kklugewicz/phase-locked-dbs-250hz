"""Tables for next step 7 from results/next/step7/items -> STEP7_NEXT.md, step7_configs.csv, step7_matched.csv,
step7_wake.csv, step7_front.csv, step7_summary.json, step7_audit.json and the figure's rows (figure/chart7_*.csv).

Cohort = step 3's 34 hemispheres (the pilots dataset1, patient2, patient2L are reported apart, never pooled). Device:
250 Hz, pulse on the flag sample, charge-balanced artifact with mean-template subtraction and step 3's window, step 5's
seeds, so every row pairs with step 5's rows on the same recordings and artifact draws.
1. Estimators (nro, zc, sogi, ot, echt), ungated and gated on their own amplitude at its first-half P75: cohort means
   with two-stage bootstrap intervals (patients, then each hemisphere's 4 s block-bootstrap draw), and accuracy minus
   the NRO's at the same burst coverage and at the same pulse rate, read off the NRO's step-5 fixed-gate curve (its
   ungated run as the open end, then P25 .. P95, interpolated between the two points that bracket the level, no
   extrapolation), paired within hemisphere and in time (both block bootstraps draw the same 4 s blocks).
2. Cost: cycles per sample of each estimator in the form a device would run it (the counted forms are checked here
   against the kernel's own arithmetic), the rest of the chain, the per-pulse cost and the power model are next step 6's;
   the front of accuracy, coverage and power is recomputed with these configurations added to step 6's.
3. Wake gate: accuracy, pulse rate, coverage and power against the always-on NRO with the same envelope gate (step 5's
   fixed/rlp at the same Q, same thresholds), by settle time and restart.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fastloop as fl  # noqa: E402
import fastloop_est as fle  # noqa: E402
import nextlib as NL  # noqa: E402
import next_step6_cost as C  # noqa: E402

RES = NL.RES
R7 = RES / 'next' / 'step7'
IT7 = R7 / 'items'
FIG = R7 / 'figure'
FIG.mkdir(parents=True, exist_ok=True)
R5 = RES / 'next' / 'step5'
IT5 = R5 / 'items'
R6 = RES / 'next' / 'step6'
R3 = RES / 'next' / 'step3'
NR = 2000
FS = 250
Q5 = [25, 50, 65, 75, 85, 90, 95]
ESTS = ['nro', 'zc', 'sogi', 'ot', 'echt']
NAME = {'nro': 'NRO', 'zc': 'zero crossing', 'sogi': 'SOGI', 'ot': 'OscillTrack', 'echt': 'ecHT'}
WAKE = [(q, s, i) for q in (50, 75) for s in (0, 1, 2, 4) for i in ('kept', 'forced')]
CFG = ([(e, 'none', 100.0, -1, '-') for e in ESTS] + [(e, 'own75', 75.0, -1, '-') for e in ESTS]
       + [('nro', 'wake', float(q), s, i) for q, s, i in WAKE])
rng = np.random.default_rng(2026)

H = [h for h in json.loads((R3 / 'cohort_hemis.json').read_text())['hemis'] if h['included']]
HID = [h['id'] for h in H]
SUB = {h['id']: h['sub'] for h in H}
PILOTS = ['dataset1', 'patient2', 'patient2L']

rows7, boots7, metas7, rows5, boots5, metas5 = {}, {}, {}, {}, {}, {}
for iid in PILOTS + HID:
    d = pd.read_csv(IT7 / f'{iid}_rows.csv')
    d['settle_cycles'] = d['settle_cycles'].fillna(-1).astype(int)
    d['init'] = d['init'].fillna('-')
    B = np.load(IT7 / f'{iid}_boot.npy').astype(float)
    assert B.shape == (NR, len(d))
    rows7[iid], boots7[iid] = d, B
    metas7[iid] = json.loads((IT7 / f'{iid}_meta.json').read_text())
    d5 = pd.read_csv(IT5 / f'{iid}_rows.csv')
    B5 = np.load(IT5 / f'{iid}_boot.npy').astype(float)
    assert B5.shape == (NR, len(d5))
    rows5[iid], boots5[iid] = d5, B5
    metas5[iid] = json.loads((IT5 / f'{iid}_meta.json').read_text())


def i7(iid, est, gate, q, settle=-1, init='-'):
    d = rows7[iid]
    i = d.index[(d.est == est) & (d.gate == gate) & (d.q == q) & (d.settle_cycles == settle) & (d['init'] == init)]
    assert len(i) == 1, (iid, est, gate, q, settle, init)
    return int(i[0])


def i5(iid, curve, q):
    d = rows5[iid]
    i = d.index[(d.dev == 'sync250') & (d.curve == curve) & (d.q == q)]
    assert len(i) == 1, (iid, curve, q)
    return int(i[0])


def at_level(x, acc, accB, level):
    """step 5's interpolation: accuracy where the curve x(Q) crosses level, between the bracketing points; NaN if none"""
    for i in range(len(x) - 1):
        a, b = x[i], x[i + 1]
        if (a >= level >= b) and a != b:
            w = (a - level) / (a - b)
            return acc[i] + w * (acc[i + 1] - acc[i]), accB[:, i] + w * (accB[:, i + 1] - accB[:, i])
        if a == level:
            return acc[i], accB[:, i]
    if x[-1] == level:
        return acc[-1], accB[:, -1]
    return np.nan, np.full(accB.shape[0], np.nan)


def curve5(iid, curve):
    """a step-5 sync250 curve with its ungated run as the open end (a threshold of zero), then P25 .. P95"""
    d, B = rows5[iid], boots5[iid]
    idx = [i5(iid, 'none', 100.0)] + [i5(iid, curve, float(q)) for q in Q5]
    return dict(cov=d.burst_coverage.values[idx], pps=d.pulses_per_s.values[idx], acc=d.all_acc45.values[idx], accB=B[:, idx])


subs = sorted(set(SUB.values()))
by_sub = {s: [i for i, h in enumerate(HID) if SUB[h] == s] for s in subs}
PICK = [np.array([i for s in rng.choice(len(subs), size=len(subs)) for i in by_sub[subs[s]]]) for _ in range(NR)]
JDRAW = rng.integers(NR, size=NR)


def cohort(vals, valsB):
    """mean over hemispheres (NaN dropped) and its two-stage bootstrap interval; vals (H,), valsB (H, NR)"""
    m = float(np.nanmean(vals))
    bb = np.array([np.nanmean(valsB[PICK[r], JDRAW[r]]) for r in range(NR)])
    return m, float(np.nanpercentile(bb, 2.5)), float(np.nanpercentile(bb, 97.5))


# ---------------------------------------------------------------- cost: the estimators' counted forms
CY = C.cycles
NE = int(round(0.256 * FS))                      # ecHT window at 250 Hz (fle.est_design)
EST_OPS = {
    # lo4 bandpass + the NRO's phase (next step 6), and its amplitude for the gate
    'nro': dict(phase=CY(C.BLOCK['bp_lo4']) + CY(C.BLOCK['nro_phase']), amp=CY(C.BLOCK['nro_amp']), per_crossing=0.0),
    # its own 4th-order Butterworth bandpass as 2 general DF2T biquads (9 flops each, as the pilot's sosfilt), the
    # crossing test (2 compares), the phase ramp -pi/2 + (n - t_zc) w (3 flops) and its wrap (1 flop, 2 compares);
    # at each rising crossing: interpolation (2 flops + 1 divide), period and range test (1 flop + 2 compares),
    # mean of the last 3 periods (3 flops) and w = 2 pi / mean (1 divide). Amplitude: step 5's rlp envelope on its output.
    'zc': dict(phase=CY(C.ops(flop=22, cmp=4)), amp=CY(C.BLOCK['env_rlp']), per_crossing=CY(C.ops(flop=6, div=2, cmp=2))),
    # SOGI, FLL off: the trapezoidal update with 1/det folded into the constants (14 flops), atan2; amplitude hypot
    'sogi': dict(phase=CY(C.ops(flop=14, atan2=1)), amp=CY(C.ops(flop=3, sqrt=1)), per_crossing=0.0),
    # OscillTrack: sine and cosine by a rotation recurrence (6 flops), projection (6), LMS update (6), atan2; hypot
    'ot': dict(phase=CY(C.ops(flop=18, atan2=1)), amp=CY(C.ops(flop=3, sqrt=1)), per_crossing=0.0),
    # ecHT as the complex FIR on the last NE samples (2 multiply-adds per tap), atan2; hypot
    'echt': dict(phase=CY(C.ops(flop=4 * NE, atan2=1)), amp=CY(C.ops(flop=3, sqrt=1)), per_crossing=0.0),
}
ISR, KAL, TRIG = C.CYC['isr'], CY(C.BLOCK['kalman']), CY(C.BLOCK['trig_predict'])
GATE, ENV_RLP, BP = CY(C.BLOCK['gate_fixed']), CY(C.BLOCK['env_rlp']), CY(C.BLOCK['bp_lo4'])
NRO_PH = CY(C.BLOCK['nro_phase'])
c6 = pd.read_csv(R6 / 'costed_configs.csv')
c6 = c6[(c6.source == 'next step 5') & (c6.dev == 'sync250')]
PPC = float(c6.per_pulse_cycles.unique().item())                 # 50 + the template subtraction, next step 6
BASE6 = {cv: float(c6[c6.curve == cv].cycles_per_s.unique().item()) for cv in ('none', 'fixed/nro', 'fixed/rlp')}


def cycles_per_sample(est, gate, fc, awake=1.0):
    """core cycles per sample at 250 Hz (the interrupt, the Kalman bridge and the trigger as next step 6)"""
    o = EST_OPS[est]
    if gate == 'wake':                           # bandpass, envelope and test always; the NRO phase and trigger awake
        return ISR + KAL + BP + ENV_RLP + GATE + awake * (NRO_PH + TRIG)
    c = ISR + KAL + o['phase'] + TRIG + o['per_crossing'] * fc / FS
    if gate == 'own75':
        c += o['amp'] + GATE
    return c


assert cycles_per_sample('nro', 'none', 22.0) * FS == BASE6['none']
assert cycles_per_sample('nro', 'own75', 22.0) * FS == BASE6['fixed/nro']
assert cycles_per_sample('nro', 'wake', 22.0, 1.0) * FS == BASE6['fixed/rlp']


def power(cps, pps, a):
    feat = dict(fs=FS, adc_fs=FS, blocks={'chain': (cps, FS)}, per_pulse_cycles=PPC, k=1)
    p = C.power(feat, pps, a)
    return {k: 1e6 * p[k] for k in ('compute', 'sensing', 'stim', 'total')}


def verify_est_forms(f0=22.0, seconds=300, seed=7):
    """the counted forms (zc with w at crossings, SOGI with 1/det folded, OscillTrack's rotation recurrence) against
    the kernel's own lines (fastloop_est) on a test input of a full recording's length: max |phase difference| (rad)"""
    n = int(seconds * FS)
    r = np.random.default_rng(seed)
    t = np.arange(n) / FS
    x = (1 + 0.5 * np.sin(2 * np.pi * 0.2 * t)) * np.sin(2 * np.pi * f0 * t + 0.3 * np.sin(2 * np.pi * 0.5 * t)) + 0.3 * r.standard_normal(n)
    wrap = fl._wrap.py_func
    out = {}
    # SOGI
    c1, h, kh, det = fle.est_design('sogi', FS, f0)['sg_c']
    a11, a12, a21, a22 = 1 / det, -h / det, h / det, (1 + kh) / det
    s1 = s2 = sp = 0.0
    k1 = k2 = kp = 0.0
    dmax = 0.0
    for i, v in enumerate(x):
        r1 = c1 * k1 - h * k2 + kh * (v + kp)
        r2 = h * k1 + k2
        k1, k2 = (r1 - h * r2) / det, (h * r1 + (1 + kh) * r2) / det
        kp = v
        q1 = c1 * s1 - h * s2 + kh * (v + sp)
        q2 = h * s1 + s2
        s1, s2 = a11 * q1 + a12 * q2, a21 * q1 + a22 * q2
        sp = v
        if i > FS:                                # both start at zero amplitude, where the phase is undefined
            dmax = max(dmax, abs(wrap(math.atan2(k2, k1) - math.atan2(s2, s1))))
    out['sogi_max_abs_rad'] = dmax
    # OscillTrack
    d = fle.est_design('ot', FS, f0)
    g, dth = d['ot_g'], d['ot_dth']
    ka = kb = 0.0
    ca = cb = 0.0
    sn, cn, sd, cd = 0.0, 1.0, math.sin(dth), math.cos(dth)
    dmax = 0.0
    for i, v in enumerate(x):
        th = dth * i
        s_, c_ = math.sin(th), math.cos(th)
        re, im = ka * s_ + kb * c_, kb * s_ - ka * c_
        pk = math.atan2(im, re)
        e = v - re
        ka += g * e * s_
        kb += g * e * c_
        re2, im2 = ca * sn + cb * cn, cb * sn - ca * cn
        pc = math.atan2(im2, re2)
        ge = g * (v - re2)
        ca += ge * sn
        cb += ge * cn
        sn, cn = sn * cd + cn * sd, cn * cd - sn * sd
        if i > FS:                                # both start at zero amplitude, where the phase is undefined
            dmax = max(dmax, abs(wrap(pk - pc)))
    out['ot_max_abs_rad'] = dmax
    # zero crossing: the kernel recomputes the mean period every sample; the device form keeps w = 2 pi / mean
    import scipy.signal as sg
    zs = fle.est_design('zc', FS, f0)
    sos, pmin, pmax, nper, tdef = zs['zc_sos'], zs['zc_pmin'], zs['zc_pmax'], zs['zc_nper'], zs['zc_tdef']
    y = sg.sosfilt(sos, x)
    pers, last, have = [], 0.0, False
    w = 2 * math.pi / tdef
    dmax = 0.0
    for i in range(1, n):
        if y[i - 1] < 0 <= y[i]:
            tz = (i - 1) + (-y[i - 1]) / (y[i] - y[i - 1])
            if have:
                P = tz - last
                if pmin <= P <= pmax:
                    pers = (pers + [P])[-nper:]
            last, have = tz, True
            w = 2 * math.pi / (sum(pers) / len(pers)) if pers else 2 * math.pi / tdef
        if have:
            Tm = (sum(pers) / len(pers)) if pers else tdef
            pk = wrap(-math.pi / 2 + 2 * math.pi * (i - last) / Tm)
            ph = -math.pi / 2 + (i - last) * w
            while ph > math.pi:
                ph -= 2 * math.pi
            dmax = max(dmax, abs(wrap(pk - ph)))
    out['zc_max_abs_rad'] = dmax
    return out


# ---------------------------------------------------------------- 1. per-configuration cohort means and costs
recs, per_h = [], []
for cf in CFG:
    est, gate, q, s, ini = cf
    ii = [i7(h, est, gate, q, s, ini) for h in HID]
    v = np.array([rows7[h].all_acc45.values[i] for h, i in zip(HID, ii)])
    vB = np.array([boots7[h][:, i] for h, i in zip(HID, ii)])
    m, lo, hi = cohort(v, vB)
    g = lambda c: np.array([rows7[h][c].values[i] for h, i in zip(HID, ii)])  # noqa: E731
    pps, opn = g('pulses_per_s'), g('open_frac')
    fcs = np.array([metas7[h]['fc'] for h in HID])
    cps = np.array([cycles_per_sample(est, gate, f, a) for f, a in zip(fcs, opn)])
    rec = dict(est=est, gate=gate, q=q, settle=s, init=ini, n=len(HID), acc=m, lo=lo, hi=hi, pps=float(pps.mean()),
               cov=float(g('burst_coverage').mean()), inburst=float(g('inburst_frac').mean()), open=float(opn.mean()),
               sd=float(g('all_sd').mean()), cycles_per_sample=float(cps.mean()))
    for a in ('low', 'central', 'high'):
        P = [power(c, p, a) for c, p in zip(cps, pps)]
        for k in ('compute', 'sensing', 'stim', 'total'):
            rec[f'{a}_{k}'] = float(np.mean([p[k] for p in P]))
        on = float(np.mean(pps * v / 100.0))
        rec[f'{a}_E_on'] = rec[f'{a}_total'] / on
    recs.append(rec)
    for h, i, c, p in zip(HID, ii, cps, pps):
        per_h.append(dict(item=h, est=est, gate=gate, q=q, settle=s, init=ini, acc=rows7[h].all_acc45.values[i], pps=p,
                          cov=rows7[h].burst_coverage.values[i], cycles_per_sample=c,
                          central_total=power(c, p, 'central')['total']))
CC = pd.DataFrame(recs)
CC.to_csv(R7 / 'step7_configs.csv', index=False)
pd.DataFrame(per_h).to_csv(R7 / 'step7_per_hemisphere.csv', index=False)


def row_of(est, gate, q, s=-1, ini='-'):
    return CC[(CC.est == est) & (CC.gate == gate) & (CC.q == q) & (CC.settle == s) & (CC['init'] == ini)].iloc[0]


# ---------------------------------------------------------------- 2. accuracy minus the NRO's at matched coverage / rate
M = []
for est in ESTS:
    for gate, q in (('none', 100.0), ('own75', 75.0)):
        for xname, col in (('cov', 'burst_coverage'), ('pps', 'pulses_per_s')):
            dv, dvB = [], []
            for h in HID:
                i = i7(h, est, gate, q)
                cu = curve5(h, 'fixed/nro')
                a, aB = at_level(cu[xname], cu['acc'], cu['accB'], float(rows7[h][col].values[i]))
                dv.append(rows7[h].all_acc45.values[i] - a)
                dvB.append(boots7[h][:, i] - aB)
            dv, dvB = np.array(dv), np.array(dvB)
            ok = ~np.isnan(dv)
            dm, dlo, dhi = cohort(dv, dvB) if ok.any() else (np.nan, np.nan, np.nan)
            M.append(dict(est=est, gate=gate, x=xname, n=int(ok.sum()), d_nro=dm, lo=dlo, hi=dhi,
                          hemis_better=int(np.sum(dv[ok] > 0))))
MM = pd.DataFrame(M)
MM.to_csv(R7 / 'step7_matched.csv', index=False)

# ---------------------------------------------------------------- 3. wake gate against the always-on NRO with the same gate
W = []
for q, s, ini in WAKE:
    ii = [i7(h, 'nro', 'wake', float(q), s, ini) for h in HID]
    jj = [i5(h, 'fixed/rlp', float(q)) for h in HID]
    a = np.array([rows7[h].all_acc45.values[i] for h, i in zip(HID, ii)])
    aB = np.array([boots7[h][:, i] for h, i in zip(HID, ii)])
    b = np.array([rows5[h].all_acc45.values[j] for h, j in zip(HID, jj)])
    bB = np.array([boots5[h][:, j] for h, j in zip(HID, jj)])
    dm, dlo, dhi = cohort(a - b, aB - bB)
    # matched coverage against the always-on fixed/rlp curve
    mv, mvB = [], []
    for h, i in zip(HID, ii):
        cu = curve5(h, 'fixed/rlp')
        x, xB = at_level(cu['cov'], cu['acc'], cu['accB'], float(rows7[h].burst_coverage.values[i]))
        mv.append(rows7[h].all_acc45.values[i] - x)
        mvB.append(boots7[h][:, i] - xB)
    mv, mvB = np.array(mv), np.array(mvB)
    okm = ~np.isnan(mv)
    mm, mlo, mhi = cohort(mv, mvB) if okm.any() else (np.nan, np.nan, np.nan)
    r7 = row_of('nro', 'wake', float(q), s, ini)
    pps_ref = np.array([rows5[h].pulses_per_s.values[j] for h, j in zip(HID, jj)])
    ref_c = [power(cycles_per_sample('nro', 'wake', 22.0, 1.0), p, 'central') for p in pps_ref]
    W.append(dict(q=q, settle=s, init=ini, acc=r7.acc, lo=r7.lo, hi=r7.hi, pps=r7.pps, cov=r7['cov'], awake=r7.open,
                  d_same_gate=dm, d_lo=dlo, d_hi=dhi, hemis_lower=int(np.sum(a < b)),
                  d_matched_cov=mm, dm_lo=mlo, dm_hi=mhi, n_matched=int(okm.sum()),
                  ref_acc=float(b.mean()), ref_pps=float(pps_ref.mean()),
                  ref_cov=float(np.mean([rows5[h].burst_coverage.values[j] for h, j in zip(HID, jj)])),
                  ref_open=float(np.mean([rows5[h].open_frac.values[j] for h, j in zip(HID, jj)])),
                  awake_minus_open_max=float(np.max(np.abs(np.array([rows7[h].open_frac.values[i] for h, i in zip(HID, ii)])
                                                       - np.array([rows5[h].open_frac.values[j] for h, j in zip(HID, jj)])))),
                  compute=r7.central_compute, total=r7.central_total,
                  ref_compute=float(np.mean([p['compute'] for p in ref_c])), ref_total=float(np.mean([p['total'] for p in ref_c])),
                  settle_ms_mean=float(np.mean([1000.0 * s / metas7[h]['fc'] for h in HID]))))
WW = pd.DataFrame(W)
WW['compute_saved'] = WW.ref_compute - WW.compute
WW.to_csv(R7 / 'step7_wake.csv', index=False)

# ---------------------------------------------------------------- 4. the front with step 6's configurations
s6 = pd.read_csv(R6 / 'cohort_configs.csv')
s6 = s6[s6.causal].copy()
s6['label'] = s6.dev + ' ' + s6.curve + ' Q' + s6.q.astype(int).astype(str) + ' k' + s6.k.astype(str)
s6['source'] = 'step 6'
s7 = CC.copy()
s7['label'] = ('sync250 ' + s7.est + ' ' + s7.gate + ' Q' + s7.q.astype(int).astype(str)
               + np.where(s7.gate == 'wake', ' S' + s7.settle.astype(str) + ' ' + s7['init'], ''))
s7['source'] = 'step 7'
F = pd.concat([s6[['label', 'source', 'acc', 'pps', 'cov', 'central_total']],
               s7[['label', 'source', 'acc', 'pps', 'cov', 'central_total']]], ignore_index=True)
F = F[~F.label.str.startswith('sync250 nro none') & ~F.label.str.startswith('sync250 nro own75')]   # = step 5 / 6 rows
dom = np.zeros(len(F), bool)
for i in range(len(F)):
    r = F.iloc[i]
    better = ((F.acc >= r.acc) & (F['cov'] >= r['cov']) & (F.central_total <= r.central_total)
              & ((F.acc > r.acc) | (F['cov'] > r['cov']) | (F.central_total < r.central_total)))
    dom[i] = bool(better.any())
F['on_front'] = ~dom
F.to_csv(R7 / 'step7_front.csv', index=False)
floors = []
for fl_ in (0.0, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95):
    G = F[F['cov'] >= fl_]
    best = G.sort_values(['acc', 'central_total'], ascending=[False, True]).iloc[0]
    cheap = G.sort_values('central_total').iloc[0]
    floors.append(dict(floor=fl_, best=best.label, best_acc=best.acc, best_cov=best['cov'], best_uW=best.central_total,
                       cheapest=cheap.label, cheap_acc=cheap.acc, cheap_cov=cheap['cov'], cheap_uW=cheap.central_total))
FL = pd.DataFrame(floors)

# ---------------------------------------------------------------- checks
audit = {}
chk = [max(abs(x) for x in metas7[h]['check'][k].values()) for h in PILOTS + HID for k in metas7[h]['check']]
audit['nro_rows_minus_step5_max_abs'] = float(max(chk))
audit['nro_rows_compared'] = len(chk)
audit['kernel_check'] = json.loads((R7 / 'step7_kernel_check.json').read_text())
audit['counted_forms_vs_kernel'] = verify_est_forms()
audit['same_items_seeds_handling_as_step5'] = all(metas7[h]['seed0'] == metas5[h]['sync250']['seed0']
                                                  and metas7[h]['handling'] == metas5[h]['sync250']['handling'] for h in PILOTS + HID)
audit['same_block_bootstrap_blocks_as_step5'] = all(metas7[h]['n_blocks'] == metas5[h]['n_blocks'] for h in PILOTS + HID)
audit['nro_P75_threshold_equals_step5'] = all(metas7[h]['thr']['nro'] == float(metas5[h]['sync250']['thr']['nro']['75'])
                                              for h in PILOTS + HID)
# the runs took step 5's rlp thresholds from its meta files; the rows' CSV round trip can move the last bit
audit['wake_thresholds_minus_step5_rlp_max_rel'] = float(max(
    abs(rows7[h].thr.values[i7(h, 'nro', 'wake', float(q), s, ini)] / float(metas5[h]['sync250']['thr']['rlp'][str(q)]) - 1.0)
    for h in PILOTS + HID for q, s, ini in WAKE))
audit['every_config_has_all_hemis'] = bool((CC.n == len(HID)).all())
audit['n_hemis'], audit['n_patients'] = len(HID), len(subs)
audit['pilots_in_cohort'] = bool(set(PILOTS) & set(HID))
so = np.array([metas7[h]['sense_open_2nd'][e] for h in HID for e in ESTS])
audit['own_gate_sensing_open_2nd_half'] = dict(min=float(so.min()), max=float(so.max()), median=float(np.median(so)))
audit['cost_chain_equals_step6'] = dict(none=BASE6['none'], fixed_nro=BASE6['fixed/nro'], fixed_rlp=BASE6['fixed/rlp'],
                                        per_pulse_cycles=PPC)
audit['est_cycles_per_sample_at_22Hz'] = {e: dict(ungated=cycles_per_sample(e, 'none', 22.0), gated=cycles_per_sample(e, 'own75', 22.0))
                                          for e in ESTS}
audit['scored_second_half_only'] = 'asserted per run in next_step5.score (test.t.min() >= split)'
audit['wake_awake_minus_alwayson_open_max'] = float(WW.awake_minus_open_max.max())
audit['wake_awake_minus_alwayson_open_mean'] = {f'Q{int(r.q)} S{r.settle} {r.init}': float(r.awake - r.ref_open) for r in WW.itertuples()}
(R7 / 'step7_audit.json').write_text(json.dumps(audit, indent=1, default=float))


# ---------------------------------------------------------------- report
def fmt(m, lo, hi, sign=False):
    sg_ = '+' if sign else ''
    return f'{m:{sg_}.1f} [{lo:{sg_}.1f}, {hi:{sg_}.1f}]'


lines = ['# Next step 7: cheaper estimators in the closed loop, and a wake-up gate', '',
         f'{len(HID)} hemispheres from {len(subs)} patients (step 3), 250 Hz with the artifact; pilots apart. Second-half accuracy',
         '(% within +/-45 deg), cohort means with 95% two-stage bootstrap intervals; power at the central assumptions (low / high).', '',
         '## Estimators', '',
         '| Estimator | Gate | Accuracy | Pulses/s | Coverage | Cycles/sample | Compute uW | Total uW (low / high) | uJ per on-target |',
         '|---|---|---|---|---|---|---|---|---|']
for est in ESTS:
    for gate, q in (('none', 100.0), ('own75', 75.0)):
        r = row_of(est, gate, q)
        lines.append(f"| {NAME[est]} | {gate} | {fmt(r.acc, r.lo, r.hi)} | {r.pps:.2f} | {100 * r['cov']:.0f}% | {r.cycles_per_sample:.0f} | "
                     f"{r.central_compute:.2f} | {r.central_total:.2f} ({r.low_total:.2f} / {r.high_total:.2f}) | {r.central_E_on:.2f} |")
lines += ['', '## Accuracy minus the NRO at the same coverage and the same pulse rate (paired)', '',
          '| Estimator | Gate | at matched coverage | at matched pulse rate |', '|---|---|---|---|']
for est in ESTS:
    for gate in ('none', 'own75'):
        a = MM[(MM.est == est) & (MM.gate == gate) & (MM.x == 'cov')].iloc[0]
        b = MM[(MM.est == est) & (MM.gate == gate) & (MM.x == 'pps')].iloc[0]
        lines.append(f'| {NAME[est]} | {gate} | {fmt(a.d_nro, a.lo, a.hi, True)} (n {a.n}, {a.hemis_better} better) | '
                     f'{fmt(b.d_nro, b.lo, b.hi, True)} (n {b.n}, {b.hemis_better} better) |')
lines += ['', '## Wake gate (rlp envelope wakes the NRO) against the always-on NRO with the same gate (step 5 fixed/rlp)', '',
          '| Q | Settle (cycles) | Restart | Accuracy | minus always-on | at matched coverage | Pulses/s | Coverage | Awake | '
          'Compute uW (always-on) | Total uW (always-on) |', '|---|---|---|---|---|---|---|---|---|---|---|']
for r in WW.itertuples():
    lines.append(f'| {r.q} | {r.settle} | {r.init} | {fmt(r.acc, r.lo, r.hi)} | {fmt(r.d_same_gate, r.d_lo, r.d_hi, True)} '
                 f'({r.hemis_lower} lower) | {fmt(r.d_matched_cov, r.dm_lo, r.dm_hi, True)} (n {r.n_matched}) | {r.pps:.2f} ({r.ref_pps:.2f}) | '
                 f'{100 * r.cov:.0f}% ({100 * r.ref_cov:.0f}%) | {100 * r.awake:.0f}% ({100 * r.ref_open:.0f}%) | '
                 f'{r.compute:.2f} ({r.ref_compute:.2f}) | {r.total:.2f} ({r.ref_total:.2f}) |')
lines += ['', '## Best configuration at each burst-coverage floor (step 6 and step 7 configurations, central)', '']
for r in FL.itertuples():
    lines.append(f'- coverage >= {100 * r.floor:.0f}%: most accurate {r.best} {r.best_acc:.1f}% at {r.best_uW:.1f} uW (cov {100 * r.best_cov:.0f}%); '
                 f'cheapest {r.cheapest} {r.cheap_acc:.1f}% at {r.cheap_uW:.1f} uW (cov {100 * r.cheap_cov:.0f}%)')
lines += ['', '## Step 7 configurations on the three-objective front (accuracy, coverage, power)', '']
for r in F[(F.source == 'step 7') & F.on_front].itertuples():
    lines.append(f'- {r.label}: {r.acc:.1f}%, cov {100 * r.cov:.0f}%, {r.pps:.2f}/s, {r.central_total:.2f} uW')
lines += ['', '## Pilots (each its own recording; not pooled)', '']
for iid in PILOTS:
    d = rows7[iid]
    parts = []
    for est in ESTS:
        for gate, q in (('none', 100.0), ('own75', 75.0)):
            r = d.iloc[i7(iid, est, gate, q)]
            parts.append(f'{est} {gate} {r.all_acc45:.1f}% {r.pulses_per_s:.1f}/s cov {100 * r.burst_coverage:.0f}%')
    lines.append(f'- {iid}: ' + '; '.join(parts))
    wk = []
    for s, ini in ((0, 'kept'), (0, 'forced'), (4, 'kept'), (4, 'forced')):
        r = d.iloc[i7(iid, 'nro', 'wake', 75.0, s, ini)]
        wk.append(f'S{s} {ini} {r.all_acc45:.1f}% {r.pulses_per_s:.1f}/s')
    ref = rows5[iid].iloc[i5(iid, 'fixed/rlp', 75.0)]
    lines.append(f'- {iid} wake Q75: ' + '; '.join(wk) + f' (always-on fixed/rlp {ref.all_acc45:.1f}% {ref.pulses_per_s:.1f}/s)')
lines += ['', '## Checks', '', '```', json.dumps(audit, indent=1, default=float), '```']
(R7 / 'STEP7_NEXT.md').write_text('\n'.join(lines), encoding='utf-8')
summary = dict(configs=CC.to_dict('records'), matched=MM.to_dict('records'), wake=WW.to_dict('records'), floors=FL.to_dict('records'),
               front_step7=F[(F.source == 'step 7') & F.on_front].to_dict('records'), audit=audit)
(R7 / 'step7_summary.json').write_text(json.dumps(summary, indent=1, default=float))

# figure rows
fe = CC[CC.gate != 'wake'][['est', 'gate', 'acc', 'lo', 'hi', 'pps', 'cov', 'central_compute', 'central_total', 'low_total', 'high_total']].copy()
fe['cov'] = 100 * fe['cov']
fe = fe.merge(MM[MM.x == 'cov'][['est', 'gate', 'd_nro', 'lo', 'hi', 'n']].rename(columns={'d_nro': 'dcov', 'lo': 'dcov_lo', 'hi': 'dcov_hi', 'n': 'n_cov'}),
              on=['est', 'gate'])
fe = fe.merge(MM[MM.x == 'pps'][['est', 'gate', 'd_nro', 'lo', 'hi', 'n']].rename(columns={'d_nro': 'dpps', 'lo': 'dpps_lo', 'hi': 'dpps_hi', 'n': 'n_pps'}),
              on=['est', 'gate'])
fe['name'] = fe.est.map(NAME)
fe.round(3).to_csv(FIG / 'chart7_est.csv', index=False)
fw = WW[['q', 'settle', 'init', 'acc', 'lo', 'hi', 'pps', 'cov', 'awake', 'd_same_gate', 'd_lo', 'd_hi', 'ref_acc', 'ref_pps', 'ref_cov',
         'compute', 'ref_compute', 'total', 'ref_total', 'compute_saved']].copy()
for c in ('cov', 'awake', 'ref_cov'):
    fw[c] = 100 * fw[c]
fw.round(3).to_csv(FIG / 'chart7_wake.csv', index=False)
print('\n'.join(lines[:70]))
