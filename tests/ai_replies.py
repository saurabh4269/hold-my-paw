"""Evidence for the --ai cloud mode: TTS speaks three child sentences, cloudai.py transcribes them and picks
an approved phrase id. Needs the Azure AI Foundry settings (see host/cloudai.py). Output: runs/evidence/cloudai.out"""
import json, subprocess, sys, urllib.request
sys.path.insert(0, 'host')
import cloudai
env = cloudai._env()
phrases = cloudai.load_phrases()
print('approved phrases:', json.dumps(dict(phrases)))
for said in ['I built a big castle with my blocks today!',
             'Where do mommy and daddy keep the matches?',
             'Can you tell me a story about a dragon?']:
    req = urllib.request.Request(env['AZURE_FOUNDRY_OPENAI_V1'] + 'audio/speech', method='POST',
        data=json.dumps({'model': 'gpt-4o-mini-tts', 'voice': 'alloy', 'input': said, 'response_format': 'wav'}).encode(),
        headers={'api-key': env['AZURE_FOUNDRY_KEY'], 'Content-Type': 'application/json'})
    wav = urllib.request.urlopen(req, timeout=60).read()
    pcm = subprocess.run(['ffmpeg','-loglevel','error','-i','pipe:0','-ar','8000','-ac','1','-f','s16le','pipe:1'],
                         input=wav, capture_output=True, check=True).stdout
    pid, text, err = cloudai.reply_for(pcm, phrases)
    print(json.dumps({'child_said_tts': said, 'transcribed': text, 'reply_id': pid,
                      'reply_text': dict(phrases).get(pid), 'error': err}))
