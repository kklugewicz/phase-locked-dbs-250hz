function info = build_lo4()
%BUILD_LO4 Step 4: the low-order bandpass variant of each base model.
%   The 5-biquad 10th-order Chebyshev (18-24 Hz) is replaced, in BOTH places it runs (Kalman
%   path feeding the estimators, and the root reference `Filter`), by the pilot's prefilter:
%   cheby1, prototype order 2 -> 4th-order bandpass, 0.5 dB ripple, fc +/- 2.5 Hz, designed at fs.
%   fc = beta peak of the FIRST half of the recording only (2-31 s; same recipe as eval_phase:
%   2 Hz high-pass, Welch 2 s Hamming, peak in 13-30 Hz), so the test half never shapes the filter.
%   Then each variant's Simulink filter is checked against the same SOS run offline.
W = 'C:\Users\kylek\Documents\DSP Project\work';
runRoot = fullfile(W, 'pldbs_run');
addpath(W, fullfile(runRoot, 'analysis250'), fullfile(runRoot, 'analysis'), fullfile(runRoot, 'SimulnkModel'));
FS0 = 4096;
S = load(fullfile(runRoot, 'SimulnkModel', 'dataset1.mat'), 'rawNot');
x = S.rawNot(1:31*FS0, 2);                       % first half only (rows <-> j/4096 s, j <= 31*4096)
[b, a] = butter(2, 2/(FS0/2), 'high');  x = filtfilt(b, a, x);
[P, f] = pwelch(x(2*FS0:end), 2*FS0, FS0, [], FS0);
sel = f >= 13 & f <= 30;  fs_ = f(sel);  [~, i] = max(P(sel));  fc = fs_(i);
fprintf('first-half beta peak fc = %.2f Hz (truth band uses the whole-recording peak; not used here)\n', fc);
bases = {'port_4096n', 'port_4096n_noart', 'port_250n', 'port_250n_noart', 'port_250p', 'port_250p_noart'};
info = struct('base', {}, 'model', {}, 'fs', {}, 'fc', {}, 'sos', {}, 'g', {}, 'check_rel_err', {});
for k = 1:numel(bases)
    C = conds(bases{k});
    fs = C.cfg.fs;
    [z, p, kk] = cheby1(2, 0.5, [fc-2.5 fc+2.5]/(fs/2));
    [sos, g] = zp2sos(z, p, kk);
    v = struct('name', 'lo4', 'baseModel', C.cfg.model, 'dataFile', C.cfg.dataFile, ...
               'bp', struct('sos', sos, 'g', g, 'label', sprintf('cheby1 4th-order %.1f-%.1f Hz 0.5 dB', fc-2.5, fc+2.5)));
    vi = build_variant(fs, struct(), v);
    % check: Simulink's filter == the same SOS run offline on the model's own clean input
    cfg = C.cfg; cfg.model = vi.model;
    res = run_baseline(angle(exp(1i*deg2rad(45 - 90))), 2, 5, 'none', [], cfg);
    y = g*res.clean(:);
    for s = 1:size(sos, 1), y = filter(sos(s, 1:3), sos(s, 4:6), y); end
    err = max(abs(y - res.simout(:))) / max(abs(res.simout(:)));
    fprintf('%s: Simulink vs offline SOS, max rel. error %.2e over %d samples\n', vi.model, err, numel(y));
    assert(err < 1e-9, 'Simulink low-order filter does not match the offline SOS');
    info(end+1) = struct('base', bases{k}, 'model', vi.model, 'fs', fs, 'fc', fc, 'sos', sos, 'g', g, 'check_rel_err', err); %#ok<AGROW>
end
save(fullfile(W, 'lo4_info.mat'), 'info', 'fc');
fprintf('LO4 BUILD DONE\n');
end
