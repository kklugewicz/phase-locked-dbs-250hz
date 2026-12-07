"""Next step 8: fixed point (question 3).

Three chains, each in the closed loop with the charge-balanced artifact exactly as next step 5 ran it (same items,
handling, seeds, protocol and scoring; step 5's item files give the handling and seeds):
  sync250     250 Hz, lo4 bandpass, NRO pair, predictive trigger, pulse on the flag sample (step 5's sync250)
  ref4096     4096 Hz, lo4 bandpass, NRO pair, nearest trigger (step 5's ref4096)
  elliot4096  ref4096 with Elliot's 10th-order bandpass (FilterWizard cheby10 at c = 1, else cheby1(5) 18c-24c Hz)
Word lengths (fastloop_fx): float (fastloop itself, the reference); w40 (40-bit check, must match float); w16, w12, w8
(coefficients and stored values both at W bits); c12, c8 (coefficients only; stored values in floating point); s12, s8
(stored values only). Float and w16 / w12 / w8 also run gated (step 3's causal gate, fixed/nro above the first-half P75 of
the chain's own sensing-only run). Fixed-point scales: from the first half of the float run with seed0 and the first
target (stimulation on), never from the second half.
Open loop (no simulation): the wc-bit bandpass's gain and phase change at the patient's beta peak fc and across
fc +- hb_dev, its largest pole radius, and the phase NRO's phase change on a sine at fc, for wc = 6..24 bits, at 250 and
4096 Hz for both bandpasses.
Usage: python -I next_step8.py <worker> <n workers> | python -I next_step8.py check <item id>
"""
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fastloop_fx as fx  # noqa: E402
import nextlib as NL  # noqa: E402
import next_step3 as N3  # noqa: E402
import next_step5 as N5  # noqa: E402
import replica as rp  # noqa: E402

S = NL.S
FS0 = S.FS0
OUT = NL.RES / 'next' / 'step8'
IOUT = OUT / 'items'
IOUT.mkdir(parents=True, exist_ok=True)
TG = N5.TG
CHAINS = {'sync250': ('sync250', 'lo4'), 'ref4096': ('ref4096', 'lo4'), 'elliot4096': ('ref4096', 'cheby10')}
MODES = {'w40': (40, 40, False), 'w16': (16, 16, True), 'w14': (14, 14, True), 'w12': (12, 12, True), 'w8': (8, 8, True),
         'c12': (12, None, False), 'c8': (8, None, False), 's12': (None, 12, False), 's8': (None, 8, False)}
WC_OPEN = list(range(6, 25))
WS_FREEZE = [8, 10, 12, 14, 16]


def cfg_chain(sc, chain, hn):
    dev, bp = CHAINS[chain]
    cfg = NL.prep(N3.cfg_for(sc, dev, 'cont', None, hn))
    cfg.update(bp=bp, label=chain)
    assert cfg.get('offset', 'flag') == 'flag' and cfg.get('k', 1) == 1
    return cfg


def run_one_fx(sc, cfg, target_aim, target_int, gate_thr, seed, mx, wc, ws, keep=False, ws_part='all'):
    """nextlib.run_one with fastloop_fx (same input, generator draws, Kalman, trigger and per-pulse scoring)"""
    fs = cfg['fs']
    rng = np.random.default_rng(seed)
    bank = cfg['_bank']
    gen = rp.ContGenerator(bank, bank.ncols, rng, bank.maxlen)
    width = math.floor(cfg['width_ms'] * 1e-3 * fs)
    kw = dict(trigger=cfg['trigger'], f0=22.0 * sc['c'], nu_f=22.0 * sc['c'], gen=gen, gen_mode='cont', every_k=1,
              gate_thr=gate_thr, alpha_scale=sc['c'])
    if cfg.get('blank_ref', 'flag') == 'pulse':
        kw.update(blank_ref='pulse', width_f=round(cfg['width_ms'] * fs / 1000.0, 9) - 1e-9)
    if cfg.get('sub') == 'mean':
        kw.update(sub=cfg['_bank'].mean)
    res = fx.run_closed_loop(S.get_input(sc, cfg['fe'], fs), fs, S.bandpass_factory(cfg['bp'], fs, sc), S.kal_A(fs, sc['c']),
                             width, target_aim, mx, wc=wc, ws=ws, ws_part=ws_part, **kw)
    res['gopen'] = (res['amp'] > gate_thr).astype(np.uint8) if gate_thr is not None else np.ones(len(res['amp']), np.uint8)
    tp, flg = res['tp'], res['flags']
    keepm = (tp >= 2 * fs) & (tp <= sc['T_end'] * fs)
    t = tp[keepm] / fs
    a = S.interp_c(sc['a_zp'], t * FS0 - 1)
    e = S.wrapd(np.degrees(np.angle(a)) - np.degrees(target_int))
    df = pd.DataFrame(dict(t=t, e=e, amp_zp=np.abs(a), amp_causal=res['amp'][flg[keepm] - 1]))
    if keep:
        return df, res['amp'], res
    return df, res['amp']


def protocol(sc, cfg, seed0, bursts, label, mx, wc, ws, gate_thr=None):
    """step 3 / step 5's passes (offset from the first half, scored pass B on the second half)"""
    split = sc['split']
    s1 = 100 if gate_thr is not None else 0
    A = [run_one_fx(sc, cfg, T, T, gate_thr, seed0 + s1 + i, mx, wc, ws) for i, T in enumerate(TG)]
    first = np.concatenate([df[df.t < split].e.values for df, _ in A])
    b1 = S.cmean(first)[0] if len(first) else 0.0
    st1 = S.stats(S.wrapd(first - b1))
    B = [run_one_fx(sc, cfg, rp.wrap(T - math.radians(b1)), T, gate_thr, seed0 + 200 + i, mx, wc, ws, keep=True)
         for i, T in enumerate(TG)]
    row, test = N5.score(sc, cfg['fs'], B, bursts, label)
    row.update(offset_first_half=b1, sat_per_s=float(np.mean([r['sat_per_s'] for _, _, r in B])),
               **{f'firsthalf_{k}': v for k, v in st1.items()})
    return row, test


def open_loop(sc):
    """coefficient rounding alone, no simulation"""
    rows = []
    fc, hb = sc['fc'], sc['hb_dev']
    fband = np.linspace(fc - hb, fc + hb, 41)
    for fs in (250, FS0):
        for bpn in ('lo4', 'cheby10'):
            bp = S.bandpass_factory(bpn, fs, sc)()
            H0, r0 = fx.bp_response(bp, None, fs, np.r_[fc, fband])
            for wc in WC_OPEN + [None]:
                H, r = fx.bp_response(bp, wc, fs, np.r_[fc, fband])
                ratio = H / H0
                rows.append(dict(fs=fs, block=bpn, wc=wc if wc is not None else 0, rmax=r, rmax_float=r0,
                                 stable=bool(r < 1.0), dphase_fc_deg=float(np.degrees(np.angle(ratio[0]))),
                                 dgain_fc_db=float(20 * np.log10(np.abs(ratio[0]))),
                                 dphase_band_max_deg=float(np.max(np.abs(np.degrees(np.angle(ratio[1:]))))),
                                 dgain_band_max_db=float(np.max(np.abs(20 * np.log10(np.abs(ratio[1:])))))))
        for wc in WC_OPEN:
            dp, dg = fx.nro_sine_error(fs, 22.0 * sc['c'], sc['c'], wc, fc)
            rows.append(dict(fs=fs, block='nro', wc=wc, dphase_fc_deg=dp, dgain_fc_db=dg))
    return rows


def run_item(it, only_check=False):
    t0 = time.time()
    m5 = json.loads((N5.IOUT / f"{it['id']}_meta.json").read_text())
    r5 = pd.read_csv(N5.IOUT / f"{it['id']}_rows.csv", float_precision='round_trip')
    sc = N5.scenario_for(it)
    bursts = N5.truth_bursts(sc)
    assert len(bursts[0]) == m5['n_bursts']
    split = sc['split']
    meta = dict(id=it['id'], kind=it['kind'], fc=sc['fc'], c=sc['c'], split=split, T_end=sc['T_end'], chains={})
    rows, tests, frz = [], [], []
    for chain, (dev, bpn) in CHAINS.items():
        m = m5[dev]
        hn, seed0 = m['handling'], int(m['seed0'])
        cfg = cfg_chain(sc, chain, hn)
        fs = cfg['fs']
        lo, hi = 2 * fs, int(split * fs)
        base = dict(item=it['id'], kind=it['kind'], chain=chain, dev=dev, bp=bpn, fs=fs, handling=hn, seed0=seed0, fc=sc['fc'])
        cm = dict(handling=hn, seed0=seed0, thr={}, check={})
        # floating point: the reference (fastloop, step 5's code path)
        _, amp_s, res_s = NL.run_one(sc, cfg, TG[0], TG[0], np.inf, seed0 + 99, 'fast', keep=True)
        assert len(res_s['tp']) == 0
        thr = float(np.percentile(amp_s[lo:hi], 75))
        cm['thr']['float'] = thr
        _, _, res0 = NL.run_one(sc, cfg, TG[0], TG[0], None, seed0, 'fast', keep=True)
        mx = fx.maxima_from_run(res0['kal'], fs, S.bandpass_factory(bpn, fs, sc)(), 22.0 * sc['c'], sc['c'], lo, hi)
        assert np.all(np.isfinite(mx)) and mx[0] > 0 and mx[-5] > 0
        cm['maxima'] = mx.tolist()
        # the counted float form reproduces the float loop's own run (same draws): phase and pulse times
        chk = run_one_fx(sc, cfg, TG[0], TG[0], None, seed0, mx, None, None, keep=True)[2]
        n_ = min(len(chk['tp']), len(res0['tp']))
        cm['check']['counted_float_same_pulses'] = bool(len(chk['tp']) == len(res0['tp']) and np.array_equal(chk['tp'], res0['tp']))
        cm['check']['counted_float_max_phase_diff'] = float(np.max(np.abs(np.angle(np.exp(1j * (chk["phase"] - res0["phase"]))))))
        cm['check']['counted_float_pulses'] = [len(chk['tp']), len(res0['tp']), n_]
        del res0, chk, res_s
        if only_check:
            meta['chains'][chain] = cm
            print(chain, json.dumps(cm['check']), flush=True)
            continue
        row, test = N5.ungated(sc, cfg, seed0, bursts)
        row.update(base, mode='float', wc=0, ws=0, gate='none', thr=np.nan, sat_per_s=0.0)
        rows.append(row)
        tests.append(test)
        row, test = N5.gated(sc, cfg, seed0, bursts, 'fixed/nro', spec=N5.spec_for('fixed/nro', 75, {'nro': {75: thr}}))
        row.update(base, mode='float', wc=0, ws=0, gate='q75', thr=thr, sat_per_s=0.0)
        rows.append(row)
        tests.append(test)
        if chain in ('sync250', 'ref4096'):                           # must equal step 5 (same code, seeds and draws)
            assert thr == float(m['thr']['nro']['75']), (thr, m['thr']['nro']['75'])
            for g, (curve, q) in (('none', ('none', 100.0)), ('q75', ('fixed/nro', 75.0))):
                a = [r for r in rows if r['chain'] == chain and r['mode'] == 'float' and r['gate'] == g][0]
                b = r5[(r5.dev == dev) & (r5.curve == curve) & (r5.q == q)].iloc[0]
                cm['check'][f'float_{g}_minus_step5'] = {k: float(a[k] - b[k]) for k in ('all_acc45', 'pulses_per_s', 'offset_first_half',
                                                                                          'burst_coverage')}
        for mode, (wc, ws, gtoo) in MODES.items():
            row, test = protocol(sc, cfg, seed0, bursts, f'{chain}|{mode}|none', mx, wc, ws)
            row.update(base, mode=mode, wc=wc or 0, ws=ws or 0, gate='none', thr=np.nan)
            rows.append(row)
            tests.append(test)
            if gtoo and row['pulses_per_s'] == 0:                    # the chain froze: no pulses, nothing to gate
                cm.setdefault('gated_skipped_frozen', []).append(mode)
            elif gtoo:
                _, amp_q, res_q = run_one_fx(sc, cfg, TG[0], TG[0], np.inf, seed0 + 99, mx, wc, ws, keep=True)
                assert len(res_q['tp']) == 0
                tq = float(np.percentile(amp_q[lo:hi], 75))
                cm['thr'][mode] = tq
                row, test = protocol(sc, cfg, seed0, bursts, f'{chain}|{mode}|q75', mx, wc, ws, gate_thr=tq)
                row.update(base, mode=mode, wc=wc or 0, ws=ws or 0, gate='q75', thr=tq)
                rows.append(row)
                tests.append(test)
        # does the chain keep moving? one run (seed0, first target, no gate) per state word length, rounding the
        # bandpass's stored values only, the NRO's only, or both; share of first-half samples whose phase did not change
        for ws_ in WS_FREEZE:
            for part in ('bp', 'nro', 'all'):
                r = run_one_fx(sc, cfg, TG[0], TG[0], None, seed0, mx, None, ws_, keep=True, ws_part=part)[2]
                ph = r['phase'][lo:hi]
                dph = np.abs(np.angle(np.exp(1j * np.diff(ph))))
                frz.append(dict(item=it['id'], chain=chain, ws=ws_, part=part, frozen_share=float(np.mean(dph < 1e-9)),
                                pulses_per_s=len(r['tp']) / (sc['T_end'] - 2.0), sat_per_s=r['sat_per_s']))
        f0 = [r for r in rows if r['chain'] == chain and r['mode'] == 'float' and r['gate'] == 'none'][0]
        w40 = [r for r in rows if r['chain'] == chain and r['mode'] == 'w40'][0]
        cm['check']['w40_minus_float'] = {k: float(w40[k] - f0[k]) for k in ('all_acc45', 'pulses_per_s', 'offset_first_half')}
        got = [r for r in rows if r['chain'] == chain]
        print(f"{it['id']} {chain}: " + ', '.join(f"{r['mode']}/{r['gate']} {r['all_acc45']:.1f}% {r['pulses_per_s']:.1f}/s"
                                                   f" sat {r['sat_per_s']:.2g}/s" for r in got), flush=True)
        print(it['id'], chain, 'check', json.dumps(cm['check']), flush=True)
        meta['chains'][chain] = cm
    if only_check:
        return meta
    for row, test in zip(rows, tests):
        # S.stats scores fewer than 5 pooled pulses as NaN (a chain that nearly froze); otherwise the row must equal its pulses
        if len(test) < 5:
            assert np.isnan(row['all_acc45']), (it['id'], row['chain'], row['mode'], row['gate'], len(test))
        else:
            assert abs(100.0 * np.mean(np.abs(test.e.values) < 45.0) - row['all_acc45']) < 1e-9
    Bt, edges = NL.block_boot(tests, split, sc['T_end'])
    assert len(edges) - 1 == m5['n_blocks']
    ol = pd.DataFrame(open_loop(sc))
    ol.insert(0, 'item', it['id'])
    ol.to_csv(IOUT / f"{it['id']}_openloop.csv", index=False)
    pd.DataFrame(frz).to_csv(IOUT / f"{it['id']}_freeze.csv", index=False)
    pd.DataFrame(rows).to_csv(IOUT / f"{it['id']}_rows.csv", index=False)
    np.save(IOUT / f"{it['id']}_boot.npy", Bt.astype(np.float32))
    meta.update(n_blocks=len(edges) - 1, minutes=(time.time() - t0) / 60)
    (IOUT / f"{it['id']}_meta.json").write_text(json.dumps(meta, indent=1, default=float))
    print(f"{it['id']} done in {(time.time() - t0) / 60:.1f} min", flush=True)
    return meta


if __name__ == '__main__':
    if sys.argv[1] == 'check':
        it = [i for i in N5.items() if i['id'] == sys.argv[2]][0]
        out = run_item(it, only_check=True)
        (OUT / f"step8_kernel_check_{it['id']}.json").write_text(json.dumps(out, indent=1, default=float))
        sys.exit(0)
    if sys.argv[1] == 'one':
        run_item([i for i in N5.items() if i['id'] == sys.argv[2]][0])
        sys.exit(0)
    k, n = int(sys.argv[1]), int(sys.argv[2])
    todo = [it for it in N5.items() if not (IOUT / f"{it['id']}_rows.csv").exists() and (N5.IOUT / f"{it['id']}_meta.json").exists()]
    for j, it in enumerate(todo):
        if j % n != k:
            continue
        run_item(it)
    print('worker done', flush=True)
