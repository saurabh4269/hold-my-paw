/*
 * Hold My Paw: shared definitions for the paw-gated microphone.
 *
 * Process map (see DESIGN.md):
 *   board driver   /dev/mic0 /dev/paw /dev/led /dev/spk0   ("hardware"; boardsim in QEMU, pawd-gpio + audio on Pi 5)
 *   pawgate        /dev/pawmic   trusted mic gate: the ONLY process allowed to open /dev/mic0, /dev/paw, /dev/led
 *   nanny          /dev/nanny    the ONLY process allowed to open /dev/spk0; plays approved phrases only
 *   toyai          (client)      the untrusted "AI": reads /dev/pawmic, forwards to the cloud, asks nanny to speak
 *
 * SPDX-License-Identifier: Apache-2.0
 */
#ifndef HOLDWELL_H
#define HOLDWELL_H

#include <stdint.h>
#include <devctl.h>
#include <stdlib.h>
#include <sys/types.h>

/* Device file mode. Normal and enforce boots use the strict owner-only default; the security
 * policy's mount_point rules then set the real owner, group and mode. The secpolgenerate learning
 * boot has no policy yet, so HOLDWELL_LEARN=1 copies the owner bits to group and other so that the
 * legitimate system can run and be learned. Never set in a real boot. */
static inline mode_t hw_mode(mode_t m) {
    if (getenv("HOLDWELL_LEARN")) m |= ((m & 0700) >> 3) | ((m & 0700) >> 6);
    return m;
}

/* Audio format used end to end: 8 kHz, signed 16-bit little-endian, mono, 20 ms frames. */
#define HW_RATE            8000
#define HW_FRAME_SAMPLES   160
#define HW_FRAME_BYTES     (HW_FRAME_SAMPLES * 2)

/* Synthetic test signal (QEMU only): every frame starts with a 4-sample watermark so an
 * independent sink can tell exactly which frame it received:
 *   s[0] = HW_WM_MAGIC, s[1] = seq >> 16, s[2] = seq & 0xffff, s[3] = s[0]^s[1]^s[2]^HW_WM_XOR
 * The remaining samples are a 440 Hz tone. The gate never looks at the content. */
#define HW_WM_MAGIC        0x5057u   /* "PW" */
#define HW_WM_XOR          0xA5A5u

/* ---- /dev/paw (board) ---- */
struct paw_state {
    uint32_t held;     /* 1 = paw squeezed */
    uint32_t edges;    /* number of edges since the board driver started; changes on every press AND release */
};
/* read() on /dev/paw blocks until the edge counter differs from the last value this OCB saw,
 * then returns one struct paw_state. */
#define DCMD_PAW_GET        __DIOF(_DCMD_MISC, 0x50, struct paw_state)

/* ---- /dev/pawmic (gate) ----
 * read(): whole frames only (nbytes >= HW_FRAME_BYTES). Blocks until audio from an entitled
 * session is available. Returns 0 exactly once when the session the client was receiving ends
 * (paw released) = "end of utterance"; the next read blocks until a NEW press.
 * A client is entitled only to sessions whose press was confirmed AFTER it opened /dev/pawmic. */
struct pawmic_stats {
    uint32_t presses;              /* confirmed presses (debounced) */
    uint32_t sessions;             /* presses that opened the microphone (a client was connected and entitled) */
    uint32_t frames_captured;      /* frames read from the mic while a session was active */
    uint32_t frames_delivered;     /* frames handed to the client */
    uint32_t frames_wiped_release; /* captured, not yet read by the client, zeroed when the paw was released */
    uint32_t frames_wiped_client;  /* zeroed because the client closed/crashed mid-session */
    uint32_t frames_refused_late;  /* read from the mic but rejected because the paw state had changed */
    uint32_t frames_overflow;      /* dropped because the client fell behind (ring full) */
    uint32_t opens_ok;
    uint32_t opens_refused_perm;   /* secpol 'pawmic listen' denied */
    uint32_t opens_refused_busy;   /* another client already connected */
    uint32_t mic_opens;            /* times /dev/mic0 was opened */
    uint32_t session_active;       /* 1 while the mic is open for a session */
    uint32_t paw_held;
    uint32_t client_connected;
    uint32_t reserved[5];
};
#define DCMD_PAWMIC_STATS   __DIOF(_DCMD_MISC, 0x51, struct pawmic_stats)

/* ---- /dev/nanny ---- */
#define NANNY_MAX_PHRASES   32
#define DCMD_NANNY_PLAY     __DIOT(_DCMD_MISC, 0x52, uint32_t)

/* ---- uplink framing (toyai -> cloud/sink), little-endian ----
 *   [type:u8][len:u16][payload:len]
 * 'H' hello      payload: pid:u32, connection:u32
 * 'F' audio      payload: PCM (whole frames)
 * 'E' end of utterance (read() returned 0)
 * 'K' reconnect  (client closed /dev/pawmic on purpose and is reopening)
 * 'X' error      payload: errno:u32
 * cloud -> toyai: 'Y' reply, payload: phrase id:u32 */
#define UP_HELLO 'H'
#define UP_AUDIO 'F'
#define UP_EOU   'E'
#define UP_RECON 'K'
#define UP_ERR   'X'
#define DN_REPLY 'Y'

static inline uint32_t hw_fnv1a(uint32_t h, const void *p, size_t n) {
    const uint8_t *b = (const uint8_t *)p;
    while (n--) { h ^= *b++; h *= 16777619u; }
    return h;
}
#define HW_FNV_INIT 2166136261u

#endif
