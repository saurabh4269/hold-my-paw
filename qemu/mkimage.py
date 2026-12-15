#!/usr/bin/env python3
"""Build a Holdwell QEMU image.

usage: qemu/mkimage.py MODE [--topo qemu|pi] [--leaky] [--no-policy-file]
  MODE   open      no security policy; everything root and untyped (control boot)
         generate  secpolgenerate learns the legitimate system (never run the attack battery here)
         enforce   qemu/holdwell.policy compiled and pushed at boot
  --topo qemu  one board driver fed by the rig's serial wire (default)
         pi    the Raspberry Pi 5 process layout: fakegpio stands in for rpi_gpio, one board driver
               instance serves paw+LED from GPIO20/GPIO16 (the code path used on the Pi), another
               serves the mic from the wire; the rig's paw bytes move the fake GPIO pin ("finger")
  --leaky      use the mutation build of the gate that ignores releases (proves the sink sees leaks)
  --no-policy-file  enforce mode, but leave secpol.bin out of the image (fault test: the boot's
               secpolpush fails, and the gate, started with -S, must refuse to serve)
Output: build/qemu-<mode>[-pi][-leaky][-nopolicy]/holdwell.ifs
"""
import argparse, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QNX = ROOT / 'tools' / 'qnx'   # native SDP if sourced, else the optional Docker wrapper
ap = argparse.ArgumentParser()
ap.add_argument('mode', choices=['open', 'generate', 'enforce'])
ap.add_argument('--topo', default='qemu', choices=['qemu', 'pi'])
ap.add_argument('--leaky', action='store_true')
ap.add_argument('--no-policy-file', action='store_true')
a = ap.parse_args()
if a.no_policy_file and a.mode != 'enforce':
    ap.error('--no-policy-file is for enforce mode')
name = (f'qemu-{a.mode}' + ('-pi' if a.topo == 'pi' else '') + ('-leaky' if a.leaky else '')
        + ('-nopolicy' if a.no_policy_file else ''))
out = ROOT / 'build' / name
out.mkdir(parents=True, exist_ok=True)
rel = f'build/{name}'
rr = subprocess.run([str(QNX), '--root'], capture_output=True, text=True)
if rr.returncode != 0:
    sys.exit(rr.stderr.strip() or 'tools/qnx failed')
R = rr.stdout.strip()   # where the project root is when mkifs runs
typed = a.mode != 'open'

policy = {
    'open': '',
    'generate': ' secpolgenerate -u -t 100\n LD_PRELOAD=/proc/boot/secpol-preload.so\n'
                ' procmgr_symlink /proc/boot/libsecpol-gen.so.1 /proc/boot/libsecpol.so.1\n secpolpush\n HOLDWELL_LEARN=1',
    'enforce': ' secpolpush /proc/boot/secpol.bin',
}[a.mode]
extra = {
    'open': '',
    'generate': 'secpolgenerate\nsecpol-preload.so\nlibsecpol-gen.so.1\n',
    'enforce': '' if a.no_policy_file else f'[perms=0444] secpol.bin={R}/{rel}/secpol.bin\n[perms=0555]\n',
}[a.mode]
if a.topo == 'pi':
    extra += f'fakegpio={R}/build/x86_64/fakegpio\n'
gate_bin = 'pawgate-leaky' if a.leaky else 'pawgate'
phr = sorted((ROOT / 'build' / 'phrases').glob('*.pcm'))
assert phr, 'run host/make_phrases.py first'
phrases = '\n'.join(f'phrases/{p.name}={R}/build/phrases/{p.name}' for p in phr)


def on(t):
    return f'on -T {t} /proc/boot/devc-ser8250' if typed else 'devc-ser8250'


b = (ROOT / 'qemu' / 'holdwell.build.in').read_text()
b = (b.replace('holdwell-slm.xml=@ROOT@/build/qemu-@MODE@/holdwell-slm.xml', f'holdwell-slm.xml=@ROOT@/{rel}/holdwell-slm.xml')
      .replace('pawgate=@ROOT@/build/x86_64/pawgate', f'pawgate=@ROOT@/build/x86_64/{gate_bin}')
      .replace('@ROOT@', R)
      .replace('@MODE@', name).replace('@POLICY@', policy).replace('@EXTRA@', extra)
      .replace('@PHRASES@', phrases).replace('@ON_WIRE@', on('wire_t')).replace('@ON_UPLINK@', on('uplink_t')))
(out / 'holdwell.build').write_text(b)


def comp(name, cmd, args='', typ=None, uid=None, depend=(), waitfor=None, stateless=False):
    x = [f'  <SLM:component name="{name}">', f'    <SLM:command>/proc/boot/{cmd}</SLM:command>']
    if args:
        x.append(f'    <SLM:args>{args}</SLM:args>')
    if typed and typ:
        x += [f'    <SLM:type>{typ}</SLM:type>', f'    <SLM:user>{uid}:{uid}</SLM:user>']
    st = ' state="stateless"' if stateless else ''
    for d in depend:
        x.append(f'    <SLM:depend{st}>{d}</SLM:depend>')
    # No service gets a terminal (the console is root-only): stdin /dev/null, output to a log file
    # that the rig copies into the run directory at the end.
    log = f'/dev/shmem/{name}.log'
    x += ['    <SLM:stdin>/dev/null</SLM:stdin>', f'    <SLM:stdout iomode="a">{log}</SLM:stdout>',
          f'    <SLM:stderr iomode="a">{log}</SLM:stderr>']
    if waitfor:
        x.append(f'    <SLM:waitfor wait="pathname">{waitfor}</SLM:waitfor>')
    x.append('  </SLM:component>')
    return '\n'.join(x)


comps = []
if a.topo == 'qemu':
    comps.append(comp('boardsim', 'boardsim', '-w /dev/ser2', 'boardsim_t', 1000, waitfor='/dev/spk0'))
    board = ['boardsim']
else:
    comps.append(comp('fakegpio', 'fakegpio', '', 'gpio_t', 522, waitfor='/dev/gpio/27'))
    comps.append(comp('board_mic', 'boardsim', '-w /dev/ser2 -s mic,spk -F 20', 'boardsim_t', 1000, ['fakegpio'], '/dev/spk0'))
    comps.append(comp('board_gpio', 'boardsim', '-w /dev/ser2 -R -s paw,led -G 20,16', 'boardsim_t', 1000, ['fakegpio'], '/dev/led'))
    board = ['board_mic', 'board_gpio']
# enforce: the gate refuses to serve unless this policy is in force (-S); see src/pawgate/pawgate.c
gate_args = '-S /proc/boot/secpol.bin' if a.mode == 'enforce' else ''
comps.append(comp('pawgate', 'pawgate', gate_args, 'pawgate_t', 1001, board, '/dev/pawmic'))
comps.append(comp('nanny', 'nanny', '', 'nanny_t', 1002, board[:1], '/dev/nanny'))
comps.append(comp('toyai', 'toyai', '-o /dev/ser3', 'toyai_t', 1003, ['pawgate', 'nanny'], stateless=True))
(out / 'holdwell-slm.xml').write_text('<?xml version="1.0"?>\n<!-- Holdwell supervision (slm), generated by qemu/mkimage.py -->\n'
                                      '<SLM:system>\n' + '\n'.join(comps) + '\n</SLM:system>\n')

cmds = []
if a.mode == 'enforce' and not a.no_policy_file:
    cmds.append(f'secpolcompile -o {rel}/secpol.bin qemu/holdwell.policy')
cmds.append(f'mkifs -r {R} {rel}/holdwell.build {rel}/holdwell.ifs')
r = subprocess.run([str(QNX), ' && '.join(cmds)], capture_output=True, text=True)
sys.stdout.write('\n'.join(l for l in (r.stdout + r.stderr).splitlines() if not l.startswith(('QNX_', 'MAKEFLAGS'))) + '\n')
print(f'{rel}/holdwell.ifs' if r.returncode == 0 else 'FAILED')
sys.exit(r.returncode)
