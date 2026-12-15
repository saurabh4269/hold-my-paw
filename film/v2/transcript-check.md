# Transcript check: Hold My Paw film

Every narration clip was transcribed back with ElevenLabs speech-to-text (`shared/video/voice/el.py check`) after the final
edit, so this table checks the exact files used in the film (`remotion/public/hmp/vo/`). A clip is flagged below a
0.8 word match; audio tags and fillers are ignored. **0 of 20 flagged.**

- Voice: "Sean – Irish Narrator, Dublin" (ElevenLabs shared library, `dT5SO0OPYGxTs2qJ5Cg2`), model `eleven_v3`,
  stability 0.5, similarity 0.8, style 0, speed 1.0, seed 7, one continuous take (`vo/script.txt`).
- c20 was re-recorded alone (`vo/fix-c20.txt`, seed 11, `--mode lines`): in the take, "Night, bear." was heard as
  "Nightmare". The new line is "Good night, bear."
- Silences only were tightened after the check (`tools/tighten.py`: leading and trailing silence trimmed, internal pauses
  capped at 0.55 s, c01 at 0.35 s; originals in `vo_raw/`), then everything was checked again. The table is that check.
- The two 0.80/0.83 rows are not errors: "Light's off. Mic's off." heard as "Lights off, mics off" (apostrophes), and
  "Seventeen" heard as "17".

ElevenLabs speech-to-text on each clip; match = word-sequence similarity (audio tags and fillers like uh/um ignored), flagged below 0.8.

| | id | match | script | heard |
|---|---|---|---|---|
| ok | c01 | 1.00 | [whispers] Oh, she will. Purple dragon again. | Oh, she will. Purple dragon again. |
| ok | c02 | 1.00 | [chuckles] Yep. That's the whole trick. | [chuckles] Yep. That's the whole trick. |
| ok | c03 | 1.00 | Bedtime. She's out cold. And I'm in the doorway... staring at the bear like it owes me money. [laughs softly] | Bedtime, she's out cold, and I'm in the doorway staring at the bear like it owes me money. [chuckles] |
| ok | c04 | 1.00 | Every talking toy says its mic is off. Says who? The— [coughs] sorry. The app that's listening. | Every talking toy says its mic is off. Says who? The [clears throat] sorry, the app that's listening. |
| ok | c05 | 1.00 | Last year, an AI teddy got pulled off shelves. | Last year, an AI teddy got pulled off shelves. |
| ok | c06 | 1.00 | So we didn't make the AI promise. We took the mic away from it. | So we didn't make the AI promise. We took the mic away from it. |
| ok | c07 | 1.00 | Hold the paw, it hears. Let go... it doesn't. | Hold the paw, it hears. Let go, it doesn't. |
| ok | c08 | 1.00 | The light comes on before the mic, and goes off after. If it's dark... it's deaf. | The light comes on before the mic and goes off after. If it's dark, it's deaf. |
| ok | c09 | 1.00 | [clears throat] Okay. The real worry? Not the mic. The AI. [breathes] What if its brain goes bad? | [clears throat] Okay. The real worry, not the mic, the AI. What if its brain goes bad? |
| ok | c10 | 1.00 | So we broke it. On purpose. Killed the AI app, mid-squeeze. | So we broke it on purpose. Killed the AI app mid-squeeze. |
| ok | c11 | 0.80 | Her hand's still on the paw. Light's off. Mic's off. | Her hand's still on the paw. Lights off, mics off. |
| ok | c12 | 1.00 | Then we turned the AI against the toy. [whispers] The mean way. | Then we turned the AI against the toy, the mean way. |
| ok | c13 | 1.00 | [laughs] Not helping, bear. | [chuckles] Not helping, Bear. |
| ok | c14 | 1.00 | Twenty-three attacks, twice over. Grab the mic. Flip the light. Pose as the gatekeeper. | Twenty-three attacks, twice over. Grab the mic, flip the light, pose as the gatekeeper. |
| ok | c15 | 1.00 | Not one got through. | Not one got through. |
| ok | c16 | 0.83 | Security policy off? Seventeen get through. | Security policy off. 17 get through. |
| ok | c17 | 1.00 | On QNX, a tiny gatekeeper owns the mic. The AI can't even touch it. | On QNX, a tiny gatekeeper owns the mic. The AI can't even touch it. |
| ok | c18 | 1.00 | It's only allowed eight things to say. Which is, uh... more than I manage at bedtime. | It's only allowed eight things to say, which is, uh, more than I manage at bedtime. |
| ok | c19 | 1.00 | So now I don't stare at the bear. I check this. Paw down? Zero. [sighs] It only hears her while she's holding its paw. | So now I don't stare at the bear. I check this. Paw down, zero. It only hears her while she's holding its paw. |
| ok | c20 | 1.00 | [whispers] Good night, bear. | Good night, bear. |

0 flagged of 20.

## Whole-film check (the final mix)

The film's full audio mix (`remotion/out/mix.wav`, the same composition the mp4 was rendered from) transcribed back in one
pass, bear lines included:

> Tell me more about that. Oh, she will. Purple dragon again. I can't hear you unless you hold my paw. [chuckles] Yep,
> that's the whole trick. Bedtime, she's out cold, and I'm in the doorway staring at the bear like it owes me money.
> [chuckles] Every talking toy says its mic is off. Says who? The, [clears throat] sorry, the app that's listening. Last
> year, an AI teddy got pulled off shelves, so we didn't make the AI promise. We took the mic away from it. Hold the paw,
> it hears. Let go, it doesn't. The light comes on before the mic and goes off after. If it's dark, it's deaf. [clears
> throat] Okay, the real worry, not the mic, the AI. What if its brain goes bad? So we broke it on purpose, killed the AI
> app mid-squeeze. Her hand's still on the paw, lights off, mic's off. Then we turned the AI against the toy the mean
> way. [chuckles] Not helping, bear. 23 attacks, twice over. Grab the mic, flip the light, pose as the gatekeeper. Not
> one got through. Security policy off, 17 get through. On QNX, a tiny gatekeeper owns the mic. The AI can't even touch
> it. Good night. Sleep tight. It's only allowed eight things to say, which is, uh, more than I manage at bedtime. So now
> I don't stare at the bear. I check this. Paw down, zero. It only hears her while she's holding its paw. Good night,
> bear. [lip smack]

Every word of the script is heard, in order, over the music and effects. "Tell me more about that.", "I can't hear you
unless you hold my paw." and "Good night, sleep tight!" are the bear's own committed phrases (`host/phrases/02.wav`,
`05.wav`, `06.wav`).
