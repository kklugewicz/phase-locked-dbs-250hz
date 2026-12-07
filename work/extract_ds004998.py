"""Second patient (step 5): pull the 16 STN LFP channels out of the ds004998 .fif (MEG+LFP, 2 kHz)
and build the pilot's level-averaged bipolar pairs (pilot/extract.py + pilot/psd.py, same recipe).
Directional lead, 8 contacts per side: levels = [c0, mean(c1..c3), mean(c4..c6), c7]; pair i-(i+1).
Usage (project venv with mne): python -I extract_ds004998.py <fif> <out.npz>
"""
import sys

import mne
import numpy as np
import scipy.signal as sg

fif, out = sys.argv[1], sys.argv[2]
raw = mne.io.read_raw_fif(fif, preload=False, verbose='error')
right = ['EEG00%d' % i for i in range(1, 9)]
left = ['EEG0%d' % i for i in range(33, 41)]
picks = [c for c in right + left if c in raw.ch_names]
assert len(picks) == 16, picks
raw.pick(picks)
d = raw.get_data() * 1e6                  # volts -> uV
fs = float(raw.info['sfreq'])
print('fs', fs, 'shape', d.shape, 'dur %.1f s' % (d.shape[1] / fs), 'highpass', raw.info['highpass'], 'lowpass', raw.info['lowpass'])


def levels(c):
    return [c[0], c[1:4].mean(0), c[4:7].mean(0), c[7]]


bip = {}
for hemi, blk in (('R', d[0:8]), ('L', d[8:16])):
    L = levels(blk)
    for i in range(3):
        bip[f'{hemi}{i}-{i + 1}'] = L[i] - L[i + 1]
for name, x in bip.items():
    f, P = sg.welch(x - x.mean(), fs=fs, nperseg=int(2 * fs))
    m = (f >= 3) & (f <= 45) & ~((f >= 12) & (f <= 32))
    p = np.polyfit(np.log10(f[m]), np.log10(P[m]), 1)
    ap = 10 ** np.polyval(p, np.log10(f))
    b = (f >= 12) & (f <= 32)
    ratio = P[b] / ap[b]
    k = np.argmax(ratio)
    print(f'{name}: peak {f[b][k]:.1f} Hz, peak/aperiodic {ratio[k]:.2f}, rms {x.std():.1f} uV')
np.savez(out, fs=fs, ch=np.array(picks), **{k.replace('-', '_'): v.astype(np.float64) for k, v in bip.items()})
print('saved', out)
