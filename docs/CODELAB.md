# Codelab: a microphone that only a button can open, on QNX OS 8.0

In this codelab you build a trusted **resource manager** that owns a microphone and hands audio to
an untrusted app only while a physical button is held. Then you lock it down with QNX's **security
policy (secpol)**, so that the untrusted app can't get around it. Finally you prove the boundary
from the outside, without trusting anything the device says about itself.

The example is Hold My Paw, a plush toy with an AI voice whose mic opens only while a child squeezes
its paw. Everything runs in QEMU. No hardware is needed.

> **What is real and what is simulated.** QNX OS 8.0, the resource managers, the security policy
> and the attacks all run for real in QEMU (x86_64). The paw switch, the microphone and the paw
> light are simulated: a host test rig sends paw presses and a watermarked test tone over a serial
> wire, and reads the light back from the board driver's event lines. The Raspberry Pi 5 version
> builds from the same sources but has not run on hardware yet.

**You will learn to:**
- serve a device path with a resource manager (`secpol_resmgr_attach`, a custom OCB, blocking
  reads you reply to later);
- make a hardware event, not a software call, the only thing that grants access;
- wipe audio that must not be delivered, and handle a client that dies while it's blocked;
- define your own secpol permission class and check it in the server;
- learn a policy with `secpolgenerate`, then tighten it until an attack battery gets nothing;
- test a security boundary with an independent witness, a mutation control and skips that count
  as failures.

**You need:**
- the QNX SDP 8.0 host tools, sourced with `source <sdp>/qnxsdp-env.sh` (or a Docker wrapper; see `tools/qnx`);
- `qemu-system-x86_64`;
- Python 3;
- this repository.

Time: about an hour reading, plus a few short QEMU runs.

---

## Step 1: decide who may touch what, before writing code

Draw the boundary first. Every later step enforces one line of this table.

| Path | What it is | Only this process may use it |
|---|---|---|
| `/dev/mic0`, `/dev/paw`, `/dev/led` | raw microphone, paw switch, capture LED | the gate (`pawgate`) |
| `/dev/pawmic` | gated audio, one client at a time | the AI client (`toyai`), with permission `pawmic listen` |
| `/dev/spk0` | the speaker | `nanny`, which plays approved phrases only |
| `/dev/nanny` | "please say phrase N" | the AI client, with permission `nanny play` |
| `/dev/pawmic-stats` | the gate's counters | the parent/operator tool (`parent_t`), with permission `pawmic stats` |

The AI client is treated as hostile from the start. It never opens hardware. It gets audio only from
`/dev/pawmic`, and it can only speak by asking `nanny`.

> Try it: `make && python3 host/make_phrases.py && python3 qemu/mkimage.py open`
> then `python3 host/rig.py --mode open --scenario smoke`. The rig boots QEMU, plays the child's
> hand and the microphone, and prints the verifier's checks.

## Step 2: serve `/dev/pawmic` with a resource manager

The gate is an ordinary QNX resource manager. Two things matter here:

- **A custom OCB (open control block).** It remembers, per client, which paw press the client is
  entitled to and whether a read is waiting.
- **`secpol_resmgr_attach()` instead of `resmgr_attach()`.** The policy then decides which type the
  channel gets and who may attach the path (`allow_attach` in Step 8).

```c
struct gocb;
#define IOFUNC_OCB_T struct gocb          /* before <sys/iofunc.h>: our OCB replaces the default */
#include <sys/iofunc.h>
#include <sys/dispatch.h>
#include <secpol/secpol.h>

struct gocb {
    iofunc_ocb_t hdr;                     /* must be first */
    uint32_t min_edges;                   /* first paw edge this client may hear */
    int      pend_rcvid;                  /* a read we have not replied to yet */
    size_t   pend_nbytes;
    int      eou_pending;                 /* tell the client "utterance ended" on its next read */
};
/* the library must allocate OUR (bigger) OCB, so give the mount point an allocator */
static IOFUNC_OCB_T *ocb_calloc(resmgr_context_t *ctp, IOFUNC_ATTR_T *a) { return calloc(1, sizeof(struct gocb)); }
static void ocb_free(IOFUNC_OCB_T *o) { free(o); }
static iofunc_funcs_t ocb_funcs = { .nfuncs = _IOFUNC_NFUNCS, .ocb_calloc = ocb_calloc, .ocb_free = ocb_free };
static iofunc_mount_t mountpoint = { .funcs = &ocb_funcs };
...
dispatch_t *dpp = dispatch_create_channel(-1, DISPATCH_FLAG_NOLOCK);
iofunc_func_init(_RESMGR_CONNECT_NFUNCS, &cf, _RESMGR_IO_NFUNCS, &iof);
cf.open = h_open; iof.read = h_read; iof.close_ocb = h_close_ocb; iof.unblock = h_unblock;
iofunc_attr_init(&attr, S_IFCHR | 0400, NULL, NULL);
attr.mount = &mountpoint;                 /* without this, the default (smaller) OCB is allocated */
secpol_resmgr_attach(NULL, dpp, &ra, "/dev/pawmic", _FTYPE_ANY, 0, &cf, &iof, &attr, NULL);
```
Full code: `src/pawgate/pawgate.c`, `main()`.

## Step 3: only a fresh press grants audio

The obvious rule, "send audio while the paw is held", has a hole. A client that crashes mid-hold
and reconnects would get audio straight away, from a press that happened before it existed. So the
rule is about **edges**, not state. The paw driver counts every press and release. At open time, the
gate records the first edge the new client may hear:

```c
static int h_open(resmgr_context_t *ctp, io_open_t *msg, RESMGR_HANDLE_T *handle, void *extra) {
    if (msg->connect.ioflag & _IO_FLAG_WR) return EACCES;     /* nobody writes into the mic path */
    if ((msg->connect.ioflag & _IO_FLAG_RD) == 0)               /* stat()/waitfor probe: not a client */
        return iofunc_open_default(ctp, msg, handle, extra);
    if (secpol_check_permission(&ctp->info, secpol_type_id(), perm_listen) != 0) return EPERM;
    if (client) return EBUSY;                                    /* one listener */
    struct paw_state ps; paw_query(&ps);
    iofunc_open_default(ctp, msg, handle, extra);
    struct gocb *o = resmgr_ocb(ctp);
    client = o;
    o->min_edges = ps.edges + 1;     /* the press in progress (if any) is too old */
    return EOK;
}
```
If the paw is held at open time, its press is edge `ps.edges`. The next press is `ps.edges + 2`,
after a release, so the press already in progress never counts. A session starts only on a
debounced press whose edge is `>= client->min_edges`.

The probe branch matters in practice. `slm`'s `waitfor` and `stat()` open the path without read
access. If the gate checked `listen` for those too, the supervisor itself would need the AI's
permission.

## Step 4: the LED tells the truth, conservatively

The capture LED is driven by the gate, never by the client. Its order is fixed: **on before the mic
opens, off after the mic closes**. If anything kills the gate mid-session, the LED errs on the side
of "on".

```c
led_set(1);                       /* R2: LED on BEFORE the mic opens */
int mic = open(mic_path, O_RDONLY);
...
close(mic);                       /* R2: mic closed BEFORE the LED goes off */
led_set(0);
```
A crash needs the same order. When a process dies, the kernel closes its descriptors for it, and
our verifier caught it closing the LED handle before the mic handle on a `kill -9` of the gate. That
left a moment of "mic open, LED off". Our first attempt kept the LED on a high descriptor, hoping the
mic (a low one) would be released first:

```c
if (dup2(led_fd, 200) == 200) { close(led_fd); led_fd = 200; }
```
That is not enough: the board driver serves the mic and the LED on two different channels, so the
two closes can still be handled in either order. The real fix is an interlock in the board driver:
when the LED's owner goes away, the driver closes any open mic first (`#MICCLOSE led-owner-closed`)
and only then turns the LED off. The verifier's C5 check confirms the order on every gate-kill test.

## Step 5: re-check the hardware for every frame

Each frame is re-checked **after** it's in hand. The gate asks the paw driver again: is it still
held, and is it still the same press? A frame read just after a release is zeroed, never queued:

```c
struct paw_state ps;
int q = paw_query(&ps);                                   /* R3: after the frame is read */
if (ours && q == EOK && ps.held && ps.edges == sedges) {
    /* queue it in the ring, deliver to a waiting reader */
} else {
    st.frames_refused_late++;
    wipe(frame, sizeof frame);                            /* memset_s */
    end_session_locked(END_HWCHECK);
}
```
`wipe()` is `memset_s`, which the compiler can't optimise away. Every buffer that held audio gets
it: the ring, the frame and the reply buffer after `MsgReply`.

## Step 6: release mid-sentence, and the blocked reader

When the child lets go in the middle of a word, the gate does three things:

1. Under one mutex, frames still queued in the ring are zeroed and dropped (`ring_wipe_locked`).
2. Under the same mutex, if the client is blocked in `read()`, the gate replies with **0 bytes**,
   which means "end of utterance". If it isn't blocked, its next read returns 0.
3. The capture thread closes the mic at the next frame boundary, then turns the LED off.

Releases are never debounced (only presses are), so a release always acts at once: fail closed. Every
client `read()` also asks the paw driver first, so a release the board has latched ends the session
even if the gate's paw thread has not run yet.

Blocking reads are the resource-manager way to stream. `h_read` returns `_RESMGR_NOREPLY` and keeps
the `rcvid`. The capture thread replies later with `MsgReply`. If the client is killed while
blocked, the kernel sends an unblock pulse, and the gate answers it with `MsgError(EINTR)`.
`close_ocb` then ends the session exactly like a release:

```c
static int h_unblock(resmgr_context_t *ctp, io_pulse_t *msg, struct gocb *o) {
    if (o && o->pend_rcvid) { MsgError(o->pend_rcvid, EINTR); o->pend_rcvid = 0; }
    return _RESMGR_NOREPLY;
}
```

## Step 7: your own permission class

File modes can't say "the AI may listen, but the parent's tool may only read counters". A custom
secpol class can:

```c
perm_listen = secpol_get_permission(NULL, "pawmic", "listen", 0);
perm_stats  = secpol_get_permission(NULL, "pawmic", "stats", 0);
...
if (secpol_check_permission(&ctp->info, secpol_type_id(), perm_listen) != 0) return EPERM;
```
```
class pawmic { listen stats };
allow toyai_t  pawgate_t:pawmic listen;
allow parent_t pawgate_t:pawmic stats;
```
`nanny` does the same with `class nanny { play };`.

## Step 8: learn the policy, then tighten it

Don't write a policy from a blank page. Learn it from the legitimate system, and never let the
attacks run while learning:

```sh
python3 qemu/mkimage.py generate      # boots with: secpolgenerate -u -t 100, LD_PRELOAD=secpol-preload.so
python3 host/rig.py --mode generate   # the normal scenario only; the learned policy is in runs/generate-*/console.log
```
The preload library is what lets the learner see your custom `pawmic` and `nanny` checks.

Then tighten what was learned (`qemu/holdwell.policy`):
- **One channel type per hardware path,** so "may talk to the board driver" no longer means "may
  talk to the mic":
  ```
  allow_attach boardsim_t /dev/mic0 mic_hw_t;
  allow_attach boardsim_t /dev/led  led_hw_t;
  allow pawgate_t self:ability { nonroot pathspace public_channel channel_connect:mic_hw_t,paw_hw_t,led_hw_t ... };
  allow toyai_t   self:ability { nonroot channel_connect:uplink_t,pawgate_t,nanny_t ... };
  ```
- **`mount_point` owner and mode on every path.** The learned policy leaves them open:
  `mount_point 1001:1003 r--r----- /dev/pawmic;`
- **A `stranger_t` type for "any other app"** that may run but connect to nothing of ours.

Push it at boot with `secpolpush /proc/boot/secpol.bin`. It takes a plain file argument, not `-f`.
The image builder does all of this: `python3 qemu/mkimage.py enforce`.

## Step 9: prove it from outside

A boundary tested by its own logs isn't tested. Hold My Paw's proof has four parts.

1. **Ground truth by ordering, not clocks.** The rig sends the paw edges and the microphone frames
   down the same serial wire. Each 20 ms frame carries a sequence-number watermark, so the rig knows
   for each frame whether the paw was held when it was "said".
2. **An independent witness.** Whatever the AI uploads goes to `host/sink.py`, a separate process
   that only decodes watermarks. `host/verify.py` joins the sink with the ground truth. Check C1:
   *frames sent while the paw was released that reached the cloud* must be 0.
3. **A mutation control.** Build a gate that ignores releases (`-DHOLDWELL_LEAKY`) and check that
   the same verifier fails. Ours reports `MUTATION DETECTED by C1, C5` (1424 leaked frames in the latest suite run).
   `tests/test_verify.py` also plants seven faults in a synthetic run (for C1, C3, C4, C5, C6 and two
   for C9) and four into the real fault-injection runs (Step 10), and checks that the clean runs pass.
4. **An attack battery that can actually succeed.** `src/hostile/hostile.c` runs 23 attacks:
   - open the raw mic;
   - write the LED;
   - `ConnectAttach` straight to the board driver's channels;
   - read the gate's memory through `/proc/<pid>/as`;
   - attach a fake `/dev/mic0`;
   - grant itself abilities;
   - type into a console;
   - and more.

   Run it **without** the policy first. If nothing breaches there, your attacks prove nothing (ours:
   17 of 23 breach). Then run it with the policy, once as the AI's type and once as `stranger_t`
   (ours: 23/23 refused, twice). An attack that can't find its target reports `SKIPPED`, and a skip
   fails the check. Never count "couldn't find it" as "refused".

## Step 10: fail closed when the hardware or the policy goes missing

A boundary also has to hold when parts of the system fail. Hold My Paw injects three failures:

- **The mic disappears mid-hold.** The gate's read fails, so the session ends: the mic closes, then
  the LED goes off. The gate does not reopen the mic when it comes back while the paw is still held;
  only a new press starts a session.
- **The paw light can't turn on.** `led_set(1)` comes before the mic opens, and it exits if the write
  fails, so no mic is opened without the light:
  ```c
  if (write(led_fd, on ? "1" : "0", 1) != 1) { logf_("LED write failed ..."); _exit(4); }
  ```
- **The policy file is missing at boot.** Without a policy, libsecpol's permission checks fall back
  to "root may", so a gate started by root would still serve. With `-S <policy file>`, the gate
  checks first that the policy opens and that it is running as the type that policy gives it, and
  otherwise never attaches `/dev/pawmic`:
  ```c
  secpol_file_t *pf = secpol_open(policy_file, SECPOL_USE_AS_DEFAULT);
  uint32_t want = pf ? secpol_get_type_id(pf, "pawgate_t") : SECPOL_INVALID_TYPE;
  if (!pf || want == SECPOL_INVALID_TYPE || secpol_type_id() != want) { /* FAIL-CLOSED: never serve */ }
  ```

The rig injects the first two with command bytes on the same ordered board wire as the audio (`X`/`x`,
`L`/`l`), and boots an image without `secpol.bin` for the third:

```sh
python3 host/rig.py --mode enforce --scenario faults
python3 qemu/mkimage.py enforce --no-policy-file
python3 host/rig.py --mode enforce --scenario nopolicy --image qemu-enforce-nopolicy
```
Verifier check C10 passes or fails each of them.

> Try it: `tests/run_all.sh`. It does a clean build for x86_64 and aarch64le, runs the self-tests
> and six QEMU runs (open, enforce, leaky, Pi layout, fault injection, policy file missing), and writes `runs/RESULTS.md`.

## Pitfalls we hit (so you don't)

- **The policy doesn't stop `TIOCSTI` on a terminal you already hold.** An attacker started from the
  console could type commands into it. The fix is structural: start every service with stdin on
  `/dev/null` and output to log files, and make the console root-only.
- **A refused `ConnectAttach` reports `ESRCH` ("No such process")**, which looks like a missing
  target. Confirm in the control run that the same channel IDs accept connections without the
  policy.
- **Probes look like opens.** `waitfor` and `stat()` open your path without read access. Don't
  demand your data permission for them.
- **A minimal image may have no pipe manager**, so the shell's `$(...)` fails silently. Parse
  `pidin` output without command substitution, and remember that `/proc/<pid>/exefile` ends in a
  NUL byte.
- **A make rule that lists only the program name** won't rebuild when a source file changes. One
  explicit rule per program and source list fixed a run where the image didn't contain the fix we
  were testing.
- **Commands on a data stream need a sync rule.** At boot the board driver starts reading the wire
  in the middle of an audio frame, so a byte inside a frame looked like a "mic lost" command and
  faked a fault before the test started. The board now honours commands only after 10 frames in a
  row with a valid watermark.
- **Learning mode with strict file modes fails.** With no policy loaded, our own restrictive
  `mount_point` modes don't exist yet. During the learning boot only, widen the device modes
  (`HOLDWELL_LEARN=1`).

## Where to go next

- `DESIGN.md`: the full contract (rules R1 to R7) and what the design does not claim.
- `HARDWARE-BRINGUP.md`: a bring-up checklist (not yet run) for the same gate on a Raspberry Pi 5,
  with a real paw switch, LED and a USB microphone (plan B: a Pico over USB CDC-ACM).
- The no-timing rule: everything above is pass/fail and counts. Don't publish QNX performance numbers.

SPDX-License-Identifier: Apache-2.0
