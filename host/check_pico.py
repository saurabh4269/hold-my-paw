#!/usr/bin/env python3
"""Check a raw capture from the Hold My Paw Pico mic module (plan B), e.g. `dd if=/dev/serusb1 of=pico.raw`.
Reports frame count, sequence gaps, bad watermarks, paw-witness changes and loudness per half second.
usage: check_pico.py pico.raw"""
import math, struct, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from sink import lsb_mark

FRAME = 320
data = Path(sys.argv[1]).read_bytes()
i, frames, bad, prev, gaps, wit_changes, last_w = 0, [], 0, None, 0, 0, None
while i + 1 + FRAME <= len(data):
    if data[i] != ord('A'):
        i += 1; continue
    m = lsb_mark(data[i + 1:i + 1 + FRAME])
    if m is None:
        bad += 1; i += 1; continue
    seq, w = m
    s = struct.unpack('<160h', data[i + 1:i + 1 + FRAME])
    frames.append((seq, w, math.sqrt(sum(x * x for x in s[64:]) / 96)))
    if prev is not None and seq != prev + 1:
        gaps += 1
    if last_w is not None and w != last_w:
        wit_changes += 1
    prev, last_w = seq, w
    i += 1 + FRAME
print(f'frames {len(frames)}  seq {frames[0][0] if frames else "-"}..{prev}  gaps {gaps}  bad/resync {bad}  witness changes {wit_changes}')
for k in range(0, len(frames), 25):
    chunk = frames[k:k + 25]
    rms = sum(r for _, _, r in chunk) / len(chunk)
    held = sum(1 for _, w, _ in chunk if w) / len(chunk)
    print(f'{k * 0.02:5.1f}s  rms {rms:7.0f}  {"#" * min(60, int(rms / 100))}  paw {"held" if held > 0.5 else "-"}')
ok = frames and gaps == 0
print('PASS' if ok else 'CHECK', '(consecutive frames, valid watermarks)')
