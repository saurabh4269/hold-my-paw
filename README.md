# Hold My Paw: the AI plush toy that can only hear you while you hold its paw

AI toys talk to children through cloud models and keep their microphones live. In November 2025,
the day after the U.S. PIRG Education Fund's "Trouble in Toyland" report, FoloToy temporarily
withdrew its AI teddy bear and its other AI toys after researchers found the bear giving children
inappropriate and dangerous advice ([PIRG](https://pirg.org/edfund/media-center/breaking-ai-toy-removed/),
[CNN](https://www.cnn.com/2025/11/19/tech/folotoy-kumma-ai-bear-scli-intl)). Hold My Paw does not
judge what an AI says. It answers a narrower question parents cannot check today: when is the toy
listening?

> **Submission target:** QNX OS 8.0 on **QEMU x86_64**, built with **qcc** (QNX SDP 8.0). The paw,
> microphone and paw light are **simulated**: a host test rig drives them over a serial wire.
> **Raspberry Pi 5 (aarch64le): also builds**, with a hardware bring-up checklist in
> [`HARDWARE-BRINGUP.md`](HARDWARE-BRINGUP.md). Nothing in this repo has run on the Pi yet. The
> bear's voice is AI text-to-speech.

Hold My Paw makes the answer physical. The microphone opens only while a child squeezes the toy's paw.
A small trusted resource manager on **QNX OS 8.0**, `pawgate`, is the only process the security
policy lets near the microphone. The toy's AI process never touches the audio device; it can only
read what the gate hands out, and the gate hands out audio only while the paw is held.
In our QEMU runs the boundary holds when the child lets go mid-word, when the AI process crashes and
restarts, when it reconnects, and when it turns hostile and attacks the device directly.

## Judges' quickstart

```sh
git clone https://github.com/saurabh4269/hold-my-paw && cd hold-my-paw
```

**A. Re-check the committed runs (Python 3 only, no QNX, no QEMU):**

```sh
python3 host/make_phrases.py                              # setup: the approved-phrase manifest
python3 tests/test_verify.py                              # 1. can the checks fail?
python3 host/verify.py runs/suite-enforce --mode enforce  # 2. re-check the enforced QEMU run from its raw logs
python3 host/parentd.py runs/suite-enforce --replay       # 3. watch it: http://127.0.0.1:5583/toy and /
```

Expected output:

```text
1.  ok   leak is caught by C1  ...  (one line per planted fault)
    14/14 verifier mutation tests passed
2.  PASS  C1 forbidden 0 of 1865 frames sent while the paw was released reached the cloud ...
    PASS  C7 hostile  refused 23/23, breaches 0, skipped 0; refused 23/23, breaches 0, skipped 0
    ...
    OVERALL PASS
3.  the bear's paw glows only while the paw is held; "0 sent with the paw let go" stays 0
```

**B. Boot it in QEMU (QNX SDP 8.0, `qemu-system-x86_64`, Python 3):**

```sh
source ~/qnx800/qnxsdp-env.sh                         # your SDP 8.0 install (or see tools/qnx for Docker)
make                                                  # qcc: x86_64 (QEMU) + aarch64le (Pi 5)
python3 host/make_phrases.py
python3 qemu/mkimage.py enforce                       # QNX image with the security policy
python3 host/rig.py --mode enforce --scenario smoke   # boots QEMU, plays the paw and the mic, verifies
```

Expected output (from a fresh clone; the counts vary a little between runs, the verdicts don't):

```text
PASS  C1 forbidden 0 of 1086 frames sent while the paw was released reached the cloud ...
PASS  C4 restart  0 frames delivered to a client that (re)connected during the same hold (3 kill/reconnect/gate-crash holds checked)
PASS  C5 led      0 times the mic was open with the LED off, 0 frames read with the LED off ...
PASS  C7 hostile  refused 23/23, breaches 0, skipped 0; refused 23/23, breaches 0, skipped 0
...
OVERALL PASS
```

To rebuild and rerun everything (six QEMU runs): `tests/run_all.sh`, ending in `SUITE PASS`. Details are under [Build and run](#build-and-run-qemu).

Where the evidence is:

| What | Where |
|---|---|
| Every check of every run, and every attack | [`runs/RESULTS.md`](runs/RESULTS.md) |
| Each claim in this README mapped to its log, run or commit | [`runs/EVIDENCE.md`](runs/EVIDENCE.md) |
| Raw logs of the enforced run (rig truth, sink, board events, console) | `runs/suite-enforce/` |
| Fault-injection runs | `runs/suite-faults/`, `runs/suite-nopolicy/` |
| A clickable timeline of each run | `runs/suite-*/report.html` |

## What we prove, and how

The proof never trusts the toy's own logs. A host test rig plays the child's hand and the microphone:
it streams a test tone whose every 20 ms frame carries a sequence-number watermark, and puts paw
press/release bytes into the same ordered serial stream, so it knows frame by frame what was "said"
while the paw was held. Everything the toy's AI uploads goes to a separate sink process (the "cloud"),
which only decodes watermarks. A verifier joins the two.

QEMU results (QNX 8.0, x86_64; full scenario; `tests/run_all.sh` at commit `2f6112a`; every run in
[`runs/RESULTS.md`](runs/RESULTS.md)). The parent view, toy mock and screenshots replay this same
enforced run.

| Check | Control: no policy, all root (`suite-open`) | Policy enforced (`suite-enforce`) |
|---|---|---|
| Frames sent while the paw was released that reached the cloud | 0 of 1867 | 0 of 1865 |
| Frames delivered to a client that (re)connected during a hold (kill -9 client, reconnect, kill -9 gate) | 0 (3 holds) | 0 (3 holds) |
| Mic open or mic read while the LED was off | 0 by Hold My Paw (the attack battery caused 2, detected) | 0 |
| Playbacks that were not an approved phrase | 0 by Hold My Paw (the attack battery caused 1, detected) | 0 of 34 |
| Attack battery (23 attacks) | 17 breached: the attacks can work | 0 breached, 23/23 refused, 0 skipped, run as the AI client's type and as an unrelated app's type |

How to read the two columns: with no policy, the gate still follows its rules when nobody attacks it,
so the leak counts are 0 there too. What the control shows is that the 23 attacks *can* work (17
get through) when the policy is off. With the policy on, the same attacks fail.

Both boots hold the paw in 56 windows (each bounce contact counts as one). They include:
- 10 ms switch bounce;
- a release in the middle of a slow upload;
- a kill -9 of the AI client mid-hold;
- a reconnect mid-hold;
- a kill -9 of the gate mid-hold;
- 20 quick press/release cycles;
- 5 double presses (let go for 5 ms, squeeze again: the second squeeze must get its own session);
- 5 taps shorter than the 30 ms press debounce (must open no mic).

45 of the 56 windows deliver audio in each boot. In the enforced run (whose logs are committed) the
other 11 are the 6 bounce contacts and the 5 taps, all shorter than the debounce, so by design they
open no mic.

More runs check the checks, the Pi layout and failures:
- **Mutation control (`suite-leaky`):** a gate deliberately built to ignore paw release is caught.
  1424 frames sent with the paw released reached the cloud, and 106 frames were read with the LED
  off. The verifier prints `MUTATION DETECTED by C1, C5` (C1: audio sent with the paw released
  reached the cloud; C5: the mic was read with the LED off).
- **Pi process layout in QEMU (`suite-pi`):** the same policy-enforced scenario with the Pi 5's
  process layout: a fake `rpi_gpio` driver serving `/dev/gpio/*`, the paw read over GPIO, and the
  board split into two driver processes (paw and LED on GPIO; mic and speaker). All 9 checks pass,
  and the attack battery is refused 23/23 twice, with 0 skipped.
- **Fault injection (`suite-faults`, policy enforced):**
  - *The mic disappears mid-hold:* its reads fail and new opens fail. The gate closes it and turns
    the light off within that hold, and doesn't reopen it when the mic comes back while the paw is
    still held. The next press works (48 frames).
  - *The paw light can't turn on:* the board refuses "on". In 2 presses the gate opened no mic and
    delivered nothing; it exited fail-closed and was restarted. Both presses after the fix work.
- **Policy file missing at boot (`suite-nopolicy`):** the policy push fails, the typed services
  can't start, and 3 paw presses give 0 frames, 0 mic opens and no `/dev/pawmic`. The gate started
  by hand as root with `-S` (require the policy) logs `FAIL-CLOSED` and serves nothing.

The verifier's own checks are tested with planted faults (`python3 tests/test_verify.py`, 14/14):
7 faults planted in a synthetic run and 4 planted in the real fault-injection runs are all caught, and
the clean runs pass.

All results are pass/fail counts. We publish no QNX timing or performance numbers.

QNX features used: resource managers (one channel per device path), custom secpol permission classes
(`pawmic listen|stats`, `nanny play`) checked with `secpol_check_permission()`, per-channel secpol types
via `allow_attach`, `mount_point` ownership rules, `secpol_resmgr_attach()`, `slm` supervision and
restart, `memset_s` wiping of audio buffers, client unblock handling.

## The pieces

| Path | What it is |
|---|---|
| `src/pawgate/` | the trusted mic gate, `/dev/pawmic` (its seven rules, R1 to R7, are in DESIGN.md) |
| `src/boardsim/` | the board driver: `/dev/mic0` `/dev/paw` `/dev/led` `/dev/spk0`. In QEMU it is driven over a serial wire by the rig; on the Pi 5 it is meant to drive real GPIO (`-G 20,16`) and read the USB mic module (not yet run on hardware) |
| `src/toyai/` | the untrusted AI client: forwards audio to the cloud, asks `nanny` (next row) to speak |
| `src/nanny/` | the only process that may drive the speaker; plays approved phrases only |
| `host/phrases/` | the 8 approved phrases. **The bear's voice is AI text-to-speech** (gpt-4o-mini-tts, made once by `host/make_voice.py`); no human voice is recorded or cloned |
| `src/hostile/` | 23-attack battery against the boundary |
| `src/sndmic/` | Pi plan A (a USB audio headset): mic bridge for USB Audio Class via io-snd (must be built on the Pi; here only compile-checked against a stub, `make check-sndmic`) |
| `firmware/pico-mic/` | Pi plan B (if USB audio fails on the Pi): Raspberry Pi Pico + electret mic over USB CDC-ACM, with an independent paw witness. Compiles cleanly (`tools/build-pico`); its watermark is cross-checked against the sink's decoder (`tests/test_pico_watermark.py`); not yet run on a Pico |
| `qemu/` | QNX image buildfile, `slm` (QNX's service supervisor) config, security policy |
| `host/` | test rig, independent sink (the "cloud"; `--ai` makes it transcribe and pick an approved reply via `cloudai.py`), verifiers (QEMU and hardware), HTML report, parent view and toy mock (`parentd.py`), live cloud counter |
| `docs/` | write-up, codelab, parent-view and toy-mock screenshots, and a plan for a demo film (not filmed) |

## What a parent sees

The toy itself has no screen. In the design, a soft LED in the paw glows only while the gate has the
mic open; in QEMU that light is simulated, and the parent view and toy mock show it.
The parent view (`python3 host/parentd.py runs/<run>`, then http://127.0.0.1:5583/) shows one big
state, the promise, and today's listening windows. It reads the paw light, not the AI app: in QEMU
from the board's event stream, on the Pi it is meant to follow the board driver's log over ssh
(`host/hw_board_feed.py`; not yet run on hardware). It counts leaks from the rig's ground truth
(or, on the Pi, from the Pico's paw witness).

<p>
<img src="docs/parent-view-listening-light.png" width="260" alt="Parent view while the paw is held: Listening (paw held), today's windows, 0 sounds sent with the paw down">
<img src="docs/parent-view-off-phone-light.png" width="260" alt="Parent view at the end of a run: Mic is off, today's listening windows, 0 sounds sent with the paw down">
</p>

Both screenshots are real data from the enforced QEMU run. The left one is cut in the middle of a
hold to show the live state.

### The toy mock (QEMU)

In QEMU there is no bear, so `parentd` also draws one at `/toy` from the board's own event log
(paw light, the rig's hand, the phrase nanny played) and the sink's counts. Replay the committed run:

```sh
python3 host/make_phrases.py                            # phrase manifest (Python only, no QNX needed)
python3 host/parentd.py runs/suite-enforce --replay    # replays the committed enforced run in real time
open http://127.0.0.1:5583/toy                          # the parent view stays at /
```

<p>
<img src="docs/toy-qemu-light.png" width="300" alt="Toy mock mid-hold: paw held, paw light on, mic open, bear saying 'Tell me more about that.', 103 audio frames reached the cloud (the enforced run, frozen mid-hold), 0 sent with the paw let go">
</p>

### The bear and the phone, side by side (`ui/v2`)

<img src="ui/v2/screenshots/film-02-listening.png" width="720" alt="Split screen from the enforced QEMU run: left, the bear with a child's hand on its paw, the paw light glowing, 'Paw held. Listening.' and '0 sent with paw down'; right, the parent's phone: Listening, 0 sounds sent with paw down, today's listening windows, 23/23 attacks blocked">

The same feed, drawn as the toy and the parent's phone. Every state comes from the enforced run's logs.
The bear photos are AI-generated (FLUX.2-pro; prompts in `ui/v2/img/prompts/`).

```sh
python3 ui/v2/serve.py runs/suite-enforce --replay   # then open http://127.0.0.1:5584/film.html
```

## Build and run (QEMU)

One command runs everything: a clean build for both targets, the host self-tests and six QEMU
runs (no policy, policy enforced, leaky-gate mutation, Pi process layout, fault injection, policy
file missing). It writes
[`runs/RESULTS.md`](runs/RESULTS.md).

Requires QNX SDP 8.0 (Linux or Windows host), `qemu-system-x86_64` and Python 3. Source the SDP
environment first; every QNX command then runs natively:

```sh
source ~/qnx800/qnxsdp-env.sh   # wherever your SDP 8.0 is installed
tests/run_all.sh                # prints SUITE PASS
```

Step by step:

```sh
make                                       # x86_64 (QEMU) + aarch64le (Raspberry Pi 5) binaries
python3 host/make_phrases.py               # approved phrase set + manifest of hashes
python3 qemu/mkimage.py open               # image without a policy (control)
python3 qemu/mkimage.py enforce            # image with qemu/holdwell.policy
python3 host/rig.py --mode enforce         # boots QEMU, runs the scenario, verifies
open runs/<run>/report.html                # timeline: paw held / LED / mic open / uploads
```

Toolchain: `qcc -Vgcc_ntox86_64` (QEMU) and `qcc -Vgcc_ntoaarch64le` (Pi 5). The scripts call QNX
host tools through [`tools/qnx`](tools/qnx), which runs them natively when the SDP is sourced, or
through a Docker wrapper named by `HOLDWELL_QNX_DOCKER` (how we built on a Mac; then use
`tools/qnx 'make'` in place of `make`).

## Documents

| File | What's in it |
|---|---|
| [`DESIGN.md`](DESIGN.md) | the boundary rule by rule (R1 to R7), the checks C1 to C10, the policy, and what we don't claim |
| [`runs/RESULTS.md`](runs/RESULTS.md) | the latest suite: every check and every attack, per run |
| [`runs/EVIDENCE.md`](runs/EVIDENCE.md) | where each claim's evidence is: logs, runs, commits; the independent gate review |
| [`HARDWARE-BRINGUP.md`](HARDWARE-BRINGUP.md) | Raspberry Pi 5 session: exact commands, expected output, pass/fail per step |
| [`docs/WRITEUP.md`](docs/WRITEUP.md) | Devpost write-up: story, how it works, results, challenges, nearest rivals, non-claims |
| [`docs/CODELAB.md`](docs/CODELAB.md) | tutorial: build a hardware-gated microphone resource manager on QNX 8 and prove it |
| [`research/usb-audio-pi5.md`](research/usb-audio-pi5.md) | does USB audio capture work on QNX 8 on the Pi 5? Sources, the go/no-go test, plan B |

## Hardware (Raspberry Pi 5: also builds, bring-up checklist)

The aarch64le binaries, the Pi security policy (`pi/holdwell-pi.policy`, compiled but not yet
enforced on hardware) and the start script (`pi/holdwell-up.sh`) are in the repo. The `suite-pi` run
checks the Pi's process layout in QEMU, not the Pi itself. The step-by-step session is in
`HARDWARE-BRINGUP.md`. USB Audio Class capture on QNX 8 for the Pi 5 is unverified (one team's
report of an io-snd/xHCI failure; `research/usb-audio-pi5.md`), so plan B is a Pico microphone module
over USB CDC-ACM, which QNX's `devc-serusb` supports.

## Licence and credits

Our code and docs: Apache-2.0 (see [`LICENSE`](LICENSE)).

Third-party material in this repository, each under its own licence:

| What | Where | Source and licence |
|---|---|---|
| Fraunces and Nunito typefaces (latin subset) | `ui/v2/vendor/fonts/` | Google Fonts; SIL Open Font License 1.1 (`OFL-Fraunces.txt`, `OFL-Nunito.txt`) |
| Lucide icons (20 SVGs) | `ui/v2/vendor/icons/` | [lucide.dev](https://lucide.dev); ISC licence (`ui/v2/vendor/icons/LICENSE`) |
| Bear photos | `ui/v2/img/` | AI-generated with FLUX.2-pro on Azure AI Foundry; every prompt is in `ui/v2/img/prompts/`. An original bear, not a real toy or brand |
| The bear's voice (8 phrases) | `host/phrases/` | AI text-to-speech, gpt-4o-mini-tts (voice "coral") via Azure AI Foundry, made by `host/make_voice.py`. No human voice recorded or cloned |

Built with, not included: QNX SDP 8.0 (QNX's licence; no QNX binaries are in this repository),
QEMU, and the Raspberry Pi Pico SDK 1.5.1 (BSD-3-Clause) for the plan-B firmware.
