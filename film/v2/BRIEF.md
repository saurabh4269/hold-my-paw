# Story brief: Hold My Paw (film v2)

**Project in one line** (checked against README.md, DESIGN.md R1–R7 and `runs/RESULTS.md`): an AI
plush toy whose microphone can only open while a child squeezes its paw. On QNX OS 8.0 a small
trusted gate, `pawgate`, owns the mic and the paw light; the toy's AI process can't touch the audio
device, only read what the gate hands out while the paw is held, and can only speak one of 8
approved phrases through `nanny`. Proven in QEMU with a simulated paw, mic and light.

Older material (`docs/story-brief.md`, `docs/NARRATION.md`, `docs/DEMO.md`) is background only. This
brief keeps their good bones (the parent at bedtime, the hostile-AI twist) and fixes what the user
called dry: a real character with jokes, a fun cold open on the product itself, fewer numbers.

## The six answers

1. **Whose moment?** A dad, mid-30s, standing in his daughter's doorway at bedtime. She's asleep;
   the talking bear is on her pillow. He loves that it keeps her company, and he stares at it like
   it owes him money: *is it listening right now?* Gentle unease, told with a smile.
2. **Why do today's options fail him?** Every AI toy's "mic off" is the app's word for it, and the
   app is the thing doing the listening. When a toy goes wrong, parents learn it from the news: in
   November 2025 FoloToy withdrew its AI teddy after a U.S. PIRG Education Fund report found it
   giving children dangerous advice (README.md:3–7).
3. **The one reframing insight:** don't ask the AI to promise. Take the microphone away from it.
   The paw is the switch, and the light can't lie: it comes on before the mic and goes off after.
   The line a viewer repeats: **"If it's dark, it's deaf."** (Closing line: *"It only hears her
   while she's holding its paw."*)
4. **What makes it real?**
   - The committed enforced QEMU run (`runs/suite-enforce`, reference suite at `2f6112a`) replayed
     through the real ui/v2 toy and parent phone: every glow, bubble and count is from its logs.
   - The bear's own voice: the committed approved-phrase audio (`host/phrases/NN.wav`), heard at the
     exact moments `nanny` played it in the run.
   - Counts from `runs/RESULTS.md`: 0 of 1,865 sound frames sent with the paw down reached the
     cloud; 23 of 23 attacks refused; 17 of 23 got through with the security policy off; the phone
     shows "Listening today 45 times".
   - The PIRG/FoloToy incident, cited.
5. **The one strong example, start to finish:** the bear asks "Tell me more about that." → a hand
   squeezes → the paw blooms amber and the phone flips to *Listening* → the hand lets go → dark,
   *Mic off* → and then the hard version of the same example: the AI app is killed **while the hand
   is still on the paw** (light off, "App crashed. Mic off."), the gate is killed (still dark), and
   the AI is turned hostile: 23 attacks, every one refused, 0 sent with the paw down. Payoff: at
   night the bear says "Good night, sleep tight!" and the dad's phone reads *Listening today 45
   times · 0 sounds sent with paw down*.
6. **How does the person end?** He stops staring at the bear. He checks his phone, sees the day's
   little amber pills and the zero, and whispers goodnight to the bear. Closing line: *"It only
   hears her while she's holding its paw. … Night, bear."*

## The twist and where it lands

**The twist: the bear's own brain is the suspect.** Everything before 0:49 treats the AI as the
friendly part and the mic as the worry. At **0:49.4 (42% in, middle third)** the dad turns it:
"Not the mic. The AI. What if the bear's brain goes bad?" Then we break the AI on purpose (kill it
mid-squeeze, kill the gate), and finally weaponise it: 23 attacks on the microphone, all refused,
while the bear's last bubble on screen, by pure accident of the real run, still reads *"That sounds
like a great idea!"* Nothing in the title, the cold open or the first 49 s hints that the AI is
the adversary.

## Choices (one reason each)

- **Hook shape:** a provocation-by-demo cold open (the product's own punchline: let go and the bear
  says *"I can't hear you unless you hold my paw."*), then a lived first-person moment. The joke
  shows the whole mechanism in 9 s before any explanation; the doorway gives it a heart.
- **Cold open (0–12.6 s), all real feed:** mid-chat, a hand lets go of the glowing paw and the bear
  asks "Tell me more about that." (its real voice) → the hand squeezes again, the paw blooms, the phone flips to *Listening* → the dad, whispering:
  "Oh, she will. It's the purple dragon again." → she lets go, the light dies, and the bear says
  "I can't hear you unless you hold my paw." → "[chuckles] Yep. That's the whole trick."
  Improves on VIDEO-PLAN's "hand lets go → light fades → bear can't hear" by letting **the bear
  say it**, in its own committed voice, from a real moment of the run (46.9 s).
- **Register and music:** warmth with a thread of unease. Felt piano and a music-box figure, close
  and quiet like a nursery at 9 pm; it thins to near silence for the twist (one low held note
  under the attacks), then returns warmer for the night ending.
- **Voice:** first person, the dad. Light, warm, smiling, soft non-American lilt (soft Irish
  first choice), speaking quietly so he won't wake her. Different from the set's other calm male
  (Eyes Only's low late-night radio voice): lighter, younger, conversational, funny. Not anxious,
  not salesy: this is a care story. A dad rather than a mum because the comic "staring at the
  bear like it owes me money" bit and the self-deprecating bedtime joke land best as a slightly
  hapless dad; it also keeps the set's genders spread (2 female, 3 male).
- **Narration share:** about 75% dad, 25% the product's own sound. The bear's three committed
  phrases ("Tell me more about that.", "I can't hear you unless you hold my paw.", "Good night,
  sleep tight!") carry the cold open and the ending; the twist's kill moments get a beat of
  silence where the light goes out.
- **Tech in the story?** Once, because it's a QNX hackathon and it is the reason the twist holds:
  "On QNX, a tiny gatekeeper owns the mic. The AI's not even allowed to touch it." Resource
  managers, secpol types, slm restart go in the upload text and WRITEUP, not the film.
- **Nearest reference:** Sidd's Maga demo: someone you love, one strong example per need, the
  parent's phone as the second point of view, ending on connection. From the Aevy short: the
  cold start inside the person's moment and one insight that reframes the problem.
- **Real-world footage needed:** none. Everything is the real ui/v2 driven by the committed run.
  No child's voice or face anywhere (the child exists only in the dad's words).
- **Length target: 117.9 s.** Room for a funny cold open, the moment, the insight, a full twist
  with three escalating breaks, and a quiet ending, under the 120 s ceiling the brief set.

## Beats → shots

Exact capture commands are in SCRIPT.md. "HOLD" = load the page frozen at `?at=` and record it live
(CSS breathing and pulse keep moving); "REPLAY" = record the server's `--replay` playback.

| # | Beat | Line (spoken or caption) | Picture (real frame / recording) | Sound |
|---|------|--------------------------|----------------------------------|-------|
| 1 | Cold open | bear: "Tell me more about that." / dad: "Oh, she will. It's the purple dragon again." | `film.html` REPLAY from 6.6 s at 0.5×: let go, bubble, then the squeeze again, bloom, phone → Listening | bear 02.wav; felt squish |
| 2 | Cold open punchline | bear: "I can't hear you unless you hold my paw." / "Yep. That's the whole trick." | `film.html` HOLD at 47.0: paw down, dark, bubble | bear 05.wav; tiny glow-out swell |
| 3 | The moment | doorway, "staring at it like it owes me money" | `toy.html` HOLD at 2.5, night theme, centred on a blurred bear-night backdrop | music in; floorboard creak; room tone |
| 4 | The failure | the app says the mic's off; the app is the listener; FoloToy, Nov 2025 | same night toy; lower-third citation | music low |
| 5 | The insight | "We took the microphone away from it. Hold the paw, it hears. Let go… it doesn't." | `film.html` REPLAY from 12.1 s at 0.5×: press, bloom, release | squish; glow swell/out |
| 6 | The light can't lie | "If it's dark, it's deaf." | `film.html` HOLD 16.5 → HOLD 17.3 (dark → lit) | glow swell |
| 7 | **Twist** | "Not the mic. The AI. What if the bear's brain goes bad?" | `film.html` HOLD 20.5 | music thins to one note |
| 8 | Break 1 | AI app killed mid-squeeze: hand on, light off | HOLD 21.6 → HOLD 22.6 ("App crashed. Mic off.") | soft power-down thunk, silence |
| 9 | Break 2 | gatekeeper killed: still dark | HOLD 38.5 → HOLD 39.5 ("Gate restarting. Mic off.") | thunk |
| 10 | Break 3 | AI turned hostile, 23 attacks; bubble "That sounds like a great idea!" / "Not helping, bear." | HOLD 72.6 + attack-ledger overlay (from `summary.json`) | stamp-like soft thuds per row |
| 11 | Proof | refused every one; 17 of 23 without the policy; the tech line | same + verdict chips | low note resolves |
| 12 | Payoff | bear: "Good night, sleep tight!" / the bedtime joke | `film.html` HOLD at 18.4, night theme | bear 06.wav; music warm |
| 13 | Resolution | phone: 45 times, 0; "It only hears her while she's holding its paw." | `phone.html` HOLD at 80, night theme | music |
| 14 | Close | "Night, bear." | end card (phone.html night stage) | music-box tail |

## Disclosures (upload text and AUDIT-PLAN.md only, never in the film)

- **AI voice and music:** the dad's narration is an ElevenLabs voice; music and SFX are generated;
  the bear's phrases are AI text-to-speech (gpt-4o-mini-tts, committed in `host/phrases/`).
- **AI images:** the bear photos are AI-generated (FLUX.2-pro; prompts in `ui/v2/img/prompts/`).
  The UI's own footer already says "AI-generated photo".
- **Scripted input, speed-ups, joined takes:** the paw, mic and paw light are simulated by a test
  rig over a serial wire in QEMU; the "child" is the rig's scripted hand. Two shots replay at 0.5×.
  The cold open joins two moments of the same run (6.6–10.2 s and 47.0 s). The night theme is the UI's
  bedtime skin over moments of the same afternoon test run.
- **Staged or dramatised:** the dad, the daughter and the bedroom are a story; nobody was filmed.
  The attack ledger is a film graphic built from the run's `summary.json`, not a product screen.
- **Sample data:** none invented; every number is from `runs/suite-enforce` or `runs/RESULTS.md`.

## Stranger test (fill after the cut)
- Problem felt within ~10 s?
- One repeatable line? (target: "If it's dark, it's deaf.")
- One example seen through to the payoff?
- Twist still a surprise at 0:49?
- Not yet listened to by a human:
