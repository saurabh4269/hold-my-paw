#!/usr/bin/env python3
"""Build Hold My Paw's approved phrase set: build/phrases/NN.pcm (8 kHz s16le mono) + manifest.json.

If host/phrases/NN.wav exists (e.g. recorded or TTS, 8 kHz mono 16-bit) it is used; otherwise a
distinct little chime is synthesised so every phrase has a unique, checkable fingerprint.
The manifest records each phrase's FNV-1a 32 hash, which the verifier uses to prove that the
speaker only ever played approved audio."""
import json, math, struct, sys, wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'build' / 'phrases'
TEXT = [
    "Hi! Hold my paw when you want to talk.",
    "That sounds like a great idea!",
    "Tell me more about that.",
    "Wow, what a fun story!",
    "Let's ask a grown-up about that one.",
    "I can't hear you unless you hold my paw.",
    "Good night, sleep tight!",
    "Thank you for telling me.",
]

def fnv1a(b: bytes) -> int:
    h = 2166136261
    for x in b:
        h ^= x
        h = (h * 16777619) & 0xffffffff
    return h

def chime(i: int) -> bytes:
    notes = [523.25, 587.33, 659.25, 698.46, 783.99, 880.0, 987.77, 1046.5]
    seq = [notes[(i + k * 3) % len(notes)] for k in range(3)]
    out = bytearray()
    for n, f in enumerate(seq):
        dur = 0.18 + 0.02 * ((i + n) % 3)
        N = int(8000 * dur)
        for k in range(N):
            env = min(1.0, k / 80) * (1 - k / N)
            out += struct.pack('<h', int(9000 * env * math.sin(2 * math.pi * f * k / 8000)))
    return bytes(out)

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    man = []
    for i, text in enumerate(TEXT):
        src = ROOT / 'host' / 'phrases' / f'{i:02d}.wav'
        if src.exists():
            with wave.open(str(src)) as w:
                assert w.getframerate() == 8000 and w.getnchannels() == 1 and w.getsampwidth() == 2, src
                pcm = w.readframes(w.getnframes())
            kind = 'wav'
        else:
            pcm, kind = chime(i), 'chime'
        (OUT / f'{i:02d}.pcm').write_bytes(pcm)
        man.append({'id': i, 'text': text, 'bytes': len(pcm), 'fnv1a': f'{fnv1a(pcm):08x}', 'source': kind})
    (OUT / 'manifest.json').write_text(json.dumps(man, indent=1))
    print(f'{len(man)} approved phrases -> {OUT}')

if __name__ == '__main__':
    main()
