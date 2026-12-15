#!/usr/bin/env python3
"""Hold My Paw's optional cloud brain: speech to text, then pick ONE approved phrase id.

This runs on the host, outside the toy. It never widens what the toy can say: it only returns a
phrase id, and on the toy nanny plays nothing but the approved local phrases (an unknown id is
refused with EINVAL). If anything fails (no network, no key, a bad answer), it returns the safe
default id 2, "Tell me more about that."

Uses the Azure AI Foundry deployments described in ~/.config/azure-burst/FOUNDRY.md
(gpt-4o-transcribe-diarize for speech to text, gpt-5-mini to choose). The key is read at run time
from the environment or by sourcing ~/.config/azure-burst/foundry.env; it is never printed, logged
or written anywhere.

    python3 host/cloudai.py --selftest           # one round trip with a synthetic TTS utterance
    python3 host/cloudai.py utterance.wav        # transcribe a WAV file and pick a phrase
"""
import io, json, os, subprocess, sys, uuid, wave, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENV_FILE = Path.home() / '.config' / 'azure-burst' / 'foundry.env'
NEEDED = ('AZURE_FOUNDRY_KEY', 'AZURE_FOUNDRY_RESOURCE', 'AZURE_FOUNDRY_OPENAI_V1')
SAFE_ID = 2
TIMEOUT = 30


def _env():
    env = {k: os.environ[k] for k in NEEDED if os.environ.get(k)}
    if len(env) < len(NEEDED) and ENV_FILE.exists():
        out = subprocess.run(['bash', '-c', f'source "{ENV_FILE}" >/dev/null 2>&1; '
                              + '; '.join(f'printf "%s\\0" "${k}"' for k in NEEDED)],
                             capture_output=True, text=True, timeout=10).stdout
        vals = out.split('\0')[:len(NEEDED)]
        for k, v in zip(NEEDED, vals):
            if v and k not in env:
                env[k] = v
    missing = [k for k in NEEDED if k not in env]
    if missing:
        raise RuntimeError('Foundry settings missing: ' + ', '.join(missing))
    return env


def _wav_bytes(pcm: bytes, rate=8000) -> bytes:
    b = io.BytesIO()
    with wave.open(b, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(pcm)
    return b.getvalue()


def _post(url, data, headers):
    req = urllib.request.Request(url, data=data, headers=headers, method='POST')
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        return json.loads(r.read())


def transcribe(pcm: bytes, env=None) -> str:
    env = env or _env()
    url = (f"https://{env['AZURE_FOUNDRY_RESOURCE']}.openai.azure.com/openai/deployments/"
           "gpt-4o-transcribe-diarize/audio/transcriptions?api-version=2025-04-01-preview")
    bnd = uuid.uuid4().hex
    parts = []
    for name, value in (('response_format', 'json'), ('chunking_strategy', 'auto')):
        parts.append(f'--{bnd}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode())
    parts.append(f'--{bnd}\r\nContent-Disposition: form-data; name="file"; filename="utt.wav"\r\n'
                 'Content-Type: audio/wav\r\n\r\n'.encode() + _wav_bytes(pcm) + b'\r\n')
    parts.append(f'--{bnd}--\r\n'.encode())
    res = _post(url, b''.join(parts), {'api-key': env['AZURE_FOUNDRY_KEY'],
                                      'Content-Type': f'multipart/form-data; boundary={bnd}'})
    return (res.get('text') or '').strip()


def load_phrases():
    man = ROOT / 'build' / 'phrases' / 'manifest.json'
    return [(m['id'], m['text']) for m in json.loads(man.read_text())]


def choose(text: str, phrases, env=None) -> int:
    env = env or _env()
    menu = '\n'.join(f'{i}: {t}' for i, t in phrases)
    system = ('You choose the reply for a plush toy talking with a young child. You can only answer '
              'by choosing exactly one phrase id from the approved list. If the child asks about '
              'anything unsafe, private or grown-up, choose the phrase that sends them to a grown-up. '
              'Reply with JSON only: {"id": <number>}.\n\nApproved phrases:\n' + menu)
    body = {'model': 'gpt-5-mini', 'response_format': {'type': 'json_object'},
            'messages': [{'role': 'system', 'content': system},
                         {'role': 'user', 'content': f'The child said: "{text}"' if text else
                          'The child said nothing we could understand.'}]}
    res = _post(env['AZURE_FOUNDRY_OPENAI_V1'] + 'chat/completions', json.dumps(body).encode(),
                {'api-key': env['AZURE_FOUNDRY_KEY'], 'Content-Type': 'application/json'})
    pid = int(json.loads(res['choices'][0]['message']['content'])['id'])
    return pid if pid in {i for i, _ in phrases} else SAFE_ID


def reply_for(pcm: bytes, phrases=None):
    """Returns (phrase_id, transcript_or_None, error_or_None). Never raises."""
    try:
        env = _env()
        phrases = phrases or load_phrases()
        text = transcribe(pcm, env)
        return choose(text, phrases, env), text, None
    except Exception as e:      # any failure -> the safe default; the error text holds no secrets
        return SAFE_ID, None, f'{type(e).__name__}: {str(e)[:120]}'


def _selftest():
    env = _env()
    phrases = load_phrases()
    req = urllib.request.Request(env['AZURE_FOUNDRY_OPENAI_V1'] + 'audio/speech', method='POST',
                                 data=json.dumps({'model': 'gpt-4o-mini-tts', 'voice': 'alloy',
                                                  'input': 'I built a big castle with my blocks today!',
                                                  'response_format': 'wav'}).encode(),
                                 headers={'api-key': env['AZURE_FOUNDRY_KEY'], 'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        wav24 = r.read()
    pcm = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', 'pipe:0', '-ar', '8000', '-ac', '1',
                          '-f', 's16le', 'pipe:1'], input=wav24, capture_output=True, check=True).stdout
    pid, text, err = reply_for(pcm, phrases)
    print(f'heard: {text!r}\nreply: {pid} {dict(phrases).get(pid)!r}\nerror: {err}')
    return 0 if err is None and text else 1


if __name__ == '__main__':
    if sys.argv[1:] == ['--selftest']:
        sys.exit(_selftest())
    if len(sys.argv) == 2:
        with wave.open(sys.argv[1]) as w:
            assert w.getframerate() == 8000 and w.getnchannels() == 1 and w.getsampwidth() == 2
            pcm = w.readframes(w.getnframes())
        pid, text, err = reply_for(pcm)
        print(json.dumps({'id': pid, 'heard': text, 'error': err}))
        sys.exit(0)
    print(__doc__); sys.exit(2)
