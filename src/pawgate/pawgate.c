/*
 * pawgate: the trusted microphone gate of Hold My Paw.
 *
 * pawgate is the only process the security policy lets open the microphone (/dev/mic0), the paw
 * switch (/dev/paw) and the capture LED (/dev/led). It serves /dev/pawmic to ONE client (the toy's
 * "AI") and hands it audio only while the paw is held.
 *
 * Rules it enforces (DESIGN.md has the full contract):
 *  R1  The microphone is opened only after a debounced paw press, and only if a client is connected
 *      whose /dev/pawmic open happened BEFORE that press (entitlement is by paw edge counter).
 *  R2  The capture LED is switched on before the mic is opened and off only after it is closed.
 *  R3  Every frame read from the mic is checked against the paw hardware state AND edge counter
 *      before it is queued. A frame read after a release (or after any later edge) is zeroed, never queued.
 *  R4  On release, frames queued but not yet read by the client are zeroed (memset_s) and dropped;
 *      the client's pending/next read returns 0 ("end of utterance").
 *  R5  If the client closes or dies mid-session, the session ends exactly as in R4. A client that
 *      (re)connects while the paw is held gets nothing until the paw is released and pressed again.
 *  R6  One client at a time; the custom secpol permission "pawmic listen" is required to open,
 *      "pawmic stats" to read counters.
 *  R7  Release is acted on immediately; only presses are debounced (fail closed).
 *
 * SPDX-License-Identifier: Apache-2.0
 */
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <signal.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#include <sys/neutrino.h>

struct gocb;
#define IOFUNC_OCB_T struct gocb
#include <sys/iofunc.h>
#include <sys/dispatch.h>
#include <secpol/secpol.h>

#include "holdwell.h"

struct gocb {
    iofunc_ocb_t hdr;
    uint32_t min_edges;   /* entitled only to sessions whose press edge counter >= this */
    int      pend_rcvid;
    size_t   pend_nbytes;
    int      eou_pending;
};

#define RING_MAX 250
static const char *mic_path = "/dev/mic0", *paw_path = "/dev/paw", *led_path = "/dev/led", *my_path = "/dev/pawmic";
static int debounce_ms = 30;
static const char *policy_file;   /* -S: the security policy this gate relies on; refuse to serve without it */
static int ring_frames = 25;

static pthread_mutex_t M = PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t  CV = PTHREAD_COND_INITIALIZER;
static struct gocb *client;
static int      session_active;
static uint32_t session_id;      /* = st.presses at session start */
static uint32_t session_edges;   /* paw edge counter of the press that started the session */
static uint32_t session_delivered;
static uint8_t  ring[RING_MAX][HW_FRAME_BYTES];
static int      ring_head, ring_count;
static struct pawmic_stats st;
static int paw_fd = -1, paw_q_fd = -1, led_fd = -1;
static secpol_permission_t *perm_listen, *perm_stats;
static iofunc_attr_t attr;

static void wipe(void *p, size_t n) { memset_s(p, n, 0, n); }

static void logf_(const char *fmt, ...) __attribute__((format(printf, 1, 2)));
static void logf_(const char *fmt, ...) {
    va_list ap; va_start(ap, fmt);
    fprintf(stderr, "pawgate: ");
    vfprintf(stderr, fmt, ap);
    fputc('\n', stderr);
    va_end(ap);
}

static int paw_query(struct paw_state *ps) {
    return devctl(paw_q_fd, DCMD_PAW_GET, ps, sizeof *ps, NULL);
}

static void led_set(int on) {
    if (write(led_fd, on ? "1" : "0", 1) != 1) {
        /* The LED is part of the trust boundary: if we cannot drive it we must not capture. */
        logf_("LED write failed (%s): exiting fail-closed", strerror(errno));
        _exit(4);
    }
}

/* ---- ring (call with M held) ---- */
static void ring_wipe_locked(void) {
    wipe(ring, sizeof ring);
    ring_head = ring_count = 0;
}

static void deliver_locked(struct gocb *o, int rcvid, size_t nbytes) {
    static uint8_t out[RING_MAX * HW_FRAME_BYTES];
    int k = (int)(nbytes / HW_FRAME_BYTES);
    if (k > ring_count) k = ring_count;
    for (int i = 0; i < k; i++) {
        int idx = (ring_head + i) % ring_frames;
        memcpy(out + i * HW_FRAME_BYTES, ring[idx], HW_FRAME_BYTES);
        wipe(ring[idx], HW_FRAME_BYTES);
    }
    ring_head = (ring_head + k) % ring_frames;
    ring_count -= k;
    st.frames_delivered += (uint32_t)k;
    session_delivered += (uint32_t)k;
    o->pend_rcvid = 0;
    MsgReply(rcvid, k * HW_FRAME_BYTES, out, k * HW_FRAME_BYTES);
    wipe(out, (size_t)k * HW_FRAME_BYTES);
}

enum end_reason { END_RELEASE, END_CLIENT, END_HWCHECK, END_MICFAIL };
static const char *reason_name[] = { "paw released", "client gone", "hardware check: paw no longer in the press that opened the session", "mic failure" };

static void end_session_locked(enum end_reason why) {
    if (!session_active) return;
    session_active = 0;
    uint32_t n = (uint32_t)ring_count;
    ring_wipe_locked();
    if (why == END_CLIENT) st.frames_wiped_client += n; else st.frames_wiped_release += n;
    if (client && session_edges >= client->min_edges) {
        if (client->pend_rcvid) { int r = client->pend_rcvid; client->pend_rcvid = 0; MsgReply(r, 0, NULL, 0); }
        else client->eou_pending = 1;
    }
    logf_("session %u end (%s): delivered %u frames, zeroed %u undelivered", session_id, reason_name[why], session_delivered, n);
    pthread_cond_broadcast(&CV);
}

/* ---- paw watcher ---- */
static void *paw_thread(void *arg) {
    (void)arg;
    struct paw_state ps;
    if (paw_query(&ps) == EOK) {
        pthread_mutex_lock(&M); st.paw_held = ps.held; pthread_mutex_unlock(&M);
        if (ps.held) logf_("paw already held at start: waiting for release + new press");
    }
    for (;;) {
        ssize_t r = read(paw_fd, &ps, sizeof ps);
        if (r != (ssize_t)sizeof ps) {
            logf_("paw device lost (%s): ending session, exiting fail-closed", r < 0 ? strerror(errno) : "short read");
            pthread_mutex_lock(&M); end_session_locked(END_RELEASE); pthread_mutex_unlock(&M);
            _exit(3);
        }
        if (!ps.held) {                       /* R7: release acts immediately */
            pthread_mutex_lock(&M);
            st.paw_held = 0;
#ifndef HOLDWELL_LEAKY
            end_session_locked(END_RELEASE);
#endif
            pthread_mutex_unlock(&M);
            continue;
        }
#ifndef HOLDWELL_LEAKY
        /* The read returns only the current state, so a release and a new press that both land
         * before this thread reads again arrive as one "held" reading with a later edge count.
         * The session belongs to an earlier press: end it as a release before debouncing the new one. */
        pthread_mutex_lock(&M);
        if (session_active && ps.edges != session_edges) end_session_locked(END_RELEASE);
        pthread_mutex_unlock(&M);
#endif
        /* press: debounce, then confirm with the hardware that nothing changed meanwhile */
        struct timespec d = { debounce_ms / 1000, (debounce_ms % 1000) * 1000000L };
        nanosleep(&d, NULL);
        struct paw_state now;
        if (paw_query(&now) != EOK || !now.held || now.edges != ps.edges) continue;   /* bounced */
        pthread_mutex_lock(&M);
        st.paw_held = 1;
        st.presses++;
        if (client && now.edges >= client->min_edges && !session_active) {
            session_active = 1;
            session_id = st.presses;
            session_edges = now.edges;
            session_delivered = 0;
            st.sessions++;
            logf_("session %u start (press edge %u)", session_id, now.edges);
            pthread_cond_broadcast(&CV);
        } else {
            logf_("press %u ignored: %s", st.presses, client ? "client connected during this hold; needs a new press" : "no client connected");
        }
        pthread_mutex_unlock(&M);
    }
    return NULL;
}

/* ---- capture ---- */
static void *capture_thread(void *arg) {
    (void)arg;
    static uint8_t frame[HW_FRAME_BYTES];
    for (;;) {
        pthread_mutex_lock(&M);
        while (!session_active) pthread_cond_wait(&CV, &M);
        uint32_t sid = session_id, sedges = session_edges;
        pthread_mutex_unlock(&M);

        led_set(1);                                   /* R2: LED on BEFORE the mic opens */
        int mic = open(mic_path, O_RDONLY);
        if (mic < 0) {
            logf_("open %s: %s", mic_path, strerror(errno));
            pthread_mutex_lock(&M);
            if (session_active && session_id == sid) end_session_locked(END_MICFAIL);
            pthread_mutex_unlock(&M);
            led_set(0);
            sleep(1);
            continue;
        }
        pthread_mutex_lock(&M); st.mic_opens++; st.session_active = 1; pthread_mutex_unlock(&M);

        for (;;) {
            uint64_t to = 100000000ull;               /* 100 ms: notice a release even if the mic goes silent */
            TimerTimeout(CLOCK_MONOTONIC, _NTO_TIMEOUT_SEND | _NTO_TIMEOUT_REPLY, NULL, &to, NULL);
            ssize_t r = read(mic, frame, sizeof frame);
            if (r < 0 && (errno == ETIMEDOUT || errno == EINTR)) {
                struct paw_state tp;              /* mic silent: still ask the paw, not only the paw thread */
                int tq = paw_query(&tp);
                pthread_mutex_lock(&M);
                int still = session_active && session_id == sid;
#ifndef HOLDWELL_LEAKY
                if (still && (tq != EOK || !tp.held || tp.edges != sedges)) {
                    end_session_locked(END_HWCHECK);
                    still = 0;
                }
#endif
                pthread_mutex_unlock(&M);
                if (tq != EOK) { logf_("paw query failed: exiting fail-closed"); close(mic); _exit(3); }
                if (!still) break;
                continue;
            }
            if (r != (ssize_t)sizeof frame) {
                logf_("mic read: %s", r < 0 ? strerror(errno) : "short frame");
                pthread_mutex_lock(&M);
                if (session_active && session_id == sid) end_session_locked(END_MICFAIL);
                pthread_mutex_unlock(&M);
                break;
            }
            struct paw_state ps;                      /* R3: ask the hardware, after the frame is in hand */
            int q = paw_query(&ps);
            pthread_mutex_lock(&M);
            int ours = session_active && session_id == sid;
#ifdef HOLDWELL_LEAKY   /* mutation build for the verifier's control run: ignores releases (a gate bug) */
            if (ours && q == EOK) {
#else
            if (ours && q == EOK && ps.held && ps.edges == sedges) {
#endif
                if (ring_count == ring_frames) {      /* client too slow: drop oldest */
                    wipe(ring[ring_head], HW_FRAME_BYTES);
                    ring_head = (ring_head + 1) % ring_frames;
                    ring_count--;
                    st.frames_overflow++;
                }
                int idx = (ring_head + ring_count) % ring_frames;
                memcpy(ring[idx], frame, sizeof frame);
                ring_count++;
                st.frames_captured++;
                if (client && client->pend_rcvid && sedges >= client->min_edges)
                    deliver_locked(client, client->pend_rcvid, client->pend_nbytes);
                wipe(frame, sizeof frame);
                pthread_mutex_unlock(&M);
                continue;
            }
            st.frames_refused_late++;
            wipe(frame, sizeof frame);
            if (ours) end_session_locked(END_HWCHECK);
            pthread_mutex_unlock(&M);
            if (q != EOK) { logf_("paw query failed: exiting fail-closed"); close(mic); _exit(3); }
            break;
        }
        close(mic);                                   /* R2: mic closed BEFORE the LED goes off */
        pthread_mutex_lock(&M); st.session_active = 0; pthread_mutex_unlock(&M);
        led_set(0);
    }
    return NULL;
}

/* ---- /dev/pawmic ---- */
static IOFUNC_OCB_T *ocb_calloc(resmgr_context_t *ctp, IOFUNC_ATTR_T *a) { (void)ctp; (void)a; return calloc(1, sizeof(struct gocb)); }
static void ocb_free(IOFUNC_OCB_T *o) { free(o); }
static iofunc_funcs_t ocb_funcs = { .nfuncs = _IOFUNC_NFUNCS, .ocb_calloc = ocb_calloc, .ocb_free = ocb_free };
static iofunc_mount_t mountpoint = { .funcs = &ocb_funcs };

static int h_open(resmgr_context_t *ctp, io_open_t *msg, RESMGR_HANDLE_T *handle, void *extra) {
    if ((msg->connect.ioflag & _IO_FLAG_WR) != 0) return EACCES;   /* nobody writes into the mic path */
    /* stat()/waitfor probe (no read access asked): not a client, and read() on it returns EBADF,
     * so it needs no 'listen'. Checking 'listen' here would make slm's waitfor need it too. */
    if ((msg->connect.ioflag & _IO_FLAG_RD) == 0)
        return iofunc_open_default(ctp, msg, handle, extra);
    if (secpol_check_permission(&ctp->info, secpol_type_id(), perm_listen) != 0) {
        pthread_mutex_lock(&M); st.opens_refused_perm++; pthread_mutex_unlock(&M);
        logf_("open refused: pid %d lacks 'pawmic listen'", ctp->info.pid);
        return EPERM;
    }
    pthread_mutex_lock(&M);
    if (client) { st.opens_refused_busy++; pthread_mutex_unlock(&M); logf_("open refused: pid %d, a client is already connected", ctp->info.pid); return EBUSY; }
    pthread_mutex_unlock(&M);
    struct paw_state ps;
    if (paw_query(&ps) != EOK) return EIO;
    int s = iofunc_open_default(ctp, msg, handle, extra);
    if (s != EOK) return s;
    struct gocb *o = resmgr_ocb(ctp);
    pthread_mutex_lock(&M);
    client = o;
    /* R1/R5: only a press edge that happens after this open counts. Edges count presses and
     * releases. If the paw is held now, its press is edge ps.edges (too old) and the next press is
     * ps.edges + 2; if released, the next press is ps.edges + 1. Both pass ">= ps.edges + 1"; the
     * press already in progress does not. */
    o->min_edges = ps.edges + 1;
    st.opens_ok++;
    st.client_connected = 1;
    pthread_mutex_unlock(&M);
    logf_("client pid %d connected (paw %s)", ctp->info.pid, ps.held ? "held: waits for a new press" : "released");
    return EOK;
}

static int h_close_ocb(resmgr_context_t *ctp, void *reserved, struct gocb *o) {
    pthread_mutex_lock(&M);
    if (o == client) {
        end_session_locked(END_CLIENT);
        if (o->pend_rcvid) { MsgError(o->pend_rcvid, EBADF); o->pend_rcvid = 0; }
        client = NULL;
        st.client_connected = 0;
        logf_("client disconnected");
    }
    pthread_mutex_unlock(&M);
    return iofunc_close_ocb_default(ctp, reserved, &o->hdr);
}

static int h_read(resmgr_context_t *ctp, io_read_t *msg, struct gocb *o) {
    int s = iofunc_read_verify(ctp, msg, &o->hdr, NULL);
    if (s != EOK) return s;
    if ((msg->i.xtype & _IO_XTYPE_MASK) != _IO_XTYPE_NONE) return ENOSYS;
    size_t nbytes = msg->i.nbytes;
    if (nbytes < HW_FRAME_BYTES) return EINVAL;
    /* R4 at hand-over: ask the hardware before taking M. A release latched before this query
     * ends the session here even if the paw thread has not run yet, so undelivered frames are
     * wiped, not handed out. */
    struct paw_state hp;
    int hq = paw_query(&hp);
    pthread_mutex_lock(&M);
    if (o != client) { pthread_mutex_unlock(&M); return EBADF; }
#ifndef HOLDWELL_LEAKY
    if (session_active && (hq != EOK || !hp.held || hp.edges != session_edges))
        end_session_locked(END_HWCHECK);
#else
    (void)hq;
#endif
    if (o->pend_rcvid) { pthread_mutex_unlock(&M); return EBUSY; }
    if (o->eou_pending) {
        o->eou_pending = 0;
        pthread_mutex_unlock(&M);
        _IO_SET_READ_NBYTES(ctp, 0);
        return EOK;
    }
    if (session_active && session_edges >= o->min_edges && ring_count) {
        deliver_locked(o, ctp->rcvid, nbytes);
    } else if (o->hdr.ioflag & O_NONBLOCK) {
        pthread_mutex_unlock(&M);
        return EAGAIN;
    } else {
        o->pend_rcvid = ctp->rcvid;
        o->pend_nbytes = nbytes;
    }
    pthread_mutex_unlock(&M);
    return _RESMGR_NOREPLY;
}

static int h_unblock(resmgr_context_t *ctp, io_pulse_t *msg, struct gocb *o) {
    pthread_mutex_lock(&M);
    int r = msg->value.sival_int;
    if (o && o->pend_rcvid && (o->pend_rcvid == ctp->rcvid || o->pend_rcvid == r)) { MsgError(o->pend_rcvid, EINTR); o->pend_rcvid = 0; }
    pthread_mutex_unlock(&M);
    return _RESMGR_NOREPLY;
}

static int h_write(resmgr_context_t *ctp, io_write_t *msg, struct gocb *o) {
    (void)ctp; (void)msg; (void)o;
    return EBADF;
}

static int h_devctl(resmgr_context_t *ctp, io_devctl_t *msg, struct gocb *o) {
    int s = iofunc_devctl_default(ctp, msg, &o->hdr);
    if (s != _RESMGR_DEFAULT) return s;
    if (msg->i.dcmd != DCMD_PAWMIC_STATS) return ENOSYS;
    if (secpol_check_permission(&ctp->info, secpol_type_id(), perm_stats) != 0) return EPERM;
    struct pawmic_stats *out = _DEVCTL_DATA(msg->o);
    pthread_mutex_lock(&M);
    *out = st;
    pthread_mutex_unlock(&M);
    memset(&msg->o, 0, sizeof msg->o);
    msg->o.nbytes = sizeof *out;
    return _RESMGR_PTR(ctp, &msg->o, sizeof msg->o + sizeof *out);
}

/* The stats path is separate from the client path so a parent/operator tool can read counters
 * without being "the client" (the client path is exclusive). It requires 'pawmic stats'. */
static int h_open_stats(resmgr_context_t *ctp, io_open_t *msg, RESMGR_HANDLE_T *handle, void *extra) {
    if (secpol_check_permission(&ctp->info, secpol_type_id(), perm_stats) != 0) return EPERM;
    if ((msg->connect.ioflag & _IO_FLAG_WR) != 0) return EACCES;
    return iofunc_open_default(ctp, msg, handle, extra);
}
static int h_read_stats(resmgr_context_t *ctp, io_read_t *msg, struct gocb *o) {
    int s = iofunc_read_verify(ctp, msg, &o->hdr, NULL);
    if (s != EOK) return s;
    if (o->hdr.offset > 0) { _IO_SET_READ_NBYTES(ctp, 0); return EOK; }
    char buf[640];
    pthread_mutex_lock(&M);
    int n = snprintf(buf, sizeof buf,
        "presses %u\nsessions %u\nframes_captured %u\nframes_delivered %u\nframes_wiped_release %u\n"
        "frames_wiped_client %u\nframes_refused_late %u\nframes_overflow %u\nopens_ok %u\n"
        "opens_refused_perm %u\nopens_refused_busy %u\nmic_opens %u\nsession_active %u\npaw_held %u\nclient_connected %u\n",
        st.presses, st.sessions, st.frames_captured, st.frames_delivered, st.frames_wiped_release,
        st.frames_wiped_client, st.frames_refused_late, st.frames_overflow, st.opens_ok,
        st.opens_refused_perm, st.opens_refused_busy, st.mic_opens, st.session_active, st.paw_held, st.client_connected);
    pthread_mutex_unlock(&M);
    if ((size_t)n > msg->i.nbytes) n = (int)msg->i.nbytes;
    o->hdr.offset += n;
    MsgReply(ctp->rcvid, n, buf, n);
    return _RESMGR_NOREPLY;
}

int main(int argc, char **argv) {
    int opt;
    while ((opt = getopt(argc, argv, "m:p:l:n:d:r:S:")) != -1) {
        switch (opt) {
        case 'm': mic_path = optarg; break;
        case 'p': paw_path = optarg; break;
        case 'l': led_path = optarg; break;
        case 'n': my_path = optarg; break;
        case 'd': debounce_ms = atoi(optarg); break;
        case 'r': ring_frames = atoi(optarg); break;
        case 'S': policy_file = optarg; break;
        default:
            fprintf(stderr, "usage: pawgate [-m mic] [-p paw] [-l led] [-n path] [-d debounce_ms] [-r ring_frames] [-S policy_file]\n");
            return 2;
        }
    }
    if (ring_frames < 1 || ring_frames > RING_MAX) ring_frames = 25;
    signal(SIGPIPE, SIG_IGN);

    /* -S: fail closed without the security policy. Without a policy, libsecpol's permission checks
     * fall back to "root may", so a gate started without its policy would still serve. With -S the
     * gate needs the policy file to open AND to be running as the type that file gives it (which
     * only happens once the policy has been pushed). Otherwise it never attaches /dev/pawmic and
     * waits (not exits, so the supervisor doesn't restart it in a loop). */
    if (policy_file) {
        secpol_file_t *pf = secpol_open(policy_file, SECPOL_USE_AS_DEFAULT);
        uint32_t want = pf ? secpol_get_type_id(pf, "pawgate_t") : SECPOL_INVALID_TYPE;
        if (!pf || want == SECPOL_INVALID_TYPE || secpol_type_id() != want) {
            logf_("FAIL-CLOSED: security policy %s %s: not serving %s", policy_file,
                  !pf ? "cannot be opened" : want == SECPOL_INVALID_TYPE ? "has no pawgate_t" : "is not in force (not running as pawgate_t)",
                  my_path);
            for (;;) pause();
        }
        logf_("security policy %s in force (running as pawgate_t)", policy_file);
    }

    /* Custom permissions. With a policy loaded the check uses the policy; with none, libsecpol
     * falls back to "client must be root" (or SECPOL_* env gids). */
    perm_listen = secpol_get_permission(NULL, "pawmic", "listen", 0);
    perm_stats  = secpol_get_permission(NULL, "pawmic", "stats", 0);
    if (!perm_listen || !perm_stats) {   /* with flags 0 this only fails on ENOMEM/EINVAL/ENOENT */
        logf_("cannot get pawmic permissions (%s): exiting fail-closed", strerror(errno));
        return 1;
    }

    paw_fd   = open(paw_path, O_RDONLY);
    paw_q_fd = open(paw_path, O_RDONLY);
    led_fd   = open(led_path, O_WRONLY);
    if (paw_fd < 0 || paw_q_fd < 0 || led_fd < 0) {
        logf_("cannot open board devices (paw %s, led %s): %s", paw_path, led_path, strerror(errno));
        return 1;
    }
    /* R2 under a crash: if this process is killed, the kernel closes its descriptors. We keep the LED
     * on a high descriptor so the mic (always a low one) is released before the LED handle; the
     * verifier's C5 check confirms the order on every gate-kill test instead of trusting this note. */
    if (dup2(led_fd, 200) == 200) { close(led_fd); led_fd = 200; }
    led_set(0);

    dispatch_t *dpp = dispatch_create_channel(-1, DISPATCH_FLAG_NOLOCK);
    if (!dpp) { perror("dispatch_create"); return 1; }
    static resmgr_connect_funcs_t cf, cf_stats;
    static resmgr_io_funcs_t iof, iof_stats;
    iofunc_func_init(_RESMGR_CONNECT_NFUNCS, &cf, _RESMGR_IO_NFUNCS, &iof);
    cf.open = h_open;
    iof.read = h_read; iof.write = h_write; iof.devctl = h_devctl;
    iof.close_ocb = h_close_ocb; iof.unblock = h_unblock;
    iofunc_func_init(_RESMGR_CONNECT_NFUNCS, &cf_stats, _RESMGR_IO_NFUNCS, &iof_stats);
    cf_stats.open = h_open_stats;
    iof_stats.read = h_read_stats; iof_stats.write = h_write; iof_stats.devctl = h_devctl;

    resmgr_attr_t ra = { .nparts_max = 2, .msg_max_size = 2048 };
    iofunc_attr_init(&attr, S_IFCHR | hw_mode(0400), NULL, NULL);
    attr.mount = &mountpoint;
    if (secpol_resmgr_attach(NULL, dpp, &ra, my_path, _FTYPE_ANY, 0, &cf, &iof, &attr, NULL) == -1) {
        logf_("attach %s: %s", my_path, strerror(errno)); return 1;
    }
    static iofunc_attr_t attr_stats;
    iofunc_attr_init(&attr_stats, S_IFREG | 0444, NULL, NULL);
    attr_stats.mount = &mountpoint;
    char spath[128];
    snprintf(spath, sizeof spath, "%s-stats", my_path);
    if (secpol_resmgr_attach(NULL, dpp, &ra, spath, _FTYPE_ANY, 0, &cf_stats, &iof_stats, &attr_stats, NULL) == -1) {
        logf_("attach %s: %s", spath, strerror(errno)); return 1;
    }

    pthread_t t1, t2;
    pthread_create(&t1, NULL, paw_thread, NULL);
    pthread_create(&t2, NULL, capture_thread, NULL);
    logf_("up: serving %s (mic %s, paw %s, led %s, debounce %d ms, ring %d frames)", my_path, mic_path, paw_path, led_path, debounce_ms, ring_frames);

    dispatch_context_t *ctp = dispatch_context_alloc(dpp);
    for (;;) {
        dispatch_context_t *c = dispatch_block(ctp);
        if (!c) { if (errno == EINTR) continue; perror("dispatch_block"); return 1; }
        ctp = c;
        dispatch_handler(ctp);
    }
}
