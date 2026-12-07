new_system('tmpProbe'); add_block('simulink/Discrete/Tapped Delay','tmpProbe/TD');
dp = get_param('tmpProbe/TD','DialogParameters');
for f = fieldnames(dp)', fprintf('  TD %s = %s\n', f{1}, get_param('tmpProbe/TD', f{1})); end
fprintf('TD BlockType=%s MaskType=%s\n', get_param('tmpProbe/TD','BlockType'), get_param('tmpProbe/TD','MaskType'));
add_block('simulink/Math Operations/Reshape','tmpProbe/R');
dp = get_param('tmpProbe/R','DialogParameters');
for f = fieldnames(dp)', v = get_param('tmpProbe/R', f{1}); if ischar(v), fprintf('  R %s = %s\n', f{1}, v); end, end
close_system('tmpProbe',0);
