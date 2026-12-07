import sys, numpy as np, scipy.signal as sg
sys.path.insert(0, '/tmp/claude-0/-home-user/1a5eae22-5f36-5131-8cfb-8d7330a628f1/scratchpad/pilot')
from estimators import *
from run_pilot import ground_truth, circ, FS, DEC, FSL, evaluate
z = np.load('/tmp/claude-0/-home-user/1a5eae22-5f36-5131-8cfb-8d7330a628f1/scratchpad/pilot/bipolar.npz')
x = z['R1-2'].astype(float); x -= x.mean(); f0 = 16.0
tph, tamp, tif = ground_truth(x, f0)
thr = np.percentile(tamp[int(10*FS):-int(5*FS)], 75)
xl = sg.decimate(x, DEC, ftype='fir', zero_phase=True)
xl = sg.lfilter(*sg.butter(1, 1.0, 'highpass', fs=FSL), xl)
hi = np.arange(len(xl))*DEC
m = (hi > 10*FS) & (hi < len(tph)-5*FS)
g = tamp[hi[m]] > thr
def report(lab, p, fr):
    r = evaluate(p, fr, tph, tamp, thr, FSL)
    e = wrap(p[m][g] - tph[hi[m]][g])
    c = circ(e)
    fb = fr[m][g]
    print(f'{lab:48s} trig bias {r["snap_gated"]["bias"]:6.1f} sd {r["snap_gated"]["sd"]:5.1f} | cont bias {c["bias"]:6.1f} sd {c["sd"]:5.1f} | f_est in bursts mean {fb.mean():5.2f} sd {fb.std():4.2f}  clamp% {100*np.mean((fr<=12.01)|(fr>=33.99)):4.1f}')
yb, _ = cheby_prefilter(xl, FSL, f0)
_, _, a0 = sogi_fll(xl, FSL, f0, 0.5, 0.0)
_, _, ab = sogi_fll(yb, FSL, f0, 0.5, 0.0)
for B in (5.0, 8.0):
    k = B/f0
    p, fr, _ = sogi_fll(xl, FSL, f0, k, 0.0); report(f'SOGI fixed B={B}', p, fr)
    for gam in (2.0, 5.0, 20.0):
        for q in (50, 75, 90):
            floor = np.percentile(a0, q)
            p, fr, _ = sogi_fll(xl, FSL, f0, k, gam, amp_floor=floor); report(f'SOGI-FLL B={B} g={gam} floor=p{q}', p, fr)
# FLL on prefiltered input (Chebyshev 5 Hz) -> SOGI tracks phase on narrowband input
for gam in (5.0, 20.0):
    floor = np.percentile(ab, 75)
    p, fr, _ = sogi_fll(yb, FSL, f0, 8.0/f0, gam, amp_floor=floor); report(f'Cheby->SOGI-FLL B=8 g={gam} floor=p75', p, fr)
p, fr, _ = sogi_fll(yb, FSL, f0, 8.0/f0, 0.0); report('Cheby->SOGI fixed B=8', p, fr)
# oracle: SOGI with center frequency = true instantaneous frequency (upper bound of what an FLL could give)
def sogi_oracle(v, fs, ftrack, k):
    import math
    T = 1/fs; x1=x2=0.0; vprev=0.0; ph=np.empty(len(v))
    for i in range(len(v)):
        w = 2*math.pi*ftrack[i]; wp=(2/T)*math.tan(w*T/2); h=wp*T/2; kh=k*h
        r1=(1-kh)*x1-h*x2+kh*(v[i]+vprev); r2=h*x1+x2; det=(1+kh)+h*h
        x1,x2=(r1-h*r2)/det,(h*r1+(1+kh)*r2)/det; ph[i]=math.atan2(x2,x1); vprev=v[i]
    return ph
ftrue_lo = np.clip(tif[::DEC][:len(xl)], 12, 34)
for B in (5.0, 8.0):
    p = sogi_oracle(xl, FSL, ftrue_lo, B/f0); report(f'ORACLE SOGI (true IF, non-causal) B={B}', p, ftrue_lo)
