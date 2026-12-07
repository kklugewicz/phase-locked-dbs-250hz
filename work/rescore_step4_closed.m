% Step 4: closed-loop low-order bandpass runs (aimed at target - first-half offset), same shared references
W = 'C:\Users\kylek\Documents\DSP Project\work';
addpath(W);
tags = {'cal_lo_port_4096n', 'cal_lo_port_4096n_noart', 'cal_lo_port_250n', 'cal_lo_port_250n_noart', 'cal_lo_port_250p', 'cal_lo_port_250p_noart'};
rescore_runs(fullfile(W, 'runs_cal_lo'), tags, 'C:\Users\kylek\Documents\DSP Project\results\step4\cal_lo_rescored');
