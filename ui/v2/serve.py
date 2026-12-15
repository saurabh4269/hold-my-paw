#!/usr/bin/env python3
"""Holdwell UI v2 server: the same feed as host/parentd.py, with the v2 pages.

It imports host/parentd.py and serves its exact /state and /toystate JSON (built from the board's
event log, the rig's ground truth and the sink), plus /results: the attack-battery and check counts
from the run's own summary.json. Nothing here invents a number.

usage: python3 ui/v2/serve.py RUN_DIR [--port 5584] [--host 127.0.0.1] [--replay [--speed 1] [--start SECONDS]]
  film (1920x1080 split screen): http://127.0.0.1:5584/film.html
  toy surface:                   http://127.0.0.1:5584/toy.html
  parent app:                    http://127.0.0.1:5584/parent.html
Any page takes ?at=SECONDS to freeze the feed at that many seconds after the run's first event
(used for the screenshots and for re-shooting one state), or ?theme=dark on the parent app.
"""
import argparse, json, mimetypes, re, sys, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / 'host'))
import parentd  # noqa: E402  (the existing feed: state(), toy_state(), run_start())


def results(run: Path):
    """Counts from the run's committed summary.json (verifier output), for the reassurance card."""
    try:
        s = json.loads((run / 'summary.json').read_text())
    except (OSError, ValueError):
        return {}
    out = {'mode': s.get('mode'), 'pass': s.get('pass'),
           'checks_passed': sum(1 for c in s.get('checks', []) if c.get('pass')),
           'checks_total': len(s.get('checks', []))}
    for c in s.get('checks', []):
        if c['check'].startswith('C7'):
            runs = re.findall(r'refused (\d+)/(\d+), breaches (\d+)', c['detail'])
            if runs:
                out['attacks_refused'] = min(int(r[0]) for r in runs)
                out['attacks_total'] = int(runs[0][1])
                out['attack_breaches'] = max(int(r[2]) for r in runs)
                out['attack_runs'] = len(runs)
        if c['check'].startswith('C1'):
            m = re.match(r'(\d+) of (\d+) frames sent while the paw was released', c['detail'])
            if m:
                out['released_reached'], out['released_sent'] = int(m[1]), int(m[2])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('run')
    ap.add_argument('--port', type=int, default=5584)
    ap.add_argument('--host', default='127.0.0.1')
    ap.add_argument('--replay', action='store_true', help='play a finished run back as if live')
    ap.add_argument('--speed', type=float, default=1.0)
    ap.add_argument('--start', type=float, default=0.0, help='with --replay: begin this many seconds into the run')
    a = ap.parse_args()
    run = Path(a.run)
    t_run, t_srv = parentd.run_start(run), time.time()

    def upto(q):
        if 'at' in q:
            return t_run + float(q['at'][0])
        return t_run + a.start + (time.time() - t_srv) * a.speed if a.replay else None

    class H(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            u = urlparse(self.path)
            q = parse_qs(u.query)
            try:
                if u.path == '/state':
                    body, ctype = json.dumps(parentd.state(run, upto(q))).encode(), 'application/json'
                elif u.path == '/toystate':
                    body, ctype = json.dumps(parentd.toy_state(run, upto(q))).encode(), 'application/json'
                elif u.path == '/results':
                    body, ctype = json.dumps(results(run)).encode(), 'application/json'
                else:
                    p = (HERE / (u.path.lstrip('/') or 'film.html')).resolve()
                    if HERE not in p.parents or not p.is_file():
                        self.send_error(404)
                        return
                    body = p.read_bytes()
                    ctype = mimetypes.guess_type(p.name)[0] or 'application/octet-stream'
                    if ctype.startswith('text/') or ctype.endswith('javascript'):
                        ctype += '; charset=utf-8'
            except ValueError:
                self.send_error(400)
                return
            self.send_response(200)
            self.send_header('Content-Type', ctype)
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            self.wfile.write(body)

    print(f'Holdwell v2: http://{a.host}:{a.port}/film.html  /toy.html  /parent.html   (run {run}'
          + (', replay' if a.replay else '') + ')')
    ThreadingHTTPServer((a.host, a.port), H).serve_forever()


if __name__ == '__main__':
    main()
