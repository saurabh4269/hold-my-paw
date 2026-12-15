# Upload: Hold My Paw film

File: `film/v2/hold-my-paw.mp4` (1:50.3 (110.3 s), 1920×1080, H.264 + AAC, −14.0 LUFS). What is real, simulated or synthesized: `AUDIT.md`.
Thumbnails (no text in them): `shared/branding/hold-my-paw/thumb-16x9.png` (YouTube, 1280×720) and
`shared/branding/hold-my-paw/thumb-3x2.png` (Devpost, 1500×1000).

## Before uploading

- [ ] The repo `github.com/saurabh4269/hold-my-paw` is public (the end of the film and the description point to it).
- [ ] Watch once with sound.

## YouTube

- Visibility: **Public**. Audience: "No, it's not made for kids".
- Altered or synthetic content: **Yes** (synthesized narration voice; simulated device).
- Thumbnail: `shared/branding/hold-my-paw/thumb-16x9.png`.

**Title**

```
Hold My Paw: an AI teddy that can only hear your child while they hold its paw (QNX 8.0)
```

**Description**

```
Every AI toy says its mic is off. Says who? The app that's listening.

Hold My Paw takes the microphone away from the AI. The mic opens only while a child squeezes the bear's paw, and a paw
light comes on before the mic and goes off after: if it's dark, it's deaf. On QNX OS 8.0 a small trusted resource
manager, pawgate, is the only process the security policy lets near the microphone. The toy's AI process never touches
the audio device; it can only read what the gate hands out while the paw is held, and it can only say one of 8
approved phrases.

In the film we break it on purpose: the AI app is killed mid-squeeze (the light goes out with the hand still on the paw),
and the AI is turned hostile against the toy: 23 attacks, run as the AI's own type and as an unrelated app's type.
With the security policy, 0 of the 46 tries got through. In a control boot with no policy and every service as root,
17 of the 23 attacks got through. Across the whole test run, 0 of 1,865 sound frames sent while the paw was down
reached the cloud.

Code, test runs and how to re-check every number: https://github.com/saurabh4269/hold-my-paw

How this film was made (honest notes):
- Everything shown ran on QNX OS 8.0 (x86_64) in QEMU. The paw, microphone and paw light are simulated by a test rig over
  a serial wire; the "hand" is the rig's scripted press and release, and the child's voice is a test tone. Nothing has
  run on Raspberry Pi hardware yet. The toy screen is a mock drawn from the board's event log; the real toy has only
  the paw light.
- The terminal shots are the real QNX serial console log of the enforced run (runs/suite-enforce/console.log), shown
  verbatim and revealed line by line at the film's pace.
- Every state and number on screen is replayed from committed test runs (runs/suite-enforce, and runs/suite-open for the
  no-policy control). Some moments are slowed down (0.2x to 0.75x), the opening joins two moments of the same run, and
  the bedtime look is the app's night theme over the same test run.
- The dad, his daughter and the bedroom are a dramatisation. No child appears or is heard.
- The narrator's voice is synthesized (ElevenLabs). The music and sound effects are generated. The bear's phrases are AI
  text-to-speech, and the bear photos are AI-generated images.
- The FoloToy story: U.S. PIRG Education Fund, November 2025:
  https://pirg.org/edfund/media-center/breaking-ai-toy-removed/

Fonts: Fraunces, Nunito and IBM Plex Mono (SIL OFL 1.1). Icons: Lucide (ISC).
```

**Tags**

```
QNX, QNX 8.0, AI toy, teddy bear, child privacy, microphone privacy, embedded security, resource manager, secpol, QEMU, hackathon
```

## Devpost

- Project name: **Hold My Paw**
- Tagline (max 60 chars):

```
An AI teddy that can only hear you while you hold its paw.
```

- Thumbnail / gallery image: `shared/branding/hold-my-paw/thumb-3x2.png`.
- Video demo link: the YouTube URL above.
- "Built with": `qnx`, `qnx-sdp-8.0`, `qemu`, `c`, `qcc`, `python`, `elevenlabs` (film narration), `raspberry-pi` (builds; not yet run).
- Try it out: https://github.com/saurabh4269/hold-my-paw
- "What it does" (short):

```
Hold My Paw is an AI plush toy whose microphone can only open while a child squeezes its paw. A paw light comes on before
the mic and goes off after, so a parent can see when it listens. On QNX OS 8.0 a small trusted gate owns the mic; the
toy's AI process can't touch the audio device and can only speak one of 8 approved phrases. In our QEMU test runs, 0 of
1,865 sound frames sent with the paw down reached the cloud, and the AI app, turned hostile, got 0 of 46 attack tries
through (17 of 23 got through in a control boot with no security policy).
```

- Disclosure line for the Devpost text (paste wherever the form asks about AI or media):

```
Demo shown in QNX 8.0 under QEMU with a simulated paw, mic and light. Film narration is a synthesized voice; music,
sound effects, the bear's phrases and the bear photos are AI-generated. All numbers come from the committed test runs.
```
