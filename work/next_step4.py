"""Next step 4: the error budget on the cohort, across beta frequency.

Items: the 34 cohort hemispheres of step 3 (same scenario, seeds and rules) and dataset1 plus its time-scaled
copies at 25 and 30 Hz with truth and device on ONE centre (fpk = first-half peak fc) and both bands scaled
(hb = hb_dev = 2.5 c), all through the full Percept-style front end (percept_hp) at both rates.

part A, budget : ref4096 (nearest) and sync250 (predict), gate none, no artifact (nothing bridged) and with the
                 balanced artifact (subtraction + the step-3 window chosen on the first half). Pass B is re-run with
                 its internal signals and every second-half pulse's error against the zero-phase truth is split
                 into terms that add up exactly (step3_budget.py recipe):
                   quant     = phi_est(n-1) - aim                 trigger rule at the decision sample
                   delay     = phi_est(n) - phi_est(n-1)          one-sample decision-to-stim delay
                   NRO       = phi(kalBP)(n) - phi_est(n)         NRO vs analytic phase of its own input
                   art_blank = phi_own(n) - phi(kalBP)(n)         clean vs artifact-handled input, same bandpass
                   FE        = phi(bp4096 x)(t) - phi(bp4096 fe x)(t)   front end (two 1 Hz HP + two 100 Hz LP)
                   BP250     = chain - FE                         the bandpass redesigned at 250 Hz + sampling
                   bandpass  = phi_zp(t) - phi(bp4096 x)(t)       causal lo4 vs zero-phase truth: drift-to-spread
                 Predictions from formulas, filter responses and the FIRST-half spectrum only (no pulse data):
                   quant nearest (0, dphi/sqrt12), predict (-dphi, dphi/sqrt12); delay +dphi; dphi = 360 fc/fs;
                   FE, BP250, bandpass: spectrum-weighted cross-response (mean) and coherence (SD)
part B, blank  : sync250, k = 1, 2, 3; no artifact with 0, 8, 12, 16, 20, 28 ms bridged from the flag, and the
                 artifact with subtraction + 8, 12, 16, 20 ms from the pulse; bridged fraction of samples =
                 pulses/s x bridged samples per pulse / fs; cost against no artifact, nothing bridged, same k
part C, truth  : the step-3 runs (gate none, all three devices, with and without the artifact) scored against
                 +/-1.5 and +/-4 Hz truth bands (b1 and the oracle gate from the new truth's first half)
part D, scaled : dataset1 / scaled25 / scaled30 on one centre through the step-3 protocol (3 devices, artifact
                 off and on, subtraction window chosen on the first half, gate none)
Usage: python -I next_step4.py <worker> <n workers>
"""
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.signal as sg
from scipy.special import hyp2f1

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nextlib as NL  # noqa: E402
import next_step3 as N3  # noqa: E402
import next_step3_prep as P  # noqa: E402

S, rp = NL.S, NL.rp
FS0 = S.FS0
OUT = NL.RES / 'next' / 'step4'
IOUT = OUT / 'items'
IOUT.mkdir(parents=True, exist_ok=True)
DEV = N3.DEV
R3 = NL.RES / 'next' / 'step3'


# ------------------------------------------------------------------ items
def scaled_one_centre(name):
    base = S.scenario(name)
    sc = {k: v for k, v in base.items() if k not in ('inputs', 'a_zp')}
    sc['name'] = name + '_1c'
    sc['fpk'] = sc['fc']
    if name == 'dataset1':
        sc['bp_name'] = 'dataset1'                     # keep the Simulink lo4 SOS for dataset1 itself
    sc['a_zp'] = S.truth(sc['x'], sc['fpk'], sc['hb'])
    sc['gate'] = float(np.percentile(np.abs(sc['a_zp'][2 * FS0 - 1:int(sc['split'] * FS0)]), 75))
    sc['inputs'] = {}
    return sc


def items():
    H = [h for h in json.loads((R3 / 'cohort_hemis.json').read_text())['hemis'] if h['included']]
    its = [dict(kind='hemi', id=h['id'], h=h, j=h['index']) for h in H]
    its += [dict(kind='scaled', id=n + '_1c', base=n, j=100 + i) for i, n in enumerate(('dataset1', 'scaled25', 'scaled30'))]
    return its


def build_item(it):
    if it['kind'] == 'hemi':
        h = it['h']
        x = P.load_pair(h['npz'], h['pair'])
        T_end, split = P.session(len(x))
        return N3.build(h['id'], x, T_end, split)
    return scaled_one_centre(it['base'])


def bp_sos(sc, fs):
    """the device's lo4 SOS and gain at rate fs (= S.bandpass_factory)"""
    f = S.bandpass_factory('lo4', fs, sc if sc.get('bp_name') != 'dataset1' else dict(sc, name='dataset1'))()
    return np.atleast_2d(np.asarray(f.sos, float)), float(f.g)


def cfg_for(sc, dev, art, gate=None, hname=None, k=1, width_flag=None):
    c = N3.cfg_for(sc, dev, art, gate, hname)
    c['k'] = k
    if width_flag is not None:                          # bridging without artifact, counted from the flag
        c.update(width_ms=width_flag, blank_ref='flag', sub=None, handling=f'noart_F{width_flag}')
    return c


def run_cfg(sc, cfg, seed, keep_test=False):
    cfg = dict(cfg)
    if sc.get('bp_name') == 'dataset1':                 # S.bandpass_factory checks sc['name'] for dataset1's lo4
        sc_run = dict(sc, name='dataset1')
        sc_run['inputs'] = sc['inputs']
    else:
        sc_run = sc
    return NL.run_config(cfg, seed, 'fast', keep_test=keep_test, sc=sc_run), sc_run


# ------------------------------------------------------------------ part A helpers
def R_from_g(g):
    g = min(abs(g), 1 - 1e-12)
    return np.pi / 4 * g * hyp2f1(0.5, 0.5, 2.0, g * g)


def sd_from_g(g):
    return float(np.degrees(np.sqrt(-2 * np.log(R_from_g(g)))))


def cstat(e):
    e = np.asarray(e, float)
    z = np.mean(np.exp(1j * np.radians(e)))
    R = abs(z)
    return float(np.degrees(np.angle(z))), float(np.degrees(np.sqrt(-2 * np.log(R)))) if R > 0 else np.inf


def fe_response(f):
    bl, al = sg.butter(1, 100.0, 'lowpass', fs=FS0)
    bh, ah = sg.butter(1, 1.0, 'highpass', fs=FS0)
    Hl = sg.freqz(bl, al, worN=f, fs=FS0)[1]
    Hh = sg.freqz(bh, ah, worN=f, fs=FS0)[1]
    return Hl ** 2 * Hh ** 2


def predictions(sc):
    """formulas + filter responses + the FIRST-half spectrum of x"""
    b, a = sg.butter(2, 2 / (FS0 / 2), 'high')
    x0 = S.mfiltfilt(b, a, sc['x'])
    seg = x0[2 * FS0:int(sc['split'] * FS0)]
    f, Sx = sg.welch(seg, fs=FS0, window='hann', nperseg=8 * FS0, noverlap=4 * FS0, detrend=False)
    m = (f > 3) & (f < 100)
    f, Sx = f[m], Sx[m]
    s4, g4 = bp_sos(sc, FS0)
    s2, g2 = bp_sos(sc, 250)
    H4 = g4 * sg.sosfreqz(s4, worN=f, fs=FS0)[1]
    H2 = g2 * sg.sosfreqz(s2, worN=f, fs=250)[1]
    Hfe = fe_response(f)
    bz, az = sg.butter(2, [(sc['fpk'] - sc['hb']) / (FS0 / 2), (sc['fpk'] + sc['hb']) / (FS0 / 2)], 'bandpass')
    Hzp = np.abs(sg.freqz(bz, az, worN=f, fs=FS0)[1]) ** 2 * np.abs(sg.freqz(b, a, worN=f, fs=FS0)[1]) ** 2

    def cross(Ha, Hb):
        c = np.sum(Ha * np.conj(Hb) * Sx)
        g = c / np.sqrt(np.sum(np.abs(Ha) ** 2 * Sx) * np.sum(np.abs(Hb) ** 2 * Sx))
        return float(np.degrees(np.angle(c))), sd_from_g(g)

    pred = dict(FE=cross(H4, H4 * Hfe), bandpass=cross(Hzp, H4))
    pred['BP250'] = {250: cross(H4 * Hfe, H2 * Hfe), FS0: (0.0, 0.0)}
    for fs in (250, FS0):
        dphi = 360.0 * sc['fc'] / fs
        pred[f'quant_{fs}'] = (-dphi, dphi / math.sqrt(12)) if fs == 250 else (0.0, dphi / math.sqrt(12))
        pred[f'delay_{fs}'] = (dphi, 0.0)
    return pred


def budget(sc, dev, cfg, seed):
    """re-run pass B with internal signals; per-pulse terms (degrees) for the second half"""
    row, sc_run = run_cfg(sc, cfg, seed)
    fs = cfg['fs']
    b1 = row['offset_first_half']
    s4, g4 = bp_sos(sc, FS0)
    sd, gd = bp_sos(sc, fs)
    x = sc['x']
    a_c4 = sg.hilbert(g4 * sg.sosfilt(s4, x))                               # rows k <-> (k+1)/4096 s
    a_cfe = sg.hilbert(g4 * sg.sosfilt(s4, S.frontend(x, cfg['fe'])))
    u = S.get_input(sc_run, cfg['fe'], fs)
    own = gd * sg.sosfilt(sd, u)
    a_own = sg.hilbert(own)
    recs, chk = [], []
    for i, Tdeg in enumerate(S.TARGETS_DEG):
        T = math.radians(Tdeg)
        aim = rp.wrap(T - math.radians(b1))
        df, amp, res = NL.run_one(sc_run, NL.prep(dict(cfg)), aim, T, None, seed + 200 + i, 'fast', keep=True)
        tp, flg = res['tp'], res['flags']
        keepm = (tp >= 2 * fs) & (tp <= sc['T_end'] * fs)
        tp, flg = tp[keepm], flg[keepm]
        t = tp / fs
        sel = t >= sc['split']
        tp, flg, t = tp[sel], flg[sel], t[sel]
        e_int = df.e.values[sel]
        if cfg['art'] == 'off' and cfg['width_ms'] == 0:
            chk.append(float(np.max(np.abs(res['kalBP'] - own))))               # Kalman transparent: kalBP == own
        ph = res['phase']
        a_kbp = sg.hilbert(res['kalBP'])
        pos = t * FS0 - 1
        zp = S.interp_c(sc['a_zp'], pos)
        c4 = S.interp_c(a_c4, pos)
        cfe = S.interp_c(a_cfe, pos)
        d = lambda a_, b_: S.wrapd(np.degrees(a_ - b_))                        # noqa: E731
        quant = d(ph[flg - 1], aim)
        delay = d(ph[flg], ph[flg - 1])
        nro = d(np.angle(a_kbp[flg]), ph[flg])
        artb = d(np.angle(a_own[flg]), np.angle(a_kbp[flg]))
        chain = d(np.angle(c4), np.angle(a_own[flg]))
        fe = d(np.angle(c4), np.angle(cfe))
        bp = d(np.angle(zp), np.angle(c4))
        total = d(np.angle(zp), aim)
        tele = S.wrapd(quant + delay + nro + artb + chain + bp - total)
        assert np.max(np.abs(tele)) < 1e-6, np.max(np.abs(tele))
        assert np.max(np.abs(S.wrapd(total - (e_int + Tdeg - np.degrees(aim))))) < 1e-6
        recs.append(pd.DataFrame(dict(target=Tdeg, t=t, quant=quant, delay=delay, NRO=nro, art_blank=artb, chain=chain, FE=fe,
                                      BP250=S.wrapd(chain - fe), bandpass=bp, total=total, e=e_int)))
    P_ = pd.concat(recs, ignore_index=True)
    return row, P_, (max(chk) if chk else None)


# ------------------------------------------------------------------ parts
def part_a(it, sc, out):
    pred = predictions(sc)
    rows, terms, chks = [], {}, {}
    for di, dev in enumerate(('ref4096', 'sync250')):
        seed = seed_for(it, list(DEV).index(dev))
        for art in ('off', 'cont'):
            hn = chosen_handling(it, dev, 'cont') if art == 'cont' else None
            if art == 'cont' and hn is None:
                continue
            cfg = cfg_for(sc, dev, art, None, hn)
            row, P_, chk = budget(sc, dev, cfg, seed)
            fs = cfg['fs']
            key = f'{dev}|{art}'
            chks[key] = chk
            terms[key] = P_
            summ = dict(item=it['id'], dev=dev, art=art, handling=cfg['handling'], fc=sc['fc'], acc45=row['all_acc45'],
                        n=len(P_), seed0=seed)
            for term in ('quant', 'delay', 'NRO', 'art_blank', 'chain', 'FE', 'BP250', 'bandpass', 'total'):
                m_, s_ = cstat(P_[term])
                summ[f'{term}_mean'], summ[f'{term}_sd'] = m_, s_
            pr = dict(quant=pred[f'quant_{fs}'], delay=pred[f'delay_{fs}'], FE=pred['FE'], BP250=pred['BP250'][fs], bandpass=pred['bandpass'])
            for term, (pm, ps) in pr.items():
                summ[f'{term}_pred_mean'], summ[f'{term}_pred_sd'] = pm, ps
            rows.append(summ)
            print(f"{it['id']} budget {dev} art {art}: " + ', '.join(f"{t_} {summ[t_ + '_mean']:+.1f}+/-{summ[t_ + '_sd']:.1f}"
                                                                    + (f" (pred {summ[t_ + '_pred_mean']:+.1f}+/-{summ[t_ + '_pred_sd']:.1f})" if t_ + '_pred_mean' in summ else '')
                                                                    for t_ in ('quant', 'delay', 'NRO', 'art_blank', 'FE', 'BP250', 'bandpass')), flush=True)
    pd.DataFrame(rows).to_csv(out / f"{it['id']}_budget.csv", index=False)
    np.savez_compressed(out / f"{it['id']}_terms.npz", **{k.replace('|', '__'): v.to_records(index=False) for k, v in terms.items()})
    return dict(kalman_transparent_max_diff=chks)


def part_b(it, sc, out):
    rows = []
    seed = 960000 + 1000 * it['j']
    for k in (1, 2, 3):
        for w in (0, 8, 12, 16, 20, 28):
            cfg = cfg_for(sc, 'sync250', 'off', None, None, k=k, width_flag=w)
            row, _ = run_cfg(sc, cfg, seed)
            row.update(bridged_per_pulse=max(math.floor(w * 1e-3 * 250) - 1, 0))
            rows.append(row)
        for hn, w in N3.CANDS.items():
            cfg = cfg_for(sc, 'sync250', 'cont', None, hn, k=k)
            row, _ = run_cfg(sc, cfg, seed)
            row.update(bridged_per_pulse=math.ceil(round(w * 250 / 1000.0, 9) - 1e-9) - 1)
            rows.append(row)
    d = pd.DataFrame(rows)
    d['bridged_fraction'] = d.pulses_per_s * d.bridged_per_pulse / 250.0
    d['item'] = it['id']
    d.to_csv(out / f"{it['id']}_blank.csv", index=False)
    print(f"{it['id']} blank: " + ', '.join(f"k{r.k} {r.handling} {r.all_acc45:.1f}% ({100 * r.bridged_fraction:.0f}%)" for r in d.itertuples()), flush=True)


def part_c(it, sc, out):
    rows = []
    for hb in (1.5, 4.0):
        sct = dict(sc)
        sct['hb'] = hb
        sct['a_zp'] = S.truth(sc['x'], sc['fpk'], hb)
        sct['gate'] = float(np.percentile(np.abs(sct['a_zp'][2 * FS0 - 1:int(sc['split'] * FS0)]), 75))
        sct['inputs'] = sc['inputs']
        for di, dev in enumerate(DEV):
            seed = seed_for(it, di)
            for art in ('off', 'cont'):
                hn = chosen_handling(it, dev, 'cont') if art == 'cont' else None
                if art == 'cont' and hn is None:
                    continue
                row, _ = run_cfg(sct, cfg_for(sc, dev, art, None, hn), seed)
                row.update(item=it['id'], truth_hb=hb)
                rows.append(row)
    d = pd.DataFrame(rows)
    d.to_csv(out / f"{it['id']}_truth.csv", index=False)
    print(f"{it['id']} truth: " + ', '.join(f"{r.label} {r.art} hb{r.truth_hb} {r.all_acc45:.1f}%" for r in d.itertuples()), flush=True)


def part_d(it, sc, out):
    rows = []
    for di, dev in enumerate(DEV):
        seed = seed_for(it, di)
        grp = []
        for art, hn in [('off', None)] + [('cont', k) for k in N3.CANDS]:
            row, _ = run_cfg(sc, cfg_for(sc, dev, art, None, hn), seed)
            row.update(item=it['id'], seed0=seed)
            rows.append(row)
            if art == 'cont':
                grp.append(len(rows) - 1)
        best = min(grp, key=lambda i: rows[i]['firsthalf_sd'])
        for i in grp:
            rows[i]['chosen'] = i == best
        rows[grp[0] - 1]['chosen'] = True
    d = pd.DataFrame(rows)
    d.to_csv(out / f"{it['id']}_scaledrun.csv", index=False)
    print(f"{it['id']} protocol: " + ', '.join(f"{r.label} {r.handling} {r.all_acc45:.1f}%" for r in d.itertuples() if r.chosen), flush=True)
    return d


# ------------------------------------------------------------------ seeds and step-3 choices
_CHOSEN = {}


def seed_for(it, di):
    if it['kind'] == 'hemi':
        return 900000 + 10000 * it['j'] + 1000 * di                # = step 3, so the runs are step 3's runs
    return 950000 + 10000 * (it['j'] - 100) + 1000 * di


def chosen_handling(it, dev, art):
    return _CHOSEN.get((it['id'], dev, art))


def load_choices(it):
    if it['kind'] == 'hemi':
        d = pd.read_csv(R3 / 'hemi' / f"{it['id']}_rows.csv")
        d = d[d.gate.isna() & d.chosen]
        for r in d.itertuples():
            _CHOSEN[(it['id'], r.label, r.art)] = r.handling
        return d
    return None


if __name__ == '__main__':
    k, n = int(sys.argv[1]), int(sys.argv[2])
    for it in items():
        if it['j'] % n != k:
            continue
        if (IOUT / f"{it['id']}_done.json").exists():
            print(it['id'], 'already done', flush=True)
            continue
        t0 = time.time()
        sc = build_item(it)
        ref3 = load_choices(it)
        audit = dict(item=it['id'], fc=sc['fc'], c=sc['c'], fpk=sc['fpk'], hb=sc['hb'], hb_dev=sc['hb_dev'])
        if it['kind'] == 'scaled':
            d = part_d(it, sc, IOUT)
            for r in d[d.chosen].itertuples():
                _CHOSEN[(it['id'], r.label, r.art)] = r.handling
        else:
            # the budget's no-artifact and artifact rows must be step 3's rows (same configuration and seed)
            pass
        audit.update(part_a(it, sc, IOUT))
        if ref3 is not None:
            b = pd.read_csv(IOUT / f"{it['id']}_budget.csv")
            diffs = []
            for r in b.itertuples():
                o = ref3[(ref3.label == r.dev) & (ref3.art == r.art)]
                diffs.append(abs(float(o.all_acc45.iloc[0]) - r.acc45))
            audit['budget_rows_equal_step3_max_diff'] = max(diffs)
        part_b(it, sc, IOUT)
        part_c(it, sc, IOUT)
        audit['minutes'] = (time.time() - t0) / 60
        (IOUT / f"{it['id']}_done.json").write_text(json.dumps(audit, indent=1, default=float))
        print(it['id'], 'done in', f"{audit['minutes']:.1f} min", flush=True)
    print('worker done', flush=True)
