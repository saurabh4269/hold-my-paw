# Hold My Paw UI v2: design notes

**Style: a premium nursery product.** Hold My Paw is a toy a parent buys to keep a child company, so the
UI should feel like the box it comes in and the app beside the baby monitor: warm linen and oat
colours, soft window light, glass cards with real depth, rounded type. Calm, never alarming. The
security story is told as reassurance ("0 sounds sent with the paw down"), not as a threat dashboard.

**Two surfaces, one feed.** The film is a split screen. Left, the toy: an original bear (FLUX.2-pro,
one image chained into four states: paw down, paw held with the light on, paw held with the light off,
and bedtime) with a breathing amber bloom laid over the photo's own paw light. Right, the parent's
phone. Both read `host/parentd.py`'s feed, so a squeeze lights the paw, flips the phone to
"Listening" and lights the matching cause-and-effect step between them, all in the same beat. The
"paw held, light off" photo exists for the two twist moments (AI app killed, gate killed): a hand is
on the paw and the mic is still shut, which is the whole point, visible in one frame.

**3-second test.** Claim: "It can only hear while a child holds its paw." Verdict: one big line on each
side ("Paw held. Listening." / "Paw down. Mic off." on the toy, "Listening" / "Not listening" on the
phone). Hero number: the phone's **0 sounds sent with the paw down**, set in Fraunces at display size.
Plain reason under it ("Every sound that reached the cloud was spoken while a hand held the paw").
Technical truth in small print under the plain words (independent sink vs the rig's record; `pawgate`
and the security policy; the phone reads the paw light, not the AI app). The 23-of-23 and 9-of-9
chips come from the run's own `summary.json`.

**Craft.** Type: Fraunces (soft optical serif) for the few words that matter, Nunito (rounded sans)
for the rest, both vendored as woff2. Icons: Lucide, vendored and built into one sprite. Motion: 0.5 s
eased crossfades between photo states, a slow breathing paw light, counts that roll rather than jump.
A night theme turns the phone and the toy to bedtime for the story's closing shot.

**Honesty.** Every number is from the feed or the committed run. No durations or timing anywhere.
Disclosure stays on screen: QNX 8.0 · QEMU, paw/mic/light simulated, the bear photo is AI-generated.
No real toy brand or look-alike; the phone frame is generic.

## Copy cut (2026-12-15, after the user's "simpler, fewer words" addendum)

Headline-only toy card ("Paw held. Listening." / "Let go. Mic off." / "App crashed. Mic off."), one
"0 sent with paw down" chip, no footnotes or scene pill, the tagline "Hold the paw. It listens.", the
three steps as icon + 1 to 2 words, and on the phone only the state card, the big 0, the timeline and
"23/23 attacks blocked". One disclosure line per surface. Screenshots in `screenshots/` re-shot after the cut.
