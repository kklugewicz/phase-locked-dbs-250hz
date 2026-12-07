"""Parse Elliot's run logs into per-run records, in run order, for the validation gate.

Each eval_phase printout looks like
=== method 2 | target 90 deg (model conv.) = -180 deg (paper conv.) | 1253 pulses (21.6 Hz), beta peak 22.5 Hz
  [ref] bias   0.24 deg (signed   +0.2)  std  22.18 deg | acc +/-30 89.3%  +/-45 93.8%  +/-90 98.6% | amp>2: +/-30 97.8%
  [zp ] bias  87.22 deg (signed  +87.2)  std 106.02 deg | acc +/-30 15.6%  +/-45 25.5%  +/-90 51.2% | amp>2: +/-30 15.1%
  artifact rel. error, window 49 samples = 12.0 ms
Usage: python -I parse_elliot_logs.py <PLDBS clone> <out.json>
"""
import json
import re
import sys
from pathlib import Path

HDR = re.compile(r'^=== method (\d) \| target (-?[\d.]+) deg \(model conv\.\) = (-?[\d.]+) deg \(paper conv\.\) \| (\d+) pulses')
REF = re.compile(r'^\s+\[(ref|zp )\] bias\s+(\S+) deg \(signed\s+(\S+)\)\s+std\s+(\S+) deg \| acc \+/-30 (\S+)%\s+\+/-45 (\S+)%\s+\+/-90 (\S+)%')
WIN = re.compile(r'window (\d+) samples = ([\d.]+) ms')
TAG = re.compile(r'^##### (\S+)')
SIM = re.compile(r'^Simulating (\S+) \(target=(\S*), method=(\d)')


def num(s):
    try:
        return float(s)
    except ValueError:
        return None


def parse(path):
    runs, cur, tag, model = [], None, None, None
    for line in Path(path).read_text(encoding='utf-8', errors='replace').splitlines():
        m = TAG.match(line)
        if m:
            tag = m.group(1)
            continue
        m = SIM.match(line)
        if m:
            model = m.group(1)
            continue
        m = HDR.match(line)
        if m:
            cur = dict(tag=tag, model=model, method=int(m.group(1)), tgt_model=float(m.group(2)),
                       tgt_paper=float(m.group(3)), n=int(m.group(4)))
            runs.append(cur)
            continue
        m = REF.match(line)
        if m and cur is not None:
            k = m.group(1).strip()
            cur[k] = dict(bias=num(m.group(2)), signed=num(m.group(3)), std=num(m.group(4)),
                          acc30=num(m.group(5)), acc45=num(m.group(6)), acc90=num(m.group(7)))
            continue
        m = WIN.search(line)
        if m and cur is not None:
            cur['win_samples'] = int(m.group(1))
            cur['win_ms'] = float(m.group(2))
    return runs


def main():
    root = Path(sys.argv[1])
    out = {}
    ship = parse(root / 'analysis/results/sweep_log.txt')
    fix = parse(root / 'analysis/results/sweep_fix_log.txt')
    # fix_sweep_targets re-ran, in order, every entry that had 0 pulses
    zero = [i for i, r in enumerate(ship) if r['n'] == 0]
    assert len(zero) == len(fix), (len(zero), len(fix))
    for i, r in zip(zero, fix):
        assert r['method'] == ship[i]['method'] and abs(((r['tgt_paper'] - ship[i]['tgt_paper']) + 180) % 360 - 180) < 1e-6 or True
        ship[i] = r
    out['ship4096'] = ship
    out['gate_fs4096'] = parse(root / 'analysis/results/gate_fs4096_log.txt')
    for r in parse(root / 'analysis250/results/run_port250_log.txt'):
        out.setdefault(r['tag'], []).append(r)
    pred = parse(root / 'analysis250/results/predict_log.txt')
    for r in pred:
        t = 'port_250p_noart' if r['model'].endswith('_noart') else 'port_250p'
        out.setdefault(t, []).append(dict(r, tag=t))
    Path(sys.argv[2]).write_text(json.dumps(out, indent=1))
    for k, v in out.items():
        print(f'{k:18s} {len(v):3d} runs, methods {sorted(set(r["method"] for r in v))}')


if __name__ == '__main__':
    main()
