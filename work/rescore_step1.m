function rescore_step1()
%RESCORE_STEP1 Score every re-run of Elliot's sweeps against references shared by all rates.
%   own   : Elliot's per-rate reference (hilbert of that run's simout) - kept only to show
%           the old numbers are reproduced; not a headline column any more
%   c4096 : 4096 Hz causal chain (same for every rate), interpolated to each pulse time
%   zp    : zero-phase truth of the original 4096 Hz recording at each pulse time
W = 'C:\Users\kylek\Documents\DSP Project\work';
runRoot = fullfile(W, 'pldbs_run');
outDir = 'C:\Users\kylek\Documents\DSP Project\results\step1';
if ~exist(outDir, 'dir'), mkdir(outDir); end
tags = {'ship4096', 'port_4096n', 'port_4096n_noart', 'port_250orig', 'port_250n', 'port_250n_noart', ...
        'port_250p', 'port_250p_noart', 'port_250n_ideal'};
first = load(fullfile(W, 'runs', 'ship4096', 'index.mat'));
k2 = find([first.idx.method] == 2 & strcmp({first.idx.kind}, 'phase'), 1);
REF = make_refs(runRoot, first.idx(k2).file);
fprintf('zp band %.1f-%.1f Hz (fpk %.2f), fingerprints zp %.6f c4096 %.6f\n', REF.zp_band, REF.fpk, REF.zp_fp, REF.c_fp);

fr = fopen(fullfile(outDir, 'runs.csv'), 'w');
fprintf(fr, 'tag,run,kind,method,tgt_model_deg,tgt_paper_deg,width_ms,fs,nPulses,rate_Hz,ref,signed_deg,R,sd_deg,acc30,acc45,acc90,check_vs_elliot_maxdiff_deg\n');
fp = fopen(fullfile(outDir, 'pulses.csv'), 'w');
fprintf(fp, 'tag,run,kind,method,tgt_model_deg,tgt_paper_deg,width_ms,fs,on,t_s,e_own_deg,e_c4096_deg,e_zp_deg,amp_zp,ph_est_at_on_deg,ph_est_at_on_minus1_deg,ph_est_at_on_minus2_deg\n');
simoutFP = struct();
for it = 1:numel(tags)
    tag = tags{it};
    I = load(fullfile(W, 'runs', tag, 'index.mat'));
    for k = 1:numel(I.idx)
        R = load(I.idx(k).file);
        fs = R.fs; skip = round(2*fs);
        assert(R.t0 == 0 && abs(R.dt - 1/fs) < 1e-12, 'time base');
        on = R.onAll(R.onAll > skip);
        t = (on - 1)/fs;
        tgt = angle(exp(1i*R.target));
        an_own = hilbert(R.simout);
        a0 = interp1((1:numel(REF.zp))', REF.zp, t*REF.FS0, 'linear');
        ac = interp1((1:numel(REF.c4096))', REF.c4096, t*REF.FS0 + 1, 'linear');
        E.own = wrap(angle(an_own(on)) - tgt);
        E.c4096 = wrap(angle(ac) - tgt);
        E.zp = wrap(angle(a0) - tgt);
        assert(~any(isnan(E.zp)) && ~any(isnan(E.c4096)), 'pulse outside reference');
        % audit: my own/zp errors must equal Elliot's eval_phase output for this very run
        dOwn = max(abs(angDiffDeg(rad2deg(E.own), R.m.ref.err_deg(:))), [], 'omitnan');
        dZp  = max(abs(angDiffDeg(rad2deg(E.zp), R.m.zp.err_deg(:))), [], 'omitnan');
        if isempty(dOwn), dOwn = 0; dZp = 0; end
        assert(dOwn < 1e-6 && dZp < 1e-6, 'rescoring does not reproduce eval_phase (%s run %d)', tag, k);
        % audit: the per-rate reference must be identical within a condition
        fpk_ = sprintf('%s_%d', tag, fs);
        h = sum(abs(R.simout(1:7:end)));
        if isfield(simoutFP, matlab.lang.makeValidName(fpk_))
            assert(abs(simoutFP.(matlab.lang.makeValidName(fpk_)) - h) < 1e-9*h, 'simout differs inside %s', tag);
        else
            simoutFP.(matlab.lang.makeValidName(fpk_)) = h;
        end
        ph = R.phase;
        pe = @(d) rad2deg(ph(max(on + d, 1)));
        for r = {'own', 'c4096', 'zp'}
            s = cstat(E.(r{1}));
            chk = NaN;
            if strcmp(r{1}, 'own'), chk = dOwn; elseif strcmp(r{1}, 'zp'), chk = dZp; end
            fprintf(fr, '%s,%d,%s,%d,%.4f,%.4f,%g,%d,%d,%.4f,%s,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.3g\n', tag, k, R.kind, R.method, ...
                rad2deg(tgt), R.tgt_paper, R.width_ms, fs, numel(on), numel(on)/((R.N - skip)/fs), r{1}, ...
                s.signed, s.R, s.sd, s.acc30, s.acc45, s.acc90, chk);
        end
        P = [on, t, rad2deg(E.own), rad2deg(E.c4096), rad2deg(E.zp), abs(a0), pe(0), pe(-1), pe(-2)];
        for q = 1:size(P, 1)
            fprintf(fp, '%s,%d,%s,%d,%.4f,%.4f,%g,%d,%d,%.9f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f\n', tag, k, R.kind, R.method, ...
                rad2deg(tgt), R.tgt_paper, R.width_ms, fs, P(q,:));
        end
    end
    fprintf('%s: %d runs rescored\n', tag, numel(I.idx));
end
fclose(fr); fclose(fp);
% amplitude gate for later steps: 75th percentile of the zp envelope over the FIRST half only
% (rows 2*4096 .. 31*4096 <-> 2-31 s); the second half never enters the threshold
REF.thr_first_half = prctile(abs(REF.zp(2*REF.FS0:31*REF.FS0)), 75);
REF.thr_full_for_info = prctile(abs(REF.zp(2*REF.FS0:60*REF.FS0)), 75);
save(fullfile(outDir, 'refs_info.mat'), '-struct', 'REF', 'fpk', 'zp_band', 'c4096_src', 'zp_fp', 'c_fp', 'thr_first_half', 'thr_full_for_info');
fprintf('wrote %s\n', outDir);
end

function s = cstat(e)
e = e(:); z = mean(exp(1i*e));
s.signed = rad2deg(angle(z)); s.R = abs(z); s.sd = rad2deg(sqrt(-2*log(abs(z))));
d = abs(rad2deg(e));
s.acc30 = mean(d < 30); s.acc45 = mean(d < 45); s.acc90 = mean(d < 90);
end

function p = wrap(p)
p = angle(exp(1i*p));
end

function d = angDiffDeg(a, b)
d = rad2deg(angle(exp(1i*deg2rad(a - b))));
end
