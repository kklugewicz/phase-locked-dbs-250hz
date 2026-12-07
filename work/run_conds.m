function run_conds(which, tags, outdirName, offsetsCsv)
%RUN_CONDS Background worker for steps 2-5: simulate the listed conditions (see conds.m).
%   which      : worker id; each worker gets a private folder for Simulink's build cache
%   tags       : cell array of condition tags
%   outdirName : folder under work\ for the run files (e.g. 'runs_cal')
%   offsetsCsv : optional closed_loop_offsets.csv (tag,offset_deg,...) from step2_calibrate.py;
%                a cal_<base> condition aims at target - offset(base)
runRoot = 'C:\Users\kylek\Documents\DSP Project\work\pldbs_run';
W = 'C:\Users\kylek\Documents\DSP Project\work';
addpath(W, fullfile(runRoot, 'analysis250'), fullfile(runRoot, 'analysis'), fullfile(runRoot, 'SimulnkModel'));
pd = fullfile(W, ['proc_' which]);
if ~exist(pd, 'dir'), mkdir(pd); end
cd(pd);
off = containers.Map();
if nargin > 3 && ~isempty(offsetsCsv)
    T = readtable(offsetsCsv, 'TextType', 'string');
    for k = 1:height(T), off(char(T.tag(k))) = T.offset_deg(k); end
end
for k = 1:numel(tags)
    C = conds(tags{k});
    o = C.opts;
    o.outdir = fullfile(W, outdirName);
    if startsWith(tags{k}, 'cal_')
        assert(isKey(off, C.base), 'no first-half offset for %s', C.base);
        o.offset_deg = off(C.base);
    end
    w = 'model default (12 ms)';
    if isfield(o, 'width_ms') && ~isempty(o.width_ms), w = sprintf('%g ms', o.width_ms); end
    of = 0; if isfield(o, 'offset_deg'), of = o.offset_deg; end
    fprintf('\n##### %s  (model %s, fs %d, data %s, Kalman window %s, aim offset %+.3f deg)\n', tags{k}, C.cfg.model, C.cfg.fs, ...
        C.cfg.dataFile, w, of);
    sweep_save2(C.cfg, tags{k}, o);
end
fprintf('WORKER %s DONE\n', which);
end
