#!/usr/bin/env python3
"""Big live counter of what "the cloud" (host/sink.py) has actually received, for filming.

Reads RUN_DIR/sink.jsonl, which the independent sink writes, never the toy's logs. It shows:
  - the seconds of audio received (20 ms frames / 50, rounded down; a count, not a timing claim)
  - how many received frames were captured with the paw released: from the rig's ground truth in
    QEMU (truth.jsonl) or from the Pico's own paw witness on hardware. Must stay 0.

usage: cloudcount.py RUN_DIR [--once]
"""
import json, sys, time
from pathlib import Path

DIG = {
    '0': ['███', '█ █', '█ █', '█ █', '███'], '1': [' █ ', '██ ', ' █ ', ' █ ', '███'],
    '2': ['███', '  █', '███', '█  ', '███'], '3': ['███', '  █', '███', '  █', '███'],
    '4': ['█ █', '█ █', '███', '  █', '  █'], '5': ['███', '█  ', '███', '  █', '███'],
    '6': ['███', '█  ', '███', '█ █', '███'], '7': ['███', '  █', '  █', '  █', '  █'],
    '8': ['███', '█ █', '███', '█ █', '███'], '9': ['███', '█ █', '███', '  █', '███'],
}


def big(n):
    s = str(n)
    return '\n'.join('  '.join(DIG[c][r] for c in s) for r in range(5))


def jl(p):
    out = []
    try:
        for l in open(p):
            try:
                out.append(json.loads(l))
            except ValueError:
                pass
    except FileNotFoundError:
        pass
    return out


def counts(run):
    fr = [f for f in jl(run / 'sink.jsonl') if f.get('ev') == 'frame']
    truth = jl(run / 'truth.jsonl')
    if truth:
        held = {r['seq']: r['held'] for r in truth if r.get('ev') == 'frame'}
        released = sum(1 for f in fr if f.get('seq') in held and not held[f['seq']])
    else:
        released = sum(1 for f in fr if f.get('witness') == 0)
    return len(fr), released


def main():
    run = Path(sys.argv[1])
    once = '--once' in sys.argv
    last = None
    while True:
        n, rel = counts(run)
        if (n, rel) != last:
            last = (n, rel)
            if not once:
                sys.stdout.write('\033[2J\033[H')
            print('THE CLOUD: audio it has received\n')
            print(big(n // 50))
            print(f'\nseconds of audio ({n} frames)\n')
            print(('\033[32m' if rel == 0 else '\033[31m') + f'sent with the paw released: {rel}\033[0m')
            sys.stdout.flush()
        if once:
            return
        time.sleep(0.2)


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        pass
