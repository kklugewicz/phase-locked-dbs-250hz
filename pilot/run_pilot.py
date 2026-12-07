"""Feasibility pilot: phase-locked triggering on real STN LFP at 2000 Hz vs implant-like 250 Hz.
Data: OpenNeuro ds004998 (Rassoulou et al. 2024), sub-6m9kB5, rest, MedOff, bipolar STN channels.
"""
import sys, json, math
import numpy as np
import scipy.signal as sg
sys.path.insert(0, '/tmp/claude-0/-home-user/1a5eae22-5f36-5131-8cfb-8d7330a628f1/scratchpad/pilot')
from estimators import wrap, cheby_prefilter, nro, oscilltrack, sogi_fll, echt, zero_crossing

FS = 2000.0
DEC = 8
FSL = FS / DEC
TARGETS = np.radians([0, 90, 180, -90])
rng = np.random.default_rng(0)


def circ(e):
    e = np.asarray(e)
    e = e[~np.isnan(e)]
    if len(e) < 5:
        return dict(n=len(e), bias=np.nan, sd=np.nan, w45=np.nan, w90=np.nan)
    z = np.mean(np.exp(1j * e))
    return dict(n=int(len(e)), bias=float(np.degrees(np.angle(z))),
                sd=float(np.degrees(np.sqrt(-2 * np.log(abs(z))))),
                w45=float(np.mean(np.abs(e) <= np.pi / 4) * 100),
                w90=float(np.mean(np.abs(e) <= np.pi / 2) * 100))


def ground_truth(x, f0, half_bw=3.0):
    h = sg.firwin(int(FS) + 1, [f0 - half_bw, f0 + half_bw], pass_zero=False, fs=FS)
    y = sg.fftconvolve(x, h, mode='same')  # odd symmetric FIR, centred -> zero phase
    a = sg.hilbert(y)
    ph = np.angle(a)
    amp = np.abs(a)
    inst_f = np.gradient(np.unwrap(ph)) * FS / (2 * np.pi)
    inst_f = sg.fftconvolve(inst_f, np.ones(41) / 41, mode='same')  # 20 ms smoothing
    return ph, amp, inst_f


def implant_frontend(x):
    """Percept-like analog chain (Thenaisie 2021): two 1 Hz high-pass and two 100 Hz low-pass
    filters (assumed first order), then sampling at 250 Hz."""
    bh, ah = sg.butter(1, 1.0, 'highpass', fs=FS)
    bl, al = sg.butter(1, 100.0, 'lowpass', fs=FS)
    y = sg.lfilter(bh, ah, sg.lfilter(bh, ah, x))
    y = sg.lfilter(bl, al, sg.lfilter(bl, al, y))
    return y[::DEC]


def frontend_phase(f):
    w = 2 * np.pi * f
    hp = 2 * np.arctan2(1.0, f / 1.0)       # lead of two 1st-order HP at 1 Hz
    lp = -2 * np.arctan2(f, 100.0)          # lag of two 1st-order LP at 100 Hz
    return hp + lp


def triggers_snapped(ph, target, fest, fs, refr=0.8):
    d = wrap(ph - target)
    prev, cur = d[:-1], d[1:]
    ok = (prev < 0) & (cur >= 0) & ((cur - prev) < np.pi) & ~np.isnan(prev) & ~np.isnan(cur)
    idx = np.nonzero(ok)[0] + 1
    keep, last = [], -1e18
    for i in idx:
        T = fs / fest[i]
        if i - last >= refr * T:
            keep.append(i)
            last = i
    return np.array(keep, dtype=int)


def triggers_scheduled(ph, target, fest, fs, refr=0.8):
    """Causal sub-sample scheduling: at sample i, predict phase at i+1 with the estimator's
    frequency; if the target is crossed in between, fire at the interpolated time."""
    d = wrap(ph - target)
    step = 2 * np.pi * fest / fs
    pred = d + step
    ok = (d < 0) & (pred >= 0) & (np.abs(d) < np.pi / 2) & ~np.isnan(d)
    idx = np.nonzero(ok)[0]
    times, last = [], -1e18
    for i in idx:
        t = (i + (-d[i]) / step[i]) / fs
        if (t * fs) - last >= refr * fs / fest[i]:
            times.append(t)
            last = t * fs
    return np.array(times)


def evaluate(ph_lo, fest_lo, true_ph, true_amp, gate_thr, fs_est, comp=0.0):
    """Return trigger-phase errors pooled over the 4 targets, for snapped and scheduled triggers.
    ph_lo is at rate fs_est; truth is at FS."""
    ratio = int(round(FS / fs_est))
    out = {}
    for mode in ('snap', 'sched'):
        errs, errs_g = [], []
        for tg in TARGETS:
            if mode == 'snap':
                idx = triggers_snapped(wrap(ph_lo + comp), tg, fest_lo, fs_est)
                hi = idx * ratio
            else:
                tt = triggers_scheduled(wrap(ph_lo + comp), tg, fest_lo, fs_est)
                hi = np.round(tt * FS).astype(int)
            hi = hi[(hi > int(10 * FS)) & (hi < len(true_ph) - int(5 * FS))]
            e = wrap(true_ph[hi] - tg)
            errs.append(e)
            errs_g.append(e[true_amp[hi] > gate_thr])
        out[mode] = circ(np.concatenate(errs))
        out[mode + '_gated'] = circ(np.concatenate(errs_g))
        out[mode + '_gated']['mean_abs_bias_per_target'] = float(np.mean([abs(circ(e)['bias']) for e in errs_g]))
    return out


def continuous_err(ph_lo, true_ph, true_amp, gate_thr, fs_est, comp=0.0):
    ratio = int(round(FS / fs_est))
    n = len(ph_lo)
    idx = np.arange(n)
    hi = idx * ratio
    m = (hi > int(10 * FS)) & (hi < len(true_ph) - int(5 * FS))
    hi, idx = hi[m], idx[m]
    g = true_amp[hi] > gate_thr
    return circ(wrap(ph_lo[idx][g] + comp - true_ph[hi][g]))


def run(name, x, f0, B=8.0):
    res = {'channel': name, 'f0': f0, 'B_resonator_Hz': B}
    x = x - x.mean()
    tph, tamp, tif = ground_truth(x, f0)
    thr = np.percentile(tamp[int(10 * FS):-int(5 * FS)], 75)
    res['gate_uV'] = float(thr)
    # instantaneous-frequency spread during bursts
    burst = tamp > thr
    res['IF_sd_in_bursts_Hz'] = float(np.std(tif[burst]))

    # inputs: (a) clean 2 kHz (1 Hz causal HP only), (b) clean 250 Hz (zero-phase decimation),
    # (c) implant-like 250 Hz (Percept-style analog chain)
    bh, ah = sg.butter(1, 1.0, 'highpass', fs=FS)
    x_hi = sg.lfilter(bh, ah, x)
    x_lo_clean = sg.decimate(x, DEC, ftype='fir', zero_phase=True)
    x_lo_clean = sg.lfilter(*sg.butter(1, 1.0, 'highpass', fs=FSL), x_lo_clean)
    x_lo_imp = implant_frontend(x)
    comp_imp = -frontend_phase(f0)  # static calibration of the analog chain lag at f0
    res['frontend_lag_deg_at_f0'] = float(np.degrees(-frontend_phase(f0)))

    k = B / f0
    est = {}

    def add(label, fn):
        est[label] = fn

    for tag, xx, fs_ in (('2000Hz', x_hi, FS), ('250Hz', x_lo_clean, FSL), ('250Hz-implant', x_lo_imp, FSL)):
        fconst = np.full(len(xx), f0)
        y, _ = cheby_prefilter(xx, fs_, f0)
        p, _ = nro(y, fs_, f0)
        est[(tag, 'Cheby+NRO (Guo)')] = (p, fconst)
        p, _ = oscilltrack(xx, fs_, f0, 2 * np.pi * B / fs_)
        est[(tag, 'OscillTrack')] = (p, fconst)
        p, _ = echt(xx, fs_, f0)
        est[(tag, 'ecHT')] = (p, fconst)
        p = zero_crossing(xx, fs_, f0)
        est[(tag, 'Zero-crossing')] = (p, fconst)
        p, fr, _ = sogi_fll(xx, fs_, f0, k, 0.0, 'tustin_pw')
        est[(tag, 'SOGI fixed')] = (p, fconst)
        # FLL: freeze adaptation when amplitude is below the median of the SOGI amplitude
        _, _, a0 = sogi_fll(xx, fs_, f0, k, 0.0, 'tustin_pw')
        floor = float(np.median(a0))
        for gam in (20.0, 60.0):
            p, fr, _ = sogi_fll(xx, fs_, f0, k, gam, 'tustin_pw', amp_floor=floor)
            est[(tag, f'SOGI-FLL g={gam:g}')] = (p, fr)
        if fs_ == FSL:
            p, fr, _ = sogi_fll(xx, fs_, f0, k, 60.0, 'euler', amp_floor=floor)
            est[(tag, 'SOGI-FLL g=60 Euler')] = (p, fr)

    table = {}
    for (tag, lab), (p, fr) in est.items():
        fs_ = FS if tag == '2000Hz' else FSL
        comp = comp_imp if tag == '250Hz-implant' else 0.0
        r = evaluate(p, fr, tph, tamp, thr, fs_, comp=0.0)
        r_c = evaluate(p, fr, tph, tamp, thr, fs_, comp=comp) if comp else None
        cont = continuous_err(p, tph, tamp, thr, fs_, comp=comp)
        table[f'{tag} | {lab}'] = dict(snap_gated=r['snap_gated'], sched_gated=r['sched_gated'],
                                       snap_all=r['snap'], cont_gated=cont,
                                       snap_gated_calibrated=(r_c['snap_gated'] if r_c else None),
                                       sched_gated_calibrated=(r_c['sched_gated'] if r_c else None))
    res['table'] = table

    # frequency-mismatch analysis on clean 250 Hz continuous estimates during bursts
    mm = {}
    hi_idx = np.arange(len(x_lo_clean)) * DEC
    m = (hi_idx > int(10 * FS)) & (hi_idx < len(tph) - int(5 * FS))
    hi_idx = hi_idx[m]
    g = tamp[hi_idx] > thr
    delta = tif[hi_idx][g] - f0
    for lab in ('Cheby+NRO (Guo)', 'OscillTrack', 'SOGI fixed', 'SOGI-FLL g=60', 'ecHT', 'Zero-crossing'):
        p, _ = est[('250Hz', lab)]
        e = wrap(p[np.nonzero(m)[0]][g] - tph[hi_idx][g])
        bins = np.arange(-4, 4.01, 1.0)
        rows = []
        for lo_, hi_ in zip(bins[:-1], bins[1:]):
            sel = (delta >= lo_) & (delta < hi_)
            if sel.sum() > 200:
                c = circ(e[sel])
                rows.append([float((lo_ + hi_) / 2), c['bias'], c['sd'], int(sel.sum())])
        mm[lab] = rows
    res['mismatch_250Hz_clean'] = mm
    res['delta_quantiles_Hz'] = [float(q) for q in np.percentile(delta, [5, 25, 50, 75, 95])]
    np.savez('/tmp/claude-0/-home-user/1a5eae22-5f36-5131-8cfb-8d7330a628f1/scratchpad/pilot/mm_%s.npz' % name,
             delta=delta, **{lab.replace(' ', '_'): wrap(est[('250Hz', lab)][0][np.nonzero(m)[0]][g] - tph[hi_idx][g])
                             for lab in ('Cheby+NRO (Guo)', 'OscillTrack', 'SOGI fixed', 'SOGI-FLL g=60', 'ecHT', 'Zero-crossing')})
    return res


if __name__ == '__main__':
    z = np.load('/tmp/claude-0/-home-user/1a5eae22-5f36-5131-8cfb-8d7330a628f1/scratchpad/pilot/bipolar.npz')
    out = []
    for name, f0 in (('R1-2', 16.0), ('L2-3', 15.5)):
        out.append(run(name, z[name].astype(float), f0))
    with open('/tmp/claude-0/-home-user/1a5eae22-5f36-5131-8cfb-8d7330a628f1/scratchpad/pilot/results.json', 'w') as fh:
        json.dump(out, fh, indent=1)
    for r in out:
        print('==', r['channel'], 'f0', r['f0'], 'gate', round(r['gate_uV'], 2), 'uV',
              'IF sd in bursts', round(r['IF_sd_in_bursts_Hz'], 2), 'Hz',
              'frontend lag', round(r['frontend_lag_deg_at_f0'], 1), 'deg', 'delta q', np.round(r['delta_quantiles_Hz'], 2))
        print(f"{'estimator':42s} {'snap bias':>9s} {'snap sd':>8s} {'sched bias':>10s} {'sched sd':>8s} {'cont sd':>8s} {'w45%':>6s} {'n':>6s}  calib(snap bias/sd)")
        for k_, v in r['table'].items():
            sg_, sc, ct = v['snap_gated'], v['sched_gated'], v['cont_gated']
            cal = v['snap_gated_calibrated']
            cs = f"{cal['bias']:7.1f}/{cal['sd']:5.1f}" if cal else ''
            print(f"{k_:42s} {sg_['bias']:9.1f} {sg_['sd']:8.1f} {sc['bias']:10.1f} {sc['sd']:8.1f} {ct['sd']:8.1f} {sg_['w45']:6.1f} {sg_['n']:6d}  {cs}")
        print('mismatch (250 Hz clean), [delta_Hz, bias, sd, n]:')
        for lab, rows in r['mismatch_250Hz_clean'].items():
            print('  ', lab, [[round(a, 1), round(b, 1), round(c, 1), d] for a, b, c, d in rows])
