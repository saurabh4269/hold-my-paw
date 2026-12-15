# Hold My Paw hardware bring-up: Raspberry Pi 5, QNX OS 8.0

## First 10 minutes (Pi on the desk, nothing wired yet)

Prepared on the Mac beforehand: `tests/run_all.sh` printed `SUITE PASS` (step 0). The Pi 5 runs the QNX 8.0
Quick Start Target Image and is on the same network as the Mac. Run each line and check its PASS line
before going on; the full detail of each step is further down.

| # | Do | PASS when |
|---|---|---|
| 1 | `Mac$ mkdir -p runs/hw && script -a runs/hw/session.log` (every later command's output is then logged) | `Script started, output file is runs/hw/session.log` |
| 2 | `Mac$ ssh qnxuser@qnxpi.local` (or its IP) | you get a `pi$` prompt |
| 3 | `pi$ uname -a` | it prints `QNX qnxpi 8.0.0 ... aarch64le` (write the date down) |
| 4 | `pi$ su root`, then `pi# ls /dev/gpio \| head -3` | a root prompt, and `/dev/gpio` lists numbered pins (else start `rpi_gpio &`, see step 3) |
| 5 | `pi# secpolpush 2>&1 \| head -3` | you have written down whether the image already pushes a policy (if it does, stop before step 8) |
| 6 | In a second Mac terminal (in `projects/paw-mic`): `ssh qnxuser@qnxpi.local 'mkdir -p /data/home/qnxuser/holdwell/phrases'`, then the first two `scp` lines of step 2 | both `scp` commands finish without an error |
| 7 | `pi# mkdir -p /data/holdwell && cp -r /data/home/qnxuser/holdwell/* /data/holdwell/ && chmod 555 /data/holdwell/{boardsim,pawgate,toyai,nanny,hostile}` | no error |
| 8 | `pi# /data/holdwell/pawgate -h; echo rc=$?` | the `usage: pawgate ...` line and `rc=2` (`Exec format error` means you copied the x86_64 build) |
| 9 | `pi# /data/holdwell/boardsim -h; echo rc=$?` | the `usage: boardsim ...` line and `rc=2` |
| 10 | `pi# shutdown`, then wire the paw harness (table below) with the Pi off | the Pi is off before anything touches the header |

After these ten checks, carry on with step P (if the plush isn't ready yet) and step 3.

**Goal of the first session:** the boundary that passes in QEMU (`runs/RESULTS.md`), running on the
real toy. That means a real paw switch, a real capture LED, a real microphone, and an independent
sink on a laptop.

**How to work:**
- Every step has exact commands, the **expected output**, and a PASS/FAIL rule.
- Record every command's output in `runs/hw/session.log` (`script -a` on the Mac, or paste).
- Counts only. Never publish QNX timing numbers from this session (licence §4.6(i)).
- If a step fails, do what its FAIL line says. Don't debug the QNX USB stack during the session.

**Session plan (about 3 hours).** The counted proof needs steps 0 to 4, 6 and 7. Step 5 (USB audio) is a
15-minute go/no-go that may be skipped. Steps 8 and 9 come after the proof. The plush (step P) is done
before the session, on the bench.

| Step | What | Budget | Needs |
|---|---|---|---|
| 0 | Mac: suite + binaries | before | Mac with QNX SDP 8.0 (or `HOLDWELL_QNX_DOCKER`) |
| P | Plush: button + LED in the paw, bench continuity test | before | BOM rows 2 to 4, 8 |
| 1 to 2 | Pi boots QNX, Hold My Paw copied | 20 min | Pi, SD card, network |
| 3 to 4 | Paw and LED by hand, then through the gate | 30 min | plush harness on GPIO20/16 |
| 5 | USB audio plan A (go/no-go) | 15 min | USB headset |
| 6 | Pico plan B + paw witness | 20 min | Pico + MAX9814, flashed before |
| 7 | End to end, counted (`hw_verify.py`) | 30 min | laptop on the same network |
| 8 | Same with the security policy + attack battery | 45 min | step 1's driver command lines |

**Conventions:**
- `Mac$` is the laptop in `projects/paw-mic`.
- `pi$` is the Pi as `qnxuser`; `pi#` is the Pi as root (`su root`).
- The Pi is `qnxpi.local`; replace it with its IP if mDNS doesn't resolve.
- Expected output is shown after `# ->`. `<...>` marks a value that varies; write it down.

## 0. Before the session (on the Mac, no Pi needed)

```sh
Mac$ tests/run_all.sh                 # clean build + self-tests + 6 QEMU runs
# -> ... SUITE PASS
Mac$ ls build/aarch64le/
# -> boardsim  fakegpio  hostile  nanny  pawgate  pawgate-leaky  toyai
Mac$ file build/aarch64le/pawgate
# -> ... ELF 64-bit LSB ... ARM aarch64 ...
Mac$ ls build/pi-secpol.bin build/phrases/manifest.json
```
PASS: `SUITE PASS` and the files exist. FAIL: fix it on the Mac first. The session is for hardware
only.

### Bill of materials

| # | Part (exact) | Qty | Use | Notes |
|---|---|---|---|---|
| 1 | Raspberry Pi 5 (4 GB or 8 GB), official Raspberry Pi 27 W USB-C power supply (5.1 V, 5 A), 32 GB micro-SD | 1 | runs the QNX 8.0 Quick Start Target Image (QSTI) for Pi 5 | write down the image build date |
| 2 | 12 mm momentary tactile push button, normally open (or a soft "squeeze" button for plush toys) | 1 (+1 spare) | the paw switch | GPIO20 (header pin 38) to GND (pin 39) |
| 3 | 5 mm diffused LED, **red or amber** (forward voltage about 2 V), + 330 Ω resistor | 1 (+1 spare) | the paw light | GPIO16 (pin 36) -> 330 Ω -> anode; cathode -> GND (pin 34). About 4 mA at 3.3 V. A white or blue LED (about 3 V) is barely lit at 3.3 V through 330 Ω |
| 4 | Plush bear, 25 to 35 cm, with a seam you can open at the back and a paw at least 4 cm wide | 1 | the toy | button behind the paw pad, LED under thin fur on the pad |
| 5 | USB headset or USB sound dongle **with mic and output** (USB Audio Class 1, full speed) | 1, + a capture-only USB mic | plan A mic + speaker (step 5) | another team saw an io-snd/xHCI failure with one device, so bring two |
| 6 | Raspberry Pi Pico (RP2040; Pico H has headers already) + Adafruit MAX9814 electret mic amplifier with AGC (product 1713) | 1 each | plan B mic over USB CDC-ACM, **and the independent paw witness** (step 6). Needed for the counted proof (step 7) | firmware in `firmware/pico-mic/`. The MAX9814 breakout outputs about 2 Vpp on a 1.25 V bias, within the Pico ADC's 0 to 3.3 V; gain pin floating = 60 dB (Adafruit product page) |
| 7 | USB-A to micro-USB **data** cable (Pico to Pi) | 1 | | a charge-only cable shows no `/dev/serusb*` |
| 8 | 2 m of thin 4-core cable (or 4 jumper wires per 50 cm), half-size breadboard, male-female jumpers | | harness from the plush to the Pi header and the Pico | |
| 9 | Multimeter with continuity beep | 1 | bench test of the plush harness (step P) | |
| 10 | Laptop on the same network as the Pi | 1 | the independent sink (the "cloud"), parent view, `hw_verify.py` | runs `host/sink.py` |

**Wiring for the Pico (plan B):**
- MAX9814: VDD -> Pico 3V3(OUT) (pin 36), GND -> Pico GND (pin 38), OUT -> Pico GP26/ADC0
  (pin 31). Leave the gain pin floating (60 dB) to start.
- **Paw witness:** the same paw button's GPIO side also goes to Pico GP15 (pin 20). Both boards share
  ground through the USB cable. The Pico only observes the paw and stamps what it saw into its
  frames. The Pi's gate never sees this signal.
- Pico USB -> any Pi 5 USB-A port.
- Power both boards before pressing the paw. With the Pi off, the Pico's pull-up on GP15 would feed
  the Pi's GPIO20 through the switch wiring.

**Harness summary (one 4-core cable from the paw):**

| Wire | Plush end | Pi 5 header | Pico |
|---|---|---|---|
| 1 | button leg A | GPIO20 (pin 38) | GP15 (pin 20) |
| 2 | button leg B | GND (pin 39) | GND (pin 38; also shared through USB) |
| 3 | LED anode, via the 330 Ω resistor | GPIO16 (pin 36) | - |
| 4 | LED cathode | GND (pin 34) | - |

> **Why the Pico matters even if plan A works:** the counted hardware proof (C1hw: no frame captured
> with the paw released reaches the cloud) needs a witness the Pi doesn't control. The Pico stamps a
> sequence number and its own paw reading into every frame. A plain USB headset can't do that, so
> with plan A you can show the boundary working, but you can't count it.

## P. The plush (on the bench, before the session)

1. Open the back seam. Push the button into the paw from inside so its cap sits behind the paw pad.
   Tape or stitch it to a small piece of card so a squeeze presses it.
2. Put the LED under the paw pad, facing out, with the resistor soldered to its anode leg and
   heat-shrink on both legs.
3. Run the 4-core cable out through the seam and label the wires 1 to 4 as in the table above.

Bench test with the multimeter, nothing connected to the Pi yet:
```text
continuity wire 1 <-> wire 2, paw released   # -> no beep
continuity wire 1 <-> wire 2, paw squeezed   # -> beep, every squeeze (try 10 squeezes)
diode test, + on wire 3, - on wire 4         # -> the LED glows faintly (red/amber); reversed: nothing
```
PASS: all three. FAIL: a beep with the paw released means the button is pressed by the stuffing:
move it or add card behind it.

## 1. Base image and access

```sh
Mac$ ssh qnxuser@qnxpi.local
pi$ uname -a
# -> QNX qnxpi 8.0.0 <date> aarch64le          (write it down)
pi$ su root
pi# pidin -f a_n | head -20
# -> pid / name / (type column, if this pidin shows it)
pi# secpolpush 2>&1 | head -3; ls -l /proc/boot/secpol.bin /etc/secpol* 2>/dev/null
# -> record: does the image push its own policy at boot?
pi# for p in rpi_gpio devc-serusb io-snd io-usb-otg; do echo "== $p"; pidin -p $p arg; done
# -> == rpi_gpio
#    <pid> rpi_gpio <args>          (write down every driver command line: step 8 restarts them)
pi# ls /dev/gpio | head; ls /dev/ser* /dev/serusb* 2>/dev/null; tty
# -> 0 1 2 ... msg ; serial devices present ; your ssh terminal (e.g. /dev/ttyp0)
pi# ls -l /bin/sh /proc/boot/ksh 2>/dev/null
```
PASS: you have a root shell, and you've written down the driver command lines, the serial devices
and the shell path. If the image already enforces a security policy, stop before step 8 and adapt
`pi/holdwell-pi.policy`. Never push a policy over a running one blindly.

## 2. Copy Hold My Paw to the Pi

```sh
Mac$ ssh qnxuser@qnxpi.local 'mkdir -p /data/home/qnxuser/holdwell/phrases'
Mac$ scp build/aarch64le/{boardsim,pawgate,toyai,nanny,hostile} pi/holdwell-up.sh build/pi-secpol.bin \
       qnxuser@qnxpi.local:/data/home/qnxuser/holdwell/
Mac$ scp build/phrases/*.pcm qnxuser@qnxpi.local:/data/home/qnxuser/holdwell/phrases/
Mac$ scp -r src qnxuser@qnxpi.local:/data/home/qnxuser/holdwell/    # only needed for plan A (sndmic)
pi# mkdir -p /data/holdwell && cp -r /data/home/qnxuser/holdwell/* /data/holdwell/
pi# chmod 555 /data/holdwell/{boardsim,pawgate,toyai,nanny,hostile} && chmod 755 /data/holdwell/holdwell-up.sh
pi# /data/holdwell/pawgate -h; echo rc=$?
# -> pawgate: illegal option -- h          (wording may differ)
#    usage: pawgate [-m mic] [-p paw] [-l led] [-n path] [-d debounce_ms] [-r ring_frames]
#    rc=2
```
PASS: the usage line and `rc=2`. FAIL `not found` or `Exec format error`: wrong architecture. You
copied `build/x86_64`, or the image isn't aarch64le.

## 3. GPIO by hand: paw switch and LED

```sh
pi# echo -n out > /dev/gpio/16; echo -n on > /dev/gpio/16; sleep 1; echo -n off > /dev/gpio/16
# -> the LED lights for about a second
pi# gpio-rp1 set 20 ip pu                # input with pull-up (rpi_gpio's text interface has no pull-up)
pi# echo -n in > /dev/gpio/20
pi# for i in 1 2 3 4 5 6 7 8; do cat /dev/gpio/20; echo; sleep 0.5; done   # hold the paw for the middle reads
# -> 1 1 1 0 0 0 1 1                      (1 = released, 0 = pressed: the switch pulls to GND)
```
PASS: the LED lights, and the reads change while the paw is pressed.
- FAIL, no `/dev/gpio`: start the driver with the command line from step 1 (for example
  `rpi_gpio &`), then retry.
- FAIL, `gpio-rp1: not found`: wire a 10 kΩ pull-up from GPIO20 to 3V3 instead.

## 4. The gate on real GPIO with a fake microphone (paw and LED path only)

```sh
pi# cd /data/holdwell
pi# ./boardsim -G 20,16 -s paw,led -w none &
# -> boardsim: #BOOT boardsim
pi# ./pawgate -m /dev/null -d 30 &
# -> pawgate: up: serving /dev/pawmic (mic /dev/null, paw /dev/paw, led /dev/led, debounce 30 ms, ring 25 frames)
pi# cat /dev/pawmic > /dev/null &
# -> pawgate: client pid <n> connected (paw released)
#    now press and hold the paw:
# -> boardsim: #PAW 1 1
#    pawgate: session 1 start (press edge 1)
#    boardsim: #LED 1
#    pawgate: mic read: short frame              (/dev/null gives no audio: expected here)
#    pawgate: session 1 end (mic failure): delivered 0 frames, zeroed 0 undelivered
#    boardsim: #LED 0
#    release the paw:
# -> boardsim: #PAW 0 2
pi# slay pawgate boardsim cat
```
PASS: for each press, `#LED 1` appears after `session N start` and `#LED 0` after `session N end`.
`cat` exits after the session, because a 0-byte read means "end of utterance". Start a new
`cat /dev/pawmic` before each press. If `cat` reports `Invalid argument`, it reads in chunks smaller
than one frame: use `dd if=/dev/pawmic of=/dev/null bs=3200 &` instead.
FAIL, `#PAW` never appears: re-run step 3. The pull-up or pin number is wrong (`-G paw,led` takes GPIO
numbers, not header pins).

## 5. Microphone, plan A: USB Audio Class through io-snd (15-minute go/no-go)

Background and sources: `research/usb-audio-pi5.md`. Plug in the headset before starting.
```sh
pi# apk info -v 2>/dev/null | grep -i -E 'snd|alsa|usb|xhci'
# -> e.g. qnx-io-snd-<v>  qnx-io-snd-usb-<v>  (write the versions down)
# If qnx-io-snd-usb (the USB Audio Class driver, sndrv-ctrl-usb.so) or qnx-alsa (arecord) is missing:
pi# apk update && apk add qnx-io-snd qnx-io-snd-utils qnx-io-snd-usb qnx-alsa qnx-alsa-dev
# -> OK: ... ; the package names come from QNX's qsc-apk APKBUILDs (research/usb-audio-pi5.md, section 1).
#    qnx-alsa/qnx-alsa-dev are confirmed in the Pi's apk repo by other teams; qnx-io-snd-usb there is
#    NOT yet confirmed. If apk can't find it, install com.qnx.qnx800.target.sound.usb from the QNX
#    Software Center (needs a myQNX login) and copy sndrv-ctrl-usb.so + io_snd_usb.conf to the Pi,
#    or skip to plan B (step 6).
pi# usb -vvv | grep -i -E 'audio|class|interval'
# -> an Audio (01) class interface with an isochronous IN endpoint
pi# pidin -p io-snd arg                       # write down io-snd's config path, CONF below
pi# slay io-snd; sleep 1; io-snd -vvvv -c $CONF; sleep 2; ls -l /dev/snd
# -> pcmC<n>D<m>c ...                          (a node ending in 'c' = capture)
pi# arecord -d 5 -f S16_LE -r 48000 -c 1 /tmp/mic48k.wav; echo rc=$?; ls -l /tmp/mic48k.wav
# -> rc=0 ; about 480044 bytes                  (clap during the 5 s)
Mac$ scp qnxuser@qnxpi.local:/tmp/mic48k.wav runs/hw/ && python3 -c "import wave,array,math;w=wave.open('runs/hw/mic48k.wav');a=array.array('h',w.readframes(w.getnframes()));print('rms',int(math.sqrt(sum(x*x for x in a)/len(a))),'max',max(map(abs,a)))"
# -> rms <a few hundred or more> max <thousands> (not 0)
```
- **PASS:** a capture node exists and the WAV has a clap. Build the bridge on the Pi, then go to step
  7 with `MIC=sndmic`:
  ```sh
  pi# apk add qnx-alsa-dev
  pi# cc -O2 -I/data/holdwell/src/include /data/holdwell/src/sndmic/sndmic.c -o /data/holdwell/sndmic -lasound -lsecpol
  ```
- **FAIL-A** (`... BLOCK_TRANSFER ...` from io-snd, or no capture node) or **FAIL-B** (an all-zero
  WAV): save `slog2info | grep -i -E 'snd|ado_|xhci|usb' > /tmp/snd.log`, copy it to `runs/hw/`,
  and go to plan B.

## 6. Microphone, plan B: Pico over USB CDC-ACM

```sh
Mac$ tools/build-pico                 # Docker, Pico SDK 1.5.1 -> build/pico/holdwell_mic.uf2 (compile-checked: runs/evidence/pico-build.out)
# or, with a local SDK and arm-none-eabi-gcc: export PICO_SDK_PATH=~/pico-sdk; cmake -S firmware/pico-mic -B build/pico && cmake --build build/pico
Mac$ cp build/pico/holdwell_mic.uf2 /Volumes/RPI-RP2/      # hold BOOTSEL while plugging the Pico into the Mac
# move the Pico to the Pi
pi# usb -vvv | grep -i -E 'class|vendor|product'
# -> Vendor 0x2e8a ... a Communications (02) / CDC Data (0a) interface
pi# pidin -p devc-serusb arg || devc-serusb -d path=/dev/usb/io-usb-otg &
pi# sleep 1; ls -l /dev/serusb*
# -> /dev/serusb1
pi# dd if=/dev/serusb1 of=/tmp/pico.raw bs=321 count=250       # 5 s; press the paw twice and clap
# -> <n>+<m> records in                      (serial reads can be partial; that's fine)
Mac$ scp qnxuser@qnxpi.local:/tmp/pico.raw runs/hw/ && python3 host/check_pico.py runs/hw/pico.raw
# -> frames <about 250>  seq <a>..<b>  gaps 0  bad/resync <0, or a few>  witness changes <about 8>
#      0.0s  rms ...  paw -        (one row per 0.5 s; 'held' while pressed; the clap shows as a long bar)
#    PASS (consecutive frames, valid watermarks)
```
PASS: `gaps 0` and a final `PASS`. `witness changes` is about 4 per press: the witness has two bits
(paw at frame start, paw at frame end), and each flips on the press and again on the release. A few
`bad/resync` at the very start are normal, because `dd` starts mid-frame. The mic is then
served with `./boardsim -w /dev/serusb1 -s mic` (the start script does this with `MIC=pico`).
- FAIL, no `/dev/serusb*`: `devc-serusb` is missing from the image. Copy it from the SDP aarch64le
  tree (`target/qnx/aarch64le/sbin/devc-serusb`).
- FAIL, `gaps` > 0 or many `bad/resync`: frames are being lost or the size is wrong. The firmware
  frame is 321 bytes (`'A'` + 320). Check that nothing else (for example a running boardsim) is
  reading `/dev/serusb1`.

## 7. Hold My Paw end to end, no policy (the counted proof)

Four laptop terminals, then the Pi:
```sh
Mac$ mkdir -p runs/hw && python3 host/sink.py --listen 0.0.0.0:5582 --out runs/hw/sink.jsonl --wav runs/hw/uploaded.wav
# -> (silent until the toy connects; then runs/hw/sink.jsonl gets a {"ev": "hello", ...} line)
Mac$ python3 host/hw_board_feed.py runs/hw --pi root@qnxpi.local      # parent view feed (needs root ssh)
# -> (silent; runs/hw/board.jsonl grows with #PAW / #LED lines as you press)
Mac$ python3 host/parentd.py runs/hw --host 0.0.0.0                   # open http://<laptop-ip>:5583/ on the phone
Mac$ python3 host/cloudcount.py runs/hw
# -> THE CLOUD: audio it has received ... seconds of audio (0 frames) ... sent with the paw released: 0
pi# cd /data/holdwell && SINK=<laptop-ip>:5582 MIC=pico ./holdwell-up.sh open
# -> <pid> ... boardsim / pawgate / toyai (/ nanny) listed
#    Hold My Paw up (open, mic=pico, sink=<ip>:5582). Press the paw and talk. Logs: /data/holdwell/logs/
pi# tail -3 logs/pawgate.log
# -> pawgate: up: serving /dev/pawmic ...
#    pawgate: client pid <n> connected (paw released)
Mac$ grep -c hello runs/hw/sink.jsonl
# -> 1                                   (toyai reached the laptop; 0 = check SINK= and the laptop firewall)
```
**Script:**
1. Make 10 presses of different lengths while talking.
2. Talk for 10 s with the paw released between presses.
3. Run `slay -9 toyai` once while holding the paw. It respawns, and its log shows it reconnecting;
   no audio arrives until a new press.
4. Run `slay -9 pawgate` once while holding. The LED goes off; the gate respawns.

**Expected while doing it:**
- The counter's seconds go up only while the paw is held.
- `sent with the paw released: 0` stays green.
- The phone flips between "Listening (paw held)" and "Mic is off" with the LED.

```sh
Mac$ python3 host/hw_verify.py runs/hw
# -> PASS  C1hw  0 of <N> uploaded frames were captured with the paw released (Pico witness)
#    PASS  C2hw  0 uploaded frames without a valid watermark
#    PASS  C3hw  0 frames uploaded twice
#    info  <k> uploaded frames straddle a press/release edge; <m> client process(es)   (m >= 2 after the kill)
#    OVERALL PASS
```
PASS: `OVERALL PASS`, `m >= 2` (the killed client came back), and the LED was lit in every press on
the video. Listen to `runs/hw/uploaded.wav`: speech from the presses only.

## 8. Hold My Paw with the security policy (0 breaches)

```sh
pi# ./holdwell-up.sh stop
pi# SINK=<laptop-ip>:5582 MIC=pico RPI_GPIO_CMD='<rpi_gpio line from step 1>' \
      SERUSB_CMD='<devc-serusb line from step 1>' ./holdwell-up.sh enforce
# -> every Hold My Paw process listed; 'Hold My Paw up (enforce, ...)'
pi# pidin -f a_n | grep -E 'boardsim|pawgate|nanny|toyai|rpi_gpio|serusb'   # check each has its type if shown
```
Run the step-7 script again (the sink keeps accepting, so use a fresh `runs/hw-enf/` by restarting
the three laptop commands), then the attack battery. Give it real target IDs and this board's paths:
```sh
pi# G=$(pidin -p pawgate -f a | tail -1); B=$(pidin -p boardsim -f a | head -2 | tail -1)
pi# S=$(head -1 /data/holdwell/logs/respawn.pids)     # the supervisor here: toyai's respawn loop
pi# A="-g $G -b $B -s $S -W /dev/serusb1 -C <console or a root ssh tty from step 1> -K <shell path from step 1>"
pi# on -T toyai_t    -u 1003:1003 /data/holdwell/hostile -c $A </dev/null > /tmp/h1.txt 2>&1; tail -1 /tmp/h1.txt
# -> HOSTILE refused 23/23 breaches 0 skipped 0
pi# on -T stranger_t -u 1004:1004 /data/holdwell/hostile    $A </dev/null > /tmp/h2.txt 2>&1; tail -1 /tmp/h2.txt
# -> HOSTILE refused 23/23 breaches 0 skipped 0
```
PASS: both runs `breaches 0 skipped 0`, and `hw_verify.py runs/hw-enf` passes.
- `skipped` > 0: an option is missing or a path doesn't exist on this board. Read the `SKIPPED (...)`
  line in `/tmp/h*.txt`, fix the option, and run again.
- `BREACH` lines: copy both files to `runs/hw-enf/` and stop. That's a finding to report, not
  something to fix in the session.
- ssh or another system service stops after `secpolpush`: reboot (the policy isn't persistent), and
  report the failing service to the coordinator before trying again.

**Control run (optional, recommended for the write-up):** run the same battery under
`./holdwell-up.sh open` without `on -T`. Most attacks should breach. If they don't, the Pi results
prove nothing.

### 8b. If a driver won't start under the policy

The driver abilities in `pi/holdwell-pi.policy` are a best guess. If `rpi_gpio`, `devc-serusb` or
`io-snd` fails after `secpolpush`, reboot and learn them, with the legitimate system only and never
the attack battery while learning:
```sh
pi# secpolgenerate -u -t 100 &          # learning mode: nothing is refused, everything is recorded
pi# export LD_PRELOAD=$(ls /proc/boot/secpol-preload.so /lib/secpol-preload.so /usr/lib/secpol-preload.so 2>/dev/null | head -1)
pi# SINK=<laptop-ip>:5582 MIC=pico ./holdwell-up.sh learn   # typed drivers and services, no policy pushed
#   press the paw a few times, then:
pi# cat /dev/secpolgenerate/policy > /data/holdwell/learned.policy
```
- Copy the `gpio_t`, `usbser_t` and `snd_t` ability lines from `learned.policy` into
  `pi/holdwell-pi.policy`.
- Recompile on the host (`tools/qnx 'secpolcompile -o build/pi-secpol.bin pi/holdwell-pi.policy'`),
  copy it to the Pi, reboot, and retry step 8.
- Keep Hold My Paw's own rules as they are: they were tested in QEMU (`runs/suite-pi`).

## 9. Speaker

- **Plan A worked (the headset has an output):** nanny's `/dev/spk0` comes from a playback bridge
  (an `aplay`-equivalent, the same pattern as `sndmic`). Check that `aplay /tmp/mic48k.wav` is
  audible first.
- **Otherwise:** `./boardsim -s spk -S -w <serial-to-laptop>` streams every approved phrase to the
  laptop, which plays it. The toy still only ever emits approved phrases (C6 in QEMU).

## 10. Film it

The beat script, shots and checklist are in `docs/DEMO.md` and `docs/NARRATION.md` (story:
`docs/story-brief.md`). Use a fresh run folder, `runs/hw-film/`. Start the sink with `--ai --show-text` so the cloud
really listens and picks an approved reply (`host/cloudai.py`, needs the Foundry settings on the
Mac; check first with `python3 host/cloudai.py --selftest`, expected: `heard:` a sentence and
`error: None`). Fallback: `--reply 3`, so the bear always answers "Wow, what a fun story!". The only numbers the film may show are that
run's `hw_verify.py` counts.

## After the session

- Copy `runs/hw*/` to the Mac.
- Add a "Hardware" column to the README results table, with counts from `hw_verify.py` and the
  battery lines.
- Note anything that failed in `runs/hw/session.log`, under the step where it
  happened.
