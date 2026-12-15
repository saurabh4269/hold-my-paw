#!/bin/sh
# Hold My Paw full test suite: clean build for both targets, host self-tests, six QEMU runs, results.
#   tests/run_all.sh            (from projects/paw-mic; QEMU runs one at a time)
# Writes runs/suite-{open,enforce,leaky,pi,faults,nopolicy}/ and runs/RESULTS.md (summary.json,
# report.html and the verifier output of each suite run are kept in git; so are the raw event logs
# of suite-enforce, so the parent view and the toy mock can replay it from a fresh clone, and of
# suite-faults and suite-nopolicy, which the verifier self-test mutates).
set -u
cd "$(dirname "$0")/.." || exit 1
QNX=tools/qnx   # native SDP if sourced (source qnxsdp-env.sh), else the optional Docker wrapper
LOG=runs/suite.log
mkdir -p runs
: > "$LOG"
fail=0
step() { printf '\n== %s\n' "$*" | tee -a "$LOG"; }
ok()   { printf 'PASS  %s\n' "$*" | tee -a "$LOG"; }
bad()  { printf 'FAIL  %s\n' "$*" | tee -a "$LOG"; fail=1; }

step "1. clean build: x86_64 (QEMU) and aarch64le (Raspberry Pi 5), -Werror"
rm -rf build/x86_64 build/aarch64le
if $QNX 'make all leaky' >>"$LOG" 2>&1; then
    n=$(ls build/x86_64 build/aarch64le | grep -c -E '^(boardsim|pawgate|toyai|nanny|hostile|fakegpio|pawgate-leaky)$')
    [ "$n" -eq 14 ] && ok "build: 7 programs x 2 architectures" || bad "build: expected 14 binaries, found $n"
else
    bad "build (see $LOG)"
fi
file build/aarch64le/pawgate | tee -a "$LOG"

step "2. phrases, Pi policy compile, QEMU images"
python3 host/make_phrases.py >>"$LOG" 2>&1 && ok "approved phrase set + manifest" || bad "make_phrases"
$QNX 'secpolcompile -o build/pi-secpol.bin pi/holdwell-pi.policy' >>"$LOG" 2>&1 \
    && ok "pi/holdwell-pi.policy compiles" || bad "pi policy compile"
for args in "open" "enforce" "open --leaky" "enforce --topo pi" "enforce --no-policy-file"; do
    python3 qemu/mkimage.py $args >>"$LOG" 2>&1 && ok "image: mkimage.py $args" || bad "image: mkimage.py $args"
done

step "3. host self-tests"
python3 -m py_compile host/*.py && ok "host scripts compile" || bad "py_compile"
python3 tests/test_verify.py >>"$LOG" 2>&1 && ok "verifier planted-fault self-test ($(tail -1 "$LOG"))" || bad "test_verify"
python3 tests/test_pico_watermark.py >>"$LOG" 2>&1 && ok "Pico firmware watermark vs sink decoder ($(tail -1 "$LOG" | cut -d';' -f1))" || bad "test_pico_watermark"
sh -n pi/holdwell-up.sh && ok "pi/holdwell-up.sh syntax" || bad "holdwell-up.sh syntax"

if [ "$fail" -ne 0 ]; then
    # Never boot stale or missing images: results from them would not describe this source.
    printf '\nSUITE FAIL before the QEMU runs (build, images or self-tests); see %s\n' "$LOG" | tee -a "$LOG"
    exit 1
fi

step "4. QEMU runs (full scenario: 56 held windows incl. double presses and sub-debounce taps, kills, reconnect, 2 attack batteries)"
run() {  # name rig-args...
    name=$1; shift
    rm -rf "runs/suite-$name"
    python3 host/rig.py --out "runs/suite-$name" "$@" > "runs/suite-$name.out" 2>&1
    rc=$?
    last=$(grep -E '^(OVERALL|MUTATION)' "runs/suite-$name.out" | tail -1)
    [ $rc -eq 0 ] && ok "suite-$name: $last" || bad "suite-$name: rc=$rc $last"
}
run open    --mode open
run enforce --mode enforce
run leaky   --mode open --image qemu-open-leaky --expect-leak
run pi      --mode enforce --image qemu-enforce-pi
step "4b. fault injection (mic lost mid-hold, paw light can't turn on; policy file missing at boot)"
run faults   --mode enforce --scenario faults
run nopolicy --mode enforce --scenario nopolicy --image qemu-enforce-nopolicy

step "5. results"
python3 tests/test_verify.py >>"$LOG" 2>&1 && ok "verifier self-test again, on this suite's fault runs ($(tail -1 "$LOG"))" \
    || bad "test_verify on this suite's runs"
python3 tests/results.py runs/suite-open runs/suite-enforce runs/suite-leaky runs/suite-pi runs/suite-faults \
    runs/suite-nopolicy > runs/RESULTS.md \
    && ok "runs/RESULTS.md written" || bad "results.py"
[ $fail -eq 0 ] && echo "SUITE PASS" | tee -a "$LOG" || echo "SUITE FAIL" | tee -a "$LOG"
exit $fail
