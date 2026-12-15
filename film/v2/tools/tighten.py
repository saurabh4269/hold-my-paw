#!/usr/bin/env python3
"""Tighten the VO clips: trim leading/trailing silence and cap long internal pauses (edits silence only,
never speech). Originals are kept in vo_raw/. Usage: tighten.py VO_DIR RAW_DIR"""
import json, re, shutil, subprocess, sys
from pathlib import Path
D, RAW = Path(sys.argv[1]), Path(sys.argv[2]); RAW.mkdir(exist_ok=True)
CAP = {'c01': 0.35}           # per-clip cap for internal pauses (s); default below
DEFAULT_CAP, LEAD, TAIL = 0.55, 0.06, 0.15
meta = json.loads((D / 'lines.json').read_text())
for l in meta['lines']:
    f = D / l['file']; r = RAW / l['file']
    if not r.exists(): shutil.copy(f, r)
    dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', r], capture_output=True, text=True).stdout)
    log = subprocess.run(['ffmpeg', '-hide_banner', '-i', r, '-af', 'silencedetect=n=-50dB:d=0.45', '-f', 'null', '-'], capture_output=True, text=True).stderr
    st = [float(x) for x in re.findall(r'silence_start: ([\d.]+)', log)]; en = [float(x) for x in re.findall(r'silence_end: ([\d.]+)', log)]
    if len(en) < len(st): en.append(dur)
    keep, cur = [], 0.0
    cap = CAP.get(l['id'], DEFAULT_CAP)
    for s, e in zip(st, en):
        if s <= 0.01: cur = max(0.0, e - LEAD); continue                     # leading
        if e >= dur - 0.01: keep.append((cur, min(dur, s + TAIL))); cur = None; break   # trailing
        if e - s > cap: keep.append((cur, s + cap / 2)); cur = e - cap / 2
    if cur is not None: keep.append((cur, dur))
    parts = ''.join(f'[0]atrim={a:.4f}:{b:.4f},asetpts=PTS-STARTPTS[p{i}];' for i, (a, b) in enumerate(keep))
    fc = parts + ''.join(f'[p{i}]' for i in range(len(keep))) + f'concat=n={len(keep)}:v=0:a=1,afade=t=out:st={sum(b-a for a,b in keep)-0.03:.4f}:d=0.03[o]'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', r, '-filter_complex', fc, '-map', '[o]', '-ar', '48000', '-ac', '1', f], check=True)
    nd = sum(b - a for a, b in keep)
    print(f"{l['id']}  {dur:.2f} -> {nd:.2f}  keep {[(round(a,2), round(b,2)) for a,b in keep]}")
    l['dur'] = round(nd, 3); l['tightened'] = [(round(a, 3), round(b, 3)) for a, b in keep]
(D / 'lines.json').write_text(json.dumps(meta, indent=1))
