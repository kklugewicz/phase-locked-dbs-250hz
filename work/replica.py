"""Sample-exact Python replica of the PLDBS Simulink closed loop (for the step-5 variants that the
Simulink model cannot express without rewiring: sub-sample pulse times, pulse-time-matched artifact,
causal amplitude gating, every-k-th-cycle delivery, other front ends, frequency-scaled patients).

Wiring copied from SimulnkModel/Estimationdataset1.slx (Elliot's model, as rebuilt by build_model):
  clean[n] --+--> root Filter (bandpass) --> simout (reference only)
             +--> Add(+artifact[n]) --> Kalman (AR(2), blanking after each stim) --> Filter1 (same
                  bandpass) = kalBP[n] --> NRO phase device (x''+2*5 x'+om0^2 x = u, om0 = 5 nu,
                  nu = 2 pi 22, exact 3-point solution with u[n-2], u[n-1], u[n]) --> phase[n]
                  NRO amplitude device (same, damping 2*40) --> amp[n]
  phase[n] --> trigger chart(input, previous = stim[n]) --> out[n] --> Delay5 --> stim[n+1]
  stim[n] --> Kalman (start = n, blank n+1 .. n+width-1) and artifact generator (template rows 2..L-1
              on samples n+1 .. n+L-2; row 1 is zero; a new pulse restarts the template)
Each stage is checked against the Simulink signals of the step-3 runs (validate_replica.py).
"""
import cmath
import math

import numpy as np

TWO_PI = 2 * math.pi


def wrap(x):
    return math.atan2(math.sin(x), math.cos(x))      # = MATLAB angle(exp(1i*x))


# ----------------------------------------------------------------------------- NRO
def exsol_coefs(om0, alpha, fs):
    dl = 1.0 / fs
    eta2 = om0 * om0 - alpha * alpha
    eta = math.sqrt(eta2)
    eetadel = cmath.exp(1j * eta * dl)
    a = 1 / eetadel
    ealdel = math.exp(alpha * dl)
    I1 = 1j * (a - 1) / eta
    I2 = (a * (1 + 1j * eta * dl) - 1) / eta2
    I3 = (a * (dl * eta * (2 + 1j * dl * eta) - 2j) + 2j) / eta2 / eta
    C1 = (I3 - I2 * dl) / 2 / dl ** 2 / ealdel
    C2 = I1 - I3 / dl ** 2
    C3 = ealdel * (I2 * dl + I3) / 2 / dl ** 2
    return C1, C2, C3, eetadel, ealdel, eta


class NRODevice:
    """One non-resonant oscillator 'device' (phase: damping half-width 5; amplitude: 40)."""

    def __init__(self, fs, f_nu=22.0, alpha_half=5.0, mult=5.0):
        self.nu = TWO_PI * f_nu
        self.om0 = mult * self.nu
        self.alpha = alpha_half
        self.C1, self.C2, self.C3, self.eetadel, self.ealdel, self.eta = exsol_coefs(self.om0, alpha_half, fs)
        self.x = 0.0
        self.xd = 0.0
        self.u1 = 0.0     # u[n-1]  (Delay1, IC 0)
        self.u2 = 0.0     # u[n-2]  (Delay, length 2, IC 0)

    def step(self, snew):
        x, xd, al, eta = self.x, self.xd, self.alpha, self.eta
        A = x - 1j * (xd + al * x) / eta
        A = A - 1j * (self.C1 * self.u2 + self.C2 * self.u1 + self.C3 * snew) / eta
        d = A * self.eetadel
        y = d.real
        yd = (1j * eta * (d - d.conjugate()) / 2).real
        self.x = y / self.ealdel
        self.xd = (yd - al * y) / self.ealdel
        self.u2, self.u1 = self.u1, snew
        return self.x, self.xd


# ----------------------------------------------------------------------------- bandpass
class DF2Cascade:
    """FilterWizard structure: per section w = (s*in - a2*d1) - a3*d2 ; out = w - d2 (num [1 0 -1]).
    Also used for any other SOS (general numerator) when b is given."""

    def __init__(self, a2, a3, s, b=None, g_out=1.0):
        self.a2, self.a3, self.s = list(a2), list(a3), list(s)
        self.b = b
        self.g_out = g_out
        self.d1 = [0.0] * len(a2)
        self.d2 = [0.0] * len(a2)

    def step(self, x):
        for k in range(len(self.a2)):
            w = (self.s[k] * x - self.a2[k] * self.d1[k]) - self.a3[k] * self.d2[k]
            if self.b is None:
                y = w - self.d2[k]
            else:
                b0, b1, b2 = self.b[k]
                y = b0 * w + b1 * self.d1[k] + b2 * self.d2[k]
            self.d2[k] = self.d1[k]
            self.d1[k] = w
            x = y
        return x * self.g_out


class DF2TCascade:
    """MATLAB filter()-style DF2T biquads (used by build_variant.m's SOS MATLAB Function)."""

    def __init__(self, sos, g):
        self.sos = [list(r) for r in sos]
        self.g = g
        self.z = [[0.0, 0.0] for _ in self.sos]

    def step(self, u):
        x = self.g * u
        for k, r in enumerate(self.sos):
            z = self.z[k]
            yk = r[0] * x + z[0]
            z[0] = r[1] * x - r[4] * yk + z[1]
            z[1] = r[2] * x - r[5] * yk
            x = yk
        return x


# ----------------------------------------------------------------------------- Kalman
class Kalman:
    def __init__(self, A, width, sigmaE=0.025, sigmaT=0.1, sigmaV=0.25):
        self.a1, self.a2 = A
        self.width = width
        self.Qe = (sigmaE, sigmaE)
        self.Qt = (sigmaE, sigmaT)
        self.RIn = sigmaV * 60000000
        self.time = 0.0
        self.start = 0.0
        self.fixed = 0.0
        self.X = (0.0, 0.0)
        self.P = (0.0, 0.0, 0.0, 0.0)    # p11 p12 p21 p22

    def step(self, current, stimu):
        if stimu == 1:
            self.start = self.time
            self.fixed = self.time + self.width
        if self.time > self.start and self.time < self.fixed:
            Q, R = self.Qt, self.RIn
        else:
            Q, R = self.Qe, 0.0
        a1, a2 = self.a1, self.a2
        X1, X2 = self.X
        xt1 = a1 * X1 + a2 * X2
        xt2 = X1
        p11, p12, p21, p22 = self.P
        # A P A' with A = [a1 a2; 1 0]
        ap11 = a1 * p11 + a2 * p21
        ap12 = a1 * p12 + a2 * p22
        ap21 = p11
        ap22 = p12
        P11 = ap11 * a1 + ap12 * a2 + Q[0]
        P12 = ap11
        P21 = ap21 * a1 + ap22 * a2
        P22 = ap21 + Q[1]
        S = P11 + R
        inv = 1.0 / S if S != 0 else 0.0                  # pinv of a nonzero scalar
        k1 = P11 * inv
        k2 = P21 * inv
        eps = current - xt1
        xh1 = xt1 + k1 * eps
        xh2 = xt2 + k2 * eps
        self.X = (xh1, xh2)
        # P - K H P  (H P = first row of P)
        self.P = (P11 - k1 * P11, P12 - k1 * P12, P21 - k2 * P11, P22 - k2 * P12)
        self.time += 1.0
        return xh1


# ----------------------------------------------------------------------------- trigger rules
class Trigger:
    """kind: 'shipped' (|phi - T| < 0.02 rad window, no wrap), 'nearest', 'predict' (1-sample lead),
    'scheduled' (sub-sample: fire at n if the target crossing is predicted inside (n+1, n+2],
    pulse placed at the predicted crossing time). Returns (out, tau) where tau = pulse time after
    the decision sample, in samples (1 for the sample-locked rules)."""

    def __init__(self, kind, target, fs, f0=22.0):
        self.kind, self.T, self.fs, self.f0 = kind, target, fs, f0
        self.last = None
        self.lock = 0

    def step(self, phi, previous):
        if self.kind == 'shipped':
            out = 1 if (previous == 0 and phi > self.T - 0.02 and phi < self.T + 0.02) else 0
            return out, 1.0
        if self.last is None:
            self.last = phi
            self.lock = 0
        dphi = wrap(phi - self.last)
        if dphi <= 0 or dphi > math.pi / 2:
            dphi = TWO_PI * self.f0 / self.fs
        out, tau = 0, 1.0
        if self.kind in ('nearest', 'predict'):
            err = wrap(self.T - phi) - (1 if self.kind == 'predict' else 0) * dphi
            if self.lock > 0:
                self.lock -= 1
            elif previous == 0 and err > -dphi / 2 and err <= dphi / 2:
                out = 1
                self.lock = round_half_away(0.5 * self.fs / self.f0)
        elif self.kind == 'scheduled':
            tau_c = wrap(self.T - phi) / dphi           # samples until the target crossing
            if self.lock > 0:
                self.lock -= 1
            elif previous == 0 and 1.0 < tau_c <= 2.0:
                out, tau = 1, tau_c
                self.lock = round_half_away(0.5 * self.fs / self.f0)
        else:
            raise ValueError(self.kind)
        self.last = phi
        return out, tau


def round_half_away(x):
    return int(math.floor(abs(x) + 0.5)) * (1 if x >= 0 else -1)


def round_half_away_np(x):
    return np.sign(x) * np.floor(np.abs(x) + 0.5)


# ----------------------------------------------------------------------------- artifact
class ModelGenerator:
    """Elliot's Stimulation Genarator exactly: on stim[n] == 1 the template restarts; samples
    n+1 .. n+L-2 get rows 2 .. L-1 of the column drawn at n (row 1, zero, plays at n)."""

    def __init__(self, T, columns):
        self.T = np.asarray(T, float)
        self.L = self.T.shape[0]
        self.cols = list(columns)            # 0-based column per pulse, in pulse order
        self.k = 0
        self.index = 1                       # Delay4 IC 1
        self.cur = np.zeros(self.L)          # Memory output (column drawn at the last enable, 1 sample late)
        self.es = np.zeros(self.L)           # enabled-subsystem output (held)

    def step(self, stim):
        stimulation = self.cur
        if stim == 1:
            self.es = self.T[:, self.cols[self.k % len(self.cols)]]
            self.k += 1
            self.index = 1
        if self.index < self.L:
            point = stimulation[self.index - 1]
            self.index += 1
        else:
            point = 0.0
        self.cur = self.es                   # Memory: next sample sees this sample's ES output
        return point


class ContGenerator:
    """Physical generator for the variants: a pulse at fractional sample time tp adds
    Tc(m - tp) to every later sample m (superposition), Tc = the 4096 Hz template through the
    front end, read at elapsed time (m - tp)/fs; zero before the pulse and after maxlen samples."""

    def __init__(self, bank_fn, ncols, rng, maxlen):
        self.bank_fn, self.ncols, self.rng, self.maxlen = bank_fn, ncols, rng, maxlen
        self.active = []                     # (tp, col)

    def add(self, tp, col=None):
        if col is None:
            col = int(self.rng.integers(self.ncols))
        self.active.append((tp, col))
        return col

    def value(self, m):
        v = 0.0
        keep = []
        for tp, col in self.active:
            e = m - tp
            if e < 0:
                keep.append((tp, col))
                continue
            if e < self.maxlen:
                v += self.bank_fn(e, col)
                keep.append((tp, col))
        self.active = keep
        return v


# ----------------------------------------------------------------------------- closed loop
def run_closed_loop(clean, fs, bp_factory, kal_A, kal_width, target, trigger='predict', f0=22.0, nu_f=22.0,
                    gen=None, gen_mode='model', pulse_offset='flag', every_k=1, gate_thr=None, rng=None,
                    record=True, alpha_scale=1.0):
    """clean[n]: model input at sample n (time n/fs). Returns dict with stim flags (sample index of
    the Delay5 output), physical pulse times (fractional samples), phase, amp, kal, kalBP, artifact.
    gen_mode 'model': ModelGenerator (needs gen); 'cont': ContGenerator (needs gen); 'off': none.
    pulse_offset: 'flag' pulse at the flag sample; 'random' pulse at flag + U[0,1) samples
    (stimulator asynchronous to the ADC); with trigger='scheduled' the pulse goes at the predicted
    crossing. every_k: deliver every k-th trigger. gate_thr: deliver only if the causal NRO amplitude
    at the decision sample exceeds it (skipped triggers leave no artifact and no blanking).
    alpha_scale: multiplies both NRO dampings (5 and 40 rad/s), for time-scaled patients (default 1 =
    the model as built)."""
    N = len(clean)
    bp = bp_factory()
    kal = Kalman(kal_A, kal_width)
    ph_dev = NRODevice(fs, nu_f, 5.0 * alpha_scale)
    am_dev = NRODevice(fs, nu_f, 40.0 * alpha_scale)
    nu = ph_dev.nu
    alpha_a = 80.0 * alpha_scale
    factor = math.sqrt((am_dev.om0 ** 2 - nu * nu) ** 2 + (alpha_a * nu) ** 2)
    trg = Trigger(trigger, target, fs, f0)
    if rng is None:
        rng = np.random.default_rng(0)
    out_prev = 0                # Delay5 state
    pending_tp = None           # physical time of the pulse flagged at the next sample
    count = 0
    flags, tps, decisions = [], [], []
    rec = {k: np.zeros(N) for k in ('phase', 'amp', 'kal', 'kalBP', 'art')} if record else None
    for n in range(N):
        stim = out_prev
        if stim == 1:
            flags.append(n)
            tps.append(pending_tp)
            if gen_mode == 'cont':
                gen.add(pending_tp)
        if gen_mode == 'model':
            a = gen.step(stim)
        elif gen_mode == 'cont':
            a = gen.value(n)
        else:
            a = 0.0
        k = kal.step(clean[n] + a, stim)
        y = bp.step(k)
        x, xd = ph_dev.step(y)
        phase = math.atan2(-(xd / nu), x)
        xa, xda = am_dev.step(y)
        z = xda / nu
        amp = factor * math.sqrt(z * z + xa * xa)
        o, tau = trg.step(phase, stim)
        if o == 1:
            count += 1
            deliver = (count % every_k == 0) if every_k > 1 else True
            if gate_thr is not None and amp <= gate_thr:
                deliver = False
            decisions.append((n, deliver))
            if deliver:
                if trigger == 'scheduled':
                    pending_tp = n + tau
                elif pulse_offset == 'random':
                    pending_tp = n + 1 + float(rng.random())
                else:
                    pending_tp = float(n + 1)
            else:
                o = 0
        out_prev = o
        if record:
            rec['phase'][n] = phase
            rec['amp'][n] = amp
            rec['kal'][n] = k
            rec['kalBP'][n] = y
            rec['art'][n] = a
    res = dict(flags=np.array(flags, int), tp=np.array(tps, float), decisions=decisions)
    if record:
        res.update(rec)
    return res


# ----------------------------------------------------------------------------- model parameters
def read_model_params(slx_path):
    """FilterWizard gains (both FilterWizards carry the same ones), Kalman A and width, trigger
    script, 250/4096 templates, read from a model file built by build_model / build_variant."""
    import html
    import re
    import zipfile
    z = zipfile.ZipFile(slx_path)
    gains = {}
    scripts = []
    for n in z.namelist():
        if not n.endswith('.xml'):
            continue
        s = z.read(n).decode('utf-8', 'replace')
        for m in re.finditer(r'<Block BlockType="Gain" Name="([^"]+)" SID="[^"]+">(.*?)</Block>', s, re.S):
            nm = html.unescape(m.group(1))
            g = re.search(r'<P Name="Gain">([^<]*)</P>', m.group(2))
            if re.fullmatch(r'(a\(2\)|a\(3\)|s)\(\d\)', nm) and g:
                gains.setdefault(nm, set()).add(float(g.group(1)))
        for m in re.finditer(r'<P Name="script">(.*?)</P>', s, re.S):
            scripts.append(html.unescape(m.group(1)))
    out = {}
    if gains:
        assert all(len(v) == 1 for v in gains.values()), 'FilterWizard gains differ between the two filters'
        out['a2'] = [gains[f'a(2)({k})'].pop() for k in range(1, 6)]
        out['a3'] = [gains[f'a(3)({k})'].pop() for k in range(1, 6)]
        out['s'] = [gains[f's({k})'].pop() for k in range(1, 6)]
    for sc in scripts:
        m = re.search(r'A = \[([-\d.eE+]+),([-\d.eE+]+);1,0\];', sc)
        if m and 'KalmanFilter' not in sc:
            out['kal_A'] = (float(m.group(1)), float(m.group(2)))
            w = re.search(r'width = floor\(([\d.]+)\*10\^-3\*fs\);', sc)
            f = re.search(r'fs = (\d+);', sc)
            out['kal_width_ms'] = float(w.group(1)); out['kal_fs'] = int(f.group(1))
        if 'function Stimulation = Generator' in sc:
            body = re.search(r'Stimulation\s*=\s*\[(.*?)\];', sc, re.S).group(1)
            rows = [r for r in body.split(';') if r.strip()]
            out['templates'] = np.array([[float(v) for v in r.split()] for r in rows])
        if 'function out  = fcn(input,previous)' in sc:
            out['trigger_script'] = sc
    return out
