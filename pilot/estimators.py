"""Causal phase estimators for a quick feasibility pilot (not a polished implementation).

Phase convention everywhere: s(t) = a*cos(phi); phi = 0 at the peak, +pi/2 on the falling
zero crossing, pi at the trough, -pi/2 on the rising zero crossing (same as angle(hilbert)).
"""
import math
import numpy as np
import scipy.signal as sg


def wrap(a):
    return (np.asarray(a) + np.pi) % (2 * np.pi) - np.pi


# ---------------------------------------------------------------- Guo et al. pipeline
def cheby_prefilter(x, fs, f0, half_bw=2.5, order=2, rp=0.5):
    """Causal Chebyshev-I bandpass (order=2 -> 4th-order bandpass), as in Guo et al. 2025."""
    sos = sg.cheby1(order, rp, [f0 - half_bw, f0 + half_bw], btype='bandpass', fs=fs, output='sos')
    return sg.sosfilt(sos, x), sos


def nro(s, fs, f0, alpha=10.0, mult=5.0):
    """Non-resonant oscillator (Rosenblum 2021 / Busch 2022): x'' + a x' + w^2 x = s,
    w = mult*nu.  Discretized exactly with first-order hold on the input."""
    nu = 2 * np.pi * f0
    w = mult * nu
    A = np.array([[0.0, 1.0], [-w * w, -alpha]])
    B = np.array([[0.0], [1.0]])
    C = np.eye(2)
    D = np.zeros((2, 1))
    sysd = sg.cont2discrete((A, B, C, D), 1.0 / fs, method='foh')
    _, y, _ = sg.dlsim(sysd, s.reshape(-1, 1))
    x, xd = y[:, 0], y[:, 1]
    psi = np.arctan2(-xd / nu, x)
    theta0 = math.atan2(alpha * nu, w * w - nu * nu)
    F = math.hypot(w * w - nu * nu, alpha * nu)
    return wrap(psi + theta0), F * np.hypot(x, xd / nu)


# ---------------------------------------------------------------- OscillTrack (LMS linear combiner)
def oscilltrack(s, fs, fc, gamma):
    """McNamara et al. 2022 OscillTrack: fixed-frequency sin/cos references, LMS weight update.
    Phase at sample n uses weights from samples < n (a-priori estimate)."""
    n = len(s)
    ph = np.empty(n)
    amp = np.empty(n)
    a = b = 0.0
    dth = 2 * math.pi * fc / fs
    for i in range(n):
        th = dth * i
        sn, cn = math.sin(th), math.cos(th)
        re = a * sn + b * cn
        im = b * sn - a * cn
        ph[i] = math.atan2(im, re)
        amp[i] = math.hypot(re, im)
        e = s[i] - re
        a += gamma * e * sn
        b += gamma * e * cn
    return ph, amp


# ---------------------------------------------------------------- SOGI / SOGI-FLL (grid sync)
def sogi_fll(v, fs, f0, k, gamma_fll=0.0, disc='tustin_pw', fmin=12.0, fmax=34.0,
             amp_floor=0.0, f_init=None):
    """Second-order generalized integrator quadrature generator with optional normalized FLL
    (Rodriguez et al. 2011).  v' = D(s) v, qv' = Q(s) v with
        D = k w s / (s^2 + k w s + w^2),   Q = k w^2 / (s^2 + k w s + w^2).
    disc: 'euler' (forward Euler, common embedded code) or 'tustin_pw' (trapezoidal with the
    resonance pre-warped to the current w)."""
    T = 1.0 / fs
    w = 2 * math.pi * (f0 if f_init is None else f_init)
    x1 = x2 = 0.0
    vprev = 0.0
    n = len(v)
    ph = np.empty(n)
    fr = np.empty(n)
    amp = np.empty(n)
    wmin, wmax = 2 * math.pi * fmin, 2 * math.pi * fmax
    floor2 = amp_floor * amp_floor
    for i in range(n):
        vi = v[i]
        if disc == 'euler':
            e = vi - x1
            d1 = w * (k * e - x2)
            d2 = w * x1
            x1 += T * d1
            x2 += T * d2
        else:
            wp = (2.0 / T) * math.tan(w * T / 2.0)
            h = wp * T / 2.0
            kh = k * h
            # rhs = (I + A T/2) x + B T/2 (v[n] + v[n-1])
            r1 = (1 - kh) * x1 - h * x2 + kh * (vi + vprev)
            r2 = h * x1 + x2
            det = (1 + kh) + h * h
            x1, x2 = (r1 - h * r2) / det, (h * r1 + (1 + kh) * r2) / det
        e = vi - x1
        if gamma_fll > 0.0:
            p = x1 * x1 + x2 * x2
            if p < floor2:
                p = floor2
            if p > 0:
                dw = -gamma_fll * (k * w / p) * e * x2
                w += T * dw
                if w < wmin:
                    w = wmin
                elif w > wmax:
                    w = wmax
        ph[i] = math.atan2(x2, x1)
        fr[i] = w / (2 * math.pi)
        amp[i] = math.hypot(x1, x2)
        vprev = vi
    return ph, fr, amp


# ---------------------------------------------------------------- endpoint-corrected Hilbert
def echt(x, fs, f0, win_s=0.256, order=2, bw_ratio=0.5, chunk=20000):
    """Schreglmann et al. 2021 ecHT: FFT of the last N samples, analytic spectrum, multiply by a
    causal Butterworth bandpass response, IFFT, take the last sample."""
    N = int(round(win_s * fs))
    lo, hi = f0 * (1 - bw_ratio / 2), f0 * (1 + bw_ratio / 2)
    b, a = sg.butter(order, [lo, hi], btype='bandpass', fs=fs)
    freqs = np.fft.fftfreq(N, 1.0 / fs)
    _, H = sg.freqz(b, a, worN=np.abs(freqs), fs=fs)
    mask = np.zeros(N)
    mask[0] = 1.0
    mask[1:(N + 1) // 2] = 2.0
    if N % 2 == 0:
        mask[N // 2] = 1.0
    G = mask * H
    ph = np.full(len(x), np.nan)
    amp = np.full(len(x), np.nan)
    W = np.lib.stride_tricks.sliding_window_view(x, N)
    for s0 in range(0, W.shape[0], chunk):
        blk = W[s0:s0 + chunk]
        y = np.fft.ifft(np.fft.fft(blk, axis=1) * G, axis=1)[:, -1]
        ph[s0 + N - 1:s0 + N - 1 + len(y)] = np.angle(y)
        amp[s0 + N - 1:s0 + N - 1 + len(y)] = np.abs(y)
    return ph, amp


# ---------------------------------------------------------------- zero-crossing (CorTec-like)
def zero_crossing(x, fs, f0, half_bw=5.0, nper=3, fmin=12.0, fmax=34.0):
    """2nd-order Butterworth bandpass, rising zero crossings mark phase -pi/2, phase advanced
    linearly using the mean of the last `nper` periods."""
    sos = sg.butter(2, [f0 - half_bw, f0 + half_bw], btype='bandpass', fs=fs, output='sos')
    y = sg.sosfilt(sos, x)
    n = len(y)
    ph = np.full(n, np.nan)
    last_zc = None
    periods = []
    Tdef = 1.0 / f0
    for i in range(1, n):
        if y[i - 1] < 0 <= y[i]:
            tz = (i - 1 + (-y[i - 1]) / (y[i] - y[i - 1])) / fs  # interpolated crossing time
            if last_zc is not None:
                P = tz - last_zc
                if 1.0 / fmax <= P <= 1.0 / fmin:
                    periods.append(P)
                    periods = periods[-nper:]
            last_zc = tz
        if last_zc is not None:
            Tm = np.mean(periods) if periods else Tdef
            ph[i] = -np.pi / 2 + 2 * np.pi * (i / fs - last_zc) / Tm
    return wrap(ph)
