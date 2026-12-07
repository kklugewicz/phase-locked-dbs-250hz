function C = conds(tag)
%CONDS One table of every simulated condition, so no step can mix models, data or windows.
%   C = conds(tag) -> C.cfg (model, fs, dataFile) and C.opts (sweep_save2 options).
%   Base conditions are exactly the ones step1_worker.m / Elliot's run_port250.m use.
%   Prefixes add the later steps on top of a base condition, changing ONE thing each:
%     cal_<base>      step 2 closed loop: NRO, 8 targets, aim offset set by the caller
%     s3_<base>       step 3: NRO, 8 targets, extra signals saved
%     s3_<base>_wNN   ... with the Kalman window NN ms instead of the base one (w1 = no blanking)
%     lo_<base>       step 4: the base model with the low-order bandpass (built by build_variant)
d = 'C:\Users\kylek\Documents\DSP Project\work\pldbs_run\SimulnkModel';
c = @(m, fs, f) struct('model', m, 'fs', fs, 'dataFile', fullfile(d, f));
W250 = 28;
B = struct();
B.ship4096         = {c('Estimationdataset1_fs4096', 4096, 'dataset1.mat'),                          struct('methods', [1 2 3], 'widths_ms', 8:12)};
B.port_4096n       = {c('Estimationdataset1_fs4096_nearest', 4096, 'dataset1.mat'),                  struct('methods', [2 1 3], 'widths_ms', 8:12)};
B.port_4096n_noart = {c('Estimationdataset1_fs4096_nearest_noart', 4096, 'dataset1.mat'),            struct('methods', 2, 'widths_ms', [])};
B.port_250n        = {c('Estimationdataset1_fs250_nearest', 250, 'dataset1_fs250_causal.mat'),       struct('methods', [2 1 3], 'width_ms', W250, 'widths_ms', 4:4:40)};
B.port_250n_noart  = {c('Estimationdataset1_fs250_nearest_noart', 250, 'dataset1_fs250_causal.mat'), struct('methods', 2, 'widths_ms', [])};
B.port_250n_ideal  = {c('Estimationdataset1_fs250_nearest_ideal', 250, 'dataset1_fs250_ideal.mat'),  struct('methods', 2, 'width_ms', W250, 'widths_ms', [])};
B.port_250p        = {c('Estimationdataset1_fs250_predict', 250, 'dataset1_fs250_causal.mat'),       struct('methods', 2, 'width_ms', W250, 'widths_ms', [])};
B.port_250p_noart  = {c('Estimationdataset1_fs250_predict_noart', 250, 'dataset1_fs250_causal.mat'), struct('methods', 2, 'widths_ms', [])};
B.port_250orig     = {c('Estimationdataset1_fs250', 250, 'dataset1_fs250_causal.mat'),               struct('methods', 2, 'width_ms', W250, 'widths_ms', [])};
% step 3 fix check: Elliot's 'ideal' model on correctly time-labelled zero-phase data (make_ideal_fixed.py)
B.port_250n_idealfix = {c('Estimationdataset1_fs250_nearest_ideal', 250, 'dataset1_fs250_ideal_fixed.mat'), struct('methods', 2, 'width_ms', W250, 'widths_ms', [])};
C = struct('tag', tag);
base = tag; mods = {};
for p = {'cal_', 's3_', 'lo_'}
    if startsWith(base, p{1}), mods{end+1} = p{1}; base = base(numel(p{1})+1:end); end %#ok<AGROW>
end
w = regexp(base, '_w(\d+)$', 'tokens', 'once');
if ~isempty(w), base = regexprep(base, '_w\d+$', ''); end
assert(isfield(B, base), 'unknown base condition %s', base);
C.base = base;
C.cfg = B.(base){1};
C.opts = B.(base){2};
if any(strcmp(mods, 'cal_')) || any(strcmp(mods, 's3_')) || any(strcmp(mods, 'lo_'))
    C.opts.methods = 2; C.opts.widths_ms = [];          % NRO phase sweep only
end
if any(strcmp(mods, 's3_')), C.opts.save_extra = true; end
if any(strcmp(mods, 'cal_')), C.opts.save_extra = true; end
if ~isempty(w)
    ms = str2double(w{1});
    if ms == 1                                          % no blanking: floor(ms*1e-3*fs) == 1
        ms = ifelse(C.cfg.fs == 250, 6, 0.3);
    end
    C.opts.width_ms = ms;
end
if any(strcmp(mods, 'lo_'))
    C.cfg.model = [C.cfg.model '_lo4'];
    C.opts.save_extra = true;
end
end

function v = ifelse(c, a, b)
if c, v = a; else, v = b; end
end
