// Synthesize a 48 kHz stereo WAV from the picture's event list. Plain Node, no packages.
//   node score.mjs events.json score.wav
// events.json = { duration, events:[{t, type, ...}] }  (render.mjs writes it from window.EVENTS)
// types: pluck{note,dur} bell{note,dur} pad{notes[],dur} synth{note,dur,wave:'saw'|'square',cut}
//        noise{dur,f0,f1,q,shape:'swell'|'decay'|'flat'} whoosh{dur,f0,f1} riser{dur,f0,f1}
//        drop{dur,f0,f1} (sub-drop impact) kick thump{note} clap hat tick scratch{dur} blip{f0,f1,dur}
//        song{note,dur,bend} (whale/voice-like sine with vibrato)
// common: gain, pan(-1..1), send(reverb 0..1). Throws on NaN and on silence.
import fs from 'fs';
const SR = 48000;
const [evFile, outFile] = process.argv.slice(2);
const spec = JSON.parse(fs.readFileSync(evFile, 'utf8'));
const N = Math.ceil((spec.duration + 1.5) * SR);
const L = new Float32Array(N), R = new Float32Array(N), SL = new Float32Array(N), SR_ = new Float32Array(N);

const NOTES = { C: 0, D: 2, E: 4, F: 5, G: 7, A: 9, B: 11 };
function hz(n) {
  if (typeof n === 'number') return n;
  const m = /^([A-G])([#b]?)(-?\d)$/.exec(n);
  if (!m) throw new Error('unknown note ' + n);
  const s = NOTES[m[1]] + (m[2] === '#' ? 1 : m[2] === 'b' ? -1 : 0) + (+m[3] + 1) * 12;
  return 440 * Math.pow(2, (s - 69) / 12);
}
let seed = 1234567;
const rnd = () => { seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 4294967296 * 2 - 1; };
const len = d => Math.max(1, Math.floor(d * SR));
const env = (i, n, a, r) => Math.min(1, i / (a * SR + 1)) * Math.min(1, (n - i) / (r * SR + 1));

function pluck(f, d) { // Karplus-Strong
  const n = len(d), p = Math.max(2, Math.round(SR / f)), b = new Float32Array(p).map(() => rnd()), o = new Float32Array(n);
  let k = 0, prev = 0;
  for (let i = 0; i < n; i++) { const v = b[k]; o[i] = v; const nv = 0.5 * (v + prev) * 0.997; b[k] = nv; prev = v; k = (k + 1) % p; }
  return o;
}
function bell(f, d) { // inharmonic partials
  const n = len(d), o = new Float32Array(n), P = [[1, 1, 1], [2.76, .5, 1.6], [5.4, .3, 2.4], [8.93, .15, 3.4]];
  for (const [r, a, dec] of P) for (let i = 0; i < n; i++) { const t = i / SR; o[i] += a * Math.sin(2 * Math.PI * f * r * t) * Math.exp(-t * dec * 2.2 / d); }
  for (let i = 0; i < Math.min(n, 60); i++) o[i] *= i / 60;
  return o;
}
function pad(fs_, d) { // detuned sines
  const n = len(d), o = new Float32Array(n);
  for (const f of fs_) for (const dt of [-0.004, 0, 0.004]) { const ff = f * (1 + dt); for (let i = 0; i < n; i++) o[i] += Math.sin(2 * Math.PI * ff * i / SR) * 0.25; }
  for (let i = 0; i < n; i++) o[i] *= env(i, n, Math.min(1.2, d / 3), Math.min(1.5, d / 3)) / fs_.length;
  return o;
}
function synth(f, d, wave, cut) { // saw/square -> one-pole LP
  const n = len(d), o = new Float32Array(n), a = 1 - Math.exp(-2 * Math.PI * (cut || 1200) / SR); let y = 0;
  for (let i = 0; i < n; i++) {
    const ph = (f * i / SR) % 1, x = wave === 'square' ? (ph < .5 ? 1 : -1) : 2 * ph - 1;
    y += a * (x - y); o[i] = y * env(i, n, 0.01, 0.08) * 0.5;
  }
  return o;
}
function noise(d, f0, f1, q, shape) { // state-variable band-pass with gliding cutoff
  const n = len(d), o = new Float32Array(n); let lo = 0, bp = 0;
  for (let i = 0; i < n; i++) {
    const t = i / n, fc = f0 * Math.pow(f1 / f0, t), g = 2 * Math.sin(Math.PI * Math.min(fc, SR / 6) / SR), x = rnd();
    lo += g * bp; const hi = x - lo - (1 / (q || 1.5)) * bp; bp += g * hi;
    const e = shape === 'decay' ? Math.pow(1 - t, 2) : shape === 'flat' ? 1 : Math.sin(Math.PI * t);
    o[i] = bp * e * 0.9;
  }
  return o;
}
function sweep(f0, f1, d, curve = 1) {
  const n = len(d), o = new Float32Array(n); let ph = 0;
  for (let i = 0; i < n; i++) { const t = i / n, f = f0 * Math.pow(f1 / f0, Math.pow(t, curve)); ph += 2 * Math.PI * f / SR; o[i] = Math.sin(ph) * env(i, n, 0.01, 0.05); }
  return o;
}
function kick(f0 = 120, f1 = 42, d = 0.35) { const o = sweep(f0, f1, d, 0.35); for (let i = 0; i < o.length; i++) o[i] *= Math.exp(-i / SR * 9) * 1.3; return o; }
function song(f, d, bend = 0) {
  const n = len(d), o = new Float32Array(n); let ph = 0;
  for (let i = 0; i < n; i++) {
    const t = i / SR, ff = f * (1 + bend * i / n) * (1 + 0.006 * Math.sin(2 * Math.PI * 5 * t));
    ph += 2 * Math.PI * ff / SR; o[i] = (Math.sin(ph) + 0.3 * Math.sin(2 * ph) + 0.1 * Math.sin(3 * ph)) * env(i, n, d * 0.3, d * 0.5);
  }
  return o;
}

function mix(t0, buf, gain = 1, pan = 0, send = 0.2) {
  const s = Math.floor(t0 * SR), gl = gain * Math.cos((pan + 1) * Math.PI / 4), gr = gain * Math.sin((pan + 1) * Math.PI / 4);
  for (let i = 0; i < buf.length && s + i < N; i++) {
    const v = buf[i]; if (v !== v) throw new Error('NaN at t=' + t0);
    L[s + i] += v * gl; R[s + i] += v * gr; SL[s + i] += v * send * gain; SR_[s + i] += v * send * gain;
  }
}

for (const e of spec.events) {
  const g = e.gain ?? 0.5, p = e.pan ?? 0, s = e.send;
  switch (e.type) {
    case 'pluck': mix(e.t, pluck(hz(e.note), e.dur || 1.2), g, p, s ?? 0.3); break;
    case 'bell': mix(e.t, bell(hz(e.note), e.dur || 2.5), g, p, s ?? 0.5); break;
    case 'pad': mix(e.t, pad(e.notes.map(hz), e.dur), g, p, s ?? 0.5); break;
    case 'synth': mix(e.t, synth(hz(e.note), e.dur || 0.4, e.wave, e.cut), g, p, s ?? 0.25); break;
    case 'noise': mix(e.t, noise(e.dur, e.f0, e.f1, e.q, e.shape), g, p, s ?? 0.3); break;
    case 'whoosh': mix(e.t, noise(e.dur, e.f0 || 300, e.f1 || 3000, 1.2, 'swell'), g, p, s ?? 0.35); break;
    case 'riser': { const a = sweep(e.f0 || 200, e.f1 || 1800, e.dur, 2), b = noise(e.dur, 400, 5000, 1.5, 'swell'); mix(e.t, a.map((v, i) => v * 0.5 * (i / a.length) + b[i] * 0.4), g, p, s ?? 0.4); break; }
    case 'drop': mix(e.t, sweep(e.f0 || 160, e.f1 || 30, e.dur || 1.2, 0.5).map((v, i, a) => v * Math.exp(-i / SR * 2.5)), g, p, s ?? 0.3); break;
    case 'kick': mix(e.t, kick(), g, p, s ?? 0.05); break;
    case 'thump': mix(e.t, kick(hz(e.note || 'A2') * 2, hz(e.note || 'A2'), 0.6), g, p, s ?? 0.2); break;
    case 'clap': mix(e.t, noise(0.18, 1500, 1500, 0.8, 'decay'), g, p, s ?? 0.3); break;
    case 'hat': mix(e.t, noise(0.06, 7000, 9000, 0.7, 'decay'), g, p, s ?? 0.1); break;
    case 'tick': mix(e.t, noise(0.03, 2500, 3500, 2, 'decay'), g, p, s ?? 0.05); break;
    case 'scratch': mix(e.t, noise(e.dur || 0.5, 1800, 3500, 2.5, 'flat').map((v, i, a) => v * (0.6 + 0.4 * Math.sin(i / SR * 70)) * env(i, a.length, 0.02, 0.05)), g, p, s ?? 0.1); break;
    case 'blip': mix(e.t, sweep(e.f0 || 600, e.f1 || 1200, e.dur || 0.12), g, p, s ?? 0.3); break;
    case 'song': mix(e.t, song(hz(e.note), e.dur || 2, e.bend || 0), g, p, s ?? 0.6); break;
    default: throw new Error('unknown event type ' + e.type);
  }
}

// Freeverb-style send bus (8 combs + 4 allpasses per side)
function reverb(inp, spread) {
  const ct = [1116, 1188, 1277, 1356, 1422, 1491, 1557, 1617].map(x => x + spread), at = [556, 441, 341, 225].map(x => x + spread);
  const out = new Float32Array(N), fb = 0.84, damp = 0.25;
  const combs = ct.map(l => ({ b: new Float32Array(l), i: 0, s: 0 })), aps = at.map(l => ({ b: new Float32Array(l), i: 0 }));
  for (let n = 0; n < N; n++) {
    const x = inp[n] * 0.015; let y = 0;
    for (const c of combs) { const v = c.b[c.i]; c.s = v * (1 - damp) + c.s * damp; c.b[c.i] = x + c.s * fb; if (++c.i >= c.b.length) c.i = 0; y += v; }
    for (const a of aps) { const v = a.b[a.i], w = y + v * 0.5; a.b[a.i] = w; y = v - y; if (++a.i >= a.b.length) a.i = 0; }
    out[n] = y;
  }
  return out;
}
const rl = reverb(SL, 0), rr = reverb(SR_, 23);
let peak = 0;
for (let i = 0; i < N; i++) {
  L[i] = Math.tanh((L[i] + rl[i] * 3) * 0.9); R[i] = Math.tanh((R[i] + rr[i] * 3) * 0.9);
  peak = Math.max(peak, Math.abs(L[i]), Math.abs(R[i]));
}
if (!(peak > 1e-3)) throw new Error('silent score');
const k = 0.89 / peak, buf = Buffer.alloc(44 + N * 4);
buf.write('RIFF', 0); buf.writeUInt32LE(36 + N * 4, 4); buf.write('WAVEfmt ', 8); buf.writeUInt32LE(16, 16); buf.writeUInt16LE(1, 20);
buf.writeUInt16LE(2, 22); buf.writeUInt32LE(SR, 24); buf.writeUInt32LE(SR * 4, 28); buf.writeUInt16LE(4, 32); buf.writeUInt16LE(16, 34);
buf.write('data', 36); buf.writeUInt32LE(N * 4, 40);
for (let i = 0; i < N; i++) { buf.writeInt16LE(Math.round(L[i] * k * 32767), 44 + i * 4); buf.writeInt16LE(Math.round(R[i] * k * 32767), 46 + i * 4); }
fs.writeFileSync(outFile, buf);
console.log('score ok', (N / SR).toFixed(1) + 's', 'peak', peak.toFixed(2), spec.events.length + ' events');
