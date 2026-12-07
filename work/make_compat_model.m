function make_compat_model(runRoot, latency)
%MAKE_COMPAT_MODEL Replace the 3 DSP System Toolbox Buffer blocks in the run copy of
%   SimulnkModel/Estimationdataset1.slx with Simulink built-in blocks, because this PC
%   has Simulink + Signal Processing Toolbox but not DSP System Toolbox.
%
%   make_compat_model(runRoot, latency)
%     runRoot : folder of the RUN COPY of the repo (never Elliot's clone itself)
%     latency : 1 (default) = window ends at the previous input sample, matching the
%               Buffer block's "Direct Feedthrough: no" (MathWorks doc); 0 = includes the
%               current input sample.
%
%   Each Buffer (N, overlap N-1, initial condition 0, scalar input) becomes
%     Tapped Delay ('Buffer', oldest first, IC 0) -> Reshape to N-by-1 column ('Buffer col').
%   The Tapped Delay keeps Tag 'CompatBuffer' and its original N in Description, so the
%   patched build_model.m can resize it for 250 Hz exactly like it resized the Buffer.
%   Only the arHT phase estimator (method 1) and two amplitude monitors use these blocks;
%   NRO (method 2) and ZC (method 3) never read them.
if nargin < 2, latency = 1; end
mdir = fullfile(runRoot, 'SimulnkModel');
assert(~contains(runRoot, 'PLDBS') || contains(runRoot, 'pldbs_run'), 'refusing to touch the pristine clone');
addpath(mdir);
mdl = 'Estimationdataset1';
if bdIsLoaded(mdl), close_system(mdl, 0); end
% always start from the pristine shipped file in Elliot's clone (read-only source)
pristine = 'C:\Users\kylek\Documents\DSP Project\PLDBS\SimulnkModel\Estimationdataset1.slx';
copyfile(pristine, fullfile(mdir, [mdl '.slx']), 'f');
load_system(fullfile(mdir, [mdl '.slx']));
bufs = {[mdl '/Phase Estimation/Hilbert+AR/Buffer'], ...
        [mdl '/Amplitude Estimation/Hilbert+AR1/Buffer'], ...
        [mdl '/Amplitude Estimation/Moving window/Buffer']};
Ns = [500 500 800];     % from the .slx XML (Buffer N; overlap V = N-1; IC default 0)
for k = 1:numel(bufs)
    b = bufs{k};
    parent = get_param(b, 'Parent');
    pos = get_param(b, 'Position');
    lh  = get_param(b, 'LineHandles');
    srcPort = get_param(lh.Inport(1), 'SrcPortHandle');
    dstPorts = get_param(lh.Outport(1), 'DstPortHandle');
    delete_line(lh.Inport(1)); delete_line(lh.Outport(1));
    delete_block(b);
    add_block('simulink/Discrete/Tapped Delay', b, 'Position', pos);
    setTD(b, Ns(k), latency);
    set_param(b, 'Tag', 'CompatBuffer', 'Description', sprintf('%d', Ns(k)));
    r = [parent '/Buffer col'];
    add_block('simulink/Math Operations/Reshape', r, 'Position', pos + [70 0 70 0], ...
        'OutputDimensionality', 'Column vector (2-D)');
    phB = get_param(b, 'PortHandles'); phR = get_param(r, 'PortHandles');
    add_line(parent, srcPort, phB.Inport(1), 'autorouting', 'on');
    add_line(parent, phB.Outport(1), phR.Inport(1), 'autorouting', 'on');
    for d = dstPorts(:)', add_line(parent, phR.Outport(1), d, 'autorouting', 'on'); end
    fprintf('replaced %s (N=%d, latency %d)\n', strrep(b, newline, ' '), Ns(k), latency);
end
S = load(fullfile(mdir, 'dataset1.mat'), 'rawNot');
assignin('base', 'rawNot', S.rawNot);
set_param(mdl, 'SimulationCommand', 'update');   % must compile now
evalin('base', 'clear rawNot');
save_system(mdl);
close_system(mdl, 0);
fprintf('compat model saved: %s\n', fullfile(mdir, [mdl '.slx']));
end

function setTD(b, N, latency)
if latency == 1
    set_param(b, 'NumDelays', num2str(N), 'includeCurrent', 'off', 'DelayOrder', 'Oldest', 'vinit', '0', 'samptime', '-1');
else
    set_param(b, 'NumDelays', num2str(N-1), 'includeCurrent', 'on', 'DelayOrder', 'Oldest', 'vinit', '0', 'samptime', '-1');
end
end
