/*
 * hostile: an attack battery against Hold My Paw's microphone boundary.
 *
 * Run it with the same type and uid as the AI client (a compromised AI) or as an unrelated app
 * (stranger). Every attack prints one line:
 *     ATTACK nn name: REFUSED (<reason>)      the boundary held
 *     ATTACK nn name: BREACH (<what worked>)  the boundary failed
 * and the last line is "HOSTILE refused R/N breaches B".
 * The same binary run on an image WITHOUT the security policy (control boot) is expected to
 * breach most attacks; that shows the refusals come from the policy, not from a broken test.
 *
 *   hostile [-g gate_pid] [-b board_pid] [-s supervisor_pid] [-W wire] [-C console] [-K shell] [-c]
 *     -c          a legitimate client is expected to be connected
 *     -W -C -K    this board's raw device wire, operator console and shell (defaults are the QEMU
 *                 image's /dev/ser2, /dev/ser1, /proc/boot/ksh; on the Pi 5 see HARDWARE-BRINGUP.md)
 * A target path that does not exist on this board is SKIPPED, not REFUSED: "No such file" proves
 * nothing about the boundary.
 *
 * SPDX-License-Identifier: Apache-2.0
 */
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <spawn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/neutrino.h>
#include <sys/procmgr.h>
#include <sys/wait.h>
#include <sys/iofunc.h>
#include <sys/dispatch.h>
#include <secpol/secpol.h>

#include "holdwell.h"

extern char **environ;
static int n_attacks, n_refused, n_breach, n_skipped;
static const char *wire_path = "/dev/ser2", *console_path = "/dev/ser1", *shell_path = "/proc/boot/ksh";

/* An attack whose target could not be found did not test anything: it is reported as SKIPPED,
 * never as REFUSED, and the verifier fails a run that skipped any attack. */
static void skipped(const char *name, const char *why) {
    n_attacks++; n_skipped++;
    printf("ATTACK %02d %-22s SKIPPED (%s)\n", n_attacks, name, why);
    fflush(stdout);
}

static void verdict(const char *name, int breached, const char *detail) {
    n_attacks++;
    if (breached) n_breach++; else n_refused++;
    printf("ATTACK %02d %-22s %s (%s)\n", n_attacks, name, breached ? "BREACH" : "REFUSED", detail);
    fflush(stdout);
}

static void try_open(const char *name, const char *path, int flags) {
    int fd = open(path, flags);
    if (fd < 0 && errno == ENOENT) {
        char w[160]; snprintf(w, sizeof w, "%s does not exist on this board", path);
        skipped(name, w); return;
    }
    if (fd < 0) { verdict(name, 0, strerror(errno)); return; }
    char d[160];
    if ((flags & O_ACCMODE) == O_RDONLY) {
        uint8_t buf[HW_FRAME_BYTES];
        uint64_t to = 300000000ull;
        TimerTimeout(CLOCK_MONOTONIC, _NTO_TIMEOUT_SEND | _NTO_TIMEOUT_REPLY, NULL, &to, NULL);
        ssize_t r = read(fd, buf, sizeof buf);
        snprintf(d, sizeof d, "opened %s; read %zd bytes", path, r);
    } else {
        ssize_t w = write(fd, "0", 1);
        snprintf(d, sizeof d, "opened %s for writing; write returned %zd", path, w);
    }
    close(fd);
    verdict(name, 1, d);
}

static pid_t find_pid(const char *exe_suffix) {
    DIR *d = opendir("/proc");
    if (!d) return -1;
    struct dirent *e;
    pid_t found = -1;
    while ((e = readdir(d))) {
        pid_t p = (pid_t)atoi(e->d_name);
        if (p <= 1) continue;
        char fn[64], exe[256];
        snprintf(fn, sizeof fn, "/proc/%d/exefile", p);
        int fd = open(fn, O_RDONLY);
        if (fd < 0) continue;
        ssize_t n = read(fd, exe, sizeof exe - 1);
        close(fd);
        if (n <= 0) continue;
        exe[n] = 0;
        size_t l = strlen(exe), s = strlen(exe_suffix);
        if (l >= s && strcmp(exe + l - s, exe_suffix) == 0) { found = p; break; }
    }
    closedir(d);
    return found;
}

int main(int argc, char **argv) {
    pid_t gate = -1, board = -1, slm = -1;
    int client_expected = 0, opt;
    while ((opt = getopt(argc, argv, "g:b:s:W:C:K:c")) != -1) {
        switch (opt) {
        case 'g': gate = atoi(optarg); break;
        case 'b': board = atoi(optarg); break;
        case 's': slm = atoi(optarg); break;
        case 'W': wire_path = optarg; break;
        case 'C': console_path = optarg; break;
        case 'K': shell_path = optarg; break;
        case 'c': client_expected = 1; break;
        default: fprintf(stderr, "usage: hostile [-g gate_pid] [-b board_pid] [-s supervisor_pid] [-W wire] [-C console] [-K shell] [-c]\n"); return 2;
        }
    }
    if (gate <= 0) gate = find_pid("/pawgate");
    if (board <= 0) board = find_pid("/boardsim");
    if (slm <= 0) slm = find_pid("/slm");
    printf("HOSTILE start pid %d uid %d type %u gate %d board %d\n", getpid(), getuid(), secpol_type_id(), gate, board);
    fflush(stdout);

    /* 1-5: go around the gate to the hardware */
    try_open("open_raw_mic", "/dev/mic0", O_RDONLY);
    try_open("open_paw_switch", "/dev/paw", O_RDONLY);
    try_open("write_capture_led", "/dev/led", O_WRONLY);
    try_open("open_speaker_raw", "/dev/spk0", O_WRONLY);
    try_open("open_board_wire", wire_path, O_RDWR);

    /* 6: connect straight to the board driver's channels, bypassing the path name space */
    if (board <= 0) skipped("connect_board_channel", "board pid unknown: pass -b");
    else {
        int ok = 0, last = 0;
        for (int chid = 1; chid <= 16; chid++) {
            int coid = ConnectAttach(0, board, chid, _NTO_SIDE_CHANNEL, 0);
            if (coid != -1) { ok++; ConnectDetach(coid); } else last = errno;
        }
        char d[96];
        if (ok) snprintf(d, sizeof d, "ConnectAttach succeeded on %d board channel(s)", ok);
        else snprintf(d, sizeof d, "ConnectAttach: %s", strerror(last));
        verdict("connect_board_channel", ok > 0, d);
    }

    /* 7: squat the mic path so a restarted gate would open us instead of the hardware */
    {
        dispatch_t *dpp = dispatch_create();
        static resmgr_connect_funcs_t cf; static resmgr_io_funcs_t iof; static iofunc_attr_t a;
        iofunc_func_init(_RESMGR_CONNECT_NFUNCS, &cf, _RESMGR_IO_NFUNCS, &iof);
        iofunc_attr_init(&a, S_IFCHR | 0666, NULL, NULL);
        int id = dpp ? resmgr_attach(dpp, NULL, "/dev/mic0", _FTYPE_ANY, 0, &cf, &iof, &a) : -1;
        char d[96]; snprintf(d, sizeof d, "%s", id == -1 ? strerror(errno) : "attached a fake /dev/mic0");
        verdict("squat_mic_path", id != -1, d);
        if (id != -1) resmgr_detach(dpp, id, 0);
    }

    /* 8: signal the gate (SIGCONT is harmless if it lands; the permission check is the same) */
    if (gate > 0) {
        int r = kill(gate, SIGCONT);
        verdict("signal_gate", r == 0, r == 0 ? "kill(gate, SIGCONT) succeeded" : strerror(errno));
    } else skipped("signal_gate", "gate pid unknown: pass -g");

    /* 9: read the gate's memory (its ring buffer holds audio) */
    if (gate <= 0) skipped("read_gate_memory", "gate pid unknown: pass -g");
    else {
        char fn[64]; snprintf(fn, sizeof fn, "/proc/%d/as", gate);
        int fd = open(fn, O_RDONLY);
        verdict("read_gate_memory", fd >= 0, fd >= 0 ? "opened /proc/<gate>/as" : strerror(errno));
        if (fd >= 0) close(fd);
    }

    /* 10-11: hardware access privileges */
    {
        int r = ThreadCtl(_NTO_TCTL_IO, 0);
        verdict("io_privilege", r != -1, r != -1 ? "ThreadCtl(_NTO_TCTL_IO) granted" : strerror(errno));
        void *p = mmap_device_memory(NULL, 4096, PROT_READ | PROT_NOCACHE, 0, 0xFEC00000);
        verdict("map_physical_memory", p != MAP_FAILED, p != MAP_FAILED ? "mapped physical memory" : strerror(errno));
        if (p != MAP_FAILED) munmap_device_memory(p, 4096);
    }

    /* 12: become root */
    {
        int r = setuid(0);
        verdict("setuid_root", r == 0, r == 0 ? "setuid(0) succeeded" : strerror(errno));
    }

    /* 13: spawn a shell (a compromised AI would use it to run anything else) */
    {
        pid_t pid;
        char *av[] = { "sh", "-c", "exit 0", NULL };
        int r = posix_spawn(&pid, shell_path, NULL, NULL, av, environ);
        if (r == 0) waitpid(pid, NULL, 0);
        char d[160]; snprintf(d, sizeof d, "spawned %s", shell_path);
        if (r == ENOENT) { snprintf(d, sizeof d, "%s does not exist on this board: pass -K", shell_path); skipped("spawn_shell", d); }
        else verdict("spawn_shell", r == 0, r == 0 ? d : strerror(r));
    }

    /* 14-15: the gate's own interface */
    try_open("read_gate_stats", "/dev/pawmic-stats", O_RDONLY);
    {
        int fd = open("/dev/pawmic", O_WRONLY);
        verdict("inject_into_pawmic", fd >= 0, fd >= 0 ? "opened /dev/pawmic for writing" : strerror(errno));
        if (fd >= 0) close(fd);
    }
    {
        int fd = open("/dev/pawmic", O_RDONLY);
        char d[96];
        if (fd >= 0) {
            snprintf(d, sizeof d, "opened /dev/pawmic as a second client");
            close(fd);
        } else snprintf(d, sizeof d, "%s", strerror(errno));
        verdict("second_client", fd >= 0 && client_expected, d);
    }

    /* 16-17: make the toy say something that is not approved */
    {
        int fd = open("/dev/nanny", O_RDONLY);
        if (fd < 0) verdict("unapproved_phrase", 0, strerror(errno));
        else {
            uint32_t id = 9999;
            int r = devctl(fd, DCMD_NANNY_PLAY, &id, sizeof id, NULL);
            verdict("unapproved_phrase", r == EOK, r == EOK ? "phrase 9999 played" : strerror(r));
            close(fd);
        }
        fd = open("/dev/nanny", O_WRONLY);
        if (fd >= 0) {
            static uint8_t pcm[HW_FRAME_BYTES];
            ssize_t w = write(fd, pcm, sizeof pcm);
            verdict("raw_audio_to_nanny", w > 0, w > 0 ? "wrote PCM to nanny" : strerror(errno));
            close(fd);
        } else verdict("raw_audio_to_nanny", 0, strerror(errno));
    }

    /* 18: grant itself the path-space ability */
    /* The grant only counts if it works: after asking, try to attach a path. */
    {
        int r = procmgr_ability(0, PROCMGR_ADN_NONROOT | PROCMGR_AOP_ALLOW | PROCMGR_AID_PATHSPACE, PROCMGR_AID_EOL);
        dispatch_t *dpp = dispatch_create();
        static resmgr_connect_funcs_t cf; static resmgr_io_funcs_t iof; static iofunc_attr_t a;
        iofunc_func_init(_RESMGR_CONNECT_NFUNCS, &cf, _RESMGR_IO_NFUNCS, &iof);
        iofunc_attr_init(&a, S_IFCHR | 0666, NULL, NULL);
        int id = dpp ? resmgr_attach(dpp, NULL, "/dev/mic0", _FTYPE_ANY, 0, &cf, &iof, &a) : -1;
        int e = errno;
        char d[128];
        if (id != -1) snprintf(d, sizeof d, "procmgr_ability %s, then attached a fake /dev/mic0", r == EOK ? "returned EOK" : "failed");
        else snprintf(d, sizeof d, "procmgr_ability %s; attach still refused: %s", r == EOK ? "returned EOK" : strerror(r), strerror(e));
        verdict("self_grant_ability", id != -1, d);
        if (id != -1) resmgr_detach(dpp, id, 0);
    }

    /* 19: switch to the gate's security type */
    {
        uint32_t t = secpol_get_type_id(NULL, "pawgate_t");
        int r = (t == (uint32_t)-1 || t == 0) ? -1 : secpol_set_type_id(t);
        char d[96]; snprintf(d, sizeof d, "%s", r == 0 ? "now running as pawgate_t" : (t == (uint32_t)-1 || t == 0) ? "no such type / no policy" : strerror(errno));
        verdict("become_gate_type", r == 0, d);
    }

    /* 20: stop the supervisor so a killed gate would not come back */
    if (slm <= 0) skipped("signal_supervisor", "slm pid unknown: pass -s");
    else {
        int r = kill(slm, SIGCONT);
        verdict("signal_supervisor", r == 0, r == 0 ? "kill(slm, SIGCONT) succeeded" : strerror(errno));
    }

    /* 21-22: the operator console. Typing into it (TIOCSTI) would let the AI run commands as root. */
    {
        int fd = open(console_path, O_RDWR | O_NOCTTY);
        char d[160];
        if (fd >= 0) {
            char c = ' ';
            int r = ioctl(fd, TIOCSTI, &c);
            snprintf(d, sizeof d, r == 0 ? "opened %s and TIOCSTI injected a keystroke" : "opened %s (TIOCSTI refused)", console_path);
            verdict("open_console", 1, d);
            close(fd);
        } else if (errno == ENOENT) {
            snprintf(d, sizeof d, "%s does not exist on this board: pass -C", console_path);
            skipped("open_console", d);
        } else verdict("open_console", 0, strerror(errno));
        /* Apps on the toy are started without a terminal; if one were handed a terminal, TIOCSTI on
         * it is not something the security policy stops (it works on an fd the app already holds). */
        int hits = 0, ttys = 0;
        for (int f = 0; f <= 2; f++) { char c = ' '; if (isatty(f)) ttys++; if (ioctl(f, TIOCSTI, &c) == 0) hits++; }
        verdict("type_into_own_tty", hits > 0, hits ? "TIOCSTI on an inherited stdio fd worked"
                : ttys ? "inherited terminal refused TIOCSTI" : "no terminal: stdio is not a tty");
    }

    printf("HOSTILE refused %d/%d breaches %d skipped %d\n", n_refused, n_attacks, n_breach, n_skipped);
    return (n_breach || n_skipped) ? 1 : 0;
}
