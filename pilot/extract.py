import sys, numpy as np, mne
fif, out = sys.argv[1], sys.argv[2]
raw = mne.io.read_raw_fif(fif, preload=False, verbose='error')
right = ['EEG00%d' % i for i in range(1, 9)]
left = ['EEG0%d' % i for i in range(33, 41)]
picks = [c for c in right + left if c in raw.ch_names]
raw.pick(picks)
d = raw.get_data()  # volts
print('fs', raw.info['sfreq'], 'shape', d.shape, 'dur', d.shape[1] / raw.info['sfreq'])
np.savez(out, data=d.astype(np.float32), ch=np.array(picks), fs=raw.info['sfreq'])
