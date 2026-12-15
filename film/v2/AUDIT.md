# Hold My Paw film: audit

`hold-my-paw.mp4` in this folder. What is real, simulated, staged, slowed or synthesized, where every number comes from,
and the measured facts of the final file. None of this is said inside the film; it goes in the upload text.

## The file (measured on the final mp4)

| | |
|---|---|
| Duration | 1:50.3 (110.3 s) |
| Video | 1920×1080, 30 fps, H.264, yuv420p |
| Audio | AAC 48 kHz, −14.0 LUFS integrated, true peak −1.3 dBFS (LRA 3.4 LU) |
| Rendered on | `burst` (Azure Spot VM, Standard_D16as_v5) via `shared/video/prajna/render.sh -b burst`; Prajna was not used (its login was paused after failed attempts and the IITB VPN was unreliable) |
| Contact sheet | `contact-sheet.jpg`, one frame every 2 s (checked by eye: no "Holdwell", no cut-off text; a luma scan of every frame finds no dissolve dipping toward black, only the two intended cuts into the dark console) |
| QC | `qc_teaser.py`: 0 hard failures; no black, no silence; "frozen" > 2.5 s at 41.8, 58.8 and 66.7 s are the intended held moments under narration (the page's own animation is subtle there) |
| Render cost | 3 burst renders (d16 Spot VM, about 5–6 min each), about ₹0.6–0.7 each |

## The first 10 seconds (cold open)

All picture is the real `ui/v2/film.html` playing back the committed run `runs/suite-enforce`.

| Film time | Picture | Sound |
|---|---|---|
| 0.00 | Mid-chat: a hand on the glowing paw, phone *Listening* (run 7.2 s, replayed at 0.75×) | room tone |
| 0.40 | The hand lets go: light out, *Let go. Mic off.*, phone *Not listening*, bubble *"Tell me more about that."* | fabric release; the bear says "Tell me more about that." (0.42–2.58, its committed phrase `02.wav`) |
| 1.73 | The hand squeezes again: paw lights, *Paw held. Listening.*, phone *Listening* | plush squish + soft glow swell |
| 2.55–5.04 | (held) | dad whispers "Oh, she will. Purple dragon again." |
| 4.15 | dissolve to run 46.55 s (same run, replayed at 0.5×): paw held | |
| 4.65 | The hand lets go: light dies, phone *Not listening*, bubble *"I can't hear you unless you hold my paw."* | glow-out |
| 5.05–7.61 | holds on that moment (`?at=47.0`, page alive) | the bear: "I can't hear you unless you hold my paw." (`05.wav`) |
| 7.45–9.85 | honey underline sweeps under *HOLD MY PAW* | dad: "[chuckles] Yep. That's the whole trick." Last spoken word ends at about **9.85 s** |
| 10.0 | dissolve to night | |

The product (squeeze → light → phone flips → let go → bear can't hear) plays in full inside 10 s, and the button-up line
ends before 10 s. Light on/off marks were measured from the captured frames (mean luma of the paw region), not assumed.

## Every claim, and its source

Reference run: `runs/suite-enforce` (the suite at `2f6112a`, adopted in `d3a6689`). Control run: `runs/suite-open`.

| What the film says or shows | Source (file:line) | Exact text there |
|---|---|---|
| Console `HOSTILE refused 23/23 breaches 0 skipped 0` (twice) and every `ATTACK NN … REFUSED (…)` line | `runs/suite-enforce/console.log:47-98` | verbatim |
| Console `pawgate: security policy /proc/boot/secpol.bin in force (running as pawgate_t)` and pawgate's session lines | `runs/suite-enforce/console.log:118-188` | verbatim |
| Phone big **0** "sounds sent with paw down" (every shot); "Paw down? Zero." | `runs/RESULTS.md:35` | `0 of 1865 frames sent while the paw was released reached the cloud` |
| "Twenty-three attacks, twice over"; card *46 tries*, *0 got through*, both dot rows sage; chip *23/23 attacks blocked*; "Not one got through." | `runs/RESULTS.md:41`; `runs/suite-enforce/summary.json` `attacks` (46 entries, all `REFUSED`) | `as toyai_t (the AI client's type): refused 23/23, breaches 0, skipped 0; as stranger_t (an unrelated app's type): refused 23/23, breaches 0, skipped 0` |
| "Grab the mic. Flip the light. Pose as the gatekeeper." | `runs/RESULTS.md:109, 111, 128` | `01 open_raw_mic`, `03 write_capture_led`, `20 become_gate_type` |
| "Security policy off? Seventeen get through."; card *17 got through*, *As root, no policy*, 17 red dots; chip *6/23 attacks blocked* | `runs/RESULTS.md:8, 25`; `runs/suite-open/summary.json` `attacks` (17 `BREACH`, 6 `REFUSED`) | `suite-open | Control: no security policy, every service root`; `control boot without policy: 17 breaches out of 23 attacks` |
| Phone *Listening today 45 times* (end of run) | `runs/RESULTS.md:42`; UI count = held windows in the run (`host/parentd.py` `state()`) | `45 of 56 held windows delivered audio` (the UI counts the 45 listening windows) |
| "It's only allowed eight things to say" | `host/make_phrases.py:13-22`; `README.md:160` | `TEXT = [` … 8 strings … `]`; `the 8 approved phrases` |
| "The light comes on before the mic, and goes off after." | `DESIGN.md:37-38` (R2) | `The capture LED goes on before /dev/mic0 is opened and goes off only after it is closed.` |
| "Killed the AI app, mid-squeeze. Her hand's still on the paw. Light's off. Mic's off." | `DESIGN.md:57-59` (R5); `runs/RESULTS.md:38` (C4); feed at run 22.6 s: paw 1, led 0, mic 0, toy *App crashed. Mic off.* | `0 frames delivered to a client that (re)connected during the same hold (3 kill/reconnect/gate-crash holds checked)` |
| "On QNX, a tiny gatekeeper owns the mic. The AI can't even touch it." | `README.md:17-20`; `DESIGN.md` types table | `A small trusted resource manager on QNX OS 8.0, pawgate, is the only process the security policy lets near the microphone. The toy's AI process never touches the audio device` |
| "Last year, an AI teddy got pulled off shelves"; lower-third *November 2025 · FoloToy pulled its AI teddy bear after a U.S. PIRG Education Fund report found it giving children dangerous advice · pirg.org* | `README.md:3-7`; `docs/WRITEUP.md`; https://pirg.org/edfund/media-center/breaking-ai-toy-removed/ | `In November 2025 … FoloToy temporarily withdrew its AI teddy bear … after researchers found the bear giving children inappropriate and dangerous advice`. "Last year" is right for a film released in December 2026; "pulled" = "temporarily withdrew". |
| Bear bubbles and the bear's voice | `host/make_phrases.py:14-21`; `host/phrases/02.wav, 05.wav, 06.wav`; feed `spoke` at each moment used | the bubble is the run's own `spoke` field at that moment |
| Phone clock "22:14" / "22:08" | run timestamps via `ui/v2/feed.js` `clock()` | a clock time, not a duration |

No QNX timing, latency or performance figure is shown or spoken anywhere (QNX licence §4.6(i)). Every number is a count
or pass/fail of our own software; the policy-on vs policy-off comparison is our own attack battery against our own
boundary. Replay speeds are never shown.

## The real QNX console (two shots)

- **72.0–78.3 s** and **82.45–89.0 s** show the actual QNX 8.0 serial console of the enforced QEMU run, from the committed
  `runs/suite-enforce/console.log`, as a plain terminal (IBM Plex Mono, OFL) with one small label: *QNX 8.0 · QEMU x86_64 ·
  serial console · security policy enforced*.
  - Shot 1 = console.log lines 47–98: the rig's command `# on -T toyai_t -u 1003:1003 /proc/boot/hostile …`, `HOSTILE start …`,
    `ATTACK 01 open_raw_mic REFUSED (Operation not permitted)` … `ATTACK 23 …`, `HOSTILE refused 23/23 breaches 0 skipped 0`,
    then the same battery as `stranger_t`, ending again `HOSTILE refused 23/23 breaches 0 skipped 0`.
  - Shot 2 = console.log lines 118–188: `# for f in /dev/shmem/*.log; do …; cat $f; …` (the boardsim and nanny logs scroll past,
    including `nanny: refused phrase id 42 (not in the approved set)`), then `/dev/shmem/pawgate.log`:
    `pawgate: security policy /proc/boot/secpol.bin in force (running as pawgate_t)`, `pawgate: up: serving /dev/pawmic …`,
    and its sessions (`session 1 end (paw released): delivered 18 frames, zeroed 0 undelivered` …).
- Every character is verbatim from the file (no line edited, added or reordered; shot 2 stops 15 lines into pawgate.log).
  Only the pace is the film's: the log has no timestamps, so lines are revealed at the film's speed (ATTACK 01, 03 and 20
  are timed to land on "grab the mic / flip the light / pose as the gatekeeper"). It is a replay of the committed log, not
  a screen recording of QEMU.
- `pawgate: up: …` includes the gate's configured `debounce 30 ms`: a configuration constant of our own software, not a
  QNX timing or performance measurement.
- The boot banner in the same log still says "Holdwell qemu-enforce boot" (the run predates the rename); it is not in
  either shot.

## Real

- **Every product frame** is the current `ui/v2` (`film.html`, `toy.html`, `phone.html` with `parent.html` inside), served by
  `ui/v2/serve.py` from the committed run and captured headlessly frame by frame (`tools/capture-all.sh`, Playwright on a
  virtual clock). No committed screenshot was used, so no frame shows the old name "Holdwell" (checked on the contact sheet).
- **The bear's voice** is the committed approved-phrase audio, given a small-speaker EQ, placed where its bubble appears.
- **The attack-run card** (commit `9ce4aa5`) shows the run's own per-attack verdicts from `summary.json`. The console has
  no per-attack times, so the card reveals the verdicts evenly across the phase (that pacing is display only, as the
  card's code says).
- **The breaks** (AI app killed mid-hold, the attack battery) are phases of the real scripted scenario in QEMU.

## Simulated

- The **paw, microphone and paw light are simulated** by a host test rig over a serial wire into QNX 8.0 in QEMU (x86_64).
  The "hand" is the rig's scripted press and release; the "child talking" is a watermarked test tone. Nothing ran on a
  Raspberry Pi or a physical toy. The toy surface is a mock drawn from the board's event log; the real toy has no screen.
- "Today" on the phone is the ~80 s scripted test scenario, not a day of use.

## Staged, joined, slowed

- The dad, his daughter, the purple dragon and the bedtime scene are a dramatisation. No child is shown or heard.
- The night look is the UI's own `?theme=night` over moments of the same afternoon test run.
- Replays: the cold open at 0.75× and 0.5×; the attack run at 0.25× (toy) and 0.2× (phone); the control run at 0.75×.
  Everything else is a frozen `?at=` moment recorded live (the page's own animation keeps moving).
- Joins: the cold open joins run 7.2–10.4 s and 46.55–47.0 s; later shots are separate moments of the same run, joined with
  dissolves. "Not helping, bear." plays on a real coincidence: the bubble *"That sounds like a great idea!"* (played at run
  69.2 s) is still up when the attack battery starts.
- The "Security policy off" chip on the control-run shot, the captions, the lower-third and the honey underline are film graphics drawn in
  `ui/v2`'s style; the side fades on the zoomed phone shots hide the page's edge text.
- The control-run shot is `phone.html` against `runs/suite-open`. Its numbers come from the committed `summary.json`; its
  phase timing comes from that run's `truth.jsonl`/`board.jsonl`, committed with it (`python3 host/verify.py
  runs/suite-open --mode open` re-checks the run from them). The zoom shows only the attack card and the attack chip.

## Synthesized

- Narration: ElevenLabs `eleven_v3`, shared-library voice "Sean – Irish Narrator, Dublin". Silences were shortened in
  editing; words were not changed.
- Music, room tone and sound effects: generated with ElevenLabs (music and sound-effects APIs), original to this film.
- The bear's phrases: AI text-to-speech (gpt-4o-mini-tts, `host/make_voice.py`). The bear photos: AI-generated
  (FLUX.2-pro); the toy's footer says so on screen.

## UI changes made for the film (not committed)

- `ui/v2/serve.py` `results()`: also parses the control run's C7 line (`without policy: N breaches out of M attacks`).
  Before, the phone's chip on `runs/suite-open` kept its default HTML text *23/23 attacks blocked*, which is false for the
  control run; it now reads *6/23 attacks blocked*. The enforced run is unchanged.

## On-screen text that stays (part of the UI)

- Toy: "QNX 8.0 · QEMU · simulated paw & mic · AI-generated photo". Phone: "QNX 8.0 · QEMU · simulated paw & mic".

## Stranger test (after the cut)

- Problem felt within ~10 s? The cold open shows the mechanism; the problem lands at 19–30 s ("says who?", FoloToy).
- One repeatable line? "If it's dark, it's deaf." (41.7 s, set as the UI's claim).
- One example end to end? Squeeze → light → phone → let go → dark, then broken twice (AI app killed mid-squeeze; AI turned hostile, with the no-policy control), then bedtime.
- Twist still a surprise? Nothing before 45 s suggests the AI is the threat.
- Not listened to by a human: the whole mix. It was checked by transcription and loudness only.

## Rebuilding

The captured frames were deleted after the render to save disk (coordinator request). To rebuild: `tools/capture-all.sh`
(about 10 minutes, headless; also run the `phoneA` line), `python3 tools/build_timeline.py`, link or install
`remotion/node_modules`, then `shared/video/prajna/render.sh -b burst -c 16 -p projects/paw-mic/film/v2/remotion HoldMyPaw
projects/paw-mic/film/v2/hold-my-paw.mp4 -- --timeout=120000`. Voice, music and SFX are cached and kept in
`remotion/public/hmp/`.
