// Brush: hand-painted sumi-e / shuimo toolkit for Canvas2D. Everything is drawn in code, deterministic (seeded).
// Coordinates are plain canvas pixels. Ink goes on TRANSPARENT layers (source-over); put the layers on the paper
// with Brush.multiply() so ink stacks like real ink. Mist/white paint is normal source-over on the final canvas.
//
//   Brush.stroke(g, pts, o)   tapered stroke made of many bristle lines: noise wobble, dry breaks, wet body
//   Brush.wash(g, poly, o)    wet wash: rough polygon -> blur -> granular noise edge, pooled darker rim, fade
//   Brush.splatter(g,x,y,r,n,o) ink flecks and flicks
//   Brush.paper(w,h,seed)     rice paper canvas: warm tone, mottling, fibres, speckle
//   Brush.glyph / column      calligraphy-style pseudo characters made of brush strokes
//   Brush.seal                red carved seal, eroded
//   Brush.mistSprite          soft white mist cloud with dry streaks
//   Brush.multiply(g,img,a)   multiply-blend a layer
const Brush = (() => {
  const TAU = Math.PI * 2;
  const cl = (x, a, b) => Math.max(a, Math.min(b, x)), lerp = (a, b, t) => a + (b - a) * t;
  const sm = x => { x = cl(x, 0, 1); return x * x * (3 - 2 * x); };
  function mk(seed) { let a = seed >>> 0; return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
  function vn(seed) { const r = mk(seed), tb = []; for (let i = 0; i < 512; i++) tb.push(r()); return x => { const i = Math.floor(x), f = x - i, s = f * f * (3 - 2 * f); return tb[((i % 512) + 512) % 512] * (1 - s) + tb[(((i + 1) % 512) + 512) % 512] * s; }; }
  const NZ = vn(11), NZ2 = vn(23);
  const cv = (w, h) => { const c = document.createElement('canvas'); c.width = Math.max(1, Math.ceil(w)); c.height = Math.max(1, Math.ceil(h)); return c; };

  // ---- Catmull-Rom resample of a control polyline into dense points
  function curve(pts, step) {
    if (pts.length < 2) return pts.slice();
    const P = [pts[0], ...pts, pts[pts.length - 1]], out = [];
    for (let i = 1; i < P.length - 2; i++) {
      const p0 = P[i - 1], p1 = P[i], p2 = P[i + 1], p3 = P[i + 2], d = Math.hypot(p2[0] - p1[0], p2[1] - p1[1]), n = Math.max(2, Math.ceil(d / step));
      for (let j = 0; j < n; j++) {
        const t = j / n, t2 = t * t, t3 = t2 * t;
        out.push([.5 * (2 * p1[0] + (-p0[0] + p2[0]) * t + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3),
                  .5 * (2 * p1[1] + (-p0[1] + p2[1]) * t + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)]);
      }
    }
    out.push(pts[pts.length - 1]); return out;
  }

  // ---- the brush stroke ------------------------------------------------------------------------------
  // o: w width px, ink 'r,g,b', a alpha, bristles, tin/tout taper fractions, minw, dry 0..1 (dry-brush breaks),
  //    body 0..1 (wet filled core), wob bristle wobble px, seed, step, press(t) width multiplier, flat (blunt start)
  function stroke(g, pts, o = {}) {
    const rnd = mk(o.seed ?? 1), step = o.step || 3, S = curve(pts, step), n = S.length;
    if (n < 2) return;
    const w = o.w ?? 20, N = o.bristles ?? Math.max(4, Math.min(64, Math.round(w / 1.5))), ink = o.ink || '30,28,28', A = o.a ?? .8;
    const tin = o.tin ?? .1, tout = o.tout ?? .35, minw = o.minw ?? .05, dry = o.dry ?? .25, wob = o.wob ?? Math.max(.6, w * .035), press = o.press;
    const nx = [], ny = [];
    for (let i = 0; i < n; i++) { const a = S[Math.max(0, i - 1)], b = S[Math.min(n - 1, i + 1)], dx = b[0] - a[0], dy = b[1] - a[1], d = Math.hypot(dx, dy) || 1; nx.push(-dy / d); ny.push(dx / d); }
    const wid = t => { let k = 1; if (t < tin) k = minw + (1 - minw) * sm(t / tin); if (t > 1 - tout) k = Math.min(k, minw + (1 - minw) * sm((1 - t) / tout)); if (press) k *= press(t); return w * k / 2; };
    const sd = (o.seed ?? 1) * 7.31;
    g.save(); g.lineCap = 'round'; g.lineJoin = 'round';
    // wet body: filled outline with ragged edge
    if ((o.body ?? 0) > 0) {
      g.beginPath();
      for (let i = 0; i < n; i++) { const t = i / (n - 1), h = wid(t) * (1 + (NZ(sd + i * .12) - .5) * .3); const x = S[i][0] + nx[i] * h, y = S[i][1] + ny[i] * h; i ? g.lineTo(x, y) : g.moveTo(x, y); }
      for (let i = n - 1; i >= 0; i--) { const t = i / (n - 1), h = wid(t) * (1 + (NZ(sd + 50 + i * .12) - .5) * .3); g.lineTo(S[i][0] - nx[i] * h, S[i][1] - ny[i] * h); }
      g.closePath(); g.fillStyle = `rgba(${ink},${A * o.body * .55})`; g.fill();
    }
    g.lineCap = 'butt';
    for (let b = 0; b < N; b++) {
      const u = ((b + .5) / N) * 2 - 1 + (rnd() - .5) * 1.2 / N, edge = 1 - .5 * u * u;
      const ba = A * (.32 + .68 * rnd()) * edge * (o.bristleA ?? 1) * (N < 8 ? 1.6 : 1);
      const i0 = Math.floor(rnd() * n * .05), i1 = n - 1 - Math.floor(rnd() * n * (.04 + dry * .2));
      const lw = Math.max(.8, (w / N) * 1.55) * (.8 + rnd() * .5), bs = sd + b * 13.7, fq = .03 + rnd() * .05;
      let i = i0;
      while (i < i1) {
        const run = 3 + Math.floor(rnd() * 5), t = i / (n - 1);
        const gate = NZ(bs + i * step * fq) * .7 + NZ2(bs * 1.7 + i * step * .15) * .3;
        if (gate > dry * (.35 + .75 * t * t) * (.8 + .4 * Math.abs(u))) {
          g.beginPath();
          for (let j = i; j <= Math.min(i + run, n - 1); j++) {
            const tj = j / (n - 1), h = wid(tj), wb = (NZ(bs + j * .09) - .5) * 2 * wob, off = u * h + wb;
            const x = S[j][0] + nx[j] * off, y = S[j][1] + ny[j] * off;
            j === i ? g.moveTo(x, y) : g.lineTo(x, y);
          }
          g.lineWidth = lw; g.strokeStyle = `rgba(${ink},${ba * (.88 + .12 * rnd())})`; g.stroke();
        }
        i += run;
      }
    }
    g.restore();
  }

  // ---- grain tile used for granular wash edges and paper -----------------------------------------------
  let GRAIN = null, GRAINPAT = null;
  function grainTile() {
    if (GRAIN) return GRAIN;
    const S = 256, c = cv(S, S), x = c.getContext('2d'), img = x.createImageData(S, S), r = mk(5);
    const oct = [[8, .45], [16, .25], [32, .15], [64, .1]].map(([k, wt]) => { const t = []; for (let i = 0; i < k * k; i++) t.push(r()); return [k, wt, t]; });
    for (let j = 0; j < S; j++) for (let i = 0; i < S; i++) {
      let v = 0;
      for (const [k, wt, t] of oct) { const fx = i / S * k, fy = j / S * k, ix = Math.floor(fx), iy = Math.floor(fy), tx = fx - ix, ty = fy - iy, sx = tx * tx * (3 - 2 * tx), sy = ty * ty * (3 - 2 * ty);
        const a = t[iy % k * k + ix % k], b = t[iy % k * k + (ix + 1) % k], c2 = t[((iy + 1) % k) * k + ix % k], d = t[((iy + 1) % k) * k + (ix + 1) % k];
        v += wt * ((a * (1 - sx) + b * sx) * (1 - sy) + (c2 * (1 - sx) + d * sx) * sy); }
      v = v * .75 + r() * .25;
      const p = (j * S + i) * 4; img.data[p] = img.data[p + 1] = img.data[p + 2] = 255; img.data[p + 3] = cl((v - .42) * 3.2, 0, 1) * 255;
    }
    x.putImageData(img, 0, 0); GRAIN = c; return c;
  }

  // roughen a polygon edge (low-frequency + random)
  function rough(pts, amp, rnd, step = 8) {
    const o = [], n = pts.length;
    for (let i = 0; i < n; i++) {
      const a = pts[i], b = pts[(i + 1) % n], dx = b[0] - a[0], dy = b[1] - a[1], d = Math.hypot(dx, dy) || 1, k = Math.max(1, Math.round(d / step)), nx = -dy / d, ny = dx / d;
      for (let j = 0; j < k; j++) { const t = j / k, x = a[0] + dx * t, y = a[1] + dy * t, disp = (NZ(x * .02 + y * .023 + 3) - .5) * amp * 2.4 + (rnd() - .5) * amp * .6; o.push([x + nx * disp, y + ny * disp]); }
    }
    return o;
  }
  function pathOf(c, p) { c.beginPath(); p.forEach((q, i) => i ? c.lineTo(q[0], q[1]) : c.moveTo(q[0], q[1])); c.closePath(); }

  // ---- wet wash ------------------------------------------------------------------------------------------
  // o: ink, a (final alpha), blur px, amp (edge roughness), grain 0..1 (noise erosion), pool 0..1 (darker rim),
  //    fade [yTop,yBottom,aTop,aBottom] vertical alpha ramp, seed
  function wash(g, poly, o = {}) {
    const rnd = mk(o.seed ?? 1), blur = o.blur ?? 10, a = o.a ?? .4, ink = o.ink || '40,40,44', pool = o.pool ?? .3;
    const rp = rough(poly, o.amp ?? 4, rnd);
    let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9; rp.forEach(p => { x0 = Math.min(x0, p[0]); y0 = Math.min(y0, p[1]); x1 = Math.max(x1, p[0]); y1 = Math.max(y1, p[1]); });
    const pad = Math.ceil(blur * 3 + 10); x0 = Math.floor(x0) - pad; y0 = Math.floor(y0) - pad; x1 = Math.ceil(x1) + pad; y1 = Math.ceil(y1) + pad;
    const w = x1 - x0, h = y1 - y0, t1 = cv(w, h), c1 = t1.getContext('2d');
    c1.translate(-x0, -y0); pathOf(c1, rp); c1.fillStyle = `rgba(${ink},${1 - pool})`; c1.fill();
    const t2 = cv(w, h), c2 = t2.getContext('2d'); c2.filter = `blur(${blur}px)`; c2.drawImage(t1, 0, 0); c2.filter = 'none';
    if (pool > 0) { c2.save(); c2.translate(-x0, -y0); pathOf(c2, rp); c2.clip(); c2.filter = `blur(${blur * .6}px)`; c2.lineWidth = blur * 1.8; c2.strokeStyle = `rgba(${ink},${pool})`; pathOf(c2, rp); c2.stroke(); c2.restore(); }
    // granular erosion + (optional) vertical fade
    if ((o.grain ?? .5) > 0) {
      c2.globalCompositeOperation = 'destination-out'; c2.globalAlpha = o.grain ?? .5;
      if (!GRAINPAT) GRAINPAT = c2.createPattern(grainTile(), 'repeat');
      c2.save(); c2.translate(Math.floor(rnd() * 200), Math.floor(rnd() * 200)); c2.fillStyle = c2.createPattern(grainTile(), 'repeat'); c2.fillRect(-300, -300, w + 600, h + 600); c2.restore();
      c2.globalAlpha = 1; c2.globalCompositeOperation = 'source-over';
    }
    if (o.fade) { const [fy0, fy1, fa0, fa1] = o.fade; c2.globalCompositeOperation = 'destination-in'; const gr = c2.createLinearGradient(0, fy0 - y0, 0, fy1 - y0); gr.addColorStop(0, `rgba(0,0,0,${fa0})`); gr.addColorStop(1, `rgba(0,0,0,${fa1})`); c2.fillStyle = gr; c2.fillRect(0, 0, w, h); c2.globalCompositeOperation = 'source-over'; }
    g.save(); g.globalAlpha *= a; g.drawImage(t2, x0, y0); g.restore();
  }

  // ---- splatter -----------------------------------------------------------------------------------------
  function splatter(g, x, y, r, n, o = {}) {
    const rnd = mk(o.seed ?? 1), ink = o.ink || '30,28,28', A = o.a ?? .8, dir = o.dir;
    g.save();
    for (let i = 0; i < n; i++) {
      const a = dir != null ? dir + (rnd() - .5) * (o.spread ?? 1.6) : rnd() * TAU, d = Math.pow(rnd(), 1.6) * r, px = x + Math.cos(a) * d, py = y + Math.sin(a) * d * (o.squash ?? 1);
      const s = (o.max ?? 4) * Math.pow(rnd(), 3) + .8;
      g.fillStyle = `rgba(${ink},${A * (.5 + rnd() * .5)})`;
      g.beginPath(); g.ellipse(px, py, s * (1 + (rnd() < .3 ? rnd() * 1.5 : 0)), s, a, 0, TAU); g.fill();
      if (rnd() < .12) { g.strokeStyle = `rgba(${ink},${A * .5})`; g.lineWidth = s * .5; g.beginPath(); g.moveTo(px, py); g.lineTo(px + Math.cos(a) * s * 5, py + Math.sin(a) * s * 5); g.stroke(); }
    }
    g.restore();
  }

  // ---- rice paper -----------------------------------------------------------------------------------------
  function paper(W, H, seed = 99) {
    const c = cv(W, H), g = c.getContext('2d'), r = mk(seed);
    g.fillStyle = '#f7f4ec'; g.fillRect(0, 0, W, H);
    // mottled tone
    g.save(); g.globalAlpha = .1; g.globalCompositeOperation = 'multiply';
    for (let oc = 0; oc < 3; oc++) { const t = grainTile(); g.save(); g.translate(oc * 77, oc * 51); g.scale(3 + oc * 2, 3 + oc * 2); g.fillStyle = g.createPattern(t, 'repeat'); g.fillStyle = g.fillStyle; g.fillRect(-100, -100, W / (3 + oc * 2) + 200, H / (3 + oc * 2) + 200); g.restore(); }
    g.restore();
    const gr = g.createRadialGradient(W / 2, H * .42, 200, W / 2, H / 2, H * .75); gr.addColorStop(0, 'rgba(255,255,252,.55)'); gr.addColorStop(1, 'rgba(205,190,165,.08)'); g.fillStyle = gr; g.fillRect(0, 0, W, H);
    g.lineCap = 'round';
    for (let i = 0; i < 7000; i++) { const x = r() * W, y = r() * H, a = r() * TAU, l = 3 + r() * 16; g.strokeStyle = `rgba(${r() < .5 ? '150,135,110' : '255,255,255'},${.03 + r() * .06})`; g.lineWidth = .5 + r() * .9; g.beginPath(); g.moveTo(x, y); g.lineTo(x + Math.cos(a) * l, y + Math.sin(a) * l); g.stroke(); }
    for (let i = 0; i < 1400; i++) { g.fillStyle = `rgba(120,105,85,${.04 + r() * .08})`; g.fillRect(r() * W, r() * H, 1 + r() * 1.6, 1 + r() * 1.6); }
    return c;
  }
  const multiply = (g, img, a = 1) => { g.save(); g.globalCompositeOperation = 'multiply'; g.globalAlpha = a; g.drawImage(img, 0, 0); g.restore(); };

  // ---- mist sprite: soft white cloud with a few dry streaks ------------------------------------------------
  function mistSprite(w, h, seed = 1, tone = '250,248,243') {
    const c = cv(w, h), g = c.getContext('2d'), rnd = mk(seed);
    const poly = []; for (let i = 0; i < 18; i++) { const a = i / 18 * TAU; poly.push([w / 2 + Math.cos(a) * w * .33 * (.85 + rnd() * .3), h / 2 + Math.sin(a) * h * .26 * (.8 + rnd() * .4)]); }
    wash(g, poly, { ink: tone, a: 1, blur: Math.min(w, h) * .18, grain: .3, pool: 0, amp: 8, seed });
    g.lineCap = 'round';
    for (let i = 0; i < 26; i++) { const y = h * (.3 + rnd() * .4), x = w * (.15 + rnd() * .4), l = w * (.15 + rnd() * .3); g.strokeStyle = `rgba(${tone},${.1 + rnd() * .2})`; g.lineWidth = 2 + rnd() * 5; g.beginPath(); g.moveTo(x, y); g.lineTo(x + l, y + (rnd() - .5) * 6); g.stroke(); }
    return c;
  }

  // ---- calligraphy-style characters made of brush strokes ---------------------------------------------------
  const PRIM = [
    r => [[.1, .45 + r() * .1], [.5, .42 + r() * .06], [.9, .38 + r() * .08]],       // heng
    r => [[.5, .08], [.48 + r() * .06, .5], [.5, .92]],                                // shu
    r => [[.72, .12], [.45, .5], [.16, .88]],                                          // pie
    r => [[.3, .42], [.6, .68], [.92, .9]],                                            // na
    r => [[.42, .26], [.5, .32], [.56, .4]],                                           // dian
    r => [[.2, .3], [.2, .7], [.24, .88], [.12, .8]],                                  // gou
  ];
  function glyph(g, x, y, size, seed, o = {}) {
    const r = mk(seed), k = 4 + Math.floor(r() * 4), w = size * (o.wr ?? .1), ink = o.ink || '28,26,26';
    for (let i = 0; i < k; i++) {
      const pr = PRIM[Math.floor(r() * PRIM.length)](r), cx = (r() - .5) * .22, cy = (r() - .5) * .22, sc = .55 + r() * .45;
      const pts = pr.map(p => [x + (p[0] + cx - .5) * size * sc + size * .5 * (1 - sc) * 0 + size * .5, y + (p[1] + cy - .5) * size * sc + size * .5]);
      stroke(g, pts, { w: w * (.7 + r() * .6), ink, a: o.a ?? .88, tin: .06, tout: .3, dry: .22, bristles: 7, seed: seed * 31 + i, step: 2, wob: .5, body: .5 });
    }
    // one big accent box stroke sometimes
    if (r() < .5) { const bx = x + size * (.25 + r() * .2), by = y + size * (.5 + r() * .15), bw = size * .38, bh = size * .3; stroke(g, [[bx, by], [bx + bw, by], [bx + bw, by + bh], [bx, by + bh], [bx, by]], { w: w * .8, ink, a: o.a ?? .88, tin: .05, tout: .2, dry: .2, bristles: 5, seed: seed * 11, step: 2, wob: .4 }); }
  }
  function column(g, x, y, n, size, seed, o = {}) { for (let i = 0; i < n; i++) glyph(g, x, y + i * size * (o.gap ?? 1.12), size * (.88 + ((seed + i * 7) % 5) * .05), seed * 13 + i, o); }

  // ---- red seal ------------------------------------------------------------------------------------------------
  function seal(g, x, y, s, seed = 1, o = {}) {
    const r = mk(seed), t = cv(s + 20, s * (o.hr ?? 1) + 20), c = t.getContext('2d'), h = s * (o.hr ?? 1);
    c.translate(10, 10); const rp = rough([[0, 0], [s, 0], [s, h], [0, h]], 2.2, r, 4);
    pathOf(c, rp); c.fillStyle = 'rgba(190,48,40,.92)'; c.fill();
    c.globalCompositeOperation = 'destination-out'; c.lineCap = 'round';
    const bw = s * .09;
    for (let i = 0; i < 6; i++) { const a = [s * (.18 + r() * .5), h * (.15 + r() * .55)], b = [a[0] + (r() - .3) * s * .45, a[1] + (r() - .4) * h * .4]; c.strokeStyle = 'rgba(0,0,0,.95)'; c.lineWidth = bw * (.7 + r() * .7); c.beginPath(); c.moveTo(a[0], a[1]); c.lineTo(b[0], b[1]); if (r() < .6) c.lineTo(b[0] + (r() - .5) * s * .3, b[1] + r() * h * .3); c.stroke(); }
    c.lineWidth = bw * .6; c.strokeRect(s * .08, h * .08, s * .84, h * .84);
    for (let i = 0; i < s * 1.2; i++) { c.fillStyle = `rgba(0,0,0,${.3 + r() * .6})`; c.fillRect(r() * s, r() * h, 1 + r() * 2, 1 + r() * 2); }
    g.save(); g.translate(x, y); g.rotate(o.rot ?? 0); g.drawImage(t, -10, -10); g.restore();
  }

  return { mk, vn, cv, curve, stroke, wash, splatter, paper, multiply, mistSprite, glyph, column, seal, rough, pathOf, sm, lerp, cl, grainTile, TAU };
})();
if (typeof module !== 'undefined') module.exports = Brush;
