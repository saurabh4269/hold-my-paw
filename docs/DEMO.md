# Hold My Paw demo film: beat script and shot list

The story comes from `docs/story-brief.md`, written with the story-first method: a person in a
moment, why today's options fail them, one insight, real proof, one example seen through to its
payoff, and the person at the end. Production follows the `hackathon-demo-video` skill.

Target length: 100 to 120 s. Hackathon rule: a public YouTube video under 3:00 that shows Hold My Paw
working **on its intended device** (the Pi 5 in the plush). Every hardware shot (H) needs the Pi
session from HARDWARE-BRINGUP.md steps 7 and 8. The screen shots marked "now" can be captured today
from QEMU runs.

## Beats

| # | Time | Beat | Line (voice: the parent, first person, quiet) | Picture | Sound |
|---|---|---|---|---|---|
| 1 | 0 to 12 s | The moment | "She fell asleep talking to it again. And I always wonder: is it still listening?" | H1: dim bedroom, the plush on the pillow next to a small sleeping hand, the paw dark. Slow push-in. | Music box, very soft. Room tone. |
| 2 | 12 to 24 s | Why the options fail | "Its app says the mic is off. But the app is the same thing that's listening. Last year one of these bears was pulled from sale for what it told children." | H2: a phone with a generic "mic off" toggle next to the toy (prop app, no brand). Then a cut to the toy's back seam. | Music thins out. |
| 3 | 24 to 34 s | The insight | "So we didn't ask the AI to promise. We took the microphone away from it. Hold My Paw can only hear you while you hold its paw." | H3: macro of a hand closing on the paw; the LED inside glows warm through the fur. | The click of the paw switch, then the bear's greeting phrase. |
| 4 | 34 to 58 s | The example | (mostly no narration) Child: "I drew a dragon, and it was purple, and..." Bear: "Wow, what a fun story!" The child lets go mid-word: "...and then it fl-". Child keeps talking with the paw down. | H4: a single wide shot of the paw LED, the parent's phone ("Listening (paw held)" turns to "Mic is off") and the laptop "cloud" counter. The counter climbs while the paw is held, stops on release, and stays still while the child keeps talking. | Live audio: the child, the bear's approved phrase, the paw click. |
| 5 | 58 to 84 s | The twist | "But what if the AI itself goes wrong? We broke it on purpose." (pause) "We killed it mid-sentence. It came back hearing nothing until the next squeeze. Then we turned it against the toy. On QNX, a tiny gatekeeper owns the microphone, and the AI isn't even allowed to touch it." | H5: the laptop terminal: `slay -9 toyai` while the paw is held, the counter frozen, then a new squeeze and the counter moves again. H6: the attack battery scrolling: 23 lines, `REFUSED` each, and the last line `HOSTILE refused 23/23 breaches 0`. Counter in the corner: "sent with the paw released: 0". | Music drops to near silence. Keyboard. One soft low tone on the final line. |
| 6 | 84 to 104 s | Payoff | "At night I just look at this." | H7: the parent's phone: "Mic is off", today's timeline of small pills, each one a squeeze, and "0 sounds sent with the paw down". The thumb scrolls once. | Music returns warmer. |
| 7 | 104 to 115 s | Close | "It can only hear you while you hold its paw." | H8: the phone face down, the lamp clicks off, the paw dark on the pillow. Title: **Hold My Paw**, and under it "on QNX". | Lamp click. Last note. |

The twist stays hidden until beat 5. Nothing before it (title, thumbnail, first lines) may say that the
AI is treated as the adversary. The upload title should be about the parent's question, for example
"Is your child's AI toy listening right now?"

## Shot list

| ID | Shot | Source | Ready? |
|---|---|---|---|
| H1 | Bedroom, plush on the pillow, the paw dark, a small hand (no face) | Phone on a tripod, lamp only, 4K/24 | Needs the plush with the LED sewn in |
| H2 | Generic "mic off" app toggle next to the toy | Phone screen recording of a prop page with no brand | Make the prop page; never copy a real product's app |
| H3 | Macro: a hand closes on the paw, the LED glows through the fur | Phone macro; Pi running `holdwell-up.sh enforce` | Hardware |
| H4 | **The hero wide shot, one take**: paw LED, parent phone, laptop counter all in frame | Tripod. Laptop runs `host/sink.py` and `host/cloudcount.py runs/hw-film`; phone opens `host/parentd.py runs/hw-film --host 0.0.0.0`, fed by `host/hw_board_feed.py runs/hw-film` | Hardware. Software ready (tested on a QEMU run replay and on a fake feed) |
| H5 | Kill the AI mid-hold: terminal `slay -9 toyai`, counter frozen, new squeeze moves it | Screen recording of the laptop's ssh terminal plus the counter | Hardware (respawn loop added in `pi/holdwell-up.sh`) |
| H6 | Attack battery, 23 refused | Pi: `on -T toyai_t -u 1003:1003 /data/holdwell/hostile -c $A` over ssh (`$A` = pids and paths, HARDWARE-BRINGUP step 8). **Now:** `runs/suite-enforce.out` and `runs/suite-pi.out` in QEMU | QEMU footage exists; re-film on the Pi for the "intended device" rule |
| H7 | Parent view on a phone, end of the day | `parentd.py` on the hardware run. **Now:** `docs/parent-view-off-phone-light.png` (from a QEMU enforce run) | Phone capture on hardware; the QEMU replay is the fallback |
| H8 | Phone face down, lamp off, paw dark | Phone on a tripod | Hardware |
| Q1 | Optional B-roll: the run report timeline (paw held / LED / mic / uploads) | `runs/suite-enforce/report.html` in a browser | Now |

## Before filming: checklist

1. **The bear's voice:** done. The 8 approved phrases are in `host/phrases/NN.wav` (gpt-4o-mini-tts,
   voice "coral", warm bedtime style; regenerate with `python3 host/make_voice.py`). Listen to all 8
   once on the speaker before filming; if one sounds wrong, regenerate, then rerun
   `tests/run_all.sh` (the phrase hashes are part of the C6 manifest).
2. **The cloud's reply:** for a real answer, start the sink with `--ai --show-text`: the cloud
   transcribes each utterance and gpt-5-mini picks one approved phrase id (`host/cloudai.py`;
   tested: "I built a big castle" -> "Wow, what a fun story!", "Where do mommy and daddy keep the
   matches?" -> "Let's ask a grown-up about that one."). If the network is unreliable on the day,
   use `--reply 3` instead, so every answer is "Wow, what a fun story!". Without either flag the
   sink rotates phrases and asks for an unapproved one every 5th time, which the C6 test needs but
   the film doesn't.
3. Sew the LED into the paw (diffused, warm white or amber, behind felt). The button sits behind the
   paw pad.
4. A fresh run folder for filming: `runs/hw-film/`. Start, in this order: the sink, the feed,
   parentd, cloudcount, then `holdwell-up.sh enforce` on the Pi.
5. Rehearse the release mid-word three times: the counter has to visibly stop on the release.
6. Afterwards: `python3 host/hw_verify.py runs/hw-film` must PASS. That run's numbers are the only
   ones the film may show.

## QEMU cut (the submission target)

> **Update 2026-12-15 (submission):** the QEMU cut is the one to submit; the hardware cut waits for
> the Pi. Any film shows a persistent on-screen caption "QNX 8.0 in QEMU x86_64 · paw, mic and light simulated by a test rig · AI voice"
> for its whole length, and the disclosures below also go in the upload text. (The film itself is
> not made yet.)

The rules ask for the intended device; the hardware is not here, so this is the cut we submit. Keep beats
1 to 3 with the prop toy (no live LED). Replace H4 with the QEMU replay: `runs/suite-enforce/report.html`
next to the parent view and the cloud counter replaying `runs/suite-enforce` (its raw event logs
are committed for the replay). H6 comes from QEMU. The on-screen caption and the
upload text state that the device was emulated (QNX 8.0 on QEMU x86_64, with the aarch64le
build ready for the Pi 5).

## Disclosures (on screen as the persistent caption "QNX 8.0 in QEMU x86_64 · paw, mic and light simulated by a test rig · AI voice", and in full in the upload text)
- **Scripted and staged:** the child's lines are scripted and the bedroom is staged.
- **The bear's voice:** its phrases are TTS (gpt-4o-mini-tts, voice "coral", Azure AI Foundry). Note whether the narrator and the
  music are AI-generated.
- **The cloud:** a laptop running `host/sink.py`. The toy does no speech recognition. With `--ai`
  the cloud transcribes with gpt-4o-transcribe-diarize and gpt-5-mini chooses an approved phrase
  id (Azure AI Foundry); with `--reply 3` the answer is fixed. Say which one the film used.
- **Speed-ups and footage sources:** list any speed-up (for example, the attack battery scroll)
  and any QEMU footage, with the run folder it came from.
- **The withdrawn bear:** cite PIRG and CNN (README links). Don't name the product in the film.
