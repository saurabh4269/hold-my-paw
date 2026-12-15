# Hold My Paw: the voice (v2)

## The character: the dad

Mid-30s. A gentle, slightly hapless dad standing in his daughter's doorway at bedtime, talking to
you the way he'd talk to a friend in the hallway: quietly, so he won't wake her, with a smile you can
hear. He's funny about himself ("staring at it like it owes me money", "more than I manage at
bedtime"), never about the danger. When the story turns (the twist), he doesn't get dramatic; he
gets a bit quieter and more deliberate, and the jokes get drier ("Not helping, bear."). He ends
tender: "Night, bear."

Why this voice: Hold My Paw is a care story. The other four films in the set have big personalities
(a game-show host, an arcade announcer, a deadpan inspector, a late-night radio narrator); this one
is the one that feels like a real person at home. A dad (not a mum) because the self-deprecating
comedy lands best that way and it keeps the set's voices spread.

## Requirements

| | |
|---|---|
| Gender | male |
| Age | 30–40 sounding |
| Accent | soft Irish (first choice). Acceptable: soft Scottish, gentle Northern English, warm Indian English. Not American (keeps it apart from the set's US host and announcer) and not RP-British (that's Permission Slip's inspector). |
| Pitch / weight | light-to-mid; **not** a deep, low, "trailer" voice (Eyes Only owns the calm low male) |
| Energy | 3/10 volume, 7/10 warmth. Close-mic, intimate, a smile in it. Breathy on whispers, never sleepy |
| Pace | unhurried but not slow: ~2.4–2.6 words/s; real pauses at "…" and at the two light-outs |
| Texture we want | small natural laughs, one self-correction ("The— the app"), one "uh", audible breath before the twist |
| Must avoid | announcer cadence, upspeak on every line, "podcast ad" brightness, fake whisper on lines not tagged |

## ElevenLabs v3 settings (starting point)

- Model `eleven_v3`. Stability: **Natural** (fall back to Creative only if takes sound flat; Robust
  ignores the tags too much).
- Generate line by line (one shot's VO per request) so each take can be retimed to its shot; keep
  the previous line's text as context if the API call supports it, so the tone carries over.
- Speed 0.95–1.0. No pitch shift.
- Tags used, sparingly (7 in the whole film): `[whispers]` (S02, S12, S16), `[chuckles]` (S04),
  `[laughs softly]` (S05), `[clears throat]` (S09), `[sighs]` (S15). Ellipses and dashes do the rest;
  no SSML.
- Check each take by transcribing it back (the plan's rule): the words must match SCRIPT.md minus
  tags; reject takes that speak a tag aloud.
- Mix: the dad is the only human voice. Light room reverb (small bedroom), −16 to −18 LUFS dialogue
  under a −14 LUFS master. The bear's committed 8 kHz phrases sit slightly further back, with a hint
  of small-speaker EQ, so the two never sound like the same "voice".

## Three test lines (audition every candidate with these)

1. `[whispers] Oh, she will. It's the purple dragon again.` (intimacy, smile in a whisper)
2. `Bedtime. She's out cold. Bear's on her pillow, and I'm in the doorway, staring at it like it owes me money. [laughs softly]` (comic timing, the laugh must sound real)
3. `[clears throat] Okay. Here's what really keeps me up. Not the mic. The AI. … What if the bear's brain goes bad?` (the turn: quieter, deliberate, no melodrama)

## Candidates

`shared/video/voice/samples/` did not exist when this was written (checked at the end of the
session: `shared/video/voice/` is empty). So no candidate voices are named yet: pick 2–3 from the
samples against the requirements and the three test lines above once that folder is built, and
record the chosen voice ID and settings here.

## Chosen (production, 2026-12-15)

**Sean – Irish Narrator, Dublin** (ElevenLabs shared library, `dT5SO0OPYGxTs2qJ5Cg2`, added to the account), `eleven_v3`,
stability 0.5, similarity 0.8, style 0, speed 1.0, seed 7, one continuous take. Auditioned against Jeremy, Alan and
Fionn (all Irish, male) on the three test lines (`audition/`, samples in `shared/video/voice/samples/hmp-audition-*.mp3`):
all four transcribed back cleanly; Sean was picked for the most natural conversational pace (2.3 words/s against 1.9–2.0),
which the 10-second cold open needs, and because his tags (whisper, chuckle, cough) were performed rather than read.
Chosen by transcript, pace and labels; no human has listened to the comparison.
