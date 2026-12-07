function info = build_variant(fs, baseOpts, v)
%BUILD_VARIANT New model variants for steps 4-5, built ON TOP of Elliot's build_model.
%   info = build_variant(fs, baseOpts, v)
%     fs, baseOpts : passed to build_model unchanged (trigger, artifact, aa ...)
%     v.name       : suffix for the new model name
%     v.bp         : [] (keep cheby10) or struct('sos', SOS, 'g', G, 'label', ...) - replaces BOTH
%                    5-biquad FilterWizard subsystems (Kalman path and the root reference
%                    `Filter`) with one MATLAB Function running the SOS cascade (DF2T)
%     v.trigger    : [] (keep) or the full script of the trigger chart (Pulse generator2/MATLAB Function1)
%   The base model is built by build_model and then edited in memory and saved under
%   <base>_<v.name>.slx. Elliot's files are never edited; build_model writes only its own outputs.
runRoot = 'C:\Users\kylek\Documents\DSP Project\work\pldbs_run';
addpath(fullfile(runRoot, 'analysis250'), fullfile(runRoot, 'analysis'), fullfile(runRoot, 'SimulnkModel'));
here = pwd; cd(fullfile(runRoot, 'analysis250')); c0 = onCleanup(@() cd(here));
mdir = fullfile(runRoot, 'SimulnkModel');
if isfield(v, 'baseModel') && ~isempty(v.baseModel)
    % copy an already built base model (build_all_step1.m) instead of rebuilding it, so a
    % worker that is simulating that base model never sees its file being rewritten
    base = struct('model', v.baseModel, 'dataFile', v.dataFile);
    assert(isfile(fullfile(mdir, [v.baseModel '.slx'])), 'base model %s not built', v.baseModel);
else
    base = build_model(fs, baseOpts);
end
name = [base.model '_' v.name];
for m = {base.model, name}, if bdIsLoaded(m{1}), close_system(m{1}, 0); end, end
load_system(fullfile(mdir, [base.model '.slx']));
save_system(base.model, fullfile(mdir, [name '.slx']));
mdl = name;
info = struct('model', mdl, 'fs', fs, 'base', base, 'v', v, 'changes', {{}});

if isfield(v, 'bp') && ~isempty(v.bp)
    fw = find_system(mdl, 'LookUnderMasks', 'all', 'FollowLinks', 'on', 'Tag', 'FilterWizardSubSystem');
    % the NRO path: root reference `Filter` and `Kalman filter/Filter1` (estimator input). The three
    % FilterWizards inside `Cascade filters` belong to the other estimators' path and are left alone.
    fw = fw(~contains(fw, '/Cascade filters/'));
    want = {[mdl '/Filter'], [mdl '/Kalman filter/Filter1']};
    assert(numel(fw) == 2 && all(ismember(want, fw)), 'expected the root Filter and Kalman filter/Filter1, found: %s', strjoin(fw, '; '));
    for k = 1:numel(fw)
        replaceWithSOS(fw{k}, v.bp.sos, v.bp.g);
        info.changes{end+1} = sprintf('bandpass -> %s: %s', v.bp.label, strrep(fw{k}, newline, ' '));
    end
end
if isfield(v, 'trigger') && ~isempty(v.trigger)
    ch = find(sfroot, '-isa', 'Stateflow.EMChart', 'Path', [mdl '/Pulse generator2/MATLAB Function1']);
    assert(numel(ch) == 1, 'trigger chart not found');
    ch.Script = v.trigger;
    info.changes{end+1} = 'trigger script replaced';
end
save_system(mdl);
close_system(mdl, 0);
info.dataFile = base.dataFile;
fprintf('Built variant %s (%d changes on top of %s)\n', mdl, numel(info.changes), base.model);
end

function replaceWithSOS(blk, sos, g)
parent = get_param(blk, 'Parent');
nm = get_param(blk, 'Name');
pos = get_param(blk, 'Position');
lh = get_param(blk, 'LineHandles');
assert(numel(lh.Inport) == 1 && numel(lh.Outport) == 1, 'FilterWizard must be 1-in 1-out');
src = get_param(lh.Inport(1), 'SrcPortHandle');
dst = get_param(lh.Outport(1), 'DstPortHandle');
delete_line(lh.Inport(1)); delete_line(lh.Outport(1));
delete_block(blk);
add_block('simulink/User-Defined Functions/MATLAB Function', [parent '/' nm], 'Position', pos);
ch = find(sfroot, '-isa', 'Stateflow.EMChart', 'Path', [parent '/' nm]);
ch.Script = sosScript(sos, g);
ph = get_param([parent '/' nm], 'PortHandles');
add_line(parent, src, ph.Inport(1), 'autorouting', 'on');
for d = dst(:)', add_line(parent, ph.Outport(1), d, 'autorouting', 'on'); end
end

function s = sosScript(sos, g)
% Direct-form II transposed biquad cascade, the same recursion MATLAB's filter() uses per section.
s = sprintf(['function y = fcn(u)\n%%#codegen\n' ...
    '%% SOS bandpass inserted by build_variant.m (DSP Project), %d sections\n' ...
    'persistent z\n' ...
    'SOS = %s;\n' ...
    'G = %.17g;\n' ...
    'if isempty(z), z = zeros(%d, 2); end\n' ...
    'x = G*u;\n' ...
    'for k = 1:%d\n' ...
    '    yk = SOS(k,1)*x + z(k,1);\n' ...
    '    z(k,1) = SOS(k,2)*x - SOS(k,5)*yk + z(k,2);\n' ...
    '    z(k,2) = SOS(k,3)*x - SOS(k,6)*yk;\n' ...
    '    x = yk;\n' ...
    'end\n' ...
    'y = x;\n'], size(sos, 1), mat2str(sos, 17), g, size(sos, 1), size(sos, 1));
end
