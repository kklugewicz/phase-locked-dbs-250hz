% Probe the unresolved Buffer blocks and the Tapped Delay block's parameters
root = 'C:\Users\kylek\Documents\DSP Project\work\pldbs_run';
addpath(fullfile(root,'SimulnkModel'));
mdl = 'Estimationdataset1'; load_system(mdl);
B = {[mdl '/Phase Estimation/Hilbert+AR/Buffer'], [mdl '/Amplitude Estimation/Hilbert+AR1/Buffer'], [mdl '/Amplitude Estimation/Moving window/Buffer']};
for k = 1:3
  b = B{k}; fprintf('--- %s : BlockType=%s\n', b, get_param(b,'BlockType'));
  pc = get_param(b,'PortConnectivity');
  for p = 1:numel(pc)
    if ~isempty(pc(p).SrcBlock) && pc(p).SrcBlock > 0, fprintf('  in%s <- %s:%d\n', pc(p).Type, getfullname(pc(p).SrcBlock), pc(p).SrcPort+1); end
    for d = pc(p).DstBlock(:)', fprintf('  out%s -> %s\n', pc(p).Type, strrep(getfullname(d),newline,' ')); end
  end
  dp = get_param(b,'ObjectParameters'); f = fieldnames(dp); 
  for q = {'N','V','ic','OutputFrames'}, if any(strcmp(f,q{1})), fprintf('  %s=%s\n', q{1}, get_param(b,q{1})); end, end
end
% downstream chart scripts that consume the buffers
ch = find(sfroot, '-isa', 'Stateflow.EMChart');
for c = ch'
  if startsWith(c.Path, [mdl '/Phase Estimation/Hilbert+AR']) || startsWith(c.Path, [mdl '/Amplitude Estimation'])
    fprintf('==== CHART %s\n%s\n', strrep(c.Path,newline,' '), c.Script(1:min(end,1500)));
  end
end
close_system(mdl,0);
new_system('tmpProbe'); add_block('simulink/Discrete/Tapped Delay','tmpProbe/TD');
dp = get_param('tmpProbe/TD','DialogParameters'); disp(fieldnames(dp)');
for f = fieldnames(dp)', fprintf('  %s = %s\n', f{1}, get_param('tmpProbe/TD', f{1})); end
close_system('tmpProbe',0);
