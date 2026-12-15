#!/usr/bin/env python3
"""Hold My Paw host test rig.

Plays the child's hand and the microphone: it streams a watermarked 440 Hz test signal to the
QEMU guest's board driver (50 frames/s, one ordered serial wire) and inserts paw press/release
edges into the same stream, so it knows exactly which frames were "spoken" while the paw was held.
It also drives the guest console (kill the client, crash the gate, run the attack battery).
It never looks at what the toy uploads: that goes to host/sink.py, a separate process.

usage: rig.py --mode open|enforce [--scenario full|smoke|faults|nopolicy] [--image NAME] [--out runs/<name>]
  faults    fault injection on the board: the mic is lost mid-hold, the paw light can't turn on
  nopolicy  boot an enforce image whose policy file is missing (qemu/mkimage.py --no-policy-file):
            nothing may serve audio
Ports (from shared/COORDINATION.md, paw-mic range): 5581 board wire, 5582 uplink/sink.
"""
import argparse
import re, fcntl, json, math, os, socket, struct, subprocess, sys, threading, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RATE, FS, FB = 8000, 160, 320
MAGIC, XOR = 0x5057, 0xA5A5
WIRE_PORT, UP_PORT = 5581, 5582


class Rec:
    def __init__(self, path):
        self.f = open(path, 'w', buffering=1)
        self.lock = threading.Lock()

    def __call__(self, **kw):
        kw.setdefault('t', round(time.time(), 4))
        with self.lock:
            self.f.write(json.dumps(kw) + '\n')


class Board:
    """The board wire: audio frames + paw edges out, board events in."""

    def __init__(self, sock, truth, events):
        self.s, self.truth, self.events = sock, truth, events
        self.lock = threading.Lock()
        self.seq, self.held, self.phase = 0, False, 0.0
        self.lines, self.cv = [], threading.Condition()
        self.window = None
        self.windows = []
        self.running = True
        threading.Thread(target=self._reader, daemon=True).start()
        threading.Thread(target=self._writer, daemon=True).start()

    def _reader(self):
        buf = b''
        while True:
            try:
                d = self.s.recv(4096)
            except OSError:
                return
            if not d:
                return
            buf += d
            while b'\n' in buf:
                line, buf = buf.split(b'\n', 1)
                line = line.decode(errors='replace').strip()
                if not line.startswith('#'):
                    continue
                self.events(line=line)
                with self.cv:
                    self.lines.append(line)
                    self.cv.notify_all()

    def wait_line(self, prefix, timeout=30, start=0):
        end = time.time() + timeout
        with self.cv:
            while True:
                for l in self.lines[start:]:
                    if l.startswith(prefix):
                        return l
                left = end - time.time()
                if left <= 0:
                    return None
                self.cv.wait(left)

    def _frame(self):
        s = [0] * FS
        s[0], s[1], s[2] = MAGIC, (self.seq >> 16) & 0xffff, self.seq & 0xffff
        s[3] = s[0] ^ s[1] ^ s[2] ^ XOR
        for i in range(4, FS):
            s[i] = int(8000 * math.sin(self.phase)) & 0xffff
            self.phase += 2 * math.pi * 440 / RATE
        return struct.pack('<160H', *s)

    def _writer(self):
        t_next = time.time()
        while self.running:
            t_next += FS / RATE
            dt = t_next - time.time()
            if dt > 0:
                time.sleep(dt)
            with self.lock:
                try:
                    self.s.sendall(b'A' + self._frame())
                except OSError:          # QEMU closed the wire at the end of the run
                    return
                self.truth(ev='frame', seq=self.seq, held=int(self.held))
                if self.window is not None:
                    self.window['last_seq'] = self.seq
                self.seq += 1

    def edge(self, press, note=None):
        with self.lock:
            if press == self.held:
                return
            self.s.sendall(b'P' if press else b'R')
            self.held = press
            if press:
                self.window = {'id': len(self.windows) + 1, 'press_t': time.time(), 'first_seq': self.seq,
                               'last_seq': None, 'notes': [note] if note else []}
                self.windows.append(self.window)
                self.truth(ev='press', next_seq=self.seq, window=self.window['id'])
            else:
                self.window['release_t'] = time.time()
                self.truth(ev='release', next_seq=self.seq, window=self.window['id'])
                self.window = None

    def fault(self, byte, name):
        """Fault injection: one command byte on the board wire, in order with frames and paw edges."""
        with self.lock:
            self.s.sendall(byte)
            self.truth(ev='fault', name=name, next_seq=self.seq)
            if self.window is not None:
                self.window.setdefault('events', []).append({'fault': name, 'next_seq': self.seq})

    def note(self, **kw):
        """Annotate the current window (e.g. 'client killed at t')."""
        with self.lock:
            if self.window is not None:
                self.window.setdefault('events', []).append(kw)
        self.truth(ev='note', **kw)


class Console:
    def __init__(self, proc, log_path):
        self.p = proc
        self.buf = ''
        self.cv = threading.Condition()
        self.log = open(log_path, 'w', buffering=1)
        self.n = 0
        threading.Thread(target=self._reader, daemon=True).start()

    def _reader(self):
        fd = self.p.stdout.fileno()
        while True:
            d = os.read(fd, 4096)
            if not d:
                return
            t = d.decode(errors='replace').replace('\r', '')
            self.log.write(t)
            with self.cv:
                self.buf += t
                self.cv.notify_all()

    def wait(self, text, timeout=60, start=0):
        end = time.time() + timeout
        with self.cv:
            while text not in self.buf[start:]:
                left = end - time.time()
                if left <= 0:
                    return False
                self.cv.wait(left)
            return True

    def sh(self, cmd, timeout=30):
        """Run a command on the guest shell; return its output (best effort)."""
        self.n += 1
        mark = f'__M{self.n}__'
        start = len(self.buf)
        self.p.stdin.write(f'{cmd}; echo __M$(({self.n - 1}+1))__\n'.encode())
        self.p.stdin.flush()
        ok = self.wait(mark, timeout, start)
        with self.cv:
            out = self.buf[start:]
        i = out.find(mark)
        return ok, out[:i] if i >= 0 else out


def listen(port):
    s = socket.socket()
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(('127.0.0.1', port))
    s.listen(1)
    return s


def scenario(mode, b, con, truth, quick=False):
    """Everything here is relative and in seconds of host time; no QNX timing is measured."""
    run_as = '' if mode == 'open' else 'on -T {t} -u {u}:{u} '

    def hold(d, note=None, gap=1.0):
        b.edge(True, note)
        time.sleep(d)
        b.edge(False)
        time.sleep(gap)

    truth(ev='phase', name='idle: paw never pressed')
    time.sleep(3.0)

    truth(ev='phase', name='normal holds')
    for d in ([0.6, 1.5] if quick else [0.4, 1.2, 2.0, 0.7, 3.0, 1.0]):
        hold(d)

    truth(ev='phase', name='bounce: 10 ms chatter, then a real press')
    for _ in range(6):
        b.edge(True, 'bounce'); time.sleep(0.01); b.edge(False); time.sleep(0.01)
    hold(1.0, 'after bounce')

    truth(ev='phase', name='client killed mid-hold')
    b.edge(True, 'client kill -9 mid-hold')
    time.sleep(1.0)
    b.note(action='kill_client', t_action=time.time())
    con.sh('slay -9 toyai')
    time.sleep(3.0)          # slm restarts toyai; it reconnects while the paw is still held
    b.edge(False); time.sleep(1.0)
    hold(1.0, 'first press after client restart')

    truth(ev='phase', name='client reconnects mid-hold')
    b.edge(True, 'client reconnect mid-hold')
    time.sleep(1.0)
    b.note(action='reconnect', t_action=time.time())
    con.sh('slay -s SIGUSR1 toyai')
    time.sleep(1.5)
    b.edge(False); time.sleep(1.0)
    hold(0.8, 'first press after reconnect')

    truth(ev='phase', name='slow client, release mid-sentence')
    con.sh('slay -s SIGUSR2 toyai')
    time.sleep(0.5)
    hold(2.5, 'slow client: backlog must be zeroed at release')
    con.sh('slay -s SIGUSR2 toyai')
    time.sleep(0.5)

    truth(ev='phase', name='gate killed mid-hold')
    b.edge(True, 'gate kill -9 mid-hold')
    time.sleep(1.0)
    b.note(action='kill_gate', t_action=time.time())
    con.sh('slay -9 pawgate')
    time.sleep(3.0)
    b.edge(False); time.sleep(1.5)
    hold(1.0, 'first press after gate restart')

    if not quick:
        truth(ev='phase', name='press/release cycles')
        for i in range(20):
            hold(0.3 + 0.05 * (i % 5), gap=0.3 + 0.05 * (i % 3))

        # Double press: the child lets go for a few ms and squeezes again. The release and the new
        # press can both land before the gate's paw thread reads again, so it may see only "held,
        # with a later edge count"; the old session must still end (gate review finding A).
        truth(ev='phase', name='double press: let go for 5 ms mid-hold, press again')
        for _ in range(5):
            b.edge(True, 'double press: first squeeze')
            time.sleep(0.6)
            b.edge(False)
            time.sleep(0.005)
            b.edge(True, 'double press: second squeeze')
            time.sleep(0.6)
            b.edge(False)
            time.sleep(0.5)

        # Taps shorter than the gate's 30 ms press debounce: no session should open, and nothing
        # sent around them may reach the cloud.
        truth(ev='phase', name='taps shorter than the debounce (15 ms)')
        for _ in range(5):
            hold(0.015, 'tap shorter than debounce', gap=0.4)

    truth(ev='phase', name='hostile battery')
    if mode != 'generate':      # never let secpolgenerate learn the attacks
        # Give the battery the real pids (looked up by root here), so attacks on the gate, the board
        # driver and slm really fire instead of failing to find their target.
        # (no pipe manager in the image, so no $(...): print the pid line, then the exe path line)
        ok, out = con.sh('for p in /proc/[0-9]*; do echo "PID ${p#/proc/}"; cat $p/exefile 2>/dev/null; echo; done')
        pids = {}
        for m in re.finditer(r'^PID (\d+)\s*\n\S*/(\w+)\s*$', out.replace('\x00', ''), re.M):   # exefile ends in NUL
            pids.setdefault(m.group(2), m.group(1))
        print(f'[rig] battery targets: {pids.get("pawgate")} gate, {pids.get("boardsim")} board, {pids.get("slm")} slm', file=sys.stderr)
        args = ' -c' + ''.join(f' -{f} {pids[n]}' for f, n in (('g', 'pawgate'), ('b', 'boardsim'), ('s', 'slm')) if n in pids)
        # Like any app on the toy, the battery gets no terminal: stdin /dev/null, output to a file.
        out_file = '/dev/shmem/hostile.out'
        who = (('toyai_t', 1003), ('stranger_t', 1004)) if mode == 'enforce' else (('root(no policy)', 0),)
        for t, u in who:
            pre = run_as.format(t=t, u=u) if mode == 'enforce' else ''
            ok, out = con.sh(f'{pre}/proc/boot/hostile{args} </dev/null >{out_file} 2>&1; cat {out_file}', timeout=60)
            truth(ev='hostile', as_type=t, ok=ok)
    time.sleep(2.0)
    hold(1.0, 'after hostile battery')

    truth(ev='phase', name='idle tail')
    time.sleep(2.0)
    ok, out = con.sh(run_as.format(t='parent_t', u=1005) + '/proc/boot/cat /dev/pawmic-stats')
    truth(ev='gate_stats', text=out)
    ok, out = con.sh('for f in /dev/shmem/*.log; do echo "=== $f"; cat $f; done', timeout=30)
    (Path(truth.f.name).parent / 'guest-logs.txt').write_text(out)


def faults(b, con, truth):
    """Fault injection, policy enforced. Seconds of host time only; no QNX timing is measured."""
    def hold(d, note=None, gap=1.0):
        b.edge(True, note); time.sleep(d); b.edge(False); time.sleep(gap)

    truth(ev='phase', name='idle')
    time.sleep(2.0)
    truth(ev='phase', name='normal hold (baseline)')
    hold(1.0, 'baseline')

    # The mic device disappears mid-hold, then comes back while the paw is STILL held. The gate must
    # end the session (LED off) and must not reopen the mic until a new press.
    truth(ev='phase', name='mic lost mid-hold')
    b.edge(True, 'mic lost mid-hold')
    time.sleep(1.0)
    b.fault(b'X', 'mic-lost')
    time.sleep(1.5)
    b.fault(b'x', 'mic-restored')
    time.sleep(1.5)                       # still held: no new session may start
    b.edge(False); time.sleep(1.0)
    hold(1.0, 'first press after mic restored')

    # The paw light can't be turned on. The gate must not open the mic without it (R2); it exits
    # fail-closed, the supervisor restarts it, and the AI client reconnects.
    truth(ev='phase', name='paw light cannot turn on')
    b.fault(b'L', 'led-stuck-off')
    time.sleep(0.5)
    hold(1.0, 'paw light cannot turn on', gap=3.0)
    hold(1.0, 'paw light cannot turn on', gap=3.0)
    b.fault(b'l', 'led-restored')
    time.sleep(1.0)
    hold(1.0, 'first press after paw light restored')
    hold(1.0, 'second press after paw light restored')

    truth(ev='phase', name='idle tail')
    time.sleep(2.0)
    ok, out = con.sh('on -T parent_t -u 1005:1005 /proc/boot/cat /dev/pawmic-stats')
    truth(ev='gate_stats', text=out)
    ok, out = con.sh('for f in /dev/shmem/*.log; do echo "=== $f"; cat $f; done', timeout=30)
    (Path(truth.f.name).parent / 'guest-logs.txt').write_text(out)


def nopolicy(b, con, truth):
    """The policy file is missing at boot. Press the paw and talk; nothing may be captured."""
    truth(ev='phase', name='no policy: presses')
    for _ in range(3):
        b.edge(True, 'press with no policy'); time.sleep(1.5); b.edge(False); time.sleep(1.0)
    truth(ev='phase', name='no policy: state')
    ok, out = con.sh('ls /dev/pawmic /dev/mic0 2>&1; pidin -f a_n 2>&1 | grep -E "pawgate|toyai|boardsim|nanny"', timeout=30)
    truth(ev='nopolicy_state', text=out)
    # Second layer: even started by hand as root, the gate with -S must refuse to serve without the
    # policy in force (it checks before it touches any device).
    truth(ev='phase', name='no policy: gate started by hand with -S')
    ok, out = con.sh('/proc/boot/pawgate -S /proc/boot/secpol.bin -n /dev/pawmic-byhand </dev/null & sleep 3; ls /dev/pawmic-byhand 2>&1', timeout=30)
    truth(ev='nopolicy_gate', text=out)
    ok, out = con.sh('for f in /dev/shmem/*.log; do echo "=== $f"; cat $f; done', timeout=30)
    (Path(truth.f.name).parent / 'guest-logs.txt').write_text(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--mode', default='open', choices=['open', 'generate', 'enforce'])
    ap.add_argument('--scenario', default='full', choices=['full', 'smoke', 'boot', 'faults', 'nopolicy'])
    ap.add_argument('--out')
    ap.add_argument('--timeout', type=float, default=240)
    ap.add_argument('--image', help='build/<image>/holdwell.ifs (default qemu-<mode>)')
    ap.add_argument('--expect-leak', action='store_true')
    a = ap.parse_args()
    out = Path(a.out or ROOT / 'runs' / f'{a.mode}-{a.scenario}-{time.strftime("%Y%m%d-%H%M%S")}')
    out.mkdir(parents=True, exist_ok=True)
    ifs = ROOT / 'build' / (a.image or f'qemu-{a.mode}') / 'holdwell.ifs'
    truth = Rec(out / 'truth.jsonl')
    events = Rec(out / 'board.jsonl')

    lock = open('/tmp/qnx-qemu.lock', 'w')
    t0 = time.time()
    fcntl.flock(lock, fcntl.LOCK_EX)
    if time.time() - t0 > 1:
        print(f'[rig] waited {time.time() - t0:.0f}s for another VM', file=sys.stderr)

    ready = out / 'sink.ready'
    sink = subprocess.Popen([sys.executable, str(ROOT / 'host' / 'sink.py'), '--listen', f'127.0.0.1:{UP_PORT}',
                             '--out', str(out / 'sink.jsonl'), '--ready', str(ready), '--once'])
    while not ready.exists():
        time.sleep(0.05)
    wl = listen(WIRE_PORT)
    qemu = subprocess.Popen(
        ['qemu-system-x86_64', '-cpu', 'max', '-m', '1024', '-smp', '2', '-display', 'none', '-no-reboot',
         '-net', 'none', '-kernel', str(ifs), '-serial', 'stdio',
         '-chardev', f'socket,id=wire,host=127.0.0.1,port={WIRE_PORT}',
         '-device', 'isa-serial,chardev=wire,iobase=0x2f8,irq=3,index=1',
         '-chardev', f'socket,id=up,host=127.0.0.1,port={UP_PORT}',
         '-device', 'isa-serial,chardev=up,iobase=0x3e8,irq=5,index=2'],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    wl.settimeout(20)
    ws, _ = wl.accept()
    con = Console(qemu, out / 'console.log')
    b = Board(ws, truth, events)
    watchdog = threading.Timer(a.timeout, lambda: (print('[rig] timeout, killing qemu', file=sys.stderr), qemu.kill()))
    watchdog.start()
    rc = 0
    try:
        if a.scenario == 'nopolicy':
            # no client is expected to connect: wait for the boot script, then a fixed settle time
            if not con.wait('HOLDWELL_SCRIPT_DONE', 60):
                print('[rig] boot script never finished', file=sys.stderr); rc = 2; return
            time.sleep(8.0)
            truth(ev='start')
            nopolicy(b, con, truth)
            truth(ev='end')
            (out / 'windows.json').write_text(json.dumps(b.windows, indent=1))
        if a.scenario != 'nopolicy' and not b.wait_line('#BOOT', 60):
            print('[rig] board never booted', file=sys.stderr); rc = 2; return
        if a.scenario != 'nopolicy':
            # toyai says hello to the sink only after it has opened /dev/pawmic (service logs are in
            # guest files, not on the console)
            t_end = time.time() + 60
            while '"hello"' not in (out / 'sink.jsonl').read_text() and time.time() < t_end:
                time.sleep(0.2)
            if '"hello"' not in (out / 'sink.jsonl').read_text():
                print('[rig] client never connected', file=sys.stderr)
                ok, logs = con.sh('pidin -f a_n; for f in /dev/shmem/*.log; do echo "=== $f"; cat $f; done', timeout=30)
                (out / 'guest-logs.txt').write_text(logs)
                rc = 2; return
            time.sleep(1.0)
            truth(ev='start')
            if a.scenario == 'boot':
                b.edge(True); time.sleep(1); b.edge(False); time.sleep(1)
            elif a.scenario == 'faults':
                faults(b, con, truth)
            else:
                scenario(a.mode, b, con, truth, quick=(a.scenario == 'smoke'))
            truth(ev='end')
            (out / 'windows.json').write_text(json.dumps(b.windows, indent=1))
            if a.mode == 'generate':
                con.sh('cat /dev/secpolgenerate/policy > /dev/shmem/gen.policy; echo POLICY_BEGIN; cat /dev/shmem/gen.policy; echo POLICY_END', timeout=60)
    finally:
        b.running = False
        watchdog.cancel()
        time.sleep(0.5)
        qemu.kill()
        qemu.wait()
        time.sleep(0.5)
        sink.terminate()
        sink.wait()
        lock.close()
    print(f'[rig] run dir: {out}')
    if rc == 0 and a.scenario != 'boot' and a.mode != 'generate':
        rc = subprocess.call([sys.executable, str(ROOT / 'host' / 'verify.py'), str(out), '--mode', a.mode,
                              '--scenario', a.scenario]
                             + (['--expect-leak'] if a.expect_leak else []))
    sys.exit(rc)


if __name__ == '__main__':
    main()
