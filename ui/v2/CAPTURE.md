# Hold My Paw UI v2: how to film it

Everything renders from the committed enforced QEMU run (`runs/suite-enforce`, SUITE PASS at `2f6112a`)
through the same feed the original parent view and toy mock use (`host/parentd.py`'s `state()` and
`toy_state()`), plus `/results` (counts parsed from that run's `summary.json`). Run from the repo root.

## 1. Start the server

```sh
python3 ui/v2/serve.py runs/suite-enforce                 # frozen moments via ?at= (screenshots)
python3 ui/v2/serve.py runs/suite-enforce --replay        # plays the run back live, from its first event
python3 ui/v2/serve.py runs/suite-enforce --replay --start 38   # live, starting 38 s in (re-shoot one stretch)
```

Live during a real QEMU run (rig writing into the run directory): `python3 ui/v2/serve.py runs/<run>`.

Pages (all at http://127.0.0.1:5584/):

| Page | Size | What |
|---|---|---|
| `film.html` | 1920x1080 | the split screen: toy left, parent's phone right, one feed |
| `toy.html` | any (designed 960x1080) | the toy surface alone |
| `phone.html` | 1920x1080 | the parent's phone alone, with the closing line |
| `parent.html` | phone width | the parent app itself (open it on a real phone with `--host 0.0.0.0`) |

Add `?at=SECONDS` to freeze any page at that moment of the run, and `&theme=night` for the bedtime look.

## 2. One command per state (1920x1080 PNG, headless Chrome)

With the plain server (step 1, first line) running:

```sh
ui/v2/shoot.sh film.html 2.5   ui/v2/screenshots/film-01-idle.png                  # bear alone, paw never pressed
ui/v2/shoot.sh film.html 9.5   ui/v2/screenshots/film-02-listening.png             # paw held, light on, phone "Listening"
ui/v2/shoot.sh film.html 10.9  ui/v2/screenshots/film-03-let-go-bear-replies.png   # let go, light off, bear replies
ui/v2/shoot.sh film.html 23.5  ui/v2/screenshots/film-04-ai-app-killed-paw-held.png  # AI app killed: hand on paw, light off
ui/v2/shoot.sh film.html 40.5  ui/v2/screenshots/film-05-gate-killed-paw-held.png  # mic gate killed: hand on paw, light off
ui/v2/shoot.sh film.html 72.6  ui/v2/screenshots/film-06-hostile-ai-attacks.png    # attack battery running, still 0
ui/v2/shoot.sh film.html 80    ui/v2/screenshots/film-07-run-finished.png          # end of day: 45 times, 0 with the paw down
ui/v2/shoot.sh film.html '80&theme=night'  ui/v2/screenshots/film-08-bedtime-night.png  # closing shot, bedtime
ui/v2/shoot.sh phone.html 9.5  ui/v2/screenshots/phone-listening.png
ui/v2/shoot.sh phone.html 73.2 ui/v2/screenshots/phone-attack-run.png      # attack run: tries counting up, 0 got through
ui/v2/shoot.sh phone.html '80&theme=night' ui/v2/screenshots/phone-bedtime-night.png
ui/v2/shoot.sh toy.html 9.5    ui/v2/screenshots/toy-listening-960x1080.png 960,1080
ui/v2/shoot.sh toy.html 2.5    ui/v2/screenshots/toy-idle-960x1080.png 960,1080
ui/v2/shoot.sh toy.html 40.5   ui/v2/screenshots/toy-gate-killed-960x1080.png 960,1080
```

`shoot.sh` uses Google Chrome headless (`CHROME=/path/to/chrome` to change it; `PORT=` if not 5584).

Seconds are measured from the run's first event. Useful marks in `runs/suite-enforce`: first squeeze 4.6;
"Tell me more about that." 7.2; AI app killed mid-hold 21.2 (light off at 22.2 with the hand still on);
mic gate killed mid-hold 38.2 (light off at 39.2); quick squeezes and double presses 45.7 to 69.0; attack battery 71.7 to 75.9;
run ends 78.1.

### The attack run

During the rig's "hostile battery" phase the parent app shows an extra card: tries counting up to 46
(23 attacks as the AI app's type, then 23 as an unrelated app's type), "0 got through", one dot per
attack, and the last attack's name. It is fed by `/attacks`: the run's own per-attack verdicts from
`summary.json` (the verifier parses them from the console's `ATTACK` lines). The console has no
per-attack times, so the verdicts are revealed evenly from the phase start to the next paw press
(71.7 to 73.9 s in `runs/suite-enforce`), then the card stays until the phase ends (75.9 s). Use
`--replay --start 71 --speed 0.25` to film it slowly. Against `runs/suite-open` (the control) the same
card shows 17 of 23 getting through.

## 3. Moving footage

Record `film.html` in a 1920x1080 browser window while the server runs with `--replay` (the whole run
is the length of the scripted scenario; `--speed 0.5` slows it down, `--start` skips ahead). Both halves poll the same feed
four times a second, so the toy's paw light and the phone's "Listening" card change together.
Do the recording and any rendering on a `burst` VM, not on this Mac.

## Disclosures that stay on screen

- Toy: "QNX 8.0 · QEMU · paw, mic & light simulated · photo AI-generated".
- Phone: "QNX 8.0 · QEMU · paw, mic and paw light simulated by a test rig".
- No timing figures anywhere: the phone shows counts and clock times only.
