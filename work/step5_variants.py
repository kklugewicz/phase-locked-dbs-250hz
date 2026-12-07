"""Step 5 on the validated Python replica of Elliot's closed loop (replica.py reproduces Simulink pulse
for pulse in every step-1/3 condition, with and without artifact, 250 and 4096 Hz).

Protocol for every configuration (8 targets = all multiples of 45 deg, zero-phase truth as in step 1):
  pass A : aim at the intended target over the whole window; the FIRST-half pulses (2 s .. split) give
           one offset b1 (circular mean of their truth errors) and the causal-gate threshold (75th
           percentile of the causal NRO amplitude over 2 s .. split, pooled over the 8 runs)
  pass A': only for closed-loop gated configs: pass A again, gated with that threshold -> b1
  pass B : aim at (target - b1), gated if the config is, fresh random draws; only the SECOND half
           (split .. end) is scored: signed bias, circular SD, % within +/-45 and +/-90 deg, pulses/s,
           plus the oracle-gated subset (truth envelope > its first-half 75th percentile = pilot's gate)
Nothing from the second half enters b1 or any threshold. Each pass uses its own random seed.
Scenarios: dataset1 (22.5 Hz beta, 60 s, split 31 s, exactly the model's data); dataset1 time-scaled
so the beta peak sits at 25 and 30 Hz (every time constant of the model scaled with it; artifact
and blanking stay in ms); second patient (ds004998 sub-6m9kB5, med off, rest: R1-2 and L2-3, from
122 s of the recording to its end, 164 s of data, split at 83 s; see scenario()).
Usage: python -I step5_variants.py <work dir> <results dir> <experiment ...>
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
import replica as rp  # noqa: E402

FS0 = 4096
TARGETS_DEG = [90, 135, 180, -135, -90, -45, 0, 45]
W = Path(sys.argv[1])
RES = Path(sys.argv[2])
SM = W / 'pldbs_run' / 'SimulnkModel'
OUT = RES / 'step5'
OUT.mkdir(parents=True, exist_ok=True)


def wrapd(x):
    return (np.asarray(x, float) + 180.0) % 360.0 - 180.0


def cmean(e):
    z = np.mean(np.exp(1j * np.radians(np.asarray(e, float))))
    return float(np.degrees(np.angle(z))), float(abs(z))


def stats(e):
    e = np.asarray(e, float)
    if len(e) < 5:
        return dict(n=len(e), signed=np.nan, sd=np.nan, acc45=np.nan, acc90=np.nan)
    b, R = cmean(e)
    a = np.abs(e)
    return dict(n=len(e), signed=b, sd=float(np.degrees(np.sqrt(-2 * np.log(R)))),
                acc45=float(np.mean(a < 45) * 100), acc90=float(np.mean(a < 90) * 100))


def interp_c(arr, pos):
    x = np.arange(len(arr), dtype=float)
    return np.interp(pos, x, arr.real) + 1j * np.interp(pos, x, arr.imag)


def mfiltfilt(b, a, x):
    return sg.filtfilt(b, a, x, padtype='odd', padlen=3 * (max(len(a), len(b)) - 1))   # MATLAB padding


# ------------------------------------------------------------------ truth (eval_phase recipe)
def truth(x, fpk, hb):
    """x: rows k (0-based) <-> (k+1)/4096 s. Returns the analytic zero-phase beta signal, same rows."""
    b, a = sg.butter(2, 2 / (FS0 / 2), 'high')
    x0 = mfiltfilt(b, a, x)
    b, a = sg.butter(2, [(fpk - hb) / (FS0 / 2), (fpk + hb) / (FS0 / 2)], 'bandpass')
    return sg.hilbert(mfiltfilt(b, a, x0))


def beta_peak(x, t0, t1, lo=13.0, hi=30.0):
    """eval_phase / build_lo4 recipe: 2 Hz high-pass, Welch 2 s Hamming, peak in 13-30 Hz (for a
    time-scaled copy the search band is scaled with it: 13c-30c Hz)."""
    b, a = sg.butter(2, 2 / (FS0 / 2), 'high')
    x0 = mfiltfilt(b, a, x)
    seg = x0[int(t0 * FS0) - 1:int(t1 * FS0)]
    f, P = sg.welch(seg, fs=FS0, window=sg.windows.hamming(2 * FS0, sym=True), noverlap=FS0, nfft=2 * FS0, detrend=False)
    s = (f >= lo - 1e-9) & (f <= hi + 1e-9)
    return float(f[s][np.argmax(P[s])])


def beta_peak_ap(x, t0, t1):
    """pilot/psd.py recipe, 1/f-corrected: Welch 2 s Hann, straight-line fit of log PSD vs log f over
    3-45 Hz outside 12-32 Hz, peak = largest PSD/aperiodic ratio in 12-32 Hz. Used for the second
    patient, whose plain 13-30 Hz maximum sits on the 1/f edge (13.0 Hz) instead of the beta bump."""
    seg = x[int(t0 * FS0) - 1:int(t1 * FS0)]
    f, P = sg.welch(seg - seg.mean(), fs=FS0, nperseg=2 * FS0)
    m = (f >= 3) & (f <= 45) & ~((f >= 12) & (f <= 32))
    p = np.polyfit(np.log10(f[m]), np.log10(P[m]), 1)
    b = (f >= 12) & (f <= 32)
    r = P[b] / 10 ** np.polyval(p, np.log10(f[b]))
    return float(f[b][np.argmax(r)])


# ------------------------------------------------------------------ front ends
def frontend(x, kind):
    if kind == 'none':
        return np.asarray(x, float)
    if kind == 'model':        # build_model 'causal': butter(4, 100 Hz) applied with filter()
        b, a = sg.butter(4, 100 / (FS0 / 2))
        return sg.lfilter(b, a, x)
    if kind in ('percept', 'percept_hp'):
        # review: Percept-style front end = two 1st-order 100 Hz low-passes (anti-alias), then 250 Hz;
        # 'percept_hp' adds the pilot's two 1st-order 1 Hz high-passes (pilot implant_frontend)
        bl, al = sg.butter(1, 100.0, 'lowpass', fs=FS0)
        y = np.asarray(x, float)
        if kind == 'percept_hp':
            bh, ah = sg.butter(1, 1.0, 'highpass', fs=FS0)
            y = sg.lfilter(bh, ah, sg.lfilter(bh, ah, y))
        return sg.lfilter(bl, al, sg.lfilter(bl, al, y))
    raise ValueError(kind)


def device_input(xfe, fs):
    """model sample n (0-based) <-> n/fs; rows at n/fs for n >= 1 sampled from rows k <-> (k+1)/4096;
    n = 0 is extrapolated like Simulink's From Workspace"""
    if fs == FS0:
        rows = np.asarray(xfe, float)
    else:
        n = np.arange(1, int(np.floor(len(xfe) * fs / FS0)) + 1)
        rows = np.interp(n / fs, (np.arange(len(xfe)) + 1) / FS0, xfe)
    return np.concatenate([[2 * rows[0] - rows[1]], rows])


# ------------------------------------------------------------------ model pieces
P250 = rp.read_model_params(SM / 'Estimationdataset1_fs250_nearest.slx')
P4096 = rp.read_model_params(SM / 'Estimationdataset1_fs4096_nearest.slx')
PARAMS = {250: P250, FS0: P4096}
T0 = np.asarray(P4096['templates'], float)          # 4096 Hz artifact templates (rows from the pulse onset)
LO4 = sio.loadmat(W / 'lo4_info.mat', squeeze_me=True, struct_as_record=False) if (W / 'lo4_info.mat').exists() else None


def kal_A(fs, c):
    a1, a2 = PARAMS[fs]['kal_A']
    if c == 1:
        return (a1, a2)
    p = np.roots([1, -a1, -a2])[0]
    r, th = abs(p), abs(np.angle(p))
    return (2 * r ** c * math.cos(c * th), -r ** (2 * c))


def bandpass_factory(kind, fs, sc):
    if kind == 'cheby10':
        if sc['c'] == 1:
            P = PARAMS[fs]
            return lambda: rp.DF2Cascade(P['a2'], P['a3'], P['s'])              # the model's FilterWizard
        sos = sg.cheby1(5, 1, [18 * sc['c'], 24 * sc['c']], btype='bandpass', fs=fs, output='sos')
        return lambda: rp.DF2TCascade(sos, 1.0)
    if kind.startswith('lo4@'):                              # sensitivity only: lo4 centred at a given fc
        fc = float(kind[4:])
        z, p, k = sg.cheby1(2, 0.5, [fc - sc['hb_dev'], fc + sc['hb_dev']], btype='bandpass', fs=fs, output='zpk')
        sos = sg.zpk2sos(z, p, k)
        return lambda: rp.DF2TCascade(sos, 1.0)
    if kind == 'lo4':
        if sc['name'] == 'dataset1':
            it = [i for i in np.atleast_1d(LO4['info']) if int(i.fs) == fs][0]          # the Simulink lo4 models' SOS
            sos, g = np.atleast_2d(it.sos), float(it.g)
            return lambda: rp.DF2TCascade(sos, g)
        z, p, k = sg.cheby1(2, 0.5, [sc['fc'] - sc['hb_dev'], sc['fc'] + sc['hb_dev']], btype='bandpass', fs=fs, output='zpk')
        sos = sg.zpk2sos(z, p, k)
        return lambda: rp.DF2TCascade(sos, 1.0)
    raise ValueError(kind)


class Bank:
    """4096 Hz templates through a front end, read at elapsed model samples e (fractional)"""

    def __init__(self, fe, fs, pad_s=1.5):
        X = np.vstack([T0, np.zeros((int(pad_s * FS0), T0.shape[1]))])
        Y = np.column_stack([frontend(X[:, j], fe) for j in range(X.shape[1])])
        m = np.abs(Y).max(axis=1)
        last = int(np.nonzero(m > 1e-5 * m.max())[0][-1]) + 2      # drop the negligible tail (speed)
        Y = Y[:last]
        self.T = [list(Y[:, j]) for j in range(Y.shape[1])]
        self.L = Y.shape[0]
        self.r = FS0 / fs
        self.ncols = X.shape[1]
        self.maxlen = (self.L - 2) / self.r

    def __call__(self, e, col):
        pos = e * self.r
        i = int(pos)
        if i + 1 >= self.L:
            return 0.0
        T = self.T[col]
        return T[i] + (pos - i) * (T[i + 1] - T[i])


# ------------------------------------------------------------------ scenarios
_SC = {}
P2_START = 122.0      # s into the second patient's recording (see scenario)


def scenario(name):
    if name in _SC:
        return _SC[name]
    raw = sio.loadmat(SM / 'dataset1.mat')['rawNot']
    assert abs(raw[0, 0] - 1 / FS0) < 1e-12
    x1 = raw[:, 1].astype(float)
    if name == 'dataset1':
        x, c, T_end, split = x1, 1.0, 60.0, 31.0
        fpk = beta_peak(x, 2, 62)
        hb, fc, hb_dev = 2.5, float(LO4['fc']) if LO4 is not None else beta_peak(x[:31 * FS0], 2, 31), 2.5
    elif name.startswith('scaled'):
        f_new = float(name[len('scaled'):])
        c = f_new / 22.5
        up, down = {25.0: (9, 10), 30.0: (3, 4)}[f_new]
        assert abs(down / up - c) < 1e-12
        x = sg.resample_poly(x1, up, down)        # same samples read faster: every frequency x c
        T_end, split = 60.0, 31.0
        fpk = beta_peak(x, 2, 62, 13 * c, 30 * c)
        hb, hb_dev = 2.5 * c, 2.5 * c              # pilot highbeta.py keeps the relative bandwidth
        fc = beta_peak(x[:int(split * FS0)], 2, split, 13 * c, 30 * c)
    elif name in ('patient2', 'patient2L', 'patient2_16'):
        # ds004998 sub-6m9kB5, med off, rest; R1-2 (pilot's channel, 16.0 Hz) or L2-3 (15.5 Hz).
        # The recording's first ~2 min carry almost no beta peak (R1-2 peak/aperiodic ratio 1.1 over
        # 2-122 s vs 4.0 over 122-287 s), so the session is the beta-bearing part: 122 s to the end
        # (165 s), split in halves. The start was chosen only for beta being present; no device
        # parameter is fitted outside the first half.
        z = np.load(W.parent / 'data' / 'lfp_6m9kB5_medoff_rest_bipolar.npz')
        assert float(z['fs']) == 2000.0
        xr = z['L2_3' if name == 'patient2L' else 'R1_2'].astype(float)[int(P2_START * 2000):]
        x = sg.resample_poly(xr - xr.mean(), 256, 125)          # 2000 -> 4096 Hz
        T_end, split = 164.0, 83.0
        assert len(x) / FS0 > T_end
        fc = beta_peak_ap(x[:int(split * FS0)], 2, split)     # device tuning: first half only
        if name == 'patient2_16':
            fc = 16.0          # the pilot's band for R1-2, from the WHOLE recording (not leakage-free)
        # truth band = the band the device was tuned to. R1-2 has two beta peaks whose order flips
        # between halves (first half 22.0 Hz > 15.5 Hz, second half 16.0 > 21.5), so a whole-window
        # peak (16 Hz) would score a 22 Hz device against a different rhythm. L2-3: 15.5 Hz throughout.
        fpk = fc
        c = fc / 22.5
        hb, hb_dev = 2.5, 2.5                                   # pilot used +/-2.5 Hz on this patient
        # amplitude: match dataset1's first-half beta-band RMS (first half of each recording only)
        a1 = truth(x1, beta_peak(x1, 2, 62), 2.5)
        a2 = truth(x, fpk, hb)
        g = np.sqrt(np.mean(np.abs(a1[2 * FS0 - 1:31 * FS0]) ** 2) / np.mean(np.abs(a2[2 * FS0 - 1:int(split * FS0)]) ** 2))
        x = x * g
    else:
        raise ValueError(name)
    a_zp = truth(x, fpk, hb)
    gate = float(np.percentile(np.abs(a_zp[2 * FS0 - 1:int(split * FS0)]), 75))
    sc = dict(name=name, x=x, c=c, T_end=T_end, split=split, fpk=fpk, hb=hb, fc=fc, hb_dev=hb_dev, a_zp=a_zp, gate=gate,
              inputs={})
    _SC[name] = sc
    return sc


def get_input(sc, fe, fs):
    key = (fe, fs)
    if key not in sc['inputs']:
        if sc['name'] == 'dataset1' and fe == 'model' and fs == 250:
            d = sio.loadmat(SM / 'dataset1_fs250_causal.mat')['rawNot'][:, 1].astype(float)   # Simulink's input
            u = np.concatenate([[2 * d[0] - d[1]], d])
        elif sc['name'] == 'dataset1' and fe == 'none' and fs == FS0:
            u = np.concatenate([[2 * sc['x'][0] - sc['x'][1]], sc['x']])
        else:
            u = device_input(frontend(sc['x'], fe), fs)
        sc['inputs'][key] = u[:int(sc['T_end'] * fs) + 1]
    return sc['inputs'][key]


# ------------------------------------------------------------------ one run / one configuration
def run_one(sc, cfg, target_aim, target_int, gate_thr, seed):
    fs = cfg['fs']
    rng = np.random.default_rng(seed)
    gen, mode = None, 'off'
    if cfg['art'] == 'model':                               # Elliot's generator, sample-locked templates
        assert fs == 250 or fs == FS0
        T = np.asarray(PARAMS[fs]['templates'], float)
        gen, mode = rp.ModelGenerator(T, rng.integers(T.shape[1], size=20000)), 'model'
    elif cfg['art'] == 'cont':                              # physical generator through the front end
        bank = cfg['_bank']
        gen, mode = rp.ContGenerator(bank, bank.ncols, rng, bank.maxlen), 'cont'
    width = math.floor(cfg['width_ms'] * 1e-3 * fs)
    res = rp.run_closed_loop(get_input(sc, cfg['fe'], fs), fs, bandpass_factory(cfg['bp'], fs, sc), kal_A(fs, sc['c']), width,
                             target_aim, trigger=cfg['trigger'], f0=22.0 * sc['c'], nu_f=22.0 * sc['c'], gen=gen,
                             gen_mode=mode, pulse_offset=cfg.get('offset', 'flag'), every_k=cfg.get('k', 1),
                             gate_thr=gate_thr, rng=rng, record=True, alpha_scale=sc['c'])
    tp, fl = res['tp'], res['flags']
    keep = (tp >= 2 * fs) & (tp <= sc['T_end'] * fs)
    t = tp[keep] / fs
    a = interp_c(sc['a_zp'], t * FS0 - 1)                   # rows k <-> (k+1)/4096 s
    e = wrapd(np.degrees(np.angle(a)) - np.degrees(target_int))
    df = pd.DataFrame(dict(t=t, e=e, amp_zp=np.abs(a), amp_causal=res['amp'][fl[keep] - 1]))
    return df, res['amp']


def run_config(cfg, seed0):
    sc = scenario(cfg['scenario'])
    fs = cfg['fs']
    if cfg['art'] == 'cont':
        cfg['_bank'] = Bank(cfg['fe'], fs)
    split = sc['split']
    tg = [math.radians(d) for d in TARGETS_DEG]
    A = [run_one(sc, cfg, T, T, None, seed0 + i) for i, T in enumerate(tg)]
    first = np.concatenate([df[df.t < split].e.values for df, _ in A])
    b1, _ = cmean(first)
    thr = float(np.percentile(np.concatenate([amp[2 * fs:int(split * fs)] for _, amp in A]), 75))
    gate_thr = None
    thr_sense = np.nan
    if cfg.get('gate') == 'causal':
        # threshold = 75th percentile of the causal NRO amplitude over the FIRST half of a sensing-only
        # run (gate at +inf: no pulse, no artifact, no blanking), i.e. what a clinician would record
        # before switching stimulation on; the stimulating pass A inflates the amplitude via blanking
        _, amp_s = run_one(sc, cfg, tg[0], tg[0], np.inf, seed0 + 99)
        thr_sense = float(np.percentile(amp_s[2 * fs:int(split * fs)], 75))
        gate_thr = thr_sense
        Ag = [run_one(sc, cfg, T, T, gate_thr, seed0 + 100 + i) for i, T in enumerate(tg)]
        first = np.concatenate([df[df.t < split].e.values for df, _ in Ag])
        b1, _ = cmean(first)
    # first half, calibrated in-sample: used ONLY to choose among configurations (never reported as a result)
    s1 = stats(wrapd(first - b1))
    B = [run_one(sc, cfg, rp.wrap(T - math.radians(b1)), T, gate_thr, seed0 + 200 + i) for i, T in enumerate(tg)]
    test = pd.concat([df[df.t >= split] for df, _ in B])
    assert len(test) == 0 or test.t.min() >= split
    s = stats(test.e)
    o = stats(test[test.amp_zp > sc['gate']].e)
    cg = stats(test[test.amp_causal > thr].e)
    row = {k: v for k, v in cfg.items() if not k.startswith('_')}
    row.update(fpk=sc['fpk'], fc_device=sc['fc'], c=sc['c'], offset_first_half=b1, causal_thr=thr, causal_thr_sense=thr_sense,
               pulses_per_s=len(test) / len(tg) / (sc['T_end'] - split),
               **{f'all_{k}': v for k, v in s.items()}, **{f'oracle_{k}': v for k, v in o.items()},
               **{f'causalposthoc_{k}': v for k, v in cg.items()}, **{f'firsthalf_{k}': v for k, v in s1.items()})
    return row


# ------------------------------------------------------------------ experiments
def base(**kw):
    d = dict(scenario='dataset1', fs=250, bp='lo4', trigger='predict', fe='model', art='cont', offset='flag', k=1,
             gate=None, width_ms=28)
    d.update(kw)
    if d['fs'] == FS0:
        d.setdefault('fe', 'none')
        if d['fe'] == 'model':
            d['fe'] = 'none'
        if d['width_ms'] == 28:
            d['width_ms'] = 12
    if d['art'] == 'off' and 'width_ms' not in kw:
        d['width_ms'] = 12                                   # the model's default window (noart models)
    return d


def devices():
    """the configurations compared in E3-E5: Elliot's 4096 Hz design and the two 250 Hz configurations
    chosen by step5_select.py from first-half data only (sync = pulse locked to the ADC sample,
    async = sub-sample pulse timing)"""
    b = json.loads((OUT / 'best_250.json').read_text())
    keys = ('trigger', 'fe', 'offset', 'k', 'width_ms')
    return [('ref4096', FS0, dict(trigger='nearest', fe='none')),
            ('sync250', 250, {k: b['sync'][k] for k in keys}),
            ('async250', 250, {k: b['async'][k] for k in keys})]


def b250(B, art):
    d = dict(B)
    if art == 'off':
        d.pop('width_ms', None)                              # no artifact: the model's default window
    return d


def experiments(name):
    E = []
    if name == 'E0_protocol':
        # the replica protocol on Elliot's own setup (cheby10, model generator): must match step 2's
        # closed loop exactly without artifact (deterministic), statistically with it
        for trig in ('nearest', 'predict'):
            E.append(base(bp='cheby10', trigger=trig, art='off'))
            E.append(base(bp='cheby10', trigger=trig, art='model'))
        E.append(base(bp='cheby10', trigger='nearest', fs=FS0, art='off'))
    elif name == 'E1_scheduling':
        for bp in ('cheby10', 'lo4'):
            for art in ('off', 'cont'):
                E.append(base(bp=bp, fs=FS0, trigger='nearest', art=art))
                for trig in ('nearest', 'predict', 'scheduled'):
                    E.append(base(bp=bp, trigger=trig, art=art))
    elif name == 'E2_artifact':
        for trig in ('predict', 'scheduled'):
            for fe in ('model', 'percept', 'percept_hp'):
                for off in (('flag', 'random') if trig == 'predict' else ('flag',)):
                    for k in (1, 2, 3):
                        for w in (28, 12):
                            E.append(base(trigger=trig, fe=fe, offset=off, k=k, width_ms=w))
    elif name == 'E2b_window':
        # the Kalman window is counted in samples from the flag sample, so a pulse placed u samples
        # after it (random offset, scheduled) gets only (width - u) samples of blanking: with 12 ms
        # (3 samples) the first unblanked sample comes 8-12 ms after the pulse instead of 12 ms.
        # 16 and 20 ms windows give at least 12 and 16 ms after every pulse. Percept-style front end.
        for trig, off in (('predict', 'flag'), ('predict', 'random'), ('scheduled', 'flag')):
            for k in (1, 2, 3):
                for w in (16, 20):
                    E.append(base(trigger=trig, fe='percept', offset=off, k=k, width_ms=w))
    elif name == 'E3_gating':
        for lab, fs, B in devices():
            for art in ('off', 'cont'):
                for gate in (None, 'causal'):
                    E.append(dict(base(fs=fs, art=art, gate=gate, **b250(B, art)), label=lab))
    elif name == 'E4_highbeta':
        for scn in ('dataset1', 'scaled25', 'scaled30'):
            for lab, fs, B in devices():
                for art in ('off', 'cont'):
                    E.append(dict(base(scenario=scn, fs=fs, art=art, **b250(B, art)), label=lab))
    elif name == 'E5_patient2':
        for lab, fs, B in devices():
            for art in ('off', 'cont'):
                for gate in (None, 'causal'):
                    E.append(dict(base(scenario='patient2', fs=fs, art=art, gate=gate, **b250(B, art)), label=lab))
        for lab, fs, B in devices():                         # other hemisphere, ungated only
            for art in ('off', 'cont'):
                E.append(dict(base(scenario='patient2L', fs=fs, art=art, **b250(B, art)), label=lab))
    elif name == 'E5b_patient2_pilotband':
        for lab, fs, B in devices():
            for art in ('off', 'cont'):
                E.append(dict(base(scenario='patient2_16', fs=fs, art=art, **b250(B, art)), label=lab))
    elif name == 'E5c_patient2_4096fe':
        # Elliot's 4096 Hz design with the Percept-style 100 Hz front end. Unlike dataset1 (no power
        # above 100 Hz), the second patient's recording is broadband up to 1 kHz, and without a
        # front end the Kalman bridges each blanking window from those raw samples (diag_p2.py)
        lab, fs, B = 'ref4096p', FS0, dict(trigger='nearest', fe='percept')
        for art in ('off', 'cont'):
            for gate in (None, 'causal'):
                E.append(dict(base(scenario='patient2', fs=fs, art=art, gate=gate, **B), label=lab))
        for scn in ('patient2L', 'patient2_16'):
            for art in ('off', 'cont'):
                E.append(dict(base(scenario=scn, fs=fs, art=art, **B), label=lab))
    elif name == 'E5d_patient2_window':
        # the blanking window chosen on dataset1 (16 ms) need not suit a broadband recording: sweep it on
        # the second patient (artifact on, ungated, Percept-style front end); the window is then chosen
        # per channel and timing class by the lowest FIRST-half SD, like step5_select.py
        for scn in ('patient2', 'patient2L', 'patient2_16'):
            for cls, trig in (('sync250', 'predict'), ('async250', 'scheduled')):
                for w in (12, 16, 20, 28):
                    E.append(dict(base(scenario=scn, trigger=trig, fe='percept', offset='flag', k=1, width_ms=w,
                                       art='cont'), label=cls))
    elif name == 'E1b_lo4_centre':
        # sensitivity: the lo4 filter centred on the whole-recording peak (22.5 Hz = the truth band's
        # centre, so NOT leakage-free) instead of the first-half peak (21.0 Hz) used everywhere else
        for fs, trig in ((FS0, 'nearest'), (250, 'predict'), (250, 'scheduled')):
            for art in ('off', 'cont'):
                for bp in ('lo4', 'lo4@22.5'):
                    E.append(base(bp=bp, fs=fs, trigger=trig, art=art))
    else:
        raise ValueError(name)
    return E


def main():
    """python -I step5_variants.py <work> <results> <experiment ...> [--only=label,label]
    --only re-runs just those device labels and merges them into the experiment's existing CSV
    (rows of the other devices are kept as they were); seeds are those of a full run."""
    names = [a for a in sys.argv[3:] if not a.startswith('--')]
    only = None
    for a in sys.argv[3:]:
        if a.startswith('--only='):
            only = set(a[len('--only='):].split(','))
    for name in names:
        f = OUT / f'{name}.csv'
        keep = None
        if only is not None and f.exists():
            old = pd.read_csv(f)
            keep = old[~old.label.isin(only)]
        rows = []
        t0 = time.time()
        for i, cfg in enumerate(experiments(name)):
            if only is not None and cfg.get('label') not in only:
                continue
            t1 = time.time()
            row = run_config(cfg, seed0=1000 * (i + 1))
            rows.append(row)
            print(f"[{name} {i + 1}] {row.get('label', '')} {row['scenario']} fs {row['fs']} bp {row['bp']} trig {row['trigger']} fe {row['fe']} "
                  f"art {row['art']} off {row['offset']} k {row['k']} gate {row['gate']} w {row['width_ms']}: "
                  f"b1 {row['offset_first_half']:+.1f}, test {row['all_signed']:+.1f}/{row['all_sd']:.1f} "
                  f"w45 {row['all_acc45']:.1f}% | oracle {row['oracle_acc45']:.1f}% | {row['pulses_per_s']:.1f}/s "
                  f"({time.time() - t1:.0f} s)", flush=True)
            out = pd.DataFrame(rows) if keep is None else pd.concat([keep, pd.DataFrame(rows)], ignore_index=True)
            out.to_csv(f, index=False)
        print(f'{name} done in {time.time() - t0:.0f} s')


if __name__ == '__main__':
    main()
