// Shared hand-painted ink scene (uses brush.js). InkScene.init({story:true|false}) defines window.ready / window.frame(t).
// Everything is pixel space 1080x1920. Static layers are painted once into offscreen canvases (multiplied onto paper).
const InkScene = (() => {
  const B = Brush, W = 1080, H = 1920, TAU = Math.PI * 2, cl = B.cl, lerp = B.lerp, sm = (a, b, t) => B.sm((t - a) / (b - a));
  const INK = '28,26,27', GREY = '70,70,74';
  const R = s => B.mk(s);
  const layer = fn => { const c = B.cv(W, H), g = c.getContext('2d'); fn(g); return c; };
  const sprite = (w, h, ox, oy, fn) => { const c = B.cv(w, h), g = c.getContext('2d'); g.translate(ox, oy); fn(g); return { c, ox, oy }; };
  const put = (g, s) => g.drawImage(s.c, -s.ox, -s.oy);

  // ---------- trees ----------
  function dab(g, x, y, w, seed, a = .85) { // side-brush tuft
    const r = R(seed); B.stroke(g, [[x - w / 2, y + r() * 4], [x, y - 4 - r() * 5], [x + w / 2, y + 2 + r() * 5]], { w: w * .32, ink: INK, a, tin: .12, tout: .3, dry: .35, bristles: 9, seed, step: 2, body: .5 });
  }
  function pine(g, x, y, h, seed, s = 1, a = .9) {
    const r = R(seed), lean = (r() - .5) * h * .25;
    B.stroke(g, [[x, y], [x + lean * .6, y - h * .5], [x + lean, y - h]], { w: 7 * s, ink: INK, a, tin: .05, tout: .2, dry: .3, bristles: 6, seed, step: 3 });
    const nb = 4 + Math.round(h / 70);
    for (let j = 0; j < nb; j++) {
      const f = .25 + .75 * j / nb, by = y - h * f, bx = x + lean * f, side = j % 2 ? 1 : -1, len = h * .42 * (1 - f * .55) * (.7 + r() * .5);
      B.stroke(g, [[bx, by], [bx + side * len * .5, by - len * .12], [bx + side * len, by + len * .04]], { w: 4 * s, ink: INK, a, tin: .05, tout: .3, dry: .2, bristles: 4, seed: seed + j, step: 3 });
      dab(g, bx + side * len * .7, by - len * .02, (50 + r() * 40) * s * (1.1 - f * .4), seed * 5 + j, a * .95);
    }
    dab(g, x + lean, y - h - 6, 50 * s, seed + 99, a);
  }
  function leafStroke(g, x, y, ang, L, w, seed, a) {
    B.stroke(g, [[x, y], [x + Math.cos(ang - .12) * L * .5, y + Math.sin(ang - .12) * L * .5 + L * .1], [x + Math.cos(ang) * L, y + Math.sin(ang) * L + L * .2]], { w, ink: INK, a, tin: .12, tout: .8, minw: .02, dry: .12, bristles: 4, seed, step: 4, wob: .3 });
  }

  // ---------- mountains: wash + dry cun strokes + ridge ----------
  function peak(g, ridge, base, o) {
    const r = R(o.seed), ink = o.ink || GREY, top = Math.min(...ridge.map(p => p[1]));
    const poly = [...ridge, [ridge[ridge.length - 1][0], base], [ridge[0][0], base]];
    B.wash(g, poly, { ink, a: o.a ?? .55, blur: o.blur ?? 14, amp: 6, grain: .55, pool: .35, fade: [top, base, 1, o.fadeEnd ?? 0], seed: o.seed });
    const S = B.curve(ridge, 6), n = o.cun ?? 90;
    for (let i = 0; i < n; i++) {
      const p = S[Math.floor(r() * (S.length - 1))], len = 120 + r() * (o.len ?? 360), sl = (r() - .5) * .35 + (o.slant ?? 0);
      const x = p[0] + (r() - .5) * 40, y = p[1] + 10 + r() * 60, ww = 8 + r() * (o.wMax ?? 22);
      B.stroke(g, [[x, y], [x + sl * len * .5 + (r() - .5) * 12, y + len * .5], [x + sl * len, y + len]], { w: ww, ink, a: (o.cunA ?? .32) * (.5 + r() * .8), tin: .05, tout: .7, dry: .55, bristles: Math.round(ww / 1.6), seed: o.seed * 100 + i, step: 6, wob: ww * .08 });
    }
    // ridge brushline + dark accents
    for (let k = 0; k < S.length - 8; k += 6 + Math.floor(r() * 8)) {
      const seg = S.slice(k, k + 8 + Math.floor(r() * 10)); if (seg.length < 3) continue;
      B.stroke(g, seg.map(p => [p[0], p[1] + 3]), { w: o.rw ?? 12, ink: o.dark || '30,30,34', a: (o.ridgeA ?? .6) * (.6 + r() * .6), tin: .15, tout: .3, dry: .45, bristles: 8, seed: o.seed * 7 + k, step: 4 });
    }
    for (let i = 0; i < (o.acc ?? 12); i++) {
      const p = S[Math.floor(r() * (S.length - 1))], len = 60 + r() * 150, x = p[0] + (r() - .5) * 30, y = p[1] + 20 + r() * 80;
      B.stroke(g, [[x, y], [x + (r() - .5) * 20, y + len * .5], [x + (r() - .5) * 40, y + len]], { w: 14 + r() * 18, ink: o.dark || '30,30,34', a: (o.accA ?? .55) * (.6 + r() * .5), tin: .05, tout: .6, dry: .35, bristles: 14, seed: o.seed * 9 + i, step: 5, body: .5 });
    }
  }
  function pagoda(g, x, y, s, seed) { // painted in a few quick strokes
    const K = (x1, y1, x2, y2, w, a = .9) => B.stroke(g, [[x + x1 * s, y + y1 * s], [x + x2 * s, y + y2 * s]], { w: w * s, ink: INK, a, tin: .05, tout: .1, dry: .15, bristles: 5, seed: seed++, step: 3, wob: .4 });
    let by = 0;
    for (let i = 0; i < 4; i++) { const hw = 40 - i * 7, ry = by - 22; // roof sweeps up at ends
      B.stroke(g, [[x - (hw + 14) * s, y + (ry + 4) * s], [x - hw * .5 * s, y + (ry + 9) * s], [x + hw * .5 * s, y + (ry + 9) * s], [x + (hw + 14) * s, y + (ry + 4) * s]], { w: 11 * s, ink: INK, a: .92, tin: .05, tout: .05, dry: .15, bristles: 8, seed: seed++, step: 3, body: .8 });
      K(-hw * .5, ry + 10, -hw * .5, by + 6, 2.4); K(hw * .5, ry + 10, hw * .5, by + 6, 2.4); K(-hw * .15, ry + 10, -hw * .15, by + 6, 1.5, .6); K(hw * .15, ry + 10, hw * .15, by + 6, 1.5, .6);
      by -= 28; }
    K(0, by + 6, 0, by - 22, 2.5);
  }
  function rock(g, x, y, w, h, seed, a = .85) {
    B.wash(g, [[x, y + h], [x + w * .08, y + h * .35], [x + w * .35, y], [x + w * .7, y + h * .12], [x + w, y + h * .5], [x + w, y + h]], { ink: '32,32,36', a, blur: 6, amp: 8, grain: .12, pool: .4, seed });
    const r = R(seed);
    for (let i = 0; i < 14; i++) { const sx = x + r() * w, sy = y + h * .1 + r() * h * .4; B.stroke(g, [[sx, sy], [sx - 30 - r() * 40, sy + h * (.3 + r() * .4)]], { w: 10 + r() * 18, ink: INK, a: .5 * (.4 + r()), tin: .05, tout: .5, dry: .5, bristles: 10, seed: seed + i, step: 5 }); }
  }

  function lfade(g, y0, y1) { g.save(); g.globalCompositeOperation = 'destination-out'; const gr = g.createLinearGradient(0, y0, 0, y1); gr.addColorStop(0, 'rgba(0,0,0,0)'); gr.addColorStop(1, 'rgba(0,0,0,1)'); g.fillStyle = gr; g.fillRect(-50, y0, W + 100, y1 - y0 + 600); g.restore(); }
  // ---------- static layers ----------
  const L = {};
  function build() {
    L.paper = B.paper(W, H, 99);
    // far pale peaks (ref 3/10): soft wet washes, barely any line
    L.far = layer(g => {
      peak(g, [[-40, 980], [80, 840], [190, 760], [280, 700], [350, 760], [440, 860], [560, 940]], 1200, { seed: 3, ink: '95,95,100', a: .4, blur: 22, cun: 20, cunA: .15, ridgeA: .15, acc: 0, rw: 8 });
      peak(g, [[640, 900], [740, 790], [840, 700], [940, 760], [1040, 700], [1130, 760]], 1200, { seed: 4, ink: '90,90,96', a: .38, blur: 22, cun: 24, cunA: .15, ridgeA: .15, acc: 0, rw: 8 });
      pagoda(g, 884, 748, .55, 71);
    });
    // main tall peak with pagoda, pines (ref 3/5)
    L.main = layer(g => {
      peak(g, [[300, 1100], [350, 930], [420, 760], [480, 640], [540, 520], [590, 450], [640, 430], [690, 500], [730, 600], [790, 700], [860, 790], [960, 880], [1100, 960]], 1380,
        { seed: 8, ink: '50,50,56', a: .8, blur: 12, cun: 170, cunA: .38, len: 300, rw: 16, ridgeA: .8, acc: 40, accA: .8, wMax: 28 });
      for (const [x, y, w, h] of [[520, 560, 90, 120], [640, 640, 110, 150], [430, 760, 80, 130], [760, 760, 90, 100]]) B.wash(g, [[x - w, y], [x, y - h * .3], [x + w, y + h * .1], [x + w * .6, y + h], [x - w * .6, y + h]], { ink: '25,25,28', a: .4, blur: 16, amp: 10, grain: .5, pool: .3, seed: x });
      B.splatter(g, 640, 560, 150, 60, { seed: 3, max: 5, a: .7 });
      pagoda(g, 515, 905, 1.25, 31);
      for (const [x, y, h] of [[470, 960, 130], [590, 980, 100], [420, 1000, 90]]) pine(g, x, y, h, x, .8);
      for (const [x, y, h] of [[600, 440, 50], [660, 430, 60], [700, 495, 44]]) pine(g, x, y + 8, h, x + 3, .55);
      B.splatter(g, 760, 760, 120, 40, { seed: 5, max: 4, a: .6 });
      lfade(g, 1000, 1400);
    });
    // left cliff with pine grove, crane perch
    L.cliff = layer(g => {
      peak(g, [[-40, 720], [60, 690], [130, 720], [200, 790], [260, 880], [320, 1000], [350, 1160], [330, 1380]], 1500, { seed: 31, ink: '38,38,42', a: .72, blur: 9, cun: 130, cunA: .38, len: 230, rw: 18, ridgeA: .8, acc: 26, accA: .7, wMax: 30, slant: .08 });
      [[30, 710, 150], [100, 700, 130], [170, 750, 110], [-10, 730, 110], [240, 830, 150]].forEach((a, i) => pine(g, a[0], a[1], a[2], 40 + i, 1));
      for (let i = 0; i < 24; i++) { const r = R(i + 600); dab(g, 20 + r() * 250, 720 + r() * 160, 28 + r() * 40, i + 800, .6); }
      B.splatter(g, 200, 900, 170, 36, { seed: 9, max: 5, a: .7 });
      // waterfall: carved out of the dark cliff (paper shows through), thin grey streaks inside, light vertical accent
      g.save(); g.globalCompositeOperation = 'destination-out';
      B.stroke(g, [[226, 800], [232, 900], [222, 1010], [232, 1120], [226, 1230]], { w: 38, ink: '0,0,0', a: 1, tin: .02, tout: .25, minw: .3, dry: .2, bristles: 16, seed: 77, step: 5, wob: 2, body: 1 });
      g.restore();
      for (let i = 0; i < 5; i++) B.stroke(g, [[216 + i * 8, 830 + i * 10], [220 + i * 7, 980], [214 + i * 8, 1130 + i * 10]], { w: 3, ink: '90,90,98', a: .3, tin: .1, tout: .5, dry: .3, bristles: 3, seed: 90 + i, step: 6 });
      lfade(g, 1150, 1450);
    });
    // water: pale horizontal dry strokes and bank wash
    L.water = layer(g => {
      const r = R(77);
      B.wash(g, [[-50, 1450], [400, 1420], [900, 1450], [1130, 1430], [1130, 1990], [-50, 1990]], { ink: '110,112,118', a: .16, blur: 30, amp: 10, grain: .6, pool: .1, fade: [1420, 1990, .6, 1], seed: 12 });
      for (let i = 0; i < 40; i++) { const y = 1470 + r() * 440, x = r() * 1100 - 60, l = 120 + r() * 320; B.stroke(g, [[x, y], [x + l * .5, y + (r() - .5) * 6], [x + l, y + (r() - .5) * 8]], { w: 3 + r() * 12, ink: '90,92,98', a: .1 + r() * .2, tin: .2, tout: .5, dry: .55, bristles: 8, seed: 900 + i, step: 8 }); }
    });
    // foreground: small rock bank + plum branch with red blossoms entering from the right edge (bird-on-branch ref), lots of empty paper
    L.fore = layer(g => {
      rock(g, 760, 1790, 420, 200, 51, .8);
      for (let i = 0; i < 16; i++) { const r = R(i + 321), x = 790 + r() * 300, y = 1810 + r() * 120; B.stroke(g, [[x, y], [x + 30 + r() * 70, y + (r() - .5) * 10]], { w: 3 + r() * 6, ink: '240,238,232', a: .08 + r() * .12, tin: .1, tout: .5, dry: .3, bristles: 6, seed: i, step: 4 }); }
      const BR = (pts, w, sd, a = .88) => B.stroke(g, pts, { w, ink: '44,40,40', a, tin: .02, tout: .85, minw: .04, dry: .3, bristles: Math.max(4, Math.round(w / 2)), seed: sd, step: 5, wob: w * .05, body: .55 });
      BR([[1130, 1790], [1060, 1700], [1040, 1600], [1004, 1500], [980, 1420], [1008, 1330], [986, 1240], [1010, 1150], [996, 1070]], 24, 301);
      BR([[1010, 1330], [960, 1300], [920, 1315], [868, 1290]], 11, 302); BR([[920, 1315], [900, 1370], [872, 1392]], 6, 303);
      BR([[984, 1430], [1040, 1400], [1080, 1360], [1110, 1300]], 10, 304);
      BR([[990, 1245], [940, 1215], [902, 1180], [880, 1128]], 9, 305); BR([[940, 1215], [930, 1160]], 5, 306);
      BR([[1010, 1150], [1050, 1100], [1060, 1030], [1086, 990]], 8, 307); BR([[1000, 1086], [960, 1040], [950, 990]], 6, 308);
      BR([[1010, 1500], [960, 1530], [930, 1590]], 8, 309);
      function blossom(x, y, rr, seed) {
        const rn = R(seed), rot = rn() * TAU;
        for (let i = 0; i < 5; i++) { const a = rot + i * TAU / 5, px = x + Math.cos(a) * rr * .6, py = y + Math.sin(a) * rr * .6; g.save(); g.translate(px, py); g.rotate(a); g.fillStyle = `rgba(206,56,50,${.5 + rn() * .3})`; g.beginPath(); g.ellipse(0, 0, rr * .6, rr * .46, 0, 0, TAU); g.fill(); g.fillStyle = 'rgba(160,30,30,.25)'; g.beginPath(); g.ellipse(-rr * .1, 0, rr * .28, rr * .2, 0, 0, TAU); g.fill(); g.restore(); }
        g.fillStyle = 'rgba(110,26,24,.85)'; g.beginPath(); g.arc(x, y, rr * .17, 0, TAU); g.fill();
        g.strokeStyle = 'rgba(60,30,28,.7)'; g.lineWidth = 1.6; for (let i = 0; i < 7; i++) { const a = rn() * TAU, l = rr * (.3 + rn() * .25); g.beginPath(); g.moveTo(x, y); g.lineTo(x + Math.cos(a) * l, y + Math.sin(a) * l); g.stroke(); g.fillStyle = 'rgba(60,30,28,.8)'; g.beginPath(); g.arc(x + Math.cos(a) * l, y + Math.sin(a) * l, 1.8, 0, TAU); g.fill(); }
      }
      [[870, 1288, 30], [918, 1318, 26], [872, 1394, 22], [1046, 1402, 28], [1088, 1346, 24], [900, 1180, 30], [878, 1126, 26], [934, 1156, 22], [1058, 1030, 28], [1084, 990, 22], [950, 990, 26], [1004, 1070, 24], [1048, 1098, 20], [932, 1590, 24], [990, 1240, 20], [1012, 1152, 22]].forEach((b, i) => blossom(b[0], b[1], b[2], 400 + i));
      for (const [x, y] of [[850, 1270], [884, 1360], [1030, 1380], [960, 1300], [915, 1200], [1100, 1280], [966, 1038], [1070, 1070]]) { g.fillStyle = 'rgba(190,52,46,.85)'; g.beginPath(); g.arc(x, y, 6, 0, TAU); g.fill(); }
      B.splatter(g, 940, 1260, 150, 24, { seed: 6, max: 3, a: .6 });
      B.seal(g, 60, 1810, 58, 1, { hr: 1 });
    });
    // real calligraphy: Ma Shan Zheng (OFL) brush font. Liu Zongyuan, Jiang Xue: 孤舟蓑笠翁 / 独钓寒江雪 (public domain), read right to left
    L.callig = layer(g => {
      const col = (txt, x, y, size, step, sd) => { const r = R(sd); [...txt].forEach((ch, i) => { g.save(); g.font = `${size * (.94 + r() * .12)}px MaShan`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.translate(x + (r() - .5) * 4, y + i * step); g.rotate((r() - .5) * .05); g.shadowColor = 'rgba(28,26,27,.45)'; g.shadowBlur = 3; g.fillStyle = 'rgba(28,26,27,.9)'; g.fillText(ch, 0, 0); g.shadowBlur = 0; g.restore(); }); };
      col('孤舟蓑笠翁', 178, 150, 64, 76, 3); col('独钓寒江雪', 96, 196, 58, 70, 8);
      B.seal(g, 100, 580, 52, 3, { hr: 1 });
    });
    // red sun (mottled brush disc)
    L.sun = layer(g => {
      const cx = 857, cy = 237, r = R(5), hg = g.createRadialGradient(cx, cy, 80, cx, cy, 220); hg.addColorStop(0, 'rgba(215,95,80,.16)'); hg.addColorStop(1, 'rgba(215,95,80,0)'); g.fillStyle = hg; g.fillRect(cx - 230, cy - 230, 460, 460);
      const poly = []; for (let i = 0; i < 40; i++) { const a = i / 40 * TAU; poly.push([cx + Math.cos(a) * 104, cy + Math.sin(a) * 104]); }
      B.wash(g, poly, { ink: '205,62,50', a: .9, blur: 3, amp: 5, grain: .25, pool: .3, seed: 5 });
      for (let i = 0; i < 40; i++) { const a = r() * TAU, d = r() * 70, x = cx + Math.cos(a) * d, y = cy + Math.sin(a) * d; B.stroke(g, [[x - 40, y], [x, y + (r() - .5) * 6], [x + 40, y]], { w: 6 + r() * 10, ink: r() < .5 ? '235,130,110' : '150,36,30', a: .12 + r() * .15, tin: .2, tout: .3, dry: .5, bristles: 6, seed: i, step: 6 });}
    });
    buildFigures();
  }

  // ---------- sprites: boat, fisherman, crane ----------
  const U = 9.6; // old "unit" = px for oar geometry
  function buildFigures() {
    // sampan hull: long rim stroke, wash belly, dry streaks, upturned bow (left)
    L.boat = sprite(640, 240, 320, 130, g => {
      B.wash(g, [[-265, -34], [-140, -6], [0, 0], [140, -6], [250, -30], [225, 6], [100, 42], [-30, 50], [-170, 38], [-235, 8]], { ink: '20,20,22', a: 1, blur: 3, amp: 5, grain: .1, pool: .35, seed: 2 });
      B.stroke(g, [[-285, -62], [-230, -26], [-100, -6], [30, -2], [160, -8], [250, -34], [262, -54]], { w: 20, ink: INK, a: .95, tin: .04, tout: .12, dry: .25, bristles: 14, seed: 11, step: 4, body: .9 });
      for (let i = 0; i < 10; i++) { const r = R(i + 40), y = 6 + i * 4; B.stroke(g, [[-200 + r() * 60, y], [0, y + 2], [190 - r() * 60, y - 4]], { w: 3 + r() * 3, ink: '236,234,228', a: .22, tin: .2, tout: .3, dry: .4, bristles: 4, seed: i, step: 6 }); }
      // reflection pale strokes
      for (let i = 0; i < 9; i++) { const x = -180 + i * 46; B.stroke(g, [[x, 56], [x + 4, 85 + (i % 3) * 14], [x - 2, 105 + (i % 3) * 14]], { w: 12, ink: '60,60,64', a: .18, tin: .1, tout: .7, dry: .5, bristles: 7, seed: 60 + i, step: 6 }); }
      B.splatter(g, 0, -10, 150, 20, { seed: 2, max: 3, a: .6 });
    });
    // raincoat: ~12 big wet strokes fanning down from the shoulders, dark at top fading to grey (refs fisherman 1,3,8)
    L.body = sprite(480, 360, 240, 330, g => {
      const r = R(31);
      B.wash(g, [[-72, -250], [-30, -292], [40, -298], [96, -262], [142, -170], [160, -60], [150, 0], [-156, 0], [-142, -80], [-112, -190]], { ink: '95,95,100', a: .5, blur: 7, amp: 6, grain: .35, pool: .2, seed: 3 });
      for (let i = 0; i < 12; i++) {
        const f = i / 11, sx = -80 + f * 176, sy = -288 + 58 * Math.pow(2 * f - 1, 2), ex = -152 + f * 304 + (r() - .5) * 14, ey = -6 + r() * 12;
        B.stroke(g, [[sx, sy], [(sx + ex) / 2 + (f - .5) * 36, -150 + r() * 30], [ex, ey]], { w: 60 + r() * 30, ink: INK, a: .8 + r() * .12, tin: .04, tout: .2, dry: .5, bristles: 36, seed: 20 + i, step: 6, wob: 3, body: .55 });
      }
      B.stroke(g, [[-112, -212], [-40, -262], [60, -262], [124, -200]], { w: 46, ink: INK, a: .8, tin: .04, tout: .12, dry: .5, bristles: 28, seed: 90, step: 6, wob: 3, body: .6 });
      B.stroke(g, [[-150, -118], [-40, -165], [70, -160], [152, -108]], { w: 44, ink: INK, a: .62, tin: .04, tout: .12, dry: .6, bristles: 26, seed: 91, step: 6, wob: 3 });
      for (const ty of [-182, -108]) for (let i = 0; i < 8; i++) { const x = -135 + i * 38 + r() * 10 + (ty > -150 ? 8 : 0); B.stroke(g, [[x, ty], [x + (r() - .5) * 16, ty + 30 + r() * 22]], { w: 17 + r() * 7, ink: INK, a: .7, tin: .05, tout: .85, dry: .35, bristles: 6, seed: 170 + i + (ty > -150 ? 20 : 0), step: 4 }); }
      for (let i = 0; i < 8; i++) { const x = -165 + i * 44 + r() * 10; B.stroke(g, [[x, -34], [x + (r() - .5) * 16, 6 + r() * 14]], { w: 15 + r() * 8, ink: INK, a: .8, tin: .05, tout: .85, dry: .3, bristles: 6, seed: 70 + i, step: 4 }); }
      g.save(); g.globalCompositeOperation = 'destination-out';
      const gr = g.createLinearGradient(0, -250, 0, 0); gr.addColorStop(0, 'rgba(0,0,0,0)'); gr.addColorStop(1, 'rgba(0,0,0,.55)'); g.fillStyle = gr; g.fillRect(-240, -330, 480, 340);
      for (let i = 0; i < 7; i++) { const x = -110 + r() * 220, y = -220 + r() * 90; B.stroke(g, [[x, y], [x - 14 + r() * 28, y + 70 + r() * 60], [x - 24 + r() * 48, y + 150 + r() * 60]], { w: 9 + r() * 10, ink: '0,0,0', a: .5, tin: .1, tout: .7, dry: .7, bristles: 12, seed: 140 + i, step: 5, wob: 2 }); }
      g.restore();
      for (let i = 0; i < 6; i++) { const sd = i % 2 ? 1 : -1, y0 = -150 + r() * 80; B.stroke(g, [[sd * (110 + r() * 20), y0], [sd * (150 + r() * 25), y0 + 50 + r() * 20], [sd * (170 + r() * 30), -6 + r() * 14]], { w: 14 + r() * 8, ink: INK, a: .35, tin: .05, tout: .7, dry: .8, bristles: 16, seed: 200 + i, step: 5, wob: 4 }); }
      for (let i = 0; i < 9; i++) { const x = -170 + i * 42 + r() * 14; B.stroke(g, [[x, -40 + r() * 20], [x + (r() - .5) * 40, -4], [x + (r() - .5) * 60, 14 + r() * 14]], { w: 8 + r() * 8, ink: INK, a: .3, tin: .05, tout: .8, dry: .8, bristles: 8, seed: 230 + i, step: 4, wob: 3 }); }
      B.splatter(g, -30, -60, 150, 14, { seed: 7, max: 3, a: .6 });
      B.splatter(g, 0, -10, 190, 10, { seed: 9, max: 3, a: .5 });
    });
    // head: white-bearded old face in profile (pale skin wash, fine lines) + conical straw hat sitting on it; painted source-over so pale paint hides what is behind
    L.head = sprite(360, 300, 180, 250, g => {
      const K = (pts, o) => B.stroke(g, pts, Object.assign({ ink: INK, a: .9, tin: .08, tout: .25, dry: .1, bristles: 3, step: 2, wob: .3 }, o));
      K([[18, -64], [34, -30], [30, 4]], { w: 8, ink: '110,110,116', a: .5, bristles: 4, seed: 41 });
      B.wash(g, [[-30, -86], [10, -88], [22, -62], [18, -30], [6, -12], [-20, -12], [-34, -28], [-40, -44], [-50, -54], [-37, -63], [-34, -76]], { ink: '238,206,176', a: .95, blur: 1.5, amp: 1.5, grain: 0, pool: .3, seed: 4 });
      B.wash(g, [[-32, -78], [26, -80], [26, -62], [-34, -62]], { ink: '110,80,60', a: .32, blur: 5, amp: 2, grain: 0, pool: 0, seed: 44 });
      B.wash(g, [[-28, -32], [-32, -6], [-20, 28], [2, 48], [24, 28], [24, -8], [10, -22]], { ink: '252,250,245', a: .96, blur: 2.2, amp: 3, grain: 0, pool: 0, seed: 45 });
      B.wash(g, [[2, -30], [24, -8], [22, 30], [2, 48]], { ink: '150,150,158', a: .2, blur: 6, amp: 3, grain: .2, pool: 0, seed: 46 });
      const r = R(47);
      for (let i = 0; i < 10; i++) { const x0 = -26 + i * 4.8, y0 = -26 + (i % 3) * 4; K([[x0, y0], [x0 * .8 - 4 + r() * 4, y0 + 30 + r() * 8], [x0 * .55 + r() * 6, 38 + r() * 14 + Math.sin(i) * 4]], { w: 3 + r() * 1.2, ink: '88,88,96', a: .7, tin: .04, tout: .75, bristles: 3, seed: 50 + i, step: 3, wob: .5 }); }
      K([[-36, -76], [-38, -64], [-50, -54], [-40, -47], [-38, -41], [-32, -33], [-33, -22], [-26, -13]], { w: 3.4, a: .9, tin: .04, tout: .15, seed: 60 });
      K([[-33, -33], [-20, -30], [-8, -32]], { w: 5, ink: '70,70,76', a: .7, seed: 61 });
      K([[-28, -64], [-20, -62], [-14, -63]], { w: 3, a: .9, seed: 62 });
      K([[-31, -70], [-18, -72], [-8, -70]], { w: 4.5, ink: '120,120,128', a: .6, seed: 63 });
      K([[8, -58], [12, -48], [8, -40]], { w: 2.6, a: .7, seed: 64 });
      K([[-24, -14], [-12, 8], [-6, 22]], { w: 2.4, ink: '60,60,66', a: .5, seed: 65 });
      // hat: pale ochre cone, dark brush rim, ribs
      B.wash(g, [[-104, -78], [-52, -98], [-14, -146], [4, -176], [26, -146], [60, -100], [108, -76], [50, -66], [-50, -68]], { ink: '250,246,238', a: 1, blur: 2, amp: 2, grain: 0, pool: 0, seed: 70 });
      B.wash(g, [[-104, -78], [-52, -98], [-14, -146], [4, -176], [26, -146], [60, -100], [108, -76], [50, -66], [-50, -68]], { ink: '232,200,140', a: .78, blur: 2.5, amp: 3, grain: .45, pool: .4, seed: 7 });
      B.wash(g, [[6, -176], [26, -146], [60, -100], [108, -76], [50, -66], [14, -70]], { ink: '120,86,44', a: .32, blur: 4, amp: 3, grain: .3, pool: 0, seed: 71 });
      for (let i = -4; i <= 4; i++) K([[4 + i * 1.5, -170], [4 + i * 7, -124], [4 + i * 22, -78]], { w: 2.4, ink: '120,90,50', a: .5, tout: .15, seed: 80 + i + 5, step: 4 });
      for (let i = 0; i < 4; i++) K([[30 + i * 14, -150 + i * 12], [52 + i * 16, -116 + i * 8], [78 + i * 12, -84]], { w: 8, ink: '70,50,30', a: .35, tout: .5, dry: .5, bristles: 5, seed: 90 + i, step: 4 });
      K([[-110, -78], [-50, -68], [10, -66], [70, -68], [114, -78]], { w: 11, a: .92, tin: .03, tout: .1, dry: .28, bristles: 9, seed: 12, step: 4, body: .8 });
      K([[-50, -86], [0, -92], [50, -88]], { w: 5, ink: '100,70,40', a: .45, dry: .4, bristles: 4, seed: 13 });
      K([[-22, -66], [-24, -20]], { w: 1.8, ink: '90,70,50', a: .5, seed: 14 });
    });
    L.rain = 1;
  }

  // ---------- live pieces ----------
  const MISTS = []; function buildMists() { for (let i = 0; i < 6; i++) MISTS.push(B.mistSprite(900, 320, 100 + i)); }
  // mist: [spriteIdx, x, y, scale, alpha, speed, phase]
  const MIST = [[0, 520, 1080, 1.1, .85, 4, 0], [1, 760, 800, 1.0, .75, 6, 1], [2, 260, 960, 1.0, .85, 5, 2], [3, 840, 1180, 1.2, .8, 7, 3], [4, 380, 1280, .9, .9, 5, 4], [5, 600, 620, .9, .6, 5, 5], [0, 140, 700, .8, .7, 4, 6], [1, 900, 540, .8, .5, 6, 7], [2, 520, 1390, 1.3, .8, 6, 8], [3, 160, 1400, 1, .7, 4, 9]];
  function drawMist(c, t, from, to, a = 1) { MIST.forEach((m, i) => { if (m[2] < from || m[2] >= to) return; const s = m[3], sp = MISTS[m[0]]; c.save(); c.globalAlpha = cl(m[4] * a * (.88 + .12 * Math.sin(t * .5 + m[6])), 0, 1); c.drawImage(sp, m[1] - 450 * s + Math.sin(t * .3 + m[6]) * 40 + t * m[5], m[2] - 160 * s + Math.sin(t * .2 + m[6] * 2) * 8, 900 * s, 320 * s); c.restore(); }); }

  // rowing model (story)
  const PER = 1.15, K0 = .2;
  const envR = t => 1 - sm(2.9, 3.5, t), phaseR = t => (((t + K0) / PER) % 1 + 1) % 1;
  function oarTip(u) { if (u < .5) { const k = u / .5, e = k * k * (3 - 2 * k); return [-18 + 30 * e, 3.0]; } const k = (u - .5) / .5, e = k * k * (3 - 2 * k); return [12 - 30 * e, 3.0 - 8.5 * Math.sin(k * Math.PI)]; }
  let BX = null;
  function buildBoatX() { const n = 501, A = [0]; let acc = 0; for (let i = 1; i < n; i++) { const t = i * .01, u = phaseR(t), e = envR(t), pulse = u < .5 ? Math.sin(Math.PI * u / .5) : 0, sp = e * (.3 + .7 * pulse) + (1 - e) * .3 * (1 - sm(3.3, 5, t) * .85); acc += sp * .01; A.push(acc); } BX = A.map(v => 690 - 270 * v / acc); }
  const boatX = t => { if (!BX) buildBoatX(); const f = cl(t, 0, 5) * 100, i = Math.min(499, Math.floor(f)); return lerp(BX[i], BX[i + 1], f - i); };
  const BY = 1590;

  function boat(g, t, story) {
    const bx = story ? boatX(t) : 560 + Math.sin(t * .3) * 14, by = BY + Math.sin(t * 1.25) * 3, e = story ? envR(t) : 0, u = story ? phaseR(t) : .3;
    g.save(); g.lineCap = 'round';
    for (let i = 0; i < 5; i++) { const q = (t * .35 + i / 5) % 1; g.strokeStyle = `rgba(${INK},${.18 * (1 - q)})`; g.lineWidth = 2; g.beginPath(); g.ellipse(bx, by + 60, 240 + q * 120, 10 + q * 12, 0, 0, TAU); g.stroke(); }
    for (let i = 0; i < 10; i++) { const q = i / 10, sx = bx + 230 + q * 340, al = .26 * (1 - q) * (.4 + .6 * Math.min(1, .3 + e)); g.strokeStyle = `rgba(${INK},${al})`; g.lineWidth = 3 * (1 - q) + 1.2; for (const sg of [-1, 1]) { g.beginPath(); g.moveTo(sx, by + 52 + sg * q * 36); g.quadraticCurveTo(sx + 40, by + 52 + sg * q * 36 + Math.sin(t * 2 + i) * 3, sx + 80, by + 52 + sg * q * 38); g.stroke(); } }
    if (story) for (let k = Math.floor(t / PER) - 2; k <= Math.floor(t / PER) + 1; k++) { const tk = k * PER - K0 + .02; if (tk < 0 || tk > t || envR(tk) < .1) continue; const age = t - tk; if (age > 1.5) continue; const wx = boatX(tk) - 26 * U * 1.0, a = age / 1.5; g.strokeStyle = `rgba(${INK},${.45 * (1 - a) * envR(tk)})`; g.lineWidth = 2.4; g.beginPath(); g.ellipse(wx, by + 36, 20 + a * 150, 5 + a * 18, 0, 0, TAU); g.stroke(); g.beginPath(); g.ellipse(wx, by + 36, 8 + a * 80, 2 + a * 10, 0, 0, TAU); g.stroke(); }
    g.restore();
    g.save(); g.translate(bx, by); g.rotate(Math.sin(t * .9) * .014 + Math.sin(t * 2.1) * .004); g.scale(1.25, 1.25);
    put(g, L.boat);
    // fisherman: sits in the boat facing left; sway + rowing lean; head turns up toward the sun at the end
    const lean = e * .05 * (u < .5 ? Math.sin(Math.PI * u / .5) : 0) + (1 - e) * .015 + .012 * Math.sin(t * 1.1);
    const look = story ? sm(3.0, 3.8, t) : 0, turn = Math.cos(Math.PI * look);
    const tip0 = oarTip(u), fx = (tip0[0] + 18) / 30, TIP = [lerp(-215, -210 + 220 * fx, e), lerp(10, tip0[1] * U, e)];
    const H = [lerp(-86, -102 + 22 * fx, e), lerp(-168, -152 - 10 * Math.sin(Math.PI * u), e)];
    g.save(); g.translate(20, -8); g.rotate(lean); put(g, L.body);
    // sloping shoulders + sleeves down to the oar hand (no neck column)
    B.stroke(g, [[-96, -226], [-40, -270], [14, -272], [70, -246], [112, -200]], { w: 34, ink: INK, a: .85, tin: .05, tout: .1, dry: .45, bristles: 24, seed: 7, step: 6, wob: 3, body: .6 });
    B.stroke(g, [[-50, -258], [(-50 + H[0]) / 2 - 22, (-258 + H[1]) / 2 + 6], H], { w: 34, ink: INK, a: .9, tin: .05, tout: .2, dry: .4, bristles: 20, seed: 6, step: 6, wob: 2, body: .6 });
    B.stroke(g, [[40, -250], [(40 + H[0]) / 2 + 20, (-250 + H[1]) / 2 + 20], [H[0] + 14, H[1] + 4]], { w: 30, ink: INK, a: .85, tin: .05, tout: .2, dry: .4, bristles: 18, seed: 8, step: 6, wob: 2, body: .6 });
    for (const k of [0, 1]) B.stroke(g, [[H[0] - 9, H[1] - 4 + k * 8], [H[0] + 2, H[1] - 1 + k * 8], [H[0] + 10, H[1] + k * 8]], { w: 6, ink: '215,170,135', a: .9, tin: .1, tout: .1, dry: .1, bristles: 3, seed: 16 + k, step: 2 });
    g.save(); g.translate(10, -246); g.rotate(-.5 * B.sm(look) + .035 * Math.sin(t * 1.3)); g.scale(.68 * (Math.abs(turn) < .08 ? .08 * Math.sign(turn || 1) : turn), .68); g.globalCompositeOperation = 'source-over'; put(g, L.head); g.restore();
    g.restore();
    // oar: one thin brush line + small blade, held in his hand
    { const dx = TIP[0] - H[0], dy = TIP[1] - H[1], dl = Math.hypot(dx, dy) || 1, nx = dx / dl, ny = dy / dl, hx = 20 + H[0], hy = -8 + H[1];
      B.stroke(g, [[hx - nx * 34, hy - ny * 34], [hx, hy], [20 + TIP[0], -8 + TIP[1]]], { w: 7, ink: INK, a: .92, tin: .04, tout: .06, dry: .1, bristles: 5, seed: 3, step: 8, wob: .4 });
      B.stroke(g, [[20 + TIP[0] - nx * 4, -8 + TIP[1] - ny * 4], [20 + TIP[0] + nx * 54, -8 + TIP[1] + ny * 54]], { w: 17, ink: INK, a: .85, tin: .1, tout: .4, dry: .25, bristles: 7, seed: 4, step: 6, body: .7 });
      B.wash(g, [[hx - 8, hy - 6], [hx + 8, hy - 6], [hx + 7, hy + 10], [hx - 8, hy + 10]], { ink: '225,185,150', a: .8, blur: 2, amp: 1.5, grain: 0, pool: 0, seed: 15 }); }
    g.restore();
    const tipW = TIP[0] + 20;
    if (story && tip0[1] > 2.5 && e > .2) B.splatter(g, bx + tipW * 1.25 + 40, by + 36, 50, 8, { seed: Math.floor(t * 10), max: 3, a: .5 * e, dir: -Math.PI / 2, spread: 1.4 });
  }

  // ---------- crane (sumi-e: grey outline body, loaded black primaries and tail, one-stroke neck, red crown) ----------
  const CP = [[0, 262, 668], [.8, 262, 668], [1.5, 420, 640], [2.3, 480, 790], [3.0, 540, 860], [3.6, 650, 710], [4.15, 700, 560], [4.6, 785, 440], [5.0, 850, 372], [5.2, 860, 360]];
  const CM = []; (function () { for (let i = 0; i < CP.length; i++) { const a = CP[Math.max(0, i - 1)], b = CP[Math.min(CP.length - 1, i + 1)], dt = b[0] - a[0] || 1; CM.push([(b[1] - a[1]) / dt, (b[2] - a[2]) / dt]); } CM[0] = [0, 0]; CM[1] = [0, 0]; CM[CP.length - 1] = [CM[CP.length - 2][0] * .5, CM[CP.length - 2][1] * .5]; })();
  function cranePos(t) { t = cl(t, 0, 5.2); let i = 0; while (i < CP.length - 2 && t > CP[i + 1][0]) i++; const a = CP[i], b = CP[i + 1], h = b[0] - a[0], u = (t - a[0]) / h, u2 = u * u, u3 = u2 * u, h00 = 2 * u3 - 3 * u2 + 1, h10 = u3 - 2 * u2 + u, h01 = -2 * u3 + 3 * u2, h11 = u3 - u2, ma = CM[i], mb = CM[i + 1]; return [h00 * a[1] + h10 * h * ma[0] + h01 * b[1] + h11 * h * mb[0], h00 * a[2] + h10 * h * ma[1] + h01 * b[2] + h11 * h * mb[1]]; }
  let CF = null; function craneFlap(t) { if (!CF) { CF = [0]; let a = 0; for (let i = 1; i <= 530; i++) { const x = i * .01, f = x < .8 ? 0 : lerp(2.4, 1.0, sm(1.2, 2.7, x)) + .7 * sm(3.0, 3.7, x) - .9 * sm(4.2, 5, x); a += f * .01; CF.push(a); } } const i = Math.min(529, Math.floor(cl(t, 0, 5.2) * 100)); return CF[i] + (CF[i + 1] - CF[i]) * (cl(t, 0, 5.2) * 100 - i); }
  const dv = (a, l) => [-Math.cos(a) * l, -Math.sin(a) * l];
  // one wing: a = elevation angle (rad, up positive, measured from "straight back"), lag = outer-part bend, k = scale
  function craneWing(g, a, lag, k, al, sd, fold) {
    const Rr = [12 * k, -12 * k], Li = 92 * k * lerp(.55, 1, fold), Lo = 118 * k * lerp(.5, 1, fold), ao = a * .92 - lag;
    const d1 = dv(a, Li), W = [Rr[0] + d1[0], Rr[1] + d1[1]], d2 = dv(ao, Lo), T = [W[0] + d2[0], W[1] + d2[1]];
    // pale grey membrane (suggests the white wing body)
    B.wash(g, [Rr, W, T, [T[0] + 30 * k, T[1] + 60 * k * Math.cos(ao)], [-40 * k, 6 * k], [10 * k, 6 * k]], { ink: '120,120,128', a: .38 * al, blur: 7, amp: 4, grain: .5, pool: .3, seed: sd });
    // secondaries: soft grey trailing strokes
    for (let q = 0; q < 4; q++) { const f = .12 + q * .24, bx = lerp(Rr[0], W[0], f), by = lerp(Rr[1], W[1], f), td = dv(a - 1.15 - q * .04, (62 - q * 5) * k); B.stroke(g, [[bx, by], [bx + td[0] * .5, by + td[1] * .5 + 4], [bx + td[0], by + td[1]]], { w: 17 * k, ink: '72,72,80', a: .42 * al, tin: .08, tout: .8, minw: .03, dry: .4, bristles: 8, seed: sd + q, step: 6, wob: .7 }); }
    // leading edge: one confident grey-dark stroke shoulder -> wrist -> tip
    B.stroke(g, [Rr, [(Rr[0] + W[0]) / 2 - 4 * k, (Rr[1] + W[1]) / 2 - 3 * k], W, [(W[0] + T[0]) / 2, (W[1] + T[1]) / 2 - 2 * k], T], { w: 15 * k, ink: '44,44,50', a: .78 * al, tin: .06, tout: .55, dry: .38, bristles: 10, seed: sd + 9, step: 7, body: .5 });
    // black primaries: fanned loaded strokes beyond the wrist
    for (let q = 0; q < 5; q++) {
      const f = .3 + q * .17, bx = lerp(W[0], T[0], f), by = lerp(W[1], T[1], f), ang = ao + (q - 2) * .21 - .1, len = [92, 120, 130, 112, 84][q] * k, e = dv(ang, len), m = dv(ang + .16, len * .5);
      B.stroke(g, [[bx, by], [bx + m[0], by + m[1] + 3 * k], [bx + e[0], by + e[1] + 10 * k]], { w: 25 * k, ink: INK, a: .95 * al, tin: .04, tout: .92, minw: .012, dry: .12, bristles: 9, seed: sd + 20 + q, step: 6, wob: .6, body: .75 });
    }
  }
  function crane(g, t) {
    const [px, py] = cranePos(t), [qx, qy] = cranePos(t + .05), open = sm(.75, 1.3, t), hd = Math.atan2(qy - py, qx - px), rot = open * cl(hd, -.7, .7) * .35, ph = craneFlap(t) * TAU, k = .86;
    const amp = lerp(.95, .5, sm(1.7, 2.8, t)) * (1 - .65 * sm(4.1, 4.9, t)) + .25 * sm(3.0, 3.7, t) * (1 - sm(4.1, 4.9, t)), bias = lerp(.3, .45, sm(1.6, 2.6, t)) + .68 * sm(4.2, 5, t);
    const aMid = lerp(-.1, bias, open), s1 = Math.sin(ph), s2 = Math.sin(ph - .12), vel = amp * Math.cos(ph) * open;
    const aN = aMid + open * amp * .8 * s1 * (1 + .0), aF = aMid + open * amp * .8 * s2;
    g.save(); g.translate(px, py); g.rotate(rot); g.lineCap = 'round'; g.scale(k, k);
    // far wing (paler), legs, tail
    craneWing(g, aF * .9, vel * .35, 1, .5, 500, .3 + .7 * open);
    const lg = open;
    B.stroke(g, [[-60, 10], [lerp(-62, -130, lg), lerp(80, 28, lg)], [lerp(-64, -200, lg), lerp(150, 36 + s1 * 6, lg)]], { w: 4.5, ink: INK, a: .85, tin: .05, tout: .25, dry: .1, bristles: 3, seed: 12, step: 8 });
    B.stroke(g, [[-50, 14], [lerp(-50, -120, lg), lerp(84, 40, lg)], [lerp(-52, -185, lg), lerp(150, 58 + s1 * 6, lg)]], { w: 4, ink: INK, a: .7, tin: .05, tout: .25, dry: .1, bristles: 3, seed: 13, step: 8 });
    for (let q = 0; q < 4; q++) B.stroke(g, [[-78, -2 + q * 4], [-130 - q * 6, 6 + q * 11 + s1 * 3], [-168 - q * 14, 10 + q * 17 + s1 * 5]], { w: 15, ink: INK, a: .94, tin: .04, tout: .9, minw: .02, dry: .12, bristles: 7, seed: 70 + q, step: 6, wob: .5, body: .7 });
    // body: pale wash + a few grey outline strokes
    B.wash(g, [[-86, 2], [-40, -22], [30, -24], [76, -12], [60, 14], [-10, 22], [-70, 14]], { ink: '125,125,132', a: .3, blur: 6, amp: 3, grain: .4, pool: .35, seed: 5 });
    B.stroke(g, [[-92, 2], [-40, -26], [30, -28], [74, -12]], { w: 12, ink: '60,60,68', a: .8, tin: .06, tout: .35, dry: .4, bristles: 8, seed: 3, step: 5 });
    B.stroke(g, [[-80, 12], [-20, 24], [40, 15], [70, -4]], { w: 9, ink: '70,70,78', a: .65, tin: .1, tout: .3, dry: .4, bristles: 6, seed: 4, step: 5 });
    // neck in one curved stroke, head, bill, red crown
    const n1 = [lerp(60, 64, open), lerp(-60, -8, open)], n2 = [lerp(86, 104, open), lerp(-112, -14, open)], hx = lerp(70, 146, open), hy = lerp(-150, -36, open);
    B.stroke(g, [[58, -8], n1, n2, [lerp(66, 128, open), lerp(-142, -30, open)], [hx - 6, hy + 2]], { w: 13, ink: '36,36,42', a: .82, tin: .12, tout: .18, dry: .2, bristles: 9, seed: 7, step: 5, body: .5 });
    g.fillStyle = 'rgba(250,248,242,.96)'; g.beginPath(); g.ellipse(hx, hy, 12, 9, rot * -.3, 0, TAU); g.fill(); g.strokeStyle = 'rgba(50,50,56,.7)'; g.lineWidth = 2.4; g.stroke();
    B.stroke(g, [[hx + 8, hy], [hx + 38, hy + 4], [hx + 56, hy + 6]], { w: 7, ink: INK, a: .95, tin: .05, tout: .7, dry: .08, bristles: 4, seed: 9, step: 5 });
    g.fillStyle = 'rgba(206,50,40,.97)'; g.beginPath(); g.ellipse(hx - 2, hy - 8, 7.5, 5, 0, 0, TAU); g.fill();
    g.fillStyle = 'rgba(30,28,28,.9)'; g.beginPath(); g.arc(hx + 3, hy - 1, 2, 0, TAU); g.fill();
    // near wing on top
    craneWing(g, aN, vel * .35, 1, 1, 400, .3 + .7 * open);
    g.restore();
  }

  // ---------- compose ----------
  function init(opts) {
    const story = !!opts.story, cv = document.getElementById('stage'), ctx = cv.getContext('2d');
    window.ready = (async () => { try { const ff = new FontFace('MaShan', 'url(fonts/MaShanZheng-Regular.ttf)'); await ff.load(); document.fonts.add(ff); } catch (e) { console.error('font', e.message); } build(); buildMists(); })();
    window.frame = t => {
      const c = ctx; c.setTransform(1, 0, 0, 1, 0, 0); c.globalAlpha = 1; c.globalCompositeOperation = 'source-over'; c.clearRect(0, 0, W, H); c.drawImage(L.paper, 0, 0);
      const OX = W * .5, OY = H * .62, en = (1 - Math.cos(Math.PI * cl(t / 5, 0, 1))) / 2, z = 1.016 + .1 * en, cam = (t / 5 - .5) * 2;
      const T = par => { const zl = 1 + (z - 1) * (.55 + par / 27); c.translate(OX - cam * par * .95, OY); c.scale(zl, zl); c.translate(-OX, -OY); };
      const ink = (img, par, a = 1) => { c.save(); T(par); B.multiply(c, img, a); c.restore(); };
      const live = (par, fn, mul) => { c.save(); T(par); if (mul) c.globalCompositeOperation = 'multiply'; fn(c); c.restore(); };
      const rise = story ? sm(2.3, 3.7, t) : 1;
      ink(L.far, 1);
      live(2, g => drawMist(g, t, 400, 800));
      ink(L.main, 2);
      c.save(); T(0); c.globalCompositeOperation = 'multiply'; c.globalAlpha = (.3 + .7 * rise) * (.97 + .03 * Math.sin(t * .6)); c.drawImage(L.sun, 0, 0); c.restore();
      live(0, g => { const a = .3 * (story ? sm(2.8, 4, t) : 0); if (a > 0) { const gr = g.createRadialGradient(857, 237, 60, 857, 237, 300); gr.addColorStop(0, `rgba(225,110,90,${a})`); gr.addColorStop(1, 'rgba(225,110,90,0)'); g.fillStyle = gr; g.fillRect(500, 0, 580, 600); }
        const v = story ? 1 - sm(1.6, 3.5, t) : .0; if (v > .01) { for (const [x, y, s] of [[857 - t * 40, 250, 1], [920 - t * 22, 190, .8], [800 - t * 55, 300, .9]]) { g.save(); g.globalAlpha = .95 * v; g.drawImage(MISTS[2], x - 450 * s * .6, y - 160 * s * .6, 900 * s * .6, 320 * s * .6); g.restore(); } } });
      live(3, g => drawMist(g, t, 400, 800, .55));
      ink(L.cliff, 5);
      live(6, g => drawMist(g, t * 1.3, 800, 1450));
      live(7, g => { }, 0);
      ink(L.water, 8);
      if (story) live(8, g => { /* crane perched start handled by crane() */ });
      c.save(); T(8); c.globalCompositeOperation = 'multiply'; boat(c, t, story); c.restore();
      const mv = story ? 1 - sm(.2, 2.1, t) : 0;
      if (mv > .01) live(8, g => { for (const [x, y, s] of [[760 - t * 10, 1560, 1.1], [620 - t * 18, 1580, 1], [480 - t * 22, 1550, .9], [360 - t * 26, 1570, .8]]) { g.save(); g.globalAlpha = .95 * mv; g.drawImage(MISTS[4], x - 450 * s, y - 160 * s, 900 * s, 320 * s); g.restore(); } });
      live(8, g => drawMist(g, t, 1450, 2000, .5));
      ink(L.fore, 12);
      if (story) { c.save(); T(5 * (1 - sm(.8, 3.6, t))); c.globalCompositeOperation = 'multiply'; crane(c, t); c.restore(); }
      else live(6, g => { for (let i = 0; i < 5; i++) { const x = 600 + i * 70 + t * 30 + Math.sin(t + i) * 10, y = 360 + i * 30 + Math.sin(t * 1.3 + i) * 6, f = Math.sin(t * 6 + i * 1.4); B.stroke(g, [[x - 30, y + f * 14], [x, y], [x + 30, y + f * 14]], { w: 5, ink: INK, a: .85, tin: .15, tout: .15, dry: .1, bristles: 3, seed: i, step: 6 }); } }, 1);
      c.save(); c.globalCompositeOperation = 'multiply'; const v2 = c.createRadialGradient(W / 2, H / 2, H * .35, W / 2, H / 2, H * .85); v2.addColorStop(0, 'rgba(255,255,255,1)'); v2.addColorStop(1, 'rgba(243,238,228,1)'); c.fillStyle = v2; c.fillRect(0, 0, W, H); c.restore();
      c.save(); c.globalCompositeOperation = 'multiply'; c.globalAlpha = .3; c.drawImage(L.paper, 0, 0); c.restore();
      c.save(); c.globalCompositeOperation="multiply"; c.drawImage(L.callig,0,0); c.restore();
    };
  }
  return { init };
})();
