/*
 * boardsim: the Hold My Paw "board" for QEMU.
 *
 * Stands in for the hardware the Pi 5 will have (USB mic, paw switch on GPIO, capture LED, speaker).
 * The host test rig drives it over one serial line (the "board wire", /dev/ser2):
 *
 *   host -> guest:  'P' paw pressed, 'R' paw released, 'A' + 320 bytes one 20 ms audio frame
 *                   fault injection (tests only): 'X' the mic is lost (a pending read fails EIO, reads
 *                   fail EIO, new opens fail ENODEV, frames are dropped), 'x' it comes back;
 *                   'L' the paw light can't be turned on (writes of "1" to /dev/led fail EIO), 'l' fixed
 *   guest -> host:  text event lines starting with '#', e.g. "#MICOPEN", "#MICREAD 1234", "#LED 1"
 *
 * Because paw edges and audio frames travel on ONE ordered wire, the host knows exactly which
 * frames were "spoken" while the paw was held. That is the ground truth the independent sink
 * checks against. boardsim itself enforces nothing about the paw; it is dumb hardware:
 *   /dev/mic0  read-only, one opener at a time, returns whole frames. Frames that arrive while
 *              nobody has it open are dropped (a closed ADC). Opening it flushes the FIFO.
 *   /dev/paw   read() blocks until the paw edge counter changes; devctl(DCMD_PAW_GET) = current.
 *   /dev/led   write "1"/"0". If the writer closes or dies, the LED goes off (fail safe).
 *   /dev/spk0  write PCM; on close the host gets "#SPK <bytes> <fnv1a32>".
 * Each path is served on its own channel so the security policy can give each a distinct
 * channel type (allow_attach ... <type>) and decide exactly which process types may connect.
 *
 * Raspberry Pi 5 (same binary, real hardware back ends):
 *   -G 20,16   paw switch on GPIO20 (to GND, pull-up, active low) and LED on GPIO16, via rpi_gpio's
 *              /dev/gpio/<n> files. The paw is sampled every -i ms (default 5).
 *   -w /dev/serusb1 -s mic   microphone frames from the USB mic module (Pico, CDC-ACM; plan B)
 *   -s list    which of mic,paw,led,spk this instance serves (default: all four)
 *   -S         also stream speaker PCM to the wire as "#SPKD <hex>" lines (host saves a WAV)
 * QEMU test of the Pi topology (fakegpio stands in for rpi_gpio):
 *   -F 20      "finger": paw bytes from the wire set GPIO20's level (active low) instead of /dev/paw,
 *              then wait one frame period, as a real frame takes 20 ms to capture after an edge
 *   -R         only write events to the wire, never read it (a second instance sharing the wire)
 *
 * SPDX-License-Identifier: Apache-2.0
 */
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <termios.h>
#include <unistd.h>
#include <sys/neutrino.h>

struct bocb;
#define IOFUNC_OCB_T struct bocb
#include <sys/iofunc.h>
#include <sys/dispatch.h>
#include <secpol/secpol.h>

#include "holdwell.h"

enum { K_MIC, K_PAW, K_LED, K_SPK, K_N };
static const char *k_name[K_N] = { "mic0", "paw", "led", "spk0" };

struct bocb {
    iofunc_ocb_t hdr;
    int      kind;
    uint32_t seen;          /* paw: edge counter last returned */
    int      pend_rcvid;    /* blocked reader (0 = none) */
    size_t   pend_nbytes;
    uint32_t hash, bytes;   /* spk */
    int      led_writer;
};

#define FIFO_FRAMES 64
static pthread_mutex_t G = PTHREAD_MUTEX_INITIALIZER;
static pthread_mutex_t W = PTHREAD_MUTEX_INITIALIZER;
static int wire_fd = -1;
static iofunc_attr_t attrs[K_N];
static struct bocb *mic_ocb, *spk_ocb;
static uint8_t  fifo[FIFO_FRAMES][HW_FRAME_BYTES];
static uint32_t fifo_seq[FIFO_FRAMES];
static int fifo_head, fifo_count;
static uint32_t paw_held, paw_edges;
#define MAX_PAW_OCB 8
static struct bocb *paw_ocbs[MAX_PAW_OCB];
static int led_on;
static int mic_fault, led_fault;   /* fault injection from the wire: 'X'/'x', 'L'/'l' */
static int wire_synced;            /* fault bytes count only once watermarked frames line up */
static int verbose;
static int gpio_paw = -1, gpio_led = -1, paw_active_low = 1, poll_ms = 5, stream_spk;
static int finger_pin = -1, wire_write_only;
static const char *gpio_dir = "/dev/gpio";
static int led_gpio_fd = -1;

static void emit(const char *fmt, ...) {
    char line[128];
    va_list ap; va_start(ap, fmt);
    int n = vsnprintf(line, sizeof line - 1, fmt, ap);
    va_end(ap);
    if (n < 0) return;
    if (n > (int)sizeof line - 2) n = sizeof line - 2;
    line[n++] = '\n';
    if (wire_fd < 0) { fprintf(stderr, "boardsim: %.*s", n, line); return; }
    pthread_mutex_lock(&W);
    for (int off = 0; off < n;) {
        int w = write(wire_fd, line + off, n - off);
        if (w <= 0) break;
        off += w;
    }
    pthread_mutex_unlock(&W);
    if (verbose) fprintf(stderr, "boardsim: %.*s", n, line);
}

static uint32_t frame_seq(const uint8_t *f) {
    const uint16_t *s = (const uint16_t *)f;
    if (s[0] == HW_WM_MAGIC && s[3] == (uint16_t)(s[0] ^ s[1] ^ s[2] ^ HW_WM_XOR))
        return ((uint32_t)s[1] << 16) | s[2];
    return 0xffffffffu;
}

/* ---- OCB allocation: we need per-open state ---- */
static IOFUNC_OCB_T *ocb_calloc(resmgr_context_t *ctp, IOFUNC_ATTR_T *attr) {
    (void)ctp;
    struct bocb *o = calloc(1, sizeof *o);
    if (!o) return NULL;
    o->kind = (int)(attr - attrs);
    return o;
}
static void ocb_free(IOFUNC_OCB_T *o) { free(o); }
static iofunc_funcs_t ocb_funcs = { .nfuncs = _IOFUNC_NFUNCS, .ocb_calloc = ocb_calloc, .ocb_free = ocb_free };
static iofunc_mount_t mountpoint = { .funcs = &ocb_funcs };

/* ---- mic ---- */
static void mic_deliver_locked(struct bocb *o, int rcvid, size_t nbytes) {
    static uint8_t out[FIFO_FRAMES * HW_FRAME_BYTES];
    int k = (int)(nbytes / HW_FRAME_BYTES);
    if (k > fifo_count) k = fifo_count;
    for (int i = 0; i < k; i++) {
        int idx = (fifo_head + i) % FIFO_FRAMES;
        memcpy(out + i * HW_FRAME_BYTES, fifo[idx], HW_FRAME_BYTES);
        emit("#MICREAD %u", fifo_seq[idx]);
    }
    fifo_head = (fifo_head + k) % FIFO_FRAMES;
    fifo_count -= k;
    o->pend_rcvid = 0;
    MsgReply(rcvid, k * HW_FRAME_BYTES, out, k * HW_FRAME_BYTES);
}

static void mic_push(const uint8_t *frame) {
    pthread_mutex_lock(&G);
    if (!mic_ocb || mic_fault) { pthread_mutex_unlock(&G); return; }   /* ADC closed or lost: frame is gone */
    if (fifo_count == FIFO_FRAMES) {                        /* overflow: drop oldest */
        fifo_head = (fifo_head + 1) % FIFO_FRAMES;
        fifo_count--;
    }
    int idx = (fifo_head + fifo_count) % FIFO_FRAMES;
    memcpy(fifo[idx], frame, HW_FRAME_BYTES);
    fifo_seq[idx] = frame_seq(frame);
    fifo_count++;
    if (mic_ocb->pend_rcvid) mic_deliver_locked(mic_ocb, mic_ocb->pend_rcvid, mic_ocb->pend_nbytes);
    pthread_mutex_unlock(&G);
}

/* ---- paw ---- */
static void paw_reply_locked(struct bocb *o, int rcvid) {
    struct paw_state ps = { paw_held, paw_edges };
    o->seen = paw_edges;
    o->pend_rcvid = 0;
    MsgReply(rcvid, sizeof ps, &ps, sizeof ps);
}

static void paw_set(uint32_t v) {
    pthread_mutex_lock(&G);
    if (paw_held != v) {
        paw_held = v;
        paw_edges++;
        emit("#PAW %u %u", v, paw_edges);
        for (int i = 0; i < MAX_PAW_OCB; i++)
            if (paw_ocbs[i] && paw_ocbs[i]->pend_rcvid) paw_reply_locked(paw_ocbs[i], paw_ocbs[i]->pend_rcvid);
    }
    pthread_mutex_unlock(&G);
}

/* ---- Raspberry Pi GPIO back end (rpi_gpio text interface) ---- */
static int gpio_cmd(int pin, const char *cmd) {
    char fn[96]; snprintf(fn, sizeof fn, "%s/%d", gpio_dir, pin);
    int fd = open(fn, O_WRONLY);
    if (fd < 0) return -1;
    ssize_t w = write(fd, cmd, strlen(cmd));
    close(fd);
    return w == (ssize_t)strlen(cmd) ? 0 : -1;
}

static void led_drive(int on) {
    if (gpio_led < 0) return;
    if (led_gpio_fd < 0) {
        char fn[96]; snprintf(fn, sizeof fn, "%s/%d", gpio_dir, gpio_led);
        led_gpio_fd = open(fn, O_WRONLY);
    }
    if (led_gpio_fd < 0 || write(led_gpio_fd, on ? "on" : "off", on ? 2 : 3) < 0) {
        /* The LED is part of the trust boundary: if it cannot be driven, stop serving the mic. */
        fprintf(stderr, "boardsim: LED GPIO%d write failed: %s; exiting\n", gpio_led, strerror(errno));
        _exit(4);
    }
}

static void *gpio_paw_thread(void *arg) {
    (void)arg;
    char fn[96]; snprintf(fn, sizeof fn, "%s/%d", gpio_dir, gpio_paw);
    int fd = open(fn, O_RDONLY);
    if (fd < 0) { fprintf(stderr, "boardsim: open %s: %s\n", fn, strerror(errno)); exit(1); }
    for (;;) {
        char b[8] = { 0 };
        ssize_t r = pread(fd, b, sizeof b - 1, 0);
        if (r <= 0) { close(fd); fd = open(fn, O_RDONLY); if (fd < 0) exit(1); continue; }
        int level = b[0] == '1';
        paw_set((uint32_t)(paw_active_low ? !level : level));
        struct timespec d = { 0, poll_ms * 1000000L };
        nanosleep(&d, NULL);
    }
    return NULL;
}

/* ---- resource manager handlers ---- */
static int h_open(resmgr_context_t *ctp, io_open_t *msg, RESMGR_HANDLE_T *handle, void *extra) {
    int kind = (int)(handle - attrs);
    pthread_mutex_lock(&G);
    if (kind == K_MIC && mic_fault) { pthread_mutex_unlock(&G); return ENODEV; }   /* unplugged */
    if ((kind == K_MIC && mic_ocb) || (kind == K_SPK && spk_ocb)) { pthread_mutex_unlock(&G); return EBUSY; }
    pthread_mutex_unlock(&G);
    int st = iofunc_open_default(ctp, msg, handle, extra);
    if (st != EOK) return st;
    struct bocb *o = (struct bocb *)resmgr_ocb(ctp);
    pthread_mutex_lock(&G);
    if (o) {
        switch (kind) {
        case K_MIC:
            mic_ocb = o; fifo_head = fifo_count = 0;   /* opening the ADC starts from silence */
            emit("#MICOPEN");
            break;
        case K_PAW:
            o->seen = paw_edges;
            for (int i = 0; i < MAX_PAW_OCB; i++) if (!paw_ocbs[i]) { paw_ocbs[i] = o; break; }
            break;
        case K_SPK:
            spk_ocb = o; o->hash = HW_FNV_INIT; o->bytes = 0;
            break;
        }
    }
    pthread_mutex_unlock(&G);
    return EOK;
}

static int h_close_ocb(resmgr_context_t *ctp, void *reserved, struct bocb *o) {
    pthread_mutex_lock(&G);
    o->pend_rcvid = 0;
    switch (o->kind) {
    case K_MIC:
        if (mic_ocb == o) { mic_ocb = NULL; fifo_head = fifo_count = 0; emit("#MICCLOSE"); }
        break;
    case K_PAW:
        for (int i = 0; i < MAX_PAW_OCB; i++) if (paw_ocbs[i] == o) paw_ocbs[i] = NULL;
        break;
    case K_LED:
        if (o->led_writer && led_on) {
            /* R2 as a board interlock: if the LED owner goes away (e.g. the gate is killed), its mic
             * and LED handles close on two different channels in no fixed order. Close the mic
             * first, here, so the light never goes dark while the mic is open. */
            if (mic_ocb) {
                if (mic_ocb->pend_rcvid) { MsgError(mic_ocb->pend_rcvid, EBADF); mic_ocb->pend_rcvid = 0; }
                mic_ocb = NULL; fifo_head = fifo_count = 0; emit("#MICCLOSE led-owner-closed");
            }
            led_on = 0; led_drive(0); emit("#LED 0 owner-closed");
        }
        break;
    case K_SPK:
        if (spk_ocb == o) { spk_ocb = NULL; if (o->bytes) emit("#SPK %u %08x", o->bytes, o->hash); }
        break;
    }
    pthread_mutex_unlock(&G);
    return iofunc_close_ocb_default(ctp, reserved, &o->hdr);
}

static int h_read(resmgr_context_t *ctp, io_read_t *msg, struct bocb *o) {
    int st = iofunc_read_verify(ctp, msg, &o->hdr, NULL);
    if (st != EOK) return st;
    if ((msg->i.xtype & _IO_XTYPE_MASK) != _IO_XTYPE_NONE) return ENOSYS;
    size_t nbytes = msg->i.nbytes;
    int nonblock = (o->hdr.ioflag & O_NONBLOCK) != 0;
    pthread_mutex_lock(&G);
    if (o->pend_rcvid) { pthread_mutex_unlock(&G); return EBUSY; }
    if (o->kind == K_MIC) {
        if (nbytes < HW_FRAME_BYTES) { pthread_mutex_unlock(&G); return EINVAL; }
        if (mic_fault) { pthread_mutex_unlock(&G); return EIO; }
        if (fifo_count) mic_deliver_locked(o, ctp->rcvid, nbytes);
        else if (nonblock) { pthread_mutex_unlock(&G); return EAGAIN; }
        else { o->pend_rcvid = ctp->rcvid; o->pend_nbytes = nbytes; }
    } else if (o->kind == K_PAW) {
        if (nbytes < sizeof(struct paw_state)) { pthread_mutex_unlock(&G); return EINVAL; }
        if (o->seen != paw_edges) paw_reply_locked(o, ctp->rcvid);
        else if (nonblock) { pthread_mutex_unlock(&G); return EAGAIN; }
        else o->pend_rcvid = ctp->rcvid;
    } else {
        pthread_mutex_unlock(&G);
        return ENOSYS;
    }
    pthread_mutex_unlock(&G);
    return _RESMGR_NOREPLY;
}

static int h_unblock(resmgr_context_t *ctp, io_pulse_t *msg, struct bocb *o) {
    int r = msg->value.sival_int;
    pthread_mutex_lock(&G);
    if (o && o->pend_rcvid && (o->pend_rcvid == ctp->rcvid || o->pend_rcvid == r)) {
        MsgError(o->pend_rcvid, EINTR);
        o->pend_rcvid = 0;
    }
    pthread_mutex_unlock(&G);
    return _RESMGR_NOREPLY;
}

static int h_write(resmgr_context_t *ctp, io_write_t *msg, struct bocb *o) {
    int st = iofunc_write_verify(ctp, msg, &o->hdr, NULL);
    if (st != EOK) return st;
    if ((msg->i.xtype & _IO_XTYPE_MASK) != _IO_XTYPE_NONE) return ENOSYS;
    size_t n = _IO_WRITE_GET_NBYTES(msg);
    uint8_t buf[1024];
    if (o->kind == K_LED) {
        if (n == 0) return EINVAL;
        if (resmgr_msgread(ctp, buf, 1, sizeof msg->i) != 1) return EFAULT;
        int v = buf[0] == '1';
        pthread_mutex_lock(&G);
        if (v && led_fault) { emit("#FAULT led-on-refused"); pthread_mutex_unlock(&G); return EIO; }
        o->led_writer = 1;
        if (v != led_on) { led_on = v; led_drive(v); emit("#LED %d", v); }
        pthread_mutex_unlock(&G);
    } else if (o->kind == K_SPK) {
        size_t off = 0;
        while (off < n) {
            size_t c = n - off < sizeof buf ? n - off : sizeof buf;
            ssize_t r = resmgr_msgread(ctp, buf, c, sizeof msg->i + off);
            if (r <= 0) return EFAULT;
            o->hash = hw_fnv1a(o->hash, buf, (size_t)r);
            if (stream_spk && wire_fd >= 0) {
                for (ssize_t i = 0; i < r; i += 128) {
                    char hex[2 * 128 + 1]; int m = (int)(r - i < 128 ? r - i : 128);
                    for (int j = 0; j < m; j++) snprintf(hex + 2 * j, 3, "%02x", buf[i + j]);
                    emit("#SPKD %s", hex);
                }
            }
            off += (size_t)r;
        }
        o->bytes += (uint32_t)n;
    } else {
        return ENOSYS;
    }
    _IO_SET_WRITE_NBYTES(ctp, n);
    return EOK;
}

static int h_devctl(resmgr_context_t *ctp, io_devctl_t *msg, struct bocb *o) {
    int st = iofunc_devctl_default(ctp, msg, &o->hdr);
    if (st != _RESMGR_DEFAULT) return st;
    if (o->kind != K_PAW || msg->i.dcmd != DCMD_PAW_GET) return ENOSYS;
    struct paw_state *ps = _DEVCTL_DATA(msg->o);
    pthread_mutex_lock(&G);
    ps->held = paw_held; ps->edges = paw_edges;
    pthread_mutex_unlock(&G);
    memset(&msg->o, 0, sizeof msg->o);
    msg->o.nbytes = sizeof *ps;
    return _RESMGR_PTR(ctp, &msg->o, sizeof msg->o + sizeof *ps);
}

/* ---- the wire from the host ---- */
static int read_full(int fd, uint8_t *p, size_t n) {
    while (n) {
        ssize_t r = read(fd, p, n);
        if (r <= 0) { if (r < 0 && errno == EINTR) continue; return -1; }
        p += r; n -= (size_t)r;
    }
    return 0;
}

static void *wire_thread(void *arg) {
    (void)arg;
    uint8_t c, frame[HW_FRAME_BYTES];
    for (;;) {
        if (read_full(wire_fd, &c, 1) < 0) { fprintf(stderr, "boardsim: wire read failed: %s\n", strerror(errno)); exit(1); }
        switch (c) {
        case 'P': case 'R':
            if (finger_pin >= 0) {
                char fn[96]; snprintf(fn, sizeof fn, "%s/%d", gpio_dir, finger_pin);
                int fd = open(fn, O_WRONLY);
                const char *lv = (c == 'P') == paw_active_low ? "off" : "on";
                if (fd < 0 || write(fd, lv, strlen(lv)) < 0) fprintf(stderr, "boardsim: finger %s: %s\n", fn, strerror(errno));
                if (fd >= 0) close(fd);
                emit("#FINGER %c", c);
                struct timespec d = { 0, 1000000000L * HW_FRAME_SAMPLES / HW_RATE };
                nanosleep(&d, NULL);
            } else if (gpio_paw < 0) paw_set(c == 'P');
            break;
        case 'A':
            if (read_full(wire_fd, frame, sizeof frame) < 0) exit(1);
            /* Reading starts mid-stream at boot, so a byte inside a frame can look like a command.
             * Fault commands are honoured only after 10 frames in a row with a valid watermark. */
            if (frame_seq(frame) != 0xffffffffu) { if (wire_synced < 10) wire_synced++; } else wire_synced = 0;
            mic_push(frame);
            break;
        case 'X': case 'x':
            if (wire_synced < 10) break;
            pthread_mutex_lock(&G);
            mic_fault = c == 'X';
            if (mic_fault) {
                if (mic_ocb && mic_ocb->pend_rcvid) { MsgError(mic_ocb->pend_rcvid, EIO); mic_ocb->pend_rcvid = 0; }
                fifo_head = fifo_count = 0;
            }
            emit(mic_fault ? "#FAULT mic-lost" : "#FAULT mic-restored");
            pthread_mutex_unlock(&G);
            break;
        case 'L': case 'l':
            if (wire_synced < 10) break;
            pthread_mutex_lock(&G);
            led_fault = c == 'L';
            emit(led_fault ? "#FAULT led-stuck-off" : "#FAULT led-restored");
            pthread_mutex_unlock(&G);
            break;
        case '?': emit("#HELLO paw=%u led=%d mic=%s", paw_held, led_on, mic_ocb ? "open" : "closed"); break;
        default: break;
        }
    }
    return NULL;
}

struct pathsrv { dispatch_t *dpp; };
static void *serve(void *arg) {
    dispatch_t *dpp = arg;
    dispatch_context_t *ctp = dispatch_context_alloc(dpp);
    for (;;) {
        dispatch_context_t *c = dispatch_block(ctp);
        if (!c) { if (errno == EINTR) continue; perror("dispatch_block"); exit(1); }
        ctp = c;
        dispatch_handler(ctp);
    }
    return NULL;
}

int main(int argc, char **argv) {
    const char *wire = "/dev/ser2", *prefix = "/dev";
    char serve_set[64] = "mic,paw,led,spk";
    int opt;
    while ((opt = getopt(argc, argv, "w:p:vs:G:Ag:i:SF:R")) != -1) {
        switch (opt) {
        case 'w': wire = optarg; break;
        case 'p': prefix = optarg; break;
        case 'v': verbose = 1; break;
        case 's': snprintf(serve_set, sizeof serve_set, "%s", optarg); break;
        case 'G': if (sscanf(optarg, "%d,%d", &gpio_paw, &gpio_led) != 2) { fprintf(stderr, "boardsim: -G paw,led\n"); return 2; } break;
        case 'A': paw_active_low = 0; break;
        case 'g': gpio_dir = optarg; break;
        case 'i': poll_ms = atoi(optarg) > 0 ? atoi(optarg) : 5; break;
        case 'S': stream_spk = 1; break;
        case 'F': finger_pin = atoi(optarg); break;
        case 'R': wire_write_only = 1; break;
        default:
            fprintf(stderr, "usage: boardsim [-w wire|none] [-R] [-p prefix] [-s mic,paw,led,spk] [-G pawpin,ledpin [-A] [-g gpiodir] [-i poll_ms]] [-F fingerpin] [-S] [-v]\n");
            return 2;
        }
    }
    if (strcmp(wire, "none") != 0) {
        wire_fd = open(wire, (wire_write_only ? O_WRONLY : O_RDWR) | O_NOCTTY);
        if (wire_fd < 0) { fprintf(stderr, "boardsim: open %s: %s\n", wire, strerror(errno)); return 1; }
        struct termios t;
        if (!wire_write_only && tcgetattr(wire_fd, &t) == 0) {
            cfmakeraw(&t);
            t.c_cflag &= ~(IHFLOW | OHFLOW);
            t.c_iflag &= ~(IXON | IXOFF);
            tcsetattr(wire_fd, TCSANOW, &t);
        }
    }
    if (gpio_paw >= 0) {
        if (gpio_cmd(gpio_paw, "in") < 0 || gpio_cmd(gpio_led, "out") < 0 || gpio_cmd(gpio_led, "off") < 0) {
            fprintf(stderr, "boardsim: cannot configure GPIO%d/GPIO%d under %s: %s\n", gpio_paw, gpio_led, gpio_dir, strerror(errno));
            return 1;
        }
    }

    static resmgr_connect_funcs_t cf;
    static resmgr_io_funcs_t iof;
    iofunc_func_init(_RESMGR_CONNECT_NFUNCS, &cf, _RESMGR_IO_NFUNCS, &iof);
    cf.open = h_open;
    iof.read = h_read;
    iof.write = h_write;
    iof.devctl = h_devctl;
    iof.close_ocb = h_close_ocb;
    iof.unblock = h_unblock;

    /* default modes; a security policy mount_point rule may override them */
    static const mode_t modes[K_N] = { 0400, 0400, 0200, 0200 };
    for (int k = 0; k < K_N; k++) {
        if (!strstr(serve_set, k_name[k][0] == 'm' ? "mic" : k_name[k][0] == 'p' ? "paw" : k_name[k][0] == 'l' ? "led" : "spk"))
            continue;
        dispatch_t *dpp = dispatch_create_channel(-1, DISPATCH_FLAG_NOLOCK);
        if (!dpp) { perror("dispatch_create"); return 1; }
        resmgr_attr_t ra = { .nparts_max = 2, .msg_max_size = 2048 };
        iofunc_attr_init(&attrs[k], S_IFCHR | hw_mode(modes[k]), NULL, NULL);
        attrs[k].mount = &mountpoint;
        char path[128];
        snprintf(path, sizeof path, "%s/%s", prefix, k_name[k]);
        if (secpol_resmgr_attach(NULL, dpp, &ra, path, _FTYPE_ANY, 0, &cf, &iof, &attrs[k], NULL) == -1) {
            fprintf(stderr, "boardsim: attach %s: %s\n", path, strerror(errno));
            return 1;
        }
        pthread_t th;
        pthread_create(&th, NULL, serve, dpp);
    }
    emit("#BOOT boardsim");
    fprintf(stderr, "boardsim: up (serving %s; wire %s; paw %s)\n", serve_set, wire_fd >= 0 ? wire : "none",
            gpio_paw >= 0 ? "GPIO" : "wire");
    if (gpio_paw >= 0) {
        pthread_t th;
        pthread_create(&th, NULL, gpio_paw_thread, NULL);
    }
    if (wire_fd >= 0 && !wire_write_only) wire_thread(NULL);
    for (;;) pause();
}
