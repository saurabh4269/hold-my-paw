#!/usr/bin/env python3
"""Hold My Paw film v2: writes remotion/public/hmp/timeline.json (every cue in seconds of film time).
Shot marks inside captured sequences (paw light on/off) were measured from the frames themselves
(mean luma of the paw region), see AUDIT.md "Cold open timing"."""
import json, re
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
PUB = HERE / 'remotion/public'
VO = json.loads((PUB / 'hmp/vo/lines.json').read_text())
DUR = {l['id']: l['dur'] for l in VO['lines']}
TEXT = {l['id']: l['text'] for l in VO['lines']}
S = 'hmp/shots/'

video, voice, caps, sfx, bear = [], [], [], [], []

def frames(d, start, dur, **kw):
    video.append({'type': 'frames', 'dir': S + d, 'start': round(start, 3), 'dur': round(dur, 3), **kw})

def ov(kind, start, dur, **props):
    video.append({'type': 'overlay', 'kind': kind, 'start': round(start, 3), 'dur': round(dur, 3), 'props': props})

def say(cid, at):
    voice.append({'id': cid, 'at': round(at, 3)})
    return at + DUR[cid]

def fx(name, at, vol=0.5, duck=False):
    sfx.append({'src': f'hmp/sfx/{name}.wav', 'at': round(at, 3), 'volume': vol, 'duck': duck})

def bearsay(n, at, vol=1.0):
    sfx.append({'src': f'hmp/bear/{n}.wav', 'at': round(at, 3), 'volume': vol, 'duck': False})
    bear.append((n, at))

# caption zones by film time (which shot is up)
ZONES = [(0, 10.45, 'mid', False), (10.45, 29.9, 'right', True), (29.9, 69.6, 'mid', False), (69.6, 72.0, 'left', False),
         (72.0, 78.3, 'term', True), (78.3, 82.4, 'left', False), (82.4, 87.9, 'term', True), (87.9, 97.2, 'mid', True), (97.2, 999, 'phoneLeft', True)]
def zone(t):
    for a, b, p, n in ZONES:
        if a <= t < b: return p, n
    return 'mid', False

def strip(s): return re.sub(r'\s+', ' ', re.sub(r'\[[^\]]*\]', ' ', s)).strip()

PHRASES = {
 'c01': "Oh, she will. | Purple dragon again.",
 'c02': "Yep. That's the whole trick.",
 'c03': "Bedtime. She's out cold. | And I'm in the doorway... | staring at the bear like it owes me money.",
 'c04': "Every talking toy says its mic is off. | Says who? | The— sorry. The app that's listening.",
 'c05': "Last year, an AI teddy got pulled off shelves.",
 'c06': "So we didn't make the AI promise. | We took the mic away from it.",
 'c07': "Hold the paw, it hears. | Let go... | it doesn't.",
 'c09': "Okay. The real worry? | Not the mic. | The AI. | What if its brain goes bad?",
 'c10': "So we broke it. On purpose. | Killed the AI app, mid-squeeze.",
 'c11': "Her hand's still on the paw. | Light's off. Mic's off.",
 'c12': "Then we turned the AI against the toy. | The mean way.",
 'c13': "Not helping, bear.",
 'c14': "Twenty-three attacks, twice over. | Grab the mic. | Flip the light. | Pose as the gatekeeper.",
 'c15': "Not one got through.",
 'c16': "Security policy off? | Seventeen get through.",
 'c17': "On QNX, a tiny gatekeeper owns the mic. | The AI can't even touch it.",
 'c18': "It's only allowed eight things to say. | Which is, uh... more than I manage at bedtime.",
 'c19': "So now I don't stare at the bear. | I check this. | Paw down? Zero. | It only hears her while she's holding its paw.",
 'c20': "Good night, bear.",
}

def speech_segments(cid):
    """(start, end) of speech inside the clip, from ffmpeg silencedetect (pauses >= 0.12 s at -42 dB)."""
    import subprocess
    f = PUB / 'hmp/vo' / f'{cid}.wav'
    log = subprocess.run(['ffmpeg', '-hide_banner', '-i', str(f), '-af', 'silencedetect=n=-42dB:d=0.12', '-f', 'null', '-'],
                         capture_output=True, text=True).stderr
    st = [float(x) for x in re.findall(r'silence_start: ([\d.]+)', log)]; en = [float(x) for x in re.findall(r'silence_end: ([\d.]+)', log)]
    d = DUR[cid]; segs, cur = [], 0.0
    for a, b in zip(st, en + [d] * (len(st) - len(en))):
        if a > cur + 0.02: segs.append((cur, a))
        cur = b
    if cur < d - 0.02: segs.append((cur, d))
    return segs or [(0, d)]

def captions(cid, at):
    """Hand-phrased chunks; each chunk's span is its share of characters mapped onto speech-only time."""
    chunks = [c.strip() for c in PHRASES[cid].split('|')]
    segs = speech_segments(cid); talk = sum(b - a for a, b in segs)
    def clip_time(x):            # x in [0, talk] of speech time -> time inside the clip
        for a, b in segs:
            if x <= b - a: return a + x
            x -= b - a
        return segs[-1][1]
    total = sum(len(c) for c in chunks); acc = 0
    for i, ch in enumerate(chunks):
        t0 = clip_time(talk * acc / total); acc += len(ch); t1 = clip_time(talk * acc / total)
        st = at + max(0, t0 - 0.08); en = at + t1 + (0.25 if i == len(chunks) - 1 else 0.05)
        p, n = zone(st + 0.2)
        caps.append({'start': round(st, 3), 'end': round(en, 3), 'text': ch, 'pos': p, 'night': n})

def line(cid, at, **kw):
    captions(cid, at, **kw); return say(cid, at)

# ---------------------------------------------------------------- COLD OPEN (0 - 10)
# coA: replay of run 7.2 s at 0.75x. Hand lets go at 0.40 s (bubble "Tell me more about that."),
#      squeezes again at 1.73 s. coB: replay of run 46.55 s at 0.5x, used from 0.17 s; lets go at 0.67 s.
frames('coA', 0, 4.4)
fx('release', 0.38, 0.35)
bearsay('02', 0.42)
fx('squish', 1.66, 0.55); fx('swell', 1.72, 0.22)
line('c01', 2.55)
frames('coB', 4.15, 1.45, **{'from': 0.17, 'fadeIn': 0.22})
fx('glowout', 4.62, 0.3)
bearsay('05', 5.05)
frames('coB2', 5.55, 5.3, fadeIn=0.15)
ov('namesweep', 7.9, 2.3)
line('c02', 7.45)                          # spoken words end at ~9.85 s: the cold open is under 10 s

# ---------------------------------------------------------------- THE MOMENT / THE FAILURE (night, toy alone)
N0, N1 = 10.0, 30.4
video.append({'type': 'image', 'src': 'hmp/img/bear-night.jpg', 'start': N0, 'dur': N1 - N0, 'fadeIn': 1.0, 'fadeOut': 0.8,
              'kenBurns': False, 'style': {'filter': 'blur(40px)', 'transform': 'scale(1.12)'}})
video.append({'type': 'color', 'color': 'linear-gradient(180deg,rgba(31,24,19,.72),rgba(20,15,12,.80))', 'start': N0, 'dur': N1 - N0, 'fadeIn': 1.0, 'fadeOut': 0.8})
frames('toyN', N0, N1 - N0, fadeIn=1.0, fadeOut=0.8, style={'left': 480, 'width': 960}, zoom={'from': 1.0, 'to': 1.05, 'x': 0.5, 'y': 0.45})
ov('seams', N0 + 0.6, N1 - N0 - 1.2)
fx('whoosh', 9.9, 0.18)
line('c03', 10.9)
fx('creak', 13.4, 0.3)
line('c04', 19.15)
t = line('c05', 26.25)
ov('citation', 25.2, 5.1, eyebrow='November 2025',
   line='FoloToy pulled its AI teddy bear after a U.S. PIRG Education Fund report found it giving children dangerous advice.',
   source='pirg.org · Trouble in Toyland', x=40, y=40, w=410)

# ---------------------------------------------------------------- THE INSIGHT (day)
# ins1: hold at run 12.6 (paw down, "Let's ask a grown-up about that one."); ins2: replay of run 12.9 at 1x,
# squeeze at 0.40 s, let go at 3.27 s.
frames('ins1', 29.7, 4.3, fadeIn=0.8)
fx('whoosh', 29.6, 0.15)
line('c06', 30.25)
I2 = 33.75
frames('ins2', I2, 3.9)
fx('squish', I2 + 0.37, 0.5); fx('swell', I2 + 0.42, 0.2)
line('c07', 34.45)                       # "Let go" at +2.07 s = 36.52; light dies 37.02; "it doesn't" 37.6
fx('glowout', I2 + 3.27, 0.28)
frames('h165', 37.5, 1.5, fadeIn=0.15)

# ---------------------------------------------------------------- THE LIGHT CAN'T LIE
C8 = 38.55
frames('h173', 38.45, 3.0, fadeIn=0.55)     # lit: "The light comes on before the mic"
fx('swell', 38.5, 0.18)
frames('h165', 41.25, 3.6, fadeIn=0.35)     # dark: "and goes off after. If it's dark... it's deaf."
fx('glowout', 41.3, 0.22)
caps += [{'start': C8 + 0.05, 'end': C8 + 1.6, 'text': 'The light comes on before the mic,', 'pos': 'mid', 'night': False},
         {'start': C8 + 1.7, 'end': C8 + 3.0, 'text': 'and goes off after.', 'pos': 'mid', 'night': False},
         {'start': C8 + 3.2, 'end': C8 + 6.1, 'text': "If it's dark, |it's deaf.", 'pos': 'mid', 'night': False, 'line': True}]
say('c08', C8)

# ---------------------------------------------------------------- THE TWIST
frames('tw', 44.7, 7.5, fadeIn=0.55, zoom={'from': 1.0, 'to': 1.035, 'x': 0.25, 'y': 0.35})
line('c09', 45.05)

# ---------------------------------------------------------------- BREAK 1: AI app killed mid-squeeze
frames('b1a', 52.1, 5.3, fadeIn=0.4)       # hand on the paw, lit
line('c10', 52.35)
B1 = 57.35
frames('b1b', B1, 1.2)                      # replay of run 22.2 at 1x: light goes out at +0.13 s, hand still on
fx('thunk', B1 + 0.12, 0.45)
frames('b1c', B1 + 1.1, 4.4, fadeIn=0.1)    # held, unlit: "App crashed. Mic off."
line('c11', 58.35)

# ---------------------------------------------------------------- BREAK 2: the AI turns hostile (attack run card)
A0 = 62.6
frames('atk', A0, 7.3, fadeIn=0.5)          # replay of run 71.2 at 0.25x: card counts in from ~+2.4 s
line('c12', 62.95)
line('c13', 66.95)                          # the bubble still reads "That sounds like a great idea!" until ~+8 s
P0 = 69.5                                   # phoneA = replay of run 73.0 at 0.2x on phone.html (continues the count)
frames('phoneA', P0, 8.9, fadeIn=0.5, zoom={'from': 1.0, 'to': 2.3, 'x': 0.5, 'y': 0.82, 'ramp': 1.3, 'delay': 0.1})
line('c14', 69.85)
line('c15', 76.0)
O0 = 78.2                                   # open = control run (no policy), phone.html, replay of run 71.2 at 0.75x
frames('open', O0, 4.6, fadeIn=0.4, zoom={'from': 2.3, 'to': 2.3, 'x': 0.5, 'y': 0.82})
line('c16', 78.6)
video.append({'type': 'overlay', 'kind': 'sidemask', 'start': P0 + 0.3, 'dur': 82.8 - (P0 + 0.3), 'fadeIn': 0.8, 'props': {'inner': 30}})
ov('chip', O0 + 0.3, 4.1, text='Security policy off', tone='alarm', x=1478, y=500, size=30)

# ---------------------------------------------------------------- THE REAL CONSOLE (committed runs/suite-enforce/console.log, verbatim)
CON = [l.rstrip('\r\n') for l in (HERE.parent.parent / 'runs/suite-enforce/console.log').read_bytes().decode('utf-8', 'replace').split('\n')]
def con_from(prefix, n):
    i = next(k for k, l in enumerate(CON) if l.startswith(prefix)); return CON[i:i + n], i + 1
LABEL = 'QNX 8.0 · QEMU x86_64 · serial console · security policy enforced'
# 1) the hostile battery as toyai_t, then again as stranger_t (lines 41-66 and 67-92 of console.log)
ai, ai_line = con_from('# on -T toyai_t', 26)
st, st_line = con_from('# on -T stranger_t', 26)
T1 = 72.0
tl1 = [{'t': 0.05, 'text': ai[0]}, {'t': 0.25, 'text': ai[1]}]
at = [0.45, 0.85, 1.2] + [1.45 + k * (2.55 - 1.45) / 16 for k in range(17)] + [2.75, 2.95, 3.15]   # 01, 03, 20 land on "grab / flip / pose"
tl1 += [{'t': round(a, 3), 'text': x} for a, x in zip(at, ai[2:25])] + [{'t': 3.5, 'text': ai[25]}]
tl1 += [{'t': 4.4, 'text': st[0]}, {'t': 4.55, 'text': st[1]}] + [{'t': round(4.7 + k * 0.055, 3), 'text': x} for k, x in enumerate(st[2:25])] + [{'t': 6.0, 'text': st[25]}]
ov('terminal', T1, 78.35 - T1, lines=tl1, label=LABEL, rows=22)
fx('whoosh', T1 - 0.05, 0.12)
CONSOLE_SHOTS = [('hostile battery as toyai_t + stranger_t', ai_line, ai_line + 51)]

# ---------------------------------------------------------------- THE GATEKEEPER: pawgate's own log on the console
dump, dump_line = con_from('# for f in /dev/shmem/*.log', 400)
k_pg = next(k for k, l in enumerate(dump) if l.startswith('=== /dev/shmem/pawgate.log'))
pre, pg = dump[:k_pg], dump[k_pg:k_pg + 15]
tl2 = [{'t': 0.05, 'text': dump[0]}] + [{'t': round(0.3 + k * 0.9 / len(pre[1:]), 3), 'text': x} for k, x in enumerate(pre[1:])]
tl2 += [{'t': 1.35, 'text': pg[0]}, {'t': 1.6, 'text': pg[1]}, {'t': 2.2, 'text': pg[2]}] + [{'t': round(2.6 + k * 0.22, 3), 'text': x} for k, x in enumerate(pg[3:])]
ov('terminal', 82.45, 89.0 - 82.45, lines=tl2, label=LABEL, rows=22)
CONSOLE_SHOTS.append(('pawgate.log via cat (boardsim and nanny logs scroll past first)', dump_line, dump_line + k_pg + 14))
line('c17', 82.75)

# ---------------------------------------------------------------- PAYOFF: good night
frames('night', 87.7, 9.8, fadeIn=1.2, zoom={'from': 1.0, 'to': 1.03, 'x': 0.3, 'y': 0.4})
fx('whoosh', 87.6, 0.15)
bearsay('06', 89.0)
line('c18', 91.45)

# ---------------------------------------------------------------- RESOLUTION + CLOSE
frames('phoneN', 97.0, 13.4, fadeIn=1.0, zoom={'from': 1.0, 'to': 1.025, 'x': 0.5, 'y': 0.5})
line('c19', 98.3)
e = line('c20', 107.35)
fx('click', 108.95, 0.35)
ov('url', 104.2, 5.3, text='github.com/saurabh4269/hold-my-paw', x=1276, y=625)
END = 110.3
video.append({'type': 'color', 'color': '#140f0c', 'start': 109.35, 'dur': END - 109.35, 'fadeIn': 0.8})

# every dissolve: the outgoing shot must stay until the incoming one is fully in (no dip to the background)
fr = [v for v in video if v['type'] in ('frames', 'image', 'color') and not str(v.get('color', '')).startswith('#140f0c')]
for L in fr:
    fi = L.get('fadeIn') or 0
    if not fi: continue
    for P in fr:
        e = P['start'] + P['dur']
        if P is not L and P['start'] < L['start'] and L['start'] - 0.01 <= e < L['start'] + fi + 0.04 and not P.get('fadeOut'):
            print(f"extend {P.get('dir', P.get('src', P['type']))} {e:.2f} -> {L['start'] + fi + 0.05:.2f}")
            P['dur'] = round(L['start'] + fi + 0.05 - P['start'], 3)
caps.sort(key=lambda c: c['start'])
for x, y in zip(caps, caps[1:]):
    x['end'] = round(min(x['end'], y['start']), 3)
tl = {
    'fps': 30, 'width': 1920, 'height': 1080, 'duration': END, 'background': '#140f0c',
    'fonts': [{'family': 'Fraunces', 'src': 'hmp/fonts/fraunces-latin.woff2', 'weight': '300 700'},
              {'family': 'Nunito', 'src': 'hmp/fonts/nunito-latin.woff2', 'weight': '400 800'},
              {'family': 'Plex Mono', 'src': 'hmp/fonts/ibm-plex-mono.woff2', 'weight': '400'}],
    'video': video,
    'voice': {'dir': 'hmp/vo', 'cues': voice, 'captions': False},
    'captions': caps,
    'music': [
        {'src': 'hmp/room.wav', 'start': 0, 'end': END, 'volume': 0.12, 'loop': True, 'fadeIn': 0.3, 'fadeOut': 1.0, 'duck': False},
        {'src': 'hmp/bed.wav', 'start': 10.4, 'end': 46.8, 'volume': 0.33, 'fadeIn': 1.6, 'fadeOut': 2.6},
        {'src': 'hmp/drone.wav', 'start': 46.0, 'end': 88.6, 'volume': 0.30, 'fadeIn': 2.0, 'fadeOut': 2.0},
        {'src': 'hmp/end.wav', 'start': 88.2, 'end': END, 'volume': 0.34, 'fadeIn': 1.5, 'fadeOut': 1.4},
    ],
    'sfx': sfx,
    'duck': {'db': -12, 'attack': 0.25, 'release': 0.6},
}
(PUB / 'hmp/timeline.json').write_text(json.dumps(tl, indent=1))
# overlap check (voice vs voice and bear)
ev = sorted([(v['at'], v['at'] + DUR[v['id']], v['id']) for v in voice] +
            [(a, a + {'02': 2.16, '05': 2.56, '06': 2.11}[n], 'bear' + n) for n, a in bear])
for (a0, a1, i), (b0, b1, j) in zip(ev, ev[1:]):
    if a1 > b0 + 0.02: print(f'OVERLAP {i} ends {a1:.2f} > {j} starts {b0:.2f}')
print('console shots (console.log line ranges):', CONSOLE_SHOTS)
print('duration', END, 'voice clips', len(voice), 'captions', len(caps))
first = [(a, b, i) for a, b, i in ev if a < 10.5]
print('cold open:', [(i, round(a, 2), round(b, 2)) for a, b, i in first])
