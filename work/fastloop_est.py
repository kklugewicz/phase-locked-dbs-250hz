"""Next step 7: fastloop's closed loop with the phase estimator swapped, and an envelope gate that wakes it.

The artifact generator, template subtraction, Kalman bridge, trigger, every-k and gate code are fastloop._kernel's,
line for line; only the block between the Kalman output and the trigger changes:
  est 0 'nro'   : the bandpass (lo4) then the NRO phase and amplitude oscillators (fastloop exactly)
  est 1 'zc'    : the pilot's zero_crossing: 2nd-order Butterworth bandpass f0 +- 5 Hz (DF2T, as sosfilt), rising zero
                  crossings interpolated, phase = -pi/2 + 2 pi (t - t_zc) / mean of the last 3 periods (limits 12-34 Hz);
                  amplitude for the gate: |bandpass| through the 5 Hz low-pass x pi/2 (step 5's 'rlp')
  est 2 'sogi'  : the pilot's sogi_fll with the FLL off ('SOGI fixed'): trapezoidal, pre-warped at f0, k = B / f0,
                  phase atan2(qv', v'), amplitude hypot
  est 3 'ot'    : the pilot's oscilltrack: fixed-frequency sin/cos references, LMS gain gamma = 2 pi B / fs, a-priori
                  phase atan2(im, re), amplitude hypot
  est 4 'echt'  : the pilot's echt (256 ms window, FFT -> analytic spectrum x causal 2nd-order Butterworth f0 +- 25%
                  -> IFFT -> last sample) written as the equivalent complex FIR h = ifft(G) on the last N samples
The pilot's estimators take the front-end signal without a prefilter (except zero-crossing's own bandpass); here
they take the Kalman output (artifact subtracted and bridged), exactly where the bandpass sits for the NRO.
Wake gate (est 0 only): the bandpass always runs, and its 'rlp' envelope (step 5) wakes the NRO pair while it is
above wake_thr; asleep, the oscillators and the trigger do not run (state kept, as an MCU's RAM keeps it), and no
pulse goes out; after each wake no pulse goes out for settle_n samples. wake_init 1 restarts the phase NRO on its
forced response to the bandpass output (x = y / (om0^2 - nu^2), xd from the last difference) instead of the kept state.
"""
import math

import numba as nb
import numpy as np
import scipy.signal as sg

import fastloop as fl
import replica as rp

EST = {'nro': 0, 'zc': 1, 'sogi': 2, 'ot': 3, 'echt': 4}
_nro = fl._nro
_wrap = fl._wrap


@nb.njit(cache=True)
def _kernel(clean, bpk, bpA2, bpA3, bpS, sos, bpg,
            ka1, ka2, blank_ref, kwidth, kW, sE, sT, RIn,
            phc, amc, nu, factor,
            trig, T, f0, fs, lock_n,
            gmode, tmpl, tcols, bank, bank_r, bank_L, bank_maxlen,
            off_mode, udraw, cdraw,
            every_k, use_gate, gate_thr,
            sub_mode, subt,
            est, zc_sos, zc_pmin, zc_pmax, zc_nper, zc_tdef, lp_sos, sg_c, ot_g, ot_dth, eh_r, eh_i,
            wake_on, wake_thr, settle_n, wake_init, om0sq_m_nu2):
    N = clean.shape[0]
    if bpk == 0:
        nsec = bpA2.shape[0]
    else:
        nsec = sos.shape[0]
    d1 = np.zeros(nsec)
    d2 = np.zeros(nsec)
    ktime = 0.0
    kstart = 0.0
    kfixed = 0.0
    X1 = 0.0
    X2 = 0.0
    p11 = 0.0
    p12 = 0.0
    p21 = 0.0
    p22 = 0.0
    px = 0.0
    pxd = 0.0
    pu1 = 0.0
    pu2 = 0.0
    ax = 0.0
    axd = 0.0
    au1 = 0.0
    au2 = 0.0
    have_last = False
    last = 0.0
    lock = 0
    two_pi = 2 * math.pi
    half_pi = math.pi / 2
    L = tmpl.shape[0]
    ntc = tcols.shape[0]
    cur_col = -1
    es_col = -1
    gidx = 1
    gk = 0
    cap = N // 2 + 8
    act_tp = np.empty(cap)
    act_col = np.empty(cap, np.int64)
    na = 0
    nadd = 0
    nud = 0
    flags = np.empty(cap, np.int64)
    tps = np.empty(cap)
    npl = 0
    r_phase = np.empty(N)
    r_amp = np.empty(N)
    r_awake = np.zeros(N, np.uint8)
    r_wenv = np.zeros(N)
    # estimator states
    zd1 = np.zeros(2)
    zd2 = np.zeros(2)
    zprev = 0.0
    zc_last = -1.0
    zc_have = False
    pers = np.zeros(8)
    npers = 0
    zr0 = 0.0
    zr1 = 0.0
    wr0 = 0.0
    wr1 = 0.0
    sx1 = 0.0
    sx2 = 0.0
    svprev = 0.0
    ota = 0.0
    otb = 0.0
    NE = eh_r.shape[0]
    ebuf = np.zeros(NE)
    epos = 0
    yprev = 0.0
    yprev2 = 0.0
    awake = not wake_on
    since_wake = 0
    phase = 0.0
    amp = 0.0
    ready = est != 1
    out_prev = 0
    pending_tp = 0.0
    count = 0
    for n in range(N):
        stim = out_prev
        if stim == 1:
            flags[npl] = n
            tps[npl] = pending_tp
            npl += 1
            if gmode == 2:
                act_tp[na] = pending_tp
                act_col[na] = cdraw[nadd]
                na += 1
                nadd += 1
        a = 0.0
        sv = 0.0
        if gmode == 1:
            stim_col = cur_col
            if stim == 1:
                es_col = tcols[gk % ntc]
                gk += 1
                gidx = 1
            if gidx < L:
                if stim_col >= 0:
                    point = tmpl[gidx - 1, stim_col]
                else:
                    point = 0.0
                gidx += 1
            else:
                point = 0.0
            cur_col = es_col
            a = point
        elif gmode == 2:
            v = 0.0
            s_ = 0.0
            j = 0
            for i in range(na):
                e = n - act_tp[i]
                if e < 0:
                    act_tp[j] = act_tp[i]
                    act_col[j] = act_col[i]
                    j += 1
                    continue
                if e < bank_maxlen:
                    pos = e * bank_r
                    ii = int(pos)
                    if ii + 1 >= bank_L:
                        v += 0.0
                    else:
                        c = act_col[i]
                        v += bank[ii, c] + (pos - ii) * (bank[ii + 1, c] - bank[ii, c])
                        if sub_mode == 1:
                            s_ += subt[ii] + (pos - ii) * (subt[ii + 1] - subt[ii])
                    act_tp[j] = act_tp[i]
                    act_col[j] = act_col[i]
                    j += 1
            na = j
            a = v
            sv = s_
        cur = clean[n] + a
        if sub_mode == 1:
            cur = cur - sv
        if stim == 1:
            if blank_ref == 0:
                kstart = ktime
                kfixed = ktime + kwidth
            else:
                kstart = pending_tp
                kfixed = pending_tp + kW
        if ktime > kstart and ktime < kfixed:
            Q0 = sE
            Q1 = sT
            R = RIn
        else:
            Q0 = sE
            Q1 = sE
            R = 0.0
        xt1 = ka1 * X1 + ka2 * X2
        xt2 = X1
        ap11 = ka1 * p11 + ka2 * p21
        ap12 = ka1 * p12 + ka2 * p22
        ap21 = p11
        ap22 = p12
        P11 = ap11 * ka1 + ap12 * ka2 + Q0
        P12 = ap11
        P21 = ap21 * ka1 + ap22 * ka2
        P22 = ap21 + Q1
        S = P11 + R
        if S != 0:
            inv = 1.0 / S
        else:
            inv = 0.0
        k1 = P11 * inv
        k2 = P21 * inv
        eps = cur - xt1
        xh1 = xt1 + k1 * eps
        xh2 = xt2 + k2 * eps
        X1 = xh1
        X2 = xh2
        p11 = P11 - k1 * P11
        p12 = P12 - k1 * P12
        p21 = P21 - k2 * P11
        p22 = P22 - k2 * P12
        ktime += 1.0
        kout = xh1
        # ---------------------------------------------------------- estimator block
        y = 0.0
        if est == 0:
            x = kout
            if bpk == 0:
                for k in range(nsec):
                    w = (bpS[k] * x - bpA2[k] * d1[k]) - bpA3[k] * d2[k]
                    yv = w - d2[k]
                    d2[k] = d1[k]
                    d1[k] = w
                    x = yv
                y = x * 1.0
            else:
                x = bpg * x
                for k in range(nsec):
                    yk = sos[k, 0] * x + d1[k]
                    d1[k] = sos[k, 1] * x - sos[k, 4] * yk + d2[k]
                    d2[k] = sos[k, 2] * x - sos[k, 5] * yk
                    x = yk
                y = x
            if wake_on:
                rv = abs(y)
                ov = lp_sos[0] * rv + wr0
                wr0 = lp_sos[1] * rv - lp_sos[4] * ov + wr1
                wr1 = lp_sos[2] * rv - lp_sos[5] * ov
                ew = half_pi * ov
                r_wenv[n] = ew
                now = ew > wake_thr
                if now and not awake:
                    since_wake = 0
                    have_last = False
                    if wake_init == 1:                  # state at n - 1 on the forced response, inputs n - 1, n - 2
                        px = yprev / om0sq_m_nu2
                        pxd = (yprev - yprev2) * fs / om0sq_m_nu2
                        pu1 = yprev
                        pu2 = yprev2
                awake = now
            if awake:
                px, pxd = _nro(px, pxd, pu1, pu2, y, phc)
                pu2 = pu1
                pu1 = y
                phase = math.atan2(-(pxd / nu), px)
                if not wake_on:
                    ax, axd = _nro(ax, axd, au1, au2, y, amc)
                    au2 = au1
                    au1 = y
                    z = axd / nu
                    amp = factor * math.sqrt(z * z + ax * ax)
                since_wake += 1
            yprev2 = yprev
            yprev = y
        elif est == 1:                                   # zero crossing (pilot)
            x = kout
            for k in range(2):
                yk = zc_sos[k, 0] * x + zd1[k]
                zd1[k] = zc_sos[k, 1] * x - zc_sos[k, 4] * yk + zd2[k]
                zd2[k] = zc_sos[k, 2] * x - zc_sos[k, 5] * yk
                x = yk
            y = x
            if n >= 1 and zprev < 0 <= y:
                tz = (n - 1) + (-zprev) / (y - zprev)
                if zc_have:
                    P = tz - zc_last
                    if zc_pmin <= P <= zc_pmax:
                        if npers < zc_nper:
                            pers[npers] = P
                            npers += 1
                        else:
                            for jj in range(zc_nper - 1):
                                pers[jj] = pers[jj + 1]
                            pers[zc_nper - 1] = P
                zc_last = tz
                zc_have = True
            if zc_have:
                if npers > 0:
                    Tm = 0.0
                    for jj in range(npers):
                        Tm += pers[jj]
                    Tm = Tm / npers
                else:
                    Tm = zc_tdef
                phase = _wrap(-half_pi + two_pi * (n - zc_last) / Tm)
                ready = True
            zprev = y
            rv = abs(y)
            ov = lp_sos[0] * rv + zr0
            zr0 = lp_sos[1] * rv - lp_sos[4] * ov + zr1
            zr1 = lp_sos[2] * rv - lp_sos[5] * ov
            amp = half_pi * ov
        elif est == 2:                                   # SOGI, FLL off (pilot 'SOGI fixed', tustin_pw)
            vi = kout
            c1, h, kh, det = sg_c[0], sg_c[1], sg_c[2], sg_c[3]
            r1 = c1 * sx1 - h * sx2 + kh * (vi + svprev)
            r2 = h * sx1 + sx2
            sx1, sx2 = (r1 - h * r2) / det, (h * r1 + (1 + kh) * r2) / det
            phase = math.atan2(sx2, sx1)
            amp = math.hypot(sx1, sx2)
            svprev = vi
        elif est == 3:                                   # OscillTrack (pilot)
            th = ot_dth * n
            sn, cn = math.sin(th), math.cos(th)
            re = ota * sn + otb * cn
            im = otb * sn - ota * cn
            phase = math.atan2(im, re)
            amp = math.hypot(re, im)
            e_ = kout - re
            ota += ot_g * e_ * sn
            otb += ot_g * e_ * cn
        else:                                            # ecHT as a complex FIR on the last NE samples
            ebuf[epos] = kout
            yr = 0.0
            yi = 0.0
            for jj in range(NE):
                ix = epos - jj
                if ix < 0:
                    ix += NE
                yr += eh_r[jj] * ebuf[ix]
                yi += eh_i[jj] * ebuf[ix]
            epos += 1
            if epos == NE:
                epos = 0
            phase = math.atan2(yi, yr)
            amp = math.hypot(yr, yi)
        gopen = (not use_gate) or amp > gate_thr
        # ---------------------------------------------------------- trigger (fastloop / replica.Trigger)
        o = 0
        tau = 1.0
        settled = since_wake > settle_n if wake_on else True
        if awake and ready:
            if trig == 0:
                if stim == 0 and settled and phase > T - 0.02 and phase < T + 0.02:
                    o = 1
            else:
                if not have_last:
                    last = phase
                    lock = 0
                    have_last = True
                dphi = _wrap(phase - last)
                if dphi <= 0 or dphi > math.pi / 2:
                    dphi = two_pi * f0 / fs
                if trig == 1 or trig == 2:
                    if trig == 2:
                        err = _wrap(T - phase) - 1 * dphi
                    else:
                        err = _wrap(T - phase) - 0 * dphi
                    if lock > 0:
                        lock -= 1
                    elif stim == 0 and settled and err > -dphi / 2 and err <= dphi / 2:
                        o = 1
                        lock = lock_n
                else:
                    tau_c = _wrap(T - phase) / dphi
                    if lock > 0:
                        lock -= 1
                    elif stim == 0 and settled and 1.0 < tau_c <= 2.0:
                        o = 1
                        tau = tau_c
                        lock = lock_n
                last = phase
        if o == 1:
            count += 1
            if every_k > 1:
                deliver = (count % every_k) == 0
            else:
                deliver = True
            if use_gate and not gopen:
                deliver = False
            if deliver:
                if trig == 3:
                    pending_tp = n + tau
                elif off_mode == 1:
                    pending_tp = float(n + 1) + udraw[nud]
                    nud += 1
                else:
                    pending_tp = float(n + 1)
            else:
                o = 0
        out_prev = o
        r_phase[n] = phase
        r_amp[n] = amp
        r_awake[n] = 1 if awake else 0
    return flags[:npl].copy(), tps[:npl].copy(), r_phase, r_amp, r_awake, r_wenv


def est_design(est, fs, f0, B=8.0, zc_half_bw=5.0, echt_win_s=0.256, echt_order=2, echt_bw_ratio=0.5):
    """the pilot's estimator constants for one rate and centre frequency (fixed before any run)"""
    d = dict(zc_sos=np.zeros((2, 6)), zc_pmin=0.0, zc_pmax=0.0, zc_nper=3, zc_tdef=fs / f0, sg_c=np.zeros(4), ot_g=0.0, ot_dth=0.0,
             eh_r=np.zeros(1), eh_i=np.zeros(1))
    if est == 'zc':
        d['zc_sos'] = sg.butter(2, [f0 - zc_half_bw, f0 + zc_half_bw], btype='bandpass', fs=fs, output='sos')
        d['zc_pmin'], d['zc_pmax'] = fs / 34.0, fs / 12.0           # pilot: periods within 1/34 .. 1/12 s (samples here)
    elif est == 'sogi':
        k = B / f0
        T = 1.0 / fs
        w = 2 * math.pi * f0
        wp = (2.0 / T) * math.tan(w * T / 2.0)
        h = wp * T / 2.0
        kh = k * h
        d['sg_c'] = np.array([1 - kh, h, kh, (1 + kh) + h * h])
    elif est == 'ot':
        d['ot_g'] = 2 * math.pi * B / fs
        d['ot_dth'] = 2 * math.pi * f0 / fs
    elif est == 'echt':
        N = int(round(echt_win_s * fs))
        lo, hi = f0 * (1 - echt_bw_ratio / 2), f0 * (1 + echt_bw_ratio / 2)
        b, a = sg.butter(echt_order, [lo, hi], btype='bandpass', fs=fs)
        freqs = np.fft.fftfreq(N, 1.0 / fs)
        _, H = sg.freqz(b, a, worN=np.abs(freqs), fs=fs)
        mask = np.zeros(N)
        mask[0] = 1.0
        mask[1:(N + 1) // 2] = 2.0
        if N % 2 == 0:
            mask[N // 2] = 1.0
        h = np.fft.ifft(mask * H)
        # y[n] = sum_j h[j] x[n - j]  equals  ifft(fft(window) * G)[N - 1]
        d['eh_r'], d['eh_i'] = np.ascontiguousarray(h.real), np.ascontiguousarray(h.imag)
    return d


def run_closed_loop(clean, fs, bp_factory, kal_A, kal_width, target, trigger='predict', f0=22.0, nu_f=22.0,
                    gen=None, gen_mode='model', pulse_offset='flag', every_k=1, gate_thr=None, rng=None,
                    record=True, alpha_scale=1.0, blank_ref='flag', width_f=None, sub=None,
                    est='nro', est_f0=None, lp_sos=None, wake_thr=None, settle_n=0, wake_init=0):
    """fastloop.run_closed_loop's arguments (no ext_gate / gate_spec) plus the estimator and the wake gate"""
    clean = np.ascontiguousarray(clean, float)
    N = len(clean)
    bp = bp_factory()
    if isinstance(bp, rp.DF2Cascade) and bp.b is None and bp.g_out == 1.0:
        bpk, A2, A3, Sg, sos, g = 0, np.array(bp.a2, float), np.array(bp.a3, float), np.array(bp.s, float), np.zeros((1, 6)), 1.0
    elif isinstance(bp, rp.DF2TCascade):
        bpk, A2, A3, Sg, sos, g = 1, np.zeros(1), np.zeros(1), np.zeros(1), np.array(bp.sos, float), float(bp.g)
    else:
        raise ValueError('bandpass type')
    kal = rp.Kalman(kal_A, kal_width)
    phc, ph = fl._nro_coefs(fs, nu_f, 5.0 * alpha_scale)
    amc, am = fl._nro_coefs(fs, nu_f, 40.0 * alpha_scale)
    nu = ph.nu
    alpha_a = 80.0 * alpha_scale
    factor = math.sqrt((am.om0 ** 2 - nu * nu) ** 2 + (alpha_a * nu) ** 2)
    lock_n = rp.round_half_away(0.5 * fs / f0)
    if rng is None:
        rng = np.random.default_rng(0)
    trig = fl.TRIG[trigger]
    off_mode = 1 if pulse_offset == 'random' else 0
    uses_u = off_mode == 1 and trig != 3
    K = N // (lock_n + 1) + 4
    tmpl, tcols = np.zeros((1, 1)), np.zeros(1, np.int64)
    bank, bank_r, bank_L, bank_maxlen = np.zeros((2, 1)), 1.0, 2, 0.0
    if gen_mode == 'model':
        gmode = 1
        tmpl, tcols = np.ascontiguousarray(gen.T, float), np.asarray(gen.cols, np.int64)
    elif gen_mode == 'cont':
        gmode = 2
        b = gen.bank_fn
        bank = np.ascontiguousarray(np.array(b.T, float).T)
        bank_r, bank_L, bank_maxlen = float(b.r), int(b.L), float(gen.maxlen)
        rng = gen.rng
    else:
        gmode = 0
    udraw = np.zeros(K)
    cdraw = np.zeros(K, np.int64)
    if gmode == 2 and uses_u:
        for i in range(K):
            udraw[i] = rng.random()
            cdraw[i] = int(rng.integers(gen.ncols))
    elif gmode == 2:
        for i in range(K):
            cdraw[i] = int(rng.integers(gen.ncols))
    elif uses_u:
        for i in range(K):
            udraw[i] = rng.random()
    if blank_ref == 'pulse':
        bref, kW = 1, float(width_f if width_f is not None else kal_width)
    else:
        bref, kW = 0, 0.0
    if sub is not None:
        assert gmode == 2
        sub_mode, subt = 1, np.ascontiguousarray(sub, float)
    else:
        sub_mode, subt = 0, np.zeros(2)
    use_gate = gate_thr is not None
    e = EST[est]
    ed = est_design(est, fs, est_f0 if est_f0 is not None else f0)
    wake_on = wake_thr is not None
    if wake_on:
        assert e == 0 and not use_gate
    if lp_sos is None:
        lp_sos = sg.butter(2, 5.0, fs=fs, output='sos')[0]
    lp_sos = np.ascontiguousarray(lp_sos, float).ravel()
    om0sq_m_nu2 = ph.om0 ** 2 - nu * nu
    flags, tps, r_phase, r_amp, r_awake, r_wenv = _kernel(
        clean, bpk, A2, A3, Sg, sos, g,
        float(kal_A[0]), float(kal_A[1]), bref, float(kal_width), kW, kal.Qe[0], kal.Qt[1], float(kal.RIn),
        phc, amc, float(nu), float(factor),
        trig, float(target), float(f0), float(fs), int(lock_n),
        gmode, tmpl, tcols, bank, bank_r, bank_L, bank_maxlen,
        off_mode, udraw, cdraw,
        int(every_k), use_gate, float(gate_thr) if use_gate else 0.0,
        sub_mode, subt,
        e, np.ascontiguousarray(ed['zc_sos'], float), float(ed['zc_pmin']), float(ed['zc_pmax']), int(ed['zc_nper']), float(ed['zc_tdef']), lp_sos,
        np.ascontiguousarray(ed['sg_c'], float), float(ed['ot_g']), float(ed['ot_dth']), ed['eh_r'], ed['eh_i'],
        bool(wake_on), float(wake_thr) if wake_on else 0.0, int(settle_n), int(wake_init), float(om0sq_m_nu2))
    res = dict(flags=flags, tp=tps)
    if record:
        res.update(phase=r_phase, amp=r_amp, awake=r_awake, wenv=r_wenv)
    return res
