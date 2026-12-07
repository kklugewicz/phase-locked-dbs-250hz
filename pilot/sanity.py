import sys, math, numpy as np
sys.path.insert(0, '/tmp/claude-0/-home-user/1a5eae22-5f36-5131-8cfb-8d7330a628f1/scratchpad/pilot')
from estimators import *
def cstats(e):
    e = e[~np.isnan(e)]
    R = abs(np.mean(np.exp(1j*e)))
    return np.degrees(np.angle(np.mean(np.exp(1j*e)))), np.degrees(np.sqrt(-2*np.log(R)))
for fs in (2000.0, 250.0):
    t = np.arange(int(20*fs))/fs
    for f in (16.0, 18.0, 25.0):
        s = np.cos(2*np.pi*f*t + 0.3)
        true = wrap(2*np.pi*f*t + 0.3)
        sl = slice(int(10*fs), None)
        f0 = 16.0
        res = {}
        y,_ = cheby_prefilter(s, fs, f0 if f<20 else 25.0); p,_ = nro(y, fs, f0 if f<20 else 25.0); res['cheb+NRO(fc=%g)'%(f0 if f<20 else 25)] = p
        k = 8.0/f0
        p,_ = oscilltrack(s, fs, f0, 2*np.pi*8.0/fs); res['OscillTrack fc=16'] = p
        p,fr,_ = sogi_fll(s, fs, f0, k, 0.0, 'tustin_pw'); res['SOGI fixed tustin'] = p
        p,fr,_ = sogi_fll(s, fs, f0, k, 0.0, 'euler'); res['SOGI fixed euler'] = p
        p,fr1,_ = sogi_fll(s, fs, f0, k, 50.0, 'tustin_pw'); res['SOGI-FLL tustin'] = p
        p,fr2,_ = sogi_fll(s, fs, f0, k, 50.0, 'euler'); res['SOGI-FLL euler'] = p
        p,_ = echt(s, fs, f0 if f<20 else 25.0); res['ecHT'] = p
        p = zero_crossing(s, fs, f0 if f<20 else 25.0); res['ZC'] = p
        print(f'fs={fs:.0f} f={f}:  FLL tustin f_est={fr1[-1]:.3f}  FLL euler f_est={fr2[-1]:.3f}')
        for kname, p in res.items():
            m, sd = cstats(wrap(p[sl]-true[sl]))
            print(f'   {kname:22s} bias {m:7.2f} deg  sd {sd:6.2f}')
