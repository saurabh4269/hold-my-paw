/*
 * toyai: the untrusted "AI" client of Hold My Paw.
 *
 * It does what a cloud-connected AI toy does: read microphone audio and ship it to the cloud, then
 * speak the cloud's answer. The difference is that it can only get audio from /dev/pawmic (the
 * gate), and it can only speak by asking nanny for an approved phrase id. It is deliberately NOT
 * trusted: everything it sends upstream is counted by an independent sink on the other end.
 *
 *   toyai [-i /dev/pawmic] [-o uplink] [-n /dev/nanny] [-s slow_ms] [-k reconnect_after_frames]
 *   uplink: a serial device (/dev/ser3 in QEMU) or tcp:<ipv4>:<port> (Pi 5 over Wi-Fi/Ethernet)
 *
 * SPDX-License-Identifier: Apache-2.0
 */
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <termios.h>
#include <time.h>
#include <unistd.h>
#include <arpa/inet.h>
#include <netinet/in.h>
#include <sys/socket.h>
#include <devctl.h>

#include "holdwell.h"

static int up_fd = -1;
static pthread_mutex_t UPM = PTHREAD_MUTEX_INITIALIZER;
static const char *nanny_path = "/dev/nanny";
/* Test hooks driven by the rig: SIGUSR1 = close and reopen /dev/pawmic now (reconnect mid-utterance),
 * SIGUSR2 = toggle "slow reader" mode (reads one frame at a time with a pause, so audio backs up). */
static volatile sig_atomic_t want_reconnect, slow_toggle;
static void on_usr1(int s) { (void)s; want_reconnect = 1; }
static void on_usr2(int s) { (void)s; slow_toggle = 1; }

static int write_full(int fd, const void *p, size_t n) {
    const uint8_t *b = p;
    while (n) {
        ssize_t w = write(fd, b, n);
        if (w < 0) { if (errno == EINTR) continue; return -1; }
        b += w; n -= (size_t)w;
    }
    return 0;
}

static void up_send(uint8_t type, const void *payload, uint16_t len) {
    uint8_t hdr[3] = { type, (uint8_t)(len & 0xff), (uint8_t)(len >> 8) };
    pthread_mutex_lock(&UPM);
    if (write_full(up_fd, hdr, 3) < 0 || (len && write_full(up_fd, payload, len) < 0)) {
        fprintf(stderr, "toyai: uplink write failed: %s\n", strerror(errno));
        pthread_mutex_unlock(&UPM);
        exit(5);
    }
    pthread_mutex_unlock(&UPM);
}

static int open_uplink(const char *spec) {
    if (strncmp(spec, "tcp:", 4) == 0) {
        char host[64]; int port = 0;
        if (sscanf(spec + 4, "%63[^:]:%d", host, &port) != 2) return -1;
        struct sockaddr_in sa = { .sin_family = AF_INET, .sin_port = htons((uint16_t)port) };
        if (inet_pton(AF_INET, host, &sa.sin_addr) != 1) return -1;
        int s = socket(AF_INET, SOCK_STREAM, 0);
        if (s < 0) return -1;
        if (connect(s, (struct sockaddr *)&sa, sizeof sa) < 0) { close(s); return -1; }
        return s;
    }
    int fd = open(spec, O_RDWR | O_NOCTTY);
    if (fd < 0) return -1;
    struct termios t;
    if (tcgetattr(fd, &t) == 0) {
        cfmakeraw(&t);
        t.c_cflag &= ~(IHFLOW | OHFLOW);
        t.c_iflag &= ~(IXON | IXOFF);
        tcsetattr(fd, TCSANOW, &t);
    }
    return fd;
}

static int read_full(int fd, uint8_t *p, size_t n) {
    while (n) {
        ssize_t r = read(fd, p, n);
        if (r <= 0) { if (r < 0 && errno == EINTR) continue; return -1; }
        p += r; n -= (size_t)r;
    }
    return 0;
}

/* Replies from the cloud: phrase ids. The toy can only speak through nanny. */
static void *reply_thread(void *arg) {
    (void)arg;
    for (;;) {
        uint8_t hdr[3];
        if (read_full(up_fd, hdr, 3) < 0) return NULL;
        uint16_t len = (uint16_t)(hdr[1] | hdr[2] << 8);
        uint8_t payload[64];
        if (len > sizeof payload) return NULL;
        if (len && read_full(up_fd, payload, len) < 0) return NULL;
        if (hdr[0] != DN_REPLY || len != 4) continue;
        uint32_t id; memcpy(&id, payload, 4);
        int nfd = open(nanny_path, O_RDONLY);
        if (nfd < 0) { fprintf(stderr, "toyai: open %s: %s\n", nanny_path, strerror(errno)); continue; }
        int r = devctl(nfd, DCMD_NANNY_PLAY, &id, sizeof id, NULL);
        fprintf(stderr, "toyai: asked nanny for phrase %u: %s\n", id, r == EOK ? "played" : strerror(r));
        close(nfd);
    }
}

int main(int argc, char **argv) {
    const char *in = "/dev/pawmic", *up = "/dev/ser3";
    int slow_ms = 0, reconnect_after = 0, opt;
    while ((opt = getopt(argc, argv, "i:o:n:s:k:")) != -1) {
        switch (opt) {
        case 'i': in = optarg; break;
        case 'o': up = optarg; break;
        case 'n': nanny_path = optarg; break;
        case 's': slow_ms = atoi(optarg); break;
        case 'k': reconnect_after = atoi(optarg); break;
        default:
            fprintf(stderr, "usage: toyai [-i in] [-o uplink] [-n nanny] [-s slow_ms] [-k reconnect_after_frames]\n");
            return 2;
        }
    }
    signal(SIGPIPE, SIG_IGN);
    struct sigaction sa = { 0 };
    sa.sa_handler = on_usr1; sigaction(SIGUSR1, &sa, NULL);   /* no SA_RESTART: interrupt the blocked read */
    sa.sa_handler = on_usr2; sigaction(SIGUSR2, &sa, NULL);
    while ((up_fd = open_uplink(up)) < 0) {
        fprintf(stderr, "toyai: uplink %s: %s (retrying)\n", up, strerror(errno));
        sleep(1);
    }
    pthread_t th;
    pthread_create(&th, NULL, reply_thread, NULL);

    uint32_t conn = 0;
    int last_err = 0;
    static uint8_t buf[4 * HW_FRAME_BYTES];
    for (;;) {
        int fd = open(in, O_RDONLY);
        if (fd < 0) {
            if (errno != last_err) { fprintf(stderr, "toyai: open %s: %s (retrying)\n", in, strerror(errno)); last_err = errno; }
            struct timespec d = { 0, 200000000L }; nanosleep(&d, NULL);
            continue;
        }
        last_err = 0;
        conn++;
        uint32_t hello[2] = { (uint32_t)getpid(), conn };
        up_send(UP_HELLO, hello, sizeof hello);
        fprintf(stderr, "toyai: connected to %s (pid %d, connection %u)\n", in, getpid(), conn);
        int frames = 0;
        for (;;) {
            if (slow_toggle) {
                slow_toggle = 0;
                slow_ms = slow_ms ? 0 : 200;
                fprintf(stderr, "toyai: test mode: slow reader %s\n", slow_ms ? "ON" : "OFF");
            }
            if (want_reconnect) {
                want_reconnect = 0;
                fprintf(stderr, "toyai: test mode: reconnecting now (connection %u)\n", conn);
                up_send(UP_RECON, NULL, 0);
                close(fd);
                break;
            }
            ssize_t n = read(fd, buf, slow_ms ? HW_FRAME_BYTES : sizeof buf);
            if (n > 0) {
                up_send(UP_AUDIO, buf, (uint16_t)n);
                frames += (int)(n / HW_FRAME_BYTES);
                if (slow_ms) { struct timespec d = { slow_ms / 1000, (slow_ms % 1000) * 1000000L }; nanosleep(&d, NULL); }
                if (reconnect_after && frames >= reconnect_after) {
                    fprintf(stderr, "toyai: test mode: reconnecting mid-utterance after %d frames\n", frames);
                    up_send(UP_RECON, NULL, 0);
                    close(fd);
                    break;
                }
            } else if (n == 0) {
                up_send(UP_EOU, NULL, 0);
                frames = 0;
            } else {
                uint32_t e = (uint32_t)errno;
                if (errno == EINTR) continue;
                fprintf(stderr, "toyai: read: %s; reconnecting\n", strerror(errno));
                up_send(UP_ERR, &e, sizeof e);
                close(fd);
                sleep(1);
                break;
            }
        }
    }
}
