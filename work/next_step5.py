"""Next step 5: gating, accuracy against coverage.

Items    : the 34 cohort hemispheres of step 3 (same scenarios) and the pilot scenarios dataset1, patient2 (R1-2)
           and patient2L (L2-3).
Devices  : sync250 (250 Hz, pulse on the flag sample) and ref4096 (Elliot's rate), both WITH the artifact
           (charge-balanced template, 4 ms recharge) and mean-template subtraction + the window step 3 chose for
           the causal gate (lowest first-half SD); the pilot scenarios choose it here the same way.
Gates    : a rule on an envelope, each swept over first-half percentiles Q of that envelope:
           fixed/nro  NRO amplitude above P_Q (Q = 75 is step 3's causal gate)
           run10/nro, run30/nro  above the running P_Q of the past 10 / 30 s (no first-half threshold)
           hyst/nro   opens above P_Q, closes below P_(Q-20)
           minlen/nro above P_Q for 100 ms before it opens
           rise/nro   above P_Q and higher than 25 ms earlier
           fixed/hil  causal FIR Hilbert envelope of the bandpass output (50 ms delay)
           fixed/rlp  rectified bandpass output through a 5 Hz low-pass
           fixed/snr  narrowband SNR (5 Hz low-passed power over a 2 s mean of the Kalman-minus-bandpass power)
           oracle     the zero-phase truth envelope |a_zp| above its first-half P_Q: not causal, the upper curve
           4096 Hz runs fixed/nro, run30/nro, hyst/nro and the oracle.
Thresholds: one sensing-only run per item and device (no pulses; seed0 + 99 and target 0 as step 3), each
           envelope's percentile over 2 s .. split; the oracle's over |a_zp| on the same span.
Protocol : step 3's causal protocol: pass A' (seeds seed0 + 100 + i, gated) gives the first-half offset; pass B
           (seed0 + 200 + i, gated) is scored on the second half. The ungated point is step 3's no-gate
           protocol (pass A seed0 + i, pass B seed0 + 200 + i). Seeds are step 3's per hemisphere and device,
           so every gate of an item and device sees the same artifact draws.
Coverage : truth bursts = runs of |a_zp| above the oracle gate (first-half P75) lasting >= 100 ms inside the
           second half; coverage = share of them that get at least one pulse (mean over the 8 targets); pulses
           per second; share of pulses inside |a_zp| > gate; share of second-half samples with the gate open.
Usage: python -I next_step5.py <worker> <n workers>
"""
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fastloop as fl  # noqa: E402
import nextlib as NL  # noqa: E402
import next_step3 as N3  # noqa: E402
import next_step3_prep as P  # noqa: E402
import replica as rp  # noqa: E402

S = NL.S
FS0 = S.FS0
OUT = NL.RES / 'next' / 'step5'
IOUT = OUT / 'items'
IOUT.mkdir(parents=True, exist_ok=True)
R3 = NL.RES / 'next' / 'step3'
Q = [25, 50, 65, 75, 85, 90, 95]
ENV_COL = {'nro': 0, 'hil': 1, 'rlp': 2, 'snr': 3}
CURVES = {'sync250': ['fixed/nro', 'run10/nro', 'run30/nro', 'hyst/nro', 'minlen/nro', 'rise/nro', 'fixed/hil', 'fixed/rlp',
                      'fixed/snr', 'oracle'],
          'ref4096': ['fixed/nro', 'run30/nro', 'hyst/nro', 'oracle']}
DI = {'ref4096': 0, 'sync250': 1}                       # step 3's device index (seed rule)
PILOTS = ['dataset1', 'patient2', 'patient2L']
MIN_BURST_S = 0.1
TG = [math.radians(d) for d in NL.TARGETS_DEG]


def items():
    H = [h for h in json.loads((R3 / 'cohort_hemis.json').read_text())['hemis'] if h['included']]
    return [dict(kind='pilot', id=p, m=m) for m, p in enumerate(PILOTS)] + [dict(kind='hemi', id=h['id'], h=h) for h in H]


def scenario_for(it):
    if it['kind'] == 'pilot':
        return S.scenario(it['id'])
    h = it['h']
    sc = N3.build(h['id'], P.load_pair(h['npz'], h['pair']), h['T_end'], h['split'])
    assert sc['fc'] == h['f1']
    return sc


def spec_for(curve, q, thr):
    rule, _, env = curve.partition('/')
    if rule == 'fixed':
        return dict(rule='fixed', env=env, thr=thr[env][q])
    if rule in ('run10', 'run30'):
        return dict(rule='run', env=env, q=float(q), win_s=float(rule[3:]), min_s=2.0)
    if rule == 'hyst':
        return dict(rule='hyst', env=env, thr=thr[env][q], thr_lo=thr[env][q - 20])
    if rule == 'minlen':
        return dict(rule='minlen', env=env, thr=thr[env][q], minlen_s=0.1)
    if rule == 'rise':
        return dict(rule='rise', env=env, thr=thr[env][q], rise_s=0.025)
    raise ValueError(curve)


def truth_bursts(sc):
    """second-half runs of |a_zp| > the oracle gate lasting >= MIN_BURST_S; a_zp[m] is the truth at time (m + 1) / FS0"""
    az = np.abs(sc['a_zp'])
    m0, m1 = int(math.ceil(sc['split'] * FS0)) - 1, int(math.floor(sc['T_end'] * FS0)) - 1
    on = np.concatenate([[False], az[m0:m1 + 1] > sc['gate'], [False]])
    d = np.diff(on.astype(np.int8))
    st, en = np.flatnonzero(d == 1), np.flatnonzero(d == -1) - 1          # inclusive sample runs
    t0, t1 = (m0 + st + 1) / FS0, (m0 + en + 1) / FS0
    keep = (t1 - t0) >= MIN_BURST_S
    return t0[keep], t1[keep]


def coverage(t, b0, b1):
    """share of bursts [b0, b1] holding at least one pulse time of t"""
    if len(b0) == 0:
        return np.nan
    t = np.sort(t)
    i0 = np.searchsorted(t, b0, 'left')
    i1 = np.searchsorted(t, b1, 'right')
    return float(np.mean(i1 > i0))


def score(sc, fs, B, bursts, label):
    """pass B results -> the scored row (run_config's statistics + coverage) and the pooled second-half frame"""
    split, T_end = sc['split'], sc['T_end']
    tests, cov, opn = [], [], []
    for i, (df, _, res) in enumerate(B):
        df = df.copy()
        df['target'] = NL.TARGETS_DEG[i]
        te = df[df.t >= split]
        tests.append(te)
        cov.append(coverage(te.t.values, *bursts))
        g = res['gopen'][int(math.ceil(split * fs)):int(math.floor(T_end * fs)) + 1]
        opn.append(float(np.mean(g)))
    test = pd.concat(tests)
    assert len(test) == 0 or test.t.min() >= split
    s = S.stats(test.e)
    o = S.stats(test[test.amp_zp > sc['gate']].e)
    row = dict(curve=label, pulses_per_s=len(test) / len(TG) / (T_end - split), burst_coverage=float(np.mean(cov)),
               n_bursts=len(bursts[0]), inburst_frac=float(np.mean(test.amp_zp > sc['gate'])) if len(test) else np.nan,
               open_frac=float(np.mean(opn)), **{f'all_{k}': v for k, v in s.items()}, **{f'oracle_{k}': v for k, v in o.items()})
    return row, test


def gated(sc, cfg, seed0, bursts, label, spec=None, ext=None, envd=None):
    split = sc['split']
    A = [NL.run_one(sc, cfg, T, T, None, seed0 + 100 + i, 'fast', ext_gate=ext, gate_spec=spec, env=envd) for i, T in enumerate(TG)]
    first = np.concatenate([df[df.t < split].e.values for df, _ in A])
    b1 = S.cmean(first)[0] if len(first) else 0.0
    s1 = S.stats(S.wrapd(first - b1))
    B = [NL.run_one(sc, cfg, rp.wrap(T - math.radians(b1)), T, None, seed0 + 200 + i, 'fast', ext_gate=ext, gate_spec=spec, env=envd,
                    keep=True) for i, T in enumerate(TG)]
    row, test = score(sc, cfg['fs'], B, bursts, label)
    row.update(offset_first_half=b1, **{f'firsthalf_{k}': v for k, v in s1.items()})
    return row, test


def ungated(sc, cfg, seed0, bursts):
    split = sc['split']
    A = [NL.run_one(sc, cfg, T, T, None, seed0 + i, 'fast') for i, T in enumerate(TG)]
    first = np.concatenate([df[df.t < split].e.values for df, _ in A])
    b1 = S.cmean(first)[0]
    s1 = S.stats(S.wrapd(first - b1))
    B = [NL.run_one(sc, cfg, rp.wrap(T - math.radians(b1)), T, None, seed0 + 200 + i, 'fast', keep=True) for i, T in enumerate(TG)]
    row, test = score(sc, cfg['fs'], B, bursts, 'none')
    row.update(offset_first_half=b1, **{f'firsthalf_{k}': v for k, v in s1.items()})
    return row, test


def handling_for(it, sc, dev):
    """(handling, seed0, step-3 reference rows or the pilot's candidate rows)"""
    if it['kind'] == 'hemi':
        r = pd.read_csv(R3 / 'hemi' / f"{it['id']}_rows.csv")
        c = r[(r.label == dev) & (r.gate == 'causal') & (r.art == 'cont') & (r.chosen)]
        assert len(c) == 1
        c = c.iloc[0]
        seed0 = 900000 + 10000 * it['h']['index'] + 1000 * DI[dev]
        assert int(c.seed0) == seed0
        u = r[(r.label == dev) & (r.gate.isna()) & (r.art == 'cont') & (r.handling == c.handling)]
        assert len(u) == 1
        ref = dict(causal_acc45=float(c.all_acc45), causal_pps=float(c.pulses_per_s), causal_b1=float(c.offset_first_half),
                   causal_thr_sense=float(c.causal_thr_sense), none_acc45=float(u.iloc[0].all_acc45),
                   none_pps=float(u.iloc[0].pulses_per_s))
        return c.handling, seed0, ref, []
    seed0 = 980000 + 10000 * it['m'] + 1000 * DI[dev]
    cand = []
    for hn in N3.CANDS:
        row = NL.run_config(N3.cfg_for(sc, dev, 'cont', 'causal', hn), seed0, 'fast', sc=sc)
        row.update(seed0=seed0, item=it['id'])
        cand.append(row)
    best = min(cand, key=lambda r: r['firsthalf_sd'])
    for r in cand:
        r['chosen'] = r is best
    ref = dict(causal_acc45=best['all_acc45'], causal_pps=best['pulses_per_s'], causal_b1=best['offset_first_half'],
               causal_thr_sense=best['causal_thr_sense'], none_acc45=np.nan, none_pps=np.nan)
    return best['handling'], seed0, ref, cand


def run_item(it):
    t0 = time.time()
    sc = scenario_for(it)
    split, T_end = sc['split'], sc['T_end']
    bursts = truth_bursts(sc)
    az = np.abs(sc['a_zp'])
    az1 = az[2 * FS0 - 1:int(split * FS0)]
    othr = {q: float(np.percentile(az1, q)) for q in Q}
    assert othr[75] == sc['gate']
    rows, tests, meta, cands = [], [], dict(id=it['id'], kind=it['kind'], fc=sc['fc'], c=sc['c'], split=split, T_end=T_end,
                                             oracle_gate=sc['gate'], n_bursts=len(bursts[0]),
                                             burst_s=float(np.sum(bursts[1] - bursts[0]))), []
    for dev in ('sync250', 'ref4096'):
        hn, seed0, ref, cand = handling_for(it, sc, dev)
        cands += cand
        cfg = NL.prep(N3.cfg_for(sc, dev, 'cont', None, hn))
        fs = cfg['fs']
        envd = fl.env_design(fs, sc['fc'], hb=sc['hb_dev'])
        # sensing only: no pulse is delivered (threshold +inf), every envelope recorded
        _, amp_s, res_s = NL.run_one(sc, cfg, TG[0], TG[0], np.inf, seed0 + 99, 'fast', keep=True, env=envd, rec_env=True)
        assert len(res_s['tp']) == 0
        E = res_s['env']
        assert np.array_equal(E[:, 0], amp_s)
        lo, hi = 2 * fs, int(split * fs)
        thr = {e: {q: float(np.percentile(E[lo:hi, col], q)) for q in sorted(set(Q) | {q - 20 for q in Q})} for e, col in ENV_COL.items()}
        # step 3's threshold comes back through a CSV, whose default reader can be one unit in the last place off
        thr_diff = thr['nro'][75] - float(ref['causal_thr_sense'])
        assert abs(thr_diff) <= 1e-12 * abs(thr['nro'][75]), (thr['nro'][75], ref['causal_thr_sense'])
        N = len(res_s['amp'])
        idx = np.clip(np.round(np.arange(N) * FS0 / fs - 1).astype(np.int64), 0, len(az) - 1)
        env_o = az[idx]
        meta[dev] = dict(handling=hn, seed0=seed0, thr={e: {str(q): v for q, v in d.items()} for e, d in thr.items()},
                         oracle_thr={str(q): v for q, v in othr.items()}, hil_gain_range=envd['hil_gain_range'],
                         sense_open_frac_2nd={e: {str(q): float(np.mean(E[int(split * fs):int(T_end * fs), col] > thr[e][q])) for q in Q}
                                              for e, col in ENV_COL.items()},
                         sense_open_frac_1st={e: {str(q): float(np.mean(E[lo:hi, col] > thr[e][q])) for q in Q} for e, col in ENV_COL.items()},
                         ref=ref, thr75_minus_step3=thr_diff)
        del res_s, E
        base = dict(item=it['id'], kind=it['kind'], dev=dev, fs=fs, handling=hn, seed0=seed0, fc=sc['fc'])
        row, test = ungated(sc, cfg, seed0, bursts)
        row.update(base, q=100.0, thr=np.nan)
        rows.append(row)
        tests.append(test)
        for curve in CURVES[dev]:
            for q in Q:
                if curve == 'oracle':
                    row, test = gated(sc, cfg, seed0, bursts, curve, ext=(env_o > othr[q]).astype(np.uint8))
                    tq = othr[q]
                else:
                    spec = spec_for(curve, q, thr)
                    row, test = gated(sc, cfg, seed0, bursts, curve, spec=spec, envd=envd)
                    tq = spec.get('thr', np.nan)
                row.update(base, q=float(q), thr=tq)
                rows.append(row)
                tests.append(test)
            got = [r for r in rows if r['dev'] == dev and r['curve'] == curve]
            print(f"{it['id']} {dev} {curve}: " + ', '.join(f"Q{r['q']:.0f} {r['all_acc45']:.1f}% {r['pulses_per_s']:.1f}/s "
                                                           f"cov {100 * r['burst_coverage']:.0f}%" for r in got), flush=True)
        # the checks against step 3 (same scenario, seeds and handling)
        fx = [r for r in rows if r['dev'] == dev and r['curve'] == 'fixed/nro' and r['q'] == 75][0]
        un = [r for r in rows if r['dev'] == dev and r['curve'] == 'none'][0]
        meta[dev]['check'] = dict(fixed75_minus_step3_causal_acc=fx['all_acc45'] - ref['causal_acc45'],
                                  fixed75_minus_step3_causal_pps=fx['pulses_per_s'] - ref['causal_pps'],
                                  fixed75_minus_step3_causal_b1=fx['offset_first_half'] - ref['causal_b1'],
                                  none_minus_step3_none_acc=un['all_acc45'] - ref['none_acc45'],
                                  none_minus_step3_none_pps=un['pulses_per_s'] - ref['none_pps'])
        print(it['id'], dev, 'check', meta[dev]['check'], flush=True)
    for row, test in zip(rows, tests):
        assert len(test) == 0 or abs(100.0 * np.mean(np.abs(test.e.values) < 45.0) - row['all_acc45']) < 1e-9
    Bt, edges = NL.block_boot(tests, split, T_end)
    pd.DataFrame(rows).to_csv(IOUT / f"{it['id']}_rows.csv", index=False)
    np.save(IOUT / f"{it['id']}_boot.npy", Bt.astype(np.float32))
    if cands:
        pd.DataFrame(cands).to_csv(IOUT / f"{it['id']}_handling.csv", index=False)
    meta.update(n_blocks=len(edges) - 1, minutes=(time.time() - t0) / 60)
    (IOUT / f"{it['id']}_meta.json").write_text(json.dumps(meta, indent=1, default=float))
    print(f"{it['id']} done in {(time.time() - t0) / 60:.1f} min", flush=True)


if __name__ == '__main__':
    k, n = int(sys.argv[1]), int(sys.argv[2])
    todo = [it for it in items() if not (IOUT / f"{it['id']}_rows.csv").exists()]
    for j, it in enumerate(todo):
        if j % n != k:
            continue
        run_item(it)
    print('worker done', flush=True)
