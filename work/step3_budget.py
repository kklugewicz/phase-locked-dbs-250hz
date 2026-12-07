"""Step 3: error budget, one row per term, predicted vs measured.

Every delivered pulse's error against the zero-phase truth telescopes EXACTLY into these terms
(degrees, wrapped), from phases the step-1 re-runs saved:
  quant     = phi_est(decision sample on-1) - target     trigger rule at the decision sample
  delay     = phi_est(on) - phi_est(on-1)                 the model's 1-sample decision-to-stim delay
  estimator = phi_own(on) - phi_est(on)                   NRO error + artifact/blanking (split below)
  chain     = phi_c4096(t) - phi_own(on)                  rate-specific front end: anti-alias lag +
                                                          bandpass redesigned at 250 Hz (0 at 4096 Hz)
  bandpass  = phi_zp(t) - phi_c4096(t)                    causal cheby10 18-24 Hz vs zero-phase truth
  sum       = phi_zp(t) - target = the step-1 zp error (checked pulse by pulse)
The estimator term is split with the step-3 re-runs that also saved kalBP (estimator input):
  NRO       = phi_kalBP(on) - phi_est(on)                 NRO vs analytic phase of its own input
  art/blank = phi_own(on) - phi_kalBP(on)                 clean vs Kalman-cleaned input, same bandpass
and paired runs (artifact on/off, Kalman window 12/28 ms / none) separate artifact from blanking.
The chain term is split offline (exact, linear filters):
  AA        = phi(bp4096(x)) - phi(bp4096(aa(x)))         4th-order Butterworth 100 Hz anti-alias
  BP250     = chain - AA                                  cheby10 redesigned at 250 Hz + resampling
Predictions use formulas and filter responses only (no pulse data):
  quant  nearest: mean 0, SD dphi/sqrt(12); predict: mean -dphi; shipped rule (|phi-T|<0.02 rad, first
         sample in the window): mean -0.02 rad + dphi/2, SD dphi/sqrt(12) when dphi < 0.04 rad, else
         mean 0, SD 0.04 rad/sqrt(12); dphi = 360 f/fs. The review's 180 f/fs is a first-sample-past-
         target rule, listed for reference.
  delay  +dphi
  filter terms: mean = angle of the spectrum-weighted cross-response, e.g. bandpass term
         = angle( sum |H_zp|^2 conj(H_bp) S ); spread from the coherence g of the two analytic signals:
         R = (pi/4) g 2F1(1/2,1/2;2;g^2), SD = sqrt(-2 ln R). Single-frequency values at fpk also listed.
  NRO    exact discretization, so predicted independent of fs (no closed form for the value)
  blanking: the Kalman runs its AR(2) model (resonance 26.5 Hz) open loop for width-1 samples;
         drift ~ 360 (f_AR - f_beta) (width-1)/fs per blanked stretch (order of magnitude)
Usage: python -I step3_budget.py <work dir> <results dir>
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.io as sio
import scipy.signal as sg
from scipy.special import hyp2f1

FS0 = 4096


def wrapd(x):
    return (np.asarray(x, float) + 180.0) % 360.0 - 180.0


def cstat(e):
    e = np.asarray(e, float)
    e = e[~np.isnan(e)]
    if len(e) < 5:
        return np.nan, np.nan, np.nan
    z = np.mean(np.exp(1j * np.radians(e)))
    R = abs(z)
    return float(np.degrees(np.angle(z))), float(np.degrees(np.sqrt(-2 * np.log(R)))) if R > 0 else np.inf, float(R)


def cheby10(fs):
    # = MATLAB fdesign.bandpass('N,Fp1,Fp2,Ap', 10, 18, 24, 1, fs) + design(.., 'cheby1') (checked below)
    return sg.cheby1(5, 1, [18, 24], btype='bandpass', fs=fs, output='sos')


def aa_sos():
    return sg.butter(4, 100, fs=FS0, output='sos')        # build_model aaFilter: butter(4, 100/(fs0/2))


def R_from_g(g):
    g = min(abs(g), 1 - 1e-12)
    return np.pi / 4 * g * hyp2f1(0.5, 0.5, 2.0, g * g)


def sd_from_g(g):
    return float(np.degrees(np.sqrt(-2 * np.log(R_from_g(g)))))


def interp_c(arr, pos):
    """value of complex arr at fractional 0-based position pos"""
    x = np.arange(len(arr), dtype=float)
    return np.interp(pos, x, arr.real) + 1j * np.interp(pos, x, arr.imag)


def main():
    work, res = Path(sys.argv[1]), Path(sys.argv[2])
    out = res / 'step3'
    out.mkdir(exist_ok=True)
    sm = work / 'pldbs_run' / 'SimulnkModel'
    raw = sio.loadmat(sm / 'dataset1.mat')['rawNot']
    assert abs(raw[0, 0] - 1 / FS0) < 1e-12
    raw = raw[:, 1].astype(float)
    refs = sio.loadmat(res / 'step1' / 'refs_info.mat', squeeze_me=True)
    fpk = float(refs['fpk'])
    info = dict(fpk=fpk)
    # ---------- zero-phase truth, same recipe as eval_phase (row j <-> j/4096 s) ----------
    b, a = sg.butter(2, 2, 'high', fs=FS0)
    x0 = sg.filtfilt(b, a, raw, padlen=3 * (max(len(a), len(b)) - 1))
    bz, az = sg.butter(2, [fpk - 2.5, fpk + 2.5], 'bandpass', fs=FS0)
    a_zp = sg.hilbert(sg.filtfilt(bz, az, x0, padlen=3 * (max(len(az), len(bz)) - 1)))
    zp_at = lambda t: interp_c(a_zp, t * FS0 - 1)          # row j (1-based) <-> j/4096 s
    ifreq = np.gradient(np.unwrap(np.angle(a_zp))) * FS0 / (2 * np.pi)
    if_at = lambda t: np.interp(t * FS0 - 1, np.arange(len(ifreq)), ifreq)
    # ---------- the model's input and its offline chains ----------
    I = sio.loadmat(work / 'runs' / 'ship4096' / 'index.mat', squeeze_me=True, struct_as_record=False)['idx']
    r4 = sio.loadmat([r for r in I if r.method == 2 and r.kind == 'phase'][0].file, squeeze_me=True)
    sim4 = r4['simout'].astype(float)
    # model sample i (0-based) runs at time i/4096 and reads rawNot row i (1-based) = raw[i-1];
    # at i = 0 (t = 0, before the first data point) the From Workspace block extrapolates
    xin = np.concatenate([[2 * raw[0] - raw[1]], raw[:len(sim4) - 1]])
    a_c4096 = sg.hilbert(sim4)                              # = REF.c4096
    y4 = sg.sosfilt(cheby10(FS0), xin)
    info['check_cheby10_4096_vs_model_rel_err'] = float(np.max(np.abs(y4[FS0:] - sim4[FS0:])) / np.max(np.abs(sim4)))
    a_off4 = sg.hilbert(y4)
    a_aa = sg.hilbert(sg.sosfilt(cheby10(FS0), sg.sosfilt(aa_sos(), xin)))   # bp4096(aa(x)), offline
    c_at = lambda t: interp_c(a_c4096, t * FS0)            # sample i (0-based) <-> i/4096 s
    aa_at = lambda t: interp_c(a_aa, t * FS0)
    # 250 Hz causal data really are aa(x) sampled at n/250 (row n <-> n/250 s)
    d250 = sio.loadmat(sm / 'dataset1_fs250_causal.mat')['rawNot']
    xa = sg.sosfilt(aa_sos(), raw)                          # raw[k] <-> (k+1)/4096 s
    xa_at = np.interp(d250[:, 0], (np.arange(len(raw)) + 1) / FS0, xa)
    info['check_250causal_is_aa_sampled_rel_err'] = float(np.max(np.abs(xa_at[250:] - d250[250:, 1])) / np.max(np.abs(d250[:, 1])))
    I2 = np.atleast_1d(sio.loadmat(work / 'runs' / 'port_250p_noart' / 'index.mat', squeeze_me=True, struct_as_record=False)['idx'])
    sim2 = sio.loadmat(I2[0].file, squeeze_me=True)['simout'].astype(float)
    xin2 = np.concatenate([[2 * d250[0, 1] - d250[1, 1]], d250[:len(sim2) - 1, 1]])
    y2 = sg.sosfilt(cheby10(250), xin2)
    info['check_cheby10_250_vs_model_rel_err'] = float(np.max(np.abs(y2[250:] - sim2[250:])) / np.max(np.abs(sim2)))
    # 'ideal' (zero-phase) 250 Hz data: resample(x,125,2048) puts y(m) at the time of x(1) + (m-1)/250
    # = 1/4096 + (m-1)/250 s, but the file labels it m/250 s. Test both alignments against a
    # zero-phase 100 Hz low-pass of x, and fit the shift.
    di = sio.loadmat(sm / 'dataset1_fs250_ideal.mat')['rawNot']
    xl = sg.sosfiltfilt(sg.butter(8, 100, fs=FS0, output='sos'), raw)
    tk = (np.arange(len(raw)) + 1) / FS0
    m = np.arange(250, len(di) - 250)
    e_label = np.std(di[m, 1] - np.interp(di[m, 0], tk, xl)) / np.std(di[m, 1])
    e_true = np.std(di[m, 1] - np.interp(1 / FS0 + m / 250, tk, xl)) / np.std(di[m, 1])   # row m (0-based) = y(m+1)
    lags = np.linspace(-8e-3, 8e-3, 1601)
    errs = [np.std(di[m, 1] - np.interp(di[m, 0] + L, tk, xl)) for L in lags]
    best = float(lags[int(np.argmin(errs))])
    info['ideal_data_timing'] = dict(rel_err_at_file_label=float(e_label), rel_err_at_resample_time=float(e_true),
                                     best_shift_ms=best * 1e3, expected_shift_ms=(1 / FS0 - 1 / 250) * 1e3,
                                     lag_deg_at_fpk=float(-best * 360 * fpk))
    # ---------- spectrum of the clean recording over the analysis window ----------
    seg = x0[2 * FS0:62 * FS0]
    f, S = sg.welch(seg, fs=FS0, window='hann', nperseg=8 * FS0, noverlap=4 * FS0, detrend=False)
    band = (f > 3) & (f < 100)
    f, S = f[band], S[band]
    H4 = sg.sosfreqz(cheby10(FS0), worN=f, fs=FS0)[1]
    H250 = sg.sosfreqz(cheby10(250), worN=f, fs=250)[1]
    Haa = sg.sosfreqz(aa_sos(), worN=f, fs=FS0)[1]
    Hzp = np.abs(sg.freqz(bz, az, worN=f, fs=FS0)[1]) ** 2  # filtfilt
    L = info['ideal_data_timing']['best_shift_ms'] * 1e-3   # data at label tau hold x(tau + L)
    pred = {}

    def cross(Ha, Hb):
        """mean and SD of phase(a) - phase(b) for a = Ha x, b = Hb x (analytic), x with spectrum S"""
        c = np.sum(Ha * np.conj(Hb) * S)
        g = c / np.sqrt(np.sum(np.abs(Ha) ** 2 * S) * np.sum(np.abs(Hb) ** 2 * S))
        return float(np.degrees(np.angle(c))), sd_from_g(g), float(abs(g))

    pred['bandpass'] = cross(Hzp, H4)                       # phi_zp - phi_c4096
    pred['AA'] = cross(H4, H4 * Haa)                        # phi(bp4096 x) - phi(bp4096 aa x)
    pred['BP250'] = cross(H4 * Haa, H250 * Haa)             # phi(bp4096 aa x) - phi(bp250 aa x)
    pred['chain'] = cross(H4, H250 * Haa)
    Hid = H250 * np.exp(2j * np.pi * f * L)                 # 'ideal': zero-phase AA, data shifted by L
    pred['chain_ideal'] = cross(H4, Hid)
    pred['chain_ideal_if_labels_were_right'] = cross(H4, H250)
    at = lambda sos, fs_: float(np.degrees(np.angle(sg.sosfreqz(sos, worN=[fpk], fs=fs_)[1][0])))
    pred['at_fpk'] = dict(aa_phase=at(aa_sos(), FS0), bp4096_phase=at(cheby10(FS0), FS0), bp250_phase=at(cheby10(250), 250))
    w = np.array([fpk - 0.05, fpk + 0.05])
    ph = np.unwrap(np.angle(sg.sosfreqz(cheby10(FS0), worN=w, fs=FS0)[1]))
    pred['at_fpk']['bp4096_group_delay_ms'] = float(-(ph[1] - ph[0]) / (2 * np.pi * 0.1) * 1000)
    info['predictions'] = pred
    # ---------- continuous (every sample, 2-60 s) checks of the filter predictions ----------
    i4 = np.arange(2 * FS0, 60 * FS0)
    t4 = i4 / FS0
    info['continuous'] = dict(
        bandpass=cstat(np.degrees(np.angle(zp_at(t4) * np.conj(a_c4096[i4])))),
        AA=cstat(np.degrees(np.angle(a_off4[i4] * np.conj(a_aa[i4])))))
    a2 = sg.hilbert(sim2)
    n2 = np.arange(2 * 250, 60 * 250)
    t2 = n2 / 250.0
    info['continuous']['chain'] = cstat(np.degrees(np.angle(c_at(t2) * np.conj(a2[n2]))))
    info['continuous']['BP250'] = cstat(np.degrees(np.angle(aa_at(t2) * np.conj(a2[n2]))))
    info['truth_IF_quantiles_Hz'] = [float(q) for q in np.percentile(ifreq[2 * FS0:60 * FS0], [5, 25, 50, 75, 95])]
    # ---------- per-pulse decomposition, step-1 runs (NRO phase sweeps) ----------
    P = pd.read_csv(res / 'step1' / 'pulses.csv')
    P = P[(P.kind == 'phase') & (P.method == 2)].copy()
    tgt = P.tgt_model_deg.values
    P['quant'] = wrapd(P.ph_est_at_on_minus1_deg - tgt)
    P['delay'] = wrapd(P.ph_est_at_on_deg - P.ph_est_at_on_minus1_deg)
    P['estimator'] = wrapd(P.e_own_deg - wrapd(P.ph_est_at_on_deg - tgt))
    P['chain'] = wrapd(P.e_c4096_deg - P.e_own_deg)
    P['bandpass'] = wrapd(P.e_zp_deg - P.e_c4096_deg)
    tot = wrapd(P.quant + P.delay + P.estimator + P.chain + P.bandpass)
    info['telescoping_max_err_deg'] = float(np.max(np.abs(wrapd(tot - P.e_zp_deg))))
    t = P.t_s.values
    P['AA'] = np.where(P.fs == 250, np.degrees(np.angle(interp_c(a_off4, t * FS0) * np.conj(aa_at(t)))), 0.0)
    P['BP250'] = wrapd(P.chain - P.AA)                      # chain = AA + BP250 at 250 Hz
    P['if_hz'] = if_at(t)
    info['check_c4096_vs_offline_bp4096_deg'] = float(np.max(np.abs(np.degrees(np.angle(c_at(t) * np.conj(interp_c(a_off4, t * FS0)))))))
    rows = []
    for tag, G in P.groupby('tag', sort=False):
        fs = int(G.fs.iloc[0])
        fbar = float(np.median(G.if_hz))
        dphi = 360 * fbar / fs
        rule = 'predict' if '250p' in tag else ('shipped' if tag in ('ship4096', 'port_250orig') else 'nearest')
        if rule == 'predict':
            q = (-dphi, dphi / np.sqrt(12))
        elif rule == 'nearest':
            q = (0.0, dphi / np.sqrt(12))
        elif np.radians(dphi) < 0.04:
            q = (np.degrees(-0.02) + dphi / 2, dphi / np.sqrt(12))
        else:
            q = (0.0, np.degrees(0.04 / np.sqrt(12)))
        is250 = fs == 250
        ideal = 'ideal' in tag
        ch = pred['chain_ideal'] if ideal else pred['chain']
        predicted = dict(quant=q, delay=(dphi, 0.0), estimator=(np.nan, np.nan),
                         chain=(ch[0], ch[1]) if is250 else (0.0, 0.0),
                         AA=(pred['AA'][0], pred['AA'][1]) if is250 and not ideal else (0.0, 0.0),
                         BP250=(pred['BP250'][0], pred['BP250'][1]) if is250 and not ideal else ((np.nan, np.nan) if is250 else (0.0, 0.0)),
                         bandpass=(pred['bandpass'][0], pred['bandpass'][1]))
        psum = sum(predicted[k][0] for k in ('quant', 'delay', 'chain', 'bandpass'))
        for term in ['quant', 'delay', 'estimator', 'chain', 'AA', 'BP250', 'bandpass', 'TOTAL']:
            col = 'e_zp_deg' if term == 'TOTAL' else term
            mm, sd, R = cstat(G[col])
            pm, ps = (psum, np.nan) if term == 'TOTAL' else predicted[term]
            rows.append(dict(tag=tag, fs=fs, rule=rule, term=term, n=len(G), median_IF_Hz=fbar,
                             predicted_mean=pm, measured_mean=mm, predicted_sd=ps, measured_sd=sd, measured_R=R,
                             review_first_sample_mean=(180 * fbar / fs if term == 'quant' else np.nan)))
    T = pd.DataFrame(rows)
    T.to_csv(out / 'step3_terms_by_condition.csv', index=False)
    P[['tag', 'run', 'tgt_paper_deg', 'on', 't_s', 'quant', 'delay', 'estimator', 'chain', 'AA', 'BP250', 'bandpass',
       'e_zp_deg', 'if_hz']].to_csv(out / 'step3_pulse_terms.csv', index=False)
    # ---------- estimator split: NRO vs artifact/blanking (step-3 re-runs with kalBP) ----------
    s3 = res / 'step3' / 's3_rescored' / 'pulses.csv'
    if s3.exists():
        Q = pd.read_csv(s3)
        Q = Q[Q.kind == 'phase'].copy()
        Q['NRO'] = wrapd(Q.ph_kalbp_at_on_deg - Q.ph_est_at_on_deg)
        Q['art_blank'] = wrapd((Q.e_own_deg + Q.tgt_intended_deg) - Q.ph_kalbp_at_on_deg)
        Q['estimator'] = wrapd(Q.e_own_deg - wrapd(Q.ph_est_at_on_deg - Q.tgt_intended_deg))
        assert np.max(np.abs(wrapd(Q.NRO + Q.art_blank - Q.estimator))) < 1e-6
        srows = []
        for tag, G in Q.groupby('tag', sort=False):
            d = dict(tag=tag, fs=int(G.fs.iloc[0]), width_ms=float(G.width_ms.iloc[0]), n=len(G))
            for k in ('estimator', 'NRO', 'art_blank', 'e_zp_deg'):
                mm, sd, R = cstat(G[k])
                d[k + '_mean'], d[k + '_sd'] = mm, sd
            d['max_abs_art_blank'] = float(np.max(np.abs(G.art_blank)))
            srows.append(d)
        Sx = pd.DataFrame(srows)
        Sx.to_csv(out / 'step3_estimator_split.csv', index=False)
        print(Sx.round(2).to_string(index=False))
        # fix check: Elliot's 'ideal' model on correctly time-labelled zero-phase data
        if (Q.tag == 's3_port_250n_idealfix').any():
            frows = []
            for name, G in (
                    ('port_250n (causal anti-alias, step 1)', P[P.tag == 'port_250n']),
                    ('port_250n_ideal (Elliot, labels 3.76 ms late, step 1)', P[P.tag == 'port_250n_ideal']),
                    ('s3_port_250n_idealfix (same model, correct labels)', Q[Q.tag == 's3_port_250n_idealfix'])):
                ch = wrapd(G.e_c4096_deg - G.e_own_deg)
                d = dict(condition=name, n=len(G))
                for k, v in (('chain', ch), ('zp_total', G.e_zp_deg), ('c4096_total', G.e_c4096_deg)):
                    mm, sd, R = cstat(v)
                    d[k + '_mean'], d[k + '_sd'] = mm, sd
                frows.append(d)
            Fx = pd.DataFrame(frows)
            Fx['chain_predicted'] = [pred['chain'][0], pred['chain_ideal'][0], pred['chain_ideal_if_labels_were_right'][0]]
            Fx.to_csv(out / 'step3_idealfix.csv', index=False)
            print(Fx.round(2).to_string(index=False))
    # AR(2) drift during blanking (order of magnitude)
    fAR = {}
    for fs, A in ((FS0, (1.9979830, -0.99963582)), (250, (1.56767959495, -0.994049960153))):
        p = np.roots([1, -A[0], -A[1]])
        fAR[fs] = float(abs(np.angle(p[0])) * fs / (2 * np.pi))
    info['kalman_AR2_resonance_Hz'] = fAR
    info['blanking_drift_pred_deg'] = {f'{fs}Hz_{w}ms': 360 * (fAR[fs] - fpk) * (np.floor(w * 1e-3 * fs) - 1) / fs
                                      for fs, w in ((FS0, 12), (250, 12), (250, 28))}
    (out / 'step3_predictions.json').write_text(json.dumps(info, indent=1, default=float))
    print(json.dumps(info, indent=1, default=float))
    pd.set_option('display.width', 250)
    print(T.round(2).to_string(index=False))


if __name__ == '__main__':
    main()
