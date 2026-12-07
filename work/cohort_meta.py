"""Next step 3, data: pick each ds004998 patient's off-medication rest recording.

For every participant, download the small sidecar files of the MedOff recordings (events.tsv, channels.tsv,
montage.tsv) from the public OpenNeuro S3 bucket into <cohort dir>/meta/<sub>/, then choose one recording:
  - a task-Rest MedOff run if there is one (whole run is rest), else
  - the Hold/Move MedOff run whose initial "rest" block has the longest stretch free of bad_lfp segments
    (ties: the smaller file).
Writes <cohort dir>/cohort_plan.json (subject -> file key, rest window [s], bad segments, montage).
Usage: python -I cohort_meta.py <cohort dir>
"""
import csv
import io
import json
import sys
import time
import urllib.request
from pathlib import Path

BASE = 'https://s3.amazonaws.com/openneuro.org/'
D = Path(sys.argv[1])
keys = json.loads((D / 's3_keys.json').read_text())


def get(key, dest):
    if dest.exists():
        return dest.read_bytes()
    for attempt in range(4):
        try:
            with urllib.request.urlopen(BASE + key, timeout=60) as r:
                b = r.read()
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(b)
            return b
        except Exception as e:  # noqa: BLE001
            print('retry', key, e, flush=True)
            time.sleep(2 ** attempt)
    raise RuntimeError(key)


def tsv(b):
    return list(csv.DictReader(io.StringIO(b.decode('utf-8-sig')), delimiter='\t'))


plan = {}
for sub, files in keys.items():
    names = {k: s for k, s in files}
    fifs = [k for k in names if k.endswith('_meg.fif') and 'acq-MedOff' in k]
    mont = [k for k in names if k.endswith('_montage.tsv')]
    if not fifs:
        plan[sub] = dict(status='no MedOff recording')
        continue
    mrows = tsv(get(mont[0], D / 'meta' / sub / Path(mont[0]).name)) if mont else []
    cands = []
    for f in fifs:
        stem = f[:-len('_meg.fif')]
        stem_nosplit = stem.split('_split-')[0]
        ev_key = stem + '_events.tsv' if stem + '_events.tsv' in names else stem_nosplit + '_events.tsv'
        ch_key = stem_nosplit + '_channels.tsv'
        ev = tsv(get(ev_key, D / 'meta' / sub / Path(ev_key).name)) if ev_key in names else []
        if ch_key in names:
            get(ch_key, D / 'meta' / sub / Path(ch_key).name)
        task = [p for p in Path(f).name.split('_') if p.startswith('task-')][0][5:]
        split = [p for p in Path(f).name.split('_') if p.startswith('split-')]
        bad = [(float(e['onset']), float(e['onset']) + float(e['duration'])) for e in ev if 'bad' in e.get('trial_type', '').lower()]
        if task == 'Rest':
            rest = None                                       # whole run; length known after reading
        else:
            r = [e for e in ev if e.get('trial_type', '').lower() == 'rest']
            if not r:
                continue
            rest = (float(r[0]['onset']), float(r[0]['onset']) + float(r[0]['duration']))
        cands.append(dict(key=f, size=names[f], task=task, split=split[0] if split else None, rest=rest, bad=bad,
                          events=[(e.get('onset'), e.get('duration'), e.get('trial_type')) for e in ev]))
    def clean_len(c):
        if c['rest'] is None:
            return 1e9
        lo, hi = c['rest']
        pts = sorted([lo, hi] + [x for b in c['bad'] for x in b if lo < x < hi])
        best = 0.0
        for a, b in zip(pts[:-1], pts[1:]):
            if not any(bl < b and bh > a for bl, bh in c['bad']):
                best = max(best, b - a)
        return best
    # a split recording: the rest block sits at the start, so only split-01 (or the unsplit file) is needed
    cands = [c for c in cands if c['split'] in (None, 'split-01')]
    if not cands:
        plan[sub] = dict(status='no usable MedOff recording with a rest block')
        continue
    cands.sort(key=lambda c: (-clean_len(c), c['size']))
    best = cands[0]
    best['clean_rest_s'] = clean_len(best)
    plan[sub] = dict(status='ok', choice=best, montage=mrows, n_candidates=len(cands),
                     candidates=[(Path(c['key']).name, c['size'], clean_len(c)) for c in cands])
    print(sub, Path(best['key']).name, f"{best['size'] / 1e9:.2f} GB", 'rest', best['rest'], 'bad', best['bad'],
          f"clean {best['clean_rest_s']:.0f} s", flush=True)
(D / 'cohort_plan.json').write_text(json.dumps(plan, indent=1))
print('subjects with a choice:', sum(v['status'] == 'ok' for v in plan.values()), 'of', len(plan))
print('total download GB:', sum(v['choice']['size'] for v in plan.values() if v['status'] == 'ok') / 1e9)
