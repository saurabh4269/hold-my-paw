# USB audio capture on QNX 8.0 / Raspberry Pi 5: research for paw-mic

Researched 2026-12-15. Every source below was fetched and read during this research.
Tags: **[V]** = verified from the cited source; **[3P]** = a third party's report (one team's
hardware log, not QNX); **[I]** = my inference; **[?]** = unknown.
This file contains no QNX performance or timing numbers, per licence §4.6(i) (Devpost topic 45882).

---

## Bottom line

**Does USB mic capture work on QNX 8 on the Pi 5? UNVERIFIED. The evidence conflicts. On the June-2026
Quick Start image, the stock path most likely fails (confidence: moderate, about 60-65% that it fails
for us too).**

- **For it [V]:** QNX's own Quick Start Target Image (QSTI) guide says the Pi 4 and Pi 5 images can
  "Record WAV files from a USB headset: `arecord <output_file>`". It lists a "USB headset (RPI4, RPI5)" as
  the supported audio equipment. Source:
  https://www.qnx.com/developers/docs/qnxeverywhere/com.qnx.doc.target_images/topic/qsti/next-steps.html
  and https://www.qnx.com/developers/docs/qnxeverywhere/com.qnx.doc.target_images/topic/qsti/intro.html
- **Against it [3P]:** Team "Beacon" ran QSTI build `QNX 8.0.0 2026/06/05 RaspberryPi5` with a Logitech C270
  webcam mic (UAC1, capture-only). They hit two separate failures:
  1. `io-snd` + `sndrv-ctrl-usb.so` enumerated the mic, then exited with
     `ado_pcm_create_internal: PCM devices are required to support BLOCK_TRANSFER mode`. No `pcmC*c` node
     was ever created.
  2. They wrote a user-space UAC1 driver (`micd`, libusbdi). It received no isochronous audio data.
     Their MMIO forensics conclude that the closed `devu-hcd-dwc3-xhci` driver never services
     isochronous endpoints with a 1 ms period. The C270's video endpoint (a microframe period) did work.
  They claim *every* USB audio device would fail the same way. That claim is their inference: they
  tested only one audio device.
  Sources: https://github.com/MattFrz/Beacon-Hack-Western-13-/blob/main/micd/README.md and
  https://github.com/MattFrz/Beacon-Hack-Western-13-/blob/main/docs/pi-bringup.md (rows dated 2026-11-22).
- **Mild support [3P]:** a Pi 5 QNX 8 Bluetooth project saw `io-snd` load `sndrv-ctrl-usb.so` and expose
  "USB playback and capture plus preferred aliases" for a USB audio device. It never recorded anything.
  https://github.com/Combadge-HTN/qnx-bluetooth/blob/main/AUDIO-INTEGRATION.md
- **[I]:** Failure 1 may be limited to capture-only devices. A headset with both playback and capture
  might get past it. Failure 2 (xHCI isochronous servicing) would also hit a full-speed UAC1 dongle,
  because its 1 ms frame interval maps to the same xHCI service interval. So that one is probably not
  fixed by buying different hardware, if Beacon's root cause is right.
- **[I]:** The newest QSTI (Sept 2026, `com.qnx.qnx800.quickstart.rpi5 0.5.0.00050`) still pins the same
  sound packages (`...00247T202506201141L`). It also pins an xHCI package dated before Beacon's image
  (`com.qnx.qnx800.target.usb.hcd.xhci.dwc3/0.1.0.00060T202605201516L`). A fix is therefore not
  expected. Check the actual installed versions on the Pi.
- **What to do:** run the 15-minute test below in the first hardware session, using a **USB headset or
  dongle that has both a mic and an output**. In parallel, keep plan B's hardware ready: a Pi Pico
  streaming PCM over USB CDC-ACM (bulk transfers) to `devc-serusb`. That path avoids both failures.

---

## 1. The QNX 8.0 audio architecture and which packages provide it

**Architecture [V]:**
- QNX 8 replaced `io-audio` / `deva-*` with **`io-snd`**. Its hardware DLLs are named **`sndrv-ctrl-*.so`**
  (with `sndrv-mixer-*.so` codec mixers). Software DLLs: `snd-swmix.so` (software mixer),
  `snd-splitter.so` (input splitter) and `snd-restore.so`.
  The USB Audio Class driver is **`sndrv-ctrl-usb.so`**. QNX 7's `deva-ctrl-usb.so` was renamed.
  Sources: CTI repo `snippets/system_files.custom.io-snd` (https://gitlab.com/qnx/custom-target-image-builds/repo,
  commit 68c32f69, 2026-09-16); Beacon log row 368 ("QNX 8 renamed `deva-ctrl-usb.so` to
  `sndrv-ctrl-usb.so` under `/usr/lib/dll/`"); Combadge AUDIO-INTEGRATION.md.
- Binaries shipped on the image: `io-snd`, `snd_info`, `amixer`, `aplay`, `arecord`, `wave`, `waverec`,
  `speaker-test`, `libasound.so.5`, `libsamplerate.so`. [V] CTI `snippets/system_files.custom.io-snd`.
- Start-up on the Pi 5 image: `io-snd -c /system/etc/system/config/sound/io_snd.conf` (CTI
  `targets/rpi5/snippets/post_start.~25.io-snd`). For the Pi 5, the config is `io_snd_usb.conf` ("Enable
  just USB for the moment"; CTI `targets/rpi5/snippets/system_files.custom.io-snd.rpi5`). The QSTI guide
  edits it at `/usr/etc/system/config/sound/io_snd.conf`. The Pi 4 format looks like this:
  `[global] pool_name=below1G pool_size=260 / [ctrl] name=usb sw_mixer_ms=16 input_splitter_enable=1 input_splitter_ms=16`.
  Device nodes appear as `/dev/snd/controlC0`, `/dev/snd/pcmC0D0p` (playback) and `/dev/snd/pcmC0D1c`
  (capture; this name comes from the virtio driver in the openMHA codelab).
- **Application API [V]:** QNX 8's `libasound` is a **SALSA (Small ALSA) implementation**. The package
  description reads "QNX implementation of the Small Advanced Linux Sound Architecture (SALSA)
  application library" (https://github.com/qnx-ports/qsc-apk/blob/main/qnx-extra/qnx-alsa/APKBUILD).
  QNX 8 projects use the standard ALSA calls `snd_pcm_open(&h,"default",SND_PCM_STREAM_CAPTURE,0)`,
  `snd_pcm_set_params` / `snd_pcm_hw_params_*`, `snd_pcm_readi`, `snd_pcm_writei` and `snd_pcm_recover`.
  Sources: the openMHA codelab, which says "QNX 8.0's libasound offers the ALSA PCM API
  (alsa/asoundlib.h): snd_pcm_open, snd_pcm_hw_params_*, snd_pcm_writei, snd_pcm_readi"
  (https://github.com/usv240/openmha-qnx/blob/main/codelab/qnx-audio-qemu.md); the QNX blog's CD player
  (`snd_pcm_writei`, `snd_pcm_recover`; https://qnx.software/en/blog/2026/building-a-qnx-powered-cd-player);
  and chimed.c in https://github.com/doux124/qnx-chime.
  There is also an `asound_qnx.h` with a PCM routing-matrix API (Combadge).
  SALSA has no plugin or config support: `snd_pcm_open_lconf` and `snd_config_*` return ENXIO (Combadge).
- **The legacy QNX calls `snd_pcm_open_preferred()` and `snd_pcm_plugin_read()` [?]:** these are
  documented only for io-audio in QNX 6.x/7.x
  (https://www.qnx.com/developers/docs/7.0.0/com.qnx.doc.neutrino.audio/topic/libs/snd_pcm_open_preferred.html).
  I could not confirm that QNX 8's libasound exports them. Check on the Pi with
  `nm -D /usr/lib/libasound.so.5 | grep -E 'open_preferred|plugin_read'`. Write the gate against the ALSA
  API (`snd_pcm_readi`); every QNX 8 project I found does that.
- **There are no public QNX 8 docs for io-snd [V/?]:** the QNX 8 URLs for io-audio and
  deva-ctrl-usb return 404. The 8.0 migration guide says: "Because this initial version of QNX SDP 8.0
  does not include an audio framework, no audio playback or capture is possible."
  (https://www.qnx.com/developers/docs/8.0/com.qnx.doc.qnxsdp.migration/topic/audio.html). That explains
  why our SDP 8.0.0 tree has no audio. Audio arrived later, as separate packages.

**Exact package IDs [V]** (from the CTI repo root `qsc_install_packages.list`, "Section 8: Audio support",
and from qnx-ports/qsc-apk APKBUILDs):

| QSC package ID | version | target apk name | contents |
|---|---|---|---|
| `com.qnx.qnx800.target.sound.io_snd` | 1.0.0.00247T202506201141L | `qnx-io-snd` (+ `-dev`, `-utils`: snd_info/wave/waverec) | io-snd, mixer/splitter DLLs, driver headers in -dev |
| `com.qnx.qnx800.target.sound.alsa` | 1.0.0.00247T202506201141L | `qnx-alsa`, `qnx-alsa-dev` | libasound.so.5 (SALSA), aplay/arecord, headers |
| `com.qnx.qnx800.target.sound.usb` | 1.0.0.00247T202506201141L | `qnx-io-snd-usb` | `sndrv-ctrl-usb.so`, `io_snd_usb.conf` ("QNX sound - USB Audio Class Driver") |
| `com.qnx.qnx800dev.target.rpi4_snd.src` / `com.qnx.qnx800.target.rpi4_snd.src` | 1.0.0.00275 (dev) / 1.0.0.00247 | none | **Pi 4 only**: source for `sndrv-ctrl-bcm2711_pcm` (I2S), `sndrv-ctrl-bcm2711_pwm` (jack) and `sndrv-mixer-wm8960`; Apache-2.0 |
| `com.qnx.qnx800.target.sound.intel` | ? | none | HDA, x86 only; listed in https://github.com/StephenSook/pull-over/blob/main/docs/spikes/S1.md |

- [V] The QSC CLI refused to download these packages non-interactively (`HttpUnauthorizedException`).
  You need a myQNX login in the QSC GUI (Pull Over S1). On the Pi itself, QNX's apk repository
  (`repo.oss.qnx.com`) provides `qnx-alsa`/`qnx-alsa-dev` (Pull Over S1, Combadge) and `qnx-usb-dev`
  (Beacon's micd README: `sudo -n apk add qnx-usb-dev`).
  **[I] The easiest way to get the gate's build headers is `apk add qnx-alsa-dev` on the Pi.** You can
  also build the gate natively there; QSTI ships `cc`.
- **Security policy [V]:** with an enforced secpol, a process of a non-audio type gets
  `cannot open /dev/snd/pcmC0D0p: Operation not permitted` (openMHA codelab, "Enforce" step). This is
  the mechanism the mic gate needs: only the gate's type may open `/dev/snd/pcmC*c`.

## 2. USB Audio Class capture on QNX 8 / Pi 5

- **Driver exists [V]:** `sndrv-ctrl-usb.so` for aarch64le, package `com.qnx.qnx800.target.sound.usb`.
  It is on the Pi 5 QSTI by default.
- **UAC1 vs UAC2 [?]:** no QNX source states which UAC versions it supports. The USB launcher rules
  define both `USB_AUDIO_PROTOCOL_1_0 = 0x00` and `USB_AUDIO_PROTOCOL_2_0 = 0x20` (CTI
  `system/etc/usblauncher/rules.lua`). That proves nothing about the driver. **Use a UAC1 device.**
  Every cheap dongle is UAC1, and UAC1 is the only class with a field report.
  The QNX 7 docs for `deva-ctrl-usb.so` (options `vid`, `did`, `busno`, `devno`, `iface`,
  `max_fragsize`, `rx_voices`/`tx_voices`) suggest a similar option set
  (https://www.qnx.com/developers/docs/7.0.0/com.qnx.doc.neutrino.utilities/topic/d/deva-ctrl-usb.so.html).
  Beacon notes that `use sndrv-ctrl-usb.so` showed no option relevant to the failure.
- **USB host on RP1 [V]:** the Pi 5 BSP ships `io-usb-otg` with `devu-hcd-dwc3-xhci.so` for both RP1
  xHCI controllers. Exact command:
  `io-usb-otg -v -d dwc3-xhci ioport=0x1f00200000,irq=0xbf,iosize=0x100000,bmstr=0x1000000000,ioport=0x1f00300000,irq=0xc4,iosize=0x100000,bmstr=0x1000000000`.
  It needs `msix-rp1 --mode=config 31e,36e` and `gpio-rp1 set 42 a2 pn; gpio-rp1 set 43 a2 pu` first
  (BSP Driver Commands, https://www.qnx.com/developers/docs/BSP8.0/com.qnx.doc.bsp_raspberrypi.bcm2712.rpi5_8.0/topic/driver_commands.html;
  CTI `targets/rpi5/snippets/system_files.custom` `usb_start.sh`). Bulk transfers (mass storage) and
  high-speed microframe isochronous transfers (UVC video) work [3P Beacon].
  If USB dies, restart it with `sudo sh /usr/etc/usb_start.sh` [3P Beacon].
- **Field reports of actual USB-mic capture on QNX 8 Pi 4/5:** **none found that succeeded.** The only
  hands-on attempt (Beacon, Pi 5, C270) failed as described in the Bottom line. Beacon then got
  **Bluetooth HFP capture** working through BTstack on the on-board UART. Another team (Pull Over)
  tried QEMU only and could not enumerate QEMU's `usb-audio` device.
  The Devpost forum's topic list (page 1, read 2026-12-15) has no audio thread. r/QNX search found
  nothing relevant.

## 3. Audio in the Pi 5 BSP or QSTI

- **BSP [V]:** the Pi 5 BSP's supported-driver list is: startup, I2C, network, SD/MMC, serial, SPI,
  PCI, USB host, watchdog. **No audio at all** (Release Notes, build 381 / 568 / 738;
  https://www.qnx.com/developers/docs/BSP8.0/com.qnx.doc.bsp.releasenotes/topic/rel_sdp80.bsp.broadcom.rpi5.bcm2712.html;
  Driver Commands page). The BSP is classed as "Experimental Software".
- **QSTI / CTI [V]:** "The Raspberry Pi 5 can play audio to a USB headset (default)", via
  `mmrplay -a "alsa:default"` or `"alsa:USB"` (QSTI next-steps). The Pi 5 CTI snippet says:
  "No RPI5 specific drivers yet, left the RPI4 ones commented out". The Pi 4 drivers are
  `sndrv-ctrl-bcm2711_pcm` (I2S) and `sndrv-ctrl-bcm2711_pwm` (3.5 mm jack).
  **So on the Pi 5 there is no I2S, no HDMI audio and no PWM audio. USB is the only audio driver.**
  (The Pi 5 has no 3.5 mm jack.)

## 4. Plan B options

| Option | QNX 8 Pi 5 support (verified) | Effort / risk | Verdict |
|---|---|---|---|
| **A. Pi Pico (or ESP32-S2/S3) + mic, streaming 16 kHz/16-bit PCM over USB CDC-ACM** | `devc-serusb`: "Driver for USB-to-serial adaptors and USB CDC ACM devices … automatically detects ACM devices, based on the USB Class code"; it uses bulk endpoints (`rx_urbs` "URBs for BulkIn") [V https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.utilities/topic/d/devc-serusb.html]. It is in our SDP. QSTI's usblauncher does **not** auto-start it for generic ACM devices (its `char_devices` list names only FTDI, Prolific and similar adaptors) [V CTI rules.lua], so start it yourself. Pico mic code: https://github.com/ArmDeveloperEcosystem/microphone-library-for-pico (analog and PDM mics) [V] | Low. Bulk transfers avoid both known failures [I]. About a day of firmware: read mic, frame it (seq no + CRC), write over CDC | **Pick this** |
| A2. Same MCU, but over the Pi's UART (GPIO header) via `devc-serpl011-rpi5` | BSP driver [V]; extra UARTs need `msix-rp1 --mode=config 43,45` (CTI `post_start.~10.hardware`) [V] | Low-medium: no USB at all; baud-rate headroom for 16 kHz mono needs checking [I] | Fallback if USB itself misbehaves |
| B. Bluetooth HFP headset via BTstack | Beacon reports HFP capture working on Pi 5 [3P] | High: port and integrate BTstack | Only if A fails |
| C. SPI ADC (MCP3008/MCP3201) + analog mic (MAX9814/MAX4466) | `spi-dwc -c /etc/system/config/spi/spi.conf` is in the BSP (bus `spi0` base `0x1f00050000`; needs `msix-rp1 --mode=config 19lll`, `gpio-rp1 set 7-8 a0 pu; gpio-rp1 set 9-11 a0 pd`) [V BSP, CTI]. Device node `/dev/io-spi/spi0/dev0`, used through `open/read/write` and `devctl(DCMD_SPI_DATA_XCHNG …)` [V https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.spi_framework/topic/spi_ch_overview.html]. Sample client: `common/rpi_spi` and `mcp-3008-joystick` in https://gitlab.com/qnx/projects/hardware-component-samples [V] | Medium. One SPI transaction per sample, paced from user space. Sample-clock jitter makes it poor audio, but it may be fine as a "detectable leak" demo [I] | Weak plan C |
| D. I2S MEMS mic (INMP441 / SPH0645 / ICS-43434) on RP1 I2S | **No QNX driver for Pi 5.** RP1 I2S is Synopsys DesignWare IP with RP1 DMA, pins GPIO18-21 (alt A2 = I2S0 clock producer; A4 = I2S1 consumer) [V Raspberry Pi white paper https://pip-assets.raspberrypi.com/categories/1259-audio-camera-and-display/documents/RP-009699-WP-1-Using+the+I2S+peripherals+on+Raspberry+Pi+SBCs.pdf; `gpio-rp1` doc example "set 20 a4 (I2S1_SDI0)"]. You would need a new `sndrv-ctrl-*` io-snd driver (headers in `qnx-io-snd-dev`; model on `rpi4_snd.src`), or a user-space DW-I2S register driver behind PCIe/MSI-X | High: a driver from scratch | Not for this hackathon |
| E. PDM mic straight to the Pi 5 | [?] No QNX support found | High | No |

**Why A [I]:** it is the only option that avoids every known-broken QNX component: io-snd
`BLOCK_TRANSFER`, xHCI 1 ms isochronous scheduling, and the missing RP1 I2S driver. It uses only
`devc-serusb`, which is documented and in our SDP.
It also strengthens the story. The mic gate opens `/dev/serusbN` exclusively, and secpol denies that
path to the client type, exactly as it would deny `/dev/snd/pcmC0D1c`. The Pico can also embed a
sequence counter, so the independent recording sink can count frames.
It is honest to describe it as "a USB microphone module". Do not call it "USB Audio Class".
Keep the gate's capture back end pluggable, with `snd` / `serusb` / `synthetic` sources behind one
interface. Then you can swap in a working UAC path later without touching the gate logic.

## 5. GPIO on QNX 8 / Pi 5 (paw switch + capture LED)

- **Resource manager [V]:** `rpi_gpio` serves `/dev/gpio`, with one file per GPIO `0..27` plus `msg`.
  The Pi 5 image starts it as `rpi_gpio -u 522:522 &` then `waitfor /dev/gpio` (CTI
  `targets/rpi5/snippets/post_start.~23.rpi_resmgrs`). Usage: `rpi_gpio [-m PATH] [-p PRIO] [-s SHMEM_PATH] [-u UID] [-v] [-r 3|4|5]`.
  It auto-detects `RaspberryPi5`, CM5 and Pi 500 through `uname` (source:
  https://gitlab.com/qnx/projects/rpi-gpio `resmgr/rpi_gpio.use`, `resmgr/main.c`, `resmgr/rp1_gpio.c`;
  QSTI page https://www.qnx.com/developers/docs/qnxeverywhere/com.qnx.doc.target_images/topic/qsti/qnxos_on_rpi.html).
- **Shell [V]** (rpi_gpio.use):
  ```sh
  echo -n out > /dev/gpio/16 ; echo -n on > /dev/gpio/16     # LED on (GPIO16 = header pin 36)
  echo -n off > /dev/gpio/16                                  # LED off
  echo -n in  > /dev/gpio/20 ; cat /dev/gpio/20               # read button (prints 0/1)
  ```
  The text commands are `in`, `out`, `on`, `off` and `pwm` (resmgr/main.c). There is no pull-up from
  the shell. Use the msg API, or `gpio-rp1 set 20 ip pu` (a debug tool: it writes the registers
  directly, behind the resource manager's back; see the BSP gpio-rp1 page).
- **C API [V]:** `open("/dev/gpio/msg", O_RDWR)` and `MsgSend` with `rpi_gpio_msg_t`
  (`.hdr.type=_IO_MSG`, subtypes `RPI_GPIO_SET_SELECT` / `GET_SELECT` / `WRITE` / `READ` / `ADD_EVENT` /
  `PWM_SETUP` / `PWM_DUTY` / `PUD`; header `sys/rpi_gpio.h`, `RPI_GPIO_IOMGR = _IOMGR_PRIVATE_BASE + 35`).
  The simplest route is the QNX sample wrapper `common/rpi_gpio` in hardware-component-samples.
  **The `led-button` sample is exactly our paw + LED case:** `rpi_gpio_setup_pull(GPIO20, GPIO_IN, GPIO_PUD_UP)`,
  `rpi_gpio_add_event_detect(GPIO20, coid, GPIO_RISING|GPIO_FALLING, id)` delivering a pulse, then
  `MsgReceivePulse`, and `rpi_gpio_output(GPIO16, GPIO_HIGH/LOW)`. It wires the button to GPIO20 (pin 38)
  to GND, and the LED to GPIO16 (pin 36). The sample debounces in software because it "sometimes gets
  duplicate events on button up".
  https://gitlab.com/qnx/projects/hardware-component-samples/-/tree/main/led-button
  Python: `import rpi_gpio as GPIO`, with RPi.GPIO-like calls
  (https://www.qnx.com/developers/docs/qnxeverywhere/com.qnx.doc.interfacing/topic/rpi/rpi_GPIO-apis.html).
- **Pi 5 caveats:**
  - [V] `rpi_gpio` numbers are BCM/header GPIO numbers 0-27. On the Pi 5 these are RP1 bank 0 at
    `0x1f000d0000`. Physical pin numbers apply only in Python `BOARD` mode.
  - [V] Edge interrupts need RP1 MSI-X. The image runs `msix-rp1 --mode=config 0` ("Enable the GPIO
    interrupts at MSIX").
  - [V] Do not touch the on-board RP1 GPIOs above 27: 32 is ETH reset, 42/43 are USB VBUS/overcurrent
    (driving 42 low cuts USB power), 45 is the fan PWM.
  - [V] The samples repo says the samples were "tested on Raspberry Pi 4B … Recent updates should also
    enable these samples to run on Raspberry Pi 5". So Pi 5 event detection is not fully proven.
  - [I] For the trust story, the gate must be the only process that can open `/dev/gpio/msg`, or at
    least the LED pin. Otherwise the client could drive the "capture" LED itself. Use secpol and
    permissions. `rpi_gpio` already drops to uid 522.

## 6. Speaker output on Pi 5 under QNX (brief)

- [V] USB headset or dongle playback is QNX's documented default on Pi 5: `aplay -f S16_LE -r 44100 file`,
  or `mmrplay -a "alsa:USB" file` (QSTI next-steps).
- [3P] Nobody has reported hearing USB playback on Pi 5. Beacon never tested it because no device was
  attached.
- [I] USB playback uses 1 ms isochronous OUT endpoints. If Beacon's xHCI diagnosis is right, playback
  may fail too. Test it in the same session.
- [V] There is no HDMI audio, I2S DAC or PWM jack driver for Pi 5. The `rpi4_snd.src` I2S/PCM5102 path
  is Pi 4 only (CD-player blog).
- [3P] Bluetooth A2DP via BTstack worked on Pi 5 (Beacon).
- **Plan B for the nanny speaker [I]:** send approved phrase PCM to the same Pico over CDC, and drive an
  I2S DAC/amp (MAX98357A) from the Pico. Alternatively, the nanny streams the phrase to the
  host/recording sink and the laptop plays it. Either way the nanny still owns the only path to the
  speaker.

---

## First hardware session: exact USB-mic test (about 15 min, as root: `su root`)

Bring three devices: (1) a USB **headset** or dongle with mic + out (C-Media style, UAC1, full-speed);
(2) a capture-only USB mic, if available; (3) a USB stick (proves USB bulk transfers work).
Plug in device (1) **before** step 3.

```sh
# 0. What image / package versions are we on? (record all output in HARDWARE-BRINGUP.md)
uname -a
apk info -v 2>/dev/null | grep -i -E 'snd|alsa|usb|xhci'      # e.g. qnx-io-snd, qnx-io-snd-usb, qnx-devu-hcd-dwc3-xhci
apk update >/dev/null 2>&1; apk search -v qnx-devu-hcd-dwc3-xhci qnx-io-snd-usb qnx-alsa-dev 2>/dev/null   # newer builds?

# 1. Audio stack present and running?
ls -l /usr/lib/dll/sndrv-* /lib/dll/sndrv-* /usr/lib/dll/snd-* 2>/dev/null
which io-snd arecord aplay amixer snd_info waverec
pidin -p io-snd ar
cat /usr/etc/system/config/sound/io_snd.conf
ls -l /dev/snd

# 2. Does USB see the device as Audio class? Note speed + endpoint bInterval of the iso IN endpoint.
usb -vvv | tee /tmp/usb.txt | grep -i -E 'audio|class|speed|interval|vendor|product'

# 3. Restart io-snd with the device attached and watch its log
slay io-snd; sleep 1
io-snd -vvvv -c /usr/etc/system/config/sound/io_snd.conf
sleep 2; ls -l /dev/snd                      # PASS-A: a pcmC<n>D<m>c node exists
slog2info | grep -i -E 'snd|ado_|audio|BLOCK_TRANSFER|xhci|usb' | tail -60
snd_info 2>/dev/null                         # lists cards/devices (from qnx-io-snd-utils)

# 4. Capture 5 s (ALSA-style arecord; check `arecord --help` first if a flag is rejected)
arecord -d 5 -f S16_LE -r 48000 -c 1 /tmp/mic48k.wav ; echo rc=$?
arecord -d 5 -f S16_LE -r 16000 -c 1 /tmp/mic16k.wav ; echo rc=$?   # io-snd may resample
# If -d is not supported:  arecord -f S16_LE -r 16000 -c 1 /tmp/mic16k.wav & sleep 5; slay arecord
ls -l /tmp/mic*.wav      # expected about 44 + rate*2*5 bytes
#   48k: about 480 044 B   16k: about 160 044 B

# 5. Is it real sound, not zeros? Clap/talk during capture, then copy to the Mac and look at it:
#    (Mac) scp qnxuser@qnxpi:/tmp/mic16k.wav . && python3 -c "import wave,array,math;w=wave.open('mic16k.wav');print(w.getparams());a=array.array('h',w.readframes(w.getnframes()));print('rms',math.sqrt(sum(x*x for x in a)/max(1,len(a))),'max',max(map(abs,a),default=0))"
#    On the Pi, a quick zero check:  od -An -tx1 -j44 -N64 /tmp/mic16k.wav

# 6. Playback check for the nanny path (same device)
aplay /tmp/mic16k.wav            # or: mmrplay -a "alsa:USB" /tmp/mic16k.wav

# 7. Repeat steps 3-5 with the capture-only mic (device 2)
```

**Go/no-go:**
- **PASS** = a `pcm…c` node appears, *and* a 5 s WAV of the right size has a clap clearly above the
  noise floor (RMS of a clap window well above a silence window).
- **FAIL-A** = `io-snd` exits with `PCM devices are required to support BLOCK_TRANSFER mode`, or no
  `pcm…c` node appears.
- **FAIL-B** = a node appears, but the WAV is all zeros, or `arecord` blocks or overruns with no data.
  This matches Beacon's xHCI finding.

On FAIL-A or FAIL-B, stop and switch to plan B. Save the `slog2info` lines for a QNX mentor report.
Beacon reported the same bug class, so cite their repo.

**Plan B smoke test (same session, if a Pico running a CDC test-tone firmware is ready):**
```sh
usb -vvv | grep -i -E 'class|vendor|product'      # expect a CDC/Comms (02) interface
which devc-serusb || ls /proc/boot /system/bin | grep serusb   # copy it from our SDP aarch64le tree if missing
devc-serusb -d path=/dev/usb/io-usb-otg &          # auto-detects ACM by class; or pin it: -d vid=0x..,did=0x..,busno=..,devno=..
sleep 1; ls -l /dev/serusb*
dd if=/dev/serusb1 of=/tmp/pico.raw bs=512 count=200   # then check the known test pattern/sequence numbers on the Mac
```
(Set raw mode in the gate code with `tcgetattr`/`cfmakeraw`/`tcsetattr`. Do not rely on shell `stty` syntax.)

## Plan B ranking

1. **Pico/ESP32 mic → USB CDC-ACM → `devc-serusb` → mic gate** (bulk transfers; avoids every known-broken
   piece; tamper-evident framing; about a day of firmware). *Chosen.*
2. Same MCU over the GPIO-header UART (`devc-serpl011-rpi5`). Use it if USB enumeration or bulk
   transfers misbehave.
3. Bluetooth HFP via BTstack. Proven by one team, but a big integration.
4. SPI ADC + analog mic via `spi-dwc` (`/dev/io-spi/spi0/dev0`). Works with documented parts; the
   audio quality is the weak point.
5. RP1 I2S MEMS mic. Needs a new io-snd driver for RP1 DesignWare I2S + DMA; out of scope.

## Open unknowns to close on hardware

- Whether the Sept-2026 QSTI (`0.5.0.00050`) or newer apk builds of `qnx-devu-hcd-dwc3-xhci` /
  `qnx-io-snd-usb` fix either failure (step 0 shows the versions).
- Whether QNX 8 libasound still exports `snd_pcm_open_preferred` / `snd_pcm_plugin_read`
  (`nm -D /usr/lib/libasound.so.5`).
- Whether `sndrv-ctrl-usb.so` supports UAC2.
- Whether `rpi_gpio` edge events are reliable on Pi 5 (run the `led-button` sample first).
