"""Shared pieces for the next-steps runs (work/next_step*.py).

Imports the step-5 driver (scenarios, truth, front ends, artifact bank, protocol) and re-implements its
run_one / run_config so that a configuration can run on either engine:
  engine='python' : replica.run_closed_loop (the Simulink-validated replica)
  engine='fast'   : fastloop.run_closed_loop (numba port, same pulses; check_fastloop.py)
New configuration keys (defaults = the step-5 behaviour):
  blank_ref 'flag' | 'pulse'   blanking counted from the flag sample (model) or from each pulse's time
  sub       None | 'mean'      subtract the mean artifact template at each own pulse before the Kalman
  tmpl      'elliot' | 'balanced'   artifact templates: Elliot's recorded ones, or charge-balanced (step 2)
"""
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

W = Path(__file__).resolve().parent
RES = W.parent / 'results'
_argv = sys.argv
sys.argv = [_argv[0], str(W), str(RES)]
sys.path.insert(0, str(W))
import step5_variants as S  # noqa: E402
sys.argv = _argv
import replica as rp  # noqa: E402
import fastloop as fl  # noqa: E402

FS0 = S.FS0
TARGETS_DEG = S.TARGETS_DEG


# ------------------------------------------------------------------ artifact templates
T0_ONSET_END = 10        # row of the 4096 Hz templates right after the biphasic stimulus spike (rows 7-9, 1.7-2.2 ms)


def balanced_templates(T, tau_ms, t0=T0_ONSET_END):
    """Charge-balanced version of each recorded template (next step 2). Elliot's templates (TMSi amplifier,
    monopolar stimulation) have a net area of about -25% of their absolute area, which the Percept
    front end's 1 Hz high-passes turn into a ~160 ms tail. Here the missing charge comes back as a
    passive-recharge phase: an exponential of opposite sign starting right after the stimulus spike
    (row t0 = 2.44 ms), time constant tau_ms, whose area cancels the column's net area exactly.
    Rows before t0 are unchanged; the matrix is extended until the exponential is below 1e-9 of its start."""
    T = np.asarray(T, float)
    tau = tau_ms * 1e-3 * FS0                           # in 4096 Hz rows
    n = int(np.ceil(t0 + tau * math.log(1e9))) + 1
    out = np.zeros((max(n, T.shape[0]), T.shape[1]))
    out[:T.shape[0]] = T
    k = np.arange(out.shape[0]) - t0
    g = np.where(k >= 0, np.exp(-np.clip(k, 0, None) / tau), 0.0)
    g /= g.sum()
    for j in range(T.shape[1]):
        out[:, j] += -T[:, j].sum() * g
    return out


TEMPLATES = {'elliot': S.T0, 'bal1': balanced_templates(S.T0, 1.0), 'bal4': balanced_templates(S.T0, 4.0),
             'bal10': balanced_templates(S.T0, 10.0)}


class Bank:
    """S.Bank for any template matrix (4096 Hz rows from the pulse onset)."""

    def __init__(self, fe, fs, tmpl='elliot', pad_s=1.5):
        T0 = TEMPLATES[tmpl]
        X = np.vstack([T0, np.zeros((int(pad_s * FS0), T0.shape[1]))])
        Y = np.column_stack([S.frontend(X[:, j], fe) for j in range(X.shape[1])])
        m = np.abs(Y).max(axis=1)
        last = int(np.nonzero(m > 1e-5 * m.max())[0][-1]) + 2
        Y = Y[:last]
        self.Y = Y
        self.T = [list(Y[:, j]) for j in range(Y.shape[1])]
        self.L = Y.shape[0]
        self.r = FS0 / fs
        self.ncols = X.shape[1]
        self.maxlen = (self.L - 2) / self.r
        self.mean = Y.mean(axis=1)                       # template-subtraction rows (ideal calibration)

    def __call__(self, e, col):
        pos = e * self.r
        i = int(pos)
        if i + 1 >= self.L:
            return 0.0
        T = self.T[col]
        return T[i] + (pos - i) * (T[i + 1] - T[i])


_BANKS = {}


def bank_for(fe, fs, tmpl='elliot'):
    key = (fe, fs, tmpl)
    if key not in _BANKS:
        if tmpl == 'elliot':
            b = S.Bank(fe, fs)                           # the step-5 object itself
            Y = np.array(b.T, float).T
            b.Y, b.mean = Y, Y.mean(axis=1)
        else:
            b = Bank(fe, fs, tmpl)
        _BANKS[key] = b
    return _BANKS[key]


# ------------------------------------------------------------------ one run / one configuration
def run_one(sc, cfg, target_aim, target_int, gate_thr, seed, engine='fast', ext_gate=None, keep=False, gate_spec=None, env=None,
            rec_env=False):
    """S.run_one with the new options; returns (per-pulse frame, causal amplitude[, full result])"""
    fs = cfg['fs']
    rng = np.random.default_rng(seed)
    gen, mode = None, 'off'
    if cfg['art'] == 'model':
        T = np.asarray(S.PARAMS[fs]['templates'], float)
        gen, mode = rp.ModelGenerator(T, rng.integers(T.shape[1], size=20000)), 'model'
    elif cfg['art'] == 'cont':
        bank = cfg['_bank']
        gen, mode = rp.ContGenerator(bank, bank.ncols, rng, bank.maxlen), 'cont'
    width = math.floor(cfg['width_ms'] * 1e-3 * fs)
    kw = dict(trigger=cfg['trigger'], f0=22.0 * sc['c'], nu_f=22.0 * sc['c'], gen=gen, gen_mode=mode,
              pulse_offset=cfg.get('offset', 'flag'), every_k=cfg.get('k', 1), gate_thr=gate_thr, rng=rng,
              record=True, alpha_scale=sc['c'])
    args = (S.get_input(sc, cfg['fe'], fs), fs, S.bandpass_factory(cfg['bp'], fs, sc), S.kal_A(fs, sc['c']), width,
            target_aim)
    extra = (cfg.get('blank_ref', 'flag') != 'flag' or cfg.get('sub') is not None or ext_gate is not None or gate_spec is not None
             or rec_env)
    if engine == 'python':
        assert not extra
        res = rp.run_closed_loop(*args, **kw)
    else:
        if cfg.get('blank_ref', 'flag') == 'pulse':
            kw.update(blank_ref='pulse', width_f=round(cfg['width_ms'] * fs / 1000.0, 9) - 1e-9)
        if cfg.get('sub') == 'mean':
            kw.update(sub=cfg['_bank'].mean)
        res = fl.run_closed_loop(*args, ext_gate=ext_gate, gate_spec=gate_spec, env=env, rec_env=rec_env, **kw)
    tp, flg = res['tp'], res['flags']
    keepm = (tp >= 2 * fs) & (tp <= sc['T_end'] * fs)
    t = tp[keepm] / fs
    a = S.interp_c(sc['a_zp'], t * FS0 - 1)
    e = S.wrapd(np.degrees(np.angle(a)) - np.degrees(target_int))
    df = pd.DataFrame(dict(t=t, e=e, amp_zp=np.abs(a), amp_causal=res['amp'][flg[keepm] - 1]))
    if keep:
        return df, res['amp'], res
    return df, res['amp']


def prep(cfg):
    if cfg['art'] == 'cont' and '_bank' not in cfg:
        cfg['_bank'] = bank_for(cfg['fe'], cfg['fs'], cfg.get('tmpl', 'elliot'))
    return cfg


def cfg_from_row(row):
    """the configuration a results row was run with (the row's keys before the results; NaN -> None)"""
    keys = ['scenario', 'fs', 'bp', 'trigger', 'fe', 'art', 'offset', 'k', 'gate', 'label', 'tmpl', 'width_ms', 'blank_ref',
            'sub', 'handling']
    cfg = {}
    for k in keys:
        if k not in row:
            continue
        v = row[k]
        if isinstance(v, float) and math.isnan(v):
            v = None
        if k in ('fs', 'k'):
            v = int(v)
        cfg[k] = v
    return cfg


def block_boot(tests, split, T_end, block_s=4.0, R=2000, seed=12345, thr=45.0):
    """Block bootstrap over time for the second-half accuracy of several runs on the SAME signal.
    tests: list of per-pulse frames (columns t, e; all 8 targets pooled). The second half is cut into
    blocks of block_s seconds; each replicate draws blocks with replacement (the same draw for every
    frame, so differences between frames are paired in time). Returns an R x len(tests) array of
    % within +/-thr deg."""
    nb = int(math.ceil((T_end - split) / block_s - 1e-9))          # last block may be shorter
    edges = np.minimum(split + block_s * np.arange(nb + 1), T_end)
    H, N = [], []
    for df in tests:
        b = np.minimum(np.floor((df.t.values - split) / block_s).astype(int), nb - 1)
        ok = (b >= 0) & (df.t.values <= T_end)
        assert ok.all(), 'a pulse outside the second half'
        hit = (np.abs(df.e.values) < thr)[ok]
        H.append(np.bincount(b[ok], weights=hit, minlength=nb))
        N.append(np.bincount(b[ok], minlength=nb).astype(float))
    H, N = np.array(H), np.array(N)
    rng = np.random.default_rng(seed)
    Wm = np.stack([np.bincount(rng.integers(nb, size=nb), minlength=nb) for _ in range(R)]).astype(float)
    return 100.0 * (Wm @ H.T) / np.maximum(Wm @ N.T, 1e-12), edges


def run_config(cfg, seed0, engine='fast', keep_test=False, sc=None):
    """S.run_config (same passes, seeds and statistics) on either engine. keep_test=True also returns
    the scored second-half pulses of pass B (for bootstrap / budget / gating analyses)."""
    sc = S.scenario(cfg['scenario']) if sc is None else sc
    fs = cfg['fs']
    prep(cfg)
    split = sc['split']
    tg = [math.radians(d) for d in TARGETS_DEG]
    A = [run_one(sc, cfg, T, T, None, seed0 + i, engine) for i, T in enumerate(tg)]
    first = np.concatenate([df[df.t < split].e.values for df, _ in A])
    b1, _ = S.cmean(first)
    thr = float(np.percentile(np.concatenate([amp[2 * fs:int(split * fs)] for _, amp in A]), 75))
    gate_thr = None
    thr_sense = np.nan
    if cfg.get('gate') == 'causal':
        _, amp_s = run_one(sc, cfg, tg[0], tg[0], np.inf, seed0 + 99, engine)
        thr_sense = float(np.percentile(amp_s[2 * fs:int(split * fs)], 75))
        gate_thr = thr_sense
        Ag = [run_one(sc, cfg, T, T, gate_thr, seed0 + 100 + i, engine) for i, T in enumerate(tg)]
        first = np.concatenate([df[df.t < split].e.values for df, _ in Ag])
        b1, _ = S.cmean(first)
    s1 = S.stats(S.wrapd(first - b1))
    B = [run_one(sc, cfg, rp.wrap(T - math.radians(b1)), T, gate_thr, seed0 + 200 + i, engine) for i, T in enumerate(tg)]
    for i, (df, _) in enumerate(B):
        df['target'] = TARGETS_DEG[i]
    test = pd.concat([df[df.t >= split] for df, _ in B])
    assert len(test) == 0 or test.t.min() >= split
    s = S.stats(test.e)
    o = S.stats(test[test.amp_zp > sc['gate']].e)
    cg = S.stats(test[test.amp_causal > thr].e)
    row = {k: v for k, v in cfg.items() if not k.startswith('_')}
    row.update(fpk=sc['fpk'], fc_device=sc['fc'], c=sc['c'], offset_first_half=b1, causal_thr=thr, causal_thr_sense=thr_sense,
               pulses_per_s=len(test) / len(tg) / (sc['T_end'] - split),
               **{f'all_{k}': v for k, v in s.items()}, **{f'oracle_{k}': v for k, v in o.items()},
               **{f'causalposthoc_{k}': v for k, v in cg.items()}, **{f'firsthalf_{k}': v for k, v in s1.items()})
    if keep_test:
        return row, test
    return row
