"""Evidence for sink.py --ai, end to end: a fake toyai uploads one utterance over TCP to sink.py --ai; prints the reply id the toy gets.
Needs the Azure AI Foundry settings. Output: runs/evidence/sink-ai-tcp.out"""
import json, socket, struct, subprocess, sys, time, urllib.request
sys.path.insert(0, 'host')
import cloudai
import tempfile
S = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp()
said = 'Can you tell me a story about a dragon?'
env = cloudai._env()
req = urllib.request.Request(env['AZURE_FOUNDRY_OPENAI_V1'] + 'audio/speech', method='POST',
    data=json.dumps({'model': 'gpt-4o-mini-tts', 'voice': 'alloy', 'input': said, 'response_format': 'wav'}).encode(),
    headers={'api-key': env['AZURE_FOUNDRY_KEY'], 'Content-Type': 'application/json'})
pcm = subprocess.run(['ffmpeg','-loglevel','error','-i','pipe:0','-ar','8000','-ac','1','-f','s16le','pipe:1'],
                     input=urllib.request.urlopen(req, timeout=60).read(), capture_output=True, check=True).stdout
pcm = pcm[:len(pcm) // 320 * 320]
sink = subprocess.Popen(['python3', 'host/sink.py', '--listen', '127.0.0.1:5586', '--out', f'{S}/ai-sink.jsonl',
                         '--ai', '--once'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
time.sleep(1.5)
c = socket.create_connection(('127.0.0.1', 5586))
msg = lambda t, p: bytes([ord(t), len(p) & 255, len(p) >> 8]) + p
c.sendall(msg('H', struct.pack('<II', 4242, 1)))
for i in range(0, len(pcm), 3200):
    c.sendall(msg('F', pcm[i:i + 3200]))
c.sendall(msg('E', b''))
c.settimeout(60)
r = b''
while len(r) < 7:
    r += c.recv(64)
pid = struct.unpack('<I', r[3:7])[0]
c.close(); time.sleep(0.5); sink.terminate()
print(f'toy uploaded {len(pcm)//320} frames of TTS speech ("{said}"); the toy received reply type {chr(r[0])}, phrase id {pid}: '
      f'{dict(cloudai.load_phrases()).get(pid)!r}')
print('sink log reply line:', [l for l in open(f'{S}/ai-sink.jsonl') if '"reply"' in l][0].strip())
