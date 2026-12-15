#!/usr/bin/env python3
"""Give the bear a voice: synthesize the 8 approved phrases with gpt-4o-mini-tts (Azure AI Foundry)
and save them as 8 kHz mono s16 WAVs in host/phrases/NN.wav. host/make_phrases.py then builds the
approved phrase set and manifest from them (without these files it uses chimes).

The phrase TEXT list lives in host/make_phrases.py; this script reads it, so the words the bear can
say are defined in one place. Changing a phrase changes its hash in the manifest, so rebuild the
images and rerun the tests afterwards (tests/run_all.sh).

    python3 host/make_voice.py [--voice coral]
Needs ffmpeg and the Foundry settings (see host/cloudai.py; the key is never printed).
"""
import argparse, json, subprocess, sys, urllib.request, wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import cloudai          # noqa: E402  (Foundry settings loader)
import make_phrases     # noqa: E402  (the approved TEXT list)

STYLE = ('Speak warmly, gently and a little slowly, like a kind teddy bear talking to a small child '
         'at bedtime. Friendly and calm, never excited or loud.')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--voice', default='coral')
    a = ap.parse_args()
    env = cloudai._env()
    out = HERE / 'phrases'
    out.mkdir(exist_ok=True)
    for i, text in enumerate(make_phrases.TEXT):
        body = {'model': 'gpt-4o-mini-tts', 'voice': a.voice, 'input': text, 'instructions': STYLE,
                'response_format': 'wav'}
        req = urllib.request.Request(env['AZURE_FOUNDRY_OPENAI_V1'] + 'audio/speech', method='POST',
                                     data=json.dumps(body).encode(),
                                     headers={'api-key': env['AZURE_FOUNDRY_KEY'], 'Content-Type': 'application/json'})
        with urllib.request.urlopen(req, timeout=60) as r:
            src = r.read()
        # 8 kHz mono s16, trim leading/trailing silence, gentle fade-out so playback ends cleanly
        pcm = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', 'pipe:0', '-af',
                              'silenceremove=start_periods=1:start_threshold=-45dB,areverse,'
                              'silenceremove=start_periods=1:start_threshold=-45dB,'
                              'afade=t=in:d=0.05,areverse',
                              '-ar', '8000', '-ac', '1', '-f', 's16le', 'pipe:1'],
                             input=src, capture_output=True, check=True).stdout
        dst = out / f'{i:02d}.wav'
        with wave.open(str(dst), 'wb') as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000); w.writeframes(pcm)
        print(f'{dst.name}: {len(pcm)} bytes  "{text}"')
    print(f'voice: gpt-4o-mini-tts, {a.voice}. Next: python3 host/make_phrases.py, then tests/run_all.sh')


if __name__ == '__main__':
    main()
