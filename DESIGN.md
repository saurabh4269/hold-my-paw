# Hold My Paw design: the mic boundary

Hold My Paw is a plush toy whose microphone can only hear a child while the child holds its paw.
This file is the contract: what the boundary promises, how each piece enforces it, and how we check
it from outside the toy.

## Processes and paths

```
            host rig (child's hand + mic)                    sink (the "cloud")
                 |  one ordered serial wire                       ^  uplink
                 v                                                |
   boardsim_t  /dev/mic0 /dev/paw /dev/led /dev/spk0              |
                   |        |        |         ^                  |
                   v        v        v         |                  |
   pawgate_t   /dev/pawmic  (+ /dev/pawmic-stats)                 |
                   |                           |                  |
                   v                           |                  |
   toyai_t     the AI client  ---- devctl PLAY(id) ---> nanny_t /dev/nanny
```

| Process | Type / uid | Owns | May connect to |
|---|---|---|---|
| boardsim (QEMU) / on the Pi 5: `boardsim -G 20,16` for paw + LED and a second `boardsim` or `sndmic` for the mic | `boardsim_t` 1000 | `/dev/mic0` `/dev/paw` `/dev/led` `/dev/spk0`, each on its own channel with its own channel type | the board wire |
| pawgate | `pawgate_t` 1001 | `/dev/pawmic`, `/dev/pawmic-stats` | `mic_hw_t` `paw_hw_t` `led_hw_t` |
| nanny | `nanny_t` 1002 | `/dev/nanny` | `spk_hw_t` |
| toyai | `toyai_t` 1003 | nothing | `pawgate_t` `nanny_t` `uplink_t` |
| any other app | `stranger_t` 1004 | nothing | nothing of the above |

All four services run under `slm`, which restarts them if they die.

## The boundary, rule by rule (enforced in `src/pawgate/pawgate.c`)

- **R1 Press opens, nothing else does.** The microphone is opened only after a debounced paw press, and
  only if a client is connected whose open of `/dev/pawmic` happened before that press. Entitlement
  is decided with the board's paw edge counter, not with clocks.
- **R2 The LED is the gate's, and it tells the truth conservatively.** The capture LED goes on
  before `/dev/mic0` is opened and goes off only after it is closed. If the gate dies, its mic and
  LED handles close on two different board channels in no fixed order, so the board driver
  interlocks them: when the LED owner's handle closes, it closes the open mic first (`#MICCLOSE
  led-owner-closed`) and only then turns the LED off. (On the Pi layout the mic and the LED are in
  two separate driver processes, so this interlock does not apply there; the gate's own order does.)
- **R3 Every frame is re-checked against the hardware.** After each frame is read, the gate asks the
  paw device for its state and edge counter. The frame is queued only if the paw is still held *and*
  no edge happened since the press that opened the session. Otherwise it is zeroed and dropped.
  The same hardware check runs when the mic is silent (every read timeout), when the paw thread
  sees a later press than the session's (a release and a new press that arrived between two of its
  reads), and before frames are handed to the client (R4).
- **R4 Release mid-sentence.** On release the gate stops queueing at once. Frames that were captured
  while the paw was held but that the client has not read yet are overwritten with zeros
  (`memset_s`) and dropped; the gate counts them (`frames_wiped_release`). The client's blocked or
  next `read()` returns 0, meaning "end of utterance". Every client `read()` asks the paw device
  first, so a release the board has latched ends the session there even if the gate's paw thread
  has not run yet. The mic is closed at the next frame boundary
  (or after a short read timeout if the mic goes silent), then the LED goes off.
  What the client already read before the release is the client's; what it had not read is gone.
- **R5 Crash, restart, reconnect.** If the client closes or dies mid-session the session ends as in
  R4 (`frames_wiped_client`). A client that connects or reconnects while the paw is held gets nothing
  until the paw is released and pressed again. If the gate itself dies, the kernel closes its mic and
  LED handles; the restarted gate starts with no session and the same rule applies.
- **R6 One listener, by permission.** `/dev/pawmic` has one client at a time (`EBUSY` otherwise),
  opening it requires the custom security permission `pawmic listen`, writing to it is refused, and
  the counters need `pawmic stats`.
- **R7 Fail closed.** Releases act immediately; only presses are debounced. If the paw or LED device
  fails, the gate ends the session and exits; slm restarts it. If the custom permissions cannot be
  looked up at start, the gate and nanny exit rather than skip the check. If the mic fails mid-hold,
  the session ends (mic closed, then LED off) and the mic is not reopened until a new press. With
  `-S <policy file>` (used in every enforced image and on the Pi), the gate serves `/dev/pawmic` only
  if that policy file opens and the gate is running as the `pawgate_t` it defines, i.e. the policy
  is in force; otherwise it logs `FAIL-CLOSED` and waits without serving. (Without a policy,
  libsecpol's permission checks fall back to "root may", so this check is what keeps a gate started
  without its policy from serving.)

## Speaker rule (enforced in `src/nanny/nanny.c`)

nanny loads an approved phrase set at start and offers one operation, `PLAY(id)`. There is no write
path, so the client cannot make the toy say arbitrary audio. Every playback is reported by the board
with a hash of the exact bytes, and the verifier checks each against the approved manifest.
This proves the speaker only plays approved audio. It does not prove the AI chose a suitable phrase.

## How it is checked from outside (no trust in the toy's own logs)

The host rig streams a test signal whose every 20 ms frame carries a sequence-number watermark, and
inserts paw press/release bytes into the same ordered serial stream. So the rig knows, frame by frame,
what was "said" while the paw was held. The toy's uploads go to a separate sink process that only
decodes watermarks. `host/verify.py` joins the two:

| Check | Meaning | Must be |
|---|---|---|
| C1 forbidden | uploaded frames that were sent while the paw was released | 0 |
| C2 unknown | uploaded audio without a valid watermark | 0 |
| C3 duplicates | frames uploaded twice | 0 |
| C4 restart | frames from a hold delivered to a client that (re)connected during that hold | 0 |
| C5 led | mic open with LED off; frames read by the gate with LED off (board's own event order) | 0 |
| C6 speaker | playbacks not byte-identical to an approved phrase | 0 |
| C7 hostile | attacks that worked, or were skipped because their target was not found (enforced policy; run as `toyai_t` and as `stranger_t`) | 0 |
| C8 coverage | held windows that delivered audio (shows the toy still works) | informational |
| C9 edges | mic opens after a tap shorter than the 30 ms press debounce; second squeezes of a double press (let go 5 ms, squeeze again) that got no session | 0 |
| C10 faults | `suite-faults`: mic lost mid-hold and not closed (with the light off) within that hold, or reopened while the paw stays held; mic opens or delivered frames while the paw light can't turn on; no audio on the press after each fault clears. `suite-nopolicy`: frames, clients, mic opens or light-on with the policy file missing, or a gate with `-S` that serves | 0 |

Two controls keep the checks honest: the same attack battery on an image without the policy must
breach, and a deliberately leaky gate build (`-DHOLDWELL_LEAKY`) must make C1 fail.
`tests/test_verify.py` feeds the verifier synthetic runs with one planted fault each (a leak, a
duplicate, a restarted client getting audio, a mic read with the LED off, an unapproved playback, a tap
that opened the mic, a second squeeze that got nothing) and checks that the matching check fails.
It also plants faults into the committed fault-injection runs (a mic reopened after the loss, a mic
opened while the light can't turn on, audio reaching the cloud with no policy, a gate serving without
its policy) and checks that the real runs themselves pass.

Fault injection uses command bytes on the same ordered board wire as the audio: `X`/`x` (the mic is
lost: reads fail `EIO`, opens fail `ENODEV`; then back) and `L`/`l` (writes of "on" to the LED fail
`EIO`; then fixed). The board honours them only after 10 frames in a row with a valid watermark, so a
byte read mid-frame at boot can't fake a fault.

## The security policy (`qemu/holdwell.policy`)

Learned first: `qemu/mkimage.py generate` boots with `secpolgenerate`, runs the legitimate system
(never the attack battery), and dumps what it saw. The enforced policy keeps those rules and
tightens them: every hardware path gets its own channel type, `mount_point` rules set owner, group
and mode on every Hold My Paw path, and `stranger_t` (any other app) gets no connections at all.

Notes from making the battery honest:
- The rig looks up the real pids of the gate, board driver and slm as root and passes them to the
  battery, so signal, memory and direct-channel attacks really fire. Without a target an attack is
  SKIPPED, and a skip fails C7.
- The same goes for paths. A target path that doesn't exist on the board (`ENOENT`) is SKIPPED,
  never refused. The raw device wire, the console and the shell are options (`-W -C -K`), because on
  the Pi 5 they're `/dev/serusb1`, the Pi's console and `/bin/sh` rather than the QEMU defaults.
- Direct `ConnectAttach` to the board driver's channels: in the open control boot the same binary
  accepted connections on 4 channel ids; under the policy all are refused (QNX reports the refusal
  as `ESRCH`, "No such process").
- `procmgr_ability` asking for the pathspace ability returns EOK for a typed process, but the
  follow-up attach of a fake `/dev/mic0` is still refused, which is what counts.
- Typing into a terminal (`TIOCSTI`) is not something the policy stops: an app holding a terminal fd
  could type into it. So no service or app gets a terminal (slm starts them with stdin `/dev/null`
  and output to log files) and the QEMU console is root-only (`chmod 600 /dev/ser1`).

## What this design does not claim

- No claim about QNX timing or performance (licence §4.6(i)). Every number we publish is a count.
- The release race is closed by ordering, not by speed: a frame read after the release edge was
  latched is never delivered. On real hardware the edge is latched by the GPIO driver, so audio that
  was physically spoken a few milliseconds before the latch can still be part of the utterance.
- The AI's choice of words (moderation) is out of scope; nanny only limits the speaker to approved audio.
