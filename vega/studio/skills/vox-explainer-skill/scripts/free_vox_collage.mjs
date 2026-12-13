// Free Vox collage renderer: Canvas2D in headless Chromium (Playwright). No paid keys, no network.
// Usage: node free_vox_collage.mjs scenes.js assets_dir fonts_dir outdir [sceneName ...] [--t=1]
//   scenes.js  = browser code that sets window.SCENES = { name: {w,h,draw(t,H)} }  (see vox-test/v2/scenes_caesar.js)
//   assets_dir = PNGs from free_vox_prep.py (sticker cutouts / torn photo cards); loaded as IMG[basename]
//   fonts_dir  = Anton-Regular.ttf, Oswald[wght].ttf, PlayfairDisplay[wght].ttf (Google Fonts, OFL)
//   t=1 renders the settled still; for video call draw(t) per frame (layers pop in with H.pop(t,a,b), slow push with H.push(t))
// Set PW_DIR to a folder where `playwright` resolves.
import { createRequire } from 'module';
import fs from 'fs'; import path from 'path';
const { chromium } = createRequire((process.env.PW_DIR || process.cwd()) + '/')('playwright');
const args = process.argv.slice(2);
const T = Number((args.find(a => a.startsWith('--t=')) || '--t=1').slice(4));
const pos = args.filter(a => !a.startsWith('--'));
const [scenesJs, assetsDir, fontsDir, outDir, ...only] = pos;
fs.mkdirSync(outDir, { recursive: true });
const b64 = (p) => fs.readFileSync(p).toString('base64');
const IMG = {};
for (const f of fs.readdirSync(assetsDir)) if (/\.(png|jpg)$/i.test(f)) IMG[f.replace(/\.\w+$/, '')] = `data:image/${f.endsWith('png') ? 'png' : 'jpeg'};base64,` + b64(path.join(assetsDir, f));
const FONTS = {};
for (const f of fs.readdirSync(fontsDir)) if (/\.ttf$/i.test(f)) FONTS[f.replace(/\.ttf$/i,'').split(/[\[-]/)[0]] = 'data:font/ttf;base64,' + b64(path.join(fontsDir, f));

const LIB = () => {
  // ---------- core ----------
  const H = {};
  H.rnd = (s) => { let x = Math.sin(s * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
  H.cl = (t) => t < 0 ? 0 : t > 1 ? 1 : t;
  H.ez = (t) => 1 - Math.pow(1 - H.cl(t), 3);
  H.pop = (t, a, b) => { const u = H.cl((t - a) / (b - a)); const c1 = 1.70158, c3 = c1 + 1; return u <= 0 ? 0 : 1 + c3 * Math.pow(u - 1, 3) + c1 * Math.pow(u - 1, 2); }; // overshoot 0..1.1..1
  H.push = (t, amt = 0.04) => 1 + amt * H.cl(t / 5);
  H.C = { cream: '#f1e8d2', paper: '#e9dcbf', navy: '#1d3a6b', navyD: '#15294d', red: '#c8281f', mustard: '#f2b91d', ink: '#15120f', white: '#fbf6ea' };
  let g, W, Hh;
  H.use = (ctx, w, h) => { g = ctx; W = w; Hh = h; H.g = g; H.W = w; H.H = h; };
  // ---------- textures ----------
  const mkTile = (n, fn) => { const c = document.createElement('canvas'); c.width = c.height = n; fn(c.getContext('2d'), n); return c; };
  H.tiles = () => {
    if (H._tiles) return H._tiles;
    const grain = mkTile(256, (p, n) => { for (let i = 0; i < 5200; i++) { const v = H.rnd(i) > .5; p.fillStyle = v ? `rgba(255,250,235,${H.rnd(i + 1) * .35})` : `rgba(60,40,20,${H.rnd(i + 2) * .30})`; p.fillRect(H.rnd(i + 3) * n, H.rnd(i + 4) * n, 1 + H.rnd(i + 5) * 2, 1 + H.rnd(i + 6) * 2); }
      p.lineWidth = 1; for (let i = 0; i < 70; i++) { p.strokeStyle = `rgba(90,60,30,${.07 + H.rnd(i + 90) * .1})`; p.beginPath(); const x = H.rnd(i + 91) * n, y = H.rnd(i + 92) * n; p.moveTo(x, y); p.quadraticCurveTo(x + (H.rnd(i + 93) - .5) * 30, y + (H.rnd(i + 94) - .5) * 30, x + (H.rnd(i + 95) - .5) * 50, y + (H.rnd(i + 96) - .5) * 50); p.stroke(); } });
    const dots = mkTile(8, (p) => { p.fillStyle = 'rgba(20,15,10,.5)'; p.beginPath(); p.arc(2, 2, 1.1, 0, 7); p.arc(6, 6, 1.1, 0, 7); p.fill(); });
    H._tiles = { grain, dots }; return H._tiles;
  };
  H.grainFill = (alpha = 1) => { const pat = g.createPattern(H.tiles().grain, 'repeat'); g.save(); g.globalAlpha = alpha; g.fillStyle = pat; g.fill(); g.restore(); };
  // ---------- background ----------
  H.bg = (kind) => {
    const base = { aged: '#e3d3ad', grid: '#efe3c6', navy: '#1f3f73', red: '#c5281e', cream: '#efe5cb' }[kind] || '#e3d3ad';
    g.fillStyle = base; g.fillRect(0, 0, W, Hh);
    if (kind === 'aged' || kind === 'grid' || kind === 'cream') {
      for (let i = 0; i < 14; i++) { const x = H.rnd(i) * W, y = H.rnd(i + 20) * Hh, r = 200 + H.rnd(i + 40) * 380; const gr = g.createRadialGradient(x, y, 10, x, y, r); gr.addColorStop(0, 'rgba(150,105,45,.15)'); gr.addColorStop(1, 'rgba(150,105,45,0)'); g.fillStyle = gr; g.fillRect(0, 0, W, Hh); }
    }
    if (kind === 'grid') { g.strokeStyle = 'rgba(120,95,50,.22)'; g.lineWidth = 1.4; const s = 44; for (let x = 0; x < W; x += s) { g.beginPath(); g.moveTo(x, 0); g.lineTo(x, Hh); g.stroke(); } for (let y = 0; y < Hh; y += s) { g.beginPath(); g.moveTo(0, y); g.lineTo(W, y); g.stroke(); } }
    if (kind === 'navy' || kind === 'red') { for (let i = 0; i < 9; i++) { const x = H.rnd(i + 5) * W, y = H.rnd(i + 25) * Hh, r = 260 + H.rnd(i + 45) * 420; const gr = g.createRadialGradient(x, y, 10, x, y, r); gr.addColorStop(0, 'rgba(255,255,255,.07)'); gr.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = gr; g.fillRect(0, 0, W, Hh); } }
    g.beginPath(); g.rect(0, 0, W, Hh); H.grainFill(.55);
  };
  // ---------- torn edge polygons ----------
  const edge = (x0, y0, x1, y1, amp, seed, torn) => {
    const n = Math.max(6, Math.round(Math.hypot(x1 - x0, y1 - y0) / 7)), pts = []; let drift = 0;
    for (let i = 0; i <= n; i++) {
      const u = i / n; drift += (H.rnd(seed + i * 3.1) - .5) * amp * .55; drift *= .86;
      const j = torn ? drift + (H.rnd(seed + i * 7.7) - .5) * amp * .9 : 0;
      const nx = -(y1 - y0), ny = (x1 - x0), L = Math.hypot(nx, ny) || 1;
      pts.push([x0 + (x1 - x0) * u + nx / L * j, y0 + (y1 - y0) * u + ny / L * j]);
    }
    return pts;
  };
  H.tornPath = (w, h, amp, seed, sides = 'tblr', grow = 0) => {
    const a = -w / 2 - grow, b = w / 2 + grow, c = -h / 2 - grow, d = h / 2 + grow;
    const P = [...edge(a, c, b, c, amp, seed, sides.includes('t')), ...edge(b, c, b, d, amp, seed + 50, sides.includes('r')), ...edge(b, d, a, d, amp, seed + 100, sides.includes('b')), ...edge(a, d, a, c, amp, seed + 150, sides.includes('l'))];
    g.beginPath(); P.forEach((p, i) => i ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1])); g.closePath();
  };
  H.shadow = (on = true, blur = 26, oy = 12, a = .42) => { g.shadowColor = on ? `rgba(30,18,6,${a})` : 'transparent'; g.shadowBlur = on ? blur : 0; g.shadowOffsetY = on ? oy : 0; g.shadowOffsetX = on ? oy * .35 : 0; };
  // torn coloured paper with white fibrous rim
  H.torn = (cx, cy, w, h, rot, col, seed = 1, o = {}) => {
    g.save(); g.translate(cx, cy); g.rotate(rot); if (o.scale) g.scale(o.scale, o.scale);
    const amp = o.amp || 16;
    H.shadow(o.shadow !== false);
    H.tornPath(w, h, amp, seed, o.sides || 'tblr', o.rim === false ? 0 : 7); g.fillStyle = o.rimCol || '#f4eddb'; if (o.rim !== false) g.fill(); H.shadow(false);
    H.tornPath(w, h, amp, seed + 9, o.sides || 'tblr', 0); g.fillStyle = col; g.fill();
    g.save(); g.clip(); H.grainFill(.55);
    if (o.halftone) { g.globalCompositeOperation = 'multiply'; g.fillStyle = g.createPattern(H.tiles().dots, 'repeat'); g.globalAlpha = o.halftone; g.fillRect(-w / 2, -h / 2, w, h); g.globalCompositeOperation = 'source-over'; g.globalAlpha = 1; }
    if (o.draw) o.draw(w, h);
    g.restore(); g.restore();
  };
  // ---------- type ----------
  H.fit = (txt, maxW, font, maxSize = 400) => { let s = maxSize; g.font = font(s); while (g.measureText(txt).width > maxW && s > 10) { s -= 2; g.font = font(s); } return s; };
  H.A = (s) => `${s}px Anton`; H.O = (s) => `700 ${s}px Oswald`; H.P = (s) => `900 ${s}px "Playfair Display"`;
  H.text = (txt, x, y, size, o = {}) => {
    g.save(); g.font = (o.font || H.A)(size); g.textBaseline = o.base || 'alphabetic'; g.textAlign = o.align || 'left'; g.fillStyle = o.col || H.C.ink;
    if (o.spacing && 'letterSpacing' in g) g.letterSpacing = o.spacing + 'px';
    if (o.stroke) { g.lineJoin = 'round'; g.lineWidth = o.stroke; g.strokeStyle = o.strokeCol || '#fff'; g.strokeText(txt, x, y); }
    if (o.shadow) { g.shadowColor = o.shadow; g.shadowBlur = 0; g.shadowOffsetX = 5; g.shadowOffsetY = 6; }
    g.fillText(txt, x, y); g.restore();
  };
  // bold headline clipping: torn newspaper paper, lines of Anton, halftone + fake body text
  H.clip = (cx, cy, w, rot, lines, o = {}) => {
    const size = o.size || 120, lh = size * 1.0, h = lines.length * lh + (o.padY || 70);
    H.torn(cx, cy, w, h, rot, o.paper || '#ece1c5', o.seed || 4, { amp: o.amp || 13, halftone: o.halftone ?? .10, draw: (ww, hh) => {
      if (o.body) { g.fillStyle = 'rgba(40,30,20,.35)'; for (let i = 0; i < 3; i++) { g.fillRect(-ww / 2 + 36, -hh / 2 + 24 + i * 9, ww * (.22 + H.rnd(i + 9) * .25), 3); } }
      lines.forEach((ln, i) => { const col = (o.cols && o.cols[i]) || o.col || H.C.ink; const s = H.fit(ln, ww - 70, o.font || H.A, size); g.font = (o.font || H.A)(s); g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillStyle = col; g.fillText(ln, 0, -hh / 2 + (o.padY || 70) / 2 + lh * (i + .52)); });
    } });
  };
  // yellow highlighter / brush bar, prog 0..1 draws on left->right
  H.hl = (x, y, w, h, prog = 1, col = H.C.mustard, seed = 2, rot = 0) => {
    if (prog <= 0) return; const ww = w * H.cl(prog);
    g.save(); g.translate(x, y); g.rotate(rot);
    g.beginPath(); const n = 12; const top = [], bot = [];
    for (let i = 0; i <= n; i++) { const u = i / n; top.push([ww * u, (H.rnd(seed + i) - .5) * 5]); bot.push([ww * u, h + (H.rnd(seed + i + 30) - .5) * 5]); }
    const L = (H.rnd(seed + 60) - .5) * 14;
    g.moveTo(-6 + L, 5); top.forEach(p => g.lineTo(p[0], p[1])); g.lineTo(ww + 12, h * .3); g.lineTo(ww + 4, h * .55); g.lineTo(ww + 14, h * .85); bot.reverse().forEach(p => g.lineTo(p[0], p[1])); g.lineTo(-10 + L, h * .7); g.lineTo(-2 + L, h * .35); g.closePath();
    g.fillStyle = col; g.fill(); g.save(); g.clip(); // brush streaks
    for (let i = 0; i < 26; i++) { g.strokeStyle = H.rnd(i + 7) > .5 ? 'rgba(255,235,150,.35)' : 'rgba(150,100,0,.18)'; g.lineWidth = 1 + H.rnd(i + 8) * 2.4; const yy = H.rnd(i + 9) * h; g.beginPath(); g.moveTo(-10, yy); g.lineTo(ww + 20, yy + (H.rnd(i + 10) - .5) * 6); g.stroke(); }
    g.restore(); g.restore();
  };
  // masking tape piece
  H.tape = (cx, cy, w, h, rot, col = 'rgba(232,218,178,.82)') => {
    g.save(); g.translate(cx, cy); g.rotate(rot); g.shadowColor = 'rgba(0,0,0,.25)'; g.shadowBlur = 8; g.shadowOffsetY = 3;
    g.beginPath(); const z = 5; g.moveTo(-w / 2, -h / 2);
    for (let i = 0; i <= h / z; i++) g.lineTo(-w / 2 + (i % 2 ? 5 : 0), -h / 2 + i * z); g.lineTo(-w / 2, h / 2); g.lineTo(w / 2, h / 2);
    for (let i = h / z; i >= 0; i--) g.lineTo(w / 2 - (i % 2 ? 5 : 0), -h / 2 + i * z); g.closePath(); g.fillStyle = col; g.fill(); g.shadowColor = 'transparent';
    g.save(); g.clip(); g.fillStyle = 'rgba(255,255,255,.18)'; g.fillRect(-w / 2, -h / 2, w, h / 3); H.grainFill(.55); g.restore(); g.restore();
  };
  // sticker cutout from asset PNG (already has border); drop shadow
  H.img = (name, cx, cy, w, rot = 0, o = {}) => {
    const im = H.IMG[name]; const h = w * im.height / im.width;
    g.save(); g.translate(cx, cy); g.rotate(rot); if (o.flip) g.scale(-1, 1); H.shadow(o.shadow !== false, o.blur || 26, o.oy || 14, .45);
    g.drawImage(im, -w / 2, -h / 2, w, h); g.restore(); return h;
  };
  H.imgSize = (name, w) => w * H.IMG[name].height / H.IMG[name].width;
  // ---------- ornaments ----------
  H.tri = (x, y, s, rot, col) => { g.save(); g.translate(x, y); g.rotate(rot); g.beginPath(); g.moveTo(0, -s); g.lineTo(s * .9, s * .7); g.lineTo(-s * .9, s * .7); g.closePath(); g.fillStyle = col; H.shadow(true, 8, 4, .3); g.fill(); g.restore(); };
  H.circ = (x, y, r, col, ring = 0) => { g.save(); H.shadow(!ring, 8, 4, .3); g.beginPath(); g.arc(x, y, r, 0, 7); if (ring) { g.lineWidth = ring; g.strokeStyle = col; g.stroke(); } else { g.fillStyle = col; g.fill(); } g.restore(); };
  H.zig = (x, y, w, rot, col, lw = 8) => { g.save(); g.translate(x, y); g.rotate(rot); g.beginPath(); g.moveTo(0, 0); const n = 6; for (let i = 1; i <= n; i++) g.lineTo(w / n * i, i % 2 ? -w * .1 : w * .1); g.lineWidth = lw; g.lineJoin = 'miter'; g.strokeStyle = col; g.stroke(); g.restore(); };
  H.swatch = (cx, cy, w, h, rot, kind = 'check', col = '#111') => { // checker / halftone swatch with torn edges
    H.torn(cx, cy, w, h, rot, '#efe6cf', 21 + (cx | 0) % 9, { amp: 8, draw: (ww, hh) => {
      g.fillStyle = col; if (kind === 'check') { const s = 16; for (let i = 0; i * s < ww; i++) for (let j = 0; j * s < hh; j++) if ((i + j) % 2 === 0) g.fillRect(-ww / 2 + i * s, -hh / 2 + j * s, s, s); }
      else { for (let i = 0; i * 14 < ww + 14; i++) for (let j = 0; j * 14 < hh + 14; j++) { const r = 1.5 + 5 * (i / (ww / 14)); g.beginPath(); g.arc(-ww / 2 + i * 14 + (j % 2 ? 7 : 0), -hh / 2 + j * 14, r, 0, 7); g.fill(); } } } });
  };
  // hand-drawn marker arrow along points; dash for thin dashed arrows
  H.arrow = (pts, col = H.C.red, lw = 12, o = {}) => {
    const prog = o.prog ?? 1; g.save(); g.lineCap = 'round'; g.lineJoin = 'round'; g.strokeStyle = col; g.lineWidth = lw; if (o.dash) g.setLineDash(o.dash);
    if (o.shadow) H.shadow(true, 6, 4, .25);
    const jit = pts.map((p, i) => [p[0] + (H.rnd(i + (o.seed || 1)) - .5) * 5, p[1] + (H.rnd(i + 70 + (o.seed || 1)) - .5) * 5]);
    g.beginPath(); g.moveTo(jit[0][0], jit[0][1]);
    if (jit.length === 3) g.quadraticCurveTo(jit[1][0], jit[1][1], jit[2][0], jit[2][1]); else if (jit.length === 4) g.bezierCurveTo(...jit[1], ...jit[2], ...jit[3]); else jit.forEach(p => g.lineTo(p[0], p[1]));
    if (prog < 1) { g.setLineDash([2000 * prog, 2000]); } g.stroke(); g.setLineDash([]);
    if (prog >= .98 && !o.noHead) { const a = jit[jit.length - 1], b = jit[jit.length - 2]; const ang = Math.atan2(a[1] - b[1], a[0] - b[0]); const hl = lw * 2.6;
      g.beginPath(); g.moveTo(a[0] - Math.cos(ang - .45) * hl, a[1] - Math.sin(ang - .45) * hl); g.lineTo(a[0] + Math.cos(ang) * 2, a[1] + Math.sin(ang) * 2); g.lineTo(a[0] - Math.cos(ang + .45) * hl, a[1] - Math.sin(ang + .45) * hl); g.stroke(); }
    g.restore();
  };
  // white die sticker (alea iacta est)
  H.die = (cx, cy, s, rot, face = 6) => {
    g.save(); g.translate(cx, cy); g.rotate(rot); H.shadow(true, 22, 12, .5);
    const rr = (x, y, w, h, r) => { g.beginPath(); g.roundRect(x, y, w, h, r); };
    rr(-s / 2 - 16, -s / 2 - 16, s + 32, s + 32, s * .22); g.fillStyle = '#f4eddb'; g.fill(); H.shadow(false);
    rr(-s / 2, -s / 2, s, s, s * .18); const gr = g.createLinearGradient(-s / 2, -s / 2, s / 2, s / 2); gr.addColorStop(0, '#fffdf6'); gr.addColorStop(1, '#d9cfb8'); g.fillStyle = gr; g.fill(); g.lineWidth = 6; g.strokeStyle = H.C.ink; g.stroke();
    const P = { 1: [[0, 0]], 2: [[-1, -1], [1, 1]], 3: [[-1, -1], [0, 0], [1, 1]], 4: [[-1, -1], [1, -1], [-1, 1], [1, 1]], 5: [[-1, -1], [1, -1], [0, 0], [-1, 1], [1, 1]], 6: [[-1, -1], [1, -1], [-1, 0], [1, 0], [-1, 1], [1, 1]] }[face];
    g.fillStyle = face === 1 ? H.C.red : H.C.ink; P.forEach(([a, b]) => { g.beginPath(); g.arc(a * s * .26, b * s * .26, s * .085, 0, 7); g.fill(); }); g.restore();
  };
  // round badge with text
  H.badge = (cx, cy, r, col, lines, rot = 0, tcol = H.C.ink) => {
    g.save(); g.translate(cx, cy); g.rotate(rot); H.shadow(true, 14, 8, .4); g.beginPath();
    for (let i = 0; i < 40; i++) { const a = i / 40 * Math.PI * 2, rr = r * (i % 2 ? .95 : 1.0) + (H.rnd(i) - .5) * 4; g.lineTo(Math.cos(a) * rr, Math.sin(a) * rr); }
    g.closePath(); g.fillStyle = col; g.fill(); H.shadow(false); g.save(); g.clip(); H.grainFill(.7); g.restore();
    lines.forEach((l, i) => { const s = H.fit(l.t, r * 1.55, l.f || H.A, l.s || 90); H.text(l.t, 0, l.y, s, { font: l.f || H.A, col: l.c || tcol, align: 'center', base: 'middle' }); }); g.restore();
  };
  // overlay: vignette + paper grain + slight warm tint for cohesion
  H.finish = () => {
    const gr = g.createRadialGradient(W / 2, Hh / 2, Math.min(W, Hh) * .45, W / 2, Hh / 2, Math.max(W, Hh) * .75); gr.addColorStop(0, 'rgba(0,0,0,0)'); gr.addColorStop(1, 'rgba(30,15,0,.28)'); g.fillStyle = gr; g.fillRect(0, 0, W, Hh);
    g.save(); g.beginPath(); g.rect(0, 0, W, Hh); g.globalCompositeOperation = 'multiply'; H.grainFill(.35); g.restore();
  };
  window.H = H;
};

const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1920, height: 1920 } });
await page.setContent('<html><body style="margin:0;background:#000"><canvas id="c"></canvas></body></html>');
await page.addStyleTag({ content: Object.entries(FONTS).map(([n, d]) => { const fam = n === 'Playfair' || n.startsWith('Playfair') ? 'Playfair Display' : n; return `@font-face{font-family:"${fam}";src:url(${d});font-weight:100 900}`; }).join('\n') });
await page.evaluate(LIB);
await page.evaluate(async (IMGS) => {
  H.IMG = {}; await Promise.all(Object.entries(IMGS).map(([k, u]) => new Promise(r => { const i = new Image(); i.onload = () => { H.IMG[k] = i; r(); }; i.src = u; })));
  await Promise.all(['Anton', 'Oswald', 'Playfair Display'].map(f => document.fonts.load(`700 40px "${f}"`)));
  await document.fonts.load('900 40px "Playfair Display"');
}, IMG);
await page.addScriptTag({ content: fs.readFileSync(scenesJs, 'utf8') });
const names = await page.evaluate(() => Object.keys(window.SCENES));
for (const n of names.filter(n => !only.length || only.includes(n))) {
  const data = await page.evaluate(([n, t]) => { const s = SCENES[n], cv = document.getElementById('c'); cv.width = s.w; cv.height = s.h; const g = cv.getContext('2d'); g.setTransform(1, 0, 0, 1, 0, 0); H.use(g, s.w, s.h); s.draw(t, H); return cv.toDataURL('image/png'); }, [n, T]);
  fs.writeFileSync(path.join(outDir, n + '.png'), Buffer.from(data.split(',')[1], 'base64')); console.log('wrote', n);
}
await browser.close();
