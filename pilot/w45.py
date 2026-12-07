"""Share of gated pulses within +/-45 deg for Cheby+NRO: 2 kHz vs naive 250 Hz implant vs calibrated+scheduled."""
import sys, json, numpy as np, scipy.signal as sg
sys.path.insert(0, '/tmp/claude-0/-home-user/1a5eae22-5f36-5131-8cfb-8d7330a628f1/scratchpad/pilot')
from estimators import *
from run_pilot import ground_truth, FS, DEC, FSL, evaluate, implant_frontend, frontend_phase
z = np.load('/tmp/claude-0/-home-user/1a5eae22-5f36-5131-8cfb-8d7330a628f1/scratchpad/pilot/bipolar.npz')
rows = []
for ch, fpk in (('R1-2', 16.0), ('L2-3', 15.5)):
    x0 = z[ch].astype(float); x0 -= x0.mean()
    for (up, down) in ((1, 1), (16, 25), (8, 15)):
        c = down / up
        x = sg.resample_poly(x0, up, down) if c != 1 else x0
        f0 = fpk * c
        tph, tamp, tif = ground_truth(x, f0)
        thr = np.percentile(tamp[int(10*FS):-int(5*FS)], 75)
        xh = sg.lfilter(*sg.butter(1, 1.0, 'highpass', fs=FS), x)
        xi = implant_frontend(x)
        comp = -frontend_phase(f0)
        half_bw = 2.5 * c
        out = dict(ch=ch, f0=round(f0, 1))
        for tag, xx, fs_ in (('2000', xh, FS), ('250imp', xi, FSL)):
            y, _ = cheby_prefilter(xx, fs_, f0, half_bw=half_bw)
            p = nro(y, fs_, f0)[0]
            fc = np.full(len(xx), f0)
            r = evaluate(p, fc, tph, tamp, thr, fs_, comp=0.0)
            out[tag + '_snap'] = (r['snap_gated']['bias'], r['snap_gated']['sd'], r['snap_gated']['w45'], r['snap_gated']['w90'])
            if tag == '250imp':
                rc = evaluate(p, fc, tph, tamp, thr, fs_, comp=comp)
                out['250imp_calsched'] = (rc['sched_gated']['bias'], rc['sched_gated']['sd'], rc['sched_gated']['w45'], rc['sched_gated']['w90'])
                out['250imp_calsnap'] = (rc['snap_gated']['bias'], rc['snap_gated']['sd'], rc['snap_gated']['w45'], rc['snap_gated']['w90'])
                out['250imp_sched'] = (r['sched_gated']['bias'], r['sched_gated']['sd'], r['sched_gated']['w45'], r['sched_gated']['w90'])
        rows.append(out)
        print(json.dumps({k: (tuple(round(v, 1) for v in val) if isinstance(val, tuple) else val) for k, val in out.items()}), flush=True)
json.dump(rows, open('/tmp/claude-0/-home-user/1a5eae22-5f36-5131-8cfb-8d7330a628f1/scratchpad/pilot/w45.json', 'w'), indent=1)
