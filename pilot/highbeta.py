"""Time-scale the real recording so its beta peak moves from 16 Hz to ~25 Hz and ~30 Hz,
then rerun the key estimators (tests how the 250 Hz penalty grows with frequency)."""
import sys, json, numpy as np, scipy.signal as sg
sys.path.insert(0, '/tmp/claude-0/-home-user/1a5eae22-5f36-5131-8cfb-8d7330a628f1/scratchpad/pilot')
from estimators import *
from run_pilot import ground_truth, circ, FS, DEC, FSL, evaluate, implant_frontend, frontend_phase
z = np.load('/tmp/claude-0/-home-user/1a5eae22-5f36-5131-8cfb-8d7330a628f1/scratchpad/pilot/bipolar.npz')
rows = []
for ch, fpk in (('R1-2', 16.0), ('L2-3', 15.5)):
    x0 = z[ch].astype(float); x0 -= x0.mean()
    for (up, down) in ((1, 1), (16, 25), (8, 15)):   # scale factor c = down/up -> f0' = f0*c
        c = down / up
        x = sg.resample_poly(x0, up, down) if c != 1 else x0   # same samples read faster = freq*c
        f0 = fpk * c
        tph, tamp, tif = ground_truth(x, f0)
        thr = np.percentile(tamp[int(10*FS):-int(5*FS)], 75)
        bh, ah = sg.butter(1, 1.0, 'highpass', fs=FS)
        xh = sg.lfilter(bh, ah, x)
        xl = sg.decimate(x, DEC, ftype='fir', zero_phase=True)
        xl = sg.lfilter(*sg.butter(1, 1.0, 'highpass', fs=FSL), xl)
        xi = implant_frontend(x)
        comp = -frontend_phase(f0)
        half_bw = 2.5 * c  # keep relative bandwidth (Q) constant across the scaled copies
        for tag, xx, fs_ in (('2000', xh, FS), ('250', xl, FSL), ('250imp', xi, FSL)):
            fc = np.full(len(xx), f0)
            y, _ = cheby_prefilter(xx, fs_, f0, half_bw=half_bw)
            for lab, p in (('Cheby+NRO', nro(y, fs_, f0)[0]), ('ecHT', echt(xx, fs_, f0)[0]),
                           ('SOGI fixed', sogi_fll(xx, fs_, f0, 8.0*c/f0, 0.0)[0])):
                r = evaluate(p, fc, tph, tamp, thr, fs_, comp=0.0)
                rc = evaluate(p, fc, tph, tamp, thr, fs_, comp=comp) if tag == '250imp' else None
                rows.append(dict(ch=ch, f0=round(f0, 1), fs=tag, est=lab,
                                 snap_bias=r['snap_gated']['bias'], snap_sd=r['snap_gated']['sd'],
                                 sched_bias=r['sched_gated']['bias'], sched_sd=r['sched_gated']['sd'],
                                 cal_sched_bias=(rc['sched_gated']['bias'] if rc else None),
                                 cal_sched_sd=(rc['sched_gated']['sd'] if rc else None),
                                 w45=r['snap_gated']['w45']))
                q = rows[-1]
                print(f"{ch} f0={q['f0']:5.1f} {tag:7s} {lab:11s} snap {q['snap_bias']:6.1f}/{q['snap_sd']:5.1f}  sched {q['sched_bias']:6.1f}/{q['sched_sd']:5.1f}" +
                      (f"  calib+sched {q['cal_sched_bias']:6.1f}/{q['cal_sched_sd']:5.1f}" if rc else ''), flush=True)
json.dump(rows, open('/tmp/claude-0/-home-user/1a5eae22-5f36-5131-8cfb-8d7330a628f1/scratchpad/pilot/highbeta.json', 'w'), indent=1)
