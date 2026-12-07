% Step 4: open-loop low-order bandpass runs (aim offset 0), same shared references
W = 'C:\Users\kylek\Documents\DSP Project\work';
addpath(W);
tags = {'lo_port_4096n', 'lo_port_4096n_noart', 'lo_port_250n', 'lo_port_250n_noart', 'lo_port_250p', 'lo_port_250p_noart'};
rescore_runs(fullfile(W, 'runs_lo'), tags, 'C:\Users\kylek\Documents\DSP Project\results\step4\lo_rescored');
