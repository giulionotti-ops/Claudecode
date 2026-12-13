// Free Vox-style beat renderer: Canvas2D in headless Chromium (Playwright). No paid keys.
// Usage: node free_vox_frames.mjs spec.json outdir   -> outdir/f0000.png ... (1080x1920)
// spec: {fps,dur,year,kicker,caps:[{t0,t1,words:[[word,startSec],...]}]}
import { createRequire } from 'module';
const { chromium } = createRequire((process.env.PW_DIR || process.cwd()) + '/')('playwright');
import fs from 'fs';
const [specPath, out] = process.argv.slice(2);
const spec = JSON.parse(fs.readFileSync(specPath, 'utf8'));
fs.mkdirSync(out, { recursive: true });
const page_fn = () => {
  const W = 1080, H = 1920, cv = document.getElementById('c'), g = cv.getContext('2d');
  const rnd = (s) => { let x = Math.sin(s * 127.1) * 43758.5453; return x - Math.floor(x); };
  const ez = (t) => t < 0 ? 0 : t > 1 ? 1 : 1 - Math.pow(1 - t, 3);
  const seg = (t, a, b) => ez((t - a) / (b - a));
  // paper texture (static, built once)
  const paper = document.createElement('canvas'); paper.width = W; paper.height = H;
  const p = paper.getContext('2d'); p.fillStyle = '#efe6d2'; p.fillRect(0, 0, W, H);
  for (let i = 0; i < 26000; i++) { p.fillStyle = `rgba(${90 + rnd(i) * 60},${70 + rnd(i + 1) * 50},40,${rnd(i + 2) * 0.06})`; p.fillRect(rnd(i + 3) * W, rnd(i + 4) * H, 1 + rnd(i + 5) * 3, 1 + rnd(i + 6) * 3); }
  for (let i = 0; i < 9; i++) { const gr = p.createRadialGradient(rnd(i) * W, rnd(i + 9) * H, 10, rnd(i) * W, rnd(i + 9) * H, 420); gr.addColorStop(0, 'rgba(160,120,60,.07)'); gr.addColorStop(1, 'rgba(160,120,60,0)'); p.fillStyle = gr; p.fillRect(0, 0, W, H); }
  const IT = [[7,44],[8.5,44.3],[10,44],[11,42.5],[12.3,41.5],[14,40.8],[15.5,40],[16,38.5],[15.7,38],[16.5,38.4],[17,39],[16.5,39.7],[18.5,40.2],[18.2,40.5],[16.8,41],[15.9,41.9],[14,42.5],[13.5,43.6],[12.5,44.2],[12.3,45.2],[13.7,45.6],[13.5,46.5],[12,46.8],[10.5,46.8],[7,45.9]];
  const hl = (x, y, w, h, prog, col) => { // highlighter stroke drawing on
    g.save(); g.globalCompositeOperation = 'multiply'; g.fillStyle = col; g.beginPath();
    const ww = w * prog; g.moveTo(x, y + 4); g.lineTo(x + ww, y); g.lineTo(x + ww + 6, y + h); g.lineTo(x - 4, y + h - 3); g.closePath(); g.fill(); g.restore(); };
  const card = (x, y, w, h, rot, draw, sh = 1) => { // white-bordered cutout
    g.save(); g.translate(x, y); g.rotate(rot); g.shadowColor = 'rgba(40,25,10,.45)'; g.shadowBlur = 28; g.shadowOffsetY = 14;
    g.fillStyle = '#fff'; g.fillRect(-w / 2 - 16, -h / 2 - 16, w + 32, h + 32); g.shadowColor = 'transparent';
    g.beginPath(); g.rect(-w / 2, -h / 2, w, h); g.clip(); draw(w, h); g.restore(); };
  const wrap = (txt, x, y, mw, lh) => { };
  window.draw = (t, spec) => {
    g.drawImage(paper, 0, 0);
    const k = t / spec.dur;
    // kicker + year
    g.save(); g.font = '800 54px "DejaVu Sans", sans-serif'; g.fillStyle = '#1a1a1a'; g.textBaseline = 'alphabetic';
    const ka = seg(t, 0.0, 0.4); g.globalAlpha = ka; g.fillText(spec.kicker, 70, 150 - (1 - ka) * 20); g.restore();
    hl(60, 170, 300 * 1.0, 10, seg(t, 0.2, 0.7), 'rgba(255,60,50,.9)');
    g.save(); g.font = '900 250px "DejaVu Sans", sans-serif'; g.fillStyle = '#111';
    const ya = seg(t, 0.15, 0.6); g.globalAlpha = ya; g.translate(60, 430 + (1 - ya) * 40); g.fillText(spec.year, 0, 0); g.restore();
    hl(50, 300, 760 * 1, 150, seg(t, 0.6, 1.3), 'rgba(255,230,0,.85)');
    // map card with slow Ken Burns
    const mz = 1 + 0.05 * k, ma = seg(t, 0.3, 0.9);
    g.save(); g.globalAlpha = ma;
    card(540 + 10 * (1 - ma) * 10, 870 - (1 - ma) * 60, 880, 640, -0.025 + 0.006 * k, (w, h) => {
      g.fillStyle = '#d9c9a0'; g.fillRect(-w / 2, -h / 2, w, h);
      g.save(); g.scale(mz, mz); g.translate(-18 * k, 6 * k);
      for (let i = 0; i < 7000; i++) { g.fillStyle = `rgba(110,80,40,${rnd(i + 50) * 0.07})`; g.fillRect((rnd(i + 51) - .5) * w, (rnd(i + 52) - .5) * h, 2, 2); }
      g.fillStyle = '#9fc2c8'; g.fillRect(-w / 2, -h / 2, w, h); // sea
      const X = (lo) => (lo - 12.5) * 62, Y = (la) => -(la - 42.2) * 72;
      g.beginPath(); IT.forEach(([lo, la], i) => i ? g.lineTo(X(lo), Y(la)) : g.moveTo(X(lo), Y(la))); g.closePath();
      g.fillStyle = '#e8d9ae'; g.fill(); g.lineWidth = 5; g.strokeStyle = '#6b4a22'; g.stroke();
      g.strokeStyle = 'rgba(90,60,30,.25)'; g.lineWidth = 1.5; for (let i = -8; i < 9; i++) { g.beginPath(); g.moveTo(i * 90, -h); g.lineTo(i * 90, h); g.moveTo(-w, i * 90); g.lineTo(w, i * 90); g.stroke(); }
      // Rubicon (river), Rome, Ariminum
      const rx = X(12.4), ry = Y(44.05), rm = [X(12.5), Y(41.9)];
      g.strokeStyle = '#2a6fa8'; g.lineWidth = 9; g.lineCap = 'round'; g.beginPath(); g.moveTo(rx - 40, ry - 90); g.quadraticCurveTo(rx + 30, ry - 30, rx + 20, ry + 30); g.quadraticCurveTo(rx + 5, ry + 70, rx + 70, ry + 110); g.stroke();
      // red marker arrow drawing on from north? Caesar marched south: Gaul -> Rome
      const a = seg(t, 1.5, 2.9); const sx = rx - 90, sy = ry - 190, ex = rm[0], ey = rm[1] - 20;
      g.strokeStyle = '#e8261c'; g.lineWidth = 13; g.beginPath(); g.moveTo(sx, sy);
      const px = (u) => [sx + (ex - sx) * u + Math.sin(u * 3.1) * 22, sy + (ey - sy) * u];
      for (let u = 0; u <= a; u += 0.02) g.lineTo(...px(u)); g.stroke();
      if (a > 0.98) { g.fillStyle = '#e8261c'; g.beginPath(); g.moveTo(ex, ey + 20); g.lineTo(ex - 24, ey - 14); g.lineTo(ex + 24, ey - 14); g.fill(); }
      g.fillStyle = '#111'; g.beginPath(); g.arc(rm[0], rm[1], 11, 0, 7); g.fill();
      g.font = '800 40px "DejaVu Sans", sans-serif'; g.fillText('ROMA', rm[0] + 24, rm[1] + 14);
      g.fillStyle = '#1d4f7d'; g.fillText('RUBICON', rx + 56, ry - 52);
      const pulse = seg(t, 1.4, 1.9) * (1 - seg(t, 2.6, 3.3) * .0); g.strokeStyle = '#e8261c'; g.lineWidth = 6; g.beginPath(); g.arc(rx + 24, ry + 8, 34 + 10 * Math.sin(t * 6), 0, 6.3 * pulse); g.stroke();
      g.restore();
    }); g.restore();
    // Caesar profile cutout card
    const ca = seg(t, 0.9, 1.5);
    g.save(); g.globalAlpha = ca;
    card(790 - (1 - ca) * 120, 1340, 300, 360, 0.06 - 0.01 * k, (w, h) => {
      const gr = g.createLinearGradient(0, -h / 2, 0, h / 2); gr.addColorStop(0, '#c9a463'); gr.addColorStop(1, '#8a6a34'); g.fillStyle = gr; g.fillRect(-w / 2, -h / 2, w, h);
      g.save(); g.translate(6 * Math.sin(k * 3), 0); g.fillStyle = '#e9e0cf'; g.beginPath(); // marble bust profile facing right
      g.moveTo(-110, 180); g.lineTo(-100, 90); g.quadraticCurveTo(-90, 40, -80, 10); g.quadraticCurveTo(-95, -70, -40, -120);
      g.quadraticCurveTo(30, -150, 75, -100); g.lineTo(85, -50); g.lineTo(108, -15); g.lineTo(88, -5); g.lineTo(92, 20);
      g.quadraticCurveTo(85, 45, 70, 55); g.quadraticCurveTo(75, 80, 50, 95); g.lineTo(40, 125); g.lineTo(90, 150); g.lineTo(110, 180); g.closePath(); g.fill();
      g.strokeStyle = '#6b4a22'; g.lineWidth = 4; g.stroke();
      g.strokeStyle = '#3a8a3a'; g.lineWidth = 9; g.beginPath(); // laurel
      g.arc(-5, -40, 82, Math.PI * 1.05, Math.PI * 1.85); g.stroke();
      g.restore();
      g.font = '800 34px "DejaVu Sans", sans-serif'; g.fillStyle = '#111'; g.fillText('CAESAR', -w / 2 + 16, h / 2 - 18);
    }); g.restore();
    // CIVIL WAR stamp near end
    const sa = seg(t, 3.9, 4.25);
    if (sa > 0) { g.save(); g.globalAlpha = sa; g.translate(260, 1350); g.rotate(-0.1); g.scale(1.4 - 0.4 * sa, 1.4 - 0.4 * sa); g.font = '900 78px "DejaVu Sans", sans-serif'; g.fillStyle = '#e8261c'; g.textAlign = 'center'; g.fillText('CIVIL', 0, 0); g.fillText('WAR', 0, 78); g.restore(); }
    // captions
    const cap = spec.caps.find(c => t >= c.t0 && t < c.t1);
    if (cap) {
      g.save(); g.font = '900 74px "DejaVu Sans", sans-serif'; g.textBaseline = 'alphabetic'; g.lineJoin = 'round';
      const ws = cap.words.map(([w, s]) => ({ w, s })); const sp = 24, lines = [[]], maxW = 1000; let cw = 0;
      ws.forEach(o => { const m = g.measureText(o.w).width; if (cw + m > maxW && lines[lines.length - 1].length) { lines.push([]); cw = 0; } o.m = m; lines[lines.length - 1].push(o); cw += m + sp; });
      const y0 = lines.length > 2 ? 1700 : 1730;
      lines.forEach((ln, li) => { const tw = ln.reduce((a, o) => a + o.m + sp, -sp); let x = (W - tw) / 2; const y = y0 + li * 92;
        ln.forEach(o => { const on = t >= o.s; const act = on && t < o.s + 0.5;
          g.globalAlpha = on ? 1 : 0; if (on) { g.lineWidth = 16; g.strokeStyle = '#fff'; g.strokeText(o.w, x, y); if (act) { g.fillStyle = '#ffe600'; g.fillRect(x - 6, y - 62, o.m + 12, 76); } g.fillStyle = '#111'; g.fillText(o.w, x, y); }
          x += o.m + sp; }); });
      g.restore(); }
    // vignette + grain
    const v = g.createRadialGradient(W / 2, H / 2, 600, W / 2, H / 2, 1300); v.addColorStop(0, 'rgba(60,35,10,0)'); v.addColorStop(1, 'rgba(60,35,10,.28)'); g.fillStyle = v; g.fillRect(0, 0, W, H);
  };
};
(async () => {
  const b = await chromium.launch(); const pg = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  await pg.setContent('<body style="margin:0"><canvas id="c" width="1080" height="1920"></canvas></body>');
  await pg.evaluate(`(${page_fn.toString()})()`);
  const n = Math.round(spec.fps * spec.dur);
  for (let i = 0; i < n; i++) {
    await pg.evaluate(([t, s]) => window.draw(t, s), [i / spec.fps, spec]);
    await pg.locator('#c').screenshot({ path: `${out}/f${String(i).padStart(4, '0')}.png` });
  }
  await b.close(); console.log('frames', n);
})();
