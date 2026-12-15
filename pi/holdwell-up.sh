#!/bin/sh
# Start Hold My Paw on a Raspberry Pi 5 running the QNX 8.0 Quick Start Target Image. Run as root.
#   SINK=<laptop-ip>:5582 MIC=pico|sndmic ./holdwell-up.sh open|learn|enforce|stop
#   open     : no security policy (control; same as the QEMU "open" boot)
#   learn    : like enforce, but no policy is pushed (run under secpolgenerate to learn rules)
#   enforce  : push pi-secpol.bin, restart rpi_gpio and devc-serusb with their own types, start
#              every Hold My Paw service with its type and uid (same as the QEMU "enforce" boot)
# Wiring: paw button GPIO20 (pin 38) to GND; LED GPIO16 (pin 36) via 330 ohm to GND.
set -u
H=${H:-/data/holdwell}
MODE=${1:-open}
MIC=${MIC:-pico}
SINK=${SINK:-}
cd "$H" || exit 1
mkdir -p "$H/logs"   # service output; host/hw_board_feed.py follows logs/board-gpio.log for the parent view

stop_all() {
    # stop the respawn loops first, then the services
    if [ -f "$H/logs/respawn.pids" ]; then
        for p in $(cat "$H/logs/respawn.pids"); do kill "$p" 2>/dev/null; done
        rm -f "$H/logs/respawn.pids"
    fi
    slay -f toyai nanny pawgate boardsim sndmic 2>/dev/null
    sleep 1
}

# respawn NAME CMD...: restart a service when it dies (the QEMU image uses slm for this). A client
# killed mid-hold comes back with nothing until a new press (pawgate rule R5); a killed gate comes
# back with the mic closed and the LED off (R7).
respawn() {
    n=$1; shift
    ( while :; do "$@" </dev/null >>"$H/logs/$n.log" 2>&1; echo "respawn: $n exited rc=$?" >>"$H/logs/$n.log"; sleep 1; done ) &
    echo $! >>"$H/logs/respawn.pids"
}

if [ "$MODE" = stop ]; then stop_all; exit 0; fi
[ -n "$SINK" ] || { echo "set SINK=<laptop-ip>:5582 (the laptop runs host/sink.py)"; exit 2; }
stop_all

# GPIO20 input with pull-up (rpi_gpio's shell interface has no pull-up control)
gpio-rp1 set 20 ip pu || echo "warning: gpio-rp1 not found; use an external 10k pull-up to 3V3"

if [ "$MODE" = enforce ] || [ "$MODE" = learn ]; then
    T() { echo "on -T $1 -u $2"; }
    if [ "$MODE" = learn ]; then
        # secpolgenerate must already be running (HARDWARE-BRINGUP step 8b); no policy is pushed and
        # Hold My Paw's device files get group/other access because no mount_point rule sets them yet.
        export HOLDWELL_LEARN=1
    else
        secpolpush "$H/pi-secpol.bin" || { echo "secpolpush failed"; exit 3; }
    fi
    # Re-type the drivers that front our hardware so that only our drivers can reach them.
    # Their command lines are the ones the image boots with (HARDWARE-BRINGUP step 1 records them
    # with 'pidin -p <name> arg'); override with RPI_GPIO_CMD / SERUSB_CMD / IOSND_CMD if they differ.
    slay rpi_gpio; sleep 1; on -T gpio_t ${RPI_GPIO_CMD:-rpi_gpio} & sleep 1; waitfor /dev/gpio/20 5
    if [ "$MIC" = pico ]; then
        slay devc-serusb 2>/dev/null; sleep 1
        on -T usbser_t ${SERUSB_CMD:-devc-serusb -d path=/dev/usb/io-usb-otg} & sleep 2
    else
        [ -n "${IOSND_CMD:-}" ] || { echo "set IOSND_CMD to io-snd's boot command line (pidin -p io-snd arg)"; exit 3; }
        slay io-snd; sleep 1; on -T snd_t $IOSND_CMD & sleep 2
    fi
else
    T() { echo ""; }
fi
[ "$MIC" = pico ] && { [ -e /dev/serusb1 ] || { devc-serusb -d path=/dev/usb/io-usb-otg & sleep 2; }; }

# board: paw + LED on GPIO; mic from the Pico (plan B) or io-snd (plan A, sndmic)
$(T boardsim_t 1000:1000) ./boardsim -G 20,16 -s paw,led -w none </dev/null >>"$H/logs/board-gpio.log" 2>&1 &
if [ "$MIC" = pico ]; then
    $(T boardsim_t 1000:1000) ./boardsim -w /dev/serusb1 -s mic </dev/null >>"$H/logs/board-mic.log" 2>&1 &
else
    $(T sndmic_t 1000:1000) ./sndmic -d default -r 48000 </dev/null >>"$H/logs/sndmic.log" 2>&1 &
fi
waitfor /dev/mic0 10; waitfor /dev/paw 10
# enforce: the gate also checks for itself that this policy is in force (-S), else it never serves
GATE_ARGS=""; [ "$MODE" = enforce ] && GATE_ARGS="-S $H/pi-secpol.bin"
respawn pawgate $(T pawgate_t 1001:1001) ./pawgate $GATE_ARGS
waitfor /dev/pawmic 10
if [ -e /dev/spk0 ]; then $(T nanny_t 1002:1002) ./nanny -d "$H/phrases" </dev/null >>"$H/logs/nanny.log" 2>&1 & fi
# no terminal for any service (as in QEMU: secpol does not stop TIOCSTI on a held terminal)
respawn toyai $(T toyai_t 1003:1003) ./toyai -o "tcp:$SINK"
sleep 1
pidin -f a_n | grep -E 'boardsim|pawgate|nanny|toyai|sndmic|rpi_gpio|serusb'
echo "Hold My Paw up ($MODE, mic=$MIC, sink=$SINK). Press the paw and talk. Logs: $H/logs/"
