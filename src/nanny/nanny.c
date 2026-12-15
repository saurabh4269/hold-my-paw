/*
 * nanny: the only process allowed to drive Hold My Paw's speaker.
 *
 * It loads an approved phrase set from a read-only directory at startup (NN.pcm, 8 kHz s16le mono)
 * and exposes /dev/nanny with exactly one operation: devctl(DCMD_NANNY_PLAY, id). There is no
 * write path, so the AI client cannot make the toy say arbitrary audio; it can only pick an id.
 * Playing requires the custom secpol permission "nanny play".
 *
 * Scope note: this proves the speaker only ever emits pre-approved audio. It does NOT judge
 * whether the AI chose a suitable phrase; that would be a different (moderation) claim.
 *
 * SPDX-License-Identifier: Apache-2.0
 */
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <sys/stat.h>
#include <sys/iofunc.h>
#include <sys/dispatch.h>
#include <secpol/secpol.h>

#include "holdwell.h"

struct phrase { uint8_t *pcm; size_t len; uint32_t hash; };
static struct phrase phrases[NANNY_MAX_PHRASES];
static const char *spk_path = "/dev/spk0";
static secpol_permission_t *perm_play;
static unsigned plays, refused;

static int h_open(resmgr_context_t *ctp, io_open_t *msg, RESMGR_HANDLE_T *handle, void *extra) {
    if ((msg->connect.ioflag & _IO_FLAG_WR) != 0) return EACCES;   /* no raw audio in, ever */
    return iofunc_open_default(ctp, msg, handle, extra);
}

static int h_write(resmgr_context_t *ctp, io_write_t *msg, RESMGR_OCB_T *ocb) {
    (void)ctp; (void)msg; (void)ocb;
    return EBADF;
}

static int h_devctl(resmgr_context_t *ctp, io_devctl_t *msg, RESMGR_OCB_T *ocb) {
    int s = iofunc_devctl_default(ctp, msg, ocb);
    if (s != _RESMGR_DEFAULT) return s;
    if (msg->i.dcmd != DCMD_NANNY_PLAY) return ENOSYS;
    if (secpol_check_permission(&ctp->info, secpol_type_id(), perm_play) != 0) { refused++; return EPERM; }
    if (msg->i.nbytes < sizeof(uint32_t)) return EINVAL;
    uint32_t id;
    memcpy(&id, _DEVCTL_DATA(msg->i), sizeof id);
    if (id >= NANNY_MAX_PHRASES || !phrases[id].pcm) {
        refused++;
        fprintf(stderr, "nanny: refused phrase id %u (not in the approved set)\n", id);
        return EINVAL;
    }
    int fd = open(spk_path, O_WRONLY);
    if (fd < 0) { fprintf(stderr, "nanny: open %s: %s\n", spk_path, strerror(errno)); return EIO; }
    ssize_t w = write(fd, phrases[id].pcm, phrases[id].len);
    close(fd);
    if (w != (ssize_t)phrases[id].len) return EIO;
    plays++;
    fprintf(stderr, "nanny: played approved phrase %u (%zu bytes, fnv %08x)\n", id, phrases[id].len, phrases[id].hash);
    memset(&msg->o, 0, sizeof msg->o);
    return _RESMGR_PTR(ctp, &msg->o, sizeof msg->o);
}

int main(int argc, char **argv) {
    const char *dir = "/proc/boot/phrases", *path = "/dev/nanny";
    int opt;
    while ((opt = getopt(argc, argv, "s:d:n:")) != -1) {
        switch (opt) {
        case 's': spk_path = optarg; break;
        case 'd': dir = optarg; break;
        case 'n': path = optarg; break;
        default: fprintf(stderr, "usage: nanny [-s speaker] [-d phrase_dir] [-n path]\n"); return 2;
        }
    }
    int loaded = 0;
    for (int i = 0; i < NANNY_MAX_PHRASES; i++) {
        char fn[256];
        snprintf(fn, sizeof fn, "%s/%02d.pcm", dir, i);
        int fd = open(fn, O_RDONLY);
        if (fd < 0) continue;
        struct stat sb;
        if (fstat(fd, &sb) == 0 && sb.st_size > 0 && sb.st_size < 4 * 1024 * 1024) {
            phrases[i].len = (size_t)sb.st_size;
            phrases[i].pcm = malloc(phrases[i].len);
            if (phrases[i].pcm && read(fd, phrases[i].pcm, phrases[i].len) == (ssize_t)phrases[i].len) {
                phrases[i].hash = hw_fnv1a(HW_FNV_INIT, phrases[i].pcm, phrases[i].len);
                fprintf(stderr, "nanny: approved phrase %02d: %zu bytes fnv %08x\n", i, phrases[i].len, phrases[i].hash);
                loaded++;
            } else { free(phrases[i].pcm); phrases[i].pcm = NULL; }
        }
        close(fd);
    }
    if (!loaded) { fprintf(stderr, "nanny: no phrases in %s\n", dir); return 1; }
    perm_play = secpol_get_permission(NULL, "nanny", "play", 0);
    if (!perm_play) { fprintf(stderr, "nanny: cannot get 'nanny play' permission: exiting fail-closed\n"); return 1; }

    dispatch_t *dpp = dispatch_create_channel(-1, DISPATCH_FLAG_NOLOCK);
    if (!dpp) { perror("dispatch_create"); return 1; }
    static resmgr_connect_funcs_t cf;
    static resmgr_io_funcs_t iof;
    static iofunc_attr_t attr;
    iofunc_func_init(_RESMGR_CONNECT_NFUNCS, &cf, _RESMGR_IO_NFUNCS, &iof);
    cf.open = h_open;
    iof.devctl = h_devctl;
    iof.write = h_write;
    iofunc_attr_init(&attr, S_IFCHR | hw_mode(0444), NULL, NULL);
    resmgr_attr_t ra = { .nparts_max = 1, .msg_max_size = 1024 };
    if (secpol_resmgr_attach(NULL, dpp, &ra, path, _FTYPE_ANY, 0, &cf, &iof, &attr, NULL) == -1) {
        fprintf(stderr, "nanny: attach %s: %s\n", path, strerror(errno)); return 1;
    }
    fprintf(stderr, "nanny: up: %d approved phrases, speaker %s\n", loaded, spk_path);
    dispatch_context_t *ctp = dispatch_context_alloc(dpp);
    for (;;) {
        dispatch_context_t *c = dispatch_block(ctp);
        if (!c) { if (errno == EINTR) continue; return 1; }
        ctp = c;
        dispatch_handler(ctp);
    }
}
