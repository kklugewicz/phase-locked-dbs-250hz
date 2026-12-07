function REF = make_refs(runRoot, c4096File)
%MAKE_REFS The two references shared by every rate (step 1 of the review).
%   zp    : zero-phase truth from the ORIGINAL 4096 Hz recording, built exactly as
%           analysis/eval_phase.m builds it (2 Hz HP, Welch peak in 13-30 Hz, 4th-order
%           Butterworth peak +/- 2.5 Hz, filtfilt, hilbert). Row j <-> time j/4096 s.
%   c4096 : the 4096 Hz causal chain: hilbert of `simout` from a 4096 Hz shipped-bandpass run
%           (the model's own cheby10 bandpass on the clean input). Sample i <-> time (i-1)/4096.
%   Pulse at time t is scored at zp row t*4096 and at c4096 sample t*4096 + 1.
FS0 = 4096;
S0 = load(fullfile(runRoot, 'SimulnkModel', 'dataset1.mat'), 'rawNot');
assert(abs(S0.rawNot(1,1) - 1/FS0) < 1e-12 && abs(median(diff(S0.rawNot(:,1))) - 1/FS0) < 1e-12, 'rawNot time column is not j/4096');
x0 = S0.rawNot(:, 2);
[b, a] = butter(2, 2/(FS0/2), 'high');  x0 = filtfilt(b, a, x0);
[P, f] = pwelch(x0(2*FS0:min(end, 62*FS0)), 2*FS0, FS0, [], FS0);
sel = f >= 13 & f <= 30;  fs_ = f(sel);  [~, i] = max(P(sel));  fpk = fs_(i);
[b, a] = butter(2, [fpk-2.5 fpk+2.5]/(FS0/2));
REF.zp = hilbert(filtfilt(b, a, x0));
REF.fpk = fpk;
REF.zp_band = [fpk-2.5 fpk+2.5];
C = load(c4096File, 'simout', 'fs', 'model', 'dt', 't0');
assert(C.fs == FS0 && C.t0 == 0 && abs(C.dt - 1/FS0) < 1e-15, 'c4096 source is not a 4096 Hz run starting at t=0');
REF.c4096 = hilbert(C.simout(:));
REF.c4096_src = c4096File;
REF.FS0 = FS0;
% fingerprints, so every caller can show it used the same references
REF.zp_fp = sum(abs(REF.zp(1:97:end)));
REF.c_fp  = sum(abs(REF.c4096(1:97:end)));
end
