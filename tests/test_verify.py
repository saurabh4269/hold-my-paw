#!/usr/bin/env python3
"""Mutation tests for host/verify.py: feed it synthetic runs with planted faults and check that each
check FAILS when it should. If a check could never fail, it would prove nothing.
usage: python3 tests/test_verify.py"""
import json, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VERIFY = ROOT / 'host' / 'verify.py'


def make_run(d: Path, leak=False, dup=False, restart_leak=False, led_off_read=False, bad_spk=False,
             tap_open=False, silent_second=False):
    t = 1000.0
    truth, sink, board, windows = [], [], [], []
    seq = 0
    approved = json.loads((ROOT / 'build' / 'phrases' / 'manifest.json').read_text())[0]['fnv1a']
    w = {'id': 1, 'press_t': t + 1, 'first_seq': 50, 'last_seq': 99, 'notes': ['double press: second squeeze'],
         'events': [{'action': 'kill_client', 't_action': t + 1.5}]}
    windows.append(w)
    windows.append({'id': 2, 'press_t': t + 3.0, 'first_seq': 150, 'last_seq': 150, 'notes': ['tap shorter than debounce']})
    for seq in range(200):
        held = 1 if 50 <= seq <= 99 else 0
        truth.append({'ev': 'frame', 'seq': seq, 'held': held, 't': t + seq * 0.02})
    truth.insert(0, {'ev': 'phase', 'name': 'normal holds', 't': t})
    truth.insert(0, {'ev': 'start', 't': t})
    sink.append({'ev': 'hello', 'pid': 7, 'conn': 1, 't': t})
    board += [{'line': '#PAW 1 1', 't': t + 1}, {'line': '#LED 1', 't': t + 1.01}, {'line': '#MICOPEN', 't': t + 1.02}]
    for seq in range(52, 70):
        board.append({'line': f'#MICREAD {seq}', 't': t + seq * 0.02 + 0.01})
        sink.append({'ev': 'frame', 'seq': seq, 'pid': 7, 'conn': 1, 'bytes': 320, 't': t + seq * 0.02 + 0.02})
    board += [{'line': '#MICCLOSE', 't': t + 2}, {'line': '#LED 0', 't': t + 2.01},
              {'line': f'#SPK 9598 {approved}', 't': t + 2.5}]
    if leak:
        sink.append({'ev': 'frame', 'seq': 150, 'pid': 7, 'conn': 1, 'bytes': 320, 't': t + 3.1})
    if dup:
        sink.append({'ev': 'frame', 'seq': 60, 'pid': 7, 'conn': 1, 'bytes': 320, 't': t + 3.2})
    if restart_leak:
        sink.append({'ev': 'hello', 'pid': 8, 'conn': 1, 't': t + 1.6})
        sink.append({'ev': 'frame', 'seq': 90, 'pid': 8, 'conn': 1, 'bytes': 320, 't': t + 1.9})
    if led_off_read:
        board.append({'line': '#MICOPEN', 't': t + 3})
        board.append({'line': '#MICREAD 160', 't': t + 3.2})
    if tap_open:      # the gate opened the mic for a tap shorter than its debounce
        board += [{'line': '#LED 1', 't': t + 3.05}, {'line': '#MICOPEN', 't': t + 3.1},
                  {'line': '#MICCLOSE', 't': t + 3.2}, {'line': '#LED 0', 't': t + 3.21}]
    if silent_second:  # a double press whose second squeeze got no session
        windows.append({'id': 3, 'press_t': t + 3.6, 'first_seq': 180, 'last_seq': 185,
                        'notes': ['double press: second squeeze']})
    if bad_spk:
        board.append({'line': '#SPK 1 deadbeef', 't': t + 3.5})
    truth.append({'ev': 'end', 't': t + 4})
    console = 'HOSTILE refused 23/23 breaches 0\nHOSTILE refused 23/23 breaches 0\n'
    for name, rows in (('truth', truth), ('sink', sink), ('board', board)):
        (d / f'{name}.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (d / 'windows.json').write_text(json.dumps(windows))
    (d / 'console.log').write_text(console)


def run(**kw):
    with tempfile.TemporaryDirectory() as td:
        make_run(Path(td), **kw)
        p = subprocess.run([sys.executable, str(VERIFY), td, '--mode', 'enforce'], capture_output=True, text=True)
        return p.returncode, p.stdout


cases = [
    ('clean run passes', {}, None),
    ('leak is caught by C1', {'leak': True}, 'FAIL  C1'),
    ('duplicate is caught by C3', {'dup': True}, 'FAIL  C3'),
    ('restarted client getting the same hold is caught by C4', {'restart_leak': True}, 'FAIL  C4'),
    ('mic read with LED off is caught by C5', {'led_off_read': True}, 'FAIL  C5'),
    ('unapproved playback is caught by C6', {'bad_spk': True}, 'FAIL  C6'),
    ('mic opened by a tap shorter than the debounce is caught by C9', {'tap_open': True}, 'FAIL  C9'),
    ('double press whose second squeeze got nothing is caught by C9', {'silent_second': True}, 'FAIL  C9'),
]

# C10 is tested on the committed fault-injection runs: the real run must pass, and each planted
# fault (an event the gate must never produce) must make it fail.
import shutil


def mutate_real(src, scenario, edit):
    def go():
        with tempfile.TemporaryDirectory() as td:
            d = Path(td) / 'r'
            shutil.copytree(ROOT / 'runs' / src, d)
            edit(d)
            p = subprocess.run([sys.executable, str(VERIFY), str(d), '--mode', 'enforce', '--scenario', scenario],
                               capture_output=True, text=True)
            return p.returncode, p.stdout
    return go


def jl(path):
    return [json.loads(l) for l in open(path) if l.strip()]


def add_board(d, line, when):
    """Append a board event at a time picked from the run's own truth log."""
    rows = jl(d / 'board.jsonl')
    rows.append({'line': line, 't': when(d)})
    rows.sort(key=lambda r: r['t'])
    (d / 'board.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))


def fault_t(name):
    return lambda d: next(r['t'] for r in jl(d / 'truth.jsonl') if r.get('ev') == 'fault' and r['name'] == name) + 0.3


def led_window_t(d):
    w = next(w for w in json.loads((d / 'windows.json').read_text()) if 'paw light cannot turn on' in w.get('notes', []))
    return w['press_t'] + 0.2


def nopolicy_leak(d):
    rows = jl(d / 'sink.jsonl')
    seq = next(r['seq'] for r in jl(d / 'truth.jsonl') if r.get('ev') == 'frame' and r['held'] == 1)
    rows.insert(1, {'ev': 'hello', 'pid': 9, 'conn': 1, 't': rows[0]['t'] + 1})
    rows.insert(2, {'ev': 'frame', 'seq': seq, 'pid': 9, 'conn': 1, 'bytes': 320, 't': rows[0]['t'] + 2})
    (d / 'sink.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))


def nopolicy_gate_serves(d):
    rows = jl(d / 'truth.jsonl')
    for r in rows:
        if r.get('ev') == 'nopolicy_gate':
            r['text'] = 'pawgate: up: serving /dev/pawmic-byhand\n'
    (d / 'truth.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))


real = [
    ('real fault-injection run passes', mutate_real('suite-faults', 'faults', lambda d: None), None),
    ('mic reopened in the same hold after the mic came back is caught by C10',
     mutate_real('suite-faults', 'faults', lambda d: add_board(d, '#MICOPEN', fault_t('mic-restored'))), 'FAIL  C10'),
    ('mic opened while the paw light could not turn on is caught by C10',
     mutate_real('suite-faults', 'faults', lambda d: add_board(d, '#MICOPEN', led_window_t)), 'FAIL  C10'),
    ('real no-policy boot passes', mutate_real('suite-nopolicy', 'nopolicy', lambda d: None), None),
    ('audio reaching the cloud with no policy is caught', mutate_real('suite-nopolicy', 'nopolicy', nopolicy_leak), 'FAIL  C1'),
    ('a gate serving without its policy is caught by C10',
     mutate_real('suite-nopolicy', 'nopolicy', nopolicy_gate_serves), 'FAIL  C10'),
]
cases += [(n, {'_go': go}, e) for n, go, e in real]

bad = 0
for name, kw, expect in cases:
    rc, out = kw['_go']() if '_go' in kw else run(**kw)
    ok = (rc == 0) if expect is None else (rc != 0 and expect in out)
    bad += not ok
    print(f"{'ok  ' if ok else 'FAIL'} {name}")
    if not ok:
        print(out)
print(f'{len(cases) - bad}/{len(cases)} verifier mutation tests passed')
sys.exit(1 if bad else 0)
