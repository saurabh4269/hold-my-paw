# Hold My Paw: the film's look (v2)

The film should look like the box the toy comes in, not like a video template. Every title, caption,
lower-third, overlay and transition is built from `ui/v2`'s own tokens, fonts, icons and components,
so a frame of graphics and a frame of the product can't be told apart. Premium nursery: warm linen
and oat, soft window light, glass cards, rounded type, calm. Reassurance, never alarm.

## Files to reuse (copy into the Remotion project's `public/`; don't re-download)

| What | Path | Notes |
|---|---|---|
| Tokens | `ui/v2/holdwell.css:4-17` | the `:root` block below; the file name is internal and never appears on screen |
| Fonts | `ui/v2/vendor/fonts/fraunces-latin.woff2`, `ui/v2/vendor/fonts/nunito-latin.woff2`, `@font-face` in `ui/v2/vendor/fonts/fonts.css` | SIL OFL 1.1. Fraunces variable (opsz, wght 300–700); Nunito variable (wght 400–800). Only the normal face is vendored: italics are browser-synthesised, as in the UI |
| Icons | `ui/v2/vendor/icons/*.svg` (Lucide, ISC licence in `vendor/icons/LICENSE`), sprite `ui/v2/vendor/icons.js` | use `hand-heart`, `hand`, `ear`, `ear-off`, `mic`, `mic-off`, `shield-check`, `shield-alert`, `cloud`, `moon`; stroke-width 1.9 (`holdwell.css:21`) |
| Bear photos (backdrops only) | `ui/v2/img/bear-night.jpg` | AI-generated (FLUX.2-pro); used only as the blurred backdrop of S05–S06 |

## Tokens (exact, from `ui/v2/holdwell.css:4-17`)

```css
:root{
  --cream:#fbf6ef; --linen:#f4ebe0; --oat:#e8dccc; --oat-2:#dccbb6;
  --ink:#3a2c24; --ink-2:#6f5b4d; --ink-3:#9a8676;
  --honey:#d98a2b; --amber:#ffb24f; --glow:#ffc978; --blush:#f6dccd;
  --sage:#5d8b75; --sage-2:#7fa892; --sage-bg:#e6f0e9; --amber-bg:#fdebd6;
  --alarm:#b4533a;
  --card:rgba(255,252,248,.86);
  --r-xl:32px; --r-lg:24px; --r-md:16px; --r-pill:999px;
  --sh-1:0 1px 1px rgba(90,60,35,.04),0 2px 6px rgba(90,60,35,.05);
  --sh-2:0 1px 2px rgba(90,60,35,.05),0 8px 24px rgba(90,60,35,.08),0 24px 48px -24px rgba(90,60,35,.18);
  --sh-3:0 2px 4px rgba(60,40,25,.06),0 18px 40px rgba(60,40,25,.14),0 60px 90px -40px rgba(60,40,25,.35);
  --ease:cubic-bezier(.22,.8,.24,1); --ease-soft:cubic-bezier(.4,0,.2,1);
  --f-display:'Fraunces',Georgia,serif; --f-ui:'Nunito','Avenir Next',system-ui,sans-serif;
}
```

Night overrides (bedtime, S05–S06 and S14–S16), from `ui/v2/parent.html:58-59` and
`ui/v2/toy.html:63`: `--ink:#f6ebe0; --ink-2:#d4c2b2; --ink-3:#a8927f; --card:rgba(58,44,36,.78);
--sage:#9cc7b1; --sage-bg:rgba(124,170,146,.16)`; night glass `rgba(40,30,24,.72)` with border
`rgba(255,235,215,.10)`; night amber accent `#ffbe6a` (`film.html:39`); stage background
`linear-gradient(180deg,#1f1813,#140f0c)` with the lamp glow `radial-gradient(55% 65% at 50% 48%,#4a3324 0%,rgba(74,51,36,0) 70%)`
(`phone.html:14`).

Day stage background (for any letterbox or margin): `film.html:15-18`
(`radial-gradient(70% 55% at 85% 12%,#fde4cc …), radial-gradient(60% 50% at 10% 95%,#eadbc7 …),
linear-gradient(180deg,#fbf6ef,#f3e9dc)`).

## Film elements, and what each borrows

**Wordmark / title.** The product names itself on screen in every shot: `toy.html:80` (Fraunces 540,
34 px, cream on the photo) and `film.html:51` (the honey eyebrow *HOLD MY PAW* with the
`hand-heart` icon). No separate title card. In S04 the **name sweep**: a 3 px `--honey` underline
draws left→right under the middle-column eyebrow over 0.6 s on `--ease`, then fades over 0.4 s.
That's the only title animation in the film.

**Captions (every spoken line).** Nunito 800, 34 px, line-height 1.3, max 2 lines, max-width 560 px,
sentence case, no tags. On day shots they sit in the empty lower part of `film.html`'s middle
column (x 1000–1380, top of block at y 760), left-aligned, `--ink` on a glass pill
`background: var(--card); border-radius: var(--r-lg); box-shadow: var(--sh-2); padding: 14px 20px`.
On the toy-only night shots (S05–S06) they sit in the right margin (x 1480–1880, vertically centred)
on the night glass. On phone.html (S15) they sit under the left line, right-aligned to it. Appear
with 0.35 s opacity + 10 px rise on `--ease` (the bubble's own entrance, `toy.html:36-39`).
**The line** ("If it's dark, it's deaf.", S08) is set like the UI's claim: Fraunces 480, opsz 144,
54 px, `letter-spacing:-.025em`, *"it's deaf."* in italic `#b0662a` (`film.html:21-22`).

**Lower-thirds** (S06 citation, S15 proof). The toy's glass panel and fact chip:
`background: rgba(255,250,244,.84); backdrop-filter: blur(24px) saturate(1.4); border-radius:
var(--r-xl); box-shadow: var(--sh-3); border: 1px solid rgba(255,255,255,.6)` (`toy.html:44-46`),
night variant `rgba(40,30,24,.72)` (`toy.html:63`). Inside:
- eyebrow: Nunito 800, 15 px, `letter-spacing:.16em`, uppercase, `--honey` (`film.html:20`);
- line: Nunito 700, 24 px, `--ink`;
- source (S06 only): Nunito 600, 13 px, `--ink-3` (`.small`, `holdwell.css:23`).
- S15's number "0 of 1,865" uses the phone's hero numeral style scaled down: Fraunces 430, opsz
  144, 72 px, `letter-spacing:-.04em` (`parent.html:38`), with the `shield-check` icon in sage.
Position: bottom-left over the toy half is taken by the toy panel, so lower-thirds go top-left at
x 40, y 40 on toy-only frames and over the middle column on split frames. Slide up 16 px + fade
0.5 s `--ease`; out 0.4 s `--ease-soft`.

**Attack ledger (S12–S13).** A parent-app card (`.card`, `parent.html:23`) 380 px wide over the
middle column. Header: the eyebrow style in `--alarm` with the `shield-alert` icon: *AI APP TURNS
HOSTILE*. Rows: `01` + attack name in `.mono` (`holdwell.css:24`, 15 px, `--ink-2`) + a right-aligned
**REFUSED** chip = the phone's `.chip` (`parent.html:56`: `--sage-bg` background, `#3f6b57` text,
Nunito 800 12 px → scale to 14 px, `shield-check` icon). 7 rows visible, list scrolls; rows enter
0.3 s apart with a 0.25 s fade/rise. The three named attacks (01, 03, 20) get a `--amber-bg` row
highlight as the dad names them. Tally: Fraunces 430, opsz 144, 96 px "23 / 23", label "refused"
Nunito 800 19 px (the phone hero, `parent.html:38-39`). Verdict chips under it: sage chip *With it:
0 of 23*; alarm chip *Without the security policy: 17 of 23 got through* = same chip shape with
`background: rgba(180,83,58,.12); color: var(--alarm)` and the `shield-alert` icon (`--alarm` is the
UI's own leak colour, `parent.html:42`).

**Transitions.**
- Between moments of the same surface: 0.55 s dissolve on `--ease-soft`, the toy's own photo
  crossfade (`toy.html:14`).
- Light-out cuts (S10, S11): 0.35 s on `--ease`, the bloom's fade (`toy.html:19`).
- Day ↔ night: 1.2 s dissolve through the night stage gradient, never through black.
- No wipes, zooms through text, flashes or glitch effects. The only camera move is the 1.00→1.02
  centre scale on the S05–S06 toy (keeps all UI text inside the 40 px margins).

**Backdrop for the toy-only night shot (S05–S06).** `toy.html` is captured at 960×1080 and placed
centred (x 480–1440). Behind it: `img/bear-night.jpg` cover-scaled to 1920×1080, `blur(40px)`,
then the night stage gradient at 70% on top, so the sides read as warm out-of-focus lamp light. A
1 px vertical hairline at each edge of the toy, `linear-gradient(180deg,rgba(255,255,255,0),rgba(255,255,255,.12),rgba(255,255,255,0))`
(the split-screen seam, `film.html:19`, night-dimmed).

**End card (S16).** No new card: `phone.html?at=80&theme=night` already is one: the line *Hold the
paw. It listens.* (`phone.html:15-17`), the phone, and the brand block *On QNX / Hold My Paw / QNX
8.0 · QEMU · simulated paw & mic* (`phone.html:18-22, 36-37`). The only film addition is a fade of
the whole frame to `#140f0c` over the last 0.8 s.

**Motion feel.** Everything eases with `--ease` (entrances) or `--ease-soft` (fades), 0.35–0.6 s.
Counts in overlays roll, never jump (the UI's `tween()`, `feed.js:24-35`, 600 ms ease-out cubic).

## Wordmark check (rename)

The current source says **Hold My Paw** everywhere a viewer can see a name: `toy.html:80`,
`film.html:51`, `parent.html:78`, `phone.html:36`. "Holdwell" survives only in internal names a
viewer never sees (`holdwell.css`, `qemu/holdwell.policy`, the `HOLDWELL_QNX_DOCKER` variable).
**CAPTURE GAP (stale frames, no code change needed):** some committed screenshots predate the
rename and still show "Holdwell" in the toy wordmark, the middle eyebrow and the phone header (seen
in `ui/v2/screenshots/film-08-bedtime-night.png`). Never cut a committed PNG into the film:
re-shoot every frame from the current pages (SCRIPT.md capture commands).
