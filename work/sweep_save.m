function sweep_save(cfg, tag, opts)
%SWEEP_SAVE Re-run one of Elliot's sweeps exactly as sweep_phases does, but keep what
%   re-scoring needs: every pulse onset, the selected estimator's phase trajectory, the
%   model's own reference input (simout) and Elliot's own eval_phase metrics for that run.
%   Same loops, same arguments, same order as analysis/sweep_phases.m:
%     phase sweep: methods x 8 targets (paper conv. -180:45:135, model = paper - 90, wrapped)
%     width sweep: Kalman windows, NRO, hard-coded target 3*pi/4
%   Output: <outdir>/<tag>/run_XXX.mat, one per simulation, plus index.mat
if nargin < 3, opts = struct(); end
if ~isfield(opts, 'methods'),   opts.methods = [1 2 3]; end
if ~isfield(opts, 'widths_ms'), opts.widths_ms = 8:12; end
if ~isfield(opts, 'width_ms'),  opts.width_ms = []; end
if ~isfield(opts, 'targets'),   opts.targets = -180:45:135; end
if ~isfield(opts, 'outdir'),    opts.outdir = 'C:\Users\kylek\Documents\DSP Project\work\runs'; end
if ~isfield(opts, 'offset_deg'), opts.offset_deg = 0; end   % step 2: aim at target - offset (calibration)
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
        res = run_baseline(jobs{k,3}, jobs{k,2}, [], 'none', jobs{k,5}, cfg);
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
        R.simout = res.simout(:);                          % model's own reference input (per-rate)
        R.phase = res.(sprintf('simout%d', res.method))(:); % selected estimator's phase output
        R.clean_head = res.clean(1:min(20, end));
        R.m = m;                                           % Elliot's own metrics for this run
        save(f, '-struct', 'R', '-v7');
        fprintf('[%s %d/%d] %s m%d tgt %s w %s: %d pulses, own-ref %+.2f, zp %+.2f\n', tag, k, size(jobs,1), ...
            R.kind, R.method, num2str(R.tgt_paper), num2str(R.width_ms), m.nPulses, m.ref.signedbias, m.zp.signedbias);
    end
    idx(end+1) = struct('file', f, 'kind', jobs{k,1}, 'method', jobs{k,2}, 'tgt_paper', jobs{k,4}, 'width_ms', jobs{k,5}); %#ok<AGROW>
end
save(fullfile(d, 'index.mat'), 'idx', 'cfg', 'opts');
end
