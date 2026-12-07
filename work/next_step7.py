"""Next step 7: cheaper phase estimators in the closed loop at 250 Hz with the artifact, then a wake-up gate.

Items, device, artifact handling, seeds, protocol and scoring are next step 5's (sync250: 250 Hz, pulse on the flag
sample; charge-balanced artifact with mean-template subtraction and step 3's window for the causal gate; seeds from
step 5's item files), so every estimator sees the same recordings and artifact draws as the step-5 gating curves.
Estimators (fastloop_est): nro (lo4 + NRO, the step-3/5 pipeline), zc (zero crossing), sogi (SOGI, FLL off),
ot (OscillTrack), echt (endpoint-corrected Hilbert), each with the pilot's own constants at the device band centre fc.
Per estimator: ungated (step 3's no-gate protocol) and gated on its OWN amplitude above the first-half P75 of a
sensing-only run (seed0 + 99, no pulses), as step 3's causal gate. nro must reproduce step 5's rows exactly.
Wake gate (nro only): the bandpass's 5 Hz rectified envelope (step 5's 'rlp', same thresholds) wakes the NRO pair;
asleep, the NRO and the trigger do not run; Q50 / Q75 x settle 0, 1, 2, 4 cycles (round(S fs / fc) samples) x restart
from the kept state or from the forced response. Reference: step 5's fixed/rlp at the same Q (NRO always on, same
gate condition). Usage: python -I next_step7.py <worker> <n workers> | python -I next_step7.py check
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
import fastloop_est as fle  # noqa: E402
import nextlib as NL  # noqa: E402
import next_step3 as N3  # noqa: E402
import next_step5 as N5  # noqa: E402
import replica as rp  # noqa: E402

S = NL.S
FS0 = S.FS0
OUT = NL.RES / 'next' / 'step7'
IOUT = OUT / 'items'
IOUT.mkdir(parents=True, exist_ok=True)
TG = N5.TG
ESTS = ['nro', 'zc', 'sogi', 'ot', 'echt']
WAKE_Q = [50, 75]
SETTLE = [0, 1, 2, 4]
INIT = {'kept': 0, 'forced': 1}


def run_one_est(sc, cfg, target_aim, target_int, gate_thr, seed, est, keep=False, wake_thr=None, settle_n=0, wake_init=0):
    """nextlib.run_one with fastloop_est (same input, generator, Kalman, trigger and per-pulse scoring)"""
    fs = cfg['fs']
    rng = np.random.default_rng(seed)
    gen, mode = None, 'off'
    if cfg['art'] == 'cont':
        bank = cfg['_bank']
        gen, mode = rp.ContGenerator(bank, bank.ncols, rng, bank.maxlen), 'cont'
    width = math.floor(cfg['width_ms'] * 1e-3 * fs)
    kw = dict(trigger=cfg['trigger'], f0=22.0 * sc['c'], nu_f=22.0 * sc['c'], gen=gen, gen_mode=mode,
              pulse_offset=cfg.get('offset', 'flag'), every_k=cfg.get('k', 1), gate_thr=gate_thr, rng=rng,
              record=True, alpha_scale=sc['c'])
    if cfg.get('blank_ref', 'flag') == 'pulse':
        kw.update(blank_ref='pulse', width_f=round(cfg['width_ms'] * fs / 1000.0, 9) - 1e-9)
    if cfg.get('sub') == 'mean':
        kw.update(sub=cfg['_bank'].mean)
    envd = fl.env_design(fs, sc['fc'], hb=sc['hb_dev'])
    res = fle.run_closed_loop(S.get_input(sc, cfg['fe'], fs), fs, S.bandpass_factory(cfg['bp'], fs, sc), S.kal_A(fs, sc['c']),
                              width, target_aim, est=est, est_f0=sc['fc'], lp_sos=envd['lp_sos'], wake_thr=wake_thr,
                              settle_n=settle_n, wake_init=wake_init, **kw)
    if wake_thr is not None:
        res['gopen'] = res['awake']
    elif gate_thr is not None:
        res['gopen'] = (res['amp'] > gate_thr).astype(np.uint8)
    else:
        res['gopen'] = np.ones(len(res['amp']), np.uint8)
    tp, flg = res['tp'], res['flags']
    keepm = (tp >= 2 * fs) & (tp <= sc['T_end'] * fs)
    t = tp[keepm] / fs
    a = S.interp_c(sc['a_zp'], t * FS0 - 1)
    e = S.wrapd(np.degrees(np.angle(a)) - np.degrees(target_int))
    df = pd.DataFrame(dict(t=t, e=e, amp_zp=np.abs(a), amp_causal=res['amp'][flg[keepm] - 1]))
    if keep:
        return df, res['amp'], res
    return df, res['amp']


def protocol(sc, cfg, seed0, bursts, label, est, gate_thr=None, gated=False, **wk):
    """step 3 / step 5's passes: offset from the first half (seeds seed0 + i, or seed0 + 100 + i when gated), scored
    pass B (seed0 + 200 + i) on the second half"""
    split = sc['split']
    s1 = 100 if gated else 0
    A = [run_one_est(sc, cfg, T, T, gate_thr, seed0 + s1 + i, est, **wk) for i, T in enumerate(TG)]
    first = np.concatenate([df[df.t < split].e.values for df, _ in A])
    b1 = S.cmean(first)[0] if len(first) else 0.0
    st1 = S.stats(S.wrapd(first - b1))
    B = [run_one_est(sc, cfg, rp.wrap(T - math.radians(b1)), T, gate_thr, seed0 + 200 + i, est, keep=True, **wk)
         for i, T in enumerate(TG)]
    row, test = N5.score(sc, cfg['fs'], B, bursts, label)
    row.update(offset_first_half=b1, **{f'firsthalf_{k}': v for k, v in st1.items()})
    return row, test


def run_item(it):
    t0 = time.time()
    m5 = json.loads((N5.IOUT / f"{it['id']}_meta.json").read_text())
    r5 = pd.read_csv(N5.IOUT / f"{it['id']}_rows.csv")
    sc = N5.scenario_for(it)
    bursts = N5.truth_bursts(sc)
    assert len(bursts[0]) == m5['n_bursts']
    dev = 'sync250'
    m = m5[dev]
    hn, seed0 = m['handling'], int(m['seed0'])
    cfg = NL.prep(N3.cfg_for(sc, dev, 'cont', None, hn))
    fs = cfg['fs']
    lo, hi = 2 * fs, int(sc['split'] * fs)
    rows, tests, meta = [], [], dict(id=it['id'], kind=it['kind'], fc=sc['fc'], handling=hn, seed0=seed0, thr={}, check={})
    base = dict(item=it['id'], kind=it['kind'], dev=dev, fs=fs, handling=hn, seed0=seed0, fc=sc['fc'])
    for est in ESTS:
        _, amp_s, res_s = run_one_est(sc, cfg, TG[0], TG[0], np.inf, seed0 + 99, est, keep=True)
        assert len(res_s['tp']) == 0
        thr = float(np.percentile(amp_s[lo:hi], 75))
        meta['thr'][est] = thr
        meta.setdefault('sense_open_2nd', {})[est] = float(np.mean(amp_s[int(sc['split'] * fs):int(sc['T_end'] * fs)] > thr))
        for gname, gthr in (('none', None), ('own75', thr)):
            row, test = protocol(sc, cfg, seed0, bursts, f'{est}|{gname}', est, gate_thr=gthr, gated=gthr is not None)
            row.update(base, est=est, gate=gname, q=75.0 if gthr is not None else 100.0, thr=gthr if gthr is not None else np.nan)
            rows.append(row)
            tests.append(test)
        if est == 'nro':                               # must be step 5's rows (same kernel arithmetic, seeds, protocol)
            assert thr == float(m['thr']['nro']['75']), (thr, m['thr']['nro']['75'])
            for gname, curve, q in (('none', 'none', 100.0), ('own75', 'fixed/nro', 75.0)):
                a = [r for r in rows if r['est'] == 'nro' and r['gate'] == gname][0]
                b = r5[(r5.dev == dev) & (r5.curve == curve) & (r5.q == q)].iloc[0]
                meta['check'][f'nro|{gname}'] = {c: float(a[c] - b[c]) for c in ('all_acc45', 'pulses_per_s', 'offset_first_half',
                                                                                 'burst_coverage', 'open_frac', 'all_sd')}
        got = [r for r in rows if r['est'] == est]
        print(f"{it['id']} {est}: " + ', '.join(f"{r['gate']} {r['all_acc45']:.1f}% {r['pulses_per_s']:.1f}/s cov {100 * r['burst_coverage']:.0f}%"
                                               for r in got), flush=True)
    print(it['id'], 'nro minus step 5', meta['check'], flush=True)
    for q in WAKE_Q:
        wthr = float(m['thr']['rlp'][str(q)])
        for S_ in SETTLE:
            sn = int(round(S_ * fs / sc['fc']))
            for iname, iv in INIT.items():
                row, test = protocol(sc, cfg, seed0, bursts, f'wake|Q{q}|S{S_}|{iname}', 'nro', gated=True, wake_thr=wthr,
                                     settle_n=sn, wake_init=iv)
                row.update(base, est='nro', gate='wake', q=float(q), thr=wthr, settle_cycles=S_, settle_n=sn, init=iname)
                rows.append(row)
                tests.append(test)
        ref = r5[(r5.dev == dev) & (r5.curve == 'fixed/rlp') & (r5.q == q)].iloc[0]
        got = [r for r in rows if r['gate'] == 'wake' and r['q'] == q]
        print(f"{it['id']} wake Q{q} (always-on fixed/rlp {ref.all_acc45:.1f}% {ref.pulses_per_s:.1f}/s open {100 * ref.open_frac:.0f}%): "
              + ', '.join(f"S{r['settle_cycles']} {r['init']} {r['all_acc45']:.1f}% {r['pulses_per_s']:.1f}/s awake {100 * r['open_frac']:.0f}%"
                          for r in got), flush=True)
    Bt, edges = NL.block_boot(tests, sc['split'], sc['T_end'])
    pd.DataFrame(rows).to_csv(IOUT / f"{it['id']}_rows.csv", index=False)
    np.save(IOUT / f"{it['id']}_boot.npy", Bt.astype(np.float32))
    meta.update(n_blocks=len(edges) - 1, minutes=(time.time() - t0) / 60)
    (IOUT / f"{it['id']}_meta.json").write_text(json.dumps(meta, indent=1, default=float))
    print(f"{it['id']} done in {(time.time() - t0) / 60:.1f} min", flush=True)


def check():
    """(1) est 'nro' = fastloop exactly (pulses, phase, amplitude) on step-5 configurations at both rates;
    (2) each other estimator, open loop on a clean input, = the pilot's function on the same input"""
    import importlib.util
    spec = importlib.util.spec_from_file_location('pilot_est', NL.W.parent / 'pilot' / 'estimators.py')
    PE = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(PE)
    out = {}
    it = [i for i in N5.items() if i['id'] == 'sub-2IU8mi_L'][0]
    sc = N5.scenario_for(it)
    m5 = json.loads((N5.IOUT / f"{it['id']}_meta.json").read_text())
    for dev in ('sync250', 'ref4096'):
        mm = m5[dev]
        cfg = NL.prep(N3.cfg_for(sc, dev, 'cont', None, mm['handling']))
        for gthr in (None, float(mm['thr']['nro']['75'])):
            seed = int(mm['seed0']) + 200
            df_a, amp_a, ra = NL.run_one(sc, cfg, TG[2], TG[2], gthr, seed, 'fast', keep=True)
            df_b, amp_b, rb = run_one_est(sc, cfg, TG[2], TG[2], gthr, seed, 'nro', keep=True)
            out[f'nro_vs_fastloop|{dev}|gate {gthr is not None}'] = dict(
                same_pulses=bool(np.array_equal(ra['flags'], rb['flags']) and np.array_equal(ra['tp'], rb['tp'])),
                n_pulses=int(len(ra['flags'])), max_phase_diff=float(np.max(np.abs(ra['phase'] - rb['phase']))),
                max_amp_diff=float(np.max(np.abs(amp_a - amp_b))))
    # open loop: no artifact, no bridging, the device input itself
    fs = 250
    u = S.get_input(sc, 'percept_hp', fs)
    f0 = sc['fc']
    cfg0 = dict(fs=fs, bp='lo4', trigger='predict', fe='percept_hp', art='off', offset='flag', k=1, width_ms=0)
    for est, ref in (('zc', lambda x: PE.zero_crossing(x, fs, f0)), ('sogi', lambda x: PE.sogi_fll(x, fs, f0, 8.0 / f0, 0.0, 'tustin_pw')[0]),
                     ('ot', lambda x: PE.oscilltrack(x, fs, f0, 2 * np.pi * 8.0 / fs)[0]), ('echt', lambda x: PE.echt(x, fs, f0)[0])):
        _, _, r = run_one_est(sc, cfg0, TG[0], TG[0], None, 1, est, keep=True)
        p_ref = ref(u)
        ok = ~np.isnan(p_ref)
        ok[:2 * fs] = False
        d = np.angle(np.exp(1j * (r['phase'][ok] - p_ref[ok])))
        out[f'{est}_vs_pilot'] = dict(max_abs_rad=float(np.max(np.abs(d))), n=int(ok.sum()))
    print(json.dumps(out, indent=1))
    (OUT / 'step7_kernel_check.json').write_text(json.dumps(out, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'check':
        check()
        sys.exit(0)
    k, n = int(sys.argv[1]), int(sys.argv[2])
    todo = [it for it in N5.items() if not (IOUT / f"{it['id']}_rows.csv").exists() and (N5.IOUT / f"{it['id']}_meta.json").exists()]
    for j, it in enumerate(todo):
        if j % n != k:
            continue
        run_item(it)
    print('worker done', flush=True)
