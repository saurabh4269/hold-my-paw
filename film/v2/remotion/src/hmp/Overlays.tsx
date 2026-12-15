// Film-side graphics for Hold My Paw, built only from ui/v2's tokens (holdwell.css :root, film.html,
// toy.html, parent.html), its fonts (Fraunces, Nunito) and its Lucide icons. See film/v2/LOOK.md.
import React from 'react';
import { AbsoluteFill, Easing, interpolate, useCurrentFrame, useVideoConfig } from 'remotion';
import type { Cue } from '../lib/types';

export const T = {
  cream: '#fbf6ef', linen: '#f4ebe0', ink: '#3a2c24', ink2: '#6f5b4d', ink3: '#9a8676', honey: '#d98a2b',
  amber: '#ffb24f', sage: '#5d8b75', sageBg: '#e6f0e9', chipInk: '#3f6b57', alarm: '#b4533a', claimEm: '#b0662a',
  card: 'rgba(255,252,248,.86)', nightInk: '#f6ebe0', nightInk2: '#d4c2b2', nightGlass: 'rgba(40,30,24,.78)', nightAmber: '#ffbe6a',
  sh2: '0 1px 2px rgba(90,60,35,.05),0 8px 24px rgba(90,60,35,.08),0 24px 48px -24px rgba(90,60,35,.18)',
  sh3: '0 2px 4px rgba(60,40,25,.06),0 18px 40px rgba(60,40,25,.14),0 60px 90px -40px rgba(60,40,25,.35)',
};
const DISPLAY = '"Fraunces", Georgia, serif';
const UI = '"Nunito", "Avenir Next", system-ui, sans-serif';
const ease = Easing.bezier(0.22, 0.8, 0.24, 1);
const easeSoft = Easing.bezier(0.4, 0, 0.2, 1);
const clamp = { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' } as const;

// Lucide icons (ui/v2/vendor/icons, ISC), stroke 1.9 like holdwell.css
const ICONS: Record<string, string> = {
  'shield-check': '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/><path d="m9 12 2 2 4-4"/>',
  'shield-alert': '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/><path d="M12 8v4"/><path d="M12 16h.01"/>',
  info: '<circle cx="12" cy="12" r="10"/><path d="M12 16v-4"/><path d="M12 8h.01"/>',
};
export const Icon: React.FC<{ name: string; size: number; color: string }> = ({ name, size, color }) => (
  <svg viewBox="0 0 24 24" width={size} height={size} fill="none" stroke={color} strokeWidth={1.9} strokeLinecap="round" strokeLinejoin="round"
    style={{ flex: 'none' }} dangerouslySetInnerHTML={{ __html: ICONS[name] ?? '' }} />
);

const useT = () => { const f = useCurrentFrame(); const { fps } = useVideoConfig(); return f / fps; };

// Entrance like the toy's bubble (toy.html:36-39): opacity + 10-16 px rise on --ease; exit on --ease-soft.
const useInOut = (dur: number, rise = 16, inS = 0.5, outS = 0.4) => {
  const t = useT();
  const a = interpolate(t, [0, inS], [0, 1], { ...clamp, easing: ease });
  const b = interpolate(t, [dur - outS, dur], [1, 0], { ...clamp, easing: easeSoft });
  return { opacity: Math.min(a, b), transform: `translateY(${(1 - a) * rise}px)` };
};

// ---------------------------------------------------------------------------------------------
// Captions: Nunito 800 34px on the UI's glass pill, placed in the empty part of each shot.
const ZONES: Record<string, React.CSSProperties> = {
  mid: { left: 1012, top: 760, width: 420, alignItems: 'flex-start' },            // film.html middle column
  right: { left: 1478, top: 0, bottom: 0, width: 410, justifyContent: 'center', alignItems: 'flex-start' }, // beside the toy-only shot
  left: { left: 40, top: 0, bottom: 0, width: 400, justifyContent: 'center', alignItems: 'flex-start' },   // zoomed phone shots
  term: { left: 70, top: 935, width: 1300, alignItems: 'flex-start' },                // under the console's last row
  phoneLeft: { left: 120, top: 610, width: 540, alignItems: 'flex-end' },        // phone.html: under "Hold the paw. It listens."
};
export const HmpCaptions: React.FC<{ cues: Cue[] }> = ({ cues }) => {
  const t = useT();
  const cue = cues.find(c => t >= c.start && t < c.end);
  if (!cue) return null;
  const a = interpolate(t, [cue.start, cue.start + 0.35], [0, 1], { ...clamp, easing: ease });
  const b = interpolate(t, [cue.end - 0.18, cue.end], [1, 0], { ...clamp, easing: easeSoft });
  const zone = ZONES[cue.pos ?? 'mid'] ?? ZONES.mid;
  const night = !!cue.night;
  const pill: React.CSSProperties = {
    background: night ? T.nightGlass : T.card, color: night ? T.nightInk : T.ink,
    border: night ? '1px solid rgba(255,235,215,.10)' : '1px solid rgba(255,255,255,.6)',
    borderRadius: 24, boxShadow: night ? '0 18px 40px rgba(0,0,0,.35)' : T.sh2, padding: '14px 22px',
    opacity: Math.min(a, b), transform: `translateY(${(1 - a) * 10}px)`, maxWidth: zone.width,
    textAlign: zone.alignItems === 'flex-end' ? 'right' : 'left',
  };
  let body: React.ReactNode;
  if (cue.line) {
    // "If it's dark, it's deaf." set like the UI's claim (film.html:21-22)
    const [pre, em] = cue.text.split('|');
    body = <div style={{ ...pill, fontFamily: DISPLAY, fontVariationSettings: '"opsz" 144', fontWeight: 480, fontSize: 56, lineHeight: 1.06, letterSpacing: '-.025em', padding: '20px 28px', maxWidth: 460 }}>
      {pre.trim()}<br /><em style={{ fontStyle: 'italic', fontWeight: 420, color: night ? T.nightAmber : T.claimEm }}>{em}</em></div>;
  } else {
    body = <div style={{ ...pill, fontFamily: UI, fontWeight: 800, fontSize: 34, lineHeight: 1.3 }}>{cue.text}</div>;
  }
  return (
    <AbsoluteFill style={{ pointerEvents: 'none' }}>
      <div style={{ position: 'absolute', display: 'flex', flexDirection: 'column', ...zone }}>{body}</div>
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------------------------------------
// Citation lower-third (night glass, toy.html:44-46 / :63): eyebrow, line, source.
const Citation: React.FC<{ eyebrow: string; line: string; source: string; dur: number; x?: number; y?: number; w?: number }> = ({ eyebrow, line, source, dur, x = 40, y = 40, w = 400 }) => {
  const s = useInOut(dur);
  return (
    <div style={{ position: 'absolute', left: x, top: y, width: w, ...s, background: 'rgba(40,30,24,.72)', border: '1px solid rgba(255,235,215,.10)',
      borderRadius: 32, boxShadow: '0 18px 40px rgba(0,0,0,.35)', padding: '24px 28px', backdropFilter: 'blur(24px) saturate(1.4)' }}>
      <div style={{ fontFamily: UI, fontWeight: 800, fontSize: 15, letterSpacing: '.16em', textTransform: 'uppercase', color: T.nightAmber }}>{eyebrow}</div>
      <div style={{ fontFamily: UI, fontWeight: 700, fontSize: 24, lineHeight: 1.35, color: T.nightInk, marginTop: 10 }}>{line}</div>
      <div style={{ fontFamily: UI, fontWeight: 600, fontSize: 14, color: '#a8927f', marginTop: 12 }}>{source}</div>
    </div>
  );
};

// A chip like the phone's .chip (parent.html:56), scaled for 1080p. tone sage = refused/on, alarm = through/off.
const Chip: React.FC<{ text: string; tone?: 'sage' | 'alarm'; dur: number; x: number; y: number; size?: number }> = ({ text, tone = 'sage', dur, x, y, size = 30 }) => {
  const s = useInOut(dur, 12);
  const sage = tone === 'sage';
  return (
    <div style={{ position: 'absolute', left: x, top: y, ...s, display: 'flex', alignItems: 'center', gap: 12,
      background: sage ? T.sageBg : 'rgba(180,83,58,.12)', color: sage ? T.chipInk : T.alarm, borderRadius: 999,
      padding: `${size * 0.42}px ${size * 0.8}px`, fontFamily: UI, fontWeight: 800, fontSize: size, boxShadow: T.sh2,
      border: sage ? '1px solid rgba(93,139,117,.25)' : '1px solid rgba(180,83,58,.28)' }}>
      <Icon name={sage ? 'shield-check' : 'shield-alert'} size={size * 1.05} color={sage ? T.sage : T.alarm} />{text}
    </div>
  );
};

// The only title animation: a honey underline drawing under the middle column's HOLD MY PAW eyebrow.
const NameSweep: React.FC<{ dur: number; x?: number; y?: number; w?: number }> = ({ dur, x = 1024, y = 406, w = 140 }) => {
  const t = useT();
  const k = interpolate(t, [0, 0.6], [0, 1], { ...clamp, easing: ease });
  const o = interpolate(t, [dur - 0.4, dur], [1, 0], { ...clamp, easing: easeSoft });
  return <div style={{ position: 'absolute', left: x, top: y, width: w * k, height: 3, borderRadius: 2, background: T.honey, opacity: o }} />;
};

// Side masks for the zoomed phone shots: the stage colour fades over the cropped edges of the page.
const SideMask: React.FC<{ color?: string; inner?: number }> = ({ color = '#f7eee4', inner = 30 }) => (
  <AbsoluteFill style={{ background: `linear-gradient(90deg, ${color} 0%, ${color} ${inner - 8}%, rgba(247,238,228,0) ${inner}%, rgba(247,238,228,0) ${100 - inner}%, ${color} ${108 - inner}%, ${color} 100%)` }} />
);

// Thin seams at the toy's edges on the toy-only night shot (film.html:19, night-dimmed).
const Seams: React.FC<{ x1?: number; x2?: number }> = ({ x1 = 480, x2 = 1440 }) => {
  const g = 'linear-gradient(180deg,rgba(255,255,255,0),rgba(255,255,255,.12),rgba(255,255,255,0))';
  return <AbsoluteFill>
    <div style={{ position: 'absolute', left: x1, top: 0, bottom: 0, width: 1, background: g }} />
    <div style={{ position: 'absolute', left: x2 - 1, top: 0, bottom: 0, width: 1, background: g }} />
  </AbsoluteFill>;
};

// The repo link on the end card, in the brand block's small style (phone.html:18-22), night colours.
const Url: React.FC<{ text: string; dur: number; x: number; y: number }> = ({ text, dur, x, y }) => {
  const s = useInOut(dur, 8, 0.6, 0.3);
  return <div style={{ position: 'absolute', left: x, top: y, ...s, fontFamily: UI, fontWeight: 700, fontSize: 22, color: T.nightInk2, letterSpacing: '.01em' }}>{text}</div>;
};

// The real QNX serial console (QEMU), replayed line by line from the committed console.log. Text is verbatim; only the
// pace is the film's. A plain terminal: no UI styling, one small label.
type TLine = { t: number; text: string; type?: number };
const Terminal: React.FC<{ lines: TLine[]; label: string; dur: number; size?: number; rows?: number }> = ({ lines, label, dur, size = 25, rows = 26 }) => {
  const t = useT();
  const fade = Math.min(interpolate(t, [0, 0.35], [0, 1], clamp), interpolate(t, [dur - 0.3, dur], [1, 0], clamp));
  const shown: string[] = [];
  for (const l of lines) {
    if (t < l.t) break;
    if (l.type) { const n = Math.floor(l.text.length * Math.min(1, (t - l.t) / l.type)); shown.push(l.text.slice(0, n)); }
    else shown.push(l.text);
  }
  // wrap like an 80+ column terminal, then keep the last `rows` rows (scrolling)
  const cols = 116, wrapped: string[] = [];
  for (const s of shown) { if (!s.length) wrapped.push(''); for (let i = 0; i < s.length; i += cols) wrapped.push(s.slice(i, i + cols)); }
  const vis = wrapped.slice(-rows);
  const blink = Math.floor(t * 2) % 2 === 0;
  return (
    <AbsoluteFill style={{ background: '#0b0b0b', opacity: fade }}>
      <div style={{ position: 'absolute', left: 70, top: 36, fontFamily: UI, fontWeight: 800, fontSize: 17, letterSpacing: '.14em', textTransform: 'uppercase', color: '#8f8f8f' }}>{label}</div>
      <div style={{ position: 'absolute', left: 70, right: 70, top: 86, bottom: 40, fontFamily: '"Plex Mono", ui-monospace, monospace', fontSize: size, lineHeight: 1.42,
        color: '#d6d6d6', whiteSpace: 'pre', overflow: 'hidden' }}>
        {vis.map((r, i) => <div key={i}>{r}{i === vis.length - 1 && blink ? <span style={{ background: '#d6d6d6', color: '#0b0b0b' }}> </span> : null}{r === '' ? ' ' : null}</div>)}
      </div>
    </AbsoluteFill>
  );
};

export const Overlay: React.FC<{ kind: string; props: Record<string, unknown>; dur: number }> = ({ kind, props, dur }) => {
  const p = props as any;
  switch (kind) {
    case 'citation': return <AbsoluteFill><Citation {...p} dur={dur} /></AbsoluteFill>;
    case 'chip': return <AbsoluteFill><Chip {...p} dur={dur} /></AbsoluteFill>;
    case 'namesweep': return <AbsoluteFill><NameSweep {...p} dur={dur} /></AbsoluteFill>;
    case 'sidemask': return <SideMask {...p} />;
    case 'seams': return <Seams {...p} />;
    case 'terminal': return <Terminal {...p} dur={dur} />;
    case 'url': return <AbsoluteFill><Url {...p} dur={dur} /></AbsoluteFill>;
    default: return null;
  }
};
