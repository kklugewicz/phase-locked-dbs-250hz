"""Numba port of replica.run_closed_loop for the next-steps runs (cohort, error budget, gating, fixed point).

Same arithmetic as the Python replica, operation for operation (complex NRO algebra written out the way
CPython 3.13 evaluates it, same summation order in the artifact generator, same random draws in the same
order), so a run gives the same pulses as replica.py; check_fastloop.py verifies that on the step-5
configurations. Extra options used by the next steps (all off by default = the replica):
  blank_ref 'pulse' : the Kalman blanking window is counted from each pulse's own (sub-sample) time:
                      samples m with tp < m < tp + W are bridged, W = width_ms * fs / 1000 (float);
                      'flag' (default) = the model: from the flag sample, integer width
  sub               : 1-D template (same 4096 Hz row grid as the artifact bank): the device subtracts
                      sub(m - tp) for each of its own pulses before the Kalman (template subtraction)
  ext_gate          : uint8 array, one per sample; a trigger is delivered only where it is 1 (oracle gate)
  gate_spec         : in-loop gate (next step 5) on one causal envelope of the bandpass output y:
                      env 'nro' (the NRO amplitude, as the legacy gate), 'hil' (|y[n-D] + j FIR-Hilbert(y)|),
                      'rlp' (|y| through a 2nd-order low-pass, x pi/2), 'snr' (sqrt(LP(y^2) / slow mean of
                      (Kalman out - y)^2)); rule 'fixed' (env > thr), 'run' (env > q-th percentile of env over the
                      last win_s s, sampled every 40 ms), 'hyst' (opens above thr, closes below thr_lo),
                      'minlen' (env > thr for at least minlen_s), 'rise' (env > thr and env rose over rise_s).
                      env: the envelope filters (env_design). rec_env records all four envelopes.
                      gate_spec=None and rec_env=False compute none of this (the replica's arithmetic).
"""
import math

import numba as nb
import numpy as np

import replica as rp

TRIG = {'shipped': 0, 'nearest': 1, 'predict': 2, 'scheduled': 3}


@nb.njit(cache=True, inline='always')
def _wrap(x):
    return math.atan2(math.sin(x), math.cos(x))


@nb.njit(cache=True, inline='always')
def _nro(x, xd, u1, u2, s, c):
    """replica.NRODevice.step in real arithmetic, in CPython 3.13's complex evaluation order"""
    C1r, C1i, C2r, C2i, C3r, C3i, Er, Ei, eal, eta, al = c[0], c[1], c[2], c[3], c[4], c[5], c[6], c[7], c[8], c[9], c[10]
    # A = x - 1j * (xd + al * x) / eta
    v = xd + al * x
    c1r = 0.0 * v - 1.0 * 0.0
    c1i = 0.0 * 0.0 + 1.0 * v
    ratio = 0.0 / eta
    denom = eta + 0.0 * ratio
    c2r = (c1r + c1i * ratio) / denom
    c2i = (c1i - c1r * ratio) / denom
    Ar = x - c2r
    Ai = 0.0 - c2i
    # A = A - 1j * (C1 * u2 + C2 * u1 + C3 * s) / eta
    p1r = C1r * u2 - C1i * 0.0
    p1i = C1r * 0.0 + C1i * u2
    p2r = C2r * u1 - C2i * 0.0
    p2i = C2r * 0.0 + C2i * u1
    p3r = C3r * s - C3i * 0.0
    p3i = C3r * 0.0 + C3i * s
    Sr = (p1r + p2r) + p3r
    Si = (p1i + p2i) + p3i
    qr = 0.0 * Sr - 1.0 * Si
    qi = 0.0 * Si + 1.0 * Sr
    wr = (qr + qi * ratio) / denom
    wi = (qi - qr * ratio) / denom
    Ar = Ar - wr
    Ai = Ai - wi
    # d = A * eetadel ; y = d.real ; yd = (1j * eta * (d - d.conjugate()) / 2).real
    dr = Ar * Er - Ai * Ei
    di = Ar * Ei + Ai * Er
    jer = 0.0 * eta - 1.0 * 0.0
    jei = 0.0 * 0.0 + 1.0 * eta
    ddr = dr - dr
    ddi = di - (-di)
    mr = jer * ddr - jei * ddi
    mi = jer * ddi + jei * ddr
    r2 = 0.0 / 2.0
    den2 = 2.0 + 0.0 * r2
    yd = (mr + mi * r2) / den2
    return dr / eal, (yd - al * dr) / eal


@nb.njit(cache=True)
def _kernel(clean, bpk, bpA2, bpA3, bpS, sos, bpg,
            ka1, ka2, blank_ref, kwidth, kW, sE, sT, RIn,
            phc, amc, nu, factor,
            trig, T, f0, fs, lock_n,
            gmode, tmpl, tcols, bank, bank_r, bank_L, bank_maxlen,
            off_mode, udraw, cdraw,
            every_k, use_gate, gate_thr, ext_gate,
            sub_mode, subt,
            env_need, hil_c, hil_D, lp_sos, snr_a,
            grule, genv, gthr, gthr_lo, run_q, run_M, run_step, run_min, minlen_n, rise_n, rec_env):
    N = clean.shape[0]
    has_ext = ext_gate.shape[0] > 0
    # bandpass state
    if bpk == 0:
        nsec = bpA2.shape[0]
    else:
        nsec = sos.shape[0]
    d1 = np.zeros(nsec)
    d2 = np.zeros(nsec)
    # Kalman
    ktime = 0.0
    kstart = 0.0
    kfixed = 0.0
    X1 = 0.0
    X2 = 0.0
    p11 = 0.0
    p12 = 0.0
    p21 = 0.0
    p22 = 0.0
    # NROs
    px = 0.0
    pxd = 0.0
    pu1 = 0.0
    pu2 = 0.0
    ax = 0.0
    axd = 0.0
    au1 = 0.0
    au2 = 0.0
    # trigger
    have_last = False
    last = 0.0
    lock = 0
    two_pi = 2 * math.pi
    # generators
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
    # outputs
    flags = np.empty(cap, np.int64)
    tps = np.empty(cap)
    npl = 0
    dec_n = np.empty(cap, np.int64)
    dec_d = np.empty(cap, np.uint8)
    nd = 0
    r_phase = np.empty(N)
    r_amp = np.empty(N)
    r_kal = np.empty(N)
    r_bp = np.empty(N)
    r_art = np.empty(N)
    r_sub = np.zeros(N)
    r_blank = np.zeros(N, np.uint8)
    # envelopes and in-loop gate (next step 5; nothing here runs when env_need == 0 and grule == 0)
    nh = 2 * hil_D + 1
    hbuf = np.zeros(nh)
    hpos = 0
    zr0 = 0.0
    zr1 = 0.0
    zs0 = 0.0
    zs1 = 0.0
    sden = 0.0
    apow = 1.0
    e0 = 0.0
    e1 = 0.0
    e2 = 0.0
    e3 = 0.0
    MW = run_M if run_M > 0 else 1
    rw_buf = np.zeros(MW)
    rw_s = np.zeros(MW)
    rw_count = 0
    rw_pos = 0
    run_thr = np.inf
    hopen = False
    mrun = 0
    RB = rise_n if rise_n > 0 else 1
    rbuf = np.zeros(RB)
    rpos = 0
    gopen = True
    r_gopen = np.zeros(N, np.uint8)
    r_env = np.zeros((N if rec_env else 0, 4))
    half_pi = math.pi / 2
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
        if gmode == 1:                                   # replica.ModelGenerator.step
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
        elif gmode == 2:                                 # replica.ContGenerator.value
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
        # Kalman (replica.Kalman.step)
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
            r_blank[n] = 1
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
        # bandpass
        x = kout
        if bpk == 0:                                     # DF2Cascade (FilterWizard)
            for k in range(nsec):
                w = (bpS[k] * x - bpA2[k] * d1[k]) - bpA3[k] * d2[k]
                yv = w - d2[k]
                d2[k] = d1[k]
                d1[k] = w
                x = yv
            y = x * 1.0
        else:                                            # DF2TCascade (d1 = z[0], d2 = z[1])
            x = bpg * x
            for k in range(nsec):
                yk = sos[k, 0] * x + d1[k]
                d1[k] = sos[k, 1] * x - sos[k, 4] * yk + d2[k]
                d2[k] = sos[k, 2] * x - sos[k, 5] * yk
                x = yk
            y = x
        # NRO phase / amplitude
        px, pxd = _nro(px, pxd, pu1, pu2, y, phc)
        pu2 = pu1
        pu1 = y
        phase = math.atan2(-(pxd / nu), px)
        ax, axd = _nro(ax, axd, au1, au2, y, amc)
        au2 = au1
        au1 = y
        z = axd / nu
        amp = factor * math.sqrt(z * z + ax * ax)
        e0 = amp
        if env_need & 2:                                 # causal Hilbert: FIR on y, delay hil_D
            hbuf[hpos] = y
            q_ = 0.0
            for kk in range(1, hil_D + 1):
                i1 = hpos - hil_D + kk
                if i1 < 0:
                    i1 += nh
                i2 = hpos - hil_D - kk
                if i2 < 0:
                    i2 += nh
                q_ += hil_c[kk - 1] * (hbuf[i1] - hbuf[i2])
            i0 = hpos - hil_D
            if i0 < 0:
                i0 += nh
            e1 = math.sqrt(hbuf[i0] * hbuf[i0] + q_ * q_)
            hpos += 1
            if hpos == nh:
                hpos = 0
        if env_need & 4:                                 # rectify and low-pass
            rv = abs(y)
            ov = lp_sos[0] * rv + zr0
            zr0 = lp_sos[1] * rv - lp_sos[4] * ov + zr1
            zr1 = lp_sos[2] * rv - lp_sos[5] * ov
            e2 = half_pi * ov
        if env_need & 8:                                 # narrowband SNR
            pv = y * y
            ov = lp_sos[0] * pv + zs0
            zs0 = lp_sos[1] * pv - lp_sos[4] * ov + zs1
            zs1 = lp_sos[2] * pv - lp_sos[5] * ov
            uv = kout - y
            sden = snr_a * sden + (1.0 - snr_a) * uv * uv
            apow *= snr_a
            dv = sden / (1.0 - apow)
            if dv > 0 and ov > 0:
                e3 = math.sqrt(ov / dv)
            else:
                e3 = 0.0
        if grule > 0:
            if genv == 0:
                ev = e0
            elif genv == 1:
                ev = e1
            elif genv == 2:
                ev = e2
            else:
                ev = e3
            if grule == 1:
                gopen = ev > gthr
            elif grule == 2:                             # running percentile of the past win_s seconds
                gopen = ev > run_thr
                if n % run_step == 0:
                    if rw_count == MW:
                        old = rw_buf[rw_pos]
                        i = np.searchsorted(rw_s[:rw_count], old)
                        for jj in range(i, rw_count - 1):
                            rw_s[jj] = rw_s[jj + 1]
                        rw_count -= 1
                    rw_buf[rw_pos] = ev
                    rw_pos += 1
                    if rw_pos == MW:
                        rw_pos = 0
                    i = np.searchsorted(rw_s[:rw_count], ev)
                    for jj in range(rw_count, i, -1):
                        rw_s[jj] = rw_s[jj - 1]
                    rw_s[i] = ev
                    rw_count += 1
                    if rw_count >= run_min:
                        pos_ = run_q / 100.0 * (rw_count - 1)
                        lo_ = int(math.floor(pos_))
                        hi_ = lo_ + 1 if lo_ + 1 < rw_count else rw_count - 1
                        run_thr = rw_s[lo_] + (pos_ - lo_) * (rw_s[hi_] - rw_s[lo_])
            elif grule == 3:                             # hysteresis
                if hopen:
                    if ev < gthr_lo:
                        hopen = False
                elif ev > gthr:
                    hopen = True
                gopen = hopen
            elif grule == 4:                             # minimum time above threshold
                if ev > gthr:
                    mrun += 1
                else:
                    mrun = 0
                gopen = mrun >= minlen_n
            else:                                        # rising envelope only
                gopen = ev > gthr and n >= RB and ev > rbuf[rpos]
                rbuf[rpos] = ev
                rpos += 1
                if rpos == RB:
                    rpos = 0
        else:
            gopen = (not use_gate) or amp > gate_thr
        # trigger (replica.Trigger.step)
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
            if use_gate and amp <= gate_thr:
                deliver = False
            if has_ext and ext_gate[n] == 0:
                deliver = False
            if grule > 0 and not gopen:
                deliver = False
            dec_n[nd] = n
            dec_d[nd] = 1 if deliver else 0
            nd += 1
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
        r_kal[n] = kout
        r_bp[n] = y
        r_art[n] = a
        r_sub[n] = sv
        r_gopen[n] = 1 if (gopen and (not has_ext or ext_gate[n] != 0)) else 0
        if rec_env:
            r_env[n, 0] = e0
            r_env[n, 1] = e1
            r_env[n, 2] = e2
            r_env[n, 3] = e3
    return (flags[:npl].copy(), tps[:npl].copy(), dec_n[:nd].copy(), dec_d[:nd].copy(),
            r_phase, r_amp, r_kal, r_bp, r_art, r_sub, r_blank, r_env, r_gopen)


def _nro_coefs(fs, f_nu, alpha_half, mult=5.0):
    d = rp.NRODevice(fs, f_nu, alpha_half, mult)
    c = np.array([d.C1.real, d.C1.imag, d.C2.real, d.C2.imag, d.C3.real, d.C3.imag,
                  d.eetadel.real, d.eetadel.imag, d.ealdel, d.eta, d.alpha], float)
    return c, d


def run_closed_loop(clean, fs, bp_factory, kal_A, kal_width, target, trigger='predict', f0=22.0, nu_f=22.0,
                    gen=None, gen_mode='model', pulse_offset='flag', every_k=1, gate_thr=None, rng=None,
                    record=True, alpha_scale=1.0, blank_ref='flag', width_f=None, sub=None, ext_gate=None,
                    gate_spec=None, env=None, rec_env=False):
    """Drop-in for replica.run_closed_loop (same arguments, same result dict) plus blank_ref/width_f
    (pulse-referenced window, in samples), sub (template-subtraction rows) and ext_gate."""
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
    phc, ph = _nro_coefs(fs, nu_f, 5.0 * alpha_scale)
    amc, am = _nro_coefs(fs, nu_f, 40.0 * alpha_scale)
    nu = ph.nu
    alpha_a = 80.0 * alpha_scale
    factor = math.sqrt((am.om0 ** 2 - nu * nu) ** 2 + (alpha_a * nu) ** 2)
    lock_n = rp.round_half_away(0.5 * fs / f0)
    if rng is None:
        rng = np.random.default_rng(0)
    trig = TRIG[trigger]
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
        bank = np.ascontiguousarray(np.array(b.T, float).T)          # rows x columns
        bank_r, bank_L, bank_maxlen = float(b.r), int(b.L), float(gen.maxlen)
        rng = gen.rng
    else:
        gmode = 0
    # random draws in the replica's order: (offset, column) alternate for a cont generator with random offsets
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
    eg = np.zeros(0, np.uint8) if ext_gate is None else np.ascontiguousarray(ext_gate, np.uint8)
    assert eg.shape[0] in (0, N)
    use_gate = gate_thr is not None
    ENV = {'nro': 0, 'hil': 1, 'rlp': 2, 'snr': 3}
    RULE = {'fixed': 1, 'run': 2, 'hyst': 3, 'minlen': 4, 'rise': 5}
    env_need, grule, genv, gthr, gthr_lo, run_q, run_M, run_step, run_min, minlen_n, rise_n = 0, 0, 0, 0.0, 0.0, 0.0, 0, 1, 1, 0, 0
    if gate_spec is not None:
        assert not use_gate
        grule, genv = RULE[gate_spec['rule']], ENV[gate_spec['env']]
        env_need |= (0, 2, 4, 8)[genv]
        gthr = float(gate_spec.get('thr', 0.0))
        gthr_lo = float(gate_spec.get('thr_lo', gthr))
        if grule == 2:
            run_q = float(gate_spec['q'])
            run_step = max(int(round(0.04 * fs)), 1)
            run_M = int(round(gate_spec['win_s'] / 0.04))
            run_min = int(round(gate_spec.get('min_s', 2.0) / 0.04))
        minlen_n = int(round(gate_spec.get('minlen_s', 0.0) * fs))
        rise_n = int(round(gate_spec.get('rise_s', 0.0) * fs))
        if grule == 5:
            assert rise_n >= 1
    if rec_env:
        env_need |= 2 | 4 | 8
    if env_need & (2 | 4 | 8):
        assert env is not None
        hil_c, hil_D = np.ascontiguousarray(env['hil_c'], float), int(env['hil_D'])
        lp_sos, snr_a = np.ascontiguousarray(env['lp_sos'], float).ravel(), float(env['snr_a'])
        assert lp_sos.shape[0] == 6 and abs(lp_sos[3] - 1.0) < 1e-15
    else:
        hil_c, hil_D, lp_sos, snr_a = np.zeros(1), 0, np.zeros(6), 0.0
    out = _kernel(clean, bpk, A2, A3, Sg, sos, g,
                  float(kal_A[0]), float(kal_A[1]), bref, float(kal_width), kW, kal.Qe[0], kal.Qt[1], float(kal.RIn),
                  phc, amc, float(nu), float(factor),
                  trig, float(target), float(f0), float(fs), int(lock_n),
                  gmode, tmpl, tcols, bank, bank_r, bank_L, bank_maxlen,
                  off_mode, udraw, cdraw,
                  int(every_k), use_gate, float(gate_thr) if use_gate else 0.0, eg,
                  sub_mode, subt,
                  int(env_need), hil_c, int(hil_D), lp_sos, float(snr_a),
                  int(grule), int(genv), float(gthr), float(gthr_lo), float(run_q), int(run_M), int(run_step), int(run_min),
                  int(minlen_n), int(rise_n), bool(rec_env))
    flags, tps, dn, dd, ph_, amp, kalo, bpo, art, subv, blank, renv, gop = out
    res = dict(flags=flags, tp=tps, decisions=list(zip(dn.tolist(), (dd == 1).tolist())), dec_n=dn, dec_d=dd)
    if record:
        res.update(phase=ph_, amp=amp, kal=kalo, kalBP=bpo, art=art, sub=subv, blank=blank, gopen=gop)
        if rec_env:
            res['env'] = renv
    return res


def env_design(fs, fc, hb=2.5, D_s=0.05, lp_hz=5.0, snr_tau_s=2.0):
    """Envelope filters for the in-loop gate (next step 5), fixed before any run:
    hil : least-squares type-III FIR Hilbert transformer, half-length D = round(D_s fs) (50 ms delay at both
          rates), amplitude 1 on fc +/- (hb + 2.5) Hz, pushed to 0 beyond fc +/- 12 Hz (weight 0.05);
          Q[n] = sum_k c_k (y[n-D+k] - y[n-D-k]), envelope |y[n-D] + j Q[n]|
    lp  : 2nd-order Butterworth low-pass at lp_hz (rectified envelope, and the SNR numerator on y^2)
    snr : the SNR denominator is an exponential mean of (Kalman output - y)^2 with time constant snr_tau_s,
          bias-corrected for its start (divided by 1 - a^(n+1))"""
    import scipy.signal as sg
    D = int(round(D_s * fs))
    k = np.arange(1, D + 1)
    fpass = np.linspace(max(fc - hb - 2.5, 0.5), fc + hb + 2.5, 200)
    f_all = np.linspace(0, fs / 2, 4000)
    fst = f_all[(f_all < max(fc - 12.0, 0)) | (f_all > fc + 12.0)]
    A1 = 2 * np.sin(2 * np.pi * np.outer(fpass, k) / fs)
    A0 = 2 * np.sin(2 * np.pi * np.outer(fst, k) / fs) * np.sqrt(0.05 * len(fpass) / max(len(fst), 1))
    c, *_ = np.linalg.lstsq(np.vstack([A1, A0]), np.concatenate([np.ones(len(fpass)), np.zeros(len(fst))]), rcond=None)
    fb = np.linspace(fc - hb, fc + hb, 101)
    gain = 2 * np.sin(2 * np.pi * np.outer(fb, k) / fs) @ c
    sos = sg.butter(2, lp_hz, fs=fs, output='sos')
    assert sos.shape == (1, 6)
    return dict(hil_c=c, hil_D=D, hil_gain_range=(float(gain.min()), float(gain.max())), lp_sos=sos[0],
                snr_a=math.exp(-1.0 / (snr_tau_s * fs)), fs=fs, fc=fc)
