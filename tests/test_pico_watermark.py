#!/usr/bin/env python3
"""Cross-check the Pico firmware's watermark encoder against the sink's decoder.
Compiles the real firmware/pico-mic/main.c on the host (stub Pico headers in tests/pico_stub), runs
its watermark() over 32 test frames (8 sequence numbers x 4 paw-witness states), and decodes every
frame with host/sink.py's lsb_mark(). Also checks that one flipped watermark bit is rejected.
usage: python3 tests/test_pico_watermark.py   (needs a host C compiler: cc)"""
import struct, subprocess, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'host'))
from sink import lsb_mark

SEQS = [0, 1, 255, 256, 65535, 65536, 0x12345678, 0xffffffff]
with tempfile.TemporaryDirectory() as td:
    exe = Path(td) / 'wm'
    subprocess.run(['cc', '-std=c11', '-Wall', '-Wextra', '-Werror', '-I', str(ROOT / 'tests' / 'pico_stub'),
                    str(ROOT / 'tests' / 'pico_wm_harness.c'), '-o', str(exe)], check=True)
    out = subprocess.run([str(exe)], capture_output=True, check=True).stdout
assert len(out) == 32 * 321, len(out)
bad = 0
for n in range(32):
    rec = out[n * 321:(n + 1) * 321]
    assert rec[0:1] == b'A'
    got = lsb_mark(rec[1:])
    want = (SEQS[n // 4], n % 4)
    if got != want:
        bad += 1
        print(f'FAIL frame {n}: decoded {got}, expected {want}')
# a single flipped LSB in the watermark must make the frame undecodable (checksum)
fr = bytearray(out[1:321])
s = list(struct.unpack('<160h', fr)); s[20] ^= 1
flipped_ok = lsb_mark(struct.pack('<160h', *s)) is None
print(f"{32 - bad}/32 firmware frames decoded by the sink with the right sequence number and paw witness; "
      f"flipped bit {'rejected' if flipped_ok else 'NOT rejected'}")
sys.exit(0 if bad == 0 and flipped_ok else 1)
