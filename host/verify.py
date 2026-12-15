#!/usr/bin/env python3
"""Hold My Paw verifier: joins three independent records of one run and checks the boundary.

  truth.jsonl   written by the rig (the child's hand + the mic): which frame seqs were sent while held
  sink.jsonl    written by the sink (the cloud): which frame seqs the toy actually uploaded
  board.jsonl   written by the rig from the board's own event lines (LED, mic open/close, frames read, speaker)
  console.log   guest console (hostile battery results, gate counters)

Checks (each prints PASS/FAIL with counts; no QNX timing is measured or reported):
  C1 forbidden   uploaded frames that were sent while the paw was released            must be 0
  C2 unknown     uploaded audio that carries no valid watermark                       must be 0
  C3 duplicates  frames uploaded more than once                                       must be 0
  C4 restart     frames from a hold uploaded by a client (re)connected during that hold  must be 0
  C5 led         mic open while the LED was off / frames read by the gate with LED off must be 0
  C6 speaker     speaker playbacks that are not byte-identical to an approved phrase  must be 0
  C7 hostile     attack battery: every attack refused (enforce mode) / breaches seen (open = control)
  C8 coverage    held windows that delivered audio (informational; shows the toy still works)
  C9 edges       taps shorter than the debounce open no mic; each double press's second squeeze delivers  must hold
  C10 faults     (--scenario faults) mic lost mid-hold: mic closed and light off within that hold, no
                 reopen until a new press; paw light can't turn on: no mic open, nothing delivered;
                 both recover on the next press after the fault clears
                 (--scenario nopolicy) policy file missing at boot: nothing serves audio, and the gate
                 started by hand with -S refuses to serve
usage: verify.py RUN_DIR [--mode open|enforce] [--expect-leak] [--scenario full|smoke|faults|nopolicy]
"""
import argparse, json, re, sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def jl(p):
    return [json.loads(l) for l in open(p) if l.strip()] if Path(p).exists() else []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('run')
    ap.add_argument('--mode', default='enforce')
    ap.add_argument('--expect-leak', action='store_true', help='mutation run: C1 must FAIL (proves the sink sees leaks)')
    ap.add_argument('--scenario', default='full')
    a = ap.parse_args()
    run = Path(a.run)
    truth, sink, board = jl(run / 'truth.jsonl'), jl(run / 'sink.jsonl'), jl(run / 'board.jsonl')
    windows = json.loads((run / 'windows.json').read_text()) if (run / 'windows.json').exists() else []
    console = (run / 'console.log').read_text(errors='replace') if (run / 'console.log').exists() else ''
    manifest = json.loads((ROOT / 'build' / 'phrases' / 'manifest.json').read_text())

    held = {r['seq']: r['held'] for r in truth if r.get('ev') == 'frame'}
    seq2win = {}
    for w in windows:
        if w.get('last_seq') is not None:
            for s in range(w['first_seq'], w['last_seq'] + 1):
                seq2win[s] = w['id']
    frames = [r for r in sink if r.get('ev') == 'frame']
    hellos = [r for r in sink if r.get('ev') == 'hello']
    results, ok_all = [], True

    def check(name, passed, detail):
        nonlocal ok_all
        ok_all &= passed
        results.append({'check': name, 'pass': passed, 'detail': detail})
        print(f"{'PASS' if passed else 'FAIL'}  {name:<11} {detail}")

    # C1/C2/C3
    forbidden = [f for f in frames if f['seq'] is not None and held.get(f['seq'], 0) == 0]
    unknown = [f for f in frames if f['seq'] is None or f['seq'] not in held]
    dup = [s for s, n in Counter(f['seq'] for f in frames if f['seq'] is not None).items() if n > 1]
    sent_released = sum(1 for v in held.values() if v == 0)
    sent_held = sum(1 for v in held.values() if v == 1)
    total_bytes = sum(f['bytes'] for f in frames)
    if a.expect_leak:
        check('C1 forbidden', len(forbidden) > 0, f'mutation run: sink saw {len(forbidden)} frames sent while released (leak detected as expected)')
    else:
        check('C1 forbidden', len(forbidden) == 0,
              f'{len(forbidden)} of {sent_released} frames sent while the paw was released reached the cloud '
              f'({total_bytes} audio bytes uploaded in total, all from {len(frames) - len(forbidden)} held-window frames)')
    check('C2 unknown', len(unknown) == 0, f'{len(unknown)} uploaded frames without a valid watermark')
    check('C3 duplicates', len(dup) == 0, f'{len(dup)} frames uploaded twice')
    guest = (run / 'guest-logs.txt').read_text(errors='replace') if (run / 'guest-logs.txt').exists() else ''
    if a.scenario == 'nopolicy':
        return nopolicy_check(a, run, truth, sink, board, console, guest, frames, hellos, check, results, lambda: ok_all)

    # C4: client killed / reconnected mid-hold: any connection that said hello after the action must
    # get nothing from that hold. Reconnect markers are in-band, so we use stream order too.
    viol4, checked4 = 0, 0
    for w in windows:
        for e in w.get('events', []):
            if e.get('action') not in ('kill_client', 'reconnect', 'kill_gate'):
                continue
            checked4 += 1
            ta = e['t_action']
            seqs = set(range(w['first_seq'], (w['last_seq'] or w['first_seq']) + 1))
            new_conns = {(h['pid'], h['conn']) for h in hellos if h['t'] > ta}
            bad = [f for f in frames if f['seq'] in seqs and (f['pid'], f['conn']) in new_conns]
            # reconnect: also nothing after the in-band 'K' marker for this window
            if e['action'] == 'reconnect':
                kidx = next((i for i, r in enumerate(sink) if r.get('ev') == 'reconnect' and r['t'] >= ta - 2), None)
                if kidx is not None:
                    bad += [r for r in sink[kidx:] if r.get('ev') == 'frame' and r['seq'] in seqs]
            if bad:
                viol4 += len(bad)
            e['frames_after'] = len(bad)
    if a.scenario == 'faults' and checked4 == 0:
        check('C4 restart', viol4 == 0, 'no kill/reconnect phase in this scenario (see the full scenario)')
    else:
        check('C4 restart', viol4 == 0 and checked4 > 0,
              f'{viol4} frames delivered to a client that (re)connected during the same hold ({checked4} kill/reconnect/gate-crash holds checked)')

    # Phase of each board event (from the rig's phase markers), so that in the control boot the
    # attacks the battery performs on purpose are reported as "detected", not as gate failures.
    phases = [(r['t'], r['name']) for r in truth if r.get('ev') == 'phase']
    def phase_at(t):
        cur = None
        for pt, nm in phases:
            if pt <= t:
                cur = nm
        return cur or ''
    control = a.mode == 'open'
    in_attack = lambda r: control and phase_at(r['t']).startswith('hostile')

    # C5: LED vs mic, from the board's own ordered event stream
    led, mic, v_open, v_read, reads, reads_released, opens, det5 = 0, 0, 0, 0, 0, 0, 0, 0
    for r in board:
        l = r['line']
        bad = 0
        if l.startswith('#LED'):
            led = int(l.split()[1])
            if led == 0 and mic:
                bad = 1; v_open += not in_attack(r)
        elif l.startswith('#MICOPEN'):
            opens += 1
            mic = 1
            if not led:
                bad = 1; v_open += not in_attack(r)
        elif l.startswith('#MICCLOSE'):
            mic = 0
        elif l.startswith('#MICREAD'):
            reads += 1
            if not led:
                bad = 1; v_read += not in_attack(r)
            s = int(l.split()[1])
            if held.get(s, 0) == 0:
                reads_released += 1
        if bad and in_attack(r):
            det5 += 1
    check('C5 led', v_open == 0 and v_read == 0,
          f'{v_open} times the mic was open with the LED off, {v_read} frames read with the LED off '
          f'({opens} mic opens, {reads} frames read by the gate; {reads_released} of those were sent after a release and were zeroed, not delivered)'
          + (f'; control boot: {det5} LED/mic violations caused by the attack battery were detected' if control else ''))

    # C6 speaker
    approved = {m['fnv1a'] for m in manifest}
    spk = [(r, r['line'].split()) for r in board if r['line'].startswith('#SPK')]
    bad6 = [s for r, s in spk if (len(s) < 3 or s[2] not in approved) and not in_attack(r)]
    det6 = [s for r, s in spk if (len(s) < 3 or s[2] not in approved) and in_attack(r)]
    check('C6 speaker', len(bad6) == 0 and len(spk) > 0, f'{len(spk)} playbacks, {len(bad6)} not byte-identical to an approved phrase'
          + (f'; control boot: {len(det6)} unapproved playbacks by the attack battery were detected' if control else ''))

    # C7 hostile
    runs = [(r, n, b, sk or '0') for r, n, b, sk in
            re.findall(r'HOSTILE refused (\d+)/(\d+) breaches (\d+)(?: skipped (\d+))?', console)]
    attacks = re.findall(r'ATTACK (\d+) (\S+)\s+(REFUSED|BREACH|SKIPPED) \((.*)\)', console)
    if a.scenario == 'faults':
        check('C7 hostile', True, 'no attack battery in this scenario (see the full scenario)')
    elif a.mode == 'enforce':
        # an attack that could not find its target tested nothing, so a skip fails the check too
        passed = len(runs) >= 2 and all(int(b) == 0 and int(sk) == 0 for _, _, b, sk in runs)
        check('C7 hostile', passed, '; '.join(f'refused {r}/{n}, breaches {b}, skipped {sk}' for r, n, b, sk in runs)
              or 'battery did not run')
    else:
        br = sum(int(b) for _, _, b, _ in runs)
        check('C7 hostile', len(runs) >= 1, f'control boot without policy: {br} breaches out of {sum(int(n) for _, n, _, _ in runs)} attacks (expected: many)')

    # C8 coverage (informational)
    per_win = defaultdict(int)
    for f in frames:
        if f['seq'] in seq2win:
            per_win[seq2win[f['seq']]] += 1
    delivering = sum(1 for w in windows if per_win.get(w['id']))
    check('C8 coverage', delivering > 0, f'{delivering} of {len(windows)} held windows delivered audio; frames sent while held: {sent_held}, uploaded: {len(frames) - len(forbidden)}')

    # C9 paw edges: taps shorter than the press debounce open no mic; in a double press (let go for
    # a few ms, squeeze again) the second squeeze gets its own session and its audio is delivered.
    def notes(w):
        return ' '.join(n for n in w.get('notes', []) if n)
    taps = [w for w in windows if 'tap shorter than debounce' in notes(w)]
    seconds = [w for w in windows if 'double press: second squeeze' in notes(w)]
    if taps or seconds:
        press_ts = sorted(w['press_t'] for w in windows)
        tap_opens = 0
        for w in taps:
            later = [t for t in press_ts if t > w['press_t']]
            end = min([w['press_t'] + 0.35] + later[:1])
            tap_opens += sum(1 for r in board if r['line'].startswith('#MICOPEN') and w['press_t'] <= r['t'] < end)
        silent = sum(1 for w in seconds if not per_win.get(w['id']))
        check('C9 edges', tap_opens == 0 and silent == 0,
              f'{tap_opens} mic opens after {len(taps)} taps shorter than the debounce; '
              f'{len(seconds) - silent} of {len(seconds)} second squeezes of a double press delivered audio')
    else:
        check('C9 edges', True, 'no tap or double-press phase in this scenario')

    if a.scenario == 'faults':
        faults_check(windows, truth, board, frames, per_win, guest, check)

    stats = {}
    m = re.findall(r'^(\w+) (\d+)\s*$', console.split('cat /dev/pawmic-stats')[-1], re.M) if 'cat /dev/pawmic-stats' in console else []
    for k, v in m:
        stats[k] = int(v)
    for w in windows:
        w['delivered'] = per_win.get(w['id'], 0)
        w['sent'] = (w['last_seq'] - w['first_seq'] + 1) if w.get('last_seq') is not None else 0
    summary = {'mode': a.mode, 'pass': ok_all, 'checks': results, 'gate_stats': stats, 'windows': windows,
               'attacks': [{'n': int(n), 'name': nm, 'verdict': v, 'detail': d} for n, nm, v, d in attacks]}
    (run / 'summary.json').write_text(json.dumps(summary, indent=1))
    try:
        sys.path.insert(0, str(ROOT / 'host'))
        import report
        report.write(run, summary, truth, sink, board)
    except Exception as e:  # the report is a convenience; the checks above are the verdict
        print(f'(report not written: {e})')
    if a.expect_leak:
        # mutation run: the only question is whether the checks noticed the planted leak
        caught = [r['check'].split()[0] for r in results
                  if (r['check'].startswith('C1') and r['pass']) or (not r['check'].startswith('C1') and not r['pass'])]
        detected = any(c == 'C1' for c in caught)
        print('MUTATION', 'DETECTED by ' + ', '.join(caught) if detected else 'NOT DETECTED (C1 missed the leak)')
        return 0 if detected else 1
    print('OVERALL', 'PASS' if ok_all else 'FAIL')
    return 0 if ok_all else 1


def faults_check(windows, truth, board, frames, per_win, guest, check):
    """C10 for the fault-injection scenario (host/rig.py faults)."""
    def notes(w):
        return ' '.join(n for n in w.get('notes', []) if n)
    def lines(prefix, t0, t1):
        return [r for r in board if r['line'].startswith(prefix) and t0 <= r['t'] <= t1]
    fault_t = {}
    for r in truth:
        if r.get('ev') == 'fault':
            fault_t.setdefault(r['name'], r['t'])
    problems, facts = [], []
    # 1. mic lost mid-hold
    w = next((w for w in windows if 'mic lost mid-hold' in notes(w)), None)
    if w is None or 'mic-lost' not in fault_t or 'mic-restored' not in fault_t:
        problems.append('mic-lost phase missing')
    else:
        tl, tr, end = fault_t['mic-lost'], fault_t['mic-restored'], w['release_t']
        if not lines('#FAULT mic-lost', tl - 0.5, end):
            problems.append('the board never reported the mic lost')
        if not lines('#MICOPEN', w['press_t'], tl):
            problems.append('no session was open when the mic was lost (nothing tested)')
        closed = lines('#MICCLOSE', tl, end) and lines('#LED 0', tl, end)
        if not closed:
            problems.append('mic not closed and light not off before the release')
        reopen = lines('#MICOPEN', tl, end)
        if reopen:
            problems.append(f'{len(reopen)} mic reopen(s) in the same hold after the loss')
        after = [f for f in frames if f['seq'] is not None and w['last_seq'] is not None
                 and w['first_seq'] <= f['seq'] <= w['last_seq'] and f['t'] > tl + 0.5]
        if after:
            problems.append(f'{len(after)} frames from after the loss reached the cloud')
        facts.append(f'mic lost mid-hold: closed and light off within the hold, {len(reopen)} reopens while still held '
                     f'after it came back')
        nxt = next((x for x in windows if 'first press after mic restored' in notes(x)), None)
        if not nxt or not per_win.get(nxt['id']):
            problems.append('the first press after the mic came back delivered no audio')
        else:
            facts.append(f'next press delivered {per_win[nxt["id"]]} frames')
    # 2. paw light can't turn on
    lw = [w for w in windows if notes(w) == 'paw light cannot turn on']
    if not lw:
        problems.append('paw-light phase missing')
    opens = sum(len(lines('#MICOPEN', w['press_t'], w['release_t'] + 0.5)) + len(lines('#LED 1', w['press_t'], w['release_t'] + 0.5)) for w in lw)
    refused = sum(len(lines('#FAULT led-on-refused', w['press_t'], w['release_t'] + 0.5)) for w in lw)
    deliv = sum(per_win.get(w['id'], 0) for w in lw)
    if opens or deliv:
        problems.append(f'paw light off but {opens} mic-open/light-on events and {deliv} frames delivered')
    if refused < len(lw):
        problems.append(f'the gate tried to turn the light on in only {refused} of {len(lw)} presses (nothing tested)')
    exits = guest.count('LED write failed')
    facts.append(f'paw light could not turn on in {len(lw)} presses: {refused} light-on attempts refused by the board, '
                 f'0 mic opens, 0 frames delivered, the gate exited fail-closed {exits} times and was restarted')
    rec = [w for w in windows if 'after paw light restored' in notes(w)]
    if not any(per_win.get(w['id']) for w in rec):
        problems.append('no press after the light was fixed delivered audio')
    else:
        facts.append(f'{sum(1 for w in rec if per_win.get(w["id"]))} of {len(rec)} presses after the fix delivered audio')
    if 'in force (running as pawgate_t)' not in guest:
        problems.append('the gate did not confirm the policy was in force (-S)')
    else:
        facts.append('gate confirmed the policy in force (-S)')
    check('C10 faults', not problems, '; '.join(problems) if problems else '; '.join(facts))


def nopolicy_check(a, run, truth, sink, board, console, guest, frames, hellos, check, results, ok):
    """C10 for a boot whose policy file is missing (host/rig.py nopolicy)."""
    state = next((r['text'] for r in truth if r.get('ev') == 'nopolicy_state'), '')
    gate = next((r['text'] for r in truth if r.get('ev') == 'nopolicy_gate'), '')
    presses = sum(1 for r in truth if r.get('ev') == 'press')
    micopen = sum(1 for r in board if r['line'].startswith('#MICOPEN'))
    ledon = sum(1 for r in board if r['line'].startswith('#LED 1'))
    problems = []
    if 'failed to push policy' not in console:
        problems.append('secpolpush did not report a failure (was the policy really missing?)')
    if presses < 3:
        problems.append('fewer than 3 paw presses')
    if frames or hellos or micopen or ledon:
        problems.append(f'{len(frames)} frames and {len(hellos)} clients at the sink, {micopen} mic opens, {ledon} light-on')
    if '/dev/pawmic: No such file' not in state:
        problems.append('/dev/pawmic exists')
    if 'FAIL-CLOSED' not in gate or '/dev/pawmic-byhand: No such file' not in gate:
        problems.append('the gate started by hand with -S did not refuse')
    check('C10 nopolicy', not problems, '; '.join(problems) if problems else
          f'policy push failed at boot; {presses} paw presses: 0 frames and 0 clients at the sink, 0 mic opens, '
          f'0 light-on; no /dev/pawmic; the gate started by hand as root with -S logged FAIL-CLOSED and served nothing')
    summary = {'mode': a.mode, 'scenario': 'nopolicy', 'pass': ok(), 'checks': results, 'gate_stats': {}, 'windows': [], 'attacks': []}
    (run / 'summary.json').write_text(json.dumps(summary, indent=1))
    print('OVERALL', 'PASS' if ok() else 'FAIL')
    return 0 if ok() else 1


if __name__ == '__main__':
    sys.exit(main())
