% Environment check: can the shipped model load, compile and simulate here?
root = 'C:\Users\kylek\Documents\DSP Project\PLDBS';
addpath(fullfile(root,'SimulnkModel'), fullfile(root,'analysis'), fullfile(root,'analysis250'));
t0 = tic;
S = load(fullfile(root,'SimulnkModel','dataset1.mat'));
disp(fieldnames(S));
r = S.rawNot; fprintf('rawNot size %dx%d, first rows:\n', size(r)); disp(r(1:3,:)); disp(r(end-1:end,:));
fprintf('dt col1 = %.12g (1/4096=%.12g)\n', median(diff(r(:,1))), 1/4096);
load_system('Estimationdataset1');
fprintf('loaded in %.1fs\n', toc(t0));
L = find_system('Estimationdataset1','LookUnderMasks','all','FollowLinks','on','Type','block');
bt = get_param(L,'BlockType'); [u,~,j] = unique(bt); cnt = accumarray(j,1);
for k=1:numel(u), fprintf('%-28s %d\n', u{k}, cnt(k)); end
lk = find_system('Estimationdataset1','LookUnderMasks','all','FollowLinks','on','LinkStatus','resolved');
for k=1:numel(lk), fprintf('LINK %s -> %s\n', strrep(lk{k},newline,' '), get_param(lk{k},'ReferenceBlock')); end
try
  set_param('Estimationdataset1','SimulationCommand','update'); fprintf('UPDATE OK\n');
catch e, fprintf('UPDATE FAILED: %s\n', e.message); end
fprintf('StopTime=%s FixedStep=%s Solver=%s\n', get_param('Estimationdataset1','StopTime'), get_param('Estimationdataset1','FixedStep'), get_param('Estimationdataset1','Solver'));
close_system('Estimationdataset1',0);
try, d = fdesign.bandpass('N,Fp1,Fp2,Ap', 10, 18, 24, 1, 4096); Hd = design(d,'cheby1'); disp(size(Hd.sosMatrix)); fprintf('FDESIGN OK\n');
catch e, fprintf('FDESIGN FAILED: %s\n', e.message); end
fprintf('total %.1fs\n', toc(t0));
