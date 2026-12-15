/*
 * sndmic: plan-A microphone bridge for the Raspberry Pi 5 (USB Audio Class mic through io-snd).
 *
 * Serves /dev/mic0 with exactly the semantics of boardsim's mic, so pawgate does not change:
 * one opener at a time, read() returns whole 20 ms frames of 8 kHz s16le mono, opening starts a
 * fresh capture (no audio from before the open), closing stops the PCM device.
 * The PCM device is opened ONLY while /dev/mic0 is open, i.e. only during a paw session.
 * The security policy lets only pawgate_t connect to /dev/mic0 and only sndmic_t connect to io-snd.
 *
 * Build ON THE PI (QNX 8 audio is a separate package, not in our SDP 8.0.0 tree):
 *     apk add qnx-alsa-dev
 *     cc -O2 -Isrc/include src/sndmic/sndmic.c -o sndmic -lasound -lsecpol
 * The code uses only ALSA calls that QNX 8's SALSA libasound is reported to provide
 * (research/usb-audio-pi5.md): snd_pcm_open, snd_pcm_set_params, snd_pcm_readi, snd_pcm_recover,
 * snd_pcm_drop, snd_pcm_close, snd_strerror. On our Mac it is compile-checked against
 * src/sndmic/alsa_stub.h (declarations only), never linked.
 *
 *   sndmic [-d device(default "default")] [-r capture_rate(8000)] [-c channels(1)] [-p /dev/mic0]
 * If the device cannot capture at 8 kHz, use -r 48000 (decimated by 6) or -r 16000 (by 2).
 *
 * SPDX-License-Identifier: Apache-2.0
 */
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <sys/neutrino.h>
#include <sys/iofunc.h>
#include <sys/dispatch.h>
#include <secpol/secpol.h>
#ifdef SNDMIC_STUB
#include "alsa_stub.h"
#else
#include <alsa/asoundlib.h>
#endif
#include "holdwell.h"

#define FIFO_FRAMES 32
static pthread_mutex_t G = PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t  CV = PTHREAD_COND_INITIALIZER;
static const char *dev = "default";
static unsigned rate = 8000, channels = 1;
static int opened;               /* /dev/mic0 has an opener */
static uint32_t generation;      /* bumps on every open/close so the capture thread restarts cleanly */
static int pend_rcvid; static size_t pend_nbytes;
static int16_t fifo[FIFO_FRAMES][HW_FRAME_SAMPLES];
static int head, count;

static void deliver_locked(int rcvid, size_t nbytes) {
    static int16_t out[FIFO_FRAMES * HW_FRAME_SAMPLES];
    int k = (int)(nbytes / HW_FRAME_BYTES);
    if (k > count) k = count;
    for (int i = 0; i < k; i++) memcpy(out + i * HW_FRAME_SAMPLES, fifo[(head + i) % FIFO_FRAMES], HW_FRAME_BYTES);
    head = (head + k) % FIFO_FRAMES; count -= k;
    pend_rcvid = 0;
    MsgReply(rcvid, k * HW_FRAME_BYTES, out, k * HW_FRAME_BYTES);
    memset(out, 0, (size_t)k * HW_FRAME_BYTES);
}

static void *capture_thread(void *arg) {
    (void)arg;
    unsigned dec = rate / HW_RATE;
    size_t in_frames = (size_t)HW_FRAME_SAMPLES * dec;
    int16_t *in = calloc(in_frames * channels, sizeof *in);
    for (;;) {
        pthread_mutex_lock(&G);
        while (!opened) pthread_cond_wait(&CV, &G);
        uint32_t gen = generation;
        pthread_mutex_unlock(&G);

        snd_pcm_t *pcm = NULL;
        int e = snd_pcm_open(&pcm, dev, SND_PCM_STREAM_CAPTURE, 0);
        if (e >= 0) e = snd_pcm_set_params(pcm, SND_PCM_FORMAT_S16_LE, SND_PCM_ACCESS_RW_INTERLEAVED, channels, rate, 1, 100000);
        if (e < 0) {
            fprintf(stderr, "sndmic: %s: %s\n", dev, snd_strerror(e));
            if (pcm) snd_pcm_close(pcm);
            sleep(1);
            continue;
        }
        fprintf(stderr, "sndmic: capture started (%s, %u Hz, %u ch)\n", dev, rate, channels);
        for (;;) {
            snd_pcm_sframes_t n = snd_pcm_readi(pcm, in, in_frames);
            if (n < 0) { if (snd_pcm_recover(pcm, (int)n, 1) < 0) break; continue; }
            if ((size_t)n != in_frames) continue;
            int16_t fr[HW_FRAME_SAMPLES];
            for (int i = 0; i < HW_FRAME_SAMPLES; i++) {           /* channel 0, boxcar decimation */
                int32_t acc = 0;
                for (unsigned j = 0; j < dec; j++) acc += in[(i * dec + j) * channels];
                fr[i] = (int16_t)(acc / (int32_t)dec);
            }
            pthread_mutex_lock(&G);
            if (!opened || generation != gen) { pthread_mutex_unlock(&G); break; }
            if (count == FIFO_FRAMES) { head = (head + 1) % FIFO_FRAMES; count--; }
            memcpy(fifo[(head + count) % FIFO_FRAMES], fr, sizeof fr);
            count++;
            if (pend_rcvid) deliver_locked(pend_rcvid, pend_nbytes);
            pthread_mutex_unlock(&G);
        }
        snd_pcm_drop(pcm);
        snd_pcm_close(pcm);
        memset(in, 0, in_frames * channels * sizeof *in);
        fprintf(stderr, "sndmic: capture stopped\n");
    }
    return NULL;
}

static int h_open(resmgr_context_t *ctp, io_open_t *msg, RESMGR_HANDLE_T *handle, void *extra) {
    if ((msg->connect.ioflag & _IO_FLAG_WR) != 0) return EACCES;
    if ((msg->connect.ioflag & _IO_FLAG_RD) == 0) return iofunc_open_default(ctp, msg, handle, extra);
    pthread_mutex_lock(&G);
    if (opened) { pthread_mutex_unlock(&G); return EBUSY; }
    pthread_mutex_unlock(&G);
    int s = iofunc_open_default(ctp, msg, handle, extra);
    if (s != EOK) return s;
    pthread_mutex_lock(&G);
    opened = 1; generation++; head = count = 0;
    pthread_cond_broadcast(&CV);
    pthread_mutex_unlock(&G);
    return EOK;
}

static int h_close_ocb(resmgr_context_t *ctp, void *reserved, RESMGR_OCB_T *ocb) {
    if (ocb->ioflag & _IO_FLAG_RD) {
        pthread_mutex_lock(&G);
        opened = 0; generation++; head = count = 0; pend_rcvid = 0;
        memset(fifo, 0, sizeof fifo);
        pthread_mutex_unlock(&G);
    }
    return iofunc_close_ocb_default(ctp, reserved, ocb);
}

static int h_read(resmgr_context_t *ctp, io_read_t *msg, RESMGR_OCB_T *ocb) {
    int s = iofunc_read_verify(ctp, msg, ocb, NULL);
    if (s != EOK) return s;
    if (msg->i.nbytes < HW_FRAME_BYTES) return EINVAL;
    pthread_mutex_lock(&G);
    if (pend_rcvid) { pthread_mutex_unlock(&G); return EBUSY; }
    if (count) deliver_locked(ctp->rcvid, msg->i.nbytes);
    else if (ocb->ioflag & O_NONBLOCK) { pthread_mutex_unlock(&G); return EAGAIN; }
    else { pend_rcvid = ctp->rcvid; pend_nbytes = msg->i.nbytes; }
    pthread_mutex_unlock(&G);
    return _RESMGR_NOREPLY;
}

static int h_unblock(resmgr_context_t *ctp, io_pulse_t *msg, RESMGR_OCB_T *ocb) {
    (void)ocb;
    pthread_mutex_lock(&G);
    if (pend_rcvid && (pend_rcvid == ctp->rcvid || pend_rcvid == msg->value.sival_int)) { MsgError(pend_rcvid, EINTR); pend_rcvid = 0; }
    pthread_mutex_unlock(&G);
    return _RESMGR_NOREPLY;
}

int main(int argc, char **argv) {
    const char *path = "/dev/mic0";
    int opt;
    while ((opt = getopt(argc, argv, "d:r:c:p:")) != -1) {
        switch (opt) {
        case 'd': dev = optarg; break;
        case 'r': rate = (unsigned)atoi(optarg); break;
        case 'c': channels = (unsigned)atoi(optarg); break;
        case 'p': path = optarg; break;
        default: fprintf(stderr, "usage: sndmic [-d pcm] [-r rate] [-c channels] [-p path]\n"); return 2;
        }
    }
    if (rate % HW_RATE || channels < 1) { fprintf(stderr, "sndmic: rate must be a multiple of %d\n", HW_RATE); return 2; }
    dispatch_t *dpp = dispatch_create_channel(-1, DISPATCH_FLAG_NOLOCK);
    static resmgr_connect_funcs_t cf; static resmgr_io_funcs_t iof; static iofunc_attr_t attr;
    iofunc_func_init(_RESMGR_CONNECT_NFUNCS, &cf, _RESMGR_IO_NFUNCS, &iof);
    cf.open = h_open; iof.read = h_read; iof.close_ocb = h_close_ocb; iof.unblock = h_unblock;
    iofunc_attr_init(&attr, S_IFCHR | hw_mode(0400), NULL, NULL);
    resmgr_attr_t ra = { .nparts_max = 1, .msg_max_size = 1024 };
    if (!dpp || secpol_resmgr_attach(NULL, dpp, &ra, path, _FTYPE_ANY, 0, &cf, &iof, &attr, NULL) == -1) {
        fprintf(stderr, "sndmic: attach %s: %s\n", path, strerror(errno)); return 1;
    }
    pthread_t th; pthread_create(&th, NULL, capture_thread, NULL);
    fprintf(stderr, "sndmic: up: %s -> %s (%u Hz, %u ch, PCM opened only while %s is open)\n", dev, path, rate, channels, path);
    dispatch_context_t *ctp = dispatch_context_alloc(dpp);
    for (;;) {
        dispatch_context_t *c = dispatch_block(ctp);
        if (!c) { if (errno == EINTR) continue; return 1; }
        ctp = c;
        dispatch_handler(ctp);
    }
}
