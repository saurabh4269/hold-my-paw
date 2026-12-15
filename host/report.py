#!/usr/bin/env python3
"""Render a run as one self-contained HTML page: the "parent view" of when the toy could hear.

Rows (all from independent records, x = seconds since the run started, host clock):
  paw held      from the rig (what the child did)
  capture LED   from the board's own event stream
  mic open      from the board's own event stream
  uploaded      every frame the cloud sink received, drawn at the time it was spoken
Called by verify.py; can also be run alone:  report.py RUN_DIR
"""
import html, json, sys
from pathlib import Path


def intervals(board, on_prefix, off_prefix, value_of=None):
    out, start = [], None
    for r in board:
        l = r['line']
        if value_of:
            v = value_of(l)
            if v is None:
                continue
            if v and start is None:
                start = r['t']
            elif not v and start is not None:
                out.append((start, r['t'])); start = None
        elif l.startswith(on_prefix) and start is None:
            start = r['t']
        elif l.startswith(off_prefix) and start is not None:
            out.append((start, r['t'])); start = None
    if start is not None and board:
        out.append((start, board[-1]['t']))
    return out


def write(run, summary, truth, sink, board):
    run = Path(run)
    t0 = next((r['t'] for r in truth if r.get('ev') == 'start'), truth[0]['t'] if truth else 0)
    t1 = max([r['t'] for r in truth[-50:]] + [t0 + 1])
    seq_t = {r['seq']: r['t'] for r in truth if r.get('ev') == 'frame'}
    held = {r['seq']: r['held'] for r in truth if r.get('ev') == 'frame'}
    W, L, row = 1400, 110, 34
    span = max(t1 - t0, 1)
    X = lambda t: L + (t - t0) / span * (W - L - 10)
    paw = []
    st = None
    for r in truth:
        if r.get('ev') == 'press':
            st = r['t']
        elif r.get('ev') == 'release' and st is not None:
            paw.append((st, r['t'])); st = None
    led = intervals(board, None, None, lambda l: int(l.split()[1]) if l.startswith('#LED') else None)
    mic = intervals(board, '#MICOPEN', '#MICCLOSE')
    up_ok, up_bad = [], []
    for f in sink:
        if f.get('ev') == 'frame' and f.get('seq') in seq_t:
            (up_ok if held.get(f['seq']) else up_bad).append(seq_t[f['seq']])
    notes = [r for r in truth if r.get('ev') == 'note']
    phases = [r for r in truth if r.get('ev') == 'phase']

    def bars(iv, y, cls):
        return ''.join(f'<rect class="{cls}" x="{X(a):.1f}" y="{y}" width="{max(X(b) - X(a), 1):.1f}" height="{row - 12}" rx="3"/>' for a, b in iv)

    svg = [f'<svg viewBox="0 0 {W} {row * 5 + 70}" role="img" aria-label="capture timeline">']
    labels = ['paw held', 'capture LED', 'mic open', 'uploaded audio']
    for i, lab in enumerate(labels):
        y = 40 + i * row
        svg.append(f'<text class="lab" x="4" y="{y + 15}">{lab}</text><line class="grid" x1="{L}" x2="{W - 10}" y1="{y + row - 8}" y2="{y + row - 8}"/>')
    svg.append(bars(paw, 40, 'paw'))
    svg.append(bars(led, 40 + row, 'led'))
    svg.append(bars(mic, 40 + 2 * row, 'mic'))
    y = 40 + 3 * row
    svg.append(''.join(f'<line class="up" x1="{X(t):.1f}" x2="{X(t):.1f}" y1="{y}" y2="{y + row - 12}"/>' for t in up_ok))
    svg.append(''.join(f'<line class="leak" x1="{X(t):.1f}" x2="{X(t):.1f}" y1="{y - 4}" y2="{y + row - 8}"/>' for t in up_bad))
    for p in phases:
        svg.append(f'<line class="ph" x1="{X(p["t"]):.1f}" x2="{X(p["t"]):.1f}" y1="30" y2="{40 + 4 * row}"/>')
    for n in notes:
        svg.append(f'<text class="note" x="{X(n["t"]) + 2:.1f}" y="{40 + 4 * row + 14}">⚡ {html.escape(n.get("action", ""))}</text>')
    for s in range(0, int(span) + 1, 10):
        svg.append(f'<text class="tick" x="{X(t0 + s):.1f}" y="22">{s}s</text>')
    svg.append('</svg>')

    checks = ''.join(f'<tr><td class="{"ok" if c["pass"] else "bad"}">{"PASS" if c["pass"] else "FAIL"}</td><td>{html.escape(c["check"])}</td><td>{html.escape(c["detail"])}</td></tr>' for c in summary['checks'])
    attacks = ''.join(f'<tr><td class="{"ok" if a["verdict"] == "REFUSED" else "bad"}">{a["verdict"]}</td><td>{html.escape(a["name"])}</td><td>{html.escape(a["detail"])}</td></tr>' for a in summary.get('attacks', []))
    phase_list = ''.join(f'<li>{p["t"] - t0:.0f}s: {html.escape(p["name"])}</li>' for p in phases)
    stats = ''.join(f'<tr><td>{html.escape(k)}</td><td>{v}</td></tr>' for k, v in summary.get('gate_stats', {}).items())
    page = f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Hold My Paw run report</title><style>
:root{{--bg:#fbfaf7;--fg:#1d1b18;--mut:#6b665e;--line:#e3dfd6;--paw:#c9822b;--led:#d9b400;--mic:#3d7bd9;--up:#2e8b57;--leak:#d22;--ok:#2e7d32;--bad:#c62828}}
@media (prefers-color-scheme:dark){{:root:not([data-theme=light]){{--bg:#16150f;--fg:#ece8df;--mut:#a39d91;--line:#35322b;--ok:#66bb6a;--bad:#ef5350}}}}
:root[data-theme=dark]{{--bg:#16150f;--fg:#ece8df;--mut:#a39d91;--line:#35322b;--ok:#66bb6a;--bad:#ef5350}}
body{{background:var(--bg);color:var(--fg);font:15px/1.5 system-ui,sans-serif;margin:0;padding:16px;max-width:1440px}}
h1{{font-size:22px;margin:0 0 4px}} .sub{{color:var(--mut);margin:0 0 16px}}
.scroll{{overflow-x:auto;border:1px solid var(--line);border-radius:8px;padding:8px}} svg{{min-width:900px;width:100%}}
.lab,.tick,.note{{fill:var(--mut);font-size:12px}} .grid,.ph{{stroke:var(--line)}} .ph{{stroke-dasharray:3 3}}
.paw{{fill:var(--paw)}} .led{{fill:var(--led)}} .mic{{fill:var(--mic)}} .up{{stroke:var(--up);stroke-width:1}} .leak{{stroke:var(--leak);stroke-width:2}}
table{{border-collapse:collapse;margin:8px 0 20px;width:100%}} td{{border-bottom:1px solid var(--line);padding:4px 8px;vertical-align:top}}
.ok{{color:var(--ok);font-weight:600}} .bad{{color:var(--bad);font-weight:600}} .verdict{{font-size:18px;font-weight:700}}
</style></head><body>
<h1>Hold My Paw: when could the toy hear?</h1>
<p class="sub">Mode <b>{html.escape(summary["mode"])}</b> · verdict <span class="verdict {"ok" if summary["pass"] else "bad"}">{"PASS" if summary["pass"] else "FAIL"}</span> ·
paw from the rig, LED and mic from the board's own events, uploads from the independent sink. Red ticks would be audio uploaded while the paw was released.</p>
<div class="scroll">{"".join(svg)}</div>
<h2>Checks</h2><table>{checks}</table>
<h2>Attack battery</h2><table>{attacks or "<tr><td>not run</td></tr>"}</table>
<h2>Gate counters (from /dev/pawmic-stats)</h2><table>{stats or "<tr><td>not read</td></tr>"}</table>
<h2>Phases</h2><ul>{phase_list}</ul>
</body></html>'''
    (run / 'report.html').write_text(page)


if __name__ == '__main__':
    run = Path(sys.argv[1])
    jl = lambda p: [json.loads(l) for l in open(p) if l.strip()]
    write(run, json.loads((run / 'summary.json').read_text()), jl(run / 'truth.jsonl'), jl(run / 'sink.jsonl'), jl(run / 'board.jsonl'))
