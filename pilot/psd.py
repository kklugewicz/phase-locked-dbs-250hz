import numpy as np, scipy.signal as sg
z = np.load('/tmp/claude-0/-home-user/1a5eae22-5f36-5131-8cfb-8d7330a628f1/scratchpad/pilot/lfp_6m9kB5.npz')
d = z['data'].astype(float) * 1e6  # µV
fs = float(z['fs']); ch = list(z['ch'])
def levels(block):
    c = block
    return [c[0], c[1:4].mean(0), c[4:7].mean(0), c[7]]
out = {}
for hemi, blk in (('R', d[0:8]), ('L', d[8:16])):
    L = levels(blk)
    for i in range(3):
        out[f'{hemi}{i}-{i+1}'] = L[i] - L[i+1]
for name, x in out.items():
    f, P = sg.welch(x - x.mean(), fs=fs, nperseg=int(2*fs))
    m = (f >= 3) & (f <= 45) & ~((f >= 12) & (f <= 32))
    p = np.polyfit(np.log10(f[m]), np.log10(P[m]), 1)
    ap = 10 ** np.polyval(p, np.log10(f))
    b = (f >= 12) & (f <= 32)
    ratio = P[b] / ap[b]
    k = np.argmax(ratio)
    print(f'{name}: peak {f[b][k]:.1f} Hz, peak/aperiodic {ratio[k]:.2f}, rms {x.std():.1f} uV, line50 {P[np.argmin(abs(f-50))]:.3g}')
np.savez('/tmp/claude-0/-home-user/1a5eae22-5f36-5131-8cfb-8d7330a628f1/scratchpad/pilot/bipolar.npz', fs=fs, **out)
