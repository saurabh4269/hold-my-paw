# Hold My Paw film v2: audit plan

What is real, simulated, staged, slowed or AI-made in the film, and where every number comes from.
None of this appears in the film; it goes into `film/AUDIT.md` after the cut, the YouTube/Devpost
upload text and the WRITEUP. Numbers: see SCRIPT.md → SOURCES (every row must be re-checked against
the committed files right before the render).

## Real

- **Every product frame** is the real `ui/v2` (`film.html`, `toy.html`, `phone.html` with
  `parent.html` inside) served by `ui/v2/serve.py` from the committed enforced QEMU run
  `runs/suite-enforce` (QNX OS 8.0, x86_64, under QEMU; the reference suite at `2f6112a`, adopted in
  `d3a6689`). Glow, headlines, bubbles, the phone's state, its timeline pills, "45 times", the 0 and
  "23/23 attacks blocked" all come from that run's logs (`board.jsonl`, `truth.jsonl`, `sink.jsonl`,
  `summary.json`) through `host/parentd.py`. The `?at=` moments used are listed per shot in
  SCRIPT.md and were checked against `parentd.toy_state()`.
- **The bear's voice** in S01, S03 and S14 is the committed approved-phrase audio
  (`host/phrases/02.wav`, `05.wav`, `06.wav`), placed where `nanny` played it in the run.
- **The three breaks** (AI app killed mid-hold, gate killed mid-hold, the 23-attack battery) are
  phases of the real scripted scenario, run by the test rig in QEMU; slm restarted the killed
  services.
- **The attack names and verdicts** in the ledger overlay are the run's own (`summary.json`
  `attacks`, `runs/RESULTS.md:107-131`).
- **The control comparison** (17 of 23 got through) is the `suite-open` run: no security policy and
  every service as root (`runs/RESULTS.md:8, 25`).

## Simulated

- The **paw, microphone and paw light are simulated**: a host test rig drives them over a serial
  wire into QEMU. The "hand" is the rig's scripted press/release; the "child talking" is a
  watermarked test tone. Nothing ran on a Raspberry Pi or a physical toy.
- The toy surface is a mock drawn from the board's event log; the real toy design has no screen,
  only the paw light.
- "Today" on the phone is the ~80 s scripted test scenario, not a day of use.

## Staged / dramatised

- The dad, his daughter, the purple dragon, the bedroom and the doorway are a story. No child was
  recorded or filmed; no child's voice is used.
- The night look is the UI's own bedtime theme (`?theme=night`) applied to moments of the same test
  run (S05–S06 at 2.5 s, S14 at 18.4 s, S15–S16 at the end).
- The attack ledger, verdict chips, lower-thirds and captions are film graphics drawn in the UI's
  style from committed data; they are not screens of the product. (The product has no live attack
  display: CAPTURE GAP in SCRIPT.md S12.)
- The "Not helping, bear." joke plays on a real coincidence: the bear's last bubble before the
  attack battery ("That sounds like a great idea!", played at 69.2 s) is still on screen during it.

## Speed-ups, slow-downs, joins

- S01–S02 and S07 are replays at **0.5× speed** (`--speed 0.5`); the bear audio inside them is at
  normal speed.
- The cold open **joins two moments** of the same run: 6.6–10.2 s (S01–S02) and 47.0 s (S03–S04).
- Other shots are frozen moments (`?at=`) recorded live so the UI's CSS animation keeps moving,
  joined with dissolves.

## AI-made

- The **narrator** (the dad) is an ElevenLabs `eleven_v3` voice.
- **Music and sound effects** are generated (ElevenLabs music / sound effects). The squish, glow
  swell, thunks, stamps, floorboard and lamp click are film sound design, not sounds the toy makes.
- The **bear's phrases** are AI text-to-speech (gpt-4o-mini-tts, made once by `host/make_voice.py`;
  `README.md:136`). No human voice is recorded or cloned.
- The **bear photos** are AI-generated (FLUX.2-pro; prompts in `ui/v2/img/prompts/`). The toy's own
  footer says "AI-generated photo", and that footer stays visible.

## On-screen text that stays (part of the UI, not added by the film)

- Toy: "QNX 8.0 · QEMU · simulated paw & mic · AI-generated photo" (`toy.html:90`).
- Phone: "QNX 8.0 · QEMU · simulated paw & mic" (`parent.html:100`, `phone.html:37`).

## Licence (QNX §4.6(i))

No QNX timing, latency or performance figure, and no QNX-vs-Linux comparison, appears or is
spoken. Every number is a count or pass/fail of our own software. The policy-on vs policy-off
comparison is our own attack battery against our own boundary, as published in the README and
`runs/RESULTS.md`. The replay speed (0.5×) is a playback choice and is never shown.

## External fact

- FoloToy / PIRG (S06): `README.md:3-7`, `docs/WRITEUP.md:14-18`; originals
  https://pirg.org/edfund/media-center/breaking-ai-toy-removed/ and
  https://www.cnn.com/2025/11/19/tech/folotoy-kumma-ai-bear-scli-intl. Spoken as "Last year, an AI
  teddy got pulled off shelves for what it told kids": "last year" is correct for a film released
  in December 2026; "pulled off shelves" = "temporarily withdrew". Re-read the PIRG page before the
  upload to confirm the wording still holds.

## Known inconsistencies to fix outside the film (not ours to edit here)

- `README.md`'s results table says "0 of 1870"; the committed run, `summary.json` and
  `runs/RESULTS.md:35` say 0 of **1865**. The film uses 1,865.
- Some committed `ui/v2/screenshots/*.png` still show the old name "Holdwell"; re-shoot before any
  use (LOOK.md, "Wordmark check").
- `runs/leaky1` (a leaky-gate run whose phone would show a red, non-zero leak count) is not
  committed, so the film does not show what failure looks like on the parent's phone. If the team
  wants that shot, commit a leaky run with its `truth.jsonl` first.

## Draft disclosure for the upload text

> Shown on QNX OS 8.0 in QEMU (x86_64): the toy's paw, microphone and paw light are simulated by a
> test rig, and every state and count on screen is replayed from a committed test run
> (`runs/suite-enforce`). Some replays are slowed to half speed, and two moments of the run are
> joined in the opening. The family and the bedtime scene are a dramatisation. The narrator's
> voice, the music and the sound effects are AI-generated; the bear's phrases are AI
> text-to-speech; the bear photos are AI-generated images. Nothing has run on Raspberry Pi
> hardware yet.

## Before the render: checks

- [ ] Every SOURCES row re-grepped in the committed files.
- [ ] Every `?at=` state re-checked against `parentd.toy_state()` (the run must not have been replaced).
- [ ] All frames re-shot from current source (no "Holdwell" anywhere; grep OCR of the contact sheet).
- [ ] Each VO take transcribed back and matched to SCRIPT.md.
- [ ] Stranger test (BRIEF.md) filled in after the cut; say plainly which parts no human has listened to.
