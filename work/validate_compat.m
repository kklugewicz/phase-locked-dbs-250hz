function validate_compat(latency, onlyMethods)
if nargin < 2, onlyMethods = [1 2 3]; end
%VALIDATE_COMPAT Gate: does the run copy (Buffers -> Tapped Delay) reproduce Elliot's logs?
%   NRO and ZC never read the replaced blocks, so they test platform reproducibility;
%   arHT reads them, so it tests the Buffer stand-in and its latency.
runRoot = 'C:\Users\kylek\Documents\DSP Project\work\pldbs_run';
addpath('C:\Users\kylek\Documents\DSP Project\work');
make_compat_model(runRoot, latency);
addpath(fullfile(runRoot, 'analysis250'), fullfile(runRoot, 'analysis'));
cd(fullfile(runRoot, 'analysis250'));
build_model(4096);                                   % shipped-equivalent, original trigger
cfg = struct('model', 'Estimationdataset1_fs4096', 'fs', 4096, ...
             'dataFile', fullfile(runRoot, 'SimulnkModel', 'dataset1.mat'));
tgt_paper = -180:45:135;
tgt_model = angle(exp(1i*deg2rad(tgt_paper - 90)));
out = struct('method', {}, 'tgt_model', {}, 'n', {}, 'refSigned', {}, 'refStd', {}, 'zpSigned', {}, 'zpStd', {});
jobs = [2*ones(1,8) 1 1 1 3 3; tgt_model tgt_model([1 4 7]) tgt_model([4 7])];
jobs = jobs(:, ismember(jobs(1,:), onlyMethods));
for k = 1:size(jobs, 2)
    res = run_baseline(jobs(2,k), jobs(1,k), [], 'none', [], cfg);
    m = eval_phase(res, struct('verbose', true));
    out(end+1) = struct('method', jobs(1,k), 'tgt_model', rad2deg(jobs(2,k)), 'n', m.nPulses, ...
        'refSigned', m.ref.signedbias, 'refStd', m.ref.std, 'zpSigned', m.zp.signedbias, 'zpStd', m.zp.std); %#ok<AGROW>
end
save(sprintf('C:\\Users\\kylek\\Documents\\DSP Project\\work\\validate_compat_lat%d.mat', latency), 'out');
fprintf('\nVALIDATION SUMMARY (latency %d)\n', latency);
for k = 1:numel(out)
    o = out(k);
    fprintf('m%d tgt %6.1f | n %5d | ref %+7.2f sd %6.2f | zp %+7.2f sd %7.2f\n', o.method, o.tgt_model, o.n, o.refSigned, o.refStd, o.zpSigned, o.zpStd);
end
end
