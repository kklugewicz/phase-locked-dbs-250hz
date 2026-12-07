"""Next step 3: the frozen pipeline on every ds004998 hemisphere with a first-half beta peak.

Frozen from steps 1-2 and step 5 (nothing is tuned on the cohort):
  scenario  : the hemisphere's chosen pair (next_step3_prep.py), 2000 -> 4096 Hz, session 2 s .. T_end, split in
              halves; device band = first-half 1/f-corrected peak fc +/- 2.5 Hz (lo4), every model time constant
              scaled by c = fc / 22.5; truth = zero-phase band fc +/- 2.5 Hz; amplitude scaled so the first-half
              beta-band RMS equals dataset1's (all exactly as patient 2 in step 5; checked below)
  front end : percept_hp (two 1 Hz high-passes + two 100 Hz low-passes) at both rates
  artifact  : charge-balanced templates, 4 ms passive recharge (step 2's middle case), same bank at both rates
  devices   : ref4096 (Elliot's rate, nearest trigger), sync250 (predict, pulse on the flag sample),
              sched250 (scheduled, sub-sample pulse time)
  handling  : with the artifact, mean-template subtraction + 8, 12, 16 or 20 ms from the pulse (every step-2
              choice), picked per device, gate and hemisphere by the lowest FIRST-half SD; without the artifact
              nothing is bridged
  gate      : none, or causal with the threshold from a sensing-only run (first half)
  protocol  : nextlib.run_config (8 targets, one first-half offset, second half scored)
Per hemisphere all 30 runs are kept for a block bootstrap (4 s blocks, 2000 draws, paired in time).
Usage: python -I next_step3.py <worker> <n workers>   |   python -I next_step3.py check
"""
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.io as sio
import scipy.signal as sg

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nextlib as NL  # noqa: E402
import next_step3_prep as P  # noqa: E402

S = NL.S
FS0 = S.FS0
OUT = NL.RES / 'next' / 'step3'
HOUT = OUT / 'hemi'
HOUT.mkdir(parents=True, exist_ok=True)
DEV = {'ref4096': (FS0, 'nearest'), 'sync250': (250, 'predict'), 'sched250': (250, 'scheduled')}
CANDS = {'S8P': 8, 'S12P': 12, 'S16P': 16, 'S20P': 20}
TMPL = 'bal4'
FE = 'percept_hp'

_x1 = sio.loadmat(S.SM / 'dataset1.mat')['rawNot'][:, 1].astype(float)
_a1 = S.truth(_x1, S.beta_peak(_x1, 2, 62), 2.5)
MS1 = np.mean(np.abs(_a1[2 * FS0 - 1:31 * FS0]) ** 2)        # dataset1 first-half beta power (mean square)


def build(name, x, T_end, split):
    """the patient-2 recipe of step5_variants.scenario for any 4096 Hz recording x"""
    assert len(x) / FS0 > T_end
    fc = S.beta_peak_ap(x[:int(split * FS0)], 2, split)
    fpk, c, hb, hb_dev = fc, fc / 22.5, 2.5, 2.5
    a2 = S.truth(x, fpk, hb)
    g = np.sqrt(MS1 / np.mean(np.abs(a2[2 * FS0 - 1:int(split * FS0)]) ** 2))
    x = x * g
    a_zp = S.truth(x, fpk, hb)
    gate = float(np.percentile(np.abs(a_zp[2 * FS0 - 1:int(split * FS0)]), 75))
    return dict(name=name, x=x, c=c, T_end=T_end, split=split, fpk=fpk, hb=hb, fc=fc, hb_dev=hb_dev, a_zp=a_zp, gate=gate,
                inputs={}, gain=g)


def cfg_for(sc, dev, art, gate, hname=None):
    fs, trig = DEV[dev]
    c = dict(scenario=sc['name'], fs=fs, bp='lo4', trigger=trig, fe=FE, art=art, offset='flag', k=1, gate=gate, label=dev, tmpl=TMPL)
    if art == 'off':
        c.update(width_ms=0, blank_ref='flag', sub=None, handling='noart_w0')
    else:
        c.update(width_ms=CANDS[hname], blank_ref='pulse', sub='mean', handling=hname)
    return c


def check():
    """the builder reproduces step 5's patient-2 scenario (R1-2 and L2-3 from 122 s) exactly"""
    out = {}
    z = np.load(NL.W.parent / 'data' / 'lfp_6m9kB5_medoff_rest_bipolar.npz')
    for name, pair in (('patient2', 'R1_2'), ('patient2L', 'L2_3')):
        xr = z[pair].astype(float)[int(S.P2_START * 2000):]
        mine = build(name, sg.resample_poly(xr - xr.mean(), 256, 125), 164.0, 83.0)
        ref = S.scenario(name)
        out[name] = {k: float(np.max(np.abs(np.asarray(mine[k]) - np.asarray(ref[k])))) for k in ('x', 'a_zp', 'gate', 'fc', 'c', 'fpk')}
    print(json.dumps(out))
    (OUT / 'step3_builder_check.json').write_text(json.dumps(out, indent=1))


def run_hemi(h):
    x = P.load_pair(h['npz'], h['pair'])
    T_end, split = P.session(len(x))
    assert (T_end, split) == (h['T_end'], h['split'])
    sc = build(h['id'], x, T_end, split)
    assert sc['fc'] == h['f1']
    rows, tests, t0 = [], [], time.time()
    for di, dev in enumerate(DEV):
        seed = 900000 + 10000 * h['index'] + 1000 * di
        for gate in (None, 'causal'):
            grp = []
            for art, hn in [('off', None)] + [('cont', k) for k in CANDS]:
                cfg = cfg_for(sc, dev, art, gate, hn)
                row, test = NL.run_config(dict(cfg), seed, 'fast', keep_test=True, sc=sc)
                row.update(seed0=seed, subject=h['sub'], hemi=h['hemi'], pair=h['pair'], ratio1=h['ratio1'], gain=sc['gain'],
                           T_end=T_end, split=split, oracle_gate=sc['gate'])
                rows.append(row)
                tests.append(test)
                if art == 'cont':
                    grp.append(len(rows) - 1)
            best = min(grp, key=lambda i: rows[i]['firsthalf_sd'])
            for i in grp:
                rows[i]['chosen'] = i == best
            rows[grp[0] - 1]['chosen'] = True                   # the no-artifact run of this device and gate
            print(f"{h['id']} {dev} gate {gate}: no artifact {rows[grp[0] - 1]['all_acc45']:.1f}%, artifact "
                  + ', '.join(f"{rows[i]['handling']} {rows[i]['all_acc45']:.1f}% (sd1 {rows[i]['firsthalf_sd']:.0f})" for i in grp)
                  + f" -> {rows[best]['handling']}", flush=True)
    for row, test in zip(rows, tests):                         # bootstrap columns line up with the rows
        assert abs(100.0 * np.mean(np.abs(test.e.values) < 45.0) - row['all_acc45']) < 1e-9
    B, edges = NL.block_boot(tests, split, T_end)
    pd.DataFrame(rows).to_csv(HOUT / f"{h['id']}_rows.csv", index=False)
    np.save(HOUT / f"{h['id']}_boot.npy", B)
    (HOUT / f"{h['id']}_meta.json").write_text(json.dumps(dict(id=h['id'], fc=sc['fc'], c=sc['c'], gain=sc['gain'], T_end=T_end,
                                                                split=split, oracle_gate=sc['gate'], n_blocks=len(edges) - 1,
                                                                minutes=(time.time() - t0) / 60), indent=1))
    print(f"{h['id']} done in {(time.time() - t0) / 60:.1f} min", flush=True)


if __name__ == '__main__':
    if sys.argv[1] == 'check':
        check()
        sys.exit()
    k, n = int(sys.argv[1]), int(sys.argv[2])
    H = [h for h in json.loads((OUT / 'cohort_hemis.json').read_text())['hemis'] if h['included']]
    for h in H:
        if h['index'] % n != k:
            continue
        if (HOUT / f"{h['id']}_rows.csv").exists():
            print(h['id'], 'already done', flush=True)
            continue
        run_hemi(h)
    print('worker done', flush=True)
