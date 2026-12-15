#!/usr/bin/env python3
"""Hold My Paw parent view server: serves host/parent.html and /state for one run directory.

The state comes from the board's own event stream (LED and mic lines in board.jsonl), i.e. the
toy's hardware side, never from the AI client. "released_frames_uploaded" is the sink's count of
uploaded frames that the rig sent while the paw was released (should be 0).

usage: parentd.py RUN_DIR [--port 5583] [--host 127.0.0.1] [--replay [--speed 1]]
       parent view: http://127.0.0.1:5583/      toy mock: http://127.0.0.1:5583/toy
Works live (while host/rig.py is running, or on the Pi with host/hw_board_feed.py and host/sink.py
writing into RUN_DIR) and afterwards (replays the finished run's windows).
--host 0.0.0.0 lets a phone on the same network open it (for filming the parent's side).
--replay plays a finished run back as if it were live, from its first event.
/toy is the toy mock for the QEMU target: the bear's paw (held or not), the paw LED, the mic, what
the speaker played and what reached the cloud, all from the board's and the sink's own logs.
"""
import argparse, json, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent


def jl(p):
    out = []
    try:
        with open(p) as f:
            for l in f:
                try:
                    out.append(json.loads(l))
                except ValueError:
                    pass
    except FileNotFoundError:
        pass
    return out


def load(run: Path, upto=None):
    recs = [jl(run / f) for f in ('board.jsonl', 'truth.jsonl', 'sink.jsonl')]
    if upto is not None:
        recs = [[r for r in rs if r.get('t', 0) <= upto] for rs in recs]
    return recs


def run_start(run: Path):
    ts = [rs[0]['t'] for rs in load(run) if rs]
    return min(ts) if ts else time.time()


def state(run: Path, upto=None):
    board, truth, sink = load(run, upto)
    windows, led, start = [], 0, None
    for r in board:
        l = r['line']
        if l.startswith('#LED'):
            v = int(l.split()[1])
            if v and not led:
                start = r['t']
            elif led and not v and start is not None:
                windows.append({'start': start, 'end': r['t']})
                start = None
            led = v
    if start is not None:
        windows.append({'start': start, 'end': None})
    if truth:
        # QEMU: the rig's ground truth says which frames were sent while the paw was released
        held = {r['seq']: r['held'] for r in truth if r.get('ev') == 'frame'}
        leaked = sum(1 for f in sink if f.get('ev') == 'frame' and f.get('seq') in held and not held[f['seq']])
        t0 = truth[0]['t']
    else:
        # Hardware: the Pico stamps its own paw witness into every frame (0 = released all frame)
        leaked = sum(1 for f in sink if f.get('ev') == 'frame' and f.get('witness') == 0)
        t0 = board[0]['t'] if board else time.time()
    finished = any(r.get('ev') == 'end' for r in truth)
    now = upto if upto is not None else (max([r['t'] for r in board[-1:]] + [t0]) if finished else time.time())
    return {'listening': bool(led) and not finished, 'windows': windows, 't0': t0, 'now': now,
            'frames_uploaded': sum(1 for f in sink if f.get('ev') == 'frame'),
            'released_frames_uploaded': leaked, 'simulated': bool(truth)}


def toy_state(run: Path, upto=None):
    """The toy mock: everything from the board's event stream (its hardware side) and the sink."""
    board, truth, sink = load(run, upto)
    now = upto if upto is not None else time.time()
    paw = led = mic = 0
    spoke, spoke_t = None, None
    try:
        man = {m['fnv1a']: m['text'] for m in json.loads((HERE.parent / 'build' / 'phrases' / 'manifest.json').read_text())}
    except (OSError, ValueError):
        man = {}
    for r in board:
        w = r['line'].split()
        if w[0] == '#PAW' and len(w) > 1:
            paw = int(w[1])
        elif w[0] == '#LED' and len(w) > 1:
            led = int(w[1])
        elif w[0] == '#MICOPEN':
            mic = 1
        elif w[0] == '#MICCLOSE':
            mic = 0
        elif w[0] == '#SPK' and len(w) > 2:
            spoke, spoke_t = man.get(w[2], '(not an approved phrase)'), r['t']
    held = {r['seq']: r['held'] for r in truth if r.get('ev') == 'frame'}
    frames = [f for f in sink if f.get('ev') == 'frame']
    if truth:
        released = sum(1 for f in frames if f.get('seq') in held and not held[f['seq']])
    else:
        released = sum(1 for f in frames if f.get('witness') == 0)
    phase = next((r['name'] for r in reversed(truth) if r.get('ev') == 'phase'), None)
    finished = any(r.get('ev') == 'end' for r in truth)
    return {'paw': paw, 'led': led, 'mic': mic, 'frames_to_cloud': len(frames),
            'released_frames_uploaded': released,
            'spoke': spoke if spoke_t is not None and now - spoke_t < 4.0 else None,
            'phase': phase, 'simulated': bool(truth), 'finished': finished}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('run')
    ap.add_argument('--port', type=int, default=5583)
    ap.add_argument('--host', default='127.0.0.1')
    ap.add_argument('--replay', action='store_true', help='play a finished run back as if live')
    ap.add_argument('--speed', type=float, default=1.0)
    a = ap.parse_args()
    run = Path(a.run)
    t_run, t_srv = run_start(run), time.time()

    def upto():
        return t_run + (time.time() - t_srv) * a.speed if a.replay else None

    class H(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            if self.path.startswith('/state'):
                body, ctype = json.dumps(state(run, upto())).encode(), 'application/json'
            elif self.path.startswith('/toystate'):
                body, ctype = json.dumps(toy_state(run, upto())).encode(), 'application/json'
            elif self.path.startswith('/toy'):
                body, ctype = (HERE / 'toy.html').read_bytes(), 'text/html; charset=utf-8'
            else:
                body, ctype = (HERE / 'parent.html').read_bytes(), 'text/html; charset=utf-8'
            self.send_response(200)
            self.send_header('Content-Type', ctype)
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            self.wfile.write(body)

    print(f'parent view: http://{a.host}:{a.port}/   toy mock: http://{a.host}:{a.port}/toy   (run {run}'
          + (', replay' if a.replay else '') + ')')
    ThreadingHTTPServer((a.host, a.port), H).serve_forever()


if __name__ == '__main__':
    main()
