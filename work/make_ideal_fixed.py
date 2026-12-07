"""Corrected 'ideal' (zero-phase anti-alias) 250 Hz data for the step-3 fix check.

Elliot's build_model 'ideal' path uses y = resample(x, 125, 2048) and labels y(m) as m/250 s, but
resample keeps y(1) at the time of x(1) = 1/4096 s, so y(m) is really 1/4096 + (m-1)/250 s: every
sample is labelled 3.756 ms too late (about 30 deg at 22.5 Hz), which hides the anti-alias fix.
Here: the same zero-phase anti-alias filter build_model uses for the 'ideal' templates
(filtfilt of butter(4, 100 Hz)), then sampled exactly at the labelled times n/250 s, the same way
the 'causal' data are made (interp1 on rows j <-> j/4096 s).
Usage: python -I make_ideal_fixed.py <SimulnkModel dir>
"""
import sys
from pathlib import Path

import numpy as np
import scipy.io as sio
import scipy.signal as sg

FS0, FS = 4096, 250
d = Path(sys.argv[1])
raw = sio.loadmat(d / 'dataset1.mat')['rawNot']
assert abs(raw[0, 0] - 1 / FS0) < 1e-12 and abs(np.median(np.diff(raw[:, 0])) - 1 / FS0) < 1e-12
x = raw[:, 1].astype(float)
b, a = sg.butter(4, 100 / (FS0 / 2))
xf = sg.filtfilt(b, a, x, padtype='odd', padlen=3 * (max(len(a), len(b)) - 1))   # MATLAB filtfilt padding
n = np.arange(1, int(np.floor(len(x) * FS / FS0)) + 1)
y = np.interp(n / FS, raw[:, 0], xf)
out = d / 'dataset1_fs250_ideal_fixed.mat'
sio.savemat(out, {'rawNot': np.column_stack([n / FS, y])})
# check: against a zero-phase 100 Hz low-pass of x, the best time shift must now be ~0
xl = sg.sosfiltfilt(sg.butter(8, 100, fs=FS0, output='sos'), x)
m = np.arange(250, len(y) - 250)
lags = np.linspace(-8e-3, 8e-3, 1601)
errs = [np.std(y[m] - np.interp(n[m] / FS + L, raw[:, 0], xl)) for L in lags]
old = sio.loadmat(d / 'dataset1_fs250_ideal.mat')['rawNot']
errs_old = [np.std(old[m, 1] - np.interp(old[m, 0] + L, raw[:, 0], xl)) for L in lags]
print(f'wrote {out}: {len(y)} rows; best shift fixed {lags[int(np.argmin(errs))] * 1e3:+.3f} ms, '
      f'Elliot ideal {lags[int(np.argmin(errs_old))] * 1e3:+.3f} ms, causal-style labels n/250 s')
