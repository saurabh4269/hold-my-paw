#!/usr/bin/env python3
"""Feed the parent view from the real toy: follow the Pi board driver's log over ssh.

On the Pi, pi/holdwell-up.sh writes the GPIO board driver's event lines (#PAW, #LED, ...) to
/data/holdwell/logs/board-gpio.log. This script follows that file and appends each line to
RUN_DIR/board.jsonl as {"t": <laptop time>, "line": "..."}, the same format host/rig.py writes in
QEMU, so host/parentd.py can show the paw light live.

The parent view reads the board driver (the hardware side), never the AI client.

usage: hw_board_feed.py RUN_DIR [--pi root@qnxpi.local] [--log /data/holdwell/logs/board-gpio.log]
       (stdin mode for testing:  ... | hw_board_feed.py RUN_DIR --stdin)
"""
import argparse, json, subprocess, sys, time
from pathlib import Path


def lines_from(a):
    if a.stdin:
        yield from sys.stdin
        return
    while True:
        # -n 0: only new events; parentd builds windows from the moment the feed starts
        p = subprocess.Popen(['ssh', '-o', 'ServerAliveInterval=5', a.pi, f'tail -n 0 -f {a.log}'],
                             stdout=subprocess.PIPE, text=True, bufsize=1)
        yield from p.stdout
        p.wait()
        print('hw_board_feed: ssh ended; reconnecting', file=sys.stderr)
        time.sleep(1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('run')
    ap.add_argument('--pi', default='root@qnxpi.local')
    ap.add_argument('--log', default='/data/holdwell/logs/board-gpio.log')
    ap.add_argument('--stdin', action='store_true')
    a = ap.parse_args()
    run = Path(a.run)
    run.mkdir(parents=True, exist_ok=True)
    with open(run / 'board.jsonl', 'a') as out:
        for l in lines_from(a):
            l = l.rstrip('\r\n')
            if not l.startswith('#'):
                continue
            out.write(json.dumps({'t': time.time(), 'line': l}) + '\n')
            out.flush()


if __name__ == '__main__':
    main()
