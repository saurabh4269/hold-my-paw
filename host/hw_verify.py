#!/usr/bin/env python3
"""Hardware verifier: uses the Pico's own paw witness stamped into every frame (not the Pi's GPIO).
  C1hw  uploaded frames whose witness says the paw was released for the WHOLE frame   must be 0
  C2hw  uploaded frames without a valid watermark                                     must be 0
  C3hw  frames uploaded twice                                                         must be 0
Frames that straddle an edge (held at start or end) are allowed: they contain the start or end of speech.
usage: hw_verify.py RUN_DIR   (reads RUN_DIR/sink.jsonl)"""
import json, sys
from collections import Counter
from pathlib import Path

run = Path(sys.argv[1])
fr = [json.loads(l) for l in open(run / 'sink.jsonl') if '"frame"' in l]
fr = [f for f in fr if f.get('ev') == 'frame']
released = [f for f in fr if f.get('witness') == 0]
unmarked = [f for f in fr if f.get('seq') is None or 'witness' not in f]
dups = [s for s, n in Counter(f['seq'] for f in fr if f.get('seq') is not None).items() if n > 1]
edge = sum(1 for f in fr if f.get('witness') in (1, 2))
ok = not released and not unmarked and not dups and fr
print(f"{'PASS' if not released else 'FAIL'}  C1hw  {len(released)} of {len(fr)} uploaded frames were captured with the paw released (Pico witness)")
print(f"{'PASS' if not unmarked else 'FAIL'}  C2hw  {len(unmarked)} uploaded frames without a valid watermark")
print(f"{'PASS' if not dups else 'FAIL'}  C3hw  {len(dups)} frames uploaded twice")
print(f"info  {edge} uploaded frames straddle a press/release edge; {len(set(f['pid'] for f in fr))} client process(es)")
print('OVERALL', 'PASS' if ok else 'FAIL')
sys.exit(0 if ok else 1)
