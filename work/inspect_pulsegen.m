% Inspect Pulse generator2, Stimulation Genarator and Kalman filter wiring (read-only)
runRoot = 'C:\Users\kylek\Documents\DSP Project\work\pldbs_run';
addpath(fullfile(runRoot, 'SimulnkModel'));
mdl = 'Estimationdataset1_fs250_predict';
load_system(mdl);
for sub = {'Pulse generator2', 'Stimulation Genarator', 'Stimulation Genarator/Enabled Subsystem', 'Kalman filter'}
    p = [mdl '/' sub{1}];
    fprintf('\n===== %s\n', p);
    blks = find_system(p, 'SearchDepth', 1, 'Type', 'block');
    for b = blks'
        if strcmp(b{1}, p), continue; end
        bt = get_param(b{1}, 'BlockType');
        extra = '';
        switch bt
            case 'Delay', extra = sprintf('DelayLength=%s IC=%s', get_param(b{1}, 'DelayLength'), get_param(b{1}, 'InitialCondition'));
            case 'UnitDelay', extra = sprintf('IC=%s', get_param(b{1}, 'InitialCondition'));
            case 'Memory', extra = sprintf('IC=%s', get_param(b{1}, 'InitialCondition'));
            case 'Constant', extra = sprintf('Value=%s', get_param(b{1}, 'Value'));
            case 'Selector', extra = sprintf('Idx=%s IdxOpt=%s', strjoin(get_param(b{1}, 'IndexParamArray'), ' ; '), strjoin(get_param(b{1}, 'IndexOptionArray'), ' ; '));
            case 'UniformRandomNumber', extra = sprintf('Min=%s Max=%s Seed=%s Ts=%s', get_param(b{1}, 'Minimum'), get_param(b{1}, 'Maximum'), get_param(b{1}, 'Seed'), get_param(b{1}, 'SampleTime'));
            case 'Gain', extra = sprintf('Gain=%s', get_param(b{1}, 'Gain'));
            case 'Rounding', extra = sprintf('Op=%s', get_param(b{1}, 'Operator'));
        end
        pc = get_param(b{1}, 'PortConnectivity'); s = {};
        for k = 1:numel(pc)
            if ~isempty(pc(k).SrcBlock) && all(pc(k).SrcBlock > 0)
                s{end+1} = sprintf('%s<-%s:%d', pc(k).Type, strrep(get_param(pc(k).SrcBlock, 'Name'), newline, ' '), pc(k).SrcPort+1); %#ok<SAGROW>
            end
        end
        fprintf('%-28s %-20s %s | %s\n', strrep(get_param(b{1}, 'Name'), newline, ' '), bt, extra, strjoin(s, ', '));
    end
end
ch = find(sfroot, '-isa', 'Stateflow.EMChart');
for c = ch'
    if startsWith(c.Path, [mdl '/Pulse generator2']) || startsWith(c.Path, [mdl '/Stimulation Genarator']) || startsWith(c.Path, [mdl '/Kalman filter'])
        s = c.Script; if numel(s) > 1200 && contains(s, 'Stimulation = ['), s = [s(1:300) ' ...<templates>...']; end
        fprintf('\n---- CHART %s\n%s\n', strrep(c.Path, newline, ' '), s);
    end
end
close_system(mdl, 0);
