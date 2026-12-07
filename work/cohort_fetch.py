"""Next step 3, data: download each chosen ds004998 MedOff recording and keep only its LFP rest stretch.

For every subject with a choice in <cohort dir>/cohort_plan.json (cohort_meta.py), one at a time:
  1. stream the recording (.fif) from the public OpenNeuro S3 bucket into <cohort dir>/raw/<sub>/ and check
     its size against the bucket listing (a recording already on disk can be given with sub=path)
  2. read only the LFP contacts named in the subject's montage.tsv (mne, no preload); a contact whose status
     in the recording's channels.tsv is not 'good' is dropped
  3. keep the longest stretch of the rest block (task-Rest run: the whole run) that stays 0.5 s clear of every
     bad_lfp segment, at most 300 s (from the start of that stretch)
  4. adjacent bipolar pairs: 4-contact leads 0-1, 1-2, 2-3; 8-contact directional leads (1-3-3-1) on the level
     averages [c0, mean(c1..c3), mean(c4..c6), c7] (pilot / extract_ds004998.py recipe), pairs i-(i+1); a level
     averages its good contacts only, a pair needs both levels
  5. save <out dir>/<sub>.npz (fs, pairs in uV, stretch, metadata as json) and delete the downloaded .fif
Nothing here looks at beta: the pair and hemisphere choices are made later, from the first half only.
Usage: python -I cohort_fetch.py <cohort dir> <out dir> [sub=local.fif ...] [sub ...]
"""
import csv
import io
import json
import sys
import time
import urllib.request
from pathlib import Path

import mne
import numpy as np

BASE = 'https://s3.amazonaws.com/openneuro.org/'
MARGIN = 0.5
MAX_S = 300.0
D = Path(sys.argv[1])
OUT = Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)
local = dict(a.split('=', 1) for a in sys.argv[3:] if '=' in a)
only = [a for a in sys.argv[3:] if '=' not in a]
plan = json.loads((D / 'cohort_plan.json').read_text())


def tsv(path):
    return list(csv.DictReader(io.StringIO(Path(path).read_text(encoding='utf-8-sig')), delimiter='\t'))


def download(key, size, dest):
    part = dest.with_name(dest.name + '.part')
    dest.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    for attempt in range(8):
        have = part.stat().st_size if part.exists() else 0
        if have == size:
            break
        req = urllib.request.Request(BASE + key, headers={'Range': f'bytes={have}-'} if have else {})
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                if have and r.status != 206:          # range ignored: start again
                    part.unlink()
                    continue
                with open(part, 'ab') as f:
                    while True:
                        b = r.read(8 << 20)
                        if not b:
                            break
                        f.write(b)
        except Exception as e:  # noqa: BLE001
            print(f'  download retry {attempt + 1}: {e}', flush=True)
            time.sleep(min(60, 2 ** attempt))
    got = part.stat().st_size if part.exists() else 0
    if got != size:
        raise RuntimeError(f'{key}: {got} of {size} bytes')
    part.rename(dest)
    dt = time.time() - t0
    print(f'  downloaded {size / 1e9:.2f} GB in {dt:.0f} s ({size / 1e6 / max(dt, 1e-9):.1f} MB/s)', flush=True)


def clean_stretch(lo, hi, bad):
    cuts = sorted((a - MARGIN, b + MARGIN) for a, b in bad if b + MARGIN > lo and a - MARGIN < hi)
    segs, cur = [], lo
    for a, b in cuts:
        if a > cur:
            segs.append((cur, a))
        cur = max(cur, b)
    if hi > cur:
        segs.append((cur, hi))
    best = max(segs, key=lambda s: s[1] - s[0])
    return best[0], min(best[1], best[0] + MAX_S), segs


def extract(sub, p, fif):
    c = p['choice']
    stem = Path(c['key']).name[:-len('_meg.fif')].split('_split-')[0]
    ch = {r['name']: r for r in tsv(D / 'meta' / sub / (stem + '_channels.tsv'))}
    raw = mne.io.read_raw_fif(fif, preload=False, allow_maxshield='yes', on_split_missing='warn', verbose='warning')
    fs = float(raw.info['sfreq'])
    dur = raw.n_times / fs
    lo, hi = (0.0, dur) if c['rest'] is None else (float(c['rest'][0]), min(float(c['rest'][1]), dur))
    t0, t1, segs = clean_stretch(lo, hi, [tuple(b) for b in c['bad']])
    i0, i1 = int(round(t0 * fs)), int(round(t1 * fs))
    meta = dict(sub=sub, key=c['key'], task=c['task'], split=c['split'], fs=fs, n_times=int(raw.n_times), duration_s=dur,
                rest=[lo, hi], bad=c['bad'], clean_segments=segs, stretch=[i0 / fs, i1 / fs],
                annotations=[(float(a['onset'] - raw.first_time), float(a['duration']), a['description']) for a in raw.annotations],
                sides={}, pairs=[])
    pairs = {}
    for side, col in (('R', 'right'), ('L', 'left')):
        rows = [r for r in p['montage'] if r.get(f'{col}_contacts_old') not in (None, '', 'n/a')]
        rows.sort(key=lambda r: int(r[f'{col}_contacts_new'].rsplit('-', 1)[1]))
        assert [int(r[f'{col}_contacts_new'].rsplit('-', 1)[1]) for r in rows] == list(range(len(rows))), rows
        old = [r[f'{col}_contacts_old'] for r in rows]
        good = [o in raw.ch_names and ch.get(o, {}).get('status') == 'good' for o in old]
        n = len(old)
        groups = {4: [[0], [1], [2], [3]], 8: [[0], [1, 2, 3], [4, 5, 6], [7]]}[n]
        names = [o for o, g in zip(old, good) if g]
        X = raw.get_data(picks=names, start=i0, stop=i1) * 1e6 if names else np.zeros((0, i1 - i0))
        row = {o: X[k] for k, o in enumerate(names)}
        lev = [np.mean([row[old[j]] for j in grp if good[j]], axis=0) if any(good[j] for j in grp) else None for grp in groups]
        meta['sides'][side] = dict(contacts=[(r[f'{col}_contacts_new'], o, ch.get(o, {}).get('status')) for r, o in zip(rows, old)],
                                   levels=[[old[j] for j in grp if good[j]] for grp in groups])
        for i in range(3):
            if lev[i] is not None and lev[i + 1] is not None:
                pairs[f'{side}{i}_{i + 1}'] = lev[i] - lev[i + 1]
                meta['pairs'].append(f'{side}{i}_{i + 1}')
    np.savez(OUT / f'{sub}.npz', fs=fs, t_start=i0 / fs, t_stop=i1 / fs, meta=json.dumps(meta), **pairs)
    print(f'  {sub}: fs {fs:.0f}, recording {dur:.0f} s, rest {lo:.0f}-{hi:.0f} s, kept {i0 / fs:.1f}-{i1 / fs:.1f} s '
          f'({(i1 - i0) / fs:.0f} s), pairs {meta["pairs"]}, dropped contacts '
          f'{[o for s in meta["sides"].values() for (_, o, st) in s["contacts"] if st != "good"]}', flush=True)


t_all = time.time()
for sub, p in plan.items():
    if p['status'] != 'ok' or (only and sub not in only):
        continue
    if (OUT / f'{sub}.npz').exists():
        print(sub, 'already extracted', flush=True)
        continue
    print(sub, Path(p['choice']['key']).name, f"{p['choice']['size'] / 1e9:.2f} GB", flush=True)
    if sub in local:
        fif = Path(local[sub])
        assert fif.stat().st_size == p['choice']['size'], 'local file is not the planned recording'
        extract(sub, p, fif)
        continue
    fif = D / 'raw' / sub / Path(p['choice']['key']).name
    download(p['choice']['key'], p['choice']['size'], fif)
    extract(sub, p, fif)
    fif.unlink()
print(f'all done in {(time.time() - t_all) / 60:.1f} min', flush=True)
