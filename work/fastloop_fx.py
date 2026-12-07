"""Next step 8: the loop with the bandpass and the NRO pair in fixed point.

Same artifact generator, template subtraction, Kalman bridge, trigger, every-k and gate code as fastloop._kernel (copied
line for line); the Kalman bridge stays in floating point (its covariance recursion would need its own fixed-point design).
Word lengths: wc bits for every coefficient, ws bits for every stored value (None = floating point).
  coefficients: the bandpass feedback coefficients in Q2.(wc-2), i.e. range [-2, 2), as a 16-bit DSP stores them; every
    other coefficient (section input scales, overall gain, NRO constants, 1/nu, the amplitude factor) on the power-of-two
    scale just above its own magnitude (a shift after the multiply);
  stored values: the Kalman output entering the chain, the gain-scaled input, each section's output and states, the NRO
    states x and xd, the phase (ws bits over 2 pi) and the amplitude, each rounded to nearest on a power-of-two scale set
    from the first half of a floating-point run with stimulation (twice the largest magnitude there, i.e. one bit of
    headroom) and saturating at its ends; products and sums before a store are exact (a wide accumulator, as 16 x 16 ->
    32-bit MAC hardware gives).
Bandpass forms: DF2T sections with numerators normalised to [1, b1, b2] (b1 in {-2, 0, 2}, b2 in {-1, 1}: adds and
shifts, exact) and the product of the section gains folded into one multiplier at the input; Elliot's FilterWizard DF2
(w = s x - a2 d1 - a3 d2; y = w - d2). NRO: next_step6_cost.nro_device's counted form (1/eta folded into the constants).
"""
import math

import numba as nb
import numpy as np

import fastloop as fl
import replica as rp

_wrap = fl._wrap


@nb.njit(cache=True, inline='always')
def _q(v, step, lim):
    """round to nearest on the grid step, saturating: (value, 1 if it saturated)"""
    if step <= 0.0:
        return v, 0
    r = math.floor(v / step + 0.5) * step
    if r > lim:
        return lim, 1
    if r < -lim - step:
        return -lim - step, 1
    return r, 0


@nb.njit(cache=True, inline='always')
def _nro_fx(x, xd, u1, u2, s, c, sx, lx, sxd, lxd):
    """counted NRO form; c = C1r', C1i', C2r', C2i', C3r', C3i' (/eta), Er, Ei, 1/eal, eta, al, 1/eta"""
    v = (xd + c[10] * x) * c[11]
    Sr = c[0] * u2 + c[2] * u1 + c[4] * s
    Si = c[1] * u2 + c[3] * u1 + c[5] * s
    Ar = x + Si
    Ai = -v - Sr
    dr = Ar * c[6] - Ai * c[7]
    di = Ar * c[7] + Ai * c[6]
    yd = -c[9] * di
    xn, s1 = _q(dr * c[8], sx, lx)
    xdn, s2 = _q((yd - c[10] * dr) * c[8], sxd, lxd)
    return xn, xdn, s1 + s2


@nb.njit(cache=True, inline='always')
def _df2t_terms(x, b1, b2):
    if b1 > 0:
        bx = x + x
    elif b1 < 0:
        bx = -(x + x)
    else:
        bx = 0.0
    if b2 > 0:
        cx = x
    else:
        cx = -x
    return bx, cx


@nb.njit(cache=True)
def _kernel(clean, bpk, sec_a1, sec_a2, sec_b1, sec_b2, sec_s, gq,
            ka1, ka2, blank_ref, kwidth, kW, sE, sT, RIn,
            phq, amq, inu, factor_q,
            trig, T, f0, fs, lock_n,
            gmode, bank, bank_r, bank_L, bank_maxlen, cdraw,
            every_k, use_gate, gate_thr,
            sub_mode, subt, st, lm, ph_step):
    """st / lm: steps and limits of the stored values: [0] chain input, [1] gain-scaled input, then 3 per section
    (DF2T: y, z0, z1; DF2: y, w, -), then px, pxd, ax, axd, amp (the last five); a step of 0 = floating point"""
    N = clean.shape[0]
    nsec = sec_a1.shape[0]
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
    cap = N // 2 + 8
    act_tp = np.empty(cap)
    act_col = np.empty(cap, np.int64)
    na = 0
    nadd = 0
    flags = np.empty(cap, np.int64)
    tps = np.empty(cap)
    npl = 0
    r_phase = np.empty(N)
    r_amp = np.empty(N)
    np_ = st.shape[0]
    iPX, iPXD, iAX, iAXD, iAMP = np_ - 5, np_ - 4, np_ - 3, np_ - 2, np_ - 1
    out_prev = 0
    pending_tp = 0.0
    count = 0
    nsat = 0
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
        if gmode == 2:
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
        # ---------------------------------------------------------- fixed-point bandpass
        x, sq = _q(kout, st[0], lm[0])
        nsat += sq
        if bpk == 1:                                     # DF2T, numerators [1, b1, b2] (adds and shifts)
            x, sq = _q(gq * x, st[1], lm[1])
            nsat += sq
            for k in range(nsec):
                o = 2 + 3 * k
                yk, sq = _q(x + d1[k], st[o], lm[o])
                nsat += sq
                bx, cx = _df2t_terms(x, sec_b1[k], sec_b2[k])
                d1[k], sq = _q(bx - sec_a1[k] * yk + d2[k], st[o + 1], lm[o + 1])
                nsat += sq
                d2[k], sq = _q(cx - sec_a2[k] * yk, st[o + 2], lm[o + 2])
                nsat += sq
                x = yk
            y = x
        else:                                            # FilterWizard DF2: w = s x - a2 d1 - a3 d2; y = w - d2
            for k in range(nsec):
                o = 2 + 3 * k
                w, sq = _q((sec_s[k] * x - sec_a1[k] * d1[k]) - sec_a2[k] * d2[k], st[o + 1], lm[o + 1])
                nsat += sq
                yv, sq = _q(w - d2[k], st[o], lm[o])
                nsat += sq
                d2[k] = d1[k]
                d1[k] = w
                x = yv
            y = x
        # ---------------------------------------------------------- fixed-point NRO pair
        px, pxd, sq = _nro_fx(px, pxd, pu1, pu2, y, phq, st[iPX], lm[iPX], st[iPXD], lm[iPXD])
        nsat += sq
        pu2 = pu1
        pu1 = y
        phase = math.atan2(-(pxd * inu), px)
        if ph_step > 0:
            phase = _wrap(math.floor(phase / ph_step + 0.5) * ph_step)
        ax, axd, sq = _nro_fx(ax, axd, au1, au2, y, amq, st[iAX], lm[iAX], st[iAXD], lm[iAXD])
        nsat += sq
        au2 = au1
        au1 = y
        z = axd * inu
        amp, sq = _q(factor_q * math.sqrt(z * z + ax * ax), st[iAMP], lm[iAMP])
        nsat += sq
        gopen = (not use_gate) or amp > gate_thr
        # ---------------------------------------------------------- trigger (fastloop)
        o = 0
        tau = 1.0
        if trig == 0:
            if stim == 0 and phase > T - 0.02 and phase < T + 0.02:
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
                elif stim == 0 and err > -dphi / 2 and err <= dphi / 2:
                    o = 1
                    lock = lock_n
            else:
                tau_c = _wrap(T - phase) / dphi
                if lock > 0:
                    lock -= 1
                elif stim == 0 and 1.0 < tau_c <= 2.0:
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
                else:
                    pending_tp = float(n + 1)
            else:
                o = 0
        out_prev = o
        r_phase[n] = phase
        r_amp[n] = amp
    return flags[:npl].copy(), tps[:npl].copy(), r_phase, r_amp, nsat


@nb.njit(cache=True)
def _float_maxima(kout, bpk, sec_a1, sec_a2, sec_b1, sec_b2, sec_s, g, phc, amc, inu, factor, lo, hi):
    """the same structure in floating point, driven by a float run's Kalman output: the largest magnitude of every
    stored value over samples lo .. hi - 1 (sets the fixed-point scales)"""
    nsec = sec_a1.shape[0]
    m = 2 + 3 * nsec + 5
    mx = np.zeros(m)
    d1 = np.zeros(nsec)
    d2 = np.zeros(nsec)
    px = 0.0
    pxd = 0.0
    pu1 = 0.0
    pu2 = 0.0
    ax = 0.0
    axd = 0.0
    au1 = 0.0
    au2 = 0.0
    for n in range(kout.shape[0]):
        x = kout[n]
        rec = lo <= n < hi
        if rec:
            mx[0] = max(mx[0], abs(x))
        if bpk == 1:
            x = g * x
            if rec:
                mx[1] = max(mx[1], abs(x))
            for k in range(nsec):
                o = 2 + 3 * k
                yk = x + d1[k]
                bx, cx = _df2t_terms(x, sec_b1[k], sec_b2[k])
                d1[k] = bx - sec_a1[k] * yk + d2[k]
                d2[k] = cx - sec_a2[k] * yk
                if rec:
                    mx[o] = max(mx[o], abs(yk))
                    mx[o + 1] = max(mx[o + 1], abs(d1[k]))
                    mx[o + 2] = max(mx[o + 2], abs(d2[k]))
                x = yk
        else:
            for k in range(nsec):
                o = 2 + 3 * k
                w = (sec_s[k] * x - sec_a1[k] * d1[k]) - sec_a2[k] * d2[k]
                yv = w - d2[k]
                d2[k] = d1[k]
                d1[k] = w
                if rec:
                    mx[o] = max(mx[o], abs(yv))
                    mx[o + 1] = max(mx[o + 1], abs(w))
                x = yv
        y = x
        px, pxd, _ = _nro_fx(px, pxd, pu1, pu2, y, phc, 0.0, 0.0, 0.0, 0.0)
        pu2 = pu1
        pu1 = y
        ax, axd, _ = _nro_fx(ax, axd, au1, au2, y, amc, 0.0, 0.0, 0.0, 0.0)
        au2 = au1
        au1 = y
        z = axd * inu
        amp = factor * math.sqrt(z * z + ax * ax)
        if rec:
            mx[m - 5] = max(mx[m - 5], abs(px))
            mx[m - 4] = max(mx[m - 4], abs(pxd))
            mx[m - 3] = max(mx[m - 3], abs(ax))
            mx[m - 2] = max(mx[m - 2], abs(axd))
            mx[m - 1] = max(mx[m - 1], abs(amp))
    return mx


@nb.njit(cache=True)
def _nro_sine(c, f, fs, inu, n):
    """the NRO (float states) driven by a unit sine at f: phase and amplitude proxy per sample"""
    x = 0.0
    xd = 0.0
    u1 = 0.0
    u2 = 0.0
    ph = np.empty(n)
    am = np.empty(n)
    for i in range(n):
        s = math.sin(2 * math.pi * f * i / fs)
        x, xd, _ = _nro_fx(x, xd, u1, u2, s, c, 0.0, 0.0, 0.0, 0.0)
        u2 = u1
        u1 = s
        ph[i] = math.atan2(-(xd * inu), x)
        z = xd * inu
        am[i] = math.sqrt(z * z + x * x)
    return ph, am


def q_coef(c, W, int_bits=None):
    """round a coefficient to W bits (sign included): Q(int_bits+1).(W-1-int_bits), or on the power-of-two scale just
    above |c| when int_bits is None; W None = unchanged"""
    if W is None:
        return float(c)
    if c == 0:
        return 0.0
    e = math.floor(math.log2(abs(c))) + 1 if int_bits is None else int_bits      # |c| < 2^e
    step = 2.0 ** (e - (W - 1))
    lim = 2.0 ** e - step
    r = math.floor(c / step + 0.5) * step
    return float(min(max(r, -lim - step), lim))


def structure(bp, wc):
    """the bandpass in the counted form with wc-bit coefficients: (bpk, a1[], a2[], b1[], b2[], s[], g)"""
    if isinstance(bp, rp.DF2TCascade):
        sos = np.array(bp.sos, float)
        g = float(bp.g) * float(np.prod(sos[:, 0]))
        b = sos[:, :3] / sos[:, [0]]
        b1, b2 = np.round(b[:, 1]), np.round(b[:, 2])
        assert np.allclose(b[:, 1], b1, atol=1e-9) and np.allclose(b[:, 2], b2, atol=1e-9), b
        assert set(b1.tolist()) <= {-2.0, 0.0, 2.0} and set(b2.tolist()) <= {-1.0, 1.0}, b
        assert np.allclose(sos[:, 3], 1.0)
        a1 = np.array([q_coef(v, wc, 1) for v in sos[:, 4]])
        a2 = np.array([q_coef(v, wc, 1) for v in sos[:, 5]])
        return 1, a1, a2, b1, b2, np.zeros(len(sos)), q_coef(g, wc)
    assert isinstance(bp, rp.DF2Cascade) and bp.b is None and bp.g_out == 1.0
    a1 = np.array([q_coef(v, wc, 1) for v in bp.a2])
    a2 = np.array([q_coef(v, wc, 1) for v in bp.a3])
    s = np.array([q_coef(v, wc) for v in bp.s])
    return 0, a1, a2, np.zeros(len(a1)), np.zeros(len(a1)), s, 1.0


def nro_consts(fs, nu_f, alpha_half, wc):
    c, d = fl._nro_coefs(fs, nu_f, alpha_half)
    C1r, C1i, C2r, C2i, C3r, C3i, Er, Ei, eal, eta, al = c
    raw = [C1r / eta, C1i / eta, C2r / eta, C2i / eta, C3r / eta, C3i / eta, Er, Ei, 1.0 / eal, eta, al, 1.0 / eta]
    return np.array([q_coef(v, wc) for v in raw]), d


def chain_consts(fs, bp, nu_f, alpha_scale, wc):
    """quantized bandpass, NRO constants, 1/nu and amplitude factor"""
    st_ = structure(bp, wc)
    phq, ph = nro_consts(fs, nu_f, 5.0 * alpha_scale, wc)
    amq, am = nro_consts(fs, nu_f, 40.0 * alpha_scale, wc)
    nu = ph.nu
    factor = math.sqrt((am.om0 ** 2 - nu * nu) ** 2 + (80.0 * alpha_scale * nu) ** 2)
    return st_, phq, amq, q_coef(1.0 / nu, wc), q_coef(factor, wc)


def scales(mx, ws):
    """power-of-two scale >= twice each magnitude -> (steps, limits); ws None = floating point (step 0)"""
    if ws is None:
        return np.zeros(len(mx)), np.full(len(mx), np.inf)
    sc = np.array([2.0 ** math.ceil(math.log2(2 * m)) if m > 0 else 1.0 for m in mx])
    step = sc / 2.0 ** (ws - 1)
    return step, sc - step


def maxima_from_run(kal_out, fs, bp, nu_f, alpha_scale, lo, hi):
    (bpk, a1, a2, b1, b2, s, g), phc, amc, inu, factor = chain_consts(fs, bp, nu_f, alpha_scale, None)
    return _float_maxima(np.ascontiguousarray(kal_out, float), bpk, a1, a2, b1, b2, s, g, phc, amc, inu, factor, lo, hi)


def run_closed_loop(clean, fs, bp_factory, kal_A, kal_width, target, mx, wc=16, ws=16, trigger='predict', f0=22.0,
                    nu_f=22.0, gen=None, gen_mode='cont', every_k=1, gate_thr=None, alpha_scale=1.0, blank_ref='flag',
                    width_f=None, sub=None, ws_part='all'):
    """fastloop.run_closed_loop (artifact 'cont' or 'off', pulse on the flag sample or scheduled) with wc-bit coefficients
    and ws-bit stored values; mx: the float maxima (maxima_from_run) that set the scales; ws_part 'bp' or 'nro' rounds
    only that block's stored values (the rest stay floating point)"""
    clean = np.ascontiguousarray(clean, float)
    N = len(clean)
    (bpk, a1, a2, b1, b2, s, gq), phq, amq, inu, factor_q = chain_consts(fs, bp_factory(), nu_f, alpha_scale, wc)
    kal = rp.Kalman(kal_A, kal_width)
    lock_n = rp.round_half_away(0.5 * fs / f0)
    trig = fl.TRIG[trigger]
    K = N // (lock_n + 1) + 4
    bank, bank_r, bank_L, bank_maxlen = np.zeros((2, 1)), 1.0, 2, 0.0
    cdraw = np.zeros(K, np.int64)
    if gen_mode == 'cont':
        gmode = 2
        b = gen.bank_fn
        bank = np.ascontiguousarray(np.array(b.T, float).T)
        bank_r, bank_L, bank_maxlen = float(b.r), int(b.L), float(gen.maxlen)
        for i in range(K):
            cdraw[i] = int(gen.rng.integers(gen.ncols))
    else:
        assert gen_mode == 'off'
        gmode = 0
    if blank_ref == 'pulse':
        bref, kW = 1, float(width_f if width_f is not None else kal_width)
    else:
        bref, kW = 0, 0.0
    if sub is not None:
        sub_mode, subt = 1, np.ascontiguousarray(sub, float)
    else:
        sub_mode, subt = 0, np.zeros(2)
    use_gate = gate_thr is not None
    st, lm = scales(mx, ws)
    ph_step = 0.0 if ws is None else 2 * math.pi / 2.0 ** ws
    if ws_part != 'all':
        keep = np.zeros(len(st), bool)
        if ws_part == 'bp':
            keep[:-5] = True
            ph_step = 0.0
        elif ws_part == 'nro':
            keep[-5:] = True
        else:
            raise ValueError(ws_part)
        st, lm = np.where(keep, st, 0.0), np.where(keep, lm, np.inf)
    flags, tps, r_phase, r_amp, nsat = _kernel(
        clean, bpk, a1, a2, b1, b2, s, gq,
        float(kal_A[0]), float(kal_A[1]), bref, float(kal_width), kW, kal.Qe[0], kal.Qt[1], float(kal.RIn),
        phq, amq, inu, factor_q,
        trig, float(target), float(f0), float(fs), int(lock_n),
        gmode, bank, bank_r, bank_L, bank_maxlen, cdraw,
        int(every_k), use_gate, float(gate_thr) if use_gate else 0.0,
        sub_mode, subt, st, lm, ph_step)
    return dict(flags=flags, tp=tps, phase=r_phase, amp=r_amp, sat_per_s=nsat / (N / fs))


# ----------------------------------------------------------------------------- open-loop effect of coefficient rounding
def bp_response(bp, wc, fs, f):
    """frequency response of the wc-bit bandpass at f (Hz) and its largest pole radius"""
    bpk, a1, a2, b1, b2, s, g = structure(bp, wc)
    zi = np.exp(-2j * np.pi * np.asarray(f, float) / fs)
    H = np.ones_like(zi)
    rmax = 0.0
    for k in range(len(a1)):
        den = 1 + a1[k] * zi + a2[k] * zi ** 2
        num = (1 + b1[k] * zi + b2[k] * zi ** 2) if bpk == 1 else s[k] * (1 - zi ** 2)
        H = H * num / den
        rmax = max(rmax, float(np.max(np.abs(np.roots([1.0, a1[k], a2[k]])))))
    return (g * H if bpk == 1 else H), rmax


def nro_sine_error(fs, nu_f, alpha_scale, wc, f, seconds=20.0):
    """phase (deg) and amplitude (dB) change of the phase NRO's output on a unit sine at f when its constants are
    rounded to wc bits (states in floating point; mean over the last half)"""
    n = int(seconds * fs)
    cf, d = nro_consts(fs, nu_f, 5.0 * alpha_scale, None)
    cq, _ = nro_consts(fs, nu_f, 5.0 * alpha_scale, wc)
    p0, a0 = _nro_sine(cf, f, fs, 1.0 / d.nu, n)
    p1, a1 = _nro_sine(cq, f, fs, q_coef(1.0 / d.nu, wc), n)
    h = slice(n // 2, n)
    dphi = np.degrees(np.angle(np.mean(np.exp(1j * (p1[h] - p0[h])))))
    return float(dphi), float(20 * np.log10(np.mean(a1[h]) / np.mean(a0[h])))
