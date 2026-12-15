// The Hold My Paw feed client. Reads the same JSON the original parent view and toy mock read
// (host/parentd.py's /state and /toystate), plus /results (the run's own summary.json counts).
// ?at=SECONDS freezes the feed at that point of the run (screenshots, re-shoots).
const Q = new URLSearchParams(location.search);
const AT = Q.get('at');
const qs = AT !== null ? `?at=${encodeURIComponent(AT)}` : '';
export const $ = id => document.getElementById(id);
export async function getJSON(path){
  const r = await fetch(path + qs, {cache:'no-store'});
  if (!r.ok) throw new Error(r.status);
  return r.json();
}
export function poll(path, fn, ms = 250){
  let alive = true, fails = 0;
  const go = async () => {
    try { fn(await getJSON(path), null); fails = 0; }
    catch(e){ fails++; fn(null, e); }
    if (alive) setTimeout(go, ms);
  };
  go();
  return () => { alive = false; };
}
// count up/down smoothly to a new integer value
export function tween(el, to){
  const from = +(el.dataset.v ?? to);
  el.dataset.v = to;
  if (from === to){ el.textContent = to.toLocaleString(); return; }
  const t0 = performance.now(), d = 600;
  const step = t => {
    const k = Math.min(1, (t - t0) / d), e = 1 - Math.pow(1 - k, 3);
    el.textContent = Math.round(from + (to - from) * e).toLocaleString();
    if (k < 1 && el.dataset.v == to) requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
}
// Plain-language names for the test rig's scenario phases (the raw name stays in small print)
export const PHASES = {
  'idle: paw never pressed': 'Bear alone, paw never pressed',
  'normal holds': 'A child talks, then lets go',
  'bounce: 10 ms chatter, then a real press': 'A shaky squeeze, then a real one',
  'client killed mid-hold': 'AI app killed while the paw is held',
  'client reconnects mid-hold': 'AI app reconnects mid-hold',
  'slow client, release mid-sentence': 'Lets go mid-sentence',
  'gate killed mid-hold': 'Mic gate killed while the paw is held',
  'press/release cycles': 'Quick squeezes',
  'double press: let go for 5 ms mid-hold, press again': 'Lets go and squeezes again',
  'taps shorter than the debounce (15 ms)': 'Brushes too short to count',
  'hostile battery': 'AI app turns hostile and attacks the mic',
  'idle tail': 'Bear alone again',
};
export const clock = t => new Date(t*1000).toLocaleTimeString('en-GB', {hour:'2-digit', minute:'2-digit'});
