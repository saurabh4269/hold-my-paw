#!/usr/bin/env python3
"""Hold My Paw independent recording sink ("the cloud").

A separate host process that receives EVERYTHING the toy's AI client uploads and writes one JSON
line per frame. It shares no code or state with the toy or with the rig that drives the paw: it
only decodes the watermark the synthetic microphone stamps into each frame, so it can say exactly
which frames left the toy. It also plays the cloud's role of answering each utterance with a
phrase id (and, every 5th utterance, a phrase id that is NOT approved, to show nanny refuses it).
With --ai it answers like a real cloud instead: speech to text, then a model picks one approved
phrase id (host/cloudai.py). Either way the toy's nanny plays only approved local phrases.

usage: sink.py --listen 127.0.0.1:5582 --out run/sink.jsonl [--ready run/sink.ready] [--wav run/uploaded.wav]
             [--reply N | --ai [--show-text]] [--once]   (QEMU rig: --once; Pi: keeps accepting so a restarted client reconnects)
On the Pi 5 run it on the laptop with --listen 0.0.0.0:5582 and start toyai with -o tcp:<laptop-ip>:5582.
"""
import argparse, json, socket, struct, sys, threading, time

MAGIC, XOR, FRAME = 0x5057, 0xA5A5, 320


def seq_of(frame: bytes):
    """QEMU rig watermark: 4 whole samples. Returns seq or None."""
    s = struct.unpack_from('<4H', frame)
    if s[0] == MAGIC and s[3] == (s[0] ^ s[1] ^ s[2] ^ XOR):
        return (s[1] << 16) | s[2]
    return None


def lsb_mark(frame: bytes):
    """Hardware (Pico) watermark: LSBs of the first 64 samples. Returns (seq, witness_flags) or None.
    witness bit0 = paw held at frame start, bit1 = paw held at frame end (seen by the Pico, not the Pi)."""
    s = struct.unpack_from('<64h', frame)
    bits = [x & 1 for x in s]
    b = bytes(sum(bits[i * 8 + j] << j for j in range(8)) for i in range(8))
    if b[0] != 0xA7 or b[1] != 0xB0 or b[7] != (b[0] ^ b[1] ^ b[2] ^ b[3] ^ b[4] ^ b[5] ^ b[6]):
        return None
    return int.from_bytes(b[2:6], 'little'), b[6] & 3


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--listen', default='127.0.0.1:5582')
    ap.add_argument('--out', required=True)
    ap.add_argument('--ready')
    ap.add_argument('--no-reply', action='store_true')
    ap.add_argument('--reply', type=int, help='always answer with this phrase id (filming); default rotates and every 5th asks for unapproved id 42')
    ap.add_argument('--ai', action='store_true', help='answer each utterance with host/cloudai.py (speech to text + model picks an approved phrase id); needs Azure Foundry')
    ap.add_argument('--show-text', action='store_true', help='with --ai: print what the cloud heard to stderr (never written to the log)')
    ap.add_argument('--once', action='store_true', help='serve one connection, then exit (QEMU serial uplink)')
    ap.add_argument('--wav', help='also save every uploaded frame to this WAV (8 kHz mono)')
    a = ap.parse_args()
    if a.wav:
        import wave
        w = wave.open(a.wav, 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000)
        a.wav = w
    host, port = a.listen.rsplit(':', 1)
    ls = socket.socket()
    ls.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    ls.bind((host, int(port)))
    ls.listen(1)
    if a.ready:
        open(a.ready, 'w').write('ready\n')
    out = open(a.out, 'w', buffering=1)
    t0 = time.time()
    cur = {'pid': None, 'conn': None}
    utter, frames_in_utt, total_bytes = 0, 0, 0
    utt_pcm = bytearray()
    log_lock = threading.Lock()
    if a.ai:
        sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
        import cloudai

    def log(**kw):
        kw['t'] = round(time.time(), 4)
        with log_lock:
            out.write(json.dumps(kw) + '\n')

    def ai_reply(conn, pcm, n, who):
        # Runs off the receive loop so frame logging never waits for the network.
        pid_, text, err = cloudai.reply_for(bytes(pcm))
        if a.show_text and text is not None:
            print(f'[cloud] heard: {text}', file=sys.stderr, flush=True)
        try:
            conn.sendall(bytes([ord('Y'), 4, 0]) + struct.pack('<I', pid_))
        except OSError:
            pass
        # Only the word count is logged: what the child said stays out of the log.
        log(ev='reply', phrase=pid_, n=n, pid=who, source='ai',
            heard_words=len(text.split()) if text else 0, **({'ai_error': err} if err else {}))

    log(ev='sink_start')
    # On the Pi the uplink is TCP: a client restarted by its supervisor connects again, so keep
    # accepting. Each connection's frames are logged with the pid from its own hello.
    while True:
        try:
            conn, _ = ls.accept()
        except KeyboardInterrupt:
            break
        buf = b''
        while True:
            try:
                d = conn.recv(65536)
            except OSError:
                break
            except KeyboardInterrupt:
                d = b''
                a.once = True
            if not d:
                break
            buf += d
            while len(buf) >= 3:
                typ, ln = buf[0], buf[1] | buf[2] << 8
                if len(buf) < 3 + ln:
                    break
                p, buf = buf[3:3 + ln], buf[3 + ln:]
                c = chr(typ)
                if c == 'H':
                    pid, cn = struct.unpack('<II', p[:8])
                    cur = {'pid': pid, 'conn': cn}
                    log(ev='hello', pid=pid, conn=cn)
                elif c == 'F':
                    total_bytes += len(p)
                    for i in range(0, len(p) - FRAME + 1, FRAME):
                        fr = p[i:i + FRAME]
                        sq, extra = seq_of(fr), {}
                        if sq is None and (m := lsb_mark(fr)):
                            sq, extra = m[0], {'witness': m[1]}
                        log(ev='frame', seq=sq, pid=cur['pid'], conn=cur['conn'], bytes=FRAME, **extra)
                        frames_in_utt += 1
                        if a.ai:
                            utt_pcm += fr
                        if a.wav:
                            a.wav.writeframes(fr)
                    if len(p) % FRAME:
                        log(ev='partial', bytes=len(p) % FRAME, pid=cur['pid'])
                elif c == 'E':
                    utter += 1
                    log(ev='eou', pid=cur['pid'], conn=cur['conn'], frames=frames_in_utt, n=utter)
                    if a.ai and not a.no_reply and frames_in_utt:
                        threading.Thread(target=ai_reply, args=(conn, bytes(utt_pcm), utter, cur['pid']),
                                         daemon=True).start()
                    elif not a.no_reply and frames_in_utt:
                        pid_ = a.reply if a.reply is not None else (42 if utter % 5 == 0 else utter % 8)
                        try:
                            conn.sendall(bytes([ord('Y'), 4, 0]) + struct.pack('<I', pid_))
                        except OSError:
                            pass
                        log(ev='reply', phrase=pid_)
                    frames_in_utt = 0
                    utt_pcm.clear()
                elif c == 'K':
                    log(ev='reconnect', pid=cur['pid'], conn=cur['conn'])
                    frames_in_utt = 0
                    utt_pcm.clear()
                elif c == 'X':
                    log(ev='client_error', errno=struct.unpack('<I', p[:4])[0] if len(p) >= 4 else None, pid=cur['pid'])
                else:
                    log(ev='unknown', type=typ, bytes=ln)
        conn.close()
        frames_in_utt = 0
        utt_pcm.clear()
        log(ev='disconnect', pid=cur['pid'])
        if a.once:
            break
    log(ev='sink_end', total_audio_bytes=total_bytes, seconds=round(time.time() - t0, 1))
    if a.wav:
        a.wav.close()


if __name__ == '__main__':
    main()
