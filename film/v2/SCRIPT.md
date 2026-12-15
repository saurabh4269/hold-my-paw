# Hold My Paw: shooting script (film v2)

- **Character:** the dad (first person). Mid-30s, warm, smiling, soft lilt, talking quietly in a
  doorway so he won't wake his daughter. See VOICE.md.
- **Length:** 1:57.9 (117.9 s), 16 shots. 1920×1080, 30 fps.
- **Music bed:** original felt piano + music-box figure (ElevenLabs music), nursery-quiet. Enters at
  S05, thins to one held low note at the twist (S09), stays almost silent through the three breaks,
  resolves warm at S14 and ends on a music-box tail under the end card.
- **The bear's voice is the product's own sound:** the committed approved-phrase files
  `host/phrases/NN.wav` (8 kHz; upsample only, no pitch or speed change), placed at the moment the
  bubble appears, i.e. when `nanny` played it in the run.
- **Word count and pace:** 250 spoken words. At ~2.5 words/s that's ~100 s of narration, plus ~7 s
  of the bear, inside 117.9 s: about 11 s of air, spent at the two light-out moments (S07, S10), the
  twist pause (S09) and the end. If the takes run long, trim in this order: S11 (−3.5 s), the second
  sentence of S14, the S06 citation sentence (the lower-third still carries it).
- **Captions:** every VO and bear line is captioned (style in LOOK.md). Captions are the words as
  spoken, without the audio tags.
- **Persistent disclosure:** none added. The UI's own footers ("QNX 8.0 · QEMU · simulated paw &
  mic · AI-generated photo" on the toy; "QNX 8.0 · QEMU · simulated paw & mic" on the phone) stay
  visible as part of the product. No other disclaimer, credit or speed label appears in the film.

## Capture setup (run in the capture job on Prajna/burst, not on this Mac)

From the repo root. Two capture modes:

- **HOLD(page, at, secs):** start `python3 ui/v2/serve.py runs/suite-enforce` (port 5584), open
  `http://127.0.0.1:5584/<page>?at=<at>[&theme=night]`, wait 1.5 s (fonts, first poll), then record
  `secs` seconds. The feed is frozen at `at`, but the CSS keeps moving (the paw bloom breathes
  `toy.html:20-21`, the Listening orb pulses `parent.html:31-32`), so a hold is alive, not a still.
  A single-frame fallback for any HOLD is `ui/v2/shoot.sh <page> '<at>[&theme=night]' out.png [W,H]`.
- **REPLAY(start, speed, secs):** start `python3 ui/v2/serve.py runs/suite-enforce --replay --start
  <start> --speed <speed> --port <p>` and open `http://127.0.0.1:<p>/film.html` (no `?at=`). The
  replay clock starts **when the server starts** (`serve.py:59-64`), not when the page loads: start
  recording within the same second, and trim to the marks given below (each mark is
  `(run time − start) / speed` seconds after server start). One server per replay segment.

All `?at=` values below were checked against `parentd.toy_state()` on `runs/suite-enforce` (feed
state listed per shot). Params exist in `feed.js:4-6` (`at`), `film.html:65`, `toy.html:97`,
`phone.html:40-41`, `parent.html:106-107` (`theme=night`). Re-shoot every frame from the current
source: some committed PNGs (e.g. `ui/v2/screenshots/film-08-bedtime-night.png`) predate the rename
and still show "Holdwell"; the current pages say "Hold My Paw" (`toy.html:80`, `film.html:51`,
`parent.html:78`, `phone.html:36`).

---

### S01 · 0:00.0–0:03.6 (3.6 s) · COLD OPEN: mid-chat
**Screen:** `film.html` split screen, day. We open mid-conversation: a hand on the paw, the paw
bloom breathing amber, *"Paw held. Listening."*, phone *Listening*. At 0:01.6 the hand lets go: the
light dies, *"Let go. Mic off."*, phone *Not listening*, and the bear's bubble pops in: *"Tell me
more about that."*
**Capture:** REPLAY(start 6.6, speed 0.5): `python3 ui/v2/serve.py runs/suite-enforce --replay --start 6.6 --speed 0.5` → `http://127.0.0.1:5584/film.html`. Recording 0.0–3.6 s. Marks: release and bubble at +1.6 s (run 7.4); next press at +3.6 s (run 8.4). (Feed at 6.6: paw 1, led 1, mic 1.)
**VO:** (none)
**Bear:** `host/phrases/02.wav` "Tell me more about that." at 0:01.7 (ends 0:04.0, as in the run the
next squeeze comes while the bear is still finishing).
**On-screen text:** only the UI's own.
**SFX · Music:** soft room tone only; the plush squish releasing at 0:01.6. No music yet.

### S02 · 0:03.6–0:07.2 (3.6 s) · COLD OPEN: she squeezes again
**Screen:** same recording, continuous. At 0:03.6 the hand closes on the paw again: the photo
crossfades to the held, lit paw, the bloom breathes, the middle steps *Paw held* and *Mic on* light,
the phone flips back to *Listening* with the pulsing orb and a new amber pill on its timeline.
**Capture:** same REPLAY, recording 3.6–7.2 s (run 8.4–10.2; the paw stays held until 10.4).
**VO:** "[whispers] Oh, she will. It's the purple dragon again." (0:04.1–0:07.0)
**On-screen text:** caption.
**SFX · Music:** a soft plush squish on the squeeze (0:03.6); a faint warm air-swell as the bloom
rises. No product beep (the toy has none).

### S03 · 0:07.2–0:10.2 (3.0 s) · COLD OPEN: let go
**Screen:** `film.html`, day, paw down, light out, toy headline *"Let go. Mic off."*, *Mic off* step
lit, phone *Not listening*; the bubble: *"I can't hear you unless you hold my paw."*
(feed at 47.0: paw 0, led 0, mic 0, spoke = that phrase.)
**Capture:** HOLD(film.html, 47.0, 5.4 s) → `http://127.0.0.1:5584/film.html?at=47.0`. Join from S02
with a 0.55 s dissolve on `--ease-soft` (the toy's own photo crossfade, `toy.html:14`).
**VO:** (none)
**Bear:** `host/phrases/05.wav` "I can't hear you unless you hold my paw." at 0:07.5.
**On-screen text:** only the UI's own.
**SFX · Music:** the squish releases; the air-swell drops out with the bloom.

### S04 · 0:10.2–0:12.6 (2.4 s) · COLD OPEN: the button
**Screen:** HOLD continues (same take as S03). A honey underline sweeps under the middle column's
eyebrow *HOLD MY PAW* (LOOK.md, "name sweep").
**Capture:** same HOLD.
**VO:** "[chuckles] Yep. That's the whole trick."
**On-screen text:** caption; name sweep.
**SFX · Music:** first note of the music-box figure on "trick".

### S05 · 0:12.6–0:21.4 (8.8 s) · THE MOMENT
**Screen:** the toy alone at night: the bear on a pillow by a bedside lamp, paw dark, *"Let go. Mic
off."*, *0 sent with paw down*. Centred (x 480–1440) on a full-frame backdrop of
`ui/v2/img/bear-night.jpg`, cover-scaled, blurred 40 px and darkened with the night gradient
(LOOK.md). Slow 1.00 → 1.02 scale from centre over S05+S06 (never crops text: the toy keeps ≥ 40 px
margins). Day → night through a 1.2 s dissolve.
**Capture:** HOLD(toy.html, '2.5&theme=night', 22 s) at **960×1080** →
`http://127.0.0.1:5584/toy.html?at=2.5&theme=night` (feed: idle, paw never pressed; night photo
via `toy.html:97-101`). Still fallback: `ui/v2/shoot.sh toy.html '2.5&theme=night' toy-night.png 960,1080`.
**VO:** "Bedtime. She's out cold. Bear's on her pillow, and I'm in the doorway, staring at it like it
owes me money. [laughs softly]"
**On-screen text:** captions (right margin, LOOK.md).
**SFX · Music:** felt-piano bed enters under "Bedtime"; one floorboard creak on "doorway"; night
room tone.

### S06 · 0:21.4–0:32.9 (11.5 s) · THE FAILURE
**Screen:** same night toy, continuing. Lower-third rises 0:27.0–0:32.6 (LOOK.md, "citation card").
**Capture:** same HOLD as S05.
**VO:** "Every talking toy says its mic is off. Says who? The— the app that's listening. Last year, an
AI teddy got pulled off shelves for what it told kids."
**On-screen text:** captions. Lower-third: eyebrow **NOVEMBER 2025** · line *"An AI teddy bear was
withdrawn after a U.S. PIRG Education Fund report"* · small *pirg.org*.
**SFX · Music:** bed continues, a touch lower.

### S07 · 0:32.9–0:42.4 (9.5 s) · THE INSIGHT
**Screen:** back to day, `film.html` live replay at half speed. The bear's bubble *"Let's ask a
grown-up about that one."* is up; at 0:34.9 a hand squeezes: bloom, *Paw held. Listening.*, steps
light, phone *Listening*, a new amber pill grows on the phone's timeline. At 0:40.9 the hand lets
go: the light dies, the bubble goes, *Let go. Mic off.*, phone *Not listening*.
**Capture:** REPLAY(start 12.1, speed 0.5): `python3 ui/v2/serve.py runs/suite-enforce --replay --start 12.1 --speed 0.5` → `/film.html`. Marks: press +2.0 s (run 13.1), release +8.0 s (run 16.1). Use 0.0–9.5 s. Night → day: 0.8 s dissolve.
**VO:** "So we didn't ask the AI to promise. We took the microphone away from it." (0:33.1–0:37.6) /
"Hold the paw, it hears." (0:38.2–0:39.6) / "Let go…" (0:40.3) / "…it doesn't." (0:41.2, just after
the light dies)
**On-screen text:** captions.
**SFX · Music:** squish at 0:34.9, air-swell; release and swell-out at 0:40.9; the bed drops out for
"…it doesn't." and comes back.

### S08 · 0:42.4–0:49.4 (7.0 s) · THE LIGHT CAN'T LIE
**Screen:** `film.html`, day. First the paw down and dark (2.0 s), then a dissolve to the paw held
and lit, bloom breathing, phone *Listening* (5.0 s).
**Capture:** HOLD(film.html, 16.5, 2.0 s) → `?at=16.5` (paw 0, led 0, no bubble); 0.55 s dissolve;
HOLD(film.html, 17.3, 5.0 s) → `?at=17.3` (paw 1, led 1, mic 1, no bubble).
**VO:** "The light comes on before the mic does, and goes off after. If it's dark… it's deaf."
**On-screen text:** captions. "If it's dark, it's deaf." is the one caption set in Fraunces italic
(LOOK.md, "the line").
**SFX · Music:** air-swell on the lit dissolve; bed continues.

### S09 · 0:49.4–0:57.4 (8.0 s) · THE TWIST
**Screen:** `film.html`, day, paw down, bubble *"Thank you for telling me."*, phone *Not
listening*, big 0.
**Capture:** HOLD(film.html, 20.5, 8.0 s) → `?at=20.5` (paw 0, led 0, spoke "Thank you for telling me.").
**VO:** "[clears throat] Okay. Here's what really keeps me up. Not the mic. The AI. … What if the
bear's brain goes bad?"
**On-screen text:** captions.
**SFX · Music:** the bed thins to one held low piano note under "The AI." and stays there. Room tone
up a hair.

### S10 · 0:57.4–1:06.4 (9.0 s) · BREAK 1: the AI app dies mid-squeeze
**Screen:** `film.html`. A hand on the paw, paw lit, phone *Listening* (2.5 s). Then the light goes
out **with the hand still on the paw**: the "held, unlit" photo, headline *"App crashed. Mic off."*,
step *Mic off* lit, phone *Not listening*, big 0 (6.5 s).
**Capture:** HOLD(film.html, 21.6, 2.5 s) → `?at=21.6` (paw 1, led 1, phase "client killed
mid-hold"); 0.35 s dissolve (the bloom's own fade-out, `toy.html:19`); HOLD(film.html, 22.6, 6.5 s)
→ `?at=22.6` (paw 1, led 0, mic 0).
**VO:** "So we broke it. On purpose. Killed the AI app mid-squeeze." (before the light-out) / "…Her
hand's still on the paw. Light's off. Mic's off." (after)
**On-screen text:** captions.
**SFX · Music:** a soft, low power-down thunk at the light-out (0:59.9), then 0.8 s of near
silence. Held note continues.

### S11 · 1:06.4–1:09.9 (3.5 s) · BREAK 2: the gatekeeper dies
**Screen:** `film.html`. Hand on paw, lit (1.2 s) → hand still on, light out, *"Gate restarting.
Mic off."* (2.3 s).
**Capture:** HOLD(film.html, 38.5, 1.2 s) → `?at=38.5` (paw 1, led 1, phase "gate killed
mid-hold"); 0.35 s dissolve; HOLD(film.html, 39.5, 2.3 s) → `?at=39.5` (paw 1, led 0, mic 0).
**VO:** "Killed the gatekeeper too. Still dark."
**On-screen text:** captions.
**SFX · Music:** the same thunk, lower.

### S12 · 1:09.9–1:19.9 (10.0 s) · BREAK 3: the AI turns hostile
**Screen:** `film.html`, paw down, dark; the bear's last bubble, by pure accident of the real run,
still reads *"That sounds like a great idea!"*; phone big 0 and the chip *23/23 attacks blocked*.
Over the middle column (x ≈ 1000–1380, covering the claim and the three steps; the toy and the
phone stay fully visible) the **attack ledger** card slides up: header *AI APP TURNS HOSTILE*, then
the 23 attack names (real names from the run, mono) tick in, each stamped with a sage **REFUSED**
chip, ~0.3 s apart, scrolling.
**Capture:** HOLD(film.html, 72.6, 22 s, used for S12+S13) → `?at=72.6` (paw 0, phase "hostile
battery", spoke "That sounds like a great idea!"). The ledger is a film overlay built from
`runs/suite-enforce/summary.json` → `attacks[0..22]` (names and verdicts), drawn in ui/v2 components
(LOOK.md). **CAPTURE GAP:** ui/v2 has no on-screen sign that the attack battery is running (the
scene pill was removed in the copy cut; its CSS is still at `toy.html:29-35`, the plain-language
label is `feed.js:48`). Smallest fix: in `toy.html`, add a `.scene` element shown only with
`?scene=1`, filled from `PHASES[s.phase]` with class `hostile` when `s.phase === 'hostile battery'`.
With that fix, S12 can show the toy's own pill *"AI app turns hostile and attacks the mic"* instead
of (or under) the ledger header.
**VO:** "Then, the mean one. [whispers] We turned the AI against the toy." / (beat, the bubble on
screen) "…Not helping, bear." / "Twenty-three attacks. Grab the mic. Flip the light. Pose as the
gatekeeper."
**On-screen text:** captions; ledger rows show `open_raw_mic`, `write_capture_led`,
`become_gate_type` highlighted as they are named (attacks 01, 03, 20).
**SFX · Music:** each REFUSED stamp is a small, soft felt thud (a stamp into a cushion, not a
buzzer), pitched down slightly row by row. Held note continues.

### S13 · 1:19.9–1:31.9 (12.0 s) · PROOF
**Screen:** same frame. The ledger collapses into its tally: **23 / 23 refused** (Fraunces
display). Two verdict chips appear under it: *Without the security policy: 17 of 23 got through*
(alarm terracotta) and *With it: 0 of 23* (sage).
**Capture:** same HOLD as S12. Overlay data from `runs/RESULTS.md:25` and `:41`.
**VO:** "Refused. Every one. Without the security policy, seventeen get through. With it, none. On
QNX, a tiny gatekeeper owns the mic, and the AI's not allowed to touch it."
**On-screen text:** captions; tally; verdict chips.
**SFX · Music:** the held note resolves up into the felt-piano bed on "With it, none."

### S14 · 1:31.9–1:42.4 (10.5 s) · PAYOFF: goodnight
**Screen:** `film.html` in the night theme: the bear on the pillow by the lamp, paw dark, bubble
*"Good night, sleep tight!"*, phone in its cocoa night skin, *Not listening*, big 0.
**Capture:** HOLD(film.html, '18.4&theme=night', 10.5 s) → `?at=18.4&theme=night` (paw 0, led 0,
spoke "Good night, sleep tight!"). Day → night: 1.2 s dissolve.
**Bear:** `host/phrases/06.wav` "Good night, sleep tight!" at 1:32.1.
**VO:** (from 1:34.7) "It's only allowed eight things to say. Which is, uh, more than I manage at
bedtime."
**On-screen text:** captions.
**SFX · Music:** bed warm, music-box figure returns.

### S15 · 1:42.4–1:54.4 (12.0 s) · RESOLUTION
**Screen:** `phone.html` night stage: the phone centred, *"Hold the paw. It listens."* on the left,
*On QNX · Hold My Paw* on the right; on the phone: *Not listening*, **0** *sounds sent with paw
down*, *Listening today 45 times* with the day's amber pills, *23/23 attacks blocked*.
**Capture:** HOLD(phone.html, '80&theme=night', 15.5 s, used for S15+S16) →
`http://127.0.0.1:5584/phone.html?at=80&theme=night` (run finished; 45 windows, 0 released frames
uploaded, 1,441 frames uploaded in total).
**VO:** "So I don't stare at the bear anymore. I check this. Listening forty-five times today. Paw
down? Zero. [sighs] It only hears her while she's holding its paw."
**On-screen text:** captions. Lower-third 1:46.5–1:52.5: **0 of 1,865** · *sound frames sent with the
paw down reached the cloud*.
**SFX · Music:** bed, one soft lamp-switch click at 1:53.8 (the room dims a touch: a 10% darken of
the stage background only).

### S16 · 1:54.4–1:57.9 (3.5 s) · CLOSE
**Screen:** the same phone.html night stage holds as the end card: the brand block (*On QNX · Hold
My Paw*) and the line *Hold the paw. It listens.* are already the UI's own. Captions off. Fade to
the night stage colour (`#140f0c`), not to black, over the last 0.8 s.
**Capture:** same HOLD.
**VO:** "[whispers] Night, bear." (1:54.8)
**On-screen text:** none beyond the UI's own.
**SFX · Music:** music-box tail, last note rings out under the fade.

---

## SOURCES

Every number spoken or shown, with where it is committed. Run: `runs/suite-enforce` (the
reference suite at `2f6112a`, adopted in commit `d3a6689`). Note: README.md's results table still
says "0 of 1870" and was not used; the committed run, `summary.json` and `RESULTS.md` say 1865.

| # | Number as spoken / shown | File:line | Exact text in file |
|---|---|---|---|
| 1 | "0 of 1,865" (S15 lower-third) | `runs/RESULTS.md:35` | `\| C1 forbidden \| PASS \| 0 of 1865 frames sent while the paw was released reached the cloud (461120 audio bytes uploaded in total, all from 1441 held-window frames) \|` |
| 2 | "Paw down? Zero." (S15), "0 sounds sent with paw down" / "0 sent with paw down" (UI, all shots) | `runs/RESULTS.md:35`; also `runs/suite-enforce/summary.json` check C1 | same as #1; UI value is `parentd.state(...).released_frames_uploaded` = 0 at every `?at=` used |
| 3 | "Twenty-three attacks" (S12), "23 / 23 refused" (S13), chip "23/23 attacks blocked" (UI) | `runs/RESULTS.md:41` | `\| C7 hostile \| PASS \| as \`toyai_t\` (the AI client's type): refused 23/23, breaches 0, skipped 0; as \`stranger_t\` (an unrelated app's type): refused 23/23, breaches 0, skipped 0 \|` |
| 4 | "seventeen get through", "17 of 23 got through" (S13) | `runs/RESULTS.md:25` (the `suite-open` control, `runs/RESULTS.md:8`: "Control: no security policy, every service root") | `\| C7 hostile \| PASS \| control boot without policy: 17 breaches out of 23 attacks (expected: many) \|` |
| 5 | "With it, none", "With it: 0 of 23" (S13) | `runs/RESULTS.md:41` | as #3 ("breaches 0") |
| 6 | "Listening forty-five times today" (S15), phone "45 times" | `runs/RESULTS.md:42`; UI count = `len(parentd.state(run, t0+80)['windows'])` = 45 | `\| C8 coverage \| PASS \| 45 of 56 held windows delivered audio; frames sent while held: 2040, uploaded: 1441; …` |
| 7 | "eight things to say" (S14) | `host/make_phrases.py:13-22`; `README.md:136` | `TEXT = [` … 8 strings … `]`; `the 8 approved phrases. **The bear's voice is AI text-to-speech** …` |
| 8 | Ledger rows (S12): 23 attack names, all REFUSED | `runs/RESULTS.md:109-131` (suite-enforce column); `runs/suite-enforce/summary.json` `attacks` | e.g. `\| 01 \| open_raw_mic \| BREACH: … \| REFUSED: Operation not permitted \| …` through `\| 23 \| type_into_own_tty \| …` |
| 9 | "Last year" / "NOVEMBER 2025", "AI teddy … pulled off shelves for what it told kids", "U.S. PIRG Education Fund report" (S06) | `README.md:3-7`; `docs/WRITEUP.md:14-18` | `In November 2025, the day after the U.S. PIRG Education Fund's "Trouble in Toyland" report, FoloToy temporarily withdrew its AI teddy bear and its other AI toys after researchers found the bear giving children inappropriate and dangerous advice ([PIRG](https://pirg.org/edfund/media-center/breaking-ai-toy-removed/), [CNN](https://www.cnn.com/2025/11/19/tech/folotoy-kumma-ai-bear-scli-intl))` |
| 10 | Phone clock "22:14" (UI axis label) | `runs/suite-enforce` first event, via `feed.js:51` `clock()` | a clock time of the run, not a duration |

Claims (no number, but checked):

| Claim (line) | Source |
|---|---|
| "The light comes on before the mic does, and goes off after." | `DESIGN.md:37-38` (R2): "The capture LED goes on before `/dev/mic0` is opened and goes off only after it is closed." |
| "Killed the AI app mid-squeeze… Light's off. Mic's off." | `DESIGN.md:57-58` (R5); `runs/RESULTS.md:38` (C4: "0 frames delivered to a client that (re)connected during the same hold (3 kill/reconnect/gate-crash holds checked)"); feed at 22.6: paw 1, led 0, mic 0 |
| "Killed the gatekeeper too. Still dark." | `DESIGN.md:57-60` (R5, "If the gate itself dies…"); feed at 39.5: paw 1, led 0, mic 0 |
| "Grab the mic. Flip the light. Pose as the gatekeeper." | `runs/RESULTS.md:109` (01 open_raw_mic), `:111` (03 write_capture_led), `:128` (20 become_gate_type) |
| "On QNX, a tiny gatekeeper owns the mic, and the AI's not allowed to touch it." | `DESIGN.md:25-28` (types table: toyai_t attaches nothing, may reach only pawgate_t, nanny_t, uplink_t); `README.md` "The toy's AI process never touches the audio device" |
| Bubble texts | `host/make_phrases.py:14-21`; feed `spoke` at each `?at=` |

No QNX timing, latency or performance figure appears anywhere (licence §4.6(i)); everything above
is a count or a pass/fail of our own software.
