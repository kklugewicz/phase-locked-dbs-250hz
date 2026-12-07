function step1_worker(which)
%STEP1_WORKER Re-run Elliot's sweeps (same options as run_port250.m / sweep_phases defaults).
runRoot = 'C:\Users\kylek\Documents\DSP Project\work\pldbs_run';
W = 'C:\Users\kylek\Documents\DSP Project\work';
addpath(W, fullfile(runRoot, 'analysis250'), fullfile(runRoot, 'analysis'), fullfile(runRoot, 'SimulnkModel'));
cd(fullfile(W, ['proc_' which]));                 % private slprj / cache folder per worker
d = fullfile(runRoot, 'SimulnkModel');
c = @(m, fs, f) struct('model', m, 'fs', fs, 'dataFile', fullfile(d, f));
W250 = 28;
A = {
  'ship4096',         c('Estimationdataset1_fs4096', 4096, 'dataset1.mat'),                       struct('methods', [1 2 3], 'widths_ms', 8:12)
  'port_4096n_noart', c('Estimationdataset1_fs4096_nearest_noart', 4096, 'dataset1.mat'),         struct('methods', 2, 'widths_ms', [])
  'port_250n',        c('Estimationdataset1_fs250_nearest', 250, 'dataset1_fs250_causal.mat'),    struct('methods', [2 1 3], 'width_ms', W250, 'widths_ms', 4:4:40)
};
B = {
  'port_4096n',       c('Estimationdataset1_fs4096_nearest', 4096, 'dataset1.mat'),               struct('methods', [2 1 3], 'widths_ms', 8:12)
  'port_250n_noart',  c('Estimationdataset1_fs250_nearest_noart', 250, 'dataset1_fs250_causal.mat'), struct('methods', 2, 'widths_ms', [])
  'port_250n_ideal',  c('Estimationdataset1_fs250_nearest_ideal', 250, 'dataset1_fs250_ideal.mat'),  struct('methods', 2, 'width_ms', W250, 'widths_ms', [])
  'port_250p',        c('Estimationdataset1_fs250_predict', 250, 'dataset1_fs250_causal.mat'),    struct('methods', 2, 'width_ms', W250, 'widths_ms', [])
  'port_250p_noart',  c('Estimationdataset1_fs250_predict_noart', 250, 'dataset1_fs250_causal.mat'), struct('methods', 2, 'widths_ms', [])
  'port_250orig',     c('Estimationdataset1_fs250', 250, 'dataset1_fs250_causal.mat'),            struct('methods', 2, 'width_ms', W250, 'widths_ms', [])
};
if strcmp(which, 'A'), L = A; else, L = B; end
for k = 1:size(L, 1)
    fprintf('\n##### %s\n', L{k,1});
    sweep_save(L{k,2}, L{k,1}, L{k,3});
end
fprintf('WORKER %s DONE\n', which);
end
