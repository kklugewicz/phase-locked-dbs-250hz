function rescore_runs(runsDir, tags, outDir)
%RESCORE_RUNS Score runs made by sweep_save2 (steps 2-5) exactly like rescore_step1 does,
%   against the SAME shared references (zp truth, 4096 Hz causal chain c4096).
%   Errors are relative to the INTENDED target (R.target_intended); for calibrated runs the
%   model aimed at target - offset. Audit: the errors re-expressed against the aimed target
%   must equal Elliot's eval_phase output saved in the run (R.m) to 1e-6 deg.
%   Extra columns when the run kept them (save_extra): phase of hilbert(kalBP) at the pulse
%   (analytic phase of the estimator's actual input) and the causal NRO amplitude at the
%   decision sample (on-1).
W = 'C:\Users\kylek\Documents\DSP Project\work';
runRoot = fullfile(W, 'pldbs_run');
if ~exist(outDir, 'dir'), mkdir(outDir); end
first = load(fullfile(W, 'runs', 'ship4096', 'index.mat'));
k2 = find([first.idx.method] == 2 & strcmp({first.idx.kind}, 'phase'), 1);
REF = make_refs(runRoot, first.idx(k2).file);
S1 = load('C:\Users\kylek\Documents\DSP Project\results\step1\refs_info.mat');
assert(abs(S1.zp_fp - REF.zp_fp) < 1e-9*S1.zp_fp && abs(S1.c_fp - REF.c_fp) < 1e-9*S1.c_fp, ...
    'references differ from the ones step 1 used');
fprintf('same references as step 1 (zp %.6f, c4096 %.6f)\n', REF.zp_fp, REF.c_fp);
fr = fopen(fullfile(outDir, 'runs.csv'), 'w');
fprintf(fr, 'tag,run,kind,method,offset_deg,tgt_aimed_deg,tgt_intended_deg,tgt_paper_deg,width_ms,fs,nPulses,ref,signed_deg,R,sd_deg,acc45,check_vs_evalphase_deg\n');
fp = fopen(fullfile(outDir, 'pulses.csv'), 'w');
fprintf(fp, 'tag,run,kind,method,offset_deg,tgt_aimed_deg,tgt_intended_deg,tgt_paper_deg,width_ms,fs,on,t_s,e_own_deg,e_c4096_deg,e_zp_deg,amp_zp,ph_est_at_on_deg,ph_est_at_on_minus1_deg,ph_kalbp_at_on_deg,amp_nro_at_on_minus1\n');
for it = 1:numel(tags)
    tag = tags{it};
    I = load(fullfile(runsDir, tag, 'index.mat'));
    for k = 1:numel(I.idx)
        R = load(I.idx(k).file);
        fs = R.fs; skip = round(2*fs);
        assert(R.t0 == 0 && abs(R.dt - 1/fs) < 1e-12, 'time base');
        on = R.onAll(R.onAll > skip);
        t = (on - 1)/fs;
        aimed = angle(exp(1i*R.target));
        intended = angle(exp(1i*R.target_intended));
        an_own = hilbert(R.simout);
        a0 = interp1((1:numel(REF.zp))', REF.zp, t*REF.FS0, 'linear');
        ac = interp1((1:numel(REF.c4096))', REF.c4096, t*REF.FS0 + 1, 'linear');
        E.own = wrap(angle(an_own(on)) - intended);
        E.c4096 = wrap(angle(ac) - intended);
        E.zp = wrap(angle(a0) - intended);
        dOwn = max(abs(angDiffDeg(rad2deg(wrap(E.own + intended - aimed)), R.m.ref.err_deg(:))), [], 'omitnan');
        dZp  = max(abs(angDiffDeg(rad2deg(wrap(E.zp + intended - aimed)), R.m.zp.err_deg(:))), [], 'omitnan');
        if isempty(dOwn), dOwn = 0; dZp = 0; end
        assert(dOwn < 1e-6 && dZp < 1e-6, 'rescoring does not reproduce eval_phase (%s run %d)', tag, k);
        ph = R.phase;
        kb = nan(size(on)); am = nan(size(on));
        if isfield(R, 'kalBP'), akb = hilbert(R.kalBP); kb = rad2deg(angle(akb(on))); end
        if isfield(R, 'ampNRO'), am = R.ampNRO(max(on - 1, 1)); end
        for r = {'own', 'c4096', 'zp'}
            s = cstat(E.(r{1}));
            chk = NaN; if strcmp(r{1}, 'own'), chk = dOwn; elseif strcmp(r{1}, 'zp'), chk = dZp; end
            fprintf(fr, '%s,%d,%s,%d,%.4f,%.4f,%.4f,%.4f,%g,%d,%d,%s,%.6f,%.6f,%.6f,%.6f,%.3g\n', tag, k, R.kind, R.method, ...
                R.offset_deg, rad2deg(aimed), rad2deg(intended), R.tgt_paper, R.width_ms, fs, numel(on), r{1}, s.signed, s.R, s.sd, s.acc45, chk);
        end
        P = [on, t, rad2deg(E.own), rad2deg(E.c4096), rad2deg(E.zp), abs(a0), rad2deg(ph(on)), rad2deg(ph(max(on - 1, 1))), kb, am];
        for q = 1:size(P, 1)
            fprintf(fp, '%s,%d,%s,%d,%.4f,%.4f,%.4f,%.4f,%g,%d,%d,%.9f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6g\n', tag, k, R.kind, R.method, ...
                R.offset_deg, rad2deg(aimed), rad2deg(intended), R.tgt_paper, R.width_ms, fs, P(q,:));
        end
    end
    fprintf('%s: %d runs rescored\n', tag, numel(I.idx));
end
fclose(fr); fclose(fp);
fprintf('wrote %s\n', outDir);
end

function s = cstat(e)
e = e(:); z = mean(exp(1i*e));
s.signed = rad2deg(angle(z)); s.R = abs(z); s.sd = rad2deg(sqrt(-2*log(abs(z))));
s.acc45 = mean(abs(rad2deg(e)) < 45);
end

function p = wrap(p)
p = angle(exp(1i*p));
end

function d = angDiffDeg(a, b)
d = rad2deg(angle(exp(1i*deg2rad(a - b))));
end
