"""Next step 5, follow-up: is a pulse on the rising half of a burst more accurate than one on the falling half?

For every cohort hemisphere at 250 Hz with the artifact, step 5's runs are repeated exactly (same scenario, seeds,
handling and first-half thresholds, read from step 5's meta files) for the ungated device and for fixed/nro and
rise/nro and the oracle at Q75. Each scored second-half pulse is labelled by the zero-phase truth envelope around it:
  in burst : |a_zp| above the oracle gate (first-half P75), as step 5's in-burst share
  rising   : |a_zp| 10 ms after the pulse minus 10 ms before it > 0 (the truth envelope, not the device's)
and accuracy (% within +/-45 deg) is reported for rising and falling in-burst pulses separately.
The truth envelope is non-causal on purpose: it says where in the real burst the pulse landed.
Check: each repeated run's accuracy and pulse rate equal step 5's rows.
Usage: python -I next_step5_edge.py <worker> <n workers>   |   python -I next_step5_edge.py report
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
import next_step5 as N5  # noqa: E402

S = NL.S
FS0 = S.FS0
OUT = N5.OUT / 'edge'
OUT.mkdir(parents=True, exist_ok=True)
DEV = 'sync250'
HALF_S = 0.010


def label(sc, test):
    az = np.abs(sc['a_zp'])
    d = int(round(HALF_S * FS0))
    m = np.round(test.t.values * FS0).astype(np.int64) - 1          # a_zp[m] is the truth at time (m + 1) / FS0
    m = np.clip(m, d, len(az) - 1 - d)
    slope = az[m + d] - az[m - d]
    inb = test.amp_zp.values > sc['gate']
    return inb, slope > 0


def acc(e):
    return 100.0 * np.mean(np.abs(e) < 45.0) if len(e) else np.nan


def run_item(it):
    t0 = time.time()
    sc = N5.scenario_for(it)
    bursts = N5.truth_bursts(sc)
    meta = json.loads((N5.IOUT / f"{it['id']}_meta.json").read_text())[DEV]
    ref = pd.read_csv(N5.IOUT / f"{it['id']}_rows.csv")
    ref = ref[ref.dev == DEV]
    hn, seed0 = meta['handling'], int(meta['seed0'])
    cfg = NL.prep(N3.cfg_for(sc, DEV, 'cont', None, hn))
    envd = fl.env_design(cfg['fs'], sc['fc'], hb=sc['hb_dev'])
    thr = {e: {int(q): float(v) for q, v in d.items()} for e, d in meta['thr'].items()}
    # the oracle gate on the device's sample grid, as step 5 builds it (the sensing-only run gives the grid)
    _, _, res_s = NL.run_one(sc, cfg, N5.TG[0], N5.TG[0], np.inf, seed0 + 99, 'fast', keep=True, env=envd, rec_env=True)
    assert len(res_s['tp']) == 0
    az = np.abs(sc['a_zp'])
    idx = np.clip(np.round(np.arange(len(res_s['amp'])) * FS0 / cfg['fs'] - 1).astype(np.int64), 0, len(az) - 1)
    ext = (az[idx] > sc['gate']).astype(np.uint8)
    del res_s
    out = []
    for curve in ('none', 'fixed/nro', 'rise/nro', 'oracle'):
        if curve == 'none':
            row, test = N5.ungated(sc, cfg, seed0, bursts)
            r0 = ref[ref.curve == 'none'].iloc[0]
        elif curve == 'oracle':
            row, test = N5.gated(sc, cfg, seed0, bursts, curve, ext=ext)
            r0 = ref[(ref.curve == curve) & (ref.q == 75)].iloc[0]
        else:
            row, test = N5.gated(sc, cfg, seed0, bursts, curve, spec=N5.spec_for(curve, 75, thr), envd=envd)
            r0 = ref[(ref.curve == curve) & (ref.q == 75)].iloc[0]
        d_acc = row['all_acc45'] - float(r0.all_acc45)
        d_pps = row['pulses_per_s'] - float(r0.pulses_per_s)
        assert abs(d_acc) < 1e-9 and abs(d_pps) < 1e-9, (it['id'], curve, d_acc, d_pps)
        inb, rise = label(sc, test)
        e = test.e.values
        out.append(dict(item=it['id'], curve=curve, n=len(e), acc_all=acc(e), n_inb=int(inb.sum()),
                        n_rise=int((inb & rise).sum()), n_fall=int((inb & ~rise).sum()),
                        acc_rise=acc(e[inb & rise]), acc_fall=acc(e[inb & ~rise]),
                        acc_out=acc(e[~inb]), n_out=int((~inb).sum()),
                        check_acc_minus_step5=d_acc, check_pps_minus_step5=d_pps))
    pd.DataFrame(out).to_csv(OUT / f"{it['id']}_edge.csv", index=False)
    print(it['id'], ' | '.join(f"{r['curve']}: rise {r['acc_rise']:.1f}% ({r['n_rise']}) fall {r['acc_fall']:.1f}% "
                               f"({r['n_fall']}) out {r['acc_out']:.1f}%" for r in out), f"{(time.time() - t0) / 60:.1f} min", flush=True)


def report():
    H = [it for it in N5.items() if it['kind'] == 'hemi']
    D = pd.concat([pd.read_csv(OUT / f"{it['id']}_edge.csv") for it in H])
    assert D.item.nunique() == 34
    D['patient'] = D.item.str.rsplit('_', n=1).str[0]
    rng = np.random.default_rng(12345)
    res = {}
    for curve, g in D.groupby('curve'):
        g = g.set_index('item')
        dif = (g.acc_rise - g.acc_fall).dropna()
        pats = sorted(set(g.patient))
        boots = []
        for _ in range(2000):
            pick = rng.choice(pats, len(pats))
            vals = np.concatenate([dif[g.loc[dif.index].patient == p].values for p in pick])
            boots.append(vals.mean())
        share_fall = (g.n_fall / (g.n_rise + g.n_fall)).mean()
        share_out = (g.n_out / g.n).mean()
        res[curve] = dict(acc_rise=float(g.acc_rise.mean()), acc_fall=float(g.acc_fall.mean()), acc_out=float(g.acc_out.mean()),
                          rise_minus_fall=float(dif.mean()), ci=[float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5))],
                          n_hemis=int(len(dif)), hemis_rise_better=int((dif > 0).sum()),
                          share_fall_of_inburst=float(share_fall), share_outside_burst=float(share_out),
                          max_abs_check=float(max(g.check_acc_minus_step5.abs().max(), g.check_pps_minus_step5.abs().max())))
    (OUT / 'edge_summary.json').write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'report':
        report()
    else:
        k, n = int(sys.argv[1]), int(sys.argv[2])
        todo = [it for it in N5.items() if it['kind'] == 'hemi' and not (OUT / f"{it['id']}_edge.csv").exists()]
        for j, it in enumerate(todo):
            if j % n == k:
                run_item(it)
        print('worker done', flush=True)
