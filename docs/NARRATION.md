# Hold My Paw film: narration script and shot lists (hardware cut and QEMU fallback cut)

Story and choices: `docs/story-brief.md`. Beat table: `docs/DEMO.md`. This file holds the words to
record and the exact shots, for both cuts.

**Voice:** the parent, first person. Warm, calm, mid-depth, close to the mic, speaking quietly as if
a child were asleep in the room. Pauses are written as (beat), about half a second. Read slowly: the
script is about 170 words, roughly 75 s of speech in a 110 s film, so the gaps carry the toy's
own sounds.

**Rules for both cuts:**
- A persistent on-screen caption, the whole film: "QNX 8.0 in QEMU x86_64 · paw, mic and light simulated by a test rig · AI voice". The full disclosures also go in the upload text.
- No narration of clicks.
- The twist (the AI as the adversary) is not hinted at before beat 5.
- No timing numbers on screen. Counts only.

---

## A. Hardware cut (waits for the Pi; not the submission)

### Narration (record as one take, then trim)

> **[1]** She fell asleep talking to it again. (beat) And I always wonder... is it still listening?
>
> **[2]** Its app says the microphone is off. But the app is the same thing that's listening.
> (beat) Last year, one of these bears was pulled from sale for what it said to children.
>
> **[3]** So we didn't ask the AI to promise. (beat) We took the microphone away from it.
> Hold My Paw can only hear you while you hold its paw.
>
> **[4]** *(no narration: the child, the bear and the counter carry it)*
>
> **[5]** But what if the AI itself goes wrong? (beat) We broke it on purpose.
> We killed it mid-sentence. It came back hearing nothing, until the next squeeze.
> (beat) Then we turned it against the toy. Twenty-three attacks on the microphone.
> (beat) On QNX, a tiny gatekeeper owns the microphone, and the AI isn't even allowed to touch it.
>
> **[6]** At night, I just look at this.
>
> **[7]** It can only hear you while you hold its paw.

**Child's lines (beat 4, live sound):** "I drew a dragon! It was purple, and it had..." (bear: "Wow,
what a fun story!") "...and then it fl—" *(lets go mid-word, keeps chatting)* "...it flew over our
house and..."

### Shots

| Beat | Shot | Camera / screen | Notes |
|---|---|---|---|
| 1 | H1 bedroom: plush on the pillow, small hand resting on it, paw dark | Tripod, lamp light only, slow push-in | No face. |
| 2 | H2 a phone showing a generic "Microphone: Off" toggle beside the toy | Phone screen recording of a prop page | Prop must carry no real brand. |
| 2 | H2b the toy's back seam, a hand turning it over | Macro | Suggests "what's inside?". |
| 3 | H3 a hand closes on the paw, and the LED glows through the fur | Macro, 2 takes | Paw click audible. |
| 4 | H4 hero wide shot, one take: paw LED + phone parent view + laptop `cloudcount.py` | Tripod, everything in focus | Counter climbs while held, stops on release, stays still while the child keeps talking. |
| 5 | H5 laptop terminal: `slay -9 toyai` while the paw is held; counter frozen; new squeeze; counter moves | Screen recording + small camera inset of the paw | Terminal font 20 pt or larger. |
| 5 | H6 attack battery on the Pi over ssh: 23 `REFUSED` lines, last line `HOSTILE refused 23/23 breaches 0` | Screen recording | May be sped up (disclose). Counter in the corner stays at "sent with the paw released: 0". |
| 6 | H7 the phone at the end of the day: "Mic is off", the day's pills, "0 sounds sent with the paw down" | Phone screen recording, thumb scrolls once | From the same hardware run. |
| 7 | H8 the phone face down, the lamp clicks off, the paw dark | Tripod | Title card over the last frame: **Hold My Paw**, "on QNX". |

Recording commands for H4 to H7: `docs/DEMO.md`, "Before filming".

---

## B. QEMU cut (the one to submit)

> **Update 2026-12-15 (submission):** the QEMU cut is the one to submit; the hardware cut waits for
> the Pi. Any film shows a persistent on-screen caption "QNX 8.0 in QEMU x86_64 · paw, mic and light simulated by a test rig · AI voice"
> for its whole length, and the disclosures below also go in the upload text. (The film itself is
> not made yet.)


The rules ask for a video "showing it working on its intended device", so this cut is weaker. It
keeps the same story. It says the device is emulated on screen (the persistent caption) and in the upload text. The
narration is the same except beats 3, 4 and 6, which change so that no claim implies a physical toy
was filmed working.

### Narration changes

> **[3]** So we didn't ask the AI to promise. (beat) We took the microphone away from it.
> Hold My Paw can only hear you while you hold its paw. (beat) Here it is running on QNX, with a test
> rig playing the child's hand and voice.
>
> **[4]** Every bar is a squeeze. (beat) The light comes on, and only then does any sound reach the cloud.
> (beat) Let go, and it stops, even mid-word.
>
> **[6]** And this is what a parent sees at the end of the day.

Beats 1, 2, 5 and 7 are unchanged. In beat 5, say "We killed it mid-sentence, again and again"
instead of the single kill, because the run kills the client, the gate and the connection.

### Shots (all can be captured today)

| Beat | Shot | Source | How |
|---|---|---|---|
| 1 | Bedroom with a plush (any soft toy, no LED) | Phone on a tripod | As in H1, no live hardware. |
| 2 | Prop "Microphone: Off" app | As H2 | |
| 3 | Terminal: `python3 host/rig.py --mode enforce`, QEMU booting, `[rig] battery targets: ...` | Screen recording | Shows QNX 8.0 booting under QEMU. Speed up the wait. |
| 4 | Split screen. Left: `runs/suite-enforce/report.html` (paw held / LED / mic open / uploads rows). Right: `host/cloudcount.py` following the run live | Screen recording during the rig run | Start `cloudcount.py runs/<run>` before the rig. The counter moves only inside the held bars. |
| 4b | Parent view live during the rig run, phone-sized window: "Listening (paw held)" flips to "Mic is off" | `host/parentd.py runs/<run>`, browser at 390 px | Stills: `docs/parent-view-listening-light.png`. |
| 5 | Verifier output scrolling: C4 restart line, then the two attack batteries | `runs/suite-enforce.out` in a terminal (`less -R`), or live at the end of the run | Highlight `refused 23/23, breaches 0, skipped 0`. |
| 5b | (optional, 3 s) the control: the same battery on the open image, `17 breached` | `runs/suite-open.out` | Shows the attacks are real. Narration doesn't need to mention it. |
| 6 | Parent view, end of run: "Mic is off", the run's listening windows, "0 sounds sent with the paw down" | `host/parentd.py runs/suite-enforce`, browser at 390 px | Still: `docs/parent-view-off-phone-light.png`. |
| 7 | Plush on the pillow, lamp off | Phone on a tripod | Title: **Hold My Paw**, "on QNX". |

### Upload text additions for the fallback cut
- "Shown running on QNX OS 8.0 in QEMU (x86_64). A host test rig plays the child's hand and a
  watermarked microphone. The aarch64le build for the Raspberry Pi 5 and the hardware bring-up
  plan are in the repository."
- The bedroom scene is staged, and the toy in it has no electronics.

---

## Recording notes
- Record the narration in a quiet, soft room (a wardrobe full of clothes works), 48 kHz, about
  15 cm from the mic. Three takes of each beat.
- Music: a soft music-box or felt-piano bed, under −24 LUFS while anyone speaks. It drops to near
  silence for beat 5 and returns warmer for beat 6.
- After the cut: run speech-to-text on the final mix and compare it with this script; check frames
  across the whole film; write `AUDIT.md` (real / staged / sped up / AI) per the story-first-demo-film skill.
