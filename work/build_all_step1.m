% Build every model variant Elliot's run_port250.m builds (same calls, same order),
% in the run copy whose Buffer blocks were replaced (make_compat_model).
runRoot = 'C:\Users\kylek\Documents\DSP Project\work\pldbs_run';
addpath(fullfile(runRoot, 'analysis250'), fullfile(runRoot, 'analysis'));
cd(fullfile(runRoot, 'analysis250'));
build_model(4096);
build_model(4096, struct('trigger', 'nearest'));
build_model(4096, struct('trigger', 'nearest', 'artifact', 'off'));
build_model(250);
build_model(250, struct('trigger', 'nearest'));
build_model(250, struct('trigger', 'nearest', 'artifact', 'off'));
build_model(250, struct('trigger', 'nearest', 'aa', 'ideal'));
build_model(250, struct('trigger', 'predict'));
build_model(250, struct('trigger', 'predict', 'artifact', 'off'));
disp('BUILD DONE');
