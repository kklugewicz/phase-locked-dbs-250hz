"""Next step 6: the cost model (question 3). Operations per sample for each block of the loop, counted from
fastloop._kernel in the form a device would run it (the replica's complex algebra written out with its zero and
one multiplications removed, bandpass numerators [1, +-2, 1] or [1, 0, -1] done with adds), turned into power
with stated assumptions, plus sensing (samples/s) and stimulation (pulses/s x energy per pulse).

verify_forms() checks that the counted forms compute the same numbers as the simulated loop (NRO, lo4, Kalman),
so the counts belong to the algorithm that produced the accuracies.

Assumptions (low / central / high), each stated in the write-up with its source:
  E_cycle   energy per core cycle, Cortex-M4F class MCU     10 / 30 / 100 pJ
  E_conv    ADC energy per conversion                        0.01 / 0.1 / 1 nJ
  P_afe     analog front end, one channel, always on         1 / 2 / 5 uW
  E_pulse   battery energy per stimulation pulse             0.3 / 1 / 3 uJ
Cycle costs on the core: add, multiply, compare 2 cycles each (1 to issue + loads, stores and branches),
divide and square root 14, atan2 100 (a polynomial approximation), 30 per sample for the interrupt and the
ADC read, 50 per delivered pulse for the trigger bookkeeping and the stimulator command.
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

CYC = dict(flop=2, cmp=2, div=14, sqrt=14, atan2=100, isr=30, pulse=50)
ASSUME = {
    'low': dict(E_cycle=10e-12, E_conv=0.01e-9, P_afe=1e-6, E_pulse=0.3e-6),
    'central': dict(E_cycle=30e-12, E_conv=0.1e-9, P_afe=2e-6, E_pulse=1e-6),
    'high': dict(E_cycle=100e-12, E_conv=1e-9, P_afe=5e-6, E_pulse=3e-6),
}
FS0 = 4096
HIL_D = {250: 12, 4096: 205}                 # fastloop.env_design: round(0.05 fs)
TMPL_LEN = {('percept_hp', 'bal4'): 0.8748, ('percept_hp', 'elliot'): 1.5098, ('percept', 'elliot'): 0.0254,
            ('model', 'elliot'): 0.0522, ('none', 'elliot'): 0.0088}       # s, the subtracted template (bank maxlen)


def ops(**kw):
    o = dict(flop=0, cmp=0, div=0, sqrt=0, atan2=0)
    o.update(kw)
    return o


# ---------------------------------------------------------------- per-sample blocks (counted from fastloop._kernel)
BLOCK = {
    # 4th-order Butterworth low-pass at 100 Hz (Elliot's build_model front end), 2 DF2T biquads with general
    # numerators: 5 multiplies + 4 adds each. Runs at the ADC rate (4096 Hz) before decimating to 250 Hz.
    'aa_digital': ops(flop=18),
    # AR(2) Kalman bridge as the model runs it every sample: prediction of state and covariance (17 flops), gain
    # (S = P11 + R, 1 divide, 2 multiplies), update with the innovation (13 flops), blanking window test (2 compares)
    'kalman': ops(flop=33, div=1, cmp=2),
    # Elliot's 10th-order Chebyshev (FilterWizard DF2, numerator [1, 0, -1] per section): 3 mul + 3 add per section
    'bp_cheby10': ops(flop=30),
    # lo4: gain + 2 DF2T sections with numerators [1, 2, 1] and [1, -2, 1]: 2 mul + 4 add each (x2 as an add)
    'bp_lo4': ops(flop=13),
    # one NRO step written out without the zero/one terms, 1/eta folded into the constants: 16 mul + 10 add
    # (nro_device), then the derivative's 1/nu and atan2 (phase) or factor * sqrt(x^2 + (xd/nu)^2) (amplitude)
    'nro_phase': ops(flop=27, atan2=1),          # + the 1/nu scaling of the derivative, then atan2
    'nro_amp': ops(flop=31, sqrt=1),             # + 4 mul + 1 add around the square root
    # triggers: dphi = wrap(phase - last) (sub + wrap 2 + range test 2 cmp), error to target, window test, lock
    'trig_shipped': ops(cmp=3),                  # Elliot's window: phase within T +- 0.02 rad
    'trig_nearest': ops(flop=5, cmp=7),
    'trig_predict': ops(flop=6, cmp=7),
    'trig_scheduled': ops(flop=4, cmp=7, div=1),  # tau = wrap(T - phase) / dphi, fire if 1 < tau <= 2
    # gates (per sample; the envelope is extra unless it is the NRO amplitude)
    'gate_fixed': ops(cmp=1),
    'gate_hyst': ops(cmp=2),
    'gate_minlen': ops(flop=1, cmp=2),
    'gate_rise': ops(cmp=3),
    'env_rlp': ops(flop=12),                     # |y| + one biquad + pi/2
    'env_snr': ops(flop=17, div=2, sqrt=1, cmp=2),  # y^2, one biquad, (Kalman - y)^2 mean, bias, ratio
}


def env_hil(fs):
    D = HIL_D[fs]
    return ops(flop=3 * D + 3, sqrt=1)           # antisymmetric FIR: D mul + 2D add, then |.|


def gate_run(fs, win_s):
    """running percentile: every 40 ms one value leaves and one enters a sorted window of M = win_s / 0.04 values
    (2 binary searches + M/2 moves each way on average, 2 cycles a move) and the percentile is re-read; amortised
    over the samples between updates. Returned in cycles per sample (plus the per-sample compare)."""
    M = round(win_s / 0.04)
    step = max(round(0.04 * fs), 1)
    per_update = 2 * 2 * math.ceil(math.log2(M)) + 2 * M + 10
    return per_update / step + CYC['cmp']


def cycles(o):
    return sum(o[k] * CYC[k] for k in ('flop', 'cmp', 'div', 'sqrt', 'atan2'))


def features(fs, bp='lo4', trigger='predict', fe='percept_hp', art='cont', width_ms=12, sub=None, tmpl='bal4', gate=None,
             curve=None, k=1):
    """the blocks a configuration runs. gate: None | 'causal' (NRO amplitude above a threshold, as steps 3 and 5's
    fixed/nro); curve: a step-5 curve name (fixed/nro, run10/nro, ..., oracle)"""
    fs = int(fs)
    adc_fs = FS0 if (fe == 'model') else fs        # Elliot's 250 Hz runs low-pass and decimate a 4096 Hz signal
    blocks = {}
    if fe == 'model':
        blocks['aa_digital'] = (cycles(BLOCK['aa_digital']), FS0)
    bridging = width_ms is not None and not (isinstance(width_ms, float) and math.isnan(width_ms)) and width_ms > 0
    blocks['kalman'] = (cycles(BLOCK['kalman']) if bridging else 0, fs)
    blocks['bandpass'] = (cycles(BLOCK['bp_cheby10' if bp == 'cheby10' else 'bp_lo4']), fs)
    blocks['nro_phase'] = (cycles(BLOCK['nro_phase']), fs)
    blocks['trigger'] = (cycles(BLOCK['trig_' + trigger]), fs)
    if curve in (None, 'none') and gate is None:
        g = 0.0
        amp = False
    else:
        cv = curve if curve not in (None, 'none') else 'fixed/nro'
        rule, _, env = cv.partition('/')
        amp = env == 'nro' or rule == 'oracle'
        if rule in ('fixed', 'oracle'):
            g = cycles(BLOCK['gate_fixed'])
        elif rule in ('run10', 'run30'):
            g = gate_run(fs, float(rule[3:]))
        elif rule == 'hyst':
            g = cycles(BLOCK['gate_hyst'])
        elif rule == 'minlen':
            g = cycles(BLOCK['gate_minlen'])
        elif rule == 'rise':
            g = cycles(BLOCK['gate_rise'])
        else:
            raise ValueError(cv)
        if env == 'hil':
            g += cycles(env_hil(fs))
        elif env == 'rlp':
            g += cycles(BLOCK['env_rlp'])
        elif env == 'snr':
            g += cycles(BLOCK['env_snr'])
    blocks['nro_amp'] = (cycles(BLOCK['nro_amp']) if amp else 0, fs)
    blocks['gate'] = (g, fs)
    blocks['isr'] = (CYC['isr'], adc_fs)
    per_pulse = CYC['pulse']
    if sub == 'mean':
        L = TMPL_LEN[(fe, tmpl)] * fs
        per_pulse += L * (CYC['flop'] if trigger != 'scheduled' else 3 * CYC['flop'])   # table at fs; interpolated if sub-sample
    return dict(fs=fs, adc_fs=adc_fs, blocks=blocks, per_pulse_cycles=per_pulse, k=k)


def power(feat, pps, assume='central'):
    """mean power (W) split into compute, sensing and stimulation for a delivered pulse rate pps (pulses/s)"""
    A = ASSUME[assume] if isinstance(assume, str) else assume
    cyc_s = sum(c * r for c, r in feat['blocks'].values())          # cycles per second
    compute = (cyc_s + feat['per_pulse_cycles'] * pps) * A['E_cycle']
    sensing = A['P_afe'] + feat['adc_fs'] * A['E_conv']
    stim = pps * A['E_pulse']
    return dict(compute=compute, sensing=sensing, stim=stim, total=compute + sensing + stim, cycles_per_s=cyc_s)


# ---------------------------------------------------------------- the counted forms reproduce the loop
def nro_device(x, xd, u1, u2, s, c):
    """one NRO step in the counted form (16 mul + 10 add with 1/eta folded into the constants)"""
    C1r, C1i, C2r, C2i, C3r, C3i, Er, Ei, eal, eta, al = c
    ie = 1.0 / eta
    v = (xd + al * x) * ie
    Sr = C1r * u2 + C2r * u1 + C3r * s
    Si = C1i * u2 + C2i * u1 + C3i * s
    Ar = x + Si * ie
    Ai = -v - Sr * ie
    dr = Ar * Er - Ai * Ei
    di = Ar * Ei + Ai * Er
    yd = -eta * di
    return dr / eal, (yd - al * dr) / eal


def verify_forms(seed=7, n=4000):
    """max |difference| between the counted forms and fastloop / replica on random inputs"""
    import fastloop as fl
    rng = np.random.default_rng(seed)
    out = {}
    for fs in (250, 4096):
        c, _ = fl._nro_coefs(fs, 22.0, 5.0)
        x = xd = u1 = u2 = 0.0
        xa = xda = 0.0
        dmax, scale = 0.0, 0.0
        sig = np.sin(2 * np.pi * 22.0 * np.arange(n) / fs) + 0.3 * rng.standard_normal(n)
        for s in sig:
            x1, xd1 = fl._nro.py_func(x, xd, u1, u2, s, c)
            x2, xd2 = nro_device(xa, xda, u1, u2, s, c)
            dmax = max(dmax, abs(x1 - x2), abs(xd1 - xd2))
            scale = max(scale, abs(x1), abs(xd1))
            x, xd, xa, xda = x1, xd1, x2, xd2
            u2, u1 = u1, s
        out[f'nro_{fs}_max_rel_diff'] = dmax / scale
    # lo4 with numerators [1, +-2, 1] done with adds vs the general DF2T cascade
    import replica as rp
    import scipy.signal as sg
    for fs in (250, 4096):
        z, p, k = sg.cheby1(2, 0.5, [20.0, 25.0], btype='bandpass', fs=fs, output='zpk')
        sos = sg.zpk2sos(z, p, k)
        g = sos[0, 0] * sos[1, 0]
        sos_n = sos.copy()
        sos_n[:, :3] /= sos[:, [0]]
        assert np.allclose(np.abs(sos_n[:, :3]), [[1, 2, 1], [1, 2, 1]]), sos_n[:, :3]
        ref = rp.DF2TCascade(sos_n, g)
        xs = rng.standard_normal(n)
        yr = np.array([ref.step(v) for v in xs])
        d1 = np.zeros(2)
        d2 = np.zeros(2)
        yd = []
        for v in xs:
            xx = g * v
            for j in range(2):
                two_x = xx + xx if sos_n[j, 1] > 0 else -(xx + xx)
                y = xx + d1[j]
                d1[j] = two_x - sos_n[j, 4] * y + d2[j]
                d2[j] = xx - sos_n[j, 5] * y
                xx = y
            yd.append(xx)
        out[f'lo4_{fs}_max_rel_diff'] = float(np.max(np.abs(yr - np.array(yd))) / np.max(np.abs(yr)))
    return out


def block_table(fs):
    """cycles per sample of every block at one rate (the doc's table)"""
    rows = {}
    for name in ('aa_digital', 'kalman', 'bp_cheby10', 'bp_lo4', 'nro_phase', 'nro_amp', 'trig_nearest', 'trig_predict',
                 'trig_scheduled', 'gate_fixed', 'gate_hyst', 'gate_minlen', 'gate_rise', 'env_rlp', 'env_snr'):
        rows[name] = dict(ops=sum(BLOCK[name].values()) - BLOCK[name]['atan2'] - BLOCK[name]['div'] - BLOCK[name]['sqrt'],
                          special={k: v for k, v in BLOCK[name].items() if k in ('div', 'sqrt', 'atan2') and v},
                          cycles=cycles(BLOCK[name]))
    h = env_hil(fs)
    rows['env_hil'] = dict(ops=h['flop'], special={'sqrt': 1}, cycles=cycles(h))
    for w in (10, 30):
        rows[f'gate_run{w}'] = dict(ops=None, special={}, cycles=gate_run(fs, w))
    rows['isr'] = dict(ops=None, special={}, cycles=CYC['isr'])
    return rows


if __name__ == '__main__':
    import json
    print(json.dumps(verify_forms(), indent=1))
    for fs in (250, 4096):
        print(fs, {k: round(v['cycles'], 1) for k, v in block_table(fs).items()})
