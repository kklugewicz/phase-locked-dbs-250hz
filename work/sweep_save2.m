function sweep_save2(cfg, tag, opts)
%SWEEP_SAVE2 sweep_save.m (used for every step-1 re-run) plus options for steps 2-5.
%   Defaults reproduce sweep_save exactly (same loops, arguments and order as
%   analysis/sweep_phases.m). Output: <outdir>/<tag>/run_XXX.mat plus index.mat.
%   opts.offset_deg : step 2 closed-loop calibration, aim at (target - offset); the intended
%                     target is kept in R.target_intended and is what the run is scored against
%   opts.save_extra : also keep kalBP (estimator input: Kalman + bandpass), kal (Kalman output),
%                     the NRO amplitude (simout5) and the injected artifact
%   opts.stopTime   : [] keeps the model's 60 s
if nargin < 3, opts = struct(); end
if ~isfield(opts, 'methods'),   opts.methods = [1 2 3]; end
if ~isfield(opts, 'widths_ms'), opts.widths_ms = 8:12; end
if ~isfield(opts, 'width_ms'),  opts.width_ms = []; end
if ~isfield(opts, 'targets'),   opts.targets = -180:45:135; end
if ~isfield(opts, 'outdir'),    opts.outdir = 'C:\Users\kylek\Documents\DSP Project\work\runs'; end
if ~isfield(opts, 'offset_deg'), opts.offset_deg = 0; end
if ~isfield(opts, 'save_extra'), opts.save_extra = false; end
if ~isfield(opts, 'stopTime'),  opts.stopTime = []; end
d = fullfile(opts.outdir, tag);
if ~exist(d, 'dir'), mkdir(d); end
names = {'arHT', 'NRO', 'ZC'};
tgt_intended = angle(exp(1i*deg2rad(opts.targets - 90)));
tgt_model = angle(exp(1i*deg2rad(opts.targets - 90 - opts.offset_deg)));
jobs = {};
for i = 1:numel(opts.methods)
    for j = 1:numel(opts.targets)
        jobs(end+1, :) = {'phase', opts.methods(i), tgt_model(j), opts.targets(j), opts.width_ms, tgt_intended(j)}; %#ok<AGROW>
    end
end
for w = opts.widths_ms
    jobs(end+1, :) = {'width', 2, [], NaN, w, 3*pi/4}; %#ok<AGROW>
end
idx = struct('file', {}, 'kind', {}, 'method', {}, 'tgt_paper', {}, 'width_ms', {});
for k = 1:size(jobs, 1)
    f = fullfile(d, sprintf('run_%03d.mat', k));
    if exist(f, 'file')
        fprintf('%s exists, skipping\n', f);
    else
        res = run_baseline(jobs{k,3}, jobs{k,2}, opts.stopTime, 'none', jobs{k,5}, cfg);
        m = eval_phase(res, struct('verbose', false));
        R = struct();
        R.tag = tag; R.kind = jobs{k,1}; R.cfg = cfg;
        R.fs = res.fs; R.model = res.model; R.target = res.target; R.method = res.method;
        R.target_intended = jobs{k,6}; R.offset_deg = opts.offset_deg;
        R.methodName = names{res.method}; R.tgt_paper = jobs{k,4};
        R.width_ms = res.width_ms; R.width = res.width; R.stopTime = res.stopTime;
        R.N = numel(res.stim);
        R.onAll = find(diff([0; res.stim(:) > 0.5]) > 0);
        R.t0 = res.t(1); R.dt = median(diff(res.t));
        R.simout = res.simout(:);
        R.phase = res.(sprintf('simout%d', res.method))(:);
        R.clean_head = res.clean(1:min(20, end));
        R.m = m;
        if opts.save_extra
            R.kalBP = res.kalBP(:); R.kal = res.kal(:); R.artifact = res.artifact(:);
            if isfield(res, 'simout5'), R.ampNRO = res.simout5(:); end
        end
        save(f, '-struct', 'R', '-v7');
        fprintf('[%s %d/%d] %s m%d tgt %s w %s off %+.1f: %d pulses, own-ref %+.2f, zp %+.2f\n', tag, k, size(jobs,1), ...
            R.kind, R.method, num2str(R.tgt_paper), num2str(R.width_ms), opts.offset_deg, m.nPulses, m.ref.signedbias, m.zp.signedbias);
    end
    idx(end+1) = struct('file', f, 'kind', jobs{k,1}, 'method', jobs{k,2}, 'tgt_paper', jobs{k,4}, 'width_ms', jobs{k,5}); %#ok<AGROW>
end
save(fullfile(d, 'index.mat'), 'idx', 'cfg', 'opts');
end
