/*
 * fakegpio: a QEMU stand-in for the Raspberry Pi's rpi_gpio text interface, so the board driver's
 * Pi GPIO back end (boardsim -G) runs under the same tests in QEMU.
 *
 * Serves /dev/gpio/0 .. /dev/gpio/27. Like rpi_gpio's shell interface:
 *   write "in" | "out" | "on" | "off"     (on/off set the pin level)
 *   read  -> "0\n" or "1\n"
 * In the simulation anyone allowed to write may set a pin level (the test "finger" drives the paw
 * pin this way); the security policy decides who is allowed.
 *
 * SPDX-License-Identifier: Apache-2.0
 */
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <sys/iofunc.h>
#include <sys/dispatch.h>
#include <secpol/secpol.h>

#define NPINS 28
static iofunc_attr_t pins[NPINS];
static int level[NPINS];

static int h_read(resmgr_context_t *ctp, io_read_t *msg, RESMGR_OCB_T *ocb) {
    int s = iofunc_read_verify(ctp, msg, ocb, NULL);
    if (s != EOK) return s;
    int pin = (int)((iofunc_attr_t *)ocb->attr - pins);
    char b[3] = { level[pin] ? '1' : '0', '\n', 0 };
    size_t n = 2;
    if (ocb->offset >= (off_t)n) { _IO_SET_READ_NBYTES(ctp, 0); return EOK; }
    n -= (size_t)ocb->offset;
    if (n > msg->i.nbytes) n = msg->i.nbytes;
    MsgReply(ctp->rcvid, (long)n, b + ocb->offset, n);
    ocb->offset += (off_t)n;
    return _RESMGR_NOREPLY;
}

static int h_write(resmgr_context_t *ctp, io_write_t *msg, RESMGR_OCB_T *ocb) {
    int s = iofunc_write_verify(ctp, msg, ocb, NULL);
    if (s != EOK) return s;
    int pin = (int)((iofunc_attr_t *)ocb->attr - pins);
    char b[16] = { 0 };
    size_t n = _IO_WRITE_GET_NBYTES(msg);
    size_t c = n < sizeof b - 1 ? n : sizeof b - 1;
    if (resmgr_msgread(ctp, b, c, sizeof msg->i) < 0) return EFAULT;
    if (!strncmp(b, "on", 2) || b[0] == '1') level[pin] = 1;
    else if (!strncmp(b, "off", 3) || b[0] == '0') level[pin] = 0;
    else if (strncmp(b, "in", 2) && strncmp(b, "out", 3)) return EINVAL;
    _IO_SET_WRITE_NBYTES(ctp, n);
    return EOK;
}

int main(int argc, char **argv) {
    const char *dir = argc > 1 ? argv[1] : "/dev/gpio";
    dispatch_t *dpp = dispatch_create_channel(-1, 0);
    static resmgr_connect_funcs_t cf; static resmgr_io_funcs_t iof;
    iofunc_func_init(_RESMGR_CONNECT_NFUNCS, &cf, _RESMGR_IO_NFUNCS, &iof);
    iof.read = h_read; iof.write = h_write;
    resmgr_attr_t ra = { .nparts_max = 1, .msg_max_size = 256 };
    for (int i = 0; i < NPINS; i++) {
        char p[64]; snprintf(p, sizeof p, "%s/%d", dir, i);
        iofunc_attr_init(&pins[i], S_IFCHR | 0666, NULL, NULL);
        level[i] = 1;   /* pulled up */
        if (!dpp || secpol_resmgr_attach(NULL, dpp, &ra, p, _FTYPE_ANY, 0, &cf, &iof, &pins[i], NULL) == -1) {
            fprintf(stderr, "fakegpio: attach %s: %s\n", p, strerror(errno)); return 1;
        }
    }
    fprintf(stderr, "fakegpio: up (%s/0..%d, rpi_gpio text interface)\n", dir, NPINS - 1);
    dispatch_context_t *ctp = dispatch_context_alloc(dpp);
    for (;;) {
        dispatch_context_t *c = dispatch_block(ctp);
        if (!c) { if (errno == EINTR) continue; return 1; }
        ctp = c;
        dispatch_handler(ctp);
    }
}
