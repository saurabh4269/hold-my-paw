# Story brief: Hold My Paw

Hold My Paw is a plush toy with an AI voice, running on QNX OS 8.0. Its microphone opens only while a child
holds its paw. A small trusted gate (`pawgate`) owns the mic and drives the paw LED. Under the
security policy, the AI process can't reach the mic. It gets audio from the gate only while the paw
is held, and it can only speak by asking `nanny` to play a phrase from an approved set. Checked
against README.md and DESIGN.md (rules R1 to R7). We don't claim anything about what the AI says.

## The six answers

1. **Whose moment?** A parent at bedtime. Their child has fallen asleep holding a talking AI plush,
   and the parent looks at the toy on the pillow and wonders: is it listening right now? The feeling
   is quiet unease. They love that the toy keeps their child company, and they don't trust it.
2. **Why do today's options fail them?** The parent has no way to check. An AI toy's microphone is
   controlled by the same software that talks to the cloud. The "mic off" in its app is that
   software's word for it. When a toy goes wrong, parents learn it from a news report, not from the
   toy. In November 2025 FoloToy withdrew its AI teddy bear after the U.S. PIRG Education Fund
   found it giving children dangerous advice.
3. **The one reframing insight:** don't ask the AI to promise it isn't listening. Take the
   microphone away from it. The paw is the switch, not the software. The line to repeat:
   **"It can only hear you while you hold its paw. Even if the app crashes."**
4. **What makes it real?**
   - The PIRG/FoloToy incident, cited (README sources).
   - A real paw LED on the real Pi 5.
   - A laptop playing "the cloud", whose counter only moves when audio really arrives.
   - The parent view on a real phone, fed by the board driver, not the AI.
   - Real results: 0 frames sent with the paw released ever reached the cloud. The attack battery
     was refused 23 of 23 times with the policy, and 17 of 23 attacks got through without it.
5. **The one strong example, start to finish:**
   1. The child squeezes the paw and tells the bear about a dragon they drew. The paw glows, the
      parent's phone turns to "Listening (paw held)", and the cloud counter climbs.
   2. The bear answers with one of its approved phrases: "Wow, what a fun story!"
   3. The child lets go in the middle of a word. The glow goes out, the phone says "Mic is off",
      and the counter stops. The child keeps chatting to the bear with the paw down, and the counter
      doesn't move.
   4. Then the twist: we break the AI on purpose. We kill it mid-hold, and it comes back with
      nothing until a new squeeze. Then we turn it hostile: 23 attacks on the microphone, all
      refused, and the counter is still zero.
6. **How does the person end?** Night. The parent opens the app: today's listening windows are
   small pills, each one a squeeze, and "0 sounds sent with the paw down". They put the phone face
   down and switch off the light. The paw on the pillow is dark. Closing line: *"It can only hear you
   while you hold its paw."* Then the name: **Hold My Paw**, on QNX.

## Choices

- **Hook shape:** a lived moment in the first person (the parent at the bedroom door). We can't
  open on the number because it's a list of zeros, which mean nothing until the viewer cares. The
  hostile-AI twist lands in the middle third, and nothing before it hints that the AI is the
  adversary.
- **Register and music:** warmth, with a thread of unease. A soft music-box or felt-piano bed that
  thins out to near silence for the twist, then returns warmer for the night ending.
- **Voice:** first person, the parent. Warm, calm, mid-depth, unhurried, close to the mic, like
  someone speaking quietly so as not to wake a child. Not anxious and not salesy, because this is a
  care story. The gender is open; pick the take that sounds most like a real parent at 9 pm.
- **Narration share:** about 40%. The child's voice, the bear's phrases, the click of the
  paw and the counter carry the example beat. Narration only bridges: the opening, the insight line,
  one sentence into the twist, and the close.
- **Tech in the story?** Yes, once, because it is the point of a QNX hackathon. One line over the
  attack battery: "On QNX, a tiny gatekeeper owns the microphone. The AI isn't even allowed to touch
  it." Resource managers, secpol and slm go in the written description, not the film.
- **Nearest reference:** the Maga demo, for the person we care about, one example per need, the
  second point of view (the parent's phone) saved for late, and the ending on connection. From the
  Aevy short, borrow the cold open inside the moment.
- **Real-world footage needed:** a dim bedroom (pillow, bedside lamp), the plush with the LED in
  its paw, a hand squeezing it, the Pi plus the laptop "cloud" counter, and a phone with the parent
  view. For the child, use a family child only with their parent's consent, or an adult's hand and a
  child-like voice actor. Never a stranger's child. No faces needed: hands, the toy, the phone.
- **Length target:** 100 to 120 s. That's under the 3:00 limit with room for the twist, and short
  enough that every beat earns its place.

## Beats to shots
See `docs/DEMO.md` (beat script, shot list, capture checklist, fallbacks).

## Disclosures (on screen as the persistent caption "QNX 8.0 in QEMU x86_64 · paw, mic and light simulated by a test rig · AI voice", and in full in the upload text)

> **Update 2026-12-15 (submission):** the QEMU cut is the one to submit; the hardware cut waits for
> the Pi. Any film shows a persistent on-screen caption "QNX 8.0 in QEMU x86_64 · paw, mic and light simulated by a test rig · AI voice"
> for its whole length, and the disclosures below also go in the upload text. (The film itself is
> not made yet.)

- **AI voice and music:** list these if the narrator, the bear's phrases (TTS) or the music bed
  are AI-generated.
- **Scripted input and joined takes:** the child's lines are scripted, and takes are joined. Any
  sped-up segment (for example, the attack battery scrolling) is listed.
- **Staged scenes:** the bedroom scene is staged. The cloud is a laptop on the same desk running
  `host/sink.py`.
- **QEMU segments:** if any shot comes from a QEMU run rather than the Pi (for example, the
  results table), say which. Counts shown on screen come from named runs (`runs/suite-enforce`,
  `runs/suite-open`, `runs/hw-*`).

## Stranger test (fill in after the cut)
- Problem felt within about 10 s?
- One repeatable line?
- One example seen through to the payoff?
- Twist still a surprise?
- Not yet listened to by a human:
